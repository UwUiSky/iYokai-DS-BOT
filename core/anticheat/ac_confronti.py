"""
core/anticheat/ac_confronti.py
==============================
Il punto unico dei confronti tra PC di iYokai AC (AC6): legge i conteggi delle altre persone, ne ricava i segnali (cloni,
forme diverse dalla maggioranza, firmware diverso per la stessa versione del BIOS) e ricorda le voci del rapporto.
I valori dei cloni passano sempre da HMAC con la chiave `AC_CONFRONTI_CHIAVE` (solo nel .env); senza chiave si saltano.
Solo avvisi per lo staff, mai ban (D164, D190 §8).
Funzioni coperte: SPEC D.19 (#179, D187 §7.1, D190 §7.5, AC6)
Dipende da: core/anticheat/ac_confronti_logic.py, core/repositories/ac_confronti_repo.py
"""

from __future__ import annotations

import logging
import os

from core import ac_confronti_logic as logica
from core.repositories.ac_confronti_repo import ConfrontiRepository
from core.repositories.ac_confronti_repo import confronti_repo as repo


logger = logging.getLogger("iyokai.ac")
VARIABILE_CHIAVE = "AC_CONFRONTI_CHIAVE"
_avvisato = False


def _chiave() -> bytes | None:
    """La chiave segreta dei confronti dal .env. Senza, i cloni non si confrontano: lo si dice una volta nel log."""
    global _avvisato
    valore = os.getenv(VARIABILE_CHIAVE, "").strip()
    if len(valore) >= 32:
        return valore.encode("utf-8")
    if not _avvisato:
        _avvisato = True
        logger.warning("Confronti dei cloni spenti: %s manca o è più corta di 32 caratteri.", VARIABILE_CHIAVE)
    return None


def _voci(dati: dict) -> list:
    return logica.proteggi(logica.voci(dati), _chiave())


def _repo(pool) -> ConfrontiRepository:
    """Lo stesso pool del chiamante (il servizio AC), se lo dà; altrimenti quello del bot."""
    return ConfrontiRepository(pool_provider=lambda: pool) if pool is not None else repo


async def segnali(dati: dict, user_id: int, pool=None) -> list[str]:
    """I nomi dei segnali dei confronti per questo rapporto (già ripulito)."""
    elenco = _voci(dati)
    if not elenco:
        return []
    r = _repo(pool)
    tipi, chiavi, valori = [v.tipo for v in elenco], [v.chiave for v in elenco], [v.valore for v in elenco]
    uguali = await r.uguali(tipi, chiavi, valori, user_id)
    modelli = await r.modelli(tipi, chiavi, user_id)
    altri = [v for v in elenco if v.tipo not in logica.TIPI_UNICI]
    distribuzioni = await r.distribuzioni([v.tipo for v in altri], [v.chiave for v in altri], user_id) if altri else {}
    return logica.segnali(elenco, uguali, modelli, distribuzioni)


async def impara(dati: dict, user_id: int, pulito: bool, pool=None) -> None:
    """Ricorda le voci del rapporto: quelle delle maggioranze solo se il rapporto è pulito (livello «ok»)."""
    elenco = logica.da_imparare(_voci(dati), pulito)
    if elenco:
        await _repo(pool).impara([v.tipo for v in elenco], [v.chiave for v in elenco], [v.valore for v in elenco], user_id)
