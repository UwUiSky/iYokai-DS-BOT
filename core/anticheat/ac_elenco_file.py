"""
core/anticheat/ac_elenco_file.py
================================
L'elenco firmato di iYokai AC (schede DMA, produttori di FPGA, driver vulnerabili) letto da un file scelto dall'owner
(`AC_ELENCO_FILE`) e controllato con la chiave pubblica dell'elenco (`AC_ELENCO_PUBBLICA`, 128 esadecimali X || Y, la stessa di
`IyacElencoChiave` in `servizio/elenco.c`). Un file assente, troppo grande, storto o non firmato non si serve mai. Data e impronta
SHA-256 (sul file intero, come le calcola il servizio) servono al controllo W4. Il file si rilegge quando cambia, senza riavvio.
Funzioni coperte: SPEC D.18 (#179, D165)
Dipende da: ac_driver/strumenti/elenco.py (le stesse regole del servizio)
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
from dataclasses import dataclass

logger = logging.getLogger("iyokai.ac_elenco")

VARIABILE_FILE = "AC_ELENCO_FILE"
VARIABILE_PUBBLICA = "AC_ELENCO_PUBBLICA"
_PUBBLICA = re.compile(r"[0-9a-f]{128}")


@dataclass(frozen=True)
class ElencoServito:
    testo: bytes
    data: str
    sha256: str


_cache: dict = {}   # una sola voce: (percorso, chiave, data modifica, peso) -> ElencoServito | None


def _pulisci_cache() -> None:
    _cache.clear()


def _leggi(percorso: str, pubblica_xy: bytes) -> tuple[ElencoServito | None, str]:
    """(elenco, motivo): il motivo è una parola fissa, mai testo del file."""
    from ac_driver.strumenti import elenco as regole   # le regole sono quelle del servizio: un solo punto
    try:
        with open(percorso, "rb") as f:
            dati = f.read(regole.MAX_BYTE + 1)
    except OSError:
        return None, "file_non_leggibile"
    if len(dati) > regole.MAX_BYTE:
        return None, "troppo_grande"
    try:
        letto = regole.verifica(dati, pubblica_xy)
    except ValueError:
        return None, "non_valido"
    return ElencoServito(dati, letto.data, hashlib.sha256(dati).hexdigest()), "ok"


def servito(ambiente: dict) -> ElencoServito | None:
    """L'elenco buono da dare ai Desktop e da usare per W4, o None (senza file, senza chiave o con un file che non passa i controlli)."""
    percorso = (ambiente.get(VARIABILE_FILE) or "").strip()
    pubblica = (ambiente.get(VARIABILE_PUBBLICA) or "").strip().lower()
    if not percorso or _PUBBLICA.fullmatch(pubblica) is None:
        return None
    try:
        stato = os.stat(percorso)
    except OSError:
        chiave = (percorso, pubblica, None, None)
    else:
        chiave = (percorso, pubblica, stato.st_mtime_ns, stato.st_size)
    if chiave in _cache:
        return _cache[chiave]
    try:
        risultato, motivo = _leggi(percorso, bytes.fromhex(pubblica))
    except (ValueError, ImportError):   # chiave fuori dalla curva, o regole dell'elenco non disponibili
        risultato, motivo = None, "chiave_o_regole"
    if risultato is None:
        logger.warning("Elenco AC non servito: %s", motivo)
    _cache.clear()
    _cache[chiave] = risultato
    return risultato
