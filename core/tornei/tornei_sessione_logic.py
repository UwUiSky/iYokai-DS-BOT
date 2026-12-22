"""
core/tornei/tornei_sessione_logic.py
====================================
Regole pure della registrazione cifrata dell'intera sessione di un torneo con l'AC (D197): catena dei pezzi, firma, chiavi e tetti.
Funzioni coperte: SPEC D.20 (TR1, #179)
Dipende da: niente (la stessa catena è nel Desktop, `tornei_sessione.py`: un test li confronta)
"""

from __future__ import annotations

import hashlib
import hmac
import re

CATENA_INIZIALE = "0" * 64
MAX_PEZZI = 20000  # un pezzo ogni 60 secondi: oltre 13 giorni
MAX_BYTE_PEZZO = 512 * 1024 * 1024
TETTO_PREDEFINITO_MB = 4000
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def e_sha256(valore: object) -> bool:
    return isinstance(valore, str) and bool(_SHA256.match(valore))


def catena_successiva(precedente: str, numero: int, sha256: str) -> str:
    """`sha256(precedente || numero a 4 byte || impronta)`: togliere o cambiare un pezzo rompe tutti i successivi."""
    return hashlib.sha256(bytes.fromhex(precedente or CATENA_INIZIALE) + int(numero).to_bytes(4, "big") + bytes.fromhex(sha256)).hexdigest()


def chiave_di_firma(chiave: bytes) -> bytes:
    """La chiave che firma è diversa da quella che cifra, ma nasce dalla stessa (HMAC con una etichetta)."""
    return hmac.new(chiave, b"iyokai-sessione-firma", hashlib.sha256).digest()


def firma_catena(chiave: bytes, sessione_id: int, numero: int, catena: str) -> str:
    return hmac.new(chiave_di_firma(chiave), f"{int(sessione_id)}:{int(numero)}:{catena}".encode(), hashlib.sha256).hexdigest()


def firma_valida(chiave: bytes, sessione_id: int, numero: int, catena: str, firma: object) -> bool:
    return e_sha256(firma) and hmac.compare_digest(firma_catena(chiave, sessione_id, numero, catena), firma)


def controlla_catena(righe: list[dict], chiave: bytes, sessione_id: int) -> dict:
    """
    Rilegge i pezzi in ordine: `{ok, primo_errore, motivo}`. Motivi: `numero` (buco o doppione), `catena` (non torna), `firma`.
    Serve alla revisione: un pezzo tolto o cambiato si vede da qui.
    """
    precedente = CATENA_INIZIALE
    for atteso, r in enumerate(sorted(righe, key=lambda x: x["numero"])):
        if r["numero"] != atteso:
            return {"ok": False, "primo_errore": atteso, "motivo": "numero"}
        if catena_successiva(precedente, r["numero"], r["sha256"]) != r["catena"]:
            return {"ok": False, "primo_errore": atteso, "motivo": "catena"}
        if not firma_valida(chiave, sessione_id, r["numero"], r["catena"], r["firma"]):
            return {"ok": False, "primo_errore": atteso, "motivo": "firma"}
        precedente = r["catena"]
    return {"ok": True, "primo_errore": None, "motivo": None}
