"""
core/moderazione/ban_rete.py
============================
D190 §8, D183: il ban globale sulla rete iYokai. Parte solo con la conferma di una persona dello staff iYokai (il comando
dell'owner chiede «sei sicuro?» prima di chiamare `conferma`). Segna la persona a vita (`core/moderazione/ban_vita.py`) e il bot lo annuncia nei
server della rete che vogliono riceverlo (scelti dal chiamante), con il numero del ban. Dove la persona è staff non si annuncia.
Un server che non risponde non ferma gli altri. Il proprietario del bot e i bot non si bannano dalla rete.
Funzioni coperte: D190 §8 (#182)
Dipende da: core/moderazione/ban_vita.py, core/sicurezza/rete_protezione.py
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import discord

from core import ban_vita
from core.i18n import testo_guild

logger = logging.getLogger("iyokai.ban_rete")

MAX_SERVER = 100  # lo stesso tetto del ban globale tra server


class ErroreBanRete(Exception):
    """La persona non si può bannare dalla rete (proprietario del bot)."""


@dataclass(frozen=True)
class Esito:
    numero: int
    annunciati: int
    gia_segnato: bool


async def _testo(guild, chiave: str, **valori) -> str:
    return await testo_guild(guild, chiave, **valori)


async def _manda(bot, guild: discord.Guild, embed: discord.Embed) -> bool:
    from core import rete_protezione
    from core.repositories.rete_repo import rete_repo

    return await rete_protezione._manda_agli_owner(bot, guild, await rete_repo.impostazioni(guild.id), embed=embed)


async def conferma(bot, user_id: int, motivo: str | None, server: list, *, salta) -> Esito:
    """
    `server`: i server della rete che vogliono ricevere l'annuncio. `salta(guild, user_id)`: True dove la persona è staff.
    Se la persona era già segnata non si riannuncia.
    """
    from core.config import config

    if user_id == config.OWNER_ID:
        raise ErroreBanRete("proprietario")
    prima = await ban_vita.segno_di(user_id)
    segno = prima or await ban_vita.segna(user_id, motivo)
    if prima is not None:
        return Esito(segno["numero"], 0, True)
    annunciati = 0
    for guild in server[:MAX_SERVER]:
        try:
            if await salta(guild, user_id):
                continue
            embed = discord.Embed(
                title=await _testo(guild, "banrete_titolo"),
                description=(await _testo(guild, "banrete_corpo", utente=f"<@{user_id}>", id=user_id, numero=segno["numero"],
                                          motivo=discord.utils.escape_mentions(segno["motivo"])))[:4096],
                color=discord.Color.red(),
            )
            if await _manda(bot, guild, embed):
                annunciati += 1
        except Exception as errore:  # un server che non risponde non ferma gli altri
            logger.warning("Annuncio del ban della rete non consegnato nel server %s (%s).", getattr(guild, "id", "?"), type(errore).__name__)
    return Esito(segno["numero"], annunciati, False)
