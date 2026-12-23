"""
core/base/i18n.py
=================
NF-06 / D58 (#77, SPEC §21): tutti i testi del bot in una cartella per lingua
(file `testi.json` in `locales`, una cartella per lingua; codici di Discord: it, en-US, de, es-ES, fr, ja, ko, ru, uk, zh-CN).
Le lingue nuove partono vuote: ripiego lingua -> en-US -> it. Un solo modulo legge le lingue.
Il codice salvato nel database resta `it` / `en` (alias di `en-US`).

Quale lingua si usa
-------------------
- Risposta pubblica: la lingua del SERVER (`/admin-bot lingua set`).
- Risposta che vede solo l'utente: la sua lingua PERSONALE (`/utility lingua`)
  se l'ha scelta, altrimenti quella del server.
- Fuori da un server (DM): la lingua personale, altrimenti l'italiano.
- Mai un errore: se il database non risponde si torna all'italiano.

`t(chiave, lingua, **valori)` non solleva mai: lingua o chiave sconosciute
ricadono sull'italiano e poi sulla chiave stessa.
Un comando si cita con il segnaposto `{cmd:percorso italiano}`, mai scritto a mano (core/comandi/percorsi_comandi.py).
Un testo nuovo si aggiunge in it e en-US; un test fallisce se le chiavi o i segnaposto non coincidono.
`scripts/controlla_lingue.py` riassume lo stato di ogni lingua.
"""

from __future__ import annotations

import json
import logging
import pathlib
from typing import Any

logger = logging.getLogger("iyokai.i18n")

LINGUE: tuple[str, ...] = ("it", "en-US", "de", "es-ES", "fr", "ja", "ko", "ru", "uk", "zh-CN")
# Ogni lingua con il suo nome, scritto nella lingua stessa: chi la cerca la riconosce anche se non capisce le altre.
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
DEFAULT_LANGUAGE = "it"
LINGUA_RIPIEGO = "en-US"
CARTELLA_LOCALES = pathlib.Path(__file__).resolve().parent.parent.parent / "locales"
FILE_TESTI = "testi.json"
FILE_COMANDI = "comandi.json"
# Codici storici o di Discord che puntano a una cartella.
_ALIAS: dict[str, str] = {"en": "en-US", "en-GB": "en-US"}
# Il database ammette solo questi codici (CHECK di `user_language`): `en-US` si salva come `en`.
_SALVATI: dict[str, str] = {"en-US": "en"}

_CATALOGO: dict[str, dict[str, str]] = {}


def normalizza_lingua(codice: Any) -> str | None:
    """Il codice della cartella (`en` -> `en-US`), o None se la lingua non esiste."""
    if not isinstance(codice, str):
        return None
    codice = _ALIAS.get(codice, codice)
    return codice if codice in LINGUE else None


def cartella_lingua(lingua: str) -> pathlib.Path:
    return CARTELLA_LOCALES / lingua


def percorso_testi(lingua: str) -> pathlib.Path:
    return cartella_lingua(lingua) / FILE_TESTI


def percorso_comandi(lingua: str) -> pathlib.Path:
    return cartella_lingua(lingua) / FILE_COMANDI


def lingue_presenti() -> tuple[str, ...]:
    """Le lingue che hanno la cartella su disco (nell'ordine di `LINGUE`)."""
    return tuple(l for l in LINGUE if cartella_lingua(l).is_dir())


def carica_catalogo(forza: bool = False) -> dict[str, dict[str, str]]:
    """Legge i file delle lingue (una volta sola). Un file mancante o rotto dà un catalogo vuoto per quella lingua; un testo vuoto vale «da tradurre» e si ignora."""
    if _CATALOGO and not forza:
        return _CATALOGO
    _CATALOGO.clear()
    for lingua in LINGUE:
        try:
            dati = json.loads(percorso_testi(lingua).read_text(encoding="utf-8"))
            _CATALOGO[lingua] = {k: v for k, v in dati.items() if isinstance(k, str) and isinstance(v, str) and v}
        except (OSError, ValueError):
            logger.error("Catalogo delle lingue illeggibile: %s/%s", lingua, FILE_TESTI)
            _CATALOGO[lingua] = {}
    return _CATALOGO


def lingue_disponibili() -> tuple[str, ...]:
    """I codici (come si salvano nel database) delle lingue che hanno almeno un testo tradotto."""
    catalogo = carica_catalogo()
    return tuple(_SALVATI.get(l, l) for l in LINGUE if catalogo.get(l))


def lingue_da_scegliere() -> tuple[tuple[str, str], ...]:
    """(codice da salvare, nome) di ogni lingua tradotta: l'elenco unico per i comandi e per il pannello."""
    pronte = set(lingue_disponibili())
    return tuple((_SALVATI.get(codice, codice), nome) for codice, nome in NOMI_LINGUE if _SALVATI.get(codice, codice) in pronte)


class _Sicuro(dict):
    def __missing__(self, chiave: str) -> str:
        return "{" + chiave + "}"


def t(key: str, language: str | None = None, **valori: Any) -> str:
    """Il testo `key` nella lingua richiesta, con i segnaposto riempiti con `valori`."""
    catalogo = carica_catalogo()
    lingua = normalizza_lingua(language) or DEFAULT_LANGUAGE
    testo = None
    for candidata in (lingua, LINGUA_RIPIEGO, DEFAULT_LANGUAGE):
        testo = catalogo.get(candidata, {}).get(key)
        if testo is not None:
            break
    if testo is None:
        return key
    if "{cmd:" in testo:
        # I percorsi dei comandi si scrivono nella lingua di chi legge (core/comandi/percorsi_comandi.py).
        from core.percorsi_comandi import sostituisci_percorsi

        testo = sostituisci_percorsi(testo, lingua)
    if valori:
        try:
            return testo.format_map(_Sicuro(valori))
        except (ValueError, IndexError, KeyError, AttributeError):
            return testo
    return testo


class ErroreTesto(ValueError):
    """
    Un errore da dire a chi ha scritto il comando: porta la CHIAVE del testo e i suoi segnaposto, non la frase.
    Chi lo cattura lo traduce con `errore.testo(lingua)` (o `testo_errore(errore, lingua)`).
    `str(errore)` è la chiave: se qualcuno lo mostra senza tradurre si vede la chiave, mai una frase sbagliata.
    """

    def __init__(self, chiave: str, /, **valori: Any) -> None:
        # `chiave` e' solo posizionale: un segnaposto del testo puo' chiamarsi anche `chiave` (es. «{chiave}»).
        super().__init__(chiave)
        self.chiave = chiave
        self.valori = valori

    def testo(self, lingua: str | None = None) -> str:
        # Un valore con un suo `.testo(lingua)` (es. una descrizione di tipo) si traduce nella stessa lingua.
        valori = {k: (v.testo(lingua) if callable(getattr(v, "testo", None)) else v) for k, v in self.valori.items()}
        return t(self.chiave, lingua, **valori)


def testo_errore(errore: BaseException, lingua: str | None = None) -> str:
    """Il testo di un errore nella lingua richiesta: tradotto se è un `ErroreTesto`, altrimenti com'è."""
    if isinstance(errore, ErroreTesto):
        return errore.testo(lingua)
    return str(errore)


def lingua_valida(codice: Any) -> bool:
    """Una lingua che si può salvare: ha testi tradotti (it, en, e le nuove quando avranno testi)."""
    return isinstance(codice, str) and codice in lingue_disponibili()


def da_locale_discord(locale: Any) -> str | None:
    """La cartella per un locale di Discord (`en-GB` -> `en-US`), o None se non la gestiamo."""
    testo = str(getattr(locale, "value", locale) or "")
    return normalizza_lingua(testo)


def lingua_iniziale_del_server(guild: Any) -> str:
    """
    CFG-029: la lingua di partenza di un server nuovo, dalla lingua scelta su Discord (`preferred_locale`).
    Italiano resta italiano; inglese (anche en-GB) diventa `en`; ogni altra lingua, che non ha ancora testi
    suoi, parte dall'inglese. Il codice è quello che si salva nel database (`it` o `en`).
    """
    lingua = da_locale_discord(getattr(guild, "preferred_locale", None))
    return "it" if lingua == DEFAULT_LANGUAGE or lingua is None else "en"


async def lingua_utente(user_id: int | None) -> str | None:
    """La lingua personale scelta dall'utente, o None."""
    if not user_id:
        return None
    from core.repositories.user_language_repo import user_language_repo

    valore = await user_language_repo.get(user_id)
    return valore if lingua_valida(valore) else None


async def lingua_server(guild_id: int | None) -> str:
    if not guild_id:
        return DEFAULT_LANGUAGE
    from core.database import db

    valore = await db.get_guild_language(guild_id)
    return valore if lingua_valida(valore) else DEFAULT_LANGUAGE


async def lingua_risposta(guild_id: int | None, user_id: int | None = None, *, pubblica: bool = False) -> str:
    """Quale lingua usare. `pubblica=True`: la risposta la vedono tutti, quindi decide il server."""
    try:
        if not pubblica:
            personale = await lingua_utente(user_id)
            if personale:
                return personale
        return await lingua_server(guild_id)
    except Exception:
        logger.debug("Lingua non letta dal database: uso l'italiano.", exc_info=True)
        return DEFAULT_LANGUAGE


async def lingua_interazione(interaction: Any, *, pubblica: bool = False) -> str:
    """Come `lingua_risposta`, partendo da un'interazione di Discord (tollerante: mai eccezioni)."""
    try:
        guild_id = getattr(getattr(interaction, "guild", None), "id", None)
        user_id = getattr(getattr(interaction, "user", None), "id", None)
        if not isinstance(guild_id, int):
            guild_id = None
        if not isinstance(user_id, int):
            user_id = None
        return await lingua_risposta(guild_id, user_id, pubblica=pubblica)
    except Exception:
        return DEFAULT_LANGUAGE


async def testo_per(interaction: Any, key: str, *, pubblica: bool = False, **valori: Any) -> str:
    return t(key, await lingua_interazione(interaction, pubblica=pubblica), **valori)


async def testo_guild(guild: Any, key: str, **valori: Any) -> str:
    """Come `testo_per`, ma per i messaggi senza interazione (log, staff): decide la lingua del server."""
    guild_id = getattr(guild, "id", guild)
    return t(key, await lingua_risposta(guild_id if isinstance(guild_id, int) else None, pubblica=True), **valori)


async def imposta_lingua_utente(user_id: int, scelta: str | None) -> str | None:
    """
    Un solo punto per scrivere la lingua personale (comando e futuro pannello).
    `scelta` None o "server": toglie la preferenza. Solleva ValueError per una lingua non ammessa.
    Restituisce la lingua salvata, o None se è stata tolta.
    """
    from core.repositories.user_language_repo import user_language_repo

    if scelta is None or scelta == "server":
        await user_language_repo.clear(user_id)
        return None
    if not lingua_valida(scelta):
        raise ValueError(scelta)
    await user_language_repo.set(user_id, scelta)
    return scelta
