"""
core/pannello/web_panel_accessi.py
==================================
W9: un accesso al pannello da una rete mai vista avvisa la persona in privato (interruttore personale, acceso di base,
al massimo un messaggio ogni 12 ore). Della rete si salva solo l'impronta firmata, mai l'indirizzo.
Funzioni coperte: SPEC §24.1
Dipende da: core/repositories/web_panel_accessi_repo.py, core/pannello/web_panel_logic.py
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import logging

import discord

from core.i18n import lingua_risposta, t
from core.repositories.web_panel_accessi_repo import web_panel_accessi_repo
from core.web_panel_logic import chiave_rete

logger = logging.getLogger("iyokai.web_panel_accessi")

ORE_TRA_DUE_AVVISI = 12
_in_volo: set[asyncio.Task] = set()  # un compito senza riferimento può sparire prima di finire


async def _manda(bot, user_id: int, indirizzo_dati: str) -> None:
    try:
        lingua = await lingua_risposta(None, user_id)
        utente = bot.get_user(user_id) or await bot.fetch_user(user_id)
        await utente.send(t("pw_accesso_nuova_rete", lingua, pagina=indirizzo_dati), allowed_mentions=discord.AllowedMentions.none())
    except Exception:  # noqa: BLE001 - DM chiusi, utente non trovato, Discord fermo: l'accesso va avanti
        logger.info("Avviso di un nuovo accesso non recapitato all'utente %s.", user_id, exc_info=True)


async def dopo_accesso(bot, user_id: int, ip: str, chiave: str, url_pubblico: str) -> None:
    """Da chiamare dopo un accesso riuscito. Non solleva mai e non fa aspettare il messaggio."""
    try:
        impronta = hmac.new(chiave.encode(), chiave_rete(ip).encode(), hashlib.sha256).hexdigest()
        if not await web_panel_accessi_repo.segna_rete(user_id, impronta):
            return
        if not await web_panel_accessi_repo.prenota_avviso(user_id, ORE_TRA_DUE_AVVISI):
            return
    except Exception:  # noqa: BLE001
        logger.warning("Accesso al pannello non registrato per l'utente %s.", user_id, exc_info=True)
        return
    compito = asyncio.create_task(_manda(bot, user_id, f"{url_pubblico.rstrip('/')}/miei-dati"))
    _in_volo.add(compito)
    compito.add_done_callback(_in_volo.discard)
