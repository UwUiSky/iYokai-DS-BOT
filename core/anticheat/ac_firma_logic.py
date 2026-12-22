"""
core/anticheat/ac_firma_logic.py
================================
Firma del rapporto di iYokai AC: legge la risposta a 4 righe del servizio (rapporto, firma, chiave, fornitore), controlla la firma
ECDSA P-256 sul testo grezzo e il nonce, e genera i nonce monouso. W1: l'impronta del corpo (testo prima della sezione `tpm`)
che la quote del TPM deve coprire. Funzioni pure, provabili senza Discord né database.
Funzioni coperte: SPEC D.18, D164, D210
Dipende da: `cryptography`; il formato è in ac_driver/docs/PROGETTO.md §4
"""

from __future__ import annotations

import hashlib
import re
import secrets
from dataclasses import dataclass

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

from core.json_sicuro import carica_json

NONCE_SCADE_SECONDI = 600
MAX_NONCE_APERTI = 10      # per persona: quelli più vecchi si tolgono
MAX_BYTE_RISPOSTA = 1024 * 1024

# I motivi (codici interni, mai testo libero): finiscono nel segnale per lo staff e nella risposta al programma.
MOTIVI = ("formato", "firma", "nonce", "chiave")

_NONCE = re.compile(r"[0-9a-f]{64}")
_FIRMA = re.compile(rb"FIRMA ([0-9a-f]{128})")
_CHIAVE = re.compile(rb"CHIAVE ([0-9a-f]{128})")
_FORNITORE = re.compile(rb"FORNITORE (tpm|software)")


class ErroreFirma(ValueError):
    """`motivo` è uno di MOTIVI."""

    def __init__(self, motivo: str):
        super().__init__(motivo)
        self.motivo = motivo


@dataclass(frozen=True)
class RapportoFirmato:
    rapporto: dict
    chiave: str  # 128 hex minuscoli
    tpm: bool
    corpo_sha256: str = ""   # W1: SHA-256 del testo prima della sezione `tpm` (la quote lo copre), "" se la sezione non c'è


INIZIO_TPM = b',"tpm":{"presente":'   # come la scrive il servizio (rapporto.c, tpm.c): il corpo è il testo prima di qui


def corpo_sha256(testo: bytes) -> str:
    """W1: l'impronta del corpo del rapporto, il testo grezzo firmato fino alla sezione `tpm` esclusa; "" se non c'è."""
    fine = testo.find(INIZIO_TPM)
    return hashlib.sha256(testo[:fine]).hexdigest() if fine > 0 else ""


def nuovo_nonce() -> str:
    return secrets.token_hex(32)


def nonce_valido(nonce: object) -> bool:
    return isinstance(nonce, str) and _NONCE.fullmatch(nonce) is not None


def _verifica(chiave: bytes, testo: bytes, firma: bytes) -> bool:
    try:
        pubblica = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), b"\x04" + chiave)
        der = encode_dss_signature(int.from_bytes(firma[:32], "big"), int.from_bytes(firma[32:], "big"))
        pubblica.verify(der, testo, ec.ECDSA(hashes.SHA256()))
    except (InvalidSignature, ValueError):  # punto fuori dalla curva = ValueError
        return False
    return True


def leggi_risposta(risposta: object) -> RapportoFirmato:
    """
    La risposta `RAPPORTO` così com'è (testo ASCII, 4 righe, a capo finale). La firma si controlla sul testo grezzo della prima riga,
    PRIMA di leggere il JSON. Solleva `ErroreFirma` (`formato`, `firma`, `nonce`).
    """
    if not isinstance(risposta, str) or not risposta.isascii():
        raise ErroreFirma("formato")
    grezza = risposta.encode("ascii")
    if not grezza or len(grezza) > MAX_BYTE_RISPOSTA or not grezza.endswith(b"\n"):
        raise ErroreFirma("formato")
    righe = grezza[:-1].split(b"\n")
    if len(righe) != 4:
        raise ErroreFirma("formato")
    testo, riga_firma, riga_chiave, riga_fornitore = righe
    m_firma, m_chiave, m_fornitore = _FIRMA.fullmatch(riga_firma), _CHIAVE.fullmatch(riga_chiave), _FORNITORE.fullmatch(riga_fornitore)
    if not (m_firma and m_chiave and m_fornitore):
        raise ErroreFirma("formato")
    chiave = m_chiave.group(1)
    if not _verifica(bytes.fromhex(chiave.decode("ascii")), testo, bytes.fromhex(m_firma.group(1).decode("ascii"))):
        raise ErroreFirma("firma")
    try:
        rapporto = carica_json(testo)
    except ValueError:
        raise ErroreFirma("formato") from None
    if not isinstance(rapporto, dict) or rapporto.get("versione") != 1 or not nonce_valido(rapporto.get("nonce")):
        raise ErroreFirma("nonce")
    return RapportoFirmato(rapporto, chiave.decode("ascii"), m_fornitore.group(1) == b"tpm", corpo_sha256(testo))
