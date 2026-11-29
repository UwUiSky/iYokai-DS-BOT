"""
cogs/ai/misteri.py
==================
Misteri: l'admin nasconde un codice e un indizio. Quando qualcuno trova il codice, tutto il server riceve
un premio: XP ai membri attivi, oppure un canale segreto aperto per qualche ora.
Funzioni coperte: SPEC §25.56 (AI-R-061)

I comandi dell'admin stanno in `/admin-ai mistero`, quello per rispondere in `/ai mistero` (D43):
`/fun` ha già 25 figli. L'XP «per 24 ore» diventa un'unica ricompensa di XP (D18: non si tocca il calcolo dei livelli).
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands

from cogs.ai._comune import NESSUNA_MENZIONE, SOTTO_AI, registra_modulo_ai, taglia
from core import misteri_logic as logica
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.repositories.activity_stats_repo import activity_stats_repo
from core.repositories.ai_gioco_repo import Mistero, ai_gioco_repo
from core.repositories.leveling_repo import leveling_repo
from core.repositories.leveling_settings_repo import leveling_settings_repo
from core.scheduler import scheduler
from core.ui_base import BaseModal
from core.i18n import lingua_interazione, t, testo_guild, testo_per

logger = logging.getLogger("iyokai.ai_misteri")

SOTTO_MISTERO = ("mistero", "Misteri nascosti: codice, indizio e premio per il server")
AZIONE_CANALE = "ai_mistero_canale"
TENTATIVI = logica.LimiteTentativi()


async def premia_server(guild: discord.Guild, m: Mistero) -> str:
    """Il premio per tutti: XP ai membri attivi negli ultimi 7 giorni, o il canale segreto aperto a tutti per `durata_ore`."""
    if m.premio == "xp":
        oggi = datetime.now(timezone.utc).date()
        attivi = sorted(await activity_stats_repo.members_over(guild.id, oggi - timedelta(days=7), "messages", 1))
        tetto = (await leveling_settings_repo.get_config(guild.id)).impostazioni.max_level
        dati = 0
        for user_id in attivi[: logica.MAX_MEMBRI_PREMIATI]:
            try:
                await leveling_repo.modifica_xp(guild.id, user_id, "aggiungi", min(m.premio_valore, logica.MAX_XP_PREMIO), tetto)
                dati += 1
            except Exception:
                logger.warning("XP del mistero non dati a %s.", user_id, exc_info=True)
        return f"{min(m.premio_valore, logica.MAX_XP_PREMIO)} XP a {dati} membri attivi."
    canale = guild.get_channel(m.premio_valore)
    if canale is None:
        return await testo_guild(guild, "ai_misteri_il_canale_segreto_non_esiste_piu")
    precedente = canale.overwrites_for(guild.default_role).view_channel
    try:
        await canale.set_permissions(guild.default_role, view_channel=True, reason=await testo_guild(guild, "ai_misteri_motivo_premio"))
    except discord.HTTPException:
        return await testo_guild(guild, "ai_misteri_non_ho_il_permesso_di_aprire_il")
    await scheduler.schedule(
        guild.id, 0, AZIONE_CANALE, datetime.now(timezone.utc) + timedelta(hours=m.durata_ore),
        {"channel_id": canale.id, "prima": precedente},
    )
    return await testo_guild(guild, "ai_misteri_il_canale_e_aperto_a_tutti_per_ore", mention=canale.mention, durata_ore=m.durata_ore)


class _MisteroModal(BaseModal):
    titolo = discord.ui.TextInput(label="-", max_length=80)
    indizio = discord.ui.TextInput(label="-", style=discord.TextStyle.paragraph, max_length=800)
    codice = discord.ui.TextInput(label="-", min_length=3, max_length=60)

    def __init__(self, premio: str, valore: int, ore: int, lingua: str = "it") -> None:
        super().__init__(title=t("ai_misteri_modale_titolo", lingua))
        self.titolo.label = t("ai_misteri_modale_titolo_campo", lingua)
        self.indizio.label = t("ai_misteri_modale_indizio", lingua)
        self.codice.label = t("ai_misteri_modale_codice", lingua)
        self.premio, self.valore, self.ore = premio, valore, ore

    async def on_submit(self, interaction: discord.Interaction) -> None:
        impronta = logica.impronta_codice(interaction.guild_id, self.codice.value)
        if impronta is None:
            await interaction.response.send_message(await testo_per(interaction, "ai_misteri_il_codice_deve_avere_almeno_3"), ephemeral=True)
            return
        if len(await ai_gioco_repo.misteri(interaction.guild_id, solo_aperti=True)) >= 10:
            await interaction.response.send_message(await testo_per(interaction, "ai_misteri_ci_sono_gia_10_misteri_aperti"), ephemeral=True)
            return
        mistero_id = await ai_gioco_repo.mistero_crea(
            interaction.guild_id, self.titolo.value.strip(), self.indizio.value.strip(), impronta, self.premio, self.valore, self.ore,
            interaction.user.id,
        )
        await interaction.response.send_message(
            await testo_per(interaction, "ai_misteri_mistero_n_creato_il_codice_non_si", mistero_id=mistero_id), ephemeral=True
        )


class AiMisteriCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def chiudi_canale(self, guild_id: int, user_id: int, payload: dict) -> None:
        guild = self.bot.get_guild(guild_id)
        canale = guild.get_channel(int(payload.get("channel_id", 0))) if guild else None
        if canale is not None:
            await canale.set_permissions(guild.default_role, view_channel=payload.get("prima"), reason=await testo_guild(guild, "ai_misteri_motivo_fine_premio"))

    @comando_di_gruppo("admin-ai", nome="crea", descrizione="Nasconde un mistero con un codice e un premio per il server.", sottogruppo=SOTTO_MISTERO)
    @app_commands.describe(
        premio="Il premio: XP ai membri attivi o un canale segreto aperto a tutti", xp="Quanti XP (premio XP, al massimo 500)",
        canale="Il canale segreto (premio canale)", ore="Quante ore resta aperto il canale",
    )
    @app_commands.choices(premio=[app_commands.Choice(name="XP ai membri attivi", value="xp"), app_commands.Choice(name="Canale segreto", value="canale")])
    async def mistero_crea(
        self, interaction: discord.Interaction, premio: app_commands.Choice[str], xp: app_commands.Range[int, 1, 500] = 100,
        canale: discord.TextChannel | None = None, ore: app_commands.Range[int, 1, 168] = 24,
    ) -> None:
        if premio.value == "canale" and canale is None:
            await interaction.response.send_message(await testo_per(interaction, "ai_misteri_per_il_canale_segreto_scegli_quale"), ephemeral=True)
            return
        await interaction.response.send_modal(_MisteroModal(premio.value, canale.id if premio.value == "canale" else xp, ore, await lingua_interazione(interaction)))

    @comando_di_gruppo("admin-ai", nome="elenco", descrizione="I misteri del server (il codice resta segreto).", sottogruppo=SOTTO_MISTERO)
    async def mistero_elenco(self, interaction: discord.Interaction) -> None:
        misteri = await ai_gioco_repo.misteri(interaction.guild_id)
        if not misteri:
            await interaction.response.send_message(await testo_per(interaction, "ai_misteri_nessun_mistero"), ephemeral=True)
            return
        righe = [
            f"{m.id}. {m.titolo} — {'aperto' if m.stato == 'aperto' else 'risolto da <@%d>' % (m.risolto_da or 0)} — premio: "
            + (f"{m.premio_valore} XP" if m.premio == "xp" else await testo_per(interaction, "ai_misteri_canale_per_ore", premio_valore=m.premio_valore, durata_ore=m.durata_ore))
            for m in misteri
        ]
        await interaction.response.send_message(taglia("\n".join(righe), 1900), ephemeral=True, allowed_mentions=NESSUNA_MENZIONE)

    @comando_di_gruppo("admin-ai", nome="togli", descrizione="Toglie un mistero.", sottogruppo=SOTTO_MISTERO)
    @app_commands.describe(numero="Il numero nell'elenco")
    async def mistero_togli(self, interaction: discord.Interaction, numero: app_commands.Range[int, 1, 2_000_000_000]) -> None:
        tolto = await ai_gioco_repo.mistero_togli(interaction.guild_id, numero)
        await interaction.response.send_message(await testo_per(interaction, "ai_misteri_mistero_tolto") if tolto else await testo_per(interaction, "ai_misteri_non_trovo_quel_mistero"), ephemeral=True)

    @comando_di_gruppo("ai", nome="mistero", descrizione="Rispondi a un mistero del server con il codice.")
    @app_commands.describe(codice="Il codice che hai trovato")
    async def rispondi(self, interaction: discord.Interaction, codice: app_commands.Range[str, 3, 60]) -> None:
        motivo = TENTATIVI.consenti(interaction.guild_id, interaction.user.id)
        if motivo:
            await interaction.response.send_message(
                await testo_per(interaction, "ai_misteri_piano_un_tentativo_ogni_pochi") if motivo == "attesa" else await testo_per(interaction, "ai_misteri_troppi_tentativi_riprova_tra_un_po"), ephemeral=True
            )
            return
        impronta = logica.impronta_codice(interaction.guild_id, codice)
        trovato = await ai_gioco_repo.mistero_risolvi(interaction.guild_id, impronta, interaction.user.id) if impronta else None
        if trovato is None:
            await interaction.response.send_message(await testo_per(interaction, "ai_misteri_non_e_il_codice_giusto"), ephemeral=True)
            return
        await interaction.response.defer()
        premio = await premia_server(interaction.guild, trovato)
        await interaction.followup.send(
            await testo_per(interaction, "ai_misteri_ha_risolto_il_mistero_premio_per", pubblica=True, mention=interaction.user.mention, titolo=trovato.titolo, premio=premio), allowed_mentions=NESSUNA_MENZIONE
        )


async def setup(bot: commands.Bot) -> None:
    registra_modulo_ai()
    cog = AiMisteriCog(bot)
    await bot.add_cog(cog)
    scheduler.register_handler(AZIONE_CANALE, cog.chiudi_canale)
