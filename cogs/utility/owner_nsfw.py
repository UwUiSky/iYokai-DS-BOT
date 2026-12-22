"""
cogs/utility/owner_nsfw.py
==========================
`/owner nsfw azione:stato|sblocca|correggi`: lo staff iYokai guarda, sblocca o corregge la dichiarazione d'età del bot NSFW.
Solo OWNER_ID; sblocco e correzione vogliono il motivo e restano nel registro (core/nsfw/nsfw_eta.py). Nessuna data in chiaro nelle risposte.
Funzioni coperte: SPEC §16.10 (NF-23, D195)
Dipende da: core/nsfw/nsfw_eta.py
"""

from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

from core import nsfw_eta
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.config import config
from core.i18n import testo_per
from core import owner_totp
from core.owner_totp import CodiceTotp
from cogs.ai._comune import taglia

NESSUNA_MENZIONE = discord.AllowedMentions.none()
AZIONI = [
    app_commands.Choice(name="Stato", value="stato"),
    app_commands.Choice(name="Sblocca", value="sblocca"),
    app_commands.Choice(name="Correggi", value="correggi"),
]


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

    @comando_di_gruppo("owner", nome="nsfw", descrizione="Età del bot NSFW: stato, sblocco, correzione")
    @app_commands.describe(
        azione="Stato, sblocco o correzione",
        utente="Persona interessata",
        motivo="Motivo (per sbloccare e correggere)",
        data="Nuova data di nascita (AAAA-MM-GG)", codice="Codice TOTP"
    )
    @app_commands.choices(azione=AZIONI)
    async def nsfw_cmd(
        self, interaction: discord.Interaction, azione: app_commands.Choice[str], utente: discord.User,
        motivo: app_commands.Range[str, 5, 512] | None = None, data: app_commands.Range[str, 10, 10] | None = None, codice: CodiceTotp | None = None,
    ) -> None:
        if not await self._solo_owner(interaction):
            return
        if not await owner_totp.richiedi(interaction, codice):
            return
        if azione.value == "stato":
            await self._stato(interaction, utente)
        elif motivo is None:
            await self._rispondi(interaction, "owner_nsfw_rifiutato")
        elif azione.value == "sblocca":
            await self._sblocca(interaction, utente, motivo)
        else:
            await self._correggi(interaction, utente, data, motivo)

    async def _stato(self, interaction: discord.Interaction, utente: discord.User) -> None:
        riga = await nsfw_eta.scheda_di(utente.id)
        stato = await nsfw_eta.stato_di(utente.id)
        dichiarata = discord.utils.format_dt(riga["dichiarata_il"], "R") if riga and riga["dichiarata_il"] else "-"
        motivo = discord.utils.escape_mentions(discord.utils.escape_markdown(riga["motivo"] or "-")) if riga else "-"
        await self._rispondi(
            interaction, "owner_nsfw_stato", id=utente.id, stato=await testo_per(interaction, f"owner_nsfw_s_{stato}"),
            dichiarata=dichiarata, versione=(riga["versione_testo"] or "-") if riga else "-", motivo=taglia(motivo, 300),
        )

    async def _sblocca(self, interaction: discord.Interaction, utente: discord.User, motivo: str) -> None:
        esito = await nsfw_eta.sblocca(utente.id, interaction.user.id, motivo)
        chiave = {"sbloccato": "owner_nsfw_sbloccato", "tolta": "owner_nsfw_tolta", "assente": "owner_nsfw_assente",
                  "data_minorenne": "owner_nsfw_data_minorenne"}.get(esito or "", "owner_nsfw_rifiutato")
        await self._rispondi(interaction, chiave, id=utente.id)

    async def _correggi(self, interaction: discord.Interaction, utente: discord.User, data: str | None, motivo: str) -> None:
        if data is None or nsfw_eta.leggi_data(data) is None:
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
