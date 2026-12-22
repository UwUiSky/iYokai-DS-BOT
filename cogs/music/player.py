"""
cogs/music/player.py
====================
Il cog della musica (wavelink 3 + Lavalink), solo sul bot principale: i 5 bot musicali non hanno comandi. Qui restano avvio,
chiusura, controlli comuni e collegamento ai nodi; ogni argomento sta nel suo file: `_riproduci.py` (/music play e la scelta
del bot musicale), `_scelta_brani.py` (quali brani passano), `_coda.py`, `_controlli.py`, `_radio.py` (/owner-radio).
Il bot principale entra in vocale solo per la radio: tutto il resto va a uno dei 5 (core/musica/music_fleet.py).
Nodi (D10): ogni bot ha il suo nodo per ogni server Lavalink (core/musica/music_nodes.py); il nodo locale per ultimo.
La coda va avanti da sola con `player.autoplay = AutoPlayMode.partial`.
Funzioni coperte: SPEC §9 (catalogo MUS, #126), §14.19
"""

from __future__ import annotations

import asyncio
import functools
from collections.abc import Coroutine

import discord
from discord.ext import commands

from cogs.music._coda import ComandiCoda
from cogs.music._comune import logger, MODULE_MUSIC, crea_gestore_nodi, chiave_del_bot
from cogs.music._controlli import ComandiControllo
from cogs.music._radio import crea_cartella_locale, ComandiRadio
from cogs.music._riproduci import Riproduzione
from core.blocchi_deboli import BlocchiDeboli
from core.command_groups import CogConGruppi
from core.config import config
from core.database import db
from core.i18n import testo_per
from core.music_dj_logic import VotiSalto, e_privilegiato
from core.music_fleet import handle_worker_voice_update
from core.music_nodes import MAIN_KEY, MusicNodeManager
from core.music_settings_logic import load_music_settings
from core.music_sorveglianza import avvia_sorveglianza
from core.premium import PremiumModule, registry


class MusicCog(Riproduzione, ComandiControllo, ComandiCoda, ComandiRadio, CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.voti_salto: dict[tuple[int, int], VotiSalto] = {}  # MUS-052, per (server, canale)
        # Task lanciati senza aspettarli. asyncio tiene solo un
        # riferimento debole ai task: senza questo insieme Python
        # potrebbe eliminarli prima che finiscano.
        self.task_in_background: set[asyncio.Task] = set()
        # Server in cui la radio si sta avviando (comando o ingresso del
        # bot in vocale): evita un secondo avvio dallo stesso evento.
        self._radio_in_avvio: set[int] = set()
        self._lock_canali = BlocchiDeboli()

    async def cog_load(self) -> None:
        await super().cog_load()
        crea_cartella_locale()

    async def cog_unload(self) -> None:
        await super().cog_unload()
        # Dopo una ricarica non devono restare né i giri né gli ascoltatori del vecchio gestore (niente doppio gestore).
        task_connessione = getattr(self, "task_connessione", None)
        if task_connessione is not None:
            task_connessione.cancel()
        for giro in getattr(self.bot, "music_giri", []):
            giro.cancel()
        for bersaglio, funzione, evento in getattr(self.bot, "music_ascolti", []):
            bersaglio.remove_listener(funzione, evento)
        self.bot.music_giri, self.bot.music_ascolti = [], []
        gestore: MusicNodeManager | None = getattr(self.bot, "music_nodes", None)
        if gestore is not None:
            await gestore.close()  # M 8.2: chiusura del Pool allo spegnimento

    def avvia_in_background(self, coroutine: Coroutine) -> asyncio.Task:
        """Lancia un task e ne tiene il riferimento finché non finisce."""
        task = asyncio.create_task(coroutine)
        self.task_in_background.add(task)
        task.add_done_callback(self.task_in_background.discard)
        return task

    # ================================================================
    # Controlli condivisi e instradamento verso il worker giusto
    # ================================================================
    @staticmethod
    def ascoltatori_umani(canale) -> list[int]:
        """Gli id delle persone (non bot) nel canale vocale."""
        return [m.id for m in getattr(canale, "members", []) if not getattr(m, "bot", False)]

    @staticmethod
    def _e_staff(utente) -> bool:
        permessi = getattr(utente, "guild_permissions", None)
        return bool(permessi and permessi.manage_guild)

    async def privilegi(self, interaction: discord.Interaction, impostazioni=None) -> bool:
        """MUS-051: vero se l'utente è DJ, staff o da solo nel canale con il bot (un solo punto)."""
        impostazioni = impostazioni or await load_music_settings(db, interaction.guild.id)
        utente = interaction.user
        canale = getattr(getattr(utente, "voice", None), "channel", None)
        ruoli = [r.id for r in getattr(utente, "roles", [])]
        return e_privilegiato(
            impostazioni, utente.id, ruoli, self._e_staff(utente), self.ascoltatori_umani(canale)
        )

    async def _gate_dj(self, interaction: discord.Interaction) -> bool:
        """MUS-051: con la modalità DJ accesa solo i privilegiati comandano; se no risponde e dà False."""
        impostazioni = await load_music_settings(db, interaction.guild.id)
        if not impostazioni.dj_mode or await self.privilegi(interaction, impostazioni):
            return True
        await interaction.response.send_message(
            await testo_per(interaction, "music_dj_solo_dj"), ephemeral=True
        )
        return False

    async def controlli_base(self, interaction: discord.Interaction, dj: bool = False) -> bool:
        """
        Vero se l'utente può usare i comandi musicali qui: dentro un
        server, con il modulo attivo, in un canale vocale. Condiviso
        da tutti i comandi che agiscono su una riproduzione — non
        duplicato in ognuno.
        """
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return False

        if not await db.is_module_active_for_guild(guild.id, MODULE_MUSIC):
            await interaction.response.send_message(
                await testo_per(interaction, "ping_questo_modulo_non_attivo_su"),
                ephemeral=True,
            )
            return False

        if not isinstance(interaction.user, discord.Member) or interaction.user.voice is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_devi_essere_in_un_canale"), ephemeral=True
            )
            return False

        if dj and not await self._gate_dj(interaction):  # MUS-051: comandi che cambiano coda o player
            return False
        return True


async def setup(bot: commands.Bot) -> None:
    registry.register(
        PremiumModule(
            name=MODULE_MUSIC,
            display_name="Music",
            category="music",
            description="Riproduzione musicale via Lavalink (play, coda, controlli, multi-istanza).",
            premium_capable=False,
        )
    )
    cog = MusicCog(bot)
    # I nodi si creano e si collegano in background (un task per nodo,
    # M 8.2): setup() ritorna subito anche se Lavalink è irraggiungibile.
    bot.music_nodes = crea_gestore_nodi()
    await bot.add_cog(cog)
    cog.task_connessione = cog.avvia_in_background(_connetti_lavalink_in_background(bot))


async def _connetti_lavalink_in_background(bot: commands.Bot) -> None:
    """
    D10: un nodo per ogni bot (principale + 5 worker) e per ogni server
    Lavalink. Ogni nodo ha un task suo con tentativi limitati: un nodo
    morto non blocca gli altri (M 8.2). I task li tiene il gestore e li
    ferma `cog_unload`.
    """
    gestore: MusicNodeManager = bot.music_nodes
    bot.music_ascolti = []  # (bot, funzione, evento): li toglie cog_unload

    def ascolta(bersaglio, funzione, evento: str) -> None:
        bersaglio.add_listener(funzione, evento)
        bot.music_ascolti.append((bersaglio, funzione, evento))

    try:
        task_principale = gestore.avvia(bot, MAIN_KEY)
        flotta = getattr(bot, "music_fleet", None)
        # Lavalink caduto o riavviato: wavelink smette dopo i suoi tentativi e questo evento
        # lo fa ripartire da solo (C7). Il controllo periodico fa da rete di sicurezza.
        ascolta(bot, gestore.su_nodo_disconnesso, "on_wavelink_node_disconnected")
        ascolta(bot, gestore.su_nodo_pronto, "on_wavelink_node_ready")
        for worker in getattr(flotta, "worker_bots", []):
            gestore.avvia(worker, chiave_del_bot(worker))
            ascolta(worker, functools.partial(_su_voce_del_worker, flotta, worker), "on_voice_state_update")
            ascolta(worker, gestore.su_nodo_disconnesso, "on_wavelink_node_disconnected")
            ascolta(worker, gestore.su_nodo_pronto, "on_wavelink_node_ready")
        bot.music_giri = avvia_sorveglianza(bot, gestore, flotta)
        await avvisa_se_manca_il_nodo_locale(gestore, task_principale)
    except Exception:
        logger.exception(
            "Avvio dei nodi Lavalink interrotto in modo inatteso — "
            "Music resterà non funzionante finché un nodo non sarà raggiungibile."
        )


async def _su_voce_del_worker(flotta, worker, member, before, after) -> None:
    await handle_worker_voice_update(flotta, worker, member, before, after)


ATTESA_AVVISO_NODO_LOCALE = 60.0  # secondi


async def avvisa_se_manca_il_nodo_locale(
    gestore: MusicNodeManager, task_principale, attesa: float = ATTESA_AVVISO_NODO_LOCALE
) -> None:
    """
    #45/#47: con la cartella inediti impostata, il nodo locale serve — se
    non è collegato dopo `attesa` secondi, WARNING. L'attesa è limitata: i
    task di collegamento riprovano all'infinito (in background, a parte) e
    non vanno mai aspettati fino in fondo; qui non vengono cancellati.
    """
    if not config.MAIN_RADIO_LOCAL_FOLDER:
        return
    if task_principale:
        await asyncio.wait(task_principale, timeout=attesa)
    if gestore.locale_di(MAIN_KEY) is None:
        logger.warning(
            "MAIN_RADIO_LOCAL_FOLDER è impostata ma il nodo Lavalink locale non è collegato "
            "(o è sotto la 4.2.0): i brani inediti della radio non si potranno suonare. "
            "Vedi deploy/lavalink/README.md."
        )
