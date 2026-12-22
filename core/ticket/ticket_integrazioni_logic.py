"""
core/ticket/ticket_integrazioni_logic.py
========================================
La chiave di un servizio esterno scelta dal server (TKT-088, D66): controllo del testo inserito e cifratura legata al
server e al servizio (AES-256-GCM di `core/oauth_crypto`, chiave dal `.env` come le trascrizioni). Funzioni pure, senza
Discord né database. La chiave non compare mai in un messaggio, in un log o in un errore.
Funzioni coperte: SPEC §13 (TKT-088)
Dipende da: core/web/oauth_crypto.py, core/ticket/ticket_trascrizioni_logic.py
"""

from __future__ import annotations

from cryptography.exceptions import InvalidTag

from core import oauth_crypto
from core.ticket_trascrizioni_logic import chiave_da_config

SERVIZIO_BLOXLINK = "bloxlink"
SERVIZI = (SERVIZIO_BLOXLINK,)
MIN_CHIAVE = 8
MAX_CHIAVE = 200  # anche il limite del campo della finestra


def chiave_pulita(testo: object) -> str | None:
    """La chiave inserita senza spazi ai bordi, o None se non è plausibile (vuota, troppo corta o lunga, spazi dentro,
    caratteri non ASCII o di controllo). Non dice mai perché: il testo è un segreto."""
    chiave = str(testo or "").strip()
    if not MIN_CHIAVE <= len(chiave) <= MAX_CHIAVE:
        return None
    if not all(c.isascii() and c.isprintable() and not c.isspace() for c in chiave):
        return None
    return chiave


def _aad(guild_id: int, servizio: str) -> bytes:
    return f"ticket-integrazione:{servizio}:{int(guild_id)}".encode("ascii")


def cifra(chiave: str, guild_id: int, servizio: str, chiave_cifratura: str) -> str:
    if servizio not in SERVIZI:
        raise ValueError(servizio)  # errore di programmazione, mai mostrato agli utenti
    return oauth_crypto.encrypt_token(chiave, chiave_cifratura, aad=_aad(guild_id, servizio))


def apri(cifrato: str, guild_id: int, servizio: str, chiave_cifratura: str) -> str | None:
    """La chiave in chiaro, o None se il dato è alterato, di un altro server o la chiave del `.env` è cambiata."""
    try:
        return oauth_crypto.decrypt_token(cifrato, chiave_cifratura, aad=_aad(guild_id, servizio)) or None
    except (InvalidTag, oauth_crypto.OAuthEncryptionNotConfigured, ValueError, TypeError):
        return None


__all__ = ["SERVIZIO_BLOXLINK", "SERVIZI", "chiave_pulita", "cifra", "apri", "chiave_da_config", "MAX_CHIAVE"]
