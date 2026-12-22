"""
cogs/utility/alias_comandi.py
=============================
Gli alias a prefisso: scrivere `!p ciao` nel canale fa lo stesso di `/music play ciao`, con gli stessi
controlli (D146, #167). Qui: l'ascolto dei messaggi e `/admin-bot alias` (aggiungi, togli, elenco, prefisso).
La logica è in `core/comandi/alias_servizio.py` (un solo punto, D16) e `core/comandi/alias_esecuzione.py`.
Funzioni coperte: #167, D146
Dipende da: core/comandi/alias_servizio.py, core/comandi/alias_esecuzione.py, core/comandi/custom_command_logic.py
"""

from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands

from core import alias_servizio as servizio
from core.alias_comandi import ELENCO_PER_PAGINA, MAX_SCELTE, MAX_LUNGHEZZA_PREFISSO, PREFISSO_PREDEFINITO, ErroreAlias, estrai_alias
from core.alias_esecuzione import esegui_alias
from core.command_access import Livello, autocomplete_protetto, richiedi
from core.command_groups import SOTTOGRUPPI, CogConGruppi, comando_di_gruppo
from core.i18n import testo_per
from core.repositories.custom_command_repo import custom_command_repo

logger = logging.getLogger("iyokai.alias")

MAX_PAGINE = 100


class AliasCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # ------------------------------------------------------------------
    # i messaggi
    # ------------------------------------------------------------------
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or message.webhook_id is not None or message.guild is None or not message.content:
            return
        if not isinstance(message.author, discord.Member):
            return
        trovato = estrai_alias(message.content, await servizio.prefissi_server(message.guild.id))
        if trovato is None:
            return
        nome, argomenti = trovato
        percorso = await servizio.risolvi(message.guild.id, nome)
        if percorso is None:
            return
        if await custom_command_repo.get_tag_o_alias(message.guild.id, nome) is not None:
            return  # un comando personalizzato con lo stesso nome vince: lo risponde il suo cog
        await esegui_alias(self.bot, message, percorso, argomenti)

    # ------------------------------------------------------------------
    # suggerimenti
    # ------------------------------------------------------------------
    @autocomplete_protetto(Livello.ADMIN)
    async def _suggerisci_percorsi(self, interaction: discord.Interaction, corrente: str) -> list[app_commands.Choice[str]]:
        cercato = corrente.strip().lower().lstrip("/")
        trovati = [(p, c) for p, c in servizio.percorsi_veri(self.bot.tree).items() if cercato in p.lower()]
        return [
            app_commands.Choice(name=f"{p} — {c.description}"[:100], value=p[:100])
            for p, c in sorted(trovati, key=lambda x: x[0])[:MAX_SCELTE]
        ]

    @autocomplete_protetto(Livello.ADMIN)
    async def _suggerisci_alias(self, interaction: discord.Interaction, corrente: str) -> list[app_commands.Choice[str]]:
        cercato = corrente.strip().lower()
        righe = [r for r in await servizio.elenco(interaction.guild.id) if cercato in r[0] and r[2] != "spento"]
        return [app_commands.Choice(name=f"{a} → {p}"[:100], value=a) for a, p, _ in righe[:MAX_SCELTE]]

    # ------------------------------------------------------------------
    # comandi
    # ------------------------------------------------------------------
    async def _errore(self, interaction: discord.Interaction, errore: ErroreAlias) -> None:
        await interaction.response.send_message(await testo_per(interaction, errore.chiave, **errore.valori), ephemeral=True)

    @comando_di_gruppo("admin-bot", nome="aggiungi", descrizione="Crea o cambia un alias: un nome breve per un comando.", sottogruppo=SOTTOGRUPPI["admin-bot alias"])
    @richiedi(Livello.ADMIN)
    @app_commands.describe(alias="Il nome breve, es. p (si scrive col prefisso: !p)", comando="Il comando vero, es. «music play»")
    @app_commands.autocomplete(comando=_suggerisci_percorsi)
    async def aggiungi(self, interaction: discord.Interaction, alias: app_commands.Range[str, 1, 16], comando: app_commands.Range[str, 1, 100]) -> None:
        try:
            nome = await servizio.imposta_alias(self.bot.tree, interaction.guild.id, alias, comando, interaction.user.id)
        except ErroreAlias as errore:
            await self._errore(interaction, errore)
            return
        percorso = (await servizio.risolvi(interaction.guild.id, nome)) or comando
        await interaction.response.send_message(
            await testo_per(interaction, "alias_aggiunto", alias=f"{PREFISSO_PREDEFINITO}{nome}", comando=percorso[:100]), ephemeral=True
        )

    @comando_di_gruppo("admin-bot", nome="togli", descrizione="Toglie un alias (uno di base si spegne soltanto qui).", sottogruppo=SOTTOGRUPPI["admin-bot alias"])
    @richiedi(Livello.ADMIN)
    @app_commands.describe(alias="L'alias da togliere (se era spento, torna acceso)")
    @app_commands.autocomplete(alias=_suggerisci_alias)
    async def togli(self, interaction: discord.Interaction, alias: app_commands.Range[str, 1, 16]) -> None:
        try:
            esito = await servizio.togli_alias(interaction.guild.id, alias, interaction.user.id)
        except ErroreAlias as errore:
            await self._errore(interaction, errore)
            return
        await interaction.response.send_message(
            await testo_per(interaction, f"alias_{esito}", alias=alias.strip().lower()[:16]), ephemeral=True
        )

    @comando_di_gruppo("admin-bot", nome="elenco", descrizione="Mostra gli alias del server.", sottogruppo=SOTTOGRUPPI["admin-bot alias"])
    @richiedi(Livello.ADMIN)
    @app_commands.describe(pagina="La pagina dell'elenco")
    async def elenco(self, interaction: discord.Interaction, pagina: app_commands.Range[int, 1, MAX_PAGINE] = 1) -> None:
        righe = await servizio.elenco(interaction.guild.id)
        pagine = max(1, -(-len(righe) // ELENCO_PER_PAGINA))
        pagina = min(pagina, pagine)
        pezzo = righe[(pagina - 1) * ELENCO_PER_PAGINA: pagina * ELENCO_PER_PAGINA]
        etichette = {
            "base": "",
            "server": await testo_per(interaction, "alias_origine_server"),
            "spento": await testo_per(interaction, "alias_origine_spento"),
        }
        linee = [
            f"`{PREFISSO_PREDEFINITO}{a}` → `{p or '—'}` {etichette[o]}".rstrip() for a, p, o in pezzo
        ]
        embed = discord.Embed(
            title=(await testo_per(interaction, "alias_elenco_titolo"))[:256],
            description=("\n".join(linee) or await testo_per(interaction, "alias_elenco_vuoto"))[:4000],
        )
        embed.set_footer(text=(await testo_per(interaction, "alias_elenco_piede", pagina=pagina, pagine=pagine, totale=len(righe)))[:2048])
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @comando_di_gruppo("admin-bot", nome="prefisso", descrizione="Mostra o aggiunge un prefisso a «!» per alias e comandi personalizzati.", sottogruppo=SOTTOGRUPPI["admin-bot alias"])
    @richiedi(Livello.ADMIN)
    @app_commands.describe(simbolo="Il prefisso in più (1-5 simboli, es. //). Vuoto = mostra quelli attuali", spegni="Sì = togli il prefisso in più (resta «!»)")
    async def prefisso(self, interaction: discord.Interaction, simbolo: app_commands.Range[str, 0, MAX_LUNGHEZZA_PREFISSO] = "", spegni: bool = False) -> None:
        """«!» vale sempre; qui si vede, si cambia o si toglie l'unico prefisso in più."""
        guild_id = interaction.guild.id
        if not simbolo and not spegni:
            extra = await servizio.prefisso_extra(guild_id)
            chiave = "alias_prefisso_attuale" if extra else "alias_prefisso_nessun_extra"
            await interaction.response.send_message(await testo_per(interaction, chiave, simbolo=extra or ""), ephemeral=True)
            return
        try:
            nuovo = await servizio.imposta_prefisso(guild_id, "" if spegni else simbolo)
        except ErroreAlias as errore:
            await self._errore(interaction, errore)
            return
        chiave = "alias_prefisso_salvato" if nuovo else "alias_prefisso_extra_tolto"
        await interaction.response.send_message(await testo_per(interaction, chiave, simbolo=nuovo or ""), ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AliasCog(bot))
