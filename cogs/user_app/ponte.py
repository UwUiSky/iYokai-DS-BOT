"""
cogs/user_app/ponte.py
======================
Comandi di iYokai App che servono il bot principale nel server (ponte, D154): `/canale riassumi|traduci|cerca|promemoria`.
Leggono la storia e scrivono nel canale tramite il bot (core/app/app_ponte.py): senza il bot principale nel server, o se
l'utente non può leggere il canale, rispondono che qui non si può. Valgono la politica dei comandi del server e le
regole AI del server. Le risposte sono private; con «pubblica» sono visibili a tutti e il testo che non entra nei
6 messaggi di un'interazione lo scrive il bot nel canale. Si carica solo sul client dell'app (core/app/user_app_bot.py).
Funzioni coperte: SPEC §B.2 (NF-36, #107)
Dipende da: core/app/app_ponte.py, core/app/user_app_ai.py, core/app/user_app_logic.py
"""

from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands

from cogs.user_app.messaggi import INSTALLAZIONE, link_messaggio, testo_del_messaggio
from cogs.user_app.personal import _lingua_di, consegna_in_dm
from core.app_ponte import (
    Ponte, bot_nel_server, leggi_ultimi, motivo_politica, ponte_per, pubblica, rispondi_lungo, testo_conversazione,
)
from core.duration_logic import format_duration, parse_duration
from core.i18n import lingua_interazione, t, testo_errore, testo_per
from core.scheduler import scheduler
from core.user_app_ai import chiedi_ai_app
from core.user_app_bot import e_istanza_app
from core.user_app_logic import AZIONE_PROMEMORIA_CANALE, MAX_PROMEMORIA, errore_durata, programma_promemoria
from core.user_app_messaggi import MAX_TESTO_AI, istruzioni_ai

logger = logging.getLogger("iyokai.user_app")

SOLO_SERVER = app_commands.AppCommandContext(guild=True)
MAX_TROVATI = 10
ATTESA_LETTURA = 15.0  # secondi tra due letture dello stesso utente: ogni lettura è una chiamata REST


class PonteCog(commands.Cog):
    canale = app_commands.Group(
        name="canale", description="Il bot iYokai legge o scrive nel canale per te (dove è nel server).",
        allowed_installs=INSTALLAZIONE, allowed_contexts=SOLO_SERVER,
    )

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # ---------------------------------------------------------------- controlli comuni
    async def _ponte(self, interaction: discord.Interaction, percorso: str) -> Ponte | None:
        """Il ponte se c'è e la politica del server lo ammette; altrimenti risponde e dà None."""
        ponte = await bot_nel_server(interaction)
        if ponte is None:
            await interaction.response.send_message(await testo_per(interaction, "app_ponte_serve"), ephemeral=True)
            return None
        motivo = await motivo_politica(ponte, percorso)
        if motivo:
            await interaction.response.send_message(await testo_per(interaction, motivo), ephemeral=True)
            return None
        return ponte

    async def _con_ai(
        self, interaction: discord.Interaction, ponte: Ponte, messaggi: int, pubblica_: bool, funzione: str, tipo: str,
    ) -> None:
        """Legge gli ultimi messaggi con il bot, li passa all'AI (regole AI del server) e risponde."""
        await interaction.response.defer(ephemeral=not pubblica_)
        lingua = await lingua_interazione(interaction)
        testo = testo_conversazione(list(reversed(await leggi_ultimi(ponte, messaggi))), MAX_TESTO_AI)
        if not testo:
            await interaction.followup.send(t("app_ponte_vuoto", lingua), ephemeral=not pubblica_)
            return
        risposta, motivo = await chiedi_ai_app(
            interaction.user.id, f"app_{funzione}_canale", tipo, testo, istruzioni_ai(funzione, lingua), lingua,
            guild_id=ponte.guild.id, channel_id=ponte.canale.id,
        )
        await rispondi_lungo(interaction, risposta or motivo or "", privata=not pubblica_, ponte=ponte)

    # ---------------------------------------------------------------- comandi
    @canale.command(name="riassumi", description="Riassume gli ultimi messaggi del canale.")
    @app_commands.describe(messaggi="Quanti messaggi leggere (5-100)", pubblica="Mostra la risposta a tutti nel canale")
    @app_commands.checks.cooldown(1, ATTESA_LETTURA)
    async def riassumi(
        self, interaction: discord.Interaction, messaggi: app_commands.Range[int, 5, 100] = 50, pubblica: bool = False
    ) -> None:
        ponte = await self._ponte(interaction, "canale riassumi")
        if ponte is not None:
            await self._con_ai(interaction, ponte, messaggi, pubblica, "riassumi", "testo")

    @canale.command(name="traduci", description="Traduce gli ultimi messaggi del canale nella tua lingua.")
    @app_commands.describe(messaggi="Quanti messaggi tradurre (2-20)", pubblica="Mostra la risposta a tutti nel canale")
    @app_commands.checks.cooldown(1, ATTESA_LETTURA)
    async def traduci(
        self, interaction: discord.Interaction, messaggi: app_commands.Range[int, 2, 20] = 10, pubblica: bool = False
    ) -> None:
        ponte = await self._ponte(interaction, "canale traduci")
        if ponte is not None:
            await self._con_ai(interaction, ponte, messaggi, pubblica, "traduci", "traduzione")

    @canale.command(name="cerca", description="Cerca un testo negli ultimi messaggi del canale.")
    @app_commands.describe(
        testo="Cosa cercare", messaggi="Quanti messaggi guardare (10-200)", pubblica="Mostra la risposta a tutti nel canale"
    )
    @app_commands.checks.cooldown(1, ATTESA_LETTURA)
    async def cerca(
        self, interaction: discord.Interaction, testo: app_commands.Range[str, 2, 100],
        messaggi: app_commands.Range[int, 10, 200] = 100, pubblica: bool = False,
    ) -> None:
        ponte = await self._ponte(interaction, "canale cerca")
        if ponte is None:
            return
        await interaction.response.defer(ephemeral=not pubblica)
        lingua = await lingua_interazione(interaction)
        cercato = testo.casefold()
        trovati = [m for m in await leggi_ultimi(ponte, messaggi) if cercato in testo_del_messaggio(m).casefold()]
        if not trovati:
            await interaction.followup.send(
                t("app_ponte_cerca_nessuno", lingua, testo=testo, n=messaggi)[:2000], ephemeral=not pubblica,
                allowed_mentions=discord.AllowedMentions.none(),
            )
            return
        righe = [
            f"**{m.author.display_name[:40]}**: {' '.join(testo_del_messaggio(m).split())[:120]} · "
            f"[{t('app_segnalibri_vai', lingua)}]({link_messaggio(ponte.guild.id, ponte.canale.id, m.id)})"
            for m in trovati[:MAX_TROVATI]
        ]
        embed = discord.Embed(
            title=t("app_ponte_cerca_titolo", lingua, testo=testo[:60], n=messaggi)[:256],
            description="\n".join(righe)[:4000], color=discord.Color.blurple(),
        )
        await interaction.followup.send(embed=embed, ephemeral=not pubblica)

    @canale.command(name="promemoria", description="Il bot scrive un promemoria in questo canale tra il tempo che scegli.")
    @app_commands.describe(durata="Tra quanto, es. 30m, 2h, 7d", testo="Cosa ricordare")
    async def promemoria(
        self, interaction: discord.Interaction, durata: app_commands.Range[str, 2, 10], testo: app_commands.Range[str, 1, 1500]
    ) -> None:
        ponte = await self._ponte(interaction, "canale promemoria")
        if ponte is None:
            return
        if not ponte.utente_scrive:  # il bot non scrive dove la persona non potrebbe
            await interaction.response.send_message(await testo_per(interaction, "app_ponte_scrivere_no"), ephemeral=True)
            return
        try:
            secondi = parse_duration(durata)
        except ValueError as exc:
            await interaction.response.send_message(testo_errore(exc, await lingua_interazione(interaction)), ephemeral=True)
            return
        errore = errore_durata(secondi, await lingua_interazione(interaction))
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return
        numero = await programma_promemoria(
            interaction.user.id, secondi, testo, scheduler, canale=(ponte.guild.id, ponte.canale.id)
        )
        if numero is None:
            await interaction.response.send_message(
                await testo_per(interaction, "app_promemoria_troppi", massimo=MAX_PROMEMORIA), ephemeral=True
            )
            return
        await interaction.response.send_message(
            await testo_per(interaction, "app_ponte_promemoria_creato", durata=format_duration(secondi), numero=numero),
            ephemeral=True,
        )

    # ---------------------------------------------------------------- consegna
    async def consegna(self, guild_id: int, user_id: int, payload: dict) -> None:
        """Handler dello scheduler: il bot scrive nel canale se può ancora (lui e la persona); altrimenti DM."""
        messaggio = payload.get("message", "…")
        ponte = await ponte_per(getattr(self.bot, "bot_principale", None), payload.get("guild_id"), payload.get("channel_id"), user_id)
        if ponte is not None and ponte.utente_scrive:
            testo = t("app_ponte_promemoria_consegna", await _lingua_di(user_id), utente=user_id, testo=messaggio)
            if await pubblica(ponte, testo, menziona=user_id):
                return
        logger.info("Promemoria nel canale non consegnato a %s: ripiego in DM.", user_id)
        await consegna_in_dm(self.bot, user_id, messaggio)


async def setup(bot: commands.Bot) -> None:
    """Solo sul client dell'app: il bot principale non riceve questi comandi."""
    if e_istanza_app(bot):
        cog = PonteCog(bot)
        scheduler.register_handler(AZIONE_PROMEMORIA_CANALE, cog.consegna)
        await bot.add_cog(cog)
