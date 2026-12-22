"""
core/ticket/ticket_integrazioni_servizio.py
===========================================
Unico punto per la chiave Bloxlink di un server (TKT-088, D66, D16): la usano il comando che apre la finestra, il
profilo Roblox nel ticket e, più avanti, il pannello web. Senza chiave nel `.env` per cifrare non si salva niente, mai in
chiaro. Non solleva verso chi mostra il ticket.
Funzioni coperte: SPEC §13 (TKT-088)
Dipende da: core/ticket/ticket_integrazioni_logic.py, core/repositories/ticket_integrazioni_repo.py
"""

from __future__ import annotations

import enum
import logging

from core import ticket_integrazioni_logic as logica
from core.config import config
from core.repositories.ticket_integrazioni_repo import ticket_integrazioni_repo as repo

logger = logging.getLogger("iyokai.ticket_integrazioni")
SERVIZIO = logica.SERVIZIO_BLOXLINK


class Esito(enum.Enum):
    SALVATA = "salvata"
    TOLTA = "tolta"
    NON_VALIDA = "non_valida"
    SENZA_CIFRATURA = "senza_cifratura"  # manca la chiave del .env: non si salva
    NIENTE_DA_TOGLIERE = "niente_da_togliere"


def cifratura_pronta() -> bool:
    return bool(logica.chiave_da_config(config))


async def imposta(guild_id: int, testo: object, attore_id: int | None) -> Esito:
    """Salva la chiave scritta nella finestra; un campo vuoto la toglie."""
    if not str(testo or "").strip():
        return Esito.TOLTA if await repo.togli(guild_id, SERVIZIO) else Esito.NIENTE_DA_TOGLIERE
    chiave = logica.chiave_pulita(testo)
    if chiave is None:
        return Esito.NON_VALIDA
    cifratura = logica.chiave_da_config(config)
    if not cifratura:
        return Esito.SENZA_CIFRATURA
    await repo.salva(guild_id, SERVIZIO, logica.cifra(chiave, guild_id, SERVIZIO, cifratura), attore_id)
    return Esito.SALVATA


async def stato(guild_id: int) -> tuple[bool, bool]:
    """(c'è una chiave, è accesa)."""
    riga = await repo.leggi(guild_id, SERVIZIO)
    return (riga is not None, bool(riga and riga.attiva))


async def chiave_attiva(guild_id: int) -> str | None:
    """La chiave in chiaro solo se c'è, è accesa e si decifra. Mai solleva."""
    try:
        riga = await repo.leggi(guild_id, SERVIZIO)
        cifratura = logica.chiave_da_config(config)
        if riga is None or not riga.attiva or not cifratura:
            return None
        return logica.apri(riga.cifrato, guild_id, SERVIZIO, cifratura)
    except Exception:  # noqa: BLE001
        logger.warning("Chiave Bloxlink del server %s non letta.", guild_id, exc_info=True)
        return None


async def spegni(guild_id: int) -> bool:
    """Il servizio ha rifiutato la chiave: si spegne. Vero se era accesa (e quindi va avvisato lo staff)."""
    try:
        return await repo.spegni(guild_id, SERVIZIO)
    except Exception:  # noqa: BLE001
        logger.warning("Integrazione Bloxlink del server %s non spenta.", guild_id, exc_info=True)
        return False
