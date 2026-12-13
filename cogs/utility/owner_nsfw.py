"""
cogs/utility/owner_nsfw.py
==========================
`/owner nsfw stato|sblocca|correggi`: lo staff iYokai guarda, sblocca o corregge la dichiarazione d'età del bot NSFW.
Solo OWNER_ID; sblocco e correzione vogliono il motivo e restano nel registro (core/nsfw_eta.py). Nessuna data in chiaro nelle risposte.
Funzioni coperte: SPEC §16.10 (NF-23, D195)
Dipende da: core/nsfw_eta.py
"""

from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

from core import nsfw_eta
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.config import config
from core.i18n import testo_per
from cogs.ai._comune import taglia

SOTTOGRUPPO = ("nsfw", "Età del bot NSFW: stato, sblocco, correzione")
NESSUNA_MENZIONE = discord.AllowedMentions.none()


class OwnerNsfwCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def _solo_owner(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id == config.OWNER_ID:
            return True
        await interaction.response.send_message(await testo_per(interaction, "owner_solo_proprietario"), ephemeral=True)
        return False

    async def _rispondi(self, interaction: discord.Interaction, chiave: str, **valori) -> None:
        await interaction.response.send_message(
            await testo_per(interaction, chiave, **valori), ephemeral=True, allowed_mentions=NESSUNA_MENZIONE
        )

    @comando_di_gruppo("owner", nome="stato", descrizione="Stato della dichiarazione d'età di una persona.", sottogruppo=SOTTOGRUPPO)
    @app_commands.describe(utente="Persona da controllare")
    async def stato_cmd(self, interaction: discord.Interaction, utente: discord.User) -> None:
        if not await self._solo_owner(interaction):
            return
        riga = await nsfw_eta.scheda_di(utente.id)
        stato = await nsfw_eta.stato_di(utente.id)
        dichiarata = discord.utils.format_dt(riga["dichiarata_il"], "R") if riga and riga["dichiarata_il"] else "-"
        motivo = discord.utils.escape_mentions(discord.utils.escape_markdown(riga["motivo"] or "-")) if riga else "-"
        await self._rispondi(
            interaction, "owner_nsfw_stato", id=utente.id, stato=await testo_per(interaction, f"owner_nsfw_s_{stato}"),
            dichiarata=dichiarata, versione=(riga["versione_testo"] or "-") if riga else "-", motivo=taglia(motivo, 300),
        )

    @comando_di_gruppo("owner", nome="sblocca", descrizione="Sblocca una persona nel bot NSFW (motivo obbligatorio, registrato).", sottogruppo=SOTTOGRUPPO)
    @app_commands.describe(utente="Persona da sbloccare", motivo="Perché si sblocca (resta nel registro)")
    async def sblocca_cmd(self, interaction: discord.Interaction, utente: discord.User, motivo: app_commands.Range[str, 5, 512]) -> None:
        if not await self._solo_owner(interaction):
            return
        esito = await nsfw_eta.sblocca(utente.id, interaction.user.id, motivo)
        chiave = {"sbloccato": "owner_nsfw_sbloccato", "tolta": "owner_nsfw_tolta", "assente": "owner_nsfw_assente",
                  "data_minorenne": "owner_nsfw_data_minorenne"}.get(esito or "", "owner_nsfw_rifiutato")
        await self._rispondi(interaction, chiave, id=utente.id)

    @comando_di_gruppo("owner", nome="correggi", descrizione="Corregge la data di nascita dichiarata (prova nel motivo, registrato).", sottogruppo=SOTTOGRUPPO)
    @app_commands.describe(utente="Persona da correggere", data="Nuova data di nascita (AAAA-MM-GG)", motivo="Richiesta e prova (resta nel registro)")
    async def correggi_cmd(
        self, interaction: discord.Interaction, utente: discord.User, data: app_commands.Range[str, 10, 10],
        motivo: app_commands.Range[str, 5, 512],
    ) -> None:
        if not await self._solo_owner(interaction):
            return
        if nsfw_eta.leggi_data(data) is None:
            await self._rispondi(interaction, "owner_nsfw_data_non_valida")
            return
        esito = await nsfw_eta.correggi(utente.id, data, interaction.user.id, motivo)
        if esito is None:
            presente = await nsfw_eta.scheda_di(utente.id)
            await self._rispondi(interaction, "owner_nsfw_rifiutato" if presente else "owner_nsfw_assente", id=utente.id)
            return
        await self._rispondi(interaction, f"owner_nsfw_corretto_{esito}", id=utente.id)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(OwnerNsfwCog(bot))
