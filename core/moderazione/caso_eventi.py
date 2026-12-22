"""
core/moderazione/caso_eventi.py
===============================
Un solo punto da cui chi vuole sapere che è nato un caso di moderazione si fa avvisare (AMD-075, evento `caso`):
`moderation_repo.create_case` chiama `notifica`, gli altri moduli si registrano con `registra`. Gli ascoltatori
girano dopo, in un compito a parte: il comando di moderazione non aspetta le regole AutoMod. Un ascoltatore
che sbaglia non ferma il caso né gli altri ascoltatori.
Un secondo elenco riguarda le sole azioni fatte davvero da un moderatore tramite il bot: le conta l'anti-nuke.
Funzioni coperte: SPEC §6 (AMD-075), D63
"""

from __future__ import annotations

import asyncio
import logging
from typing import Awaitable, Callable

logger = logging.getLogger("iyokai.caso_eventi")

Ascoltatore = Callable[[int, int, int, int, str, str, str | None], Awaitable[None]]
_ascoltatori: list[Ascoltatore] = []
# Azioni distruttive su un membro fatte tramite il bot: ascoltatore(guild_id, user_id, moderator_id, action_type).
AZIONI_DISTRUTTIVE = frozenset({"ban", "tempban", "softban", "kick", "isolamento"})
_ascoltatori_azioni: list[Callable[[int, int, int, str], Awaitable[None]]] = []
_in_corso: set[asyncio.Task] = set()  # riferimenti ai compiti, o Python li può raccogliere a metà


def registra(funzione: Ascoltatore) -> None:
    if funzione not in _ascoltatori:
        _ascoltatori.append(funzione)


def rimuovi(funzione: Ascoltatore) -> None:
    if funzione in _ascoltatori:
        _ascoltatori.remove(funzione)


def notifica(guild_id: int, case_number: int, user_id: int, moderator_id: int, action_type: str, origine: str,
             motivo: str | None) -> asyncio.Task | None:
    """Avvisa gli ascoltatori in un compito a parte e lo restituisce (None se non ascolta nessuno)."""
    if not _ascoltatori:
        return None
    compito = asyncio.create_task(_avvisa(guild_id, case_number, user_id, moderator_id, action_type, origine, motivo))
    _in_corso.add(compito)
    compito.add_done_callback(_in_corso.discard)
    return compito


async def _avvisa(guild_id: int, case_number: int, user_id: int, moderator_id: int, action_type: str, origine: str,
                  motivo: str | None) -> None:
    for ascoltatore in tuple(_ascoltatori):
        try:
            await ascoltatore(guild_id, case_number, user_id, moderator_id, action_type, origine, motivo)
        except Exception:
            logger.warning("Ascoltatore dei casi in errore nel server %s", guild_id, exc_info=True)


def registra_azione(funzione) -> None:
    if funzione not in _ascoltatori_azioni:
        _ascoltatori_azioni.append(funzione)


def rimuovi_azione(funzione) -> None:
    if funzione in _ascoltatori_azioni:
        _ascoltatori_azioni.remove(funzione)


def notifica_azione(guild_id: int, user_id: int, moderator_id: int, action_type: str) -> None:
    """Avvisa, in compiti a parte, chi conta le azioni distruttive dei moderatori."""
    if action_type not in AZIONI_DISTRUTTIVE:
        return
    for ascoltatore in tuple(_ascoltatori_azioni):
        compito = asyncio.create_task(_avvisa_azione(ascoltatore, guild_id, user_id, moderator_id, action_type))
        _in_corso.add(compito)
        compito.add_done_callback(_in_corso.discard)


async def _avvisa_azione(ascoltatore, guild_id: int, user_id: int, moderator_id: int, action_type: str) -> None:
    try:
        await ascoltatore(guild_id, user_id, moderator_id, action_type)
    except Exception:
        logger.warning("Conteggio di un'azione non riuscito nel server %s", guild_id, exc_info=True)
