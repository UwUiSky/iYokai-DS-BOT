"""
core/pannello/web_panel_lingua.py
=================================
La lingua del pannello web: segue la lingua scelta per il sito da chi lo usa. Ordine: scelta esplicita (cookie) ->
lingua personale salvata (la stessa del bot, `core.i18n.lingua_utente`) -> intestazione `Accept-Language` del
browser -> italiano. Qui ci sono solo funzioni semplici, provabili senza rete; il cablaggio sta in `web_panel_server.py`.
Funzioni coperte: SPEC §24.1 (lingua del sito), #122
Dipende da: core/base/i18n.py
"""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit

from aiohttp import web
from markupsafe import Markup, escape

from core.i18n import DEFAULT_LANGUAGE, LINGUA_RIPIEGO, LINGUE, carica_catalogo, lingua_utente, normalizza_lingua
from core.percorsi_comandi import sostituisci_percorsi_semplici

logger = logging.getLogger("iyokai.web_panel_lingua")

CHIAVE_LINGUA = web.RequestKey("lingua_pagina", str)  # la lingua di questa richiesta
# Nomi del contesto dei template: un dato di una pagina con questi nomi li nasconderebbe (`_pagina` lo rifiuta).
NOMI_RISERVATI = frozenset({"t", "th", "lingua_pagina", "lingue_sito", "descrizione_comando", "percorso_comando"})
NOME_COOKIE = "iyokai_lingua"
DURATA_COOKIE_SECONDI = 365 * 24 * 3600
MAX_INTESTAZIONE = 300  # un'intestazione Accept-Language piu' lunga si ignora: nessun browser la manda cosi'

# Il nome di ogni lingua scritto nella lingua stessa, cosi' chi non capisce la pagina trova la sua.
NOMI_LINGUE: tuple[tuple[str, str], ...] = (
    ("it", "Italiano"),
    ("en-US", "English"),
    ("de", "Deutsch"),
    ("es-ES", "Español"),
    ("fr", "Français"),
    ("ja", "日本語"),
    ("ko", "한국어"),
    ("ru", "Русский"),
    ("uk", "Українська"),
    ("zh-CN", "简体中文"),
)

_SALVATA = {"en-US": "en"}  # come `core.i18n._SALVATI`: il codice di en-US nel database
# Il codice di base di un browser (`de-AT`, `zh`, `en-GB`) e la cartella delle lingue che lo serve.
_BASE_LINGUA = {"it": "it", "en": "en-US", "de": "de", "es": "es-ES", "fr": "fr", "ja": "ja", "ko": "ko", "ru": "ru", "uk": "uk", "zh": "zh-CN"}


def lingua_da_scelta(valore: Any) -> str | None:
    """La lingua di una scelta esplicita (cookie o modulo), o None se non e' una delle 10."""
    return normalizza_lingua(valore) if isinstance(valore, str) and len(valore) <= 12 else None


def lingua_da_intestazione(intestazione: str | None) -> str | None:
    """
    La lingua preferita dal browser (`Accept-Language`, con i pesi `q=`), o None se nessuna e' tra le nostre.
    Le varianti si riportano alla lingua di base (`de-AT` -> de); `zh-TW` -> zh-CN per mancanza di meglio.
    """
    if not intestazione or len(intestazione) > MAX_INTESTAZIONE:
        return None
    candidate: list[tuple[float, int, str]] = []
    for posizione, pezzo in enumerate(intestazione.split(",")[:20]):
        codice, _, parametri = pezzo.strip().partition(";")
        peso = 1.0
        parametri = parametri.strip()
        if parametri.lower().startswith("q="):
            try:
                peso = float(parametri[2:])
            except ValueError:
                continue
        codice = codice.strip()
        if peso <= 0 or not codice or codice == "*":
            continue
        lingua = normalizza_lingua(codice) or _BASE_LINGUA.get(codice.split("-")[0].lower())
        if lingua:
            candidate.append((-peso, posizione, lingua))
    return min(candidate)[2] if candidate else None


def percorso_di_ritorno(valore: Any) -> str:
    """Dove tornare dopo il cambio di lingua: solo un percorso di questo sito, mai un indirizzo altrui."""
    if not isinstance(valore, str) or not valore.startswith("/") or valore.startswith("//") or len(valore) > 300:
        return "/"
    if "\\" in valore or any(ord(c) < 32 or ord(c) == 127 for c in valore):
        return "/"
    return valore


def ritorno_da_referer(referer: str | None, origine: str) -> str:
    """
    La pagina da cui e' partito il cambio di lingua, dall'intestazione `Referer` (il browser la manda alle pagine di questo
    stesso sito). Conta solo se l'origine e' quella del sito; il messaggio dell'ultima azione (`esito`) si toglie, cosi' non
    riappare. Niente intestazione o origine diversa: la pagina iniziale. La pagina non scrive mai il suo indirizzo nel modulo:
    due pagine d'errore restano identiche tra loro.
    """
    if not referer or len(referer) > 400:
        return "/"
    parti = urlsplit(referer)
    if f"{parti.scheme}://{parti.netloc}" != origine:
        return "/"
    domande = [(k, v) for k, v in parse_qsl(parti.query, keep_blank_values=True) if k != "esito"]
    percorso = parti.path + ("?" + urlencode(domande) if domande else "")
    return percorso_di_ritorno(percorso)


async def scegli_lingua(*, cookie: str | None, utente_id: int | None, intestazione: str | None) -> str:
    """Quale lingua usare per questa richiesta. Mai un errore: se il database non risponde si va avanti."""
    scelta = lingua_da_scelta(cookie)
    if scelta:
        return scelta
    if utente_id:
        try:
            personale = await lingua_utente(utente_id)
        except Exception:  # noqa: BLE001 - la lingua personale e' un di piu': senza database si guarda il browser
            logger.debug("Lingua personale non letta: guardo il browser.", exc_info=True)
            personale = None
        personale = normalizza_lingua(personale)
        if personale:
            return personale
    return lingua_da_intestazione(intestazione) or DEFAULT_LANGUAGE


def lingua_senza_database(*, cookie: str | None, intestazione: str | None) -> str:
    """Per le risposte date prima della sessione (limite di frequenza, origine): cookie, browser, italiano."""
    return lingua_da_scelta(cookie) or lingua_da_intestazione(intestazione) or DEFAULT_LANGUAGE


class _Sicuro(dict):
    def __missing__(self, chiave: str) -> str:
        return "{" + chiave + "}"


def testo_pagina(chiave: str, lingua: str | None = None, **valori: Any) -> str:
    """
    Il testo `chiave` nella lingua della pagina, con i segnaposto riempiti. Come `core.i18n.t`, ma un comando citato
    con il segnaposto dei comandi diventa il percorso semplice nella lingua (mai la menzione di Discord, che su una pagina web
    non si legge). Mai un errore: chiave sconosciuta = la chiave stessa.
    """
    catalogo = carica_catalogo()
    codice = normalizza_lingua(lingua) or DEFAULT_LANGUAGE
    testo = None
    for candidata in (codice, LINGUA_RIPIEGO, DEFAULT_LANGUAGE):
        testo = catalogo.get(candidata, {}).get(chiave)
        if testo is not None:
            break
    if testo is None:
        return chiave
    testo = sostituisci_percorsi_semplici(testo, codice)
    if valori:
        try:
            return testo.format_map(_Sicuro(valori))
        except (ValueError, IndexError, KeyError, AttributeError):
            return testo
    return testo


def lingue_del_server() -> tuple[tuple[str, str], ...]:
    """Le lingue che si possono scegliere per un server: come si salvano nel database (`en-US` si salva `en`) e il loro nome."""
    from core.i18n import lingue_disponibili

    disponibili = set(lingue_disponibili())
    return tuple((_SALVATA.get(codice, codice), nome) for codice, nome in NOMI_LINGUE if _SALVATA.get(codice, codice) in disponibili)


def lingua_di(request: web.Request) -> str:
    """La lingua della richiesta (italiano se il pannello non l'ha ancora scelta: pagine provate da sole)."""
    return request.get(CHIAVE_LINGUA, DEFAULT_LANGUAGE)


def _scelta_tradotta(comando: Any, lingua: str, posizione: int, base: str, inglese: str) -> str:
    """Il testo di un comando nella lingua: la traduzione se c'e', poi l'inglese, poi l'italiano."""
    if lingua == DEFAULT_LANGUAGE:
        return base
    if lingua != "en-US":
        for voce in getattr(comando, "tradotte", ()):
            if voce[0] == lingua and voce[posizione]:
                return voce[posizione]
    return inglese or base


def descrizione_comando(comando: Any, lingua: str) -> str:
    """La descrizione di un comando nella lingua della pagina (ripiego: inglese, poi italiano)."""
    return _scelta_tradotta(comando, lingua, 2, comando.descrizione, comando.descrizione_en)


def percorso_comando(comando: Any, lingua: str) -> str:
    """Il nome del comando come lo vede chi ha Discord in quella lingua (ripiego: inglese, poi italiano)."""
    return _scelta_tradotta(comando, lingua, 1, comando.percorso, comando.percorso_en)


def funzioni_testo(lingua: str):
    """
    Le due funzioni per i template di una richiesta: `t(chiave, **valori)` (testo semplice, lo protegge l'escape
    automatico) e `th(chiave, **valori)` per i testi con tag nostri (`<code>`, `<a>`): i valori si proteggono, il
    testo del catalogo no (lo scriviamo noi, mai un utente).
    """

    def testo(chiave: str, **valori: Any) -> str:
        return testo_pagina(chiave, lingua, **valori)

    def testo_html(chiave: str, **valori: Any) -> Markup:
        return Markup(testo_pagina(chiave, lingua, **{k: escape(v) for k, v in valori.items()}))  # nosec B704 — valori con escape, testo dai nostri file

    return testo, testo_html


__all__ = ["LINGUE", "NOMI_LINGUE", "NOME_COOKIE"]
