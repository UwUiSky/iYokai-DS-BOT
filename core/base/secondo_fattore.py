"""
core/base/secondo_fattore.py
============================
Il secondo fattore dei comandi che eseguono codice sulla macchina del bot (`/owner system eval`, `/owner system shell`,
`/owner cog load`, aggiornamento a caldo): un codice TOTP a 6 cifre (RFC 6238, SHA-1, 30 secondi) da un'app di
autenticazione, con il segreto in `OWNER_TOTP_SECRET` (base32). Senza segreto questi comandi si rifiutano: si fanno
solo da console. Un codice vale una volta sola (niente replay) e si confronta a tempo costante.
Funzioni coperte: blocco A (voce 12)
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import struct
import time
from dataclasses import dataclass

from core.confronto_sicuro import uguali
from core.database import db

PASSO_SECONDI = 30
CIFRE = 6
FINESTRA_PASSI = 1  # si accetta anche il passo prima e quello dopo (orologi leggermente diversi)

# Tentativi sbagliati: dopo MAX_ERRORI di fila ogni codice si rifiuta (anche quello giusto) per BLOCCO_SECONDI.
# Così chi avesse preso l'account Discord dell'owner non può provare tutti i codici a ripetizione.
MAX_ERRORI = 5
BLOCCO_SECONDI = 15 * 60


@dataclass
class Stato:
    ultimo_passo: int = 0  # un passo già accettato non vale una seconda volta
    errori: int = 0
    bloccato_fino: float = 0.0


@dataclass(frozen=True)
class Esito:
    ok: bool
    appena_bloccato: bool = False  # questo errore ha fatto scattare il blocco: va avvisato l'owner


def _chiave(segreto_base32: str) -> bytes | None:
    pulito = (segreto_base32 or "").replace(" ", "").replace("-", "").upper()
    if len(pulito) < 16:  # meno di 80 bit non è un segreto
        return None
    try:
        return base64.b32decode(pulito + "=" * (-len(pulito) % 8))
    except (binascii.Error, ValueError):
        return None


def codice_al_passo(segreto_base32: str, passo: int) -> str | None:
    """Il codice di un passo di 30 secondi (RFC 4226 con contatore = passo). None se il segreto non è valido."""
    chiave = _chiave(segreto_base32)
    if chiave is None:
        return None
    firma = hmac.new(chiave, struct.pack(">Q", passo), hashlib.sha1).digest()
    scarto = firma[-1] & 0x0F
    numero = (struct.unpack(">I", firma[scarto:scarto + 4])[0] & 0x7FFFFFFF) % (10 ** CIFRE)
    return str(numero).zfill(CIFRE)


def valuta(segreto_base32: str, codice: str | None, momento: float, stato: Stato) -> Esito:
    """
    Giudica il codice e aggiorna `stato`. Giusto = di questo momento (o del passo accanto) e non già usato: il passo
    (e i precedenti) si consuma. Segreto assente o storto e codice non di 6 cifre si rifiutano senza contare.
    """
    testo = (codice or "").strip()
    if momento < stato.bloccato_fino:
        return Esito(False)
    if not (testo.isascii() and testo.isdigit() and len(testo) == CIFRE) or _chiave(segreto_base32) is None:
        return Esito(False)
    centro = int(momento // PASSO_SECONDI)
    trovato = None
    for passo in range(centro - FINESTRA_PASSI, centro + FINESTRA_PASSI + 1):  # tutti i passi: tempo di calcolo costante
        atteso = codice_al_passo(segreto_base32, passo)
        if atteso is not None and uguali(atteso, testo) and passo > stato.ultimo_passo:
            trovato = passo
    if trovato is None:
        stato.errori += 1
        if stato.errori < MAX_ERRORI:
            return Esito(False)
        stato.errori, stato.bloccato_fino = 0, momento + BLOCCO_SECONDI
        return Esito(False, appena_bloccato=True)
    stato.errori, stato.ultimo_passo = 0, trovato
    return Esito(True)


async def verifica(segreto_base32: str, codice: str | None, *, adesso: float | None = None) -> Esito:
    """`valuta` sullo stato salvato, con la riga bloccata: due prove insieme non possono usare lo stesso codice."""
    momento = adesso if adesso is not None else time.time()
    async with db.pool.acquire() as conn, conn.transaction():
        await conn.execute("INSERT INTO secondo_fattore_stato (id) VALUES (1) ON CONFLICT (id) DO NOTHING")
        riga = await conn.fetchrow(
            "SELECT ultimo_passo, errori, bloccato_fino FROM secondo_fattore_stato WHERE id = 1 FOR UPDATE"
        )
        stato = Stato(**dict(riga))
        esito = valuta(segreto_base32, codice, momento, stato)
        await conn.execute(
            "UPDATE secondo_fattore_stato SET ultimo_passo = $1, errori = $2, bloccato_fino = $3 WHERE id = 1",
            stato.ultimo_passo, stato.errori, stato.bloccato_fino,
        )
    return esito
