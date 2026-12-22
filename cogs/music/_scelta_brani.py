"""
cogs/music/_scelta_brani.py
===========================
Quali dei brani trovati entrano in coda: durata, parole vietate, paese, video oltre 8 ore. Nessun comando.
Funzioni coperte: SPEC §9 (MUS-015, MUS-017, MUS-044, MUS-062)
"""

from __future__ import annotations

from dataclasses import dataclass

import wavelink

from core.i18n import t as testo_tradotto
from core.music_capitoli_logic import video_troppo_lungo
from core.music_logic import MAX_PLAYLIST_TRACKS, format_duration, truncate_playlist_tracks, truncate_title
from core.music_paese_logic import paese_effettivo, togli_non_disponibili
from core.music_settings_logic import msg_brano_troppo_lungo, title_blocked, track_too_long
from core.music_spotify_mercati import arricchisci as paesi_spotify


def _troppo_lungo(traccia, impostazioni) -> bool:
    return track_too_long(
        getattr(traccia, "length", 0), impostazioni, getattr(traccia, "is_stream", False)
    )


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
