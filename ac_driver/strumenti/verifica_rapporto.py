"""
ac_driver/strumenti/verifica_rapporto.py
========================================
Verifica lato server della risposta RAPPORTO del servizio iYokaiAC: formato a 4 righe, firma
ECDSA P-256 sulla riga del rapporto, nonce uguale a quello dato dal server, chiave attesa.
È il modello per la rotta del bot che riceverà i rapporti (non ancora scritta).
Funzioni coperte: SPEC D.16, D165.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

try:  # importabile sia come modulo del pacchetto sia come file singolo
    from .elenco import chiave_da_xy, verifica_grezza
except ImportError:  # pragma: no cover
    from elenco import chiave_da_xy, verifica_grezza  # type: ignore[no-redef]

MAX_RISPOSTA = 1024 * 1024
_NONCE = re.compile(r"[0-9a-f]{64}")
_FIRMA = re.compile(rb"FIRMA ([0-9a-f]{128})")
_CHIAVE = re.compile(rb"CHIAVE ([0-9a-f]{128})")
_FORNITORE = re.compile(rb"FORNITORE (tpm|software)")


@dataclass
class RapportoVerificato:
    rapporto: dict
    chiave: bytes
    tpm: bool


def verifica(risposta: bytes, nonce_atteso: str, chiave_attesa: bytes | None = None) -> RapportoVerificato:
    """ValueError se qualcosa non torna. `chiave_attesa` è la chiave registrata per quel PC (se c'è)."""
    if not _NONCE.fullmatch(nonce_atteso):
        raise ValueError("nonce atteso non valido")
    if not risposta or len(risposta) > MAX_RISPOSTA or not risposta.endswith(b"\n"):
        raise ValueError("risposta vuota, troppo grande o troncata")
    righe = risposta[:-1].split(b"\n")
    if len(righe) != 4:
        raise ValueError("servono 4 righe")
    testo, riga_firma, riga_chiave, riga_fornitore = righe
    m_firma = _FIRMA.fullmatch(riga_firma)
    m_chiave = _CHIAVE.fullmatch(riga_chiave)
    m_fornitore = _FORNITORE.fullmatch(riga_fornitore)
    if not (m_firma and m_chiave and m_fornitore):
        raise ValueError("righe di firma non valide")
    chiave = bytes.fromhex(m_chiave.group(1).decode("ascii"))
    if chiave_attesa is not None and chiave != chiave_attesa:
        raise ValueError("chiave diversa da quella registrata")
    if not verifica_grezza(chiave_da_xy(chiave), testo, bytes.fromhex(m_firma.group(1).decode("ascii"))):
        raise ValueError("firma non valida")
    try:
        rapporto = json.loads(testo.decode("ascii"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("rapporto non leggibile") from exc
    if not isinstance(rapporto, dict) or rapporto.get("nonce") != nonce_atteso or rapporto.get("versione") != 1:
        raise ValueError("nonce o versione diversi")
    return RapportoVerificato(rapporto=rapporto, chiave=chiave, tpm=m_fornitore.group(1) == b"tpm")
