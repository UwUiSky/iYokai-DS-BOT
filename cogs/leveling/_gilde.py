"""
cogs/leveling/_gilde.py
=======================
Gilde (clan): creazione, inviti, ruoli, canali, tesoreria, boost, bacheca di fine mese.
Funzioni coperte: SPEC §22.14
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Literal

import discord
from discord import app_commands

from core.command_groups import SOTTOGRUPPI, comando_di_gruppo
from core.i18n import lingua_interazione, lingua_server, t, testo_guild, testo_per
# I due aiuti con il trattino servono al bottone degli inviti in gilda:
# un bottone "dinamico" non passa dalla BaseView, quindi il controllo
# blacklist e la risposta agli errori vanno chiamati a mano.
from core.ui_base import BaseView, _rispondi_con_errore, _utente_o_server_in_blacklist
from cogs.leveling._pagine import invia_lista, taglia
from core.clan_leaderboard_logic import previous_period_key as clan_previous_period_key
from core.repositories.clan_leaderboard_config_repo import clan_leaderboard_config_repo
from core.guild_clan_logic import (
    CREATION_DEFICIT,
    CREATION_GRACE_HOURS,
    MAX_ADMINS_PER_CLAN,
    MAX_MODS_PER_CLAN,
    TAG_MAX_LENGTH,
    TAG_MIN_LENGTH,
    is_creation_deficit_covered,
    next_channel_unlock_cost,
    next_channel_voice_hours_requirement,
    validate_guild_tag,
    voice_ticks_to_hours,
)
from core.repositories.guild_clan_repo import (
    EsitoIngresso,
    EsitoRuolo,
    ROLE_ADMIN,
    ROLE_CO_OWNER,
    ROLE_MEMBER,
    ROLE_MOD,
    ROLE_OWNER,
    guild_clan_repo,
)
from core.gilda_nome_logic import MAX_GILDE_PER_SERVER, PAUSA_CREAZIONE_ORE, nome_categoria, valida_gilda
from core.guild_clan_role_service import (
    clear_clan_officers_presence,
    clear_member_clan_presence,
    MAX_GILDE_CORRETTE_PER_GIRO,
    grant_officer_channel,
    membri_con_gestione_sulla_categoria,
    ripara_gilda,
    sync_member_clan_role,
)
from core.guild_clan_boost_logic import (
    BOOST_DURATION_HOURS,
    BOOST_MULTIPLIER,
    GUILD_BOOST_COSTS,
    INDIVIDUAL_BOOST_COSTS,
    Beneficio,
    StatoBoost,
    TipoBoost,
    benefici_attivi,
    tipi_acquistabili,
)
from core.giro_periodico import giro_periodico
from core.motivi_salvati import motivo_registro
from cogs.leveling._comune import LIMITE_MOTIVO, LIMITE_TITOLO_EMBED, _comando_rifiutato, logger

# Chi può gestire la gilda: invitare, espellere, comprare canali e boost.
RUOLI_UFFICIALI = (ROLE_OWNER, ROLE_CO_OWNER, ROLE_ADMIN)

# LIM-18: lunghezza massima dei testi liberi e dei titoli degli embed.
MAX_NOME_CLAN = 64
MAX_NOME_CANALE = 100
MEMBRI_PER_PAGINA = 20


# Storico della tesoreria in /monete-clan info: quante righe e come chiamarle.
MOVIMENTI_IN_CLAN_INFO = 5
# Causale del registro -> chiave del testo (si traduce dove si mostra).
NOMI_DEI_MOVIMENTI = {
    "donation": "leveling_mov_donazione",
    "creation_deficit": "leveling_mov_deficit_creazione",
    "channel_unlock": "leveling_mov_canale_extra",
    "channel_unlock_refund": "leveling_mov_rimborso_canale",
    "monthly_decay": "leveling_mov_decadimento",
    "treasury_transfer_in": "leveling_mov_trasferimento_entrata",
    "treasury_transfer_out": "leveling_mov_trasferimento_uscita",
    "guild_boost": "leveling_mov_boost_gilda",
}


def _scelte_boost(prezzi: dict) -> list[app_commands.Choice[str]]:
    """Le tre scelte fisse dell'opzione `tipo` di /monete-clan boost (D23)."""
    return [
        app_commands.Choice(
            name=f"Exp: ×{BOOST_MULTIPLIER} ai punti esperienza ({prezzi[TipoBoost.EXP]} coin)",
            value=TipoBoost.EXP.value,
        ),
        app_commands.Choice(
            name=f"Coin: ×{BOOST_MULTIPLIER} alle coin ({prezzi[TipoBoost.COIN]} coin)",
            value=TipoBoost.COIN.value,
        ),
        app_commands.Choice(
            name=f"Super: exp e coin insieme ({prezzi[TipoBoost.SUPER]} coin)",
            value=TipoBoost.SUPER.value,
        ),
    ]


def _tipo_da_scelta(scelta) -> TipoBoost:
    return TipoBoost(getattr(scelta, "value", scelta))


def _righe_boost_attivi(attivi: dict, lingua: str = "it") -> list[str]:
    """Una riga per boost attivo: il super (stessa scadenza su exp e
    coin) vale una riga sola."""
    if not attivi:
        return []
    exp, coin = attivi.get(Beneficio.EXP), attivi.get(Beneficio.COIN)
    if exp is not None and exp == coin:
        return [t("leveling_boost_riga_super", lingua, moltiplicatore=BOOST_MULTIPLIER, scadenza=int(exp.timestamp()))]
    chiavi = {Beneficio.EXP: "leveling_boost_riga_exp", Beneficio.COIN: "leveling_boost_riga_coin"}
    return [
        t(chiavi[b], lingua, moltiplicatore=BOOST_MULTIPLIER, scadenza=int(scad.timestamp()))
        for b, scad in attivi.items()
    ]


def _testo_boost_gia_attivo(attivi, scad_exp, scad_coin, now, tu: bool, lingua: str = "it") -> str:
    """Messaggio preciso quando un boost è rifiutato perché già attivo.

    `tu` vero: parla la persona ("Hai già..."); falso: parla la gilda ("La gilda ha già...").
    """
    attivi = dict(attivi)
    exp, coin = attivi.get(Beneficio.EXP), attivi.get(Beneficio.COIN)
    if exp is not None and exp == coin:
        descrizione = t("leveling_boost_desc_super", lingua, scadenza=int(exp.timestamp()))
    else:
        pezzi = [
            t("leveling_boost_desc_uno", lingua, tipo=b.value, scadenza=int(scad.timestamp()))
            for b, scad in attivi.items()
        ]
        descrizione = t("leveling_boost_unione", lingua).join(pezzi)
    possibili = [
        t.value for t in tipi_acquistabili(scad_exp, scad_coin, now)
        if t is not TipoBoost.SUPER
    ] if len(attivi) == 1 else []
    if possibili:
        coda = t("leveling_boost_coda_solo", lingua, tipo=possibili[0])
    else:
        coda = t("leveling_boost_coda_nessuno", lingua)
    soggetto = t("leveling_boost_soggetto_tu" if tu else "leveling_boost_soggetto_gilda", lingua)
    return t("leveling_boost_gia_attivo", lingua, soggetto=soggetto, descrizione=descrizione, coda=coda)


_CHIAVI_RUOLO_GILDA = {
    "owner": "leveling_clan_ruolo_owner", "co_owner": "leveling_clan_ruolo_co_owner", "member": "leveling_clan_ruolo_member",
}


def _nome_ruolo_gilda(ruolo: str, lingua: str = "it") -> str:
    """Il ruolo di un membro in gilda (codice del database) nella lingua di chi legge; un codice nuovo si mostra com'è."""
    chiave = _CHIAVI_RUOLO_GILDA.get(ruolo)
    return t(chiave, lingua) if chiave else ruolo


def _riga_movimento(movimento, lingua: str = "it") -> str:
    """Una riga dello storico: data, importo con il segno, causale, autore."""
    segno = "+" if movimento.amount > 0 else ""
    chiave_causale = NOMI_DEI_MOVIMENTI.get(movimento.reason)
    causale = t(chiave_causale, lingua) if chiave_causale else movimento.reason
    autore = f" — <@{movimento.user_id}>" if movimento.user_id is not None else ""
    return f"<t:{int(movimento.created_at.timestamp())}:d> {segno}{movimento.amount} {causale}{autore}"


# Per quanto resta valido un invito in gilda.
VALIDITA_INVITO_ORE = 24


class BottoneInvitoClan(
    discord.ui.DynamicItem[discord.ui.Button],
    template=(
        r"clan_invito:(?P<azione>accetta|rifiuta):"
        r"(?P<clan_id>\d+):(?P<user_id>\d+):(?P<scadenza>\d+)"
    ),
):
    """
    Bottone "Accetta" o "Rifiuta" di un invito in gilda (M 9.8). Gilda,
    invitato e scadenza stanno nel custom_id: dopo un riavvio del bot
    discord.py ricostruisce il bottone da lì, senza una tabella degli
    inviti. Va registrato all'avvio con bot.add_dynamic_items (setup).
    L'invito non scrive nulla: nella gilda si entra solo accettando.
    """

    def __init__(self, azione: str, clan_id: int, user_id: int, scadenza: int, lingua: str = "it") -> None:
        accetta = azione == "accetta"
        super().__init__(
            discord.ui.Button(
                label=t("telefono_accetta", lingua) if accetta else t("verify_paese_bottone_rifiuta", lingua),
                style=discord.ButtonStyle.success if accetta else discord.ButtonStyle.secondary,
                custom_id=f"clan_invito:{azione}:{clan_id}:{user_id}:{scadenza}",
            )
        )
        self.azione = azione
        self.clan_id = clan_id
        self.user_id = user_id
        self.scadenza = scadenza

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(
            match["azione"], int(match["clan_id"]), int(match["user_id"]), int(match["scadenza"])
        )

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        # SEC-10: un bottone dinamico non ha una BaseView sopra di sé,
        # quindi il controllo blacklist si fa qui.
        if await _utente_o_server_in_blacklist(interaction):
            return False
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_questo_invito_non_per_te"), ephemeral=True
            )
            return False
        return True

    async def callback(self, interaction: discord.Interaction) -> None:
        try:
            await self._rispondi(interaction)
        except Exception:
            logger.exception("Errore nel bottone di un invito in gilda")
            await _rispondi_con_errore(interaction)

    async def _rispondi(self, interaction: discord.Interaction) -> None:
        if datetime.now(timezone.utc).timestamp() > self.scadenza:
            await interaction.response.edit_message(
                content=await testo_per(interaction, "leveling_questo_invito_scaduto", pubblica=True), view=None
            )
            return
        if self.azione == "rifiuta":
            await interaction.response.edit_message(
                content=await testo_per(interaction, "leveling_ha_rifiutato_invito", pubblica=True, mention=interaction.user.mention), view=None
            )
            return

        esito = await guild_clan_repo.add_member(self.clan_id, interaction.user.id)
        if esito == EsitoIngresso.GILDA_INESISTENTE:
            await interaction.response.edit_message(
                content=await testo_per(interaction, "leveling_questa_gilda_non_esiste_piu", pubblica=True), view=None
            )
            return
        if esito == EsitoIngresso.GIA_IN_UNA_GILDA:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_fai_gia_parte_di_una"),
                ephemeral=True,
            )
            return
        if esito == EsitoIngresso.GILDA_PIENA:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_la_gilda_al_completo_riprova"), ephemeral=True
            )
            return

        guild = interaction.guild
        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        nome = taglia(clan.name, MAX_NOME_CLAN) if clan is not None else await testo_per(interaction, "leveling_gilda_generica", pubblica=True)
        # Prima la risposta (entro 3 secondi), poi ruoli e permessi.
        await interaction.response.edit_message(
            content=await testo_per(interaction, "leveling_entrato_in", pubblica=True, mention=interaction.user.mention, nome=nome), view=None
        )
        if clan is not None:
            categoria = guild.get_channel(clan.category_id) if clan.category_id is not None else None
            await sync_member_clan_role(guild, categoria, interaction.user, ROLE_MEMBER)
_SG_BACHECA = ("bacheca", "Annuncio automatico della top 3 gilde a fine mese.")
_SG_TESORERIA = ("tesoreria", "Tesoreria della tua gilda.")
_SG_BOOST = ("boost", "Boost XP/coin del Sistema Gilde/Clan.")


class ComandiGilde:
    """Le gilde dei membri: creazione, inviti, ruoli, canali, tesoreria, boost."""

    # SC5-3: le gilde fatte prima della correzione perdono «Gestisci canali» sulla categoria. Lo stato si legge
    # da Discord, quindi dopo la correzione il giro non chiama più niente; a ogni giro al massimo 20 gilde.
    @giro_periodico(hours=6)
    async def _ripara_gilde(self) -> None:
        sistemate = 0
        for guild in list(self.bot.guilds):
            for clan in await guild_clan_repo.list_clans(guild.id):
                categoria = guild.get_channel(clan.category_id) if clan.category_id is not None else None
                if categoria is None or not membri_con_gestione_sulla_categoria(guild, categoria):
                    continue
                await ripara_gilda(guild, categoria)
                sistemate += 1
                if sistemate >= MAX_GILDE_CORRETTE_PER_GIRO:
                    return

    @_ripara_gilde.before_loop
    async def _before_ripara_gilde(self) -> None:
        await self.bot.wait_until_ready()

    # ================================================================
    # Sistema Gilde/Clan (SPEC.md §15.14) — primo pezzo di comandi:
    # crea, info, membri, classifica, tesoreria/dona, sciogli. Il
    # motore economico (tick vocale, decadimento, XP) è già completo
    # a livello di repository/worker da prima — qui arrivano i primi
    # comandi Discord per usarlo davvero. Inviti/espulsioni/
    # promozioni, acquisto canali e boost restano il pezzo successivo.
    # ================================================================


    @comando_di_gruppo(
        "monete-clan",
        nome="crea",
        descrizione="Crea una nuova gilda/clan.",
    )
    @app_commands.describe(
        tag="Tag della gilda (1-5 caratteri, niente emoji né spazi)",
        name="Nome completo della gilda",
    )
    async def clan_crea(
        self,
        interaction: discord.Interaction,
        tag: app_commands.Range[str, TAG_MIN_LENGTH, TAG_MAX_LENGTH],
        name: app_commands.Range[str, 1, MAX_NOME_CLAN],
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return
        if guild is None or not isinstance(interaction.user, discord.Member):
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return

        # LIM-25: più chiamate a Discord, quindi defer() per primo.
        await interaction.response.defer()

        valido, motivo = validate_guild_tag(tag)
        if not valido:
            await interaction.followup.send(motivo, ephemeral=True)
            return

        if await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id):
            await interaction.followup.send(
                await testo_per(interaction, "leveling_fai_gia_parte_di_una_2"),
                ephemeral=True,
            )
            return

        # SC5-4: il nome entra nel nome della categoria e nei messaggi pubblici.
        name, errore_nome = valida_gilda(tag, name, MAX_NOME_CLAN)
        if errore_nome is not None:
            await interaction.followup.send(await testo_per(interaction, errore_nome), ephemeral=True)
            return

        if await guild_clan_repo.is_tag_taken(guild.id, tag):
            await interaction.followup.send(
                await testo_per(interaction, "leveling_il_tag_gia_usato_da", tag=tag),
                ephemeral=True,
            )
            return

        # SC5-2: tetto di gilde per server e una creazione per persona ogni 24 ore.
        if await guild_clan_repo.conta_gilde(guild.id) >= MAX_GILDE_PER_SERVER:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_gilda_troppe", v1=MAX_GILDE_PER_SERVER), ephemeral=True
            )
            return
        if not await guild_clan_repo.prenota_creazione(guild.id, interaction.user.id, PAUSA_CREAZIONE_ORE):
            await interaction.followup.send(
                await testo_per(interaction, "leveling_gilda_pausa", v1=PAUSA_CREAZIONE_ORE), ephemeral=True
            )
            return

        try:
            categoria = await guild.create_category(
                name=nome_categoria(tag, name),
                overwrites={
                    guild.default_role: discord.PermissionOverwrite(view_channel=False),
                    # SC5-3: il capo non gestisce i canali della categoria; solo quelli comprati (compra-canale).
                    interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True),
                    guild.me: discord.PermissionOverwrite(
                        view_channel=True, send_messages=True, manage_channels=True
                    ),
                },
                reason=taglia(await motivo_registro(guild, "reg_leveling_creazione_gilda_da", tag=tag, user=interaction.user), LIMITE_MOTIVO),
            )
        except discord.Forbidden:
            await guild_clan_repo.rilascia_creazione(guild.id, interaction.user.id)
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_ho_permessi_per_creare"), ephemeral=True
            )
            return
        except discord.HTTPException:
            await guild_clan_repo.rilascia_creazione(guild.id, interaction.user.id)
            await interaction.followup.send(
                await testo_per(interaction, "leveling_creazione_della_categoria_fallita_riprov"), ephemeral=True
            )
            return

        scadenza = datetime.now(timezone.utc) + timedelta(hours=CREATION_GRACE_HOURS)
        clan_id = await guild_clan_repo.create_clan(
            guild.id, tag=tag, name=name, owner_id=interaction.user.id,
            officialize_deadline=scadenza,
        )
        if clan_id is None:
            # Un'altra richiesta è arrivata un attimo prima (stesso tag,
            # oppure il fondatore è appena entrato in un'altra gilda):
            # la categoria appena creata non serve più.
            try:
                await categoria.delete(reason=await motivo_registro(guild, "reg_leveling_gilda_non_creata", tag=tag))
            except discord.HTTPException:
                logger.warning("Impossibile eliminare la categoria %s rimasta senza gilda.", categoria.id)
            await guild_clan_repo.rilascia_creazione(guild.id, interaction.user.id)
            if await guild_clan_repo.is_tag_taken(guild.id, tag):
                motivo = await testo_per(interaction, "leveling_clan_tag_gia_usato", tag=tag)
            else:
                motivo = await testo_per(interaction, "leveling_clan_gia_in_gilda")
            await interaction.followup.send(motivo, ephemeral=True)
            return
        await guild_clan_repo.set_category_id(clan_id, categoria.id)
        await sync_member_clan_role(guild, categoria, interaction.user, ROLE_OWNER)

        await interaction.followup.send(
            await testo_per(interaction, "leveling_gilda_creata_per_ufficializzarla_servono", pubblica=True, name=name, tag=tag, v3=CREATION_DEFICIT, v4=CREATION_GRACE_HOURS),
            allowed_mentions=discord.AllowedMentions.none(),
        )

    @comando_di_gruppo(
        "monete-clan",
        nome="info",
        descrizione="Mostra le informazioni di una gilda.",
    )
    @app_commands.describe(tag="Tag della gilda (facoltativo: la tua, se non specificato)")
    async def clan_info(
        self,
        interaction: discord.Interaction,
        tag: app_commands.Range[str, TAG_MIN_LENGTH, TAG_MAX_LENGTH] | None = None,
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        if tag is not None:
            clan = await guild_clan_repo.get_clan_by_tag(guild.id, tag)
        else:
            clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)

        if clan is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_nessuna_gilda_trovata") if tag else await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"),
                ephemeral=True,
            )
            return

        n_membri = await guild_clan_repo.count_members(clan.id)
        lingua = await lingua_interazione(interaction, pubblica=True)
        stato = t("leveling_clan_stato_ufficializzata", lingua) if clan.officialized else t(
            "leveling_clan_stato_attesa", lingua, scadenza=int(clan.officialize_deadline.timestamp())
        )

        embed = discord.Embed(
            title=taglia(f"🛡️ [{clan.tag}] {clan.name}", LIMITE_TITOLO_EMBED),
            color=discord.Color.blurple(),
        )
        embed.add_field(name=await testo_per(interaction, "ricerca_stato", pubblica=True), value=stato, inline=False)
        embed.add_field(name=await testo_per(interaction, "leveling_capo_clan", pubblica=True), value=f"<@{clan.owner_id}>", inline=True)
        if clan.co_owner_id is not None:
            embed.add_field(name=await testo_per(interaction, "leveling_co_owner", pubblica=True), value=f"<@{clan.co_owner_id}>", inline=True)
        embed.add_field(name=await testo_per(interaction, "leveling_membri", pubblica=True), value=f"{n_membri}/{clan.max_members}", inline=True)
        embed.add_field(name=await testo_per(interaction, "leveling_tesoreria", pubblica=True), value=await testo_per(interaction, "leveling_coin_2", treasury_balance=clan.treasury_balance, pubblica=True), inline=True)
        embed.add_field(name=await testo_per(interaction, "leveling_xp_totale", pubblica=True), value=str(clan.total_xp), inline=True)
        ore_accumulate = voice_ticks_to_hours(clan.total_voice_ticks)
        ore_richieste = next_channel_voice_hours_requirement(clan.channels_unlocked)
        prossimo_costo = next_channel_unlock_cost(clan.channels_unlocked)
        if prossimo_costo is None:
            valore_canali = t("leveling_clan_canali_massimo", lingua, n=clan.channels_unlocked)
        else:
            valore_canali = t(
                "leveling_clan_canali_prossimo", lingua, n=clan.channels_unlocked,
                costo=prossimo_costo, ore=ore_richieste, accumulate=ore_accumulate,
            )
        embed.add_field(name=await testo_per(interaction, "leveling_canali_sbloccati", pubblica=True), value=valore_canali, inline=False)

        righe_boost = _righe_boost_attivi(
            benefici_attivi(
                clan.guild_boost_exp_expires_at,
                clan.guild_boost_coin_expires_at,
                datetime.now(timezone.utc),
            ),
            lingua,
        )
        if righe_boost:
            embed.add_field(name=await testo_per(interaction, "leveling_boost_di_gilda", pubblica=True), value="\n".join(righe_boost), inline=False)

        movimenti = await guild_clan_repo.list_ledger(clan.id, limit=MOVIMENTI_IN_CLAN_INFO)
        if movimenti:
            embed.add_field(
                name=await testo_per(interaction, "leveling_ultimi_movimenti", pubblica=True),
                value="\n".join(_riga_movimento(m, lingua) for m in movimenti),
                inline=False,
            )

        file = await self._con_moneta(embed, interaction.guild.id)
        await interaction.response.send_message(embed=embed, file=file)

    @comando_di_gruppo(
        "monete-clan",
        nome="membri",
        descrizione="Mostra i membri di una gilda.",
    )
    @app_commands.describe(tag="Tag della gilda (facoltativo: la tua, se non specificato)")
    async def clan_membri(
        self,
        interaction: discord.Interaction,
        tag: app_commands.Range[str, TAG_MIN_LENGTH, TAG_MAX_LENGTH] | None = None,
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        if tag is not None:
            clan = await guild_clan_repo.get_clan_by_tag(guild.id, tag)
        else:
            clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)

        if clan is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_nessuna_gilda_trovata") if tag else await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"),
                ephemeral=True,
            )
            return

        membri = await guild_clan_repo.list_members(clan.id)
        lingua = await lingua_interazione(interaction)
        righe = [f"<@{m.user_id}> — {_nome_ruolo_gilda(m.role, lingua)}" for m in membri] or [t("leveling_clan_nessun_membro", lingua)]
        await invia_lista(
            interaction, t("leveling_clan_membri_titolo", lingua, tag=clan.tag, nome=clan.name), righe,
            discord.Color.blurple(), per_pagina=MEMBRI_PER_PAGINA,
        )

    @comando_di_gruppo(
        "monete-clan",
        nome="classifica",
        descrizione="Classifica delle gilde per XP (mensile o totale).",
    )
    @app_commands.describe(period="Questo mese o di sempre")
    @app_commands.choices(
        period=[
            app_commands.Choice(name="Questo mese", value="month"),
            app_commands.Choice(name="Di sempre", value="alltime"),
        ]
    )
    async def clan_classifica(
        self,
        interaction: discord.Interaction,
        period: app_commands.Choice[str] | None = None,
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        # Default: totale all-time (comportamento storico del
        # comando, invariato per chi lo usa senza specificare nulla).
        mensile = period is not None and period.value == "month"
        lingua = await lingua_interazione(interaction, pubblica=True)  # la classifica è pubblica

        if mensile:
            voci = await guild_clan_repo.get_monthly_clan_leaderboard(guild.id)
            if not voci:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_nessuna_gilda_ha_guadagnato_xp"),
                    ephemeral=True,
                )
                return
            righe = [
                f"**{i+1}.** [{c.tag}] {taglia(c.name, MAX_NOME_CLAN)} — {xp} XP"
                for i, (c, xp) in enumerate(voci)
            ]
            titolo = t("leveling_clan_classifica_mese", lingua)
        else:
            classifica = await guild_clan_repo.get_clan_leaderboard(guild.id)
            if not classifica:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_nessuna_gilda_in_questo_server"), ephemeral=True
                )
                return
            righe = [
                f"**{i+1}.** [{c.tag}] {taglia(c.name, MAX_NOME_CLAN)} — {c.total_xp} XP"
                for i, c in enumerate(classifica)
            ]
            titolo = t("leveling_clan_classifica_sempre", lingua)

        embed = discord.Embed(
            title=titolo, description="\n".join(righe), color=discord.Color.gold()
        )
        await interaction.response.send_message(embed=embed)


    @comando_di_gruppo(
        "admin-economia",
        nome="clan-set",
        descrizione="Imposta il canale dove annunciare la top 3 gilde del mese.",
        sottogruppo=SOTTOGRUPPI["admin-economia annunci"],
    )
    @app_commands.describe(channel="Canale dell'annuncio (la 'bacheca clan')")
    async def clan_bacheca_set(
        self, interaction: discord.Interaction, channel: discord.TextChannel
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        await clan_leaderboard_config_repo.set_channel(
            guild.id, channel.id, already_covered_period=clan_previous_period_key()
        )
        await interaction.response.send_message(
            await testo_per(interaction, "leveling_la_top_gilde_del_mese", mention=channel.mention),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-economia",
        nome="clan-off",
        descrizione="Disattiva l'annuncio automatico della top 3 gilde.",
        sottogruppo=SOTTOGRUPPI["admin-economia annunci"],
    )
    async def clan_bacheca_disable(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        if await clan_leaderboard_config_repo.disable(guild.id):
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_annuncio_della_top_gilde_disattivato"), ephemeral=True
            )
        else:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_annuncio_della_top_gilde_non"), ephemeral=True
            )

    @comando_di_gruppo(
        "monete-clan",
        nome="sciogli",
        descrizione="Sciogli la tua gilda.",
    )
    async def clan_sciogli(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        # LIM-25: più chiamate a Discord, quindi defer() per primo.
        await interaction.response.defer()

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return
        if clan.owner_id != interaction.user.id:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_solo_il_capo_clan_puo"), ephemeral=True
            )
            return

        categoria = None
        if clan.category_id is not None:
            categoria = guild.get_channel(clan.category_id)

        # Il Capo Clan è chi chiama il comando: si pulisce con l'oggetto
        # Member già in mano. Gli altri ufficiali (co-owner, Admin Clan)
        # perdono anche loro il ruolo condiviso; gli overwrite spariscono
        # con la categoria.
        await clear_member_clan_presence(guild, None, interaction.user)  # gli overwrite spariscono con la categoria
        altri = [
            socio for socio in await guild_clan_repo.list_members(clan.id)
            if socio.user_id != interaction.user.id
        ]
        await clear_clan_officers_presence(guild, None, altri)

        if categoria is not None:
            for canale in list(categoria.channels):
                try:
                    await canale.delete(reason=await motivo_registro(guild, "reg_leveling_gilda_sciolta", tag=clan.tag))
                except discord.HTTPException:
                    logger.warning("Impossibile eliminare il canale %s della gilda %s.", canale.id, clan.id)
            try:
                await categoria.delete(reason=await motivo_registro(guild, "reg_leveling_gilda_sciolta", tag=clan.tag))
            except discord.HTTPException:
                logger.warning("Impossibile eliminare la categoria della gilda %s.", clan.id)

        await guild_clan_repo.delete_clan(clan.id)
        await interaction.followup.send(
            await testo_per(interaction, "leveling_la_gilda_stata_sciolta", pubblica=True, name=clan.name),
            allowed_mentions=discord.AllowedMentions.none(),
        )

    @comando_di_gruppo(
        "monete-clan",
        nome="invita",
        descrizione="Invita un membro nella tua gilda.",
    )
    @app_commands.describe(membro="Il membro da invitare nella tua gilda")
    async def clan_invita(self, interaction: discord.Interaction, membro: discord.Member) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        # LIM-25: più chiamate a Discord, quindi defer() per primo.
        await interaction.response.defer()

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return

        chi_invita = await guild_clan_repo.get_member(clan.id, interaction.user.id)
        if chi_invita is None or chi_invita.role not in RUOLI_UFFICIALI:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_solo_il_capo_clan_il"), ephemeral=True
            )
            return

        if membro.bot:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_puoi_invitare_un_bot"), ephemeral=True
            )
            return

        if await guild_clan_repo.get_member_clan_in_guild(guild.id, membro.id) is not None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_fa_gia_parte_di_una", mention=membro.mention), ephemeral=True
            )
            return

        if await guild_clan_repo.count_members(clan.id) >= clan.max_members:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_la_gilda_ha_gia_raggiunto", max_members=clan.max_members), ephemeral=True
            )
            return

        # M 9.8: l'invitato entra solo se accetta. I controlli qui sopra
        # servono a dare subito un messaggio chiaro; quelli che contano
        # si rifanno dentro la scrittura quando preme "Accetta".
        scadenza = int(
            (datetime.now(timezone.utc) + timedelta(hours=VALIDITA_INVITO_ORE)).timestamp()
        )
        lingua = await lingua_interazione(interaction, pubblica=True)
        view = BaseView(timeout=None)
        view.add_item(BottoneInvitoClan("accetta", clan.id, membro.id, scadenza, lingua))
        view.add_item(BottoneInvitoClan("rifiuta", clan.id, membro.id, scadenza, lingua))
        await interaction.followup.send(
            await testo_per(interaction, "leveling_ti_invita_nella_gilda_invito", pubblica=True, mention=membro.mention, mention_2=interaction.user.mention, v3=taglia(clan.name, MAX_NOME_CLAN), tag=clan.tag, scadenza=scadenza),
            view=view,
            allowed_mentions=discord.AllowedMentions(users=[membro], roles=False, everyone=False),
        )

    @comando_di_gruppo(
        "monete-clan",
        nome="lascia",
        descrizione="Lascia la gilda di cui fai parte.",
    )
    async def clan_lascia(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        # LIM-25: ruoli e permessi sono più chiamate a Discord.
        await interaction.response.defer(ephemeral=True)

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return
        if clan.owner_id == interaction.user.id:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_il_capo_clan_non_puo"),
                ephemeral=True,
            )
            return

        await guild_clan_repo.remove_member(clan.id, interaction.user.id)

        categoria = guild.get_channel(clan.category_id) if clan.category_id is not None else None
        await clear_member_clan_presence(guild, categoria, interaction.user)

        await interaction.followup.send(
            await testo_per(interaction, "leveling_hai_lasciato_la_gilda", v1=taglia(clan.name, MAX_NOME_CLAN)), ephemeral=True
        )

    @comando_di_gruppo(
        "monete-clan",
        nome="espelli",
        descrizione="Espelli un membro dalla tua gilda.",
    )
    @app_commands.describe(membro="Il membro da espellere dalla tua gilda")
    async def clan_espelli(self, interaction: discord.Interaction, membro: discord.Member) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        # LIM-25: più chiamate a Discord, quindi defer() per primo.
        await interaction.response.defer()

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return

        chi_espelle = await guild_clan_repo.get_member(clan.id, interaction.user.id)
        if chi_espelle is None or chi_espelle.role not in RUOLI_UFFICIALI:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_solo_il_capo_clan_il_2"), ephemeral=True
            )
            return

        target = await guild_clan_repo.get_member(clan.id, membro.id)
        if target is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_fa_parte_della_tua", mention=membro.mention), ephemeral=True
            )
            return

        if membro.id == clan.owner_id:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_il_capo_clan_non_puo_2"),
                ephemeral=True,
            )
            return

        if chi_espelle.role == ROLE_ADMIN and target.role in (ROLE_ADMIN, ROLE_CO_OWNER):
            await interaction.followup.send(
                await testo_per(interaction, "leveling_un_admin_clan_non_puo"),
                ephemeral=True,
            )
            return

        await guild_clan_repo.remove_member(clan.id, membro.id)

        categoria = guild.get_channel(clan.category_id) if clan.category_id is not None else None
        await clear_member_clan_presence(guild, categoria, membro)

        await interaction.followup.send(
            await testo_per(interaction, "leveling_stato_espulso_da", pubblica=True, mention=membro.mention, name=clan.name),
            allowed_mentions=discord.AllowedMentions(users=[membro], roles=False, everyone=False),
        )

    @comando_di_gruppo(
        "monete-clan",
        nome="promuovi",
        descrizione="Cambia il ruolo di un membro della tua gilda.",
    )
    @app_commands.describe(membro="Il membro a cui cambiare ruolo", ruolo="Il nuovo ruolo da assegnare")
    async def clan_promuovi(
        self,
        interaction: discord.Interaction,
        membro: discord.Member,
        ruolo: Literal["co_owner", "admin", "mod", "member"],
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        # LIM-25: più chiamate a Discord, quindi defer() per primo.
        await interaction.response.defer()

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return

        if clan.owner_id != interaction.user.id:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_solo_il_capo_clan_puo_2"), ephemeral=True
            )
            return

        if membro.id == clan.owner_id:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_il_capo_clan_non_puo_3"), ephemeral=True
            )
            return

        target = await guild_clan_repo.get_member(clan.id, membro.id)
        if target is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_fa_parte_della_tua", mention=membro.mention), ephemeral=True
            )
            return

        tetti = {ROLE_ADMIN: MAX_ADMINS_PER_CLAN, ROLE_MOD: MAX_MODS_PER_CLAN}
        nomi_tetto = {ROLE_ADMIN: "leveling_ruolo_admin_clan", ROLE_MOD: "leveling_ruolo_mod_clan"}
        esito = await guild_clan_repo.set_member_role(
            clan.id, membro.id, ruolo, max_with_role=tetti.get(ruolo)
        )
        if esito == EsitoRuolo.TETTO_RAGGIUNTO:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_la_gilda_ha_gia_raggiunto_2", massimo=tetti[ruolo], ruolo=await testo_per(interaction, nomi_tetto[ruolo])),
                ephemeral=True,
            )
            return
        if esito == EsitoRuolo.NON_MEMBRO:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_fa_parte_della_tua", mention=membro.mention), ephemeral=True
            )
            return
        if esito == EsitoRuolo.CO_OWNER_GIA_PRESO:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_la_gilda_ha_gia_un"),
                ephemeral=True,
            )
            return

        categoria = guild.get_channel(clan.category_id) if clan.category_id is not None else None
        await ripara_gilda(guild, categoria)  # SC5-3: gilda fatta prima della correzione
        await sync_member_clan_role(guild, categoria, membro, ruolo)

        await interaction.followup.send(
            await testo_guild(interaction.guild, "leveling_e_ora_in", mention=membro.mention, ruolo=ruolo, name=clan.name)
        )

    @comando_di_gruppo(
        "monete-clan",
        nome="compra-canale",
        descrizione="Sblocca un nuovo canale extra per la tua gilda.",
    )
    @app_commands.describe(
        tipo="Tipo di canale da creare",
        nome="Nome del canale (facoltativo: generato dal tag della gilda se non specificato)",
    )
    async def clan_compra_canale(
        self,
        interaction: discord.Interaction,
        tipo: Literal["testuale", "vocale", "forum"],
        nome: app_commands.Range[str, 1, MAX_NOME_CANALE] | None = None,
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        # LIM-25: più chiamate a Discord, quindi defer() per primo.
        await interaction.response.defer()

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return

        chi_acquista = await guild_clan_repo.get_member(clan.id, interaction.user.id)
        if chi_acquista is None or chi_acquista.role not in RUOLI_UFFICIALI:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_solo_il_capo_clan_il_3"), ephemeral=True
            )
            return

        costo = next_channel_unlock_cost(clan.channels_unlocked)
        if costo is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_la_tua_gilda_ha_gia"), ephemeral=True
            )
            return

        ore_richieste = next_channel_voice_hours_requirement(clan.channels_unlocked)
        ore_accumulate = voice_ticks_to_hours(clan.total_voice_ticks)
        if ore_accumulate < ore_richieste:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_servono_ore_vocali_accumulate_dalla", ore_richieste=ore_richieste, ore_accumulate=ore_accumulate),
                ephemeral=True,
            )
            return

        if clan.treasury_balance < costo:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_la_tesoreria_della_gilda_non", costo=costo, treasury_balance=clan.treasury_balance),
                ephemeral=True,
            )
            return

        categoria = guild.get_channel(clan.category_id) if clan.category_id is not None else None
        if categoria is None:
            await interaction.followup.send(
                await testo_per(interaction, "leveling_la_categoria_della_tua_gilda"),
                ephemeral=True,
            )
            return
        await ripara_gilda(guild, categoria)  # SC5-3: gilda fatta prima della correzione

        # Prima l'addebito (una sola UPDATE con i controlli dentro),
        # poi il canale su Discord. Se un altro acquisto è arrivato un
        # attimo prima, questo non passa.
        if not await guild_clan_repo.unlock_channel(clan.id, clan.channels_unlocked, costo):
            await interaction.followup.send(
                await testo_per(interaction, "leveling_acquisto_non_andato_buon_fine"),
                ephemeral=True,
            )
            return

        nome_canale = (nome or t("leveling_clan_canale_nome", await lingua_server(guild.id), tag=clan.tag.lower(), n=clan.channels_unlocked + 1))[:100]
        motivo = taglia(await motivo_registro(guild, "reg_leveling_canale_extra_sbloccato_per_la", tag=clan.tag), LIMITE_MOTIVO)
        try:
            if tipo == "testuale":
                nuovo = await guild.create_text_channel(nome_canale, category=categoria, reason=motivo)
            elif tipo == "vocale":
                nuovo = await guild.create_voice_channel(nome_canale, category=categoria, reason=motivo)
            else:
                nuovo = await guild.create_forum(nome_canale, category=categoria, reason=motivo)
        except discord.HTTPException as errore:
            # Il canale non è nato: la spesa si annulla.
            await guild_clan_repo.refund_channel_unlock(clan.id, costo)
            if isinstance(errore, discord.Forbidden):
                chiave = "leveling_canale_senza_permessi_rimborso"
            else:
                chiave = "leveling_canale_fallito_rimborso"
            await interaction.followup.send(await testo_per(interaction, chiave, costo=costo), ephemeral=True)
            return

        # SC5-3: la gestione del canale comprato va a capo e ufficiali (sulla categoria non ce l'hanno).
        for socio in await guild_clan_repo.list_members(clan.id):
            if socio.role in RUOLI_UFFICIALI and (ufficiale := guild.get_member(socio.user_id)) is not None:
                await grant_officer_channel(nuovo, ufficiale)

        await interaction.followup.send(
            await testo_per(interaction, "leveling_nuovo_canale_sbloccato_per_spesi", pubblica=True, tipo=tipo, name=clan.name, costo=costo),
            allowed_mentions=discord.AllowedMentions.none(),
        )


    @comando_di_gruppo(
        "monete-clan",
        nome="dona",
        descrizione="Dona coin personali alla tesoreria della tua gilda.",
        sottogruppo=SOTTOGRUPPI["monete-clan tesoreria"],
    )
    @app_commands.describe(importo="Quante coin donare (dal tuo saldo personale)")
    async def clan_tesoreria_dona(
        self, interaction: discord.Interaction, importo: app_commands.Range[int, 1, 1_000_000_000]
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return

        nuovo_saldo = await guild_clan_repo.donate_from_member(
            guild.id, clan.id, interaction.user.id, importo
        )
        if nuovo_saldo is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_hai_abbastanza_coin_personali", importo=importo), ephemeral=True
            )
            return

        lingua = await lingua_interazione(interaction, pubblica=True)  # la donazione si vede nel canale
        messaggio = t("leveling_clan_dona_ok", lingua, importo=importo, nome=clan.name, saldo=nuovo_saldo)
        # La gilda diventa ufficiale dentro la donazione stessa (repository).
        if not clan.officialized and is_creation_deficit_covered(nuovo_saldo):
            messaggio += t("leveling_clan_deficit_coperto_tua", lingua)

        await interaction.response.send_message(messaggio)

    @comando_di_gruppo(
        "monete-clan",
        nome="trasferisci",
        descrizione="Trasferisci coin dalla tesoreria a un'altra TUA gilda (anche su un altro server).",
        sottogruppo=SOTTOGRUPPI["monete-clan tesoreria"],
    )
    @app_commands.describe(
        tag_destinazione="Tag dell'altra gilda di cui sei Capo Clan (anche su un server diverso)",
        importo="Quante coin trasferire dalla tesoreria di questa gilda",
    )
    async def clan_tesoreria_trasferisci(
        self,
        interaction: discord.Interaction,
        tag_destinazione: app_commands.Range[str, TAG_MIN_LENGTH, TAG_MAX_LENGTH],
        importo: app_commands.Range[int, 1, 1_000_000_000],
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return

        if clan.owner_id != interaction.user.id:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_solo_il_capo_clan_puo_3"),
                ephemeral=True,
            )
            return

        # L'UNICA condizione per un trasferimento tra tesorerie è lo
        # stesso owner — MAI lo stesso server: un Capo Clan può avere
        # una seconda gilda su un altro server con lo stesso bot, e
        # senza questo le coin di quella gilda resterebbero bloccate
        # per sempre nel server in cui sono state guadagnate.
        proprie_gilde = await guild_clan_repo.list_clans_owned_by(interaction.user.id)
        candidate = [c for c in proprie_gilde if c.tag == tag_destinazione and c.id != clan.id]

        if not candidate:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_sei_capo_clan_di", tag_destinazione=tag_destinazione),
                ephemeral=True,
            )
            return
        if len(candidate) > 1:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_hai_piu_di_una_gilda", tag_destinazione=tag_destinazione),
                ephemeral=True,
            )
            return

        destinazione = candidate[0]
        riuscito = await guild_clan_repo.transfer_between_treasuries(clan.id, destinazione.id, importo)
        if not riuscito:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_la_tesoreria_di_non_basta", name=clan.name, importo=importo, treasury_balance=clan.treasury_balance),
                ephemeral=True,
            )
            return

        lingua = await lingua_interazione(interaction, pubblica=True)
        nota_cross_server = (
            t("leveling_clan_su_altro_server", lingua) if destinazione.guild_id != guild.id else ""
        )
        messaggio = t(
            "leveling_clan_trasferite", lingua, importo=importo, nome=clan.name,
            destinazione=destinazione.name, nota=nota_cross_server,
        )
        # BUG-15: il trasferimento può aver coperto il debito di creazione.
        aggiornata = await guild_clan_repo.get_clan_by_tag(
            destinazione.guild_id, destinazione.tag
        )
        if aggiornata is not None and aggiornata.officialized and not destinazione.officialized:
            messaggio += t("leveling_clan_deficit_coperto_altra", lingua, nome=destinazione.name)
        await interaction.response.send_message(messaggio)


    @comando_di_gruppo(
        "monete-clan",
        nome="individuale",
        descrizione=f"Acquista un boost personale ×{BOOST_MULTIPLIER} per {BOOST_DURATION_HOURS}h sul tuo tick vocale di gilda.",
        sottogruppo=SOTTOGRUPPI["monete-clan boost"],
    )
    @app_commands.describe(tipo="Cosa raddoppia: exp, coin o entrambi (super)")
    @app_commands.choices(tipo=_scelte_boost(INDIVIDUAL_BOOST_COSTS))
    async def clan_boost_individuale(
        self, interaction: discord.Interaction, tipo: app_commands.Choice[str]
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return

        tipo_boost = _tipo_da_scelta(tipo)
        costo = INDIVIDUAL_BOOST_COSTS[tipo_boost]
        adesso = datetime.now(timezone.utc)
        esito = await guild_clan_repo.buy_member_boost(
            guild.id, clan.id, interaction.user.id, tipo_boost, adesso
        )
        if esito.stato is StatoBoost.NON_MEMBRO:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_fai_piu_parte_di"), ephemeral=True
            )
            return
        if esito.stato is StatoBoost.GIA_ATTIVO:
            attivi = dict(esito.attivi)
            await interaction.response.send_message(
                _testo_boost_gia_attivo(
                    esito.attivi, attivi.get(Beneficio.EXP), attivi.get(Beneficio.COIN),
                    adesso, True, await lingua_interazione(interaction),
                ),
                ephemeral=True,
            )
            return
        if esito.stato is not StatoBoost.ACQUISTATO:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_hai_abbastanza_coin_personali_2", costo=costo),
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            await testo_guild(interaction.guild, "leveling_boost_personale_attivo_sul_tuo", value=tipo_boost.value, boost_multiplier=BOOST_MULTIPLIER, name=clan.name, scadenza=int(esito.scadenza.timestamp()))
        )

    @comando_di_gruppo(
        "monete-clan",
        nome="gilda",
        descrizione=f"Acquista un boost ×{BOOST_MULTIPLIER} per {BOOST_DURATION_HOURS}h per TUTTI i membri, dalla tesoreria.",
        sottogruppo=SOTTOGRUPPI["monete-clan boost"],
    )
    @app_commands.describe(tipo="Cosa raddoppia: exp, coin o entrambi (super)")
    @app_commands.choices(tipo=_scelte_boost(GUILD_BOOST_COSTS))
    async def clan_boost_gilda(
        self, interaction: discord.Interaction, tipo: app_commands.Choice[str]
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        clan = await guild_clan_repo.get_member_clan_in_guild(guild.id, interaction.user.id)
        if clan is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_fai_parte_di_nessuna"), ephemeral=True
            )
            return

        chi_acquista = await guild_clan_repo.get_member(clan.id, interaction.user.id)
        if chi_acquista is None or chi_acquista.role not in RUOLI_UFFICIALI:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_solo_il_capo_clan_il_4"),
                ephemeral=True,
            )
            return

        tipo_boost = _tipo_da_scelta(tipo)
        costo = GUILD_BOOST_COSTS[tipo_boost]
        adesso = datetime.now(timezone.utc)
        esito = await guild_clan_repo.buy_guild_boost(clan.id, tipo_boost, adesso)
        if esito.stato is StatoBoost.ASSENTE:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_questa_gilda_non_esiste_piu"), ephemeral=True
            )
            return
        if esito.stato is StatoBoost.GIA_ATTIVO:
            attivi = dict(esito.attivi)
            await interaction.response.send_message(
                _testo_boost_gia_attivo(
                    esito.attivi, attivi.get(Beneficio.EXP), attivi.get(Beneficio.COIN),
                    adesso, False, await lingua_interazione(interaction),
                ),
                ephemeral=True,
            )
            return
        if esito.stato is not StatoBoost.ACQUISTATO:
            gilda_aggiornata = await guild_clan_repo.get_clan(clan.id)
            saldo = gilda_aggiornata.treasury_balance if gilda_aggiornata else clan.treasury_balance
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_la_tesoreria_della_gilda_non_2", costo=costo, saldo=saldo),
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            await testo_guild(interaction.guild, "leveling_boost_di_gilda_attivo_per", value=tipo_boost.value, boost_multiplier=BOOST_MULTIPLIER, name=clan.name, scadenza=int(esito.scadenza.timestamp()))
        )
