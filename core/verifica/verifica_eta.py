"""
core/verifica/verifica_eta.py
=============================
Verifica dell'età con selfie per il bot NSFW (D204, #94), dietro un'interfaccia unica: un fornitore esterno fa il selfie e la
stima, a noi torna solo «maggiorenne sì/no» (e, se c'è, l'età stimata). Il selfie non passa mai da qui e non si conserva:
si scrivono solo esito, data e fornitore. Il fornitore si sceglie da `.env` (`NSFW_ETA_FORNITORE`); senza chiavi la verifica
è spenta e vale l'età dichiarata (core/nsfw/nsfw_eta.py). Le sessioni sono monouso, legate alla persona e scadono.
Funzioni coperte: SPEC §16.10 (NF-23, D204)
Dipende da: core/nsfw/nsfw_eta.py, core/repositories/nsfw_eta_verifica_repo.py
"""

from __future__ import annotations

import hashlib
import logging
import secrets
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Mapping

from core import nsfw_eta
from core.config import config
from core.repositories.nsfw_eta_verifica_repo import nsfw_eta_verifica_repo

logger = logging.getLogger(__name__)

DURATA_SESSIONE = timedelta(hours=1)
TENTATIVI_AL_GIORNO = 3
LUNGHEZZA_MASSIMA_CORPO = 65536  # il webhook è piccolo: oltre questo si rifiuta
PERCORSO_RITORNO = "/nsfw-eta/ritorno"
PERCORSO_WEBHOOK = "/api/nsfw-eta/webhook/{fornitore}"

# esiti per la pagina (chiudi_da_ritorno) e codici di avvio
VERIFICATA = "verificata"
MINORENNE = "minorenne"
ATTESA = "attesa"
NON_CONCLUSA = "non_conclusa"
SCADUTA = "scaduta"
SPENTA = "spenta"
BLOCCATO = "bloccato"
GIA = "gia"
TROPPE = "troppe"
ERRORE = "errore"
SENZA_INDIRIZZO = "senza_indirizzo"


class Esito(Enum):
    MAGGIORENNE = "maggiorenne"
    MINORENNE = "minorenne"
    IN_ATTESA = "in_attesa"  # la persona non ha ancora finito (o il fornitore sta ancora controllando)
    NON_CONCLUSIVO = "non_conclusivo"  # finita senza un risultato sull'età (foto non valida, abbandono, scaduta)


@dataclass(frozen=True)
class SessioneAvviata:
    sessione_id: str
    url: str  # dove mandare la persona: sempre un indirizzo del fornitore


@dataclass(frozen=True)
class Risultato:
    esito: Esito
    eta_stimata: int | None = None


class ErroreVerificaEta(Exception):
    """Il fornitore non risponde o dà una risposta che non si può usare. Il messaggio non contiene chiavi né dati personali."""


class FornitoreVerificaEta(ABC):
    nome: str

    @abstractmethod
    async def avvia(self, riferimento: str, ritorno: str, lingua: str) -> SessioneAvviata:
        """Apre una sessione. `riferimento` è un codice casuale nostro (mai l'ID Discord), `ritorno` l'indirizzo dopo il selfie."""

    @abstractmethod
    async def esito(self, sessione_id: str) -> Risultato:
        """Chiede al fornitore (con la nostra chiave) com'è andata la sessione: non ci si fida mai del solo corpo del webhook."""

    @abstractmethod
    def firma_valida(self, corpo: bytes, intestazioni: Mapping[str, str]) -> bool:
        """La firma del webhook (e la data, contro i rinvii)."""

    @abstractmethod
    def sessione_da_webhook(self, corpo: bytes) -> tuple[str, str] | None:
        """`(id della sessione, riferimento)` dal corpo di un webhook già firmato, `None` se non è quello che serve."""

    async def elimina(self, sessione_id: str) -> None:
        """Chiede al fornitore di cancellare la sessione dopo l'esito (facoltativo)."""


async def leggi_con_tetto(flusso, tetto: int) -> bytes | None:
    """Tutto il corpo di un flusso aiohttp, a pezzi (un solo `read(n)` dà solo i byte già arrivati). `None` oltre il tetto."""
    pezzi: list[bytes] = []
    letti = 0
    async for pezzo in flusso.iter_any():
        letti += len(pezzo)
        if letti > tetto:
            return None
        pezzi.append(pezzo)
    return b"".join(pezzi)


def fornitore_attivo() -> FornitoreVerificaEta | None:
    """Il fornitore scelto in `.env`, `None` se la verifica è spenta o mancano le chiavi."""
    nome = config.NSFW_ETA_FORNITORE
    if nome == "didit":
        from core.verifica_eta_didit import DiditFornitore

        return DiditFornitore.da_config()
    return None


def e_attiva() -> bool:
    return fornitore_attivo() is not None and bool(config.WEB_PANEL_PUBLIC_URL)


async def puo_verificare(user_id: int, stato: str) -> bool:
    """Se la pagina offre il bottone: fornitore attivo, persona non bloccata e non ancora verificata."""
    if not e_attiva() or stato == nsfw_eta.BLOCCATO:
        return False
    return await nsfw_eta_verifica_repo.verifica_di(user_id) is None


def _impronta(stato: str) -> str:
    return hashlib.sha256(stato.encode()).hexdigest()


def _adesso() -> datetime:
    return datetime.now(timezone.utc)


async def avvia(user_id: int, lingua: str) -> tuple[str, str | None]:
    """
    Apre la verifica per la persona. Torna `(codice, indirizzo)`: l'indirizzo c'è solo con `ATTESA`.
    Altri codici: SPENTA, BLOCCATO (minorenne), GIA (già verificata maggiorenne), TROPPE, ERRORE.
    """
    fornitore = fornitore_attivo()
    if fornitore is None:
        return SPENTA, None
    base = (config.WEB_PANEL_PUBLIC_URL or "").rstrip("/")
    if not base:
        return SENZA_INDIRIZZO, None
    if await nsfw_eta.stato_di(user_id) == nsfw_eta.BLOCCATO:
        return BLOCCATO, None
    verifica = await nsfw_eta_verifica_repo.verifica_di(user_id)
    if verifica is not None and verifica["esito"] == "maggiorenne":
        return GIA, None
    return await _apri(fornitore, user_id, base, lingua)


async def _apri(fornitore: FornitoreVerificaEta, user_id: int, base: str, lingua: str) -> tuple[str, str | None]:
    """Prenota il tentativo, poi chiama il fornitore. Se il fornitore non apre la sessione il posto si libera."""
    stato = secrets.token_urlsafe(32)
    riferimento = secrets.token_hex(16)
    adesso = _adesso()
    if not await nsfw_eta_verifica_repo.prenota_sessione(
        user_id, fornitore.nome, riferimento, _impronta(stato), adesso + DURATA_SESSIONE, adesso - timedelta(days=1),
        TENTATIVI_AL_GIORNO,
    ):
        return TROPPE, None
    try:
        aperta = await fornitore.avvia(riferimento, f"{base}{PERCORSO_RITORNO}?s={stato}", lingua)
    except ErroreVerificaEta as errore:
        await nsfw_eta_verifica_repo.annulla_prenotazione(riferimento)
        logger.warning("Verifica età: il fornitore %s non ha aperto la sessione: %s", fornitore.nome, errore)
        return ERRORE, None
    await nsfw_eta_verifica_repo.conferma_sessione(riferimento, aperta.sessione_id)
    return ATTESA, aperta.url


async def _chiudi(fornitore: FornitoreVerificaEta, riga) -> str:
    """Legge l'esito dal fornitore e, se è finale, chiude la sessione (una volta sola) e scrive il risultato."""
    if riga["usata"] or riga["scade_il"] <= _adesso():
        verifica = await nsfw_eta_verifica_repo.verifica_di(riga["user_id"])
        if riga["usata"] and verifica is not None:
            return VERIFICATA if verifica["esito"] == "maggiorenne" else MINORENNE
        return SCADUTA if not riga["usata"] else NON_CONCLUSA
    try:
        risultato = await fornitore.esito(riga["sessione_id"])
    except ErroreVerificaEta as errore:
        logger.warning("Verifica età: esito non letto da %s: %s", fornitore.nome, errore)
        return ATTESA
    if risultato.esito is Esito.IN_ATTESA:
        return ATTESA
    scritto = None if risultato.esito is Esito.NON_CONCLUSIVO else risultato.esito.value
    eta = risultato.eta_stimata if risultato.eta_stimata is not None and 0 < risultato.eta_stimata < 130 else None
    utente = await nsfw_eta_verifica_repo.consuma(riga["sessione_id"], riga["fornitore"], scritto, eta)
    if utente is None:  # un altro giro l'ha già chiusa
        return await _chiudi_gia_chiusa(riga["user_id"])
    try:
        await fornitore.elimina(riga["sessione_id"])
    except ErroreVerificaEta as errore:  # la cancellazione presso il fornitore è un di più: l'esito è già scritto
        logger.info("Verifica età: sessione non cancellata presso %s: %s", fornitore.nome, errore)
    if risultato.esito is Esito.MINORENNE:
        await nsfw_eta.segnala_minorenne(utente, 0, None, "verifica dell'età con selfie: minorenne")
        return MINORENNE
    return NON_CONCLUSA if scritto is None else VERIFICATA


async def _chiudi_gia_chiusa(user_id: int) -> str:
    verifica = await nsfw_eta_verifica_repo.verifica_di(user_id)
    if verifica is None:
        return NON_CONCLUSA
    return VERIFICATA if verifica["esito"] == "maggiorenne" else MINORENNE


async def chiudi_da_ritorno(user_id: int, stato: str) -> str:
    """Il ritorno della persona sul sito: lo stato deve essere suo, di una sessione viva. Torna uno dei codici dell'esito."""
    fornitore = fornitore_attivo()
    if fornitore is None:
        return SPENTA
    if not isinstance(stato, str) or not 20 <= len(stato) <= 100:
        return SCADUTA
    riga = await nsfw_eta_verifica_repo.sessione_per_stato(_impronta(stato))
    if riga is None or riga["user_id"] != user_id or riga["fornitore"] != fornitore.nome:
        return SCADUTA
    return await _chiudi(fornitore, riga)


async def chiudi_da_webhook(nome_fornitore: str, corpo: bytes, intestazioni: Mapping[str, str]) -> int:
    """Il webhook del fornitore. Torna lo stato HTTP: 401 firma, 400 corpo, 404 sconosciuto, 200 preso (anche se già chiuso)."""
    fornitore = fornitore_attivo()
    if fornitore is None or fornitore.nome != nome_fornitore:
        return 404
    if len(corpo) > LUNGHEZZA_MASSIMA_CORPO:
        return 400
    if not fornitore.firma_valida(corpo, intestazioni):
        return 401
    dati = fornitore.sessione_da_webhook(corpo)
    if dati is None:
        return 200  # un evento che non ci serve
    sessione_id, riferimento = dati
    riga = await nsfw_eta_verifica_repo.sessione_per_id(fornitore.nome, sessione_id)
    if riga is None or not secrets.compare_digest(riga["riferimento"], riferimento):
        return 200  # sessione che non conosciamo o non coincide: nessuna scrittura, nessuna informazione
    await _chiudi(fornitore, riga)
    return 200
