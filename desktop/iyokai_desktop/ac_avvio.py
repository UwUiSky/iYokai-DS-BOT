"""
desktop/iyokai_desktop/ac_avvio.py
==================================
Il client della pipe `iyokai-ac` del servizio iYokai AC (D188): apre e chiude l'avvio con Windows del driver per un torneo,
gestisce l'avviso «Riavvia ora» / tra 5 minuti (rimandabile una sola volta, lo conta il servizio), accende le sonde, dice quale
è il processo del gioco e chiede il rapporto firmato, che poi manda al bot. Funziona solo su Windows: altrove dice «non
disponibile» e non apre niente. Una richiesta per connessione, come vuole il servizio.
Funzioni coperte: SPEC D.19 (#179, D188)
Dipende da: servizio.py
"""

from __future__ import annotations

import json
import re
import secrets
import sys
import time

from . import VERSIONE
from .servizio import MAX_RAPPORTO_INVIO

NOME_PIPE = r"\\.\pipe\iyokai-ac"
MAX_RICHIESTA = 70 * 1024      # il servizio non legge oltre
MAX_RISPOSTA = 1024 * 1024     # un rapporto più grande non è valido
ATTESA_RIAVVIO_S = 300         # il conto alla rovescia di «tra 5 minuti»
RINVII_MAX = 1                 # si rimanda una volta sola
MAX_PID = 0x3FFFFFFF
# Codici d'errore del servizio (iyac_servizio.h): il resto è un errore generico di Windows.
_CODICI_SERVIZIO = {0x20000001: "torneo_chiuso", 0x20000002: "rinvio_gia_usato"}

_FIRMA = re.compile(rb"FIRMA ([0-9a-f]{128})")
_CHIAVE = re.compile(rb"CHIAVE ([0-9a-f]{128})")
_FORNITORE = re.compile(rb"FORNITORE (tpm|software)")
_NONCE = re.compile(r"[0-9a-f]{64}")


class ErroreAc(Exception):
    """`codice`: `servizio_non_raggiungibile`, `risposta_non_valida`, `richiesta_non_valida`, `torneo_chiuso`, `rinvio_gia_usato`, o la parola del servizio."""

    def __init__(self, codice: str) -> None:
        super().__init__(codice)
        self.codice = codice


class RapportoFirmato:
    """`grezzo`: le 4 righe tali e quali, come le ha scritte il servizio: il bot controlla la firma su quel testo, mai su un JSON rifatto."""

    def __init__(self, rapporto: dict, firma: str, chiave: str, fornitore: str, grezzo: str = "") -> None:
        self.rapporto, self.firma, self.chiave, self.fornitore, self.grezzo = rapporto, firma, chiave, fornitore, grezzo


def e_windows(piattaforma: str | None = None) -> bool:
    return (piattaforma or sys.platform).startswith("win")


class PipeWindows:
    """Apre la pipe, scrive la richiesta, legge la risposta, chiude. `apri(nome, modo)` si sostituisce nelle prove."""

    def __init__(self, apri=None) -> None:
        self._apri = apri or (lambda nome, modo: open(nome, modo, buffering=0))

    def richiedi(self, richiesta: bytes) -> bytes:
        if not isinstance(richiesta, bytes) or not 0 < len(richiesta) <= MAX_RICHIESTA:
            raise ErroreAc("richiesta_non_valida")
        try:
            f = self._apri(NOME_PIPE, "r+b")
        except OSError:  # il servizio non c'è, è occupato o non ci lascia entrare
            raise ErroreAc("servizio_non_raggiungibile") from None
        try:
            f.write(richiesta)
            return f.read(MAX_RISPOSTA + 1)
        except OSError:
            raise ErroreAc("servizio_non_raggiungibile") from None
        finally:
            f.close()


class ClientAc:
    """I comandi del servizio. Fuori da Windows ogni comando torna `None` e non apre niente."""

    def __init__(self, pipe=None, piattaforma: str | None = None, ora=time.time) -> None:
        self.disponibile = e_windows(piattaforma)
        self._pipe = pipe if pipe is not None else PipeWindows()
        self._ora = ora
        self._copertura: dict | None = None
        self._conto_fino_a: float | None = None

    # ---------------------------------------------------------------- trasporto
    def _chiedi(self, richiesta: bytes) -> bytes:
        try:
            risposta = self._pipe.richiedi(richiesta)
        except OSError:
            raise ErroreAc("servizio_non_raggiungibile") from None
        if not isinstance(risposta, bytes) or not risposta or len(risposta) > MAX_RISPOSTA:
            raise ErroreAc("risposta_non_valida")
        return risposta

    def _json(self, richiesta: bytes) -> dict:
        try:
            dati = json.loads(self._chiedi(richiesta).decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            raise ErroreAc("risposta_non_valida") from None
        if not isinstance(dati, dict):
            raise ErroreAc("risposta_non_valida")
        if isinstance(dati.get("errore"), str):
            raise ErroreAc(dati["errore"][:40])
        copertura = dati.get("copertura")
        if isinstance(copertura, dict):
            self._copertura = copertura
        return dati

    def _esito(self, richiesta: bytes, chiave: str) -> dict:
        """AVVIO e RIAVVIO: `{<chiave>: ok|errore, codice, copertura}`."""
        dati = self._json(richiesta)
        if dati.get(chiave) != "ok":
            codice = dati.get("codice")
            raise ErroreAc(_CODICI_SERVIZIO.get(codice, "errore_servizio") if isinstance(codice, int) else "risposta_non_valida")
        return dati

    # ---------------------------------------------------------------- comandi
    def stato(self) -> dict | None:
        return self._json(b"STATO") if self.disponibile else None

    def avvia(self) -> dict | None:
        """Per un torneo con l'AC: il driver parte con Windows. Se non era già partito con Windows serve un riavvio."""
        return self._esito(b"AVVIO apri", "avvio") if self.disponibile else None

    def chiudi(self) -> dict | None:
        """Il torneo è finito: il driver torna a partire solo su richiesta."""
        return self._esito(b"AVVIO chiudi", "avvio") if self.disponibile else None

    def sonde(self, accendi: bool) -> dict | None:
        return self._json(b"SONDE accendi" if accendi else b"SONDE spegni") if self.disponibile else None

    def gioco(self, pid: int) -> dict | None:
        """Il processo del gioco, per l'inventario degli overlay."""
        if isinstance(pid, bool) or not isinstance(pid, int) or not 0 < pid <= MAX_PID:
            raise ErroreAc("richiesta_non_valida")
        return self._json(f"GIOCO {pid}".encode("ascii")) if self.disponibile else None

    def riavvio_ora(self) -> dict | None:
        return self._riavvio(b"RIAVVIO ora", None) if self.disponibile else None

    def riavvio_tra_5_minuti(self) -> dict | None:
        return self._riavvio(b"RIAVVIO attesa", ATTESA_RIAVVIO_S) if self.disponibile else None

    def rimanda_riavvio(self) -> dict | None:
        """Una volta sola: la seconda non si chiede nemmeno al servizio. Il conto riparte da 5 minuti."""
        if not self.disponibile:
            return None
        if int((self._copertura or {}).get("rinvii") or 0) >= RINVII_MAX:
            raise ErroreAc("rinvio_gia_usato")
        return self._riavvio(b"RIAVVIO rimanda", ATTESA_RIAVVIO_S)

    def _riavvio(self, richiesta: bytes, attesa_s: int | None) -> dict:
        dati = self._esito(richiesta, "riavvio")
        self._conto_fino_a = self._ora() + attesa_s if attesa_s else None
        return dati

    # ---------------------------------------------------------------- pulsante e avviso
    def stato_pulsante(self) -> str:
        """`non_disponibile` | `avvia` (da premere) | `riavvio_necessario` | `pronto` (il driver è partito con Windows)."""
        if not self.disponibile:
            return "non_disponibile"
        c = self._copertura or {}
        if c.get("riavvio_necessario"):
            return "riavvio_necessario"
        return "pronto" if c.get("torneo_aperto") and c.get("partito_con_windows") else "avvia"

    def avviso(self) -> dict | None:
        """
        L'avviso del riavvio, o None se non serve: `azioni` (`ora`, `tra_5_minuti`, e `rimanda` solo con un conto in corso e un rinvio
        ancora libero) e `scade_tra_s` (secondi al riavvio, None se il conto non è partito).
        """
        if not self.disponibile or not (self._copertura or {}).get("riavvio_necessario"):
            return None
        conto = self._conto_fino_a is not None
        azioni = ["ora", "tra_5_minuti"]
        if conto and int(self._copertura.get("rinvii") or 0) < RINVII_MAX:
            azioni.append("rimanda")
        return {"azioni": azioni, "scade_tra_s": max(0, int(round(self._conto_fino_a - self._ora()))) if conto else None}

    # ---------------------------------------------------------------- rapporto
    def rapporto(self, nonce: str | None = None) -> RapportoFirmato | None:
        """Il rapporto firmato, a quattro righe (rapporto, firma, chiave, fornitore). Il nonce (64 esadecimali) deve tornare uguale."""
        if not self.disponibile:
            return None
        nonce = nonce if nonce is not None else secrets.token_hex(32)
        if not isinstance(nonce, str) or not _NONCE.fullmatch(nonce):
            raise ErroreAc("richiesta_non_valida")
        grezzo = self._chiedi(b"RAPPORTO " + nonce.encode("ascii"))
        if not grezzo.endswith(b"\n"):
            try:  # una risposta di errore è una riga sola, senza a capo
                dati = json.loads(grezzo.decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                raise ErroreAc("risposta_non_valida") from None
            if isinstance(dati, dict) and isinstance(dati.get("errore"), str):
                raise ErroreAc(dati["errore"][:40])
            raise ErroreAc("risposta_non_valida")
        righe = grezzo[:-1].split(b"\n")
        if len(righe) != 4:
            raise ErroreAc("risposta_non_valida")
        m_firma, m_chiave, m_fornitore = _FIRMA.fullmatch(righe[1]), _CHIAVE.fullmatch(righe[2]), _FORNITORE.fullmatch(righe[3])
        try:
            rapporto = json.loads(righe[0].decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            raise ErroreAc("risposta_non_valida") from None
        if not (m_firma and m_chiave and m_fornitore) or not isinstance(rapporto, dict) or rapporto.get("nonce") != nonce \
                or rapporto.get("versione") != 1:
            raise ErroreAc("risposta_non_valida")
        try:
            testo = grezzo.decode("ascii")  # il servizio scrive solo ASCII
        except UnicodeDecodeError:
            raise ErroreAc("risposta_non_valida") from None
        return RapportoFirmato(rapporto, m_firma.group(1).decode(), m_chiave.group(1).decode(), m_fornitore.group(1).decode(), testo)

    def invia_rapporto(self, servizio, match: int) -> dict | None:
        """
        Prende un nonce dal bot, chiede il rapporto firmato al servizio con quel nonce e lo manda tale e quale. Il bot decide:
        qui non si valuta niente. Il nonce lo sceglie il server, mai il programma.
        """
        if not self.disponibile:
            return None
        firmato = self.rapporto(servizio.ac_nonce())
        if firmato is None:
            return None
        return servizio.ac_rapporto(match, firmato.grezzo, VERSIONE)


__all__ = ["ClientAc", "ErroreAc", "MAX_RAPPORTO_INVIO", "NOME_PIPE", "PipeWindows", "RapportoFirmato", "e_windows"]
