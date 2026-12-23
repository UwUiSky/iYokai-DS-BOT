"""
core/comandi/owner_totp.py
==========================
Il controllo del codice TOTP nei comandi dell'owner: tutto ciò che esegue codice, distrugge, legge dati di persone o
parla a tutti i server passa da qui, così un account Discord rubato non basta. Al blocco parte un DM all'owner.
Le pagine owner del pannello web usano lo stesso controllo (`prova`).
Funzioni coperte: blocco A (voce 12), B2 e B12 (#150)
"""

from __future__ import annotations

import logging
import time

import discord
from discord import app_commands

from core import secondo_fattore
from core.avvisi_owner import avvisa_owner_chiave
from core.config import config
from core.i18n import testo_per

logger = logging.getLogger("iyokai.owner_totp")

CodiceTotp = app_commands.Range[str, 6, 6]  # il tipo dell'opzione `codice` dei comandi dell'owner


# Un codice giusto vale una volta sola. Per i comandi che si ripetono e non fanno danni (radio, parole, AI) tiene però
# aperta la porta per un po': mettere dieci tracce non deve costare dieci codici e cinque minuti.
SECONDI_APERTO = 10 * 60
_aperto_fino = 0.0


async def prova(client: discord.Client, codice: str | None) -> bool:
    """Il codice è giusto? Un errore di lettura vale come sbagliato. Al blocco avvisa l'owner con un DM."""
    global _aperto_fino
    try:
        esito = await secondo_fattore.verifica(config.OWNER_TOTP_SECRET, codice)
    except Exception:  # noqa: BLE001 - nel dubbio si chiude
        logger.exception("Secondo fattore non verificabile.")
        return False
    if esito.appena_bloccato:
        _aperto_fino = 0.0
        await avvisa_owner_chiave(client, "owner_2fa_bloccato_dm", minuti=secondo_fattore.BLOCCO_SECONDI // 60)
    return esito.ok


async def richiedi(interaction: discord.Interaction, codice: str | None, *, leggero: bool = False) -> bool:
    """
    True se chi scrive è l'owner e il codice è giusto; altrimenti risponde e False: il chiamante si ferma.
    Con `leggero` basta un codice giusto dato negli ultimi 10 minuti, anche per un altro comando. Va chiamata prima di
    `defer` e prima di qualunque lavoro. Senza `OWNER_TOTP_SECRET` si rifiuta: solo da console.
    """
    global _aperto_fino
    if interaction.user.id != config.OWNER_ID:  # un estraneo non deve nemmeno poter far scattare il blocco
        await interaction.response.send_message(await testo_per(interaction, "owner_solo_proprietario"), ephemeral=True)
        return False
    if not config.OWNER_TOTP_SECRET:
        await interaction.response.send_message(await testo_per(interaction, "owner_2fa_non_configurato"), ephemeral=True)
        return False
    if leggero and codice is None and time.monotonic() < _aperto_fino:
        return True
    if await prova(interaction.client, codice):
        _aperto_fino = time.monotonic() + SECONDI_APERTO
        return True
    await interaction.response.send_message(await testo_per(interaction, "owner_2fa_sbagliato"), ephemeral=True)
    return False
