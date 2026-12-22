"""
core/moderazione/blacklist_tree.py
==================================
CommandTree personalizzata (SPEC.md §17.4/17.5) — il punto di innesto
scelto per bloccare GLOBALMENTE le interazioni di utenti/server in
blacklist, prima che qualunque comando (di qualunque cog) venga
eseguito. discord.py chiama interaction_check() su OGNI interazione
di slash command, prima del dispatch al comando specifico — un solo
punto, non serve ripetere il controllo in ogni singolo cog.

Verificato prima di scrivere questo file: sovrascrivere
interaction_check() richiede di SOTTOCLASSARE CommandTree e passare
tree_cls=... a commands.Bot(), non basta assegnare una funzione
all'istanza — l'implementazione di default in discord.py è pensata
per essere sovrascritta via ereditarietà.
Dopo la blacklist si applica la politica dei comandi del server
(core/comandi/command_policy.py: comando spento, canale non permesso, ruoli e utenti ignorati).
"""

from __future__ import annotations

import asyncio
import logging

import discord

from core.bot_stats import command_counter
from core.command_policy import valuta_interazione
from core.economia_sospensioni_view import rifiuta_se_sospeso
from core.i18n import testo_per
from core.risposte_server import applica_regole as applica_regole_risposte
from core.repositories.blacklist_repo import blacklist_repo

logger = logging.getLogger("iyokai.blacklist_tree")


from core.livelli_funzione import motivo_negato as motivo_negato_livello  # noqa: E402


# Discord accetta 15 menu del tasto destro per tipo (dal 03/03/2026, LIMITI.md §1.3); discord.py 2.7.1 ne conta ancora 5.
LIMITE_MENU_PER_TIPO = 15

# Discord vuole una risposta entro 3 secondi: ai controlli ne diamo 2,5.
TEMPO_MASSIMO_CONTROLLI = 2.5


class BlacklistAwareCommandTree(discord.app_commands.CommandTree):
    def add_command(self, command, /, *, guild=discord.utils.MISSING, guilds=discord.utils.MISSING, override=False):
        """Come quello di discord.py, ma i menu globali del tasto destro arrivano a 15 per tipo."""
        app_commands = discord.app_commands
        globale = guild is discord.utils.MISSING and guilds is discord.utils.MISSING
        if not (isinstance(command, app_commands.ContextMenu) and globale):
            return super().add_command(command, guild=guild, guilds=guilds, override=override)
        tipo = command.type.value
        chiave = (command.name, None, tipo)
        presente = chiave in self._context_menus
        if presente and not override:
            raise app_commands.CommandAlreadyRegistered(command.name, None)
        totale = sum(1 for _nome, g, t in self._context_menus if g is None and t == tipo)
        if totale + (0 if presente else 1) > LIMITE_MENU_PER_TIPO:
            raise app_commands.CommandLimitReached(guild_id=None, limit=LIMITE_MENU_PER_TIPO, type=command.type)
        self._context_menus[chiave] = command

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        """
        Discord vuole una risposta entro 3 secondi e questi controlli leggono il database fino a 6
        volte. Se il database è occupato si rifiuta con «riprova tra poco» dopo 2,5 secondi, invece
        di lasciare l'interazione senza risposta (il pool pieno durante un raid colpiva proprio i
        comandi di moderazione).
        """
        try:
            return await asyncio.wait_for(self._controlli(interaction), timeout=TEMPO_MASSIMO_CONTROLLI)
        except asyncio.TimeoutError:
            logger.warning("Controlli del comando oltre %.1f s: database occupato.", TEMPO_MASSIMO_CONTROLLI)
            try:
                if not interaction.response.is_done():
                    await interaction.response.send_message(await testo_per(interaction, "err_bot_occupato"), ephemeral=True)
            except discord.HTTPException:
                pass
            return False

    async def _controlli(self, interaction: discord.Interaction) -> bool:
        if await blacklist_repo.is_user_blacklisted(interaction.user.id):
            try:
                await interaction.response.send_message(
                    await testo_per(interaction, "bltree_bloccato"), ephemeral=True
                )
            except discord.HTTPException:
                pass
            return False

        if interaction.guild is not None and await blacklist_repo.is_guild_blacklisted(
            interaction.guild.id
        ):
            # Nessuna risposta: il server intero è in blacklist, non
            # ha senso rispondere a un singolo comando al suo interno
            # (il bot dovrebbe già essere uscito da tempo — vedi
            # on_guild_join in main.py — questo è solo un secondo
            # livello di difesa se per qualche motivo è ancora dentro).
            return False

        # CFG-008/009/010: comando spento, canale non permesso, utente o ruolo ignorato (core/comandi/command_policy.py).
        motivo = await valuta_interazione(interaction)
        if motivo is not None:
            try:
                await interaction.response.send_message(
                    await testo_per(interaction, motivo), ephemeral=True
                )
            except discord.HTTPException:
                pass
            return False

        # ECO-160: sospeso dal gioco dallo staff del server (solo i comandi di gioco).
        if await rifiuta_se_sospeso(interaction):
            return False

        # D57: livello di abbonamento della funzione (tutto gratuito finché l'owner non cambia i livelli).
        # Non vale per i completamenti: non possono rispondere con un messaggio, e chi non ha il livello deve
        # comunque vedere le scelte. Il rifiuto arriva quando lancia il comando.
        completamento = getattr(interaction, "type", None) is discord.InteractionType.autocomplete
        negato = None if completamento else await motivo_negato_livello(interaction)
        if negato is not None:
            try:
                await interaction.response.send_message(negato, ephemeral=True)
            except discord.HTTPException:
                pass
            return False

        # CFG-013/014/033: risposte private, cancellate dopo N secondi, colori del server (core/base/risposte_server.py).
        await applica_regole_risposte(interaction)

        # Contato qui, non con un hook "on_completion" dedicato: 
        # questa versione di discord.py non ne espone uno su
        # CommandTree. Conta i comandi CHE ARRIVANO al dispatch
        # (superano la blacklist), non necessariamente quelli che
        # completano senza errori — proxy ragionevole per "quanto è
        # attivo il bot", usato da /owner stats (SPEC.md §17.8).
        command_counter.record()
        return True
