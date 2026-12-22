"""
core/comandi/owner_totp.py
==========================
Il controllo del codice TOTP nei comandi dell'owner: tutto ciò che esegue codice, distrugge, legge dati di persone o
parla a tutti i server passa da qui, così un account Discord rubato non basta. Al blocco parte un DM all'owner.
Funzioni coperte: blocco A (voce 12), B2 e B12 (#150)
"""

from __future__ import annotations

import logging

import discord
from discord import app_commands

from core import secondo_fattore
from core.avvisi_owner import avvisa_owner_chiave
from core.config import config
from core.i18n import testo_per

logger = logging.getLogger("iyokai.owner_totp")

CodiceTotp = app_commands.Range[str, 6, 6]  # il tipo dell'opzione `codice` dei comandi dell'owner


async def richiedi(interaction: discord.Interaction, codice: str | None) -> bool:
    """
    True se il codice è giusto; altrimenti risponde (senza dire più del necessario) e False: il chiamante si ferma.
    Va chiamata prima di `defer` e prima di qualunque lavoro. Senza `OWNER_TOTP_SECRET` si rifiuta: solo da console.
    """
    if not config.OWNER_TOTP_SECRET:
        await interaction.response.send_message(await testo_per(interaction, "owner_2fa_non_configurato"), ephemeral=True)
        return False
    try:
        esito = await secondo_fattore.verifica(config.OWNER_TOTP_SECRET, codice)
    except Exception:  # noqa: BLE001 - nel dubbio si chiude
        logger.exception("Secondo fattore non verificabile.")
        esito = secondo_fattore.Esito(False)
    if esito.appena_bloccato:
        minuti = secondo_fattore.BLOCCO_SECONDI // 60
        await avvisa_owner_chiave(interaction.client, "owner_2fa_bloccato_dm", minuti=minuti)
    if not esito.ok:
        await interaction.response.send_message(await testo_per(interaction, "owner_2fa_sbagliato"), ephemeral=True)
    return esito.ok
