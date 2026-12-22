"""
core/app/desktop_dispositivi.py
===============================
L'avviso «nuovo dispositivo collegato» di iYokai Desktop (SPEC D.1): un messaggio privato alla persona, con il nome
del dispositivo e come toglierlo. Se i messaggi privati sono chiusi l'avviso si perde in silenzio: il collegamento
è già stato fatto dalla persona con il suo comando, e l'elenco dei dispositivi resta consultabile.
Funzioni coperte: SPEC D.1 (#108)
Dipende da: core/base/i18n.py
"""

from __future__ import annotations

import logging

import discord

from core.i18n import lingua_risposta, t

logger = logging.getLogger("iyokai.desktop")


async def avvisa_nuovo_dispositivo(client, user_id: int, nome: str) -> bool:
    """True se il messaggio è partito. Non solleva mai: un DM perso non annulla il collegamento."""
    try:
        lingua = await lingua_risposta(None, user_id)
        utente = client.get_user(user_id) or await client.fetch_user(user_id)
        await utente.send(
            t("desktop_nuovo_dispositivo", lingua, nome=nome), allowed_mentions=discord.AllowedMentions.none()
        )
        return True
    except Exception:  # noqa: BLE001 - DM chiusi, utente non trovato, Discord fermo
        logger.info("Avviso di nuovo dispositivo non recapitato all'utente %s.", user_id, exc_info=True)
        return False
