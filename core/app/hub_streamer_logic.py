"""
core/app/hub_streamer_logic.py
==============================
Hub degli streamer (D158, #108): regole pure, senza rete. Legge le risposte di Twitch (Helix) e di Kick già scaricate,
le porta a un solo formato (`DirettaHub`, `CategoriaHub`), tiene la cache condivisa in memoria (mai oltre 24 ore:
Developer Agreement di Twitch), calcola l'attesa dopo un 429 dalle intestazioni `Ratelimit-*` e decide chi compare
nella sezione «iYokai» (solo con consenso). Nessuna copia dei video: si danno solo dati e l'indirizzo del lettore ufficiale.
Funzioni coperte: SPEC D.13 (#108, D158)
Dipende da: nulla (solo libreria standard)
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, asdict
from urllib.parse import urlsplit

TWITCH, KICK = "twitch", "kick"
PIATTAFORME = (TWITCH, KICK)

PAGINA = 24  # dirette per pagina nell'API del programma
MAX_CATEGORIE = 25
MAX_PREFERITI = 50
MAX_GRIGLIA = 6  # D158: 4 di base, mai più di 6
GRIGLIA_BASE = 4
CACHE_MAX_SECONDI = 24 * 3600  # Twitch: i dati in cache al massimo 24 ore
CACHE_DIRETTE_SECONDI = 90
CACHE_CATEGORIE_SECONDI = 600
CACHE_RICERCA_SECONDI = 300
ATTESA_429_MIN, ATTESA_429_MAX = 5.0, 300.0
KICK_PAUSA_SECONDI = 1.0  # tetto nostro: 1 richiesta al secondo verso Kick

_LOGIN_TWITCH = re.compile(r"^[a-z0-9_]{1,25}$")
_SLUG_KICK = re.compile(r"^[a-z0-9_-]{1,50}$")
_HOST_ANTEPRIMA = ("jtvnw.net", "twitch.tv", "kick.com")


def canale_valido(piattaforma: str, canale: str) -> str | None:
    """Il canale in minuscolo se è ben formato per la piattaforma, altrimenti None."""
    c = (canale or "").strip().lower()
    if piattaforma == TWITCH:
        return c if _LOGIN_TWITCH.match(c) else None
    if piattaforma == KICK:
        return c if _SLUG_KICK.match(c) else None
    return None


def link_canale(piattaforma: str, canale: str) -> str:
    """Il bottone «Apri su Twitch» / «Apri su Kick»: c'è sempre."""
    return f"https://www.twitch.tv/{canale}" if piattaforma == TWITCH else f"https://kick.com/{canale}"


def anteprima_valida(url) -> str:
    """Solo https dei siti delle due piattaforme; altrimenti vuoto (mai un indirizzo scelto da altri)."""
    if not isinstance(url, str) or len(url) > 300:
        return ""
    parti = urlsplit(url)
    host = (parti.hostname or "").lower()
    if parti.scheme != "https" or not any(host == h or host.endswith("." + h) for h in _HOST_ANTEPRIMA):
        return ""
    return url


def _testo(v, massimo: int) -> str:
    return " ".join(v.split())[:massimo] if isinstance(v, str) else ""


def _intero(v) -> int:
    try:
        return max(0, int(v))
    except (TypeError, ValueError):
        return 0


@dataclass(frozen=True)
class DirettaHub:
    piattaforma: str
    canale: str
    nome: str
    titolo: str = ""
    categoria: str = ""
    categoria_id: str = ""
    spettatori: int = 0
    anteprima: str = ""
    id_diretta: str = ""
    iniziata: str = ""  # ISO 8601
    lingua: str = ""

    @property
    def link(self) -> str:
        return link_canale(self.piattaforma, self.canale)

    def come_dizionario(self) -> dict:
        d = asdict(self)
        d["link"] = self.link
        return d


@dataclass(frozen=True)
class CategoriaHub:
    piattaforma: str
    id: str
    nome: str
    immagine: str = ""

    def come_dizionario(self) -> dict:
        return asdict(self)


def _anteprima_twitch(modello) -> str:
    if not isinstance(modello, str):
        return ""
    return anteprima_valida(modello.replace("{width}", "440").replace("{height}", "248"))


def parse_twitch_dirette(payload) -> list[DirettaHub]:
    """`Get Streams`: solo le dirette vere (type live); le voci storte si saltano."""
    dati = payload.get("data") if isinstance(payload, dict) else None
    risultato: list[DirettaHub] = []
    for v in dati if isinstance(dati, list) else []:
        if not isinstance(v, dict) or v.get("type", "live") != "live":
            continue
        login = canale_valido(TWITCH, v.get("user_login", ""))
        if login is None:
            continue
        risultato.append(DirettaHub(
            piattaforma=TWITCH, canale=login, nome=_testo(v.get("user_name"), 60) or login,
            titolo=_testo(v.get("title"), 140), categoria=_testo(v.get("game_name"), 100),
            categoria_id=_testo(v.get("game_id"), 30), spettatori=_intero(v.get("viewer_count")),
            anteprima=_anteprima_twitch(v.get("thumbnail_url")), id_diretta=_testo(v.get("id"), 40),
            iniziata=_testo(v.get("started_at"), 40), lingua=_testo(v.get("language"), 10),
        ))
    return risultato


def parse_kick_dirette(payload) -> list[DirettaHub]:
    """`livestreams` di Kick (v2): la lista arriva dalla diretta più vecchia, l'ordine per spettatori lo fa `ordina`."""
    dati = payload.get("data") if isinstance(payload, dict) else None
    risultato: list[DirettaHub] = []
    for v in dati if isinstance(dati, list) else []:
        if not isinstance(v, dict):
            continue
        slug = canale_valido(KICK, v.get("slug", ""))
        if slug is None:
            continue
        categoria = v.get("category") if isinstance(v.get("category"), dict) else {}
        risultato.append(DirettaHub(
            piattaforma=KICK, canale=slug, nome=slug, titolo=_testo(v.get("stream_title"), 140),
            categoria=_testo(categoria.get("name"), 100), categoria_id=_testo(str(categoria.get("id", "")), 30),
            spettatori=_intero(v.get("viewer_count")), anteprima=anteprima_valida(v.get("thumbnail")),
            id_diretta=_testo(str(v.get("channel_id", "")), 40), iniziata=_testo(v.get("started_at"), 40),
            lingua=_testo(v.get("language"), 10),
        ))
    return risultato


def parse_kick_canali(payload) -> list[DirettaHub]:
    """`channels` di Kick (v1): solo i canali ora in diretta."""
    dati = payload.get("data") if isinstance(payload, dict) else None
    risultato: list[DirettaHub] = []
    for v in dati if isinstance(dati, list) else []:
        flusso = v.get("stream") if isinstance(v, dict) and isinstance(v.get("stream"), dict) else {}
        slug = canale_valido(KICK, v.get("slug", "")) if isinstance(v, dict) else None
        if slug is None or not flusso.get("is_live"):
            continue
        categoria = v.get("category") if isinstance(v.get("category"), dict) else {}
        risultato.append(DirettaHub(
            piattaforma=KICK, canale=slug, nome=slug, titolo=_testo(v.get("stream_title"), 140),
            categoria=_testo(categoria.get("name"), 100), categoria_id=_testo(str(categoria.get("id", "")), 30),
            spettatori=_intero(flusso.get("viewer_count")), anteprima=anteprima_valida(flusso.get("thumbnail")),
            id_diretta=_testo(str(v.get("broadcaster_user_id", "")), 40), iniziata=_testo(flusso.get("start_time"), 40),
            lingua=_testo(flusso.get("language"), 10),
        ))
    return risultato


def ordina(dirette: list[DirettaHub]) -> list[DirettaHub]:
    """Per spettatori, dal più seguito; a parità per nome (ordine stabile)."""
    return sorted(dirette, key=lambda d: (-d.spettatori, d.canale))


def parse_twitch_categorie(payload) -> list[CategoriaHub]:
    dati = payload.get("data") if isinstance(payload, dict) else None
    return [
        CategoriaHub(TWITCH, _testo(v.get("id"), 30), _testo(v.get("name"), 100), _anteprima_twitch(v.get("box_art_url")))
        for v in (dati if isinstance(dati, list) else []) if isinstance(v, dict) and v.get("id") and v.get("name")
    ][:MAX_CATEGORIE]


def parse_kick_categorie(payload) -> list[CategoriaHub]:
    dati = payload.get("data") if isinstance(payload, dict) else None
    return [
        CategoriaHub(KICK, _testo(str(v.get("id", "")), 30), _testo(v.get("name"), 100), anteprima_valida(v.get("thumbnail")))
        for v in (dati if isinstance(dati, list) else []) if isinstance(v, dict) and v.get("id") and v.get("name")
    ][:MAX_CATEGORIE]


def parse_twitch_ricerca(payload) -> list[DirettaHub]:
    """`Search Channels`: non dà gli spettatori; chi non è in onda compare con spettatori 0 e senza id di diretta."""
    dati = payload.get("data") if isinstance(payload, dict) else None
    risultato: list[DirettaHub] = []
    for v in dati if isinstance(dati, list) else []:
        if not isinstance(v, dict):
            continue
        login = canale_valido(TWITCH, v.get("broadcaster_login", ""))
        if login is None:
            continue
        risultato.append(DirettaHub(
            piattaforma=TWITCH, canale=login, nome=_testo(v.get("display_name"), 60) or login,
            titolo=_testo(v.get("title"), 140) if v.get("is_live") else "",
            categoria=_testo(v.get("game_name"), 100) if v.get("is_live") else "",
            categoria_id=_testo(v.get("game_id"), 30) if v.get("is_live") else "",
            iniziata=_testo(v.get("started_at"), 40) if v.get("is_live") else "",
            lingua=_testo(v.get("broadcaster_language"), 10),
        ))
    return risultato


def testo_ricerca_valido(testo) -> str | None:
    """3-50 caratteri, senza controlli; altrimenti None."""
    t = " ".join(str(testo or "").split())
    return t if 3 <= len(t) <= 50 and t.isprintable() else None


def attesa_dopo_429(intestazioni, adesso_epoca: float | None = None) -> float:
    """
    Quanto aspettare dopo un 429. Twitch dà `Ratelimit-Reset` (secondi dall'epoca); `Retry-After` (secondi) vale
    se c'è; senza niente si prende il minimo. Sempre tra 5 e 300 secondi: un'intestazione strana non ferma tutto.
    """
    adesso = time.time() if adesso_epoca is None else adesso_epoca
    attesa = ATTESA_429_MIN
    try:
        if "Retry-After" in intestazioni:
            attesa = float(intestazioni["Retry-After"])
        elif "Ratelimit-Reset" in intestazioni:
            attesa = float(intestazioni["Ratelimit-Reset"]) - adesso
    except (TypeError, ValueError):
        attesa = ATTESA_429_MIN
    return min(max(attesa, ATTESA_429_MIN), ATTESA_429_MAX)


class CacheHub:
    """
    La cache condivisa in memoria dei dati delle dirette. Ogni voce vive al massimo `CACHE_MAX_SECONDI` (24 ore),
    anche se chi scrive chiede di più; al massimo `capienza` voci (si butta la più vecchia).
    """

    def __init__(self, ora=time.monotonic, capienza: int = 2000) -> None:
        self._ora, self._capienza = ora, capienza
        self._voci: dict[tuple, tuple[float, object]] = {}

    def metti(self, chiave: tuple, valore, secondi: float) -> None:
        if len(self._voci) >= self._capienza and chiave not in self._voci:
            self._pulisci()
            if len(self._voci) >= self._capienza:
                self._voci.pop(min(self._voci, key=lambda k: self._voci[k][0]))
        self._voci[chiave] = (self._ora() + min(max(secondi, 0.0), CACHE_MAX_SECONDI), valore)

    def prendi(self, chiave: tuple):
        voce = self._voci.get(chiave)
        if voce is None:
            return None
        if self._ora() >= voce[0]:
            del self._voci[chiave]
            return None
        return voce[1]

    def _pulisci(self) -> None:
        adesso = self._ora()
        for k in [k for k, (fine, _) in self._voci.items() if adesso >= fine]:
            del self._voci[k]

    def __len__(self) -> int:
        return len(self._voci)


def sezione_iyokai(collegati: list[tuple[str, str, bool]], seguiti: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """
    I canali della sezione «iYokai» (D158): con consenso. `collegati`: (piattaforma, canale, mostra) di chi ha collegato il
    suo canale; `seguiti`: (piattaforma, canale) seguiti dagli avvisi live di un server. Chi ha collegato e ha scelto di non
    comparire non compare, nemmeno se un server lo segue. Senza doppioni, ordine stabile.
    """
    nascosti = {(p, c) for p, c, mostra in collegati if not mostra}
    visti: dict[tuple[str, str], None] = {}
    for p, c, mostra in collegati:
        if mostra:
            visti[(p, c)] = None
    for p, c in seguiti:
        if (p, c) not in nascosti:
            visti[(p, c)] = None
    return sorted(visti)


def pagina(elementi: list, numero: int, per_pagina: int = PAGINA) -> tuple[list, bool]:
    """(elementi della pagina, ce ne sono altre). `numero` parte da 1; fuori misura si porta nei limiti."""
    numero = max(1, numero)
    inizio = (numero - 1) * per_pagina
    return elementi[inizio : inizio + per_pagina], len(elementi) > inizio + per_pagina


def griglia_valida(canali: list[tuple[str, str]], massimo: int = MAX_GRIGLIA) -> list[tuple[str, str]]:
    """Fino a `massimo` canali validi e distinti, nell'ordine dato (la griglia ne mostra 4 di base, mai più di 6)."""
    visti: dict[tuple[str, str], None] = {}
    for p, c in canali:
        canale = canale_valido(p, c) if p in PIATTAFORME else None
        if canale is not None:
            visti.setdefault((p, canale), None)
    return list(visti)[: min(massimo, MAX_GRIGLIA)]
