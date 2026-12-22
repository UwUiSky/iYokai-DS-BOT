"""
cogs/music/player.py
=======================
Music (SPEC.md §9), via wavelink 3.x + Lavalink. Caricato SOLO sul
bot principale — le 5 istanze worker (core/musica/music_worker_bot.py) non
hanno nessun comando proprio, esistono solo per avere una propria
connessione voce.

Architettura chiarita dall'utente: un solo punto di ingresso comandi
(qui, sul bot principale). Per /music play e i comandi che agiscono su una
riproduzione, il bot principale non entra MAI in vocale lui stesso —
instrada verso una delle 5 istanze worker tramite core/musica/music_fleet.py
(quella già assegnata a questo server, o la prima libera). Il bot
principale entra in vocale SOLO per /owner-radio (streaming 24/7
dalla playlist personale dell'utente) — un comando completamente
separato dal resto.

Nodi Lavalink (D10, F2): ogni bot (principale + 5 worker) ha il SUO
nodo per ogni server Lavalink (core/musica/music_nodes.py): un nodo è legato a
un solo utente bot. Nodi pubblici solo da LAVALINK_NODES (.env), nodo
locale/self-hostato per ultimo; ogni player nasce sul nodo del suo bot
(`wavelink.Player(nodes=[nodo])`) e la ricerca usa quel nodo.

wavelink gestisce da solo l'avanzamento automatico della coda
(player.autoplay = AutoPlayMode.partial, impostato a ogni nuova
connessione) — verificato nel sorgente di wavelink prima di scrivere
questo file: wavelink/websocket.py chiama player._auto_play_event()
DIRETTAMENTE come metodo Python sul player, non tramite il sistema
di listener di discord.py, quindi funziona correttamente per ogni
player indipendentemente da quale dei 6 bot lo possiede — non serve
un listener on_wavelink_track_end duplicato su ognuno dei 6 client.

Limite onesto, dichiarato qui perché vale per l'intero file: non è
possibile testare in questo ambiente una connessione vera a un nodo
Lavalink, al gateway voce di Discord, né avviare per davvero 6
client Discord concorrenti (servono 6 token veri). I test coprono
quello che è verificabile senza — i controlli di guardia, il
routing verso il worker giusto (con bot finti), la logica pura. Il
resto va verificato una volta distribuito, con le credenziali vere.

Radio con la voce di Yokai (SPEC §14.19 passo 5): sul nodo locale, con voce accesa e interruttore `radio`, la coda della
radio riceve prima di ogni brano un clip «Ora in onda» e ogni 4 brani una sigla (file in cache, core/musica/voce_radio.py).

Annuncio vocale prima dei brani (D203, #142): `core/musica/music_annuncio.py`; /skip, voto, salta-a, previous e subito lo rifiutano.

Funzioni coperte: SPEC §9 (catalogo MUS, #126), tra cui la coda: /music coda; MUS-043 (/music coda mostra file:)
(cerca, salta, pulisci), coda equa (impostazione) e mescola fisso.
"""

# M 8.1-8.8, 8.11, 8.14-8.17 fatti qui. Canale richieste e playlist (NF-19)
# in cogs/music/request_channel.py e cogs/music/playlist.py; effetti sonori
# (NF-35) in cogs/fun/soundboard.py: usano MusicCog.accoda e i controlli comuni.

from __future__ import annotations

import io
import asyncio
import functools
import logging
import random
from dataclasses import dataclass
from urllib.parse import urlparse
from collections.abc import Coroutine
from datetime import datetime, timezone
from pathlib import Path

import discord
import wavelink
from discord import app_commands
from discord.ext import commands

from core import music_sources as fonti_musicali
from core.command_groups import CogConGruppi, comando_di_gruppo, SOTTOGRUPPI
from core.config import config
from core.voce_radio import RadioVoce, voce_della_radio
from core.firma_audio import link_audio_vero
from core.music_annuncio import annunci_accesi, prepara_annuncio, server_puo_saltare
from core.database import db
from core.i18n import lingua_interazione, lingua_risposta, t, t as testo_tradotto, testo_guild, testo_per
from core.main_radio_logic import (
    RadioTrackInfo,
    compute_current_position,
    next_track_index,
)
from core.music_announce_logic import copertina_sicura
from core.repositories.music_playlist_repo import music_saved_queue_repo
from core.music_dj_logic import VotiSalto, e_privilegiato
from core.music_fleet import MusicFleet, handle_worker_voice_update
from core.music_logic import (
    EMBED_DESCRIPTION_LIMIT,
    MAX_PLAYLIST_TRACKS,
    MSG_QUERY_RIFIUTATA,
    msg_tempo_scaduto,
    QUERY_RIFIUTATA,
    QUERY_SPOTIFY,
    QUERY_TESTO,
    LavalinkNodeConfig,
    build_progress_bar,
    build_queue_display,
    posti_in_coda,
    tetto_coda,
    classify_query,
    format_duration,
    is_safe_local_filename,
    is_spotify_query,
    local_identifier,
    local_path_for_node,
    local_path_from_identifier,
    paginate_lines,
    parse_lavalink_nodes,
    truncate_playlist_tracks,
    truncate_title,
    voice_join_problem,
)
from core.music_nodes import MAIN_KEY, MusicNodeManager, worker_key
from core.music_sorveglianza import avvia_sorveglianza
from core.music_queue_logic import coda_come_testo
from core.music_queue_logic import (
    MAX_HISTORY_SHOWN,
    corrente_reale,
    e_annuncio,
    format_share,
    own_shuffle_order,
    fair_order,
    find_in_queue,
    indici_da_saltare,
    indici_di_assenti,
    previous_track_position,
    requester_of,
    share_by_user,
    testo_annuncio,
)
from core.music_radio_view import RadioListView, pagina_embed
from core.music_request_logic import allegato_audio
from core.music_capitoli_fonti import candidato as video_con_elenco_possibile, voci_del_video
from core.music_capitoli_logic import video_troppo_lungo
from core.music_capitoli_player import PlayerCapitoli, brani_da_voci
from core.music_capitoli_view import CapitoliView
from core.music_paese_logic import paese_effettivo, togli_non_disponibili
from core.music_spotify_mercati import arricchisci as paesi_spotify
from core.music_settings_logic import (
    channel_not_allowed,
    clamp_volume,
    idle_seconds,
    load_music_settings,
    msg_brano_troppo_lungo,
    preferisci_solo_audio,
    site_not_allowed,
    title_blocked,
    track_too_long,
)
from core.premium import PremiumModule, guild_has_premium_access, registry
from core.music_indovina_logic import in_gioco
from core.music_jukebox_logic import Esito, esegui_con_addebito
from core.repositories.main_radio_repo import main_radio_repo
from core.repositories.music_jukebox_repo import music_jukebox_repo
from core.safe_http import url_e_sicuro
from core.blocchi_deboli import BlocchiDeboli
from core import owner_totp
from core.owner_totp import CodiceTotp

logger = logging.getLogger("iyokai.music")

MODULE_MUSIC = "music"

# Sotto-gruppi di /music e di /owner (un solo livello).
SG_LOOP = ("loop", "Ripete la traccia corrente o l'intera coda.")
SG_VOLUME = ("volume", "Controlla il volume della riproduzione (0-200, come Discord).")
# Brani suonati in un canale vuoto prima di uscire (valore predefinito di wavelink).
CANALE_VUOTO_BRANI_DEFAULT = 3

SG_CODA = SOTTOGRUPPI["music coda"]
SG_NONSTOP = ("nonstop", "Riproduzione continua in loop sulla sessione musicale attiva.")
RADIO = ("radio", "Radio 24/7 condivisa del bot")


# Scelte fisse di /music play (6, il tetto è 25): le fonti spente rispondono con un messaggio.
SCELTE_FONTE = [
    app_commands.Choice(name=fonti_musicali.FONTI[nome].etichetta, value=nome)
    for nome in fonti_musicali.FONTI_DI_RICERCA
]

# Chiavi dei due messaggi: si traducono dove si mostrano (nella lingua di chi ha usato il comando).
MSG_ALTRO_CANALE = "music_player_il_music_bot_e_in_un_altro_canale"
MSG_NESSUN_NODO = "music_player_nessun_nodo_lavalink"


def crea_gestore_nodi() -> MusicNodeManager:
    """
    Nodi pubblici SOLO da LAVALINK_NODES (.env) — nel codice non ce n'è
    nessuno (LIM-54) — e il nodo locale/self-hostato (LAVALINK_HOST/
    PORT/PASSWORD), che nella scelta viene sempre per ultimo (LIM-42).
    """
    pubblici = parse_lavalink_nodes(config.LAVALINK_NODES)
    locale = LavalinkNodeConfig(
        uri=f"http://{config.LAVALINK_HOST}:{config.LAVALINK_PORT}",
        password=config.LAVALINK_PASSWORD,
    )
    return MusicNodeManager(pubblici, locale)


def chiave_del_bot(bot) -> str:
    """'main' per il bot principale, 'w<N>' per il worker N."""
    indice = getattr(bot, "worker_index", None)
    return worker_key(indice) if isinstance(indice, int) else MAIN_KEY


def _troppo_lungo(traccia, impostazioni) -> bool:
    return track_too_long(
        getattr(traccia, "length", 0), impostazioni, getattr(traccia, "is_stream", False)
    )


def crea_cartella_locale() -> None:
    """M 8.4 / #45: la cartella degli inediti viene creata se manca."""
    if not config.MAIN_RADIO_LOCAL_FOLDER:
        return
    try:
        Path(config.MAIN_RADIO_LOCAL_FOLDER).mkdir(parents=True, exist_ok=True)
    except OSError:
        logger.warning("Impossibile creare la cartella inediti della radio.", exc_info=True)



def _nome_dentro_cartella(cartella: str, nome: str) -> bool:
    """SEC-5 / #45: nome di file semplice e percorso risolto DENTRO la cartella. Legge il disco: si chiama in un thread (#150)."""
    radice = Path(cartella).resolve()
    return is_safe_local_filename(nome) and (radice / nome).resolve().is_relative_to(radice)


def _link_spotify(testo: str) -> bool:
    """Vero solo per un link https il cui host è davvero open.spotify.com (non basta che il testo lo contenga)."""
    from urllib.parse import urlsplit

    try:
        parti = urlsplit(testo.strip())
    except ValueError:
        return False
    return parti.scheme == "https" and (parti.hostname or "").lower() == "open.spotify.com"


class _PlayFermato(Exception):
    """Il brano non parte: il testo, già nella lingua di chi ha chiesto, dice perché."""


@dataclass
class _Scelta:
    """I brani che passano le regole del server e quanti ne sono rimasti fuori."""

    tracce: list
    playlist: wavelink.Playlist | None = None
    paese: str | None = None
    fuori_paese: int = 0
    oltre_8_ore: int = 0
    non_ammesse: int = 0  # troppo lunghe o con parole vietate

    def messaggio_aggiunta(self, impostazioni, lingua: str) -> str:
        if self.playlist is None:
            traccia = self.tracce[0]
            return testo_tradotto(
                "music_player_aggiunta_alla_coda", lingua,
                titolo=truncate_title(traccia.title, 200), durata=format_duration(traccia.length),
            )
        nome, totali = truncate_title(self.playlist.name, 200), len(self.playlist)
        if totali > MAX_PLAYLIST_TRACKS:
            return testo_tradotto(
                "music_player_aggiunta_la_playlist_tracce_su", lingua, nome=nome,
                max_playlist_tracks=MAX_PLAYLIST_TRACKS, tracce_totali=totali,
            )
        testo = testo_tradotto("music_player_aggiunta_la_playlist_tracce_alla", lingua, nome=nome, tracce_totali=totali)
        if self.non_ammesse:
            chiave = (
                "music_player_non_ammesse_dalle_regole_del" if impostazioni.banned_words
                else "music_player_oltre_la_durata_massima_non"
            )
            testo += testo_tradotto(chiave, lingua, scartate_lunghe=self.non_ammesse)
        return testo


async def _scegli_brani(risultati, impostazioni, lingua: str) -> _Scelta:
    paese = paese_effettivo(impostazioni.search_country)
    if isinstance(risultati, wavelink.Playlist):
        return await _scegli_da_playlist(risultati, impostazioni, paese, lingua)
    fuori_paese = 0
    if paese:  # MUS-015: via i brani che la fonte dice non ascoltabili nel paese del server (senza dato passano).
        await paesi_spotify(risultati, paese)  # Spotify: i paesi dalla Web API, se ci sono le chiavi (D131)
        risultati, fuori_paese = togli_non_disponibili(list(risultati), paese)
        if not risultati:
            raise _PlayFermato(testo_tradotto("music_paese_nessun_brano", lingua, paese=paese))
    traccia = risultati[0]
    if title_blocked(traccia.title, impostazioni):  # MUS-062
        raise _PlayFermato(testo_tradotto("music_player_questo_brano_contiene_parole_non", lingua))
    if _oltre_8_ore(traccia):
        raise _PlayFermato(testo_tradotto(
            "music_video_troppo_lungo", lingua,
            titolo=truncate_title(traccia.title, 150), durata=format_duration(traccia.length),
        ))
    if _troppo_lungo(traccia, impostazioni):  # MUS-044
        raise _PlayFermato(msg_brano_troppo_lungo(traccia.title, traccia.length, impostazioni, lingua))
    return _Scelta([traccia], paese=paese, fuori_paese=fuori_paese)


async def _scegli_da_playlist(playlist, impostazioni, paese, lingua: str) -> _Scelta:
    da_filtrare = truncate_playlist_tracks(playlist, MAX_PLAYLIST_TRACKS)
    await paesi_spotify(da_filtrare, paese)
    nel_paese, fuori_paese = togli_non_disponibili(da_filtrare, paese)
    candidate = [traccia for traccia in nel_paese if not _oltre_8_ore(traccia)]
    oltre_8_ore = len(nel_paese) - len(candidate)
    if not candidate and oltre_8_ore and not fuori_paese:
        raise _PlayFermato(testo_tradotto("music_video_troppo_lungo_playlist", lingua))
    if not candidate and fuori_paese:
        raise _PlayFermato(testo_tradotto("music_paese_nessun_brano", lingua, paese=paese))
    tracce = [
        traccia for traccia in candidate
        if not _troppo_lungo(traccia, impostazioni) and not title_blocked(traccia.title, impostazioni)
    ]
    if not tracce:
        raise _PlayFermato(
            testo_tradotto("music_player_nessun_brano_della_playlist", lingua)
            if impostazioni.banned_words
            else testo_tradotto(
                "music_player_nessun_brano_della_playlist_2", lingua, max_track_minutes=impostazioni.max_track_minutes
            )
        )
    return _Scelta(tracce, playlist, paese, fuori_paese, oltre_8_ore, len(candidate) - len(tracce))


def _oltre_8_ore(traccia) -> bool:
    """MUS-017 (D111): un video oltre 8 ore non entra in coda."""
    return video_troppo_lungo(getattr(traccia, "length", 0), getattr(traccia, "is_stream", False))


class MusicCog(CogConGruppi, commands.Cog):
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

    async def _get_worker_guild(
        self,
        guild_id: int,
        *,
        auto_assign: bool,
        interaction: discord.Interaction | None = None,
        membro: discord.Member | None = None,
    ) -> tuple[discord.Guild | None, str | None]:
        """(guild_del_worker, None) o (None, messaggio_errore). Vedi `trova_worker`."""
        _bot, worker_guild, errore = await self.trova_worker(
            guild_id, auto_assign=auto_assign, interaction=interaction, membro=membro
        )
        return worker_guild, errore

    async def trova_worker(
        self,
        guild_id: int,
        *,
        auto_assign: bool,
        interaction: discord.Interaction | None = None,
        membro: discord.Member | None = None,
    ) -> tuple[commands.Bot | None, discord.Guild | None, str | None]:
        """
        (bot_del_worker, guild_del_worker, None) o (None, None, errore).

        M 8.6: la sessione è per (server, canale vocale): si cerca quella
        del canale in cui si trova l'utente. auto_assign=True (solo
        /music play) assegna un worker libero se il canale non ne ha già
        uno; auto_assign=False (tutti gli altri comandi) non assegna
        nulla. M 8.7: un utente in un canale diverso da quello del player
        non trova la sessione e viene rifiutato con un messaggio chiaro.
        `interaction` serve sempre: dà il canale dell'utente (e, con
        auto_assign, distingue admin e non admin nel messaggio di
        istanze esaurite). `membro` sostituisce l'utente dell'interazione
        quando la richiesta arriva da un messaggio (canale richieste, NF-19).
        """
        fleet: MusicFleet = self.bot.music_fleet
        utente = membro if membro is not None else getattr(interaction, "user", None)
        voce = getattr(utente, "voice", None)
        canale = getattr(voce, "channel", None)
        canale_id = getattr(canale, "id", 0) or 0

        if auto_assign:
            assegnazione = await fleet.get_or_assign_worker_for_channel(guild_id, canale_id)
            if assegnazione is None:
                errore_assenza = await self._messaggio_istanze_esaurite(
                    fleet, guild_id, interaction, membro=membro
                )
                return None, None, errore_assenza
        else:
            assegnazione = await fleet.get_worker_for_channel(guild_id, canale_id)
            if assegnazione is None:
                if await fleet.guild_has_session(guild_id):
                    return None, None, await testo_per(interaction, MSG_ALTRO_CANALE)
                return None, None, await testo_per(interaction, "music_player_non_c_e_nessuna_sessione_musicale")

        _worker_index, worker_bot = assegnazione
        worker_guild = worker_bot.get_guild(guild_id)
        if worker_guild is None:
            # Il bot è stato rimosso dal server DOPO l'assegnazione: va
            # rilasciato subito, o lo slot in music_sessions resterebbe
            # occupato per sempre.
            if auto_assign:
                await fleet.release_session(guild_id, canale_id)
            return None, None, (
                await testo_per(interaction, "music_player_il_music_bot_assegnato_a_questo")
            )
        return worker_bot, worker_guild, None

    async def _messaggio_istanze_esaurite(
        self,
        fleet: MusicFleet,
        guild_id: int,
        interaction: discord.Interaction | None,
        membro: discord.Member | None = None,
    ) -> str:
        """
        Messaggio quando NESSUN worker è assegnabile a questo server
        (SPEC.md §9, cap istanze concorrenti) — due scenari distinti,
        entrambi confermati esplicitamente dall'utente:

        1. Questo server non ha ancora invitato tutte le 5 istanze —
           la soluzione è invitarne altre (link generati al volo,
           solo per chi ha permessi di admin — a un non-admin si dice
           solo di chiedere all'admin, senza esporre i link).
        2. Questo server ha già tutte e 5 le istanze ma sono tutte
           occupate altrove in questo momento — non c'è nulla da
           invitare qui, serve un'estensione del limite GLOBALE:
           l'unica via è un ticket nel server ufficiale iYokai.
        """
        non_presenti = await fleet.get_missing_worker_indices(guild_id)
        # getattr con default: alcuni percorsi (es. DM, o oggetti
        # finti nei test) possono non avere permessi calcolabili —
        # trattati semplicemente come non-admin, mai un errore.
        utente = membro if membro is not None else getattr(interaction, "user", None)
        permessi = getattr(utente, "guild_permissions", None)
        è_admin = bool(permessi and permessi.manage_guild)

        if non_presenti:
            if è_admin:
                link = "\n".join(
                    f"- Istanza {i}: {fleet.build_invite_url(i, guild_id)}"
                    for i in sorted(non_presenti)[:8]  # tetto: il messaggio resta sotto i 2000 caratteri
                )
                return (
                    await testo_per(interaction, "music_player_nessuna_istanza_musicale_libera_in_2", total_workers=fleet.total_workers, link=link)
                )
            return (
                await testo_per(interaction, "music_player_nessuna_istanza_musicale_libera_in")
            )

        if è_admin:
            return (
                await testo_per(interaction, "music_player_tutte_le_istanze_musicali_di", total_workers=fleet.total_workers)
            )
        return (
            await testo_per(interaction, "music_player_tutte_le_istanze_musicali")
        )

    async def _cerca(
        self, query: str, nodo: wavelink.Node, nodo_locale: wavelink.Node | None = None,
        fonte: str | None = None, paese: str | None = None,
    ) -> tuple[wavelink.Search | None, wavelink.Node]:
        """
        LIM-42/43: la ricerca gira su un nodo SCELTO (quello del bot che
        suonerà), mai su "il meno carico di tutto il Pool". I link di
        Spotify (`spotify:`) non diventano una ricerca su YouTube Music.
        Se una query Spotify non dà nulla sui nodi pubblici, si ritenta
        UNA volta sul nodo locale del plugin LavaSrc (SPEC.md §9.5).
        Restituisce anche il nodo che ha risposto: il player deve nascere
        lì, perché le tracce dei plugin si suonano solo dove il plugin c'è.
        """
        risultati = await self._cerca_su(query, nodo, fonte, paese)
        if risultati or not is_spotify_query(query):
            return risultati, nodo
        if nodo_locale is None or nodo_locale is nodo:
            return risultati, nodo
        return await self._cerca_su(query, nodo_locale, None, paese), nodo_locale

    @staticmethod
    async def cerca_stazione(url: str, nodo: wavelink.Node) -> wavelink.Search | None:
        """D168: l'indirizzo di una stazione del catalogo radio (mai scritto dall'utente) va a Lavalink
        se è http/https su porta standard e il nome risolve solo a IP pubblici (`url_e_sicuro`).
        Fuori dall'elenco chiuso dei link diretti: la rete di Lavalink è isolata (docs/music-lavalink.md)."""
        if urlparse(url).scheme not in ("http", "https") or not await url_e_sicuro(url):
            logger.info("Stazione radio rifiutata (non pubblica): %s", url[:80])
            return None
        if not fonti_musicali.fonte_usabile("http"):
            raise fonti_musicali.FonteNonRisponde("http")
        return await fonti_musicali.cerca_link("http", lambda: wavelink.Playable.search(url, node=nodo))

    @staticmethod
    def _come_playlist(nome: str, tracce: list) -> wavelink.Search:
        """Più brani trovati da un link Deezer: una playlist. Un solo brano resta una lista."""
        if len(tracce) < 2:
            return tracce
        return wavelink.Playlist({
            "info": {"name": nome, "selectedTrack": -1},
            "tracks": [t.raw_data for t in tracce],
            "pluginInfo": {"type": "deezer"},
        })

    @staticmethod
    async def _cerca_su(
        query: str, nodo: wavelink.Node, fonte: str | None = None, paese: str | None = None
    ) -> wavelink.Search | None:
        """
        Mai una query grezza scritta da un utente: URL http(s) e URI Spotify
        validi vanno cosi' come sono; qualunque altro testo diventa SEMPRE
        `ytmsearch:<testo>`. Percorsi, `//host/...`, `local:` e simili sono
        rifiutati prima (classify_query): con `sources.local` attivo
        farebbero leggere i file di Lavalink.
        """
        tipo = classify_query(query)
        if tipo == QUERY_RIFIUTATA:
            return None
        testo = query.strip()

        def cerca_con_prefisso(completa: str):
            return wavelink.Pool.fetch_tracks(completa, node=nodo)

        if tipo == QUERY_TESTO:
            if fonte == "deezer" and fonti_musicali.fonte_usabile("deezer"):
                try:  # Deezer dà solo i metadati: i brani si cercano altrove
                    trovati = await fonti_musicali.risolvi_titolo_deezer(testo, cerca_con_prefisso, paese)
                    if trovati:
                        return trovati[:1]
                except fonti_musicali.FonteNonRisponde:
                    pass  # ripiego sul predefinito
            return await fonti_musicali.cerca_testo(testo, cerca_con_prefisso, fonte)
        link = fonti_musicali.classifica_link(testo)
        if link is not None and link.fonte == "deezer":
            # Il link non va a Lavalink: leggiamo noi i metadati, quindi niente controllo sull'indirizzo.
            id_ = fonti_musicali.id_deezer(testo)
            if id_ is None or not fonti_musicali.fonte_usabile("deezer"):
                raise fonti_musicali.FonteNonRisponde("deezer")
            tracce = await fonti_musicali.risolvi_deezer(link.tipo, id_, cerca_con_prefisso, paese)
            return MusicCog._come_playlist("Deezer", tracce)
        spotify = tipo == QUERY_SPOTIFY or _link_spotify(testo)
        fonte = "spotify" if spotify else (link.fonte if link else "http")
        if tipo != QUERY_SPOTIFY:
            # Lavalink (sources.http) scaricherebbe da dentro la rete del
            # server: niente 127.0.0.1, 10.x, metadati cloud (SSRF).
            # Un link diretto (nessuna fonte nota) passa solo da un host
            # dell'elenco chiuso: i redirect e un DNS che cambia risposta
            # aggirerebbero qualsiasi controllo fatto qui (blocco A, voce 9).
            # Prima di fonte_usabile: la prova di una fonte non resta appesa.
            # Un link di Spotify non è un link diretto: lo risolve il plugin LavaSrc, come gli URI `spotify:`.
            if link is None and not spotify and not fonti_musicali.link_diretto_ammesso(testo):
                logger.info("Link diretto rifiutato (host non in elenco): %s", testo[:80])
                return None
            if not await url_e_sicuro(testo):
                logger.info("URL musicale rifiutato (non pubblico): %s", testo[:80])
                return None
            if link is None and not spotify and not await link_audio_vero(testo):
                logger.info("Link diretto rifiutato (non è un file audio o video): %s", testo[:80])
                return None
        if not fonti_musicali.fonte_usabile(fonte):
            raise fonti_musicali.FonteNonRisponde(fonte)
        if tipo == QUERY_SPOTIFY:
            return await fonti_musicali.cerca_link(
                fonte, lambda: wavelink.Pool.fetch_tracks(testo, node=nodo)
            )
        return await fonti_musicali.cerca_link(
            fonte, lambda: wavelink.Playable.search(testo, node=nodo)
        )

    async def entra_in_canale(
        self, canale, nodo: wavelink.Node, volume: int | None = None, sordo: bool = True, lingua: str = "it",
    ) -> tuple[wavelink.Player | None, str | None]:
        """
        Entra in un canale vocale con un player sul nodo scelto. LIM-34:
        canale palco, canale pieno e tempo scaduto hanno un messaggio
        chiaro invece di un errore muto. (player, None) o (None, errore).
        """
        me = getattr(getattr(canale, "guild", None), "me", None)
        permessi = canale.permissions_for(me) if me is not None else None
        problema = voice_join_problem(
            is_stage=isinstance(canale, discord.StageChannel),
            user_limit=getattr(canale, "user_limit", 0) or 0,
            presenti=len(getattr(canale, "members", [])),
            puo_superare_limite=bool(
                permessi and (permessi.administrator or permessi.move_members)
            ),
            lingua=lingua,
        )
        if problema:
            return None, problema
        try:
            # MUS-056: il bot entra "sordo" (non riceve l'audio degli altri);
            # non per gli effetti sonori (NF-35): un bot sordo non manda suoni.
            player = await canale.connect(
                cls=functools.partial(PlayerCapitoli, nodes=[nodo]), self_deaf=sordo
            )
        except (asyncio.TimeoutError, wavelink.exceptions.ChannelTimeoutException):
            return None, msg_tempo_scaduto(lingua)
        except discord.Forbidden:
            return None, testo_tradotto("music_player_non_ho_il_permesso_di_entrare_in", lingua)
        except (discord.ClientException, discord.HTTPException):
            logger.exception("Ingresso nel canale vocale %s non riuscito.", canale.id)
            return None, testo_tradotto("music_player_non_riesco_a_entrare_nel_canale", lingua)
        player.autoplay = wavelink.AutoPlayMode.partial
        if volume is not None:  # volume massimo del server anche all'ingresso (MUS-047)
            await player.set_volume(volume)
        return player, None

    # ================================================================
    # Comandi (instradati verso un worker)
    # ================================================================
    @comando_di_gruppo("music", nome="play", descrizione="Riproduce una canzone o playlist.")
    @app_commands.describe(
        query="Nome della canzone, URL, o termine di ricerca",
        in_cima="Metti il brano in cima alla coda, subito dopo quello in corso",
        allegato="Un file audio o video da suonare al posto della ricerca",
        fonte="Dove cercare un titolo senza link (un link vince sempre)",
    )
    @app_commands.rename(in_cima="in-cima")
    @app_commands.choices(fonte=SCELTE_FONTE)
    async def play(
        self,
        interaction: discord.Interaction,
        query: app_commands.Range[str, 1, 300] | None = None,
        in_cima: bool = False,
        allegato: discord.Attachment | None = None,
        fonte: str | None = None,
    ) -> None:
        if not await self.controlli_base(interaction):
            return
        if allegato is not None:  # MUS-009: file allegato al comando
            if not allegato_audio(allegato.content_type):
                await interaction.response.send_message(
                    await testo_per(interaction, "player_allegato_deve_essere_un_file"), ephemeral=True
                )
                return
            query = allegato.url
        if not query:
            await interaction.response.send_message(
                await testo_per(interaction, "player_scrivi_un_titolo_un_link"), ephemeral=True
            )
            return

        if fonte is not None and not fonti_musicali.fonte_di_ricerca_disponibile(fonte):
            await interaction.response.send_message(
                await fonti_musicali.messaggio_per_fonte(fonte, interaction.guild_id, interaction.user.id),
                ephemeral=True,
            )
            return

        await interaction.response.defer()
        await self.accoda(
            interaction.guild, interaction.user, query, interaction.followup.send,
            in_cima=in_cima, interaction=interaction, fonte=fonte,
            aggiunto=lambda player, traccia: self._pianifica_proposta_elenco(interaction, player, traccia),
        )

    # ------------------------------------------------------------------
    # MUS-017: video lungo con l'elenco dei brani (D111). Il video non si scarica e non si taglia.
    # ------------------------------------------------------------------
    async def _pianifica_proposta_elenco(self, interaction: discord.Interaction, player, traccia) -> None:
        """Dopo un brano singolo: se e' un video lungo, cerca l'elenco in un task a parte (la musica parte subito)."""
        if not video_con_elenco_possibile(traccia):
            return
        task = asyncio.create_task(self._proponi_elenco(interaction, player, traccia))
        self.task_in_background.add(task)
        task.add_done_callback(self.task_in_background.discard)

    async def _proponi_elenco(self, interaction: discord.Interaction, player, traccia) -> None:
        try:
            voci = await voci_del_video(traccia, config.YOUTUBE_API_KEY)
            if not voci:
                return
            lingua = await lingua_interazione(interaction)
            vista = CapitoliView(
                interaction.user.id, lingua,
                lambda: self._applica_elenco(player, traccia, voci, interaction.user.id),
            )
            vista.messaggio = await interaction.followup.send(
                testo_tradotto("music_capitoli_proposta", lingua, titolo=truncate_title(traccia.title, 150), v1=len(voci)),
                view=vista, ephemeral=True, wait=True, allowed_mentions=discord.AllowedMentions.none(),
            )
        except Exception:
            logger.exception("Proposta dell'elenco dei brani non riuscita.")

    async def _applica_elenco(self, player, video, voci, utente_id: int) -> int | None:
        """
        Mette in coda le voci al posto del video (stessa posizione). Se il video sta gia' suonando, le voci passano
        in testa e il primo brano parte subito. None se il video non c'e' piu' (tolto o gia' finito).
        """
        guild_id = getattr(getattr(player, "guild", None), "id", 0)
        canale_id = getattr(getattr(player, "channel", None), "id", 0)
        async with self.blocco_canale(guild_id, canale_id):
            brani = brani_da_voci(video, voci, utente_id)
            coda = player.queue
            posizione = next((i for i, t in enumerate(coda) if t is video), None)
            if posizione is not None:
                coda.delete(posizione)
                for k, brano in enumerate(brani):
                    coda.put_at(posizione + k, brano)
                return len(brani)
            if player.current is video:
                for k, brano in enumerate(brani):
                    coda.put_at(k, brano)
                await player.skip(force=True)
                return len(brani)
        return None

    async def accoda(
        self,
        guild: discord.Guild,
        membro: discord.Member,
        query: str,
        rispondi,
        *,
        in_cima: bool = False,
        interaction: discord.Interaction | None = None,
        cerca=None,
        fonte: str | None = None,
        gratis: bool = False,
        aggiunto=None,
    ) -> int | None:
        """
        Mette in coda `query` nel canale vocale di `membro` (worker assegnato o
        il primo libero). Usato da /music play, dal canale richieste (NF-19) e
        dal caricamento di una playlist salvata. `rispondi(testo)` manda la
        risposta; `cerca(nodo, nodo_locale)` sostituisce la ricerca (playlist
        salvate); `gratis` salta il prezzo del jukebox (il gioco «indovina la canzone»);
        `aggiunto(player, traccia)` e' chiamato dopo un brano singolo messo in coda (MUS-017, elenco dei brani).
        Restituisce il canale vocale se il brano è in coda, se no None.
        """
        impostazioni = await load_music_settings(db, guild.id)
        canale_id = getattr(getattr(membro.voice, "channel", None), "id", 0)
        lingua_chi = await lingua_risposta(guild.id, membro.id)
        rifiuto = channel_not_allowed(canale_id, impostazioni, lingua_chi)  # MUS-059
        if rifiuto:
            await rispondi(rifiuto)
            return None

        if cerca is None and classify_query(query) == QUERY_RIFIUTATA:
            await rispondi(testo_tradotto(MSG_QUERY_RIFIUTATA, lingua_chi))
            return None
        sito_no = site_not_allowed(query, impostazioni, lingua_chi) if cerca is None else None  # MUS-064
        if sito_no:
            await rispondi(sito_no)
            return None

        worker_bot, worker_guild, errore = await self.trova_worker(
            guild.id, auto_assign=True, interaction=interaction, membro=membro
        )
        if errore:
            await rispondi(errore)
            return None

        # Due richieste insieme nello stesso canale: una alla volta, cosi' la
        # seconda trova il player gia' creato dalla prima (niente doppio connect, niente
        # slot rilasciato sotto un bot che suona).
        # Lo slot preso da trova_worker si libera sempre all'uscita (anche con un errore imprevisto),
        # se il worker non è in vocale: niente «tutte le istanze occupate» dopo qualche errore.
        async with self.bot.music_fleet.sessione(guild.id, canale_id, worker_bot, worker_guild), \
                self.blocco_canale(guild.id, canale_id):
            esito = await self._con_jukebox(
                guild.id, membro.id, 0 if gratis else impostazioni.jukebox_price, rispondi,
                lambda: self._play_nel_canale(
                    guild.id, membro.id, query, in_cima, impostazioni, worker_bot, worker_guild,
                    canale_id, rispondi, cerca, fonte, aggiunto,
                ),
            )
        return canale_id if esito else None

    @staticmethod
    async def _con_jukebox(guild_id: int, utente_id: int, prezzo: int, rispondi, azione) -> bool:
        """
        MUS-065: con il jukebox acceso la richiesta costa `prezzo` monete (alla cassa del server). Il pagamento
        e' una scrittura condizionata; se il brano non entra in coda le monete tornano indietro.
        """
        esito, in_coda = await esegui_con_addebito(
            prezzo,
            lambda: music_jukebox_repo.addebita(guild_id, utente_id, prezzo),
            lambda: music_jukebox_repo.rimborsa(guild_id, utente_id, prezzo),
            azione,
        )
        chiave = {
            Esito.SENZA_MONETE: "music_jukebox_senza_monete",
            Esito.NON_IN_CODA: "music_jukebox_rimborsato",
            Esito.PAGATO: "music_jukebox_pagato",
        }.get(esito)
        if chiave is not None:
            await rispondi(testo_tradotto(chiave, await lingua_risposta(guild_id, utente_id), prezzo=prezzo))
        return in_coda

    @staticmethod
    def _applica_modo_coda(player, impostazioni) -> None:
        """MUS-037: con la coda «equa» (e senza mescola fisso) i brani vanno a giro tra gli utenti."""
        if impostazioni.queue_mode != "equa" or getattr(player, "mescola_fisso", False):
            return
        tracce = list(player.queue)
        ordine = fair_order([requester_of(t) for t in tracce])
        if ordine == list(range(len(tracce))):
            return
        # senza nessun await in mezzo: nessun altro comando vede la coda vuota
        player.queue.clear()
        player.queue.put([tracce[i] for i in ordine])

    async def _aggiungi_in_fondo(self, player, tracce, impostazioni) -> None:
        """Aggiunge in fondo alla coda; con il mescola fisso (MUS-038) ogni brano entra a caso."""
        if getattr(player, "mescola_fisso", False):
            for t in tracce:
                player.queue.put_at(random.randint(0, len(player.queue)), t)
            return
        await player.queue.put_wait(tracce if len(tracce) != 1 else tracce[0])
        self._applica_modo_coda(player, impostazioni)

    def blocco_canale(self, guild_id: int, canale_id: int) -> asyncio.Lock:
        return self._lock_canali.prendi((guild_id, canale_id))

    async def rilascia_se_libero(self, worker_guild, guild_id: int, canale_id: int) -> None:
        """Libera lo slot SOLO se il bot non e' in vocale (mai sotto un player che suona)."""
        if worker_guild.voice_client is None:
            await self.bot.music_fleet.release_session(guild_id, canale_id)

    # Lo slot non si libera qui: lo fa `MusicFleet.sessione` (chi chiama) a ogni uscita, con qualunque esito.
    async def _play_nel_canale(
        self, guild_id, utente_id, query, in_cima, impostazioni, worker_bot, worker_guild,
        canale_id, rispondi, cerca=None, fonte=None, aggiunto=None,
    ) -> bool:
        lingua = await lingua_risposta(guild_id, utente_id)  # la risposta va a chi ha chiesto il brano
        try:
            player, nodo, nodo_locale = await self._player_e_nodo(guild_id, worker_bot, worker_guild, canale_id, lingua)
            risultati, nodo = await self._trova_brani(
                guild_id, utente_id, query, impostazioni, nodo, nodo_locale, cerca, fonte, lingua
            )
            scelta = await _scegli_brani(risultati, impostazioni, lingua)
            if player is None:
                player = await self._player_nuovo(worker_guild, canale_id, nodo, impostazioni, lingua)
            await self._metti_in_coda(player, scelta, utente_id, in_cima, impostazioni, rispondi, aggiunto, lingua)
        except _PlayFermato as fermo:
            await rispondi(str(fermo))
            return False

        if not player.playing and not player.queue.is_empty:
            await self.prepara_annuncio_prossimo(player)  # D203: prima del primo brano
            prossima = await player.queue.get_wait()
            await player.play(prossima)
        elif player.playing:
            self._annuncio_in_background(player)  # D203: il brano appena messo potrebbe essere il prossimo
        return True

    async def _player_e_nodo(self, guild_id, worker_bot, worker_guild, canale_id, lingua):
        """Il player già nel canale (o None), il nodo dove cercare e, per una sessione nuova, il nodo locale."""
        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        canale_player = getattr(player, "channel", None)
        if canale_player is not None and canale_player.id != canale_id:
            # Il worker è stato spostato altrove: i brani non vanno nella coda dell'altro canale.
            raise _PlayFermato(testo_tradotto(MSG_ALTRO_CANALE, lingua))
        gestore: MusicNodeManager | None = getattr(self.bot, "music_nodes", None)
        chiave = chiave_del_bot(worker_bot)
        nodo = nodo_locale = None
        if player is not None:
            nodo = player.node  # D10: il player vive sul nodo del SUO bot; la ricerca gira sullo stesso.
        elif gestore is not None:
            # D206: con gli annunci accesi il player nuovo nasce di preferenza sul nodo locale (se pronto).
            nodo = gestore.node_for(chiave, await annunci_accesi(guild_id))
            nodo_locale = gestore.locale_di(chiave) if nodo is not None else None
        if nodo is None:
            raise _PlayFermato(testo_tradotto("music_nessun_nodo", lingua))
        return player, nodo, nodo_locale

    async def _trova_brani(self, guild_id, utente_id, query, impostazioni, nodo, nodo_locale, cerca, fonte, lingua):
        """I brani trovati (mai vuoti) e il nodo che li ha dati."""
        paese = paese_effettivo(impostazioni.search_country)  # MUS-015: di base nessun limite
        risultati = None
        try:
            if cerca is not None:
                risultati, nodo = await cerca(nodo, nodo_locale)
            else:
                # La fonte scelta nel comando vince su quella preferita dal server.
                risultati, nodo = await self._cerca(
                    query, nodo, nodo_locale, fonte or impostazioni.default_search or None,
                    **({"paese": paese} if paese else {}),
                )
        except fonti_musicali.FonteNonRisponde as exc:
            raise _PlayFermato(await fonti_musicali.messaggio_per_fonte(exc.fonte, guild_id, utente_id)) from exc
        except wavelink.exceptions.WavelinkException:
            logger.warning("Ricerca musicale fallita sul nodo %s.", nodo.identifier, exc_info=True)
        if risultati and impostazioni.audio_only and classify_query(query) == QUERY_TESTO:  # MUS-016
            risultati = preferisci_solo_audio(risultati)
        if not risultati:
            raise _PlayFermato(testo_tradotto("music_nessun_risultato", lingua))
        return risultati, nodo

    async def _player_nuovo(self, worker_guild, canale_id, nodo, impostazioni, lingua) -> wavelink.Player:
        canale_worker = worker_guild.get_channel(canale_id)
        if canale_worker is None:
            raise _PlayFermato(testo_tradotto("music_player_non_riesco_a_raggiungere_il_tuo", lingua))
        player, errore = await self.entra_in_canale(
            canale_worker, nodo, volume=min(100, impostazioni.max_volume), lingua=lingua
        )
        if errore:
            raise _PlayFermato(errore)
        attesa = idle_seconds(impostazioni)  # MUS-054
        if attesa is not None:
            player.inactive_timeout = attesa
        return player

    async def _metti_in_coda(self, player, scelta, utente_id, in_cima, impostazioni, rispondi, aggiunto, lingua) -> None:
        """Mette i brani in coda e racconta com'è andata: aggiunti, tagliati, scartati."""
        posti = posti_in_coda(len(player.queue))  # tetto alla coda intera, oltre a quello della singola playlist
        if posti <= 0:
            raise _PlayFermato(testo_tradotto("music_coda_piena", lingua, max=tetto_coda()))
        tracce = scelta.tracce[:posti]
        for traccia in tracce:
            traccia.extras = {"requester_id": utente_id}  # MUS-036/027/030
        if in_cima:  # MUS-021
            for traccia in reversed(tracce):
                player.queue.put_at(0, traccia)
        else:
            await self._aggiungi_in_fondo(player, tracce, impostazioni)
        await rispondi(scelta.messaggio_aggiunta(impostazioni, lingua))
        if scelta.playlist is None and aggiunto is not None:  # MUS-017: forse il video ha l'elenco dei brani
            try:
                await aggiunto(player, tracce[0])
            except Exception:
                logger.exception("Proposta dell'elenco dei brani non riuscita.")
        tagliate = len(scelta.tracce) - len(tracce)
        if tagliate:
            await rispondi(testo_tradotto("music_coda_tagliata", lingua, max=tetto_coda(), n=tagliate))
        if scelta.oltre_8_ore:
            await rispondi(testo_tradotto("music_video_scartati", lingua, v1=scelta.oltre_8_ore))
        if scelta.fuori_paese:
            await rispondi(testo_tradotto("music_paese_scartati", lingua, v1=scelta.fuori_paese, paese=scelta.paese))

    async def annuncio_non_saltabile(self, interaction: discord.Interaction, player) -> bool:
        """D203: vero (e risposta già data) se in onda c'è un annuncio e il server non ha un piano a pagamento."""
        if not e_annuncio(getattr(player, "current", None)) or await server_puo_saltare(interaction.guild.id):
            return False
        await interaction.response.send_message(await testo_per(interaction, "music_annuncio_non_saltabile"), ephemeral=True)
        return True

    def _cartelle_annunci(self) -> tuple[str, str]:
        """Cartella locale dei clip e come la vede il nodo (stesse della radio)."""
        return config.MAIN_RADIO_LOCAL_FOLDER, config.LAVALINK_LOCAL_ROOT or config.MAIN_RADIO_LOCAL_FOLDER

    async def prepara_annuncio_prossimo(self, player) -> bool:
        """D203: mette in attesa l'annuncio del prossimo brano (nessun errore: un annuncio in meno)."""
        cartella, radice = self._cartelle_annunci()
        if not cartella or not radice:
            return False
        return await prepara_annuncio(player, cartella, radice)

    def _annuncio_in_background(self, player) -> None:
        task = asyncio.create_task(self.prepara_annuncio_prossimo(player))
        self.task_in_background.add(task)
        task.add_done_callback(self.task_in_background.discard)

    async def voto_per_saltare(self, interaction: discord.Interaction, player) -> bool:
        """MUS-052: vero se si può saltare subito; se serve il voto lo registra, risponde e dà False.
        Condiviso da `/music skip` e dal bottone «Salta» del canale richieste (D102)."""
        if await self.annuncio_non_saltabile(interaction, player):  # D203: vale anche per DJ e staff
            return False
        # MUS-052: chi ha messo il brano, i DJ e lo staff saltano subito; gli altri votano
        impostazioni = await load_music_settings(db, interaction.guild.id)
        corrente = getattr(player, "current", None)
        if requester_of(corrente) != interaction.user.id and not await self.privilegi(interaction, impostazioni):
            canale = getattr(player, "channel", None) or getattr(interaction.user.voice, "channel", None)
            chiave_voti = (interaction.guild.id, getattr(canale, "id", 0))
            voti = self.voti_salto.setdefault(chiave_voti, VotiSalto())
            esito = voti.vota(
                id(corrente), interaction.user.id, self.ascoltatori_umani(canale), impostazioni.skip_vote_percent
            )
            if not esito.raggiunto:
                chiave = "music_voto_gia_dato" if esito.gia_votato else "music_voto_registrato"
                await interaction.response.send_message(
                    await testo_per(interaction, chiave, pubblica=True, voti=esito.voti, necessari=esito.necessari),
                    allowed_mentions=discord.AllowedMentions.none(),
                )
                return False
            voti.azzera()
        return True

    @comando_di_gruppo("music", nome="skip", descrizione="Salta la traccia in riproduzione.")
    async def skip(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None or not player.playing:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_nessuna_traccia_in_riproduzione"), ephemeral=True
            )
            return

        if not await self.voto_per_saltare(interaction, player):
            return

        await interaction.response.defer()  # M 8.16: Lavalink puo' metterci piu' di 3 secondi
        await player.skip()
        await interaction.followup.send(await testo_per(interaction, "player_traccia_saltata", pubblica=True))

    @comando_di_gruppo("music", nome="stop", descrizione="Ferma la riproduzione e svuota la coda.")
    async def stop(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        await interaction.response.defer()  # M 8.16
        player.queue.clear()
        player.mescola_fisso = False  # MUS-038: una sessione nuova riparte con l'ordine normale
        await player.stop()
        await interaction.followup.send(await testo_per(interaction, "player_riproduzione_fermata_coda_svuotata", pubblica=True))

    @comando_di_gruppo("music", nome="pause", descrizione="Mette in pausa la riproduzione.")
    async def pause(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None or not player.playing:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_nessuna_traccia_in_riproduzione"), ephemeral=True
            )
            return

        await interaction.response.defer()  # M 8.16
        await player.pause(True)
        await interaction.followup.send(await testo_per(interaction, "player_messo_in_pausa", pubblica=True))

    @comando_di_gruppo("music", nome="resume", descrizione="Riprende la riproduzione in pausa.")
    async def resume(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None or not player.paused:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_nessuna_riproduzione_in_pausa"), ephemeral=True
            )
            return

        await interaction.response.defer()  # M 8.16
        await player.pause(False)
        await interaction.followup.send(await testo_per(interaction, "player_ripreso", pubblica=True))

    @comando_di_gruppo("music", nome="mostra", descrizione="Mostra la coda di riproduzione.", sottogruppo=SOTTOGRUPPI["music coda"])
    @app_commands.describe(file="Sì = la coda come file di testo, con gli indirizzi dei brani")
    async def queue_command(self, interaction: discord.Interaction, file: bool = False) -> None:
        if not await self.controlli_base(interaction):
            return
        if in_gioco(interaction.guild.id):  # MUS-019: niente titoli durante «indovina la canzone»
            await interaction.response.send_message(await testo_per(interaction, "indovina_in_corso_no_titoli"), ephemeral=True)
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        corrente = player.current if player else None
        annuncio_in_onda = testo_annuncio(corrente) if e_annuncio(corrente) else None
        in_attesa = player.queue.annuncio_in_attesa() if player and hasattr(player.queue, "annuncio_in_attesa") else None
        titolo_attuale = corrente.title if corrente is not None and annuncio_in_onda is None else None
        titoli_in_coda = [truncate_title(t.title, 150) for t in player.queue] if player else []

        embed = discord.Embed(
            title=await testo_per(interaction, "player_coda_di_riproduzione", pubblica=True),
            description=build_queue_display(
                titolo_attuale, titoli_in_coda, lingua=await lingua_interazione(interaction),
                annuncio_in_onda=annuncio_in_onda, annuncio_prossimo=testo_annuncio(in_attesa) if in_attesa else None,
            )[
                :EMBED_DESCRIPTION_LIMIT
            ],
            color=discord.Color.blurple(),
        )
        if player and len(player.queue) > 0:  # MUS-036
            quote = share_by_user([requester_of(t) for t in player.queue])
            if quote:
                embed.add_field(name=await testo_per(interaction, "player_chi_ha_messo_cosa", pubblica=True), value=format_share(quote, lingua=await lingua_interazione(interaction)), inline=False)
        if player and getattr(player, "mescola_fisso", False):  # MUS-038
            embed.set_footer(text=await testo_per(interaction, "player_mescola_fisso_acceso_riga", pubblica=True))
        if file:  # MUS-043
            def voce(t) -> tuple[str, str, str]:
                return (getattr(t, "title", "") or "", getattr(t, "author", "") or "", getattr(t, "uri", "") or "")

            testo_file = coda_come_testo(
                voce(corrente_reale(player)) if player and corrente_reale(player) else None,
                [voce(t) for t in player.queue] if player else [],
                await lingua_interazione(interaction),
            )
            await interaction.response.send_message(
                embed=embed, file=discord.File(io.BytesIO(testo_file.encode("utf-8")), filename="coda.txt")
            )
            return
        await interaction.response.send_message(embed=embed)

    @comando_di_gruppo("music", nome="svuota", descrizione="Svuota la coda, senza toccare la traccia in riproduzione.", sottogruppo=SOTTOGRUPPI["music coda"])
    async def clear_queue(self, interaction: discord.Interaction) -> None:
        # NON "clear": nome già usato da /mod-canali clear (cancella
        # messaggi) — un doppione avrebbe fatto fallire la REGISTRAZIONE
        # dell'intero MusicCog in silenzio (bug reale trovato qui:
        # core/cog_manager.load_all_cogs cattura e LOGGA ogni eccezione
        # di setup() per singolo cog, non la fa mai risalire — un
        # comando musicale con nome duplicato avrebbe disattivato
        # l'intero modulo Music senza che nessuno lo notasse finché
        # qualcuno non avesse controllato i log).
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        if player.queue.is_empty:
            await interaction.response.send_message(await testo_per(interaction, "player_la_coda_gia_vuota"), ephemeral=True)
            return

        tracce_rimosse = len(player.queue)
        player.queue.clear()
        await interaction.response.send_message(
            await testo_per(interaction, "player_coda_svuotata_tracce_rimosse_la", pubblica=True, tracce_rimosse=tracce_rimosse)
        )

    @comando_di_gruppo("music", nome="shuffle", descrizione="Mescola l'ordine delle tracce in coda.")
    @app_commands.describe(
        solo_miei="Mescola soltanto i brani che hai messo tu",
        resta="Sì: ogni brano nuovo entra in un posto a caso; no: torna l'ordine normale",
    )
    @app_commands.rename(solo_miei="solo-miei")
    async def shuffle(
        self, interaction: discord.Interaction, solo_miei: bool = False, resta: bool | None = None
    ) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        if resta is False:  # MUS-038: spegne e basta
            player.mescola_fisso = False
            await interaction.response.send_message(await testo_per(interaction, "player_mescola_fisso_spento", pubblica=True))
            return

        if len(player.queue) < 2:
            if resta:  # con 0-1 brani si accende lo stesso: vale per quelli che arrivano
                player.mescola_fisso = True
                await interaction.response.send_message(await testo_per(interaction, "player_mescola_fisso_acceso", pubblica=True))
                return
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_abbastanza_in_coda_da"), ephemeral=True
            )
            return

        if solo_miei:  # MUS-039
            tracce = list(player.queue)
            ordine = own_shuffle_order([requester_of(t) for t in tracce], interaction.user.id)
            if ordine == list(range(len(tracce))):
                await interaction.response.send_message(
                    await testo_per(interaction, "player_non_hai_abbastanza_brani_tuoi"), ephemeral=True
                )
                return
            # senza nessun await in mezzo: nessun altro comando vede la coda vuota
            player.queue.clear()
            player.queue.put([tracce[i] for i in ordine])
            if resta:  # si accende solo a mescola riuscito, e lo si dice
                player.mescola_fisso = True
            chiave = "player_coda_mescolata_resta" if resta else "player_ho_mescolato_tuoi_brani_in"
            await interaction.response.send_message(await testo_per(interaction, chiave, pubblica=True))
            return

        player.queue.shuffle()
        if resta:
            player.mescola_fisso = True
        chiave = "player_coda_mescolata_resta" if resta else "player_coda_mescolata"
        await interaction.response.send_message(await testo_per(interaction, chiave, pubblica=True))

    @comando_di_gruppo(
        "music", nome="cerca", descrizione="Cerca un brano nella coda per titolo.", sottogruppo=SG_CODA
    )
    @app_commands.describe(testo="Parte del titolo da cercare")
    async def coda_cerca(
        self, interaction: discord.Interaction, testo: app_commands.Range[str, 1, 100]
    ) -> None:
        # MUS-035: solo lettura, risposta visibile solo a chi chiede
        player = await self._giocatore_attivo(interaction)
        if player is None:
            return
        trovati = find_in_queue([t.title for t in player.queue], testo)
        if not trovati:
            await interaction.response.send_message(
                await testo_per(interaction, "player_coda_cerca_nessun_risultato"), ephemeral=True
            )
            return
        righe = [f"**{n}.** {truncate_title(titolo, 150)}" for n, titolo in trovati]
        embed = discord.Embed(
            title=await testo_per(interaction, "player_coda_cerca_titolo"),
            description="\n".join(righe)[:EMBED_DESCRIPTION_LIMIT],
            color=discord.Color.blurple(),
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @staticmethod
    def _puo_gestire_coda(interaction: discord.Interaction) -> bool:
        permessi = getattr(interaction.user, "guild_permissions", None)
        return bool(permessi and permessi.manage_guild)

    @staticmethod
    def _togli_dalla_coda(player, indici: list[int], di_chi=None) -> int:
        """
        Toglie gli indici senza nessun await in mezzo: nessun altro comando vede la coda vuota.
        `di_chi(richiedente)`: quando si toglie per persona. Con il loop della coda i brani già
        suonati tornerebbero al giro dopo: si tolgono anche dallo storico (mai quello in corso).
        Restituisce quanti brani ha tolto.
        """
        tracce = list(player.queue)
        togliere = set(indici)
        if togliere:
            player.queue.clear()
            player.queue.put([t for i, t in enumerate(tracce) if i not in togliere])
        tolti = len(togliere)
        storico = getattr(player.queue, "history", None)
        if di_chi is None or storico is None or getattr(player.queue, "mode", None) != wavelink.QueueMode.loop_all:
            return tolti
        in_corso = getattr(player, "current", None)
        for posizione in range(len(storico) - 1, -1, -1):
            brano = storico[posizione]
            if brano is not in_corso and di_chi(requester_of(brano)):
                storico.delete(posizione)
                tolti += 1
        return tolti

    @comando_di_gruppo(
        "music",
        nome="salta",
        descrizione="Toglie dalla coda un intervallo di posizioni e/o i brani di un utente.",
        sottogruppo=SG_CODA,
    )
    @app_commands.describe(
        da="Prima posizione da togliere (da 1)",
        a="Ultima posizione da togliere (compresa)",
        utente="Togli solo i brani messi da questo utente",
    )
    async def coda_salta(
        self,
        interaction: discord.Interaction,
        da: app_commands.Range[int, 1, 10000] | None = None,
        a: app_commands.Range[int, 1, 10000] | None = None,
        utente: discord.Member | None = None,
    ) -> None:
        # MUS-030: serve «Gestisci server»
        if not self._puo_gestire_coda(interaction):
            await interaction.response.send_message(
                await testo_per(interaction, "player_coda_serve_gestisci_server"), ephemeral=True
            )
            return
        if da is None and a is None and utente is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_coda_salta_serve_un_opzione"), ephemeral=True
            )
            return
        player = await self._giocatore_attivo(interaction)
        if player is None:
            return
        indici = indici_da_saltare(
            [requester_of(t) for t in player.queue], da, a, utente.id if utente is not None else None
        )
        # solo «utente» (senza posizioni): vale anche per i brani già suonati che il loop riporterebbe
        solo_utente = utente is not None and da is None and a is None
        tolti = self._togli_dalla_coda(player, indici, (lambda chi: chi == utente.id) if solo_utente else None)
        await interaction.response.send_message(
            await testo_per(interaction, "player_coda_tolti", pubblica=True, quanti=tolti)
        )

    @comando_di_gruppo(
        "music",
        nome="ripristina",
        descrizione="Rimette in coda i brani salvati del tuo canale vocale (dopo un riavvio).",
        sottogruppo=SG_CODA,
    )
    async def coda_ripristina(self, interaction: discord.Interaction) -> None:
        # MUS-042: la coda salvata e' quella del canale vocale in cui sei; solo se il server l'ha accesa
        if not await self.controlli_base(interaction):
            return
        canale_id = getattr(getattr(interaction.user.voice, "channel", None), "id", 0)
        impostazioni = await load_music_settings(db, interaction.guild.id)
        if not impostazioni.persist_queue:
            await interaction.response.send_message(await testo_per(interaction, "player_coda_salvata_spenta"), ephemeral=True)
            return
        brani = await music_saved_queue_repo.leggi(interaction.guild.id, canale_id)
        if not brani:
            await interaction.response.send_message(await testo_per(interaction, "player_coda_salvata_nessuna"), ephemeral=True)
            return
        await interaction.response.defer()
        from cogs.music.playlist import decodifica_brani

        async def cerca(nodo, _nodo_locale):
            return await decodifica_brani(nodo, "Coda salvata", brani, impostazioni), nodo

        await self.accoda(
            interaction.guild, interaction.user, await testo_per(interaction, "music_player_coda_salvata"), interaction.followup.send,
            interaction=interaction, cerca=cerca,
        )

    @comando_di_gruppo(
        "music",
        nome="pulisci",
        descrizione="Toglie dalla coda i brani di chi non e' piu' nel canale vocale.",
        sottogruppo=SG_CODA,
    )
    async def coda_pulisci(self, interaction: discord.Interaction) -> None:
        # MUS-027: serve «Gestisci server»; la pulizia automatica all'uscita non c'e' (domanda all'owner)
        if not self._puo_gestire_coda(interaction):
            await interaction.response.send_message(
                await testo_per(interaction, "player_coda_serve_gestisci_server"), ephemeral=True
            )
            return
        player = await self._giocatore_attivo(interaction)
        if player is None:
            return
        canale = getattr(player, "channel", None)
        presenti = {m.id for m in getattr(canale, "members", [])}
        if not presenti:  # canale non leggibile: senza l'elenco di chi c'è si svuoterebbe tutta la coda
            await interaction.response.send_message(
                await testo_per(interaction, "player_coda_presenti_non_leggibili"), ephemeral=True
            )
            return
        indici = indici_di_assenti([requester_of(t) for t in player.queue], presenti)
        tolti = self._togli_dalla_coda(player, indici, lambda chi: chi is not None and chi not in presenti)
        await interaction.response.send_message(
            await testo_per(interaction, "player_coda_tolti", pubblica=True, quanti=tolti)
        )

    @comando_di_gruppo(
        "music",
        nome="track",
        descrizione="Attiva/disattiva la ripetizione della traccia corrente.",
        sottogruppo=SG_LOOP,
    )
    async def loop_track(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        # Stesso campo (player.queue.mode) usato anche da /music loop queue
        # e da /music nonstop on: attivare questo disattiva sempre l'altro, non
        # si sommano — sono due modalità mutuamente esclusive della
        # stessa coda, non due loop indipendenti.
        if player.queue.mode == wavelink.QueueMode.loop:
            player.queue.mode = wavelink.QueueMode.normal
            await interaction.response.send_message(await testo_per(interaction, "player_loop_traccia_disattivato", pubblica=True))
        else:
            player.queue.mode = wavelink.QueueMode.loop
            await interaction.response.send_message(await testo_per(interaction, "player_loop_traccia_attivato_la_traccia", pubblica=True))

    @comando_di_gruppo(
        "music",
        nome="queue",
        descrizione="Attiva/disattiva la ripetizione dell'intera coda.",
        sottogruppo=SG_LOOP,
    )
    async def loop_queue(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        if player.queue.mode == wavelink.QueueMode.loop_all:
            player.queue.mode = wavelink.QueueMode.normal
            await interaction.response.send_message(await testo_per(interaction, "player_loop_coda_disattivato", pubblica=True))
        else:
            player.queue.mode = wavelink.QueueMode.loop_all
            await interaction.response.send_message(await testo_per(interaction, "player_loop_coda_attivato_intera_coda", pubblica=True))

    @comando_di_gruppo("music", nome="nowplaying", descrizione="Mostra la traccia in riproduzione con una barra di avanzamento.")
    async def nowplaying(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction):
            return
        if in_gioco(interaction.guild.id):  # MUS-019: niente titoli durante «indovina la canzone»
            await interaction.response.send_message(await testo_per(interaction, "indovina_in_corso_no_titoli"), ephemeral=True)
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None or player.current is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_nessuna_traccia_in_riproduzione"), ephemeral=True
            )
            return

        traccia = player.current
        if e_annuncio(traccia):  # D203: l'annuncio ha il suo testo, non il nome del file
            await interaction.response.send_message(
                await testo_per(interaction, "music_coda_annuncio_in_onda", pubblica=True, testo=testo_annuncio(traccia))
            )
            return
        barra = build_progress_bar(player.position, traccia.length)
        righe = [
            f"{barra}",
            f"{format_duration(player.position)} / {format_duration(traccia.length)}",
        ]
        if player.queue.mode == wavelink.QueueMode.loop:
            righe.append(await testo_per(interaction, "music_np_loop_traccia", pubblica=True))
        elif player.queue.mode == wavelink.QueueMode.loop_all:
            righe.append(await testo_per(interaction, "music_np_loop_coda", pubblica=True))

        tracce_in_coda = len(player.queue)
        if tracce_in_coda > 0:
            righe.append(await testo_per(interaction, "music_np_altre_in_coda", pubblica=True, n=tracce_in_coda))

        embed = discord.Embed(
            title=truncate_title(f"🎵 {traccia.title}"),
            description="\n".join(righe),
            color=discord.Color.blurple(),
        )
        copertina = copertina_sicura(getattr(traccia, "artwork", None))  # MUS-060
        if copertina:
            embed.set_thumbnail(url=copertina)
        await interaction.response.send_message(embed=embed)

    @comando_di_gruppo(
        "music",
        nome="set",
        descrizione="Imposta il volume a un valore specifico (0-200).",
        sottogruppo=SG_VOLUME,
    )
    @app_commands.describe(level="Livello del volume, da 0 a 200")
    async def volume_set(
        self, interaction: discord.Interaction, level: app_commands.Range[int, 0, 200]
    ) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        await interaction.response.defer()  # M 8.16
        impostazioni = await load_music_settings(db, interaction.guild.id)
        livello = clamp_volume(level, impostazioni)  # MUS-047
        await player.set_volume(livello)
        await interaction.followup.send(
            await testo_per(
                interaction, "music_player_volume_limitato" if livello < level else "music_player_volume_impostato_a",
                pubblica=True, livello=livello,
            )
        )

    @comando_di_gruppo(
        "music",
        nome="up",
        descrizione="Aumenta il volume.",
        sottogruppo=SG_VOLUME,
    )
    @app_commands.describe(amount="Quanto aumentare (default 10)")
    async def volume_up(
        self, interaction: discord.Interaction, amount: app_commands.Range[int, 1, 200] = 10
    ) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        await interaction.response.defer()  # M 8.16
        impostazioni = await load_music_settings(db, interaction.guild.id)
        # MUS-047: mai oltre il massimo, ma "alza" non abbassa mai (volume gia' sopra il massimo)
        nuovo_volume = max(player.volume, clamp_volume(player.volume + amount, impostazioni))
        await player.set_volume(nuovo_volume)
        await interaction.followup.send(await testo_per(interaction, "player_volume_aumentato", pubblica=True, nuovo_volume=nuovo_volume))

    @comando_di_gruppo(
        "music",
        nome="down",
        descrizione="Diminuisce il volume.",
        sottogruppo=SG_VOLUME,
    )
    @app_commands.describe(amount="Quanto diminuire (default 10)")
    async def volume_down(
        self, interaction: discord.Interaction, amount: app_commands.Range[int, 1, 200] = 10
    ) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        await interaction.response.defer()  # M 8.16
        nuovo_volume = max(0, player.volume - amount)
        await player.set_volume(nuovo_volume)
        await interaction.followup.send(await testo_per(interaction, "player_volume_diminuito", pubblica=True, nuovo_volume=nuovo_volume))

    @comando_di_gruppo("music", nome="disconnect", descrizione="Disconnette il music bot dal canale vocale.")
    async def disconnect(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        await interaction.response.defer()  # M 8.16
        canale_id = player.channel.id if player.channel is not None else 0
        await player.disconnect()
        fleet: MusicFleet = self.bot.music_fleet
        await fleet.release_session(
            interaction.guild.id, canale_id or interaction.user.voice.channel.id
        )
        await interaction.followup.send(await testo_per(interaction, "player_disconnesso", pubblica=True))

    # ================================================================
    # Catalogo MUS (issue #126): entrare, saltare, togliere, tornare indietro
    # ================================================================
    async def _giocatore_attivo(self, interaction: discord.Interaction, dj: bool = False):
        """Controlli comuni dei comandi sulla coda: il player del canale dell'utente, o None
        (e la risposta d'errore è già partita). `dj`: vale la modalità DJ (MUS-051)."""
        if not await self.controlli_base(interaction, dj=dj):
            return None
        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return None
        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return None
        canale_player = getattr(player, "channel", None)
        canale_utente = getattr(getattr(interaction.user, "voice", None), "channel", None)
        if canale_player is not None and canale_utente is not None and canale_player.id != canale_utente.id:
            await interaction.response.send_message(await testo_per(interaction, MSG_ALTRO_CANALE), ephemeral=True)
            return None
        return player

    @comando_di_gruppo(
        "music", nome="join", descrizione="Fa entrare il music bot nel tuo canale, senza suonare."
    )
    async def join(self, interaction: discord.Interaction) -> None:
        # MUS-020
        if not await self.controlli_base(interaction):
            return
        await interaction.response.defer()
        impostazioni = await load_music_settings(db, interaction.guild.id)
        rifiuto = channel_not_allowed(
            getattr(getattr(interaction.user.voice, "channel", None), "id", 0), impostazioni, await lingua_interazione(interaction)
        )  # MUS-059
        if rifiuto:
            await interaction.followup.send(rifiuto)
            return
        worker_bot, worker_guild, errore = await self.trova_worker(
            interaction.guild.id, auto_assign=True, interaction=interaction
        )
        if errore:
            await interaction.followup.send(errore)
            return
        canale_id = interaction.user.voice.channel.id
        # Stesso blocco e stessa sessione di `accoda`: un `/music play` insieme a `/music join` non fa due connect,
        # e lo slot si libera solo se il worker non è in vocale (mai sotto un player che suona).
        async with self.bot.music_fleet.sessione(interaction.guild.id, canale_id, worker_bot, worker_guild), \
                self.blocco_canale(interaction.guild.id, canale_id):
            if worker_guild.voice_client is not None:
                await interaction.followup.send(await testo_per(interaction, "player_il_music_bot_gia_nel", pubblica=True))
                return
            gestore: MusicNodeManager | None = getattr(self.bot, "music_nodes", None)
            nodo = gestore.node_for(chiave_del_bot(worker_bot)) if gestore else None
            if nodo is None:
                await interaction.followup.send(await testo_per(interaction, "music_nessun_nodo", pubblica=True))
                return
            canale_worker = worker_guild.get_channel(canale_id)
            if canale_worker is None:
                await interaction.followup.send(
                    await testo_per(interaction, "player_non_riesco_raggiungere_il_tuo", pubblica=True)
                )
                return
            player, errore = await self.entra_in_canale(canale_worker, nodo, lingua=await lingua_interazione(interaction, pubblica=True))
            if errore:
                await interaction.followup.send(errore)
                return
            await interaction.followup.send(await testo_per(interaction, "player_sono_entrato_nel_canale_usa", pubblica=True))

    @comando_di_gruppo("music", nome="salta-a", descrizione="Salta direttamente al brano numero N della coda.", sottogruppo=SOTTOGRUPPI["music coda"])
    @app_commands.describe(numero="Posizione nella coda (1 = il prossimo brano)")
    async def skipto(
        self, interaction: discord.Interaction, numero: app_commands.Range[int, 1, 10000]
    ) -> None:
        # MUS-029
        player = await self._giocatore_attivo(interaction, dj=True)
        if player is None or await self.annuncio_non_saltabile(interaction, player):
            return
        if numero > len(player.queue):
            await interaction.response.send_message(
                await testo_per(interaction, "player_la_coda_ha_brani_il", v1=len(player.queue), numero=numero), ephemeral=True
            )
            return
        saltati = [player.queue[i] for i in range(numero - 1)]
        for _ in saltati:
            player.queue.delete(0)
        if saltati and player.queue.mode == wavelink.QueueMode.loop_all:
            player.queue.put(saltati)  # in loop-all i brani saltati vanno in fondo, non persi
        titolo = truncate_title(player.queue[0].title, 150)
        await interaction.response.defer()
        await player.skip()
        await interaction.followup.send(await testo_per(interaction, "player_salto", pubblica=True, titolo=titolo))

    @comando_di_gruppo("music", nome="previous", descrizione="Torna al brano precedente.")
    async def previous(self, interaction: discord.Interaction) -> None:
        # MUS-031
        player = await self._giocatore_attivo(interaction, dj=True)
        if player is None or await self.annuncio_non_saltabile(interaction, player):
            return
        await interaction.response.defer()  # la posizione si legge dopo: nel frattempo la coda può cambiare
        canale_id = getattr(getattr(player, "channel", None), "id", 0)
        async with self.blocco_canale(interaction.guild.id, canale_id):
            storico = player.queue.history
            posizione = (
                previous_track_position(len(storico), corrente_reale(player) is not None)
                if storico is not None
                else None
            )
            if posizione is None:
                await interaction.followup.send(
                    await testo_per(interaction, "player_non_un_brano_precedente"), ephemeral=True
                )
                return
            precedente = storico[posizione]
            if corrente_reale(player) is not None:
                # il brano in corso torna in cima alla coda e lascia lo storico: cosi' il
                # precedente di "precedente" e' ancora il brano prima, senza avanti-indietro
                player.queue.put_at(0, player.current)
                storico.delete(len(storico) - 1)
            # add_history=False: il brano ripreso e' gia' (o torna a essere) l'ultimo dello storico
            await player.play(precedente, add_history=False)
        await interaction.followup.send(await testo_per(interaction, "player_torno", pubblica=True, v1=truncate_title(precedente.title, 150)))

    @comando_di_gruppo("music", nome="history", descrizione="Mostra gli ultimi brani già suonati.")
    async def history(self, interaction: discord.Interaction) -> None:
        # MUS-032
        player = await self._giocatore_attivo(interaction)
        if player is None:
            return
        if in_gioco(interaction.guild.id):  # MUS-019: niente titoli durante «indovina la canzone»
            await interaction.response.send_message(await testo_per(interaction, "indovina_in_corso_no_titoli"), ephemeral=True)
            return
        storico = list(player.queue.history or [])
        if corrente_reale(player) is not None and storico:  # un annuncio non è nello storico
            storico = storico[:-1]  # l'ultimo è il brano in corso
        recenti = list(reversed(storico))[:MAX_HISTORY_SHOWN]
        if not recenti:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_ancora_stato_suonato_nessun"), ephemeral=True
            )
            return
        righe = [f"{i}. {truncate_title(t.title, 150)}" for i, t in enumerate(recenti, start=1)]
        embed = discord.Embed(
            title=await testo_per(interaction, "player_gia_suonati", pubblica=True),
            description="\n".join(righe)[:EMBED_DESCRIPTION_LIMIT],
            color=discord.Color.blurple(),
        )
        await interaction.response.send_message(embed=embed)

    # ================================================================
    # /music nonstop — loop 24/7 sul worker attivo (SPEC.md §9.10, parte)
    # ================================================================
    @comando_di_gruppo(
        "music",
        nome="on",
        descrizione="Attiva il loop continuo sulla coda attuale.",
        sottogruppo=SG_NONSTOP,
    )
    async def nonstop_on(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        player.queue.mode = wavelink.QueueMode.loop_all
        if not await guild_has_premium_access(interaction.guild.id, MODULE_MUSIC, bot=self.bot):
            # D30: un worker fermo in un canale vuoto è tolto a tutti i server. Senza premium
            # il loop c'è, ma a canale vuoto il bot esce come sempre.
            await interaction.response.send_message(
                await testo_per(interaction, "player_loop_continuo_attivato_sulla_coda", pubblica=True)
            )
            return
        # LIM-44: il 24/7 resta anche se il canale si svuota (come la radio).
        player.is_nonstop = True
        player.inactive_channel_tokens = None
        await interaction.response.send_message(await testo_per(interaction, "player_loop_continuo_attivato_sulla_coda_2", pubblica=True))

    @comando_di_gruppo(
        "music",
        nome="off",
        descrizione="Disattiva il loop continuo.",
        sottogruppo=SG_NONSTOP,
    )
    async def nonstop_off(self, interaction: discord.Interaction) -> None:
        if not await self.controlli_base(interaction, dj=True):
            return

        worker_guild, errore = await self._get_worker_guild(
            interaction.guild.id, auto_assign=False, interaction=interaction
        )
        if errore:
            await interaction.response.send_message(errore, ephemeral=True)
            return

        player: wavelink.Player | None = worker_guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_non_sono_connesso_nessun_canale"), ephemeral=True
            )
            return

        player.queue.mode = wavelink.QueueMode.normal
        player.is_nonstop = False
        player.inactive_channel_tokens = CANALE_VUOTO_BRANI_DEFAULT
        await interaction.response.send_message(await testo_per(interaction, "player_loop_continuo_disattivato", pubblica=True))

    # ================================================================
    # /owner-radio — radio condivisa SOLO sul bot principale,
    # playlist personale (SPEC.md §9.11). Non instradata: il bot
    # principale entra in vocale lui stesso, comando distinto da
    # tutto il resto. "Condivisa" significa che ogni server dove è
    # attiva sente la STESSA cosa nello STESSO punto — vedi core/
    # main_radio_logic.py per l'idea dell'orologio condiviso che
    # rende possibile questo senza coordinare i player tra loro in
    # tempo reale.
    # ================================================================
    def _nodo_della_radio(self, locale_richiesto: bool, lingua: str = "it") -> tuple[wavelink.Node | None, str | None]:
        """
        Il nodo del bot principale per la radio. I brani locali si
        leggono SOLO dal nodo locale (nessun nodo pubblico vede il
        filesystem di questa macchina): se la playlist ne ha, il player
        nasce lì. (nodo, None) o (None, messaggio).
        """
        gestore: MusicNodeManager | None = getattr(self.bot, "music_nodes", None)
        if gestore is None:
            return None, t(MSG_NESSUN_NODO, lingua)
        if locale_richiesto:
            nodo = gestore.locale_di(MAIN_KEY)
            if nodo is None:
                return None, (
                    t("music_player_la_playlist_ha_brani_locali_ma_il", lingua)
                )
            return nodo, None
        nodo = gestore.node_for(MAIN_KEY)
        return (nodo, None) if nodo is not None else (None, t(MSG_NESSUN_NODO, lingua))

    async def _voce_della_radio(self, guild: discord.Guild, nodo) -> RadioVoce | None:
        """La voce della radio (§14.19), solo sul nodo locale: i clip sono file di questa macchina."""
        gestore: MusicNodeManager | None = getattr(self.bot, "music_nodes", None)
        if gestore is None or nodo is None or nodo is not gestore.locale_di(MAIN_KEY):
            return None
        try:
            return await voce_della_radio(
                guild.id, config.MAIN_RADIO_LOCAL_FOLDER, config.LAVALINK_LOCAL_ROOT or config.MAIN_RADIO_LOCAL_FOLDER,
                await lingua_risposta(guild.id, pubblica=True),
            )
        except Exception:  # noqa: BLE001 - la voce è un di più: la radio parte lo stesso
            logger.warning("Voce della radio non preparata (%s).", guild.id, exc_info=True)
            return None

    async def _clip_della_radio(self, voce: RadioVoce, nodo, numero: int, titolo: str) -> list[wavelink.Playable]:
        """I clip da mettere prima del brano, già risolti dal nodo locale e segnati come voce; un errore = nessun clip."""
        try:
            clip = []
            for identificatore in await voce.identificatori_prima_di(numero, titolo):
                traccia = await self._resolve_radio_track(identificatore, nodo)
                if traccia is not None:
                    traccia.extras = {"voce_radio": True}
                    clip.append(traccia)
            return clip
        except Exception:  # noqa: BLE001
            logger.warning("Clip della radio non messi in coda.", exc_info=True)
            return []

    async def _resolve_radio_track(
        self, identifier: str, nodo: wavelink.Node | None = None
    ) -> wavelink.Playable | None:
        """
        BUG-10 / LIM-43: un identificatore "local:<percorso>" va al nodo
        locale con il percorso visto dal NODO (`Pool.fetch_tracks`, mai
        `Playable.search`, che lo trasformerebbe in una ricerca su YouTube
        Music). Tutto il resto passa dal nodo scelto per la radio.
        """
        gestore: MusicNodeManager | None = getattr(self.bot, "music_nodes", None)
        percorso = local_path_from_identifier(identifier)
        try:
            if percorso is not None:
                nodo_locale = gestore.locale_di(MAIN_KEY) if gestore else None
                if nodo_locale is None:
                    return None
                risultati = await wavelink.Pool.fetch_tracks(percorso, node=nodo_locale)
            else:
                nodo = nodo or (gestore.node_for(MAIN_KEY) if gestore else None)
                if nodo is None:
                    return None
                risultati = await self._cerca_su(identifier, nodo)
        except wavelink.exceptions.WavelinkException:
            logger.warning("Brano della radio non risolto (%s).", identifier[:80], exc_info=True)
            return None

        if not risultati:
            return None
        if isinstance(risultati, wavelink.Playlist):
            return risultati[0] if len(risultati) > 0 else None
        return risultati[0]

    @comando_di_gruppo(
        "owner-radio",
        nome="add-track",
        descrizione="Aggiunge una traccia alla playlist della radio.",
    )
    @app_commands.describe(
        query="URL o ricerca",
        label="Nome descrittivo (facoltativo)", codice="2FA"
    )
    async def nonstop_main_add_track(
        self, interaction: discord.Interaction, query: app_commands.Range[str, 1, 500],
        label: app_commands.Range[str, 1, 200] | None = None, codice: CodiceTotp | None = None
    ) -> None:
        if not await owner_totp.richiedi(interaction, codice, leggero=True):
            return
        if query.strip().startswith("local:"):
            await interaction.response.send_message(
                await testo_per(interaction, "music_player_per_i_file_della_cartella_inediti"), ephemeral=True
            )
            return

        await interaction.response.defer(ephemeral=True)

        traccia = await self._resolve_radio_track(query)
        if traccia is None:
            await interaction.followup.send(await testo_per(interaction, "player_nessun_risultato_trovato_per_questa", pubblica=True))
            return

        track_id = await main_radio_repo.add_track(
            identifier=query,
            duration_ms=traccia.length,
            label=truncate_title(label or traccia.title, 200),
            added_by=interaction.user.id,
        )
        await interaction.followup.send(
            await testo_per(interaction, "music_player_aggiunta_alla_playlist_della_radio", titolo=truncate_title(label or traccia.title, 200), track_id=track_id)
        )

    @comando_di_gruppo(
        "owner-radio",
        nome="add-local",
        descrizione="Aggiunge un file inedito alla playlist della radio.",
    )
    @app_commands.describe(
        filename="File nella cartella inediti",
        label="Nome descrittivo (facoltativo)", codice="2FA"
    )
    async def nonstop_main_add_local(
        self, interaction: discord.Interaction, filename: app_commands.Range[str, 1, 255],
        label: app_commands.Range[str, 1, 200] | None = None, codice: CodiceTotp | None = None
    ) -> None:
        if not await owner_totp.richiedi(interaction, codice, leggero=True):
            return
        if not config.MAIN_RADIO_LOCAL_FOLDER:
            await interaction.response.send_message(
                await testo_per(interaction, "music_player_main_radio_local_folder_non_e"),
                ephemeral=True,
            )
            return

        # SEC-5 / #45: il nome deve essere un nome di file semplice, e il
        # percorso risolto deve restare DENTRO la cartella inediti.
        if not await asyncio.to_thread(_nome_dentro_cartella, config.MAIN_RADIO_LOCAL_FOLDER, filename):
            await interaction.response.send_message(
                await testo_per(interaction, "music_player_nome_file_non_valido"), ephemeral=True
            )
            return

        await interaction.response.defer(ephemeral=True)

        # M 8.4: il percorso è quello che vede il NODO Lavalink (con Docker
        # è il punto di montaggio), non quello del bot.
        radice_nodo = config.LAVALINK_LOCAL_ROOT or config.MAIN_RADIO_LOCAL_FOLDER
        identificatore = local_identifier(local_path_for_node(radice_nodo, filename))

        traccia = await self._resolve_radio_track(identificatore)
        if traccia is None:
            await interaction.followup.send(
                await testo_per(interaction, "music_player_impossibile_trovare_o_leggere", filename=filename)
            )
            return

        track_id = await main_radio_repo.add_track(
            identifier=identificatore,
            duration_ms=traccia.length,
            label=label or filename,
            added_by=interaction.user.id,
        )
        await interaction.followup.send(
            await testo_per(interaction, "music_player_aggiunto_alla_playlist_della_radio", titolo=label or filename, track_id=track_id)
        )

    @comando_di_gruppo(
        "owner-radio",
        nome="remove-track",
        descrizione="Rimuove una traccia dalla playlist della radio.",
    )
    @app_commands.describe(track_id="ID della traccia", codice="2FA")
    async def nonstop_main_remove_track(
        self, interaction: discord.Interaction, track_id: int, codice: CodiceTotp | None = None
    ) -> None:
        if not await owner_totp.richiedi(interaction, codice, leggero=True):
            return
        rimossa = await main_radio_repo.remove_track(track_id)
        if rimossa:
            await interaction.response.send_message(await testo_per(interaction, "music_player_traccia_rimossa"), ephemeral=True)
        else:
            await interaction.response.send_message(
                await testo_per(interaction, "music_player_nessuna_traccia_trovata_con_questo"), ephemeral=True
            )

    @comando_di_gruppo(
        "owner-radio",
        nome="list-tracks",
        descrizione="Mostra la playlist della radio.",
    )
    async def nonstop_main_list_tracks(self, interaction: discord.Interaction) -> None:
        tracce = await main_radio_repo.list_tracks()
        if not tracce:
            await interaction.response.send_message(
                await testo_per(interaction, "music_player_la_playlist_della_radio_e_vuota"),
                ephemeral=True,
            )
            return

        righe = [
            f"`{t.id}` **{truncate_title(t.label, 150)}** ({format_duration(t.duration_ms)})"
            for t in tracce
        ]
        lingua = await lingua_interazione(interaction)
        pagine = paginate_lines(righe)  # M 8.15: descrizione entro 4096, a pagine
        view = RadioListView(pagine, interaction.user.id, lingua) if len(pagine) > 1 else None
        kwargs = {"view": view} if view is not None else {}
        await interaction.response.send_message(
            embed=pagina_embed(pagine, 0, lingua), ephemeral=True, **kwargs
        )

    @comando_di_gruppo(
        "owner-radio",
        nome="fonti",
        descrizione="Mostra lo stato delle fonti musicali (accesa, chiavi sì/no, pausa).",
    )
    async def nonstop_main_fonti(self, interaction: discord.Interaction) -> None:
        """B1 #126: una riga per fonte. Le chiavi non si mostrano mai: solo sì o no."""
        embed = discord.Embed(
            title=truncate_title(await testo_per(interaction, "music_fonti_titolo")),
            description=truncate_title(
                "\n".join(fonti_musicali.righe_stato(await lingua_interazione(interaction))), EMBED_DESCRIPTION_LIMIT
            ),
        )
        embed.set_footer(text=truncate_title(await testo_per(interaction, "music_fonti_nota"), 2048))
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @comando_di_gruppo(
        "owner-radio",
        nome="start",
        descrizione="Entra nella radio condivisa, nel punto in cui si trova ora.",
    )
    async def nonstop_main_start(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return
        if not isinstance(interaction.user, discord.Member) or interaction.user.voice is None:
            await interaction.response.send_message(
                await testo_per(interaction, "player_devi_essere_in_un_canale"), ephemeral=True
            )
            return

        if guild.voice_client is not None:
            await interaction.response.send_message(
                await testo_per(interaction, "music_player_la_radio_e_gia_attiva_su_questo"),
                ephemeral=True,
            )
            return

        if not await main_radio_repo.list_tracks():
            await interaction.response.send_message(
                await testo_per(interaction, "music_player_la_playlist_della_radio_e_vuota_2"),
                ephemeral=True,
            )
            return

        await interaction.response.defer()
        messaggio = await self._avvia_radio(guild, interaction.user.voice.channel)
        await interaction.followup.send(messaggio)

    async def _avvia_radio(self, guild: discord.Guild, canale) -> str:
        """
        Avvia la radio condivisa in `canale` dal punto in cui si trova ora
        e restituisce il messaggio per l'utente. Usata dal comando e
        dall'ingresso del bot principale in vocale (M 8.8, #45).
        """
        if guild.id in self._radio_in_avvio:
            return await testo_guild(guild, "music_player_la_radio_si_sta_gia_avviando_su")
        self._radio_in_avvio.add(guild.id)
        try:
            return await self._avvia_radio_interna(guild, canale)
        finally:
            self._radio_in_avvio.discard(guild.id)

    async def _avvia_radio_interna(self, guild: discord.Guild, canale) -> str:
        lingua = await lingua_risposta(guild.id, pubblica=True)
        tracce_db = await main_radio_repo.list_tracks()
        if not tracce_db:
            return testo_tradotto("music_player_la_playlist_della_radio_e_vuota_2", lingua)

        adesso = datetime.now(timezone.utc)
        stato = await main_radio_repo.get_state()
        if stato is None:
            # Nessuno ha mai avviato la radio - QUESTO server diventa
            # il riferimento dell'orologio condiviso, da zero.
            await main_radio_repo.set_state(track_index=0, track_started_at=adesso, is_active=True)
            indice_riferimento, inizio_riferimento = 0, adesso
        else:
            if not stato.is_active:
                await main_radio_repo.set_state(
                    track_index=stato.track_index, track_started_at=stato.track_started_at, is_active=True
                )
            indice_riferimento, inizio_riferimento = stato.track_index, stato.track_started_at

        tracce_info = [
            RadioTrackInfo(identifier=t.identifier, duration_ms=t.duration_ms) for t in tracce_db
        ]
        posizione = compute_current_position(tracce_info, indice_riferimento, inizio_riferimento, adesso)
        if posizione is None:
            return await testo_guild(guild, "music_player_stato_della_radio_incoerente")

        nodo, errore_nodo = self._nodo_della_radio(
            any(local_path_from_identifier(t.identifier) is not None for t in tracce_db), lingua,
        )
        if nodo is None:
            return errore_nodo

        traccia_corrente_db = tracce_db[posizione.track_index]
        traccia_corrente = await self._resolve_radio_track(traccia_corrente_db.identifier, nodo)
        if traccia_corrente is None:
            return (
                await testo_guild(guild, "music_player_impossibile_risolvere_la_traccia", titolo=truncate_title(traccia_corrente_db.label, 150))
            )

        player, errore = await self.entra_in_canale(canale, nodo, lingua=lingua)
        if errore:
            return errore
        # M 8.5 / LIM-44: la radio 24/7 non lascia il canale se resta vuoto
        # (né il controllo memoria né l'evento "inattivo" la toccano).
        player.is_radio = True
        player.inactive_channel_tokens = None

        # La traccia attuale parte subito, dal punto giusto: risolvere tutta una playlist lunga farebbe
        # arrivare l'inizio in ritardo di decine di secondi. Il resto della playlist, in ordine e con
        # loop (next_track_index, M 8.17), si mette in coda dopo.
        player.queue.mode = wavelink.QueueMode.loop_all
        await player.play(traccia_corrente, start=posizione.elapsed_ms_in_track)

        voce = await self._voce_della_radio(guild, nodo)  # §14.19: sigle e annunci di Yokai, solo se il server li vuole
        indice = posizione.track_index
        for numero in range(1, len(tracce_db)):
            indice = next_track_index(indice, len(tracce_db))
            traccia_futura = await self._resolve_radio_track(tracce_db[indice].identifier, nodo)
            if traccia_futura is not None:
                if voce is not None:
                    for clip in await self._clip_della_radio(voce, nodo, numero, tracce_db[indice].label):
                        await player.queue.put_wait(clip)
                await player.queue.put_wait(traccia_futura)
        if voce is not None and voce.rimasti:
            self.avvia_in_background(voce.completa())

        return testo_tradotto(
            "music_player_radio_avviata", lingua,
            titolo=truncate_title(traccia_corrente_db.label, 150), posizione=format_duration(posizione.elapsed_ms_in_track),
        )

    @commands.Cog.listener()
    async def on_voice_state_update(
        self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState
    ) -> None:
        """
        M 8.8 / #45: quando il bot PRINCIPALE si ritrova in un canale
        vocale senza un player (messo lì a mano da un admin, o rimasto
        dopo un riavvio), la radio parte da sola dal punto giusto.
        Solo il principale: i worker non caricano questo cog. Se il bot è
        entrato con /owner-radio start il player esiste già e non si
        fa nulla. Se esce, lo stato condiviso non si tocca.
        """
        if self.bot.user is None or member.id != self.bot.user.id:
            return
        if after.channel is None or member.guild.voice_client is not None:
            return
        if member.guild.id in self._radio_in_avvio:
            return
        if not await db.is_module_active_for_guild(member.guild.id, MODULE_MUSIC):
            return
        self.avvia_in_background(self._avvia_radio_da_ingresso(member.guild, after.channel))

    async def _avvia_radio_da_ingresso(self, guild: discord.Guild, canale) -> None:
        try:
            esito = await self._avvia_radio(guild, canale)
            logger.info("Radio avviata all'ingresso del bot in vocale (%s): %s", guild.id, esito)
        except Exception:
            logger.exception("Avvio automatico della radio fallito (%s).", guild.id)

    @comando_di_gruppo(
        "owner-radio",
        nome="stop",
        descrizione="Esce dalla radio su questo server.",
    )
    async def nonstop_main_stop(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return

        player: wavelink.Player | None = guild.voice_client  # type: ignore[assignment]
        if player is None:
            await interaction.response.send_message(
                await testo_per(interaction, "music_player_la_radio_non_e_attiva_su_questo"), ephemeral=True
            )
            return

        # NON tocchiamo lo stato condiviso qui: la radio "continua a
        # trasmettere" concettualmente (l'orologio condiviso avanza
        # comunque col tempo reale) anche se questo server smette di
        # ascoltare — esattamente come una vera stazione radio non si
        # ferma solo perché un ascoltatore spegne la radiolina.
        player.queue.clear()
        await player.disconnect()
        await interaction.response.send_message(await testo_per(interaction, "music_player_uscito_dalla_radio", pubblica=True))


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
