"""
core/base/bot_ready.py
======================
Attesa "il bot è pronto" sicura anche prima del login, per i
`before_loop` dei servizi periodici di core/. `wait_until_ready()` prima
del login solleva RuntimeError e discord.ext.tasks chiude il loop per
sempre; `is_ready()` invece risponde solo False. Dopo il login si aspetta
l'evento di discord.py, senza controlli periodici.
Funzioni coperte: REVIEW.md BUG-19.
"""

from __future__ import annotations

import asyncio

import discord

INTERVALLO_SECONDI = 1.0


async def attendi_bot_pronto(bot: discord.Client, intervallo: float = INTERVALLO_SECONDI) -> None:
    """
    Aspetta che il bot sia pronto. Dopo il login aspetta l'evento READY di discord.py (nessun giro a vuoto);
    prima del login l'evento non esiste ancora e si riprova ogni `intervallo` secondi.
    """
    while not bot.is_ready():
        try:
            await bot.wait_until_ready()
        except RuntimeError:  # prima del login: "Client has not been properly initialised"
            pass
        if not bot.is_ready():  # prima del login (o un finto che torna subito): mai un giro senza pausa
            await asyncio.sleep(intervallo)
