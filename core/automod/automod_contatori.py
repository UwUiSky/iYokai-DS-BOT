"""
core/automod/automod_contatori.py
=================================
Contatori delle regole AutoMod: «X violazioni in Y minuti» con scadenza in giorni. Conta le righe del registro
(`automod_action_log.contatore`) solo quando una regola scatta, mai a ogni messaggio.
Funzioni coperte: SPEC §6 (AMD-058, 059, 060, 061)
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from core.automod_regole_logic import Contatore, Soglia
from core.repositories.automod_advanced_repo import automod_advanced_repo


def inizio_finestra(contatore: Contatore, soglia: Soglia, adesso: datetime) -> datetime:
    """Dove comincia il conteggio di una soglia: i suoi minuti, ma mai oltre la scadenza in giorni del contatore."""
    inizio = adesso - timedelta(minutes=soglia.minuti)
    if contatore.scadenza_giorni is not None:
        inizio = max(inizio, adesso - timedelta(days=contatore.scadenza_giorni))
    return inizio


async def scatta(guild_id: int, user_id: int, contatore: Contatore, adesso: datetime | None = None) -> Soglia | None:
    """La soglia più alta raggiunta da questo utente, o None. Se scatta, il suo contatore riparte da zero nello stesso passo."""
    adesso = adesso or datetime.now(timezone.utc)
    soglie = sorted(contatore.soglie, key=lambda s: s.violazioni, reverse=True)
    posto = await automod_advanced_repo.consuma_se_raggiunta(
        guild_id, user_id, contatore.nome, [(s.violazioni, inizio_finestra(contatore, s, adesso)) for s in soglie])
    return None if posto is None else soglie[posto]
