"""
core/utilita/strumenti_servizio.py
==================================
I punti unici (D16) di tre scelte dei comandi: il gruppo di canali del lockdown (MOD-092), i pesi dei ruoli nei sondaggi e il colore predefinito degli embed.
Li usano i comandi (`/admin-messaggi embed colore`, i pesi dei sondaggi, il menu del lockdown) e la pagina «Strumenti» del sito. Errori: `ErroreTesto` con la chiave.
Funzioni coperte: MOD-092, SPEC §24.15 (WP1, #91)
Dipende da: core/repositories/lockdown_repo.py, core/repositories/sondaggi_repo.py, core/repositories/saved_embed_repo.py
"""

from __future__ import annotations

import discord

from core import sondaggi_logic as sond
from core.i18n import ErroreTesto
from core.leveling_logic import colore_valido
from core.repositories.lockdown_repo import lockdown_repo
from core.repositories.saved_embed_repo import saved_embed_repo
from core.repositories.sondaggi_repo import sondaggi_repo

MAX_CANALI_GRUPPO = 25


async def imposta_gruppo_blocco(guild: discord.Guild, canali_ids: list[int]) -> int:
    """Salva il gruppo di canali da bloccare insieme: solo canali di questo server, da 1 a 25. Ritorna quanti."""
    veri = [i for i in dict.fromkeys(canali_ids) if guild.get_channel(i) is not None][:MAX_CANALI_GRUPPO]
    if not veri:
        raise ErroreTesto("lockdown_scegli_almeno_un_canale")
    await lockdown_repo.imposta_gruppo(guild.id, veri)
    return len(veri)


async def imposta_peso_sondaggio(guild_id: int, ruolo_id: int, peso: int) -> None:
    """Il voto di chi ha il ruolo vale `peso` (1..100); al massimo 25 ruoli con un peso."""
    if not 1 <= peso <= sond.PESO_MASSIMO:
        raise ErroreTesto("sb_pesi_manca")
    if await sondaggi_repo.imposta_peso(guild_id, ruolo_id, peso) != "ok":
        raise ErroreTesto("sb_pesi_pieno", massimo=sond.MAX_PESI)


async def togli_peso_sondaggio(guild_id: int, ruolo_id: int) -> None:
    if not await sondaggi_repo.togli_peso(guild_id, ruolo_id):
        raise ErroreTesto("sb_peso_assente")


async def imposta_colore_embed(guild_id: int, colore: str | None) -> None:
    """Colore predefinito degli embed (#RRGGBB); vuoto lo toglie."""
    testo = (colore or "").strip()
    scelto = colore_valido(testo) if testo else None
    if testo and scelto is None:
        raise ErroreTesto("embedbuilder_colore_non_valido")
    await saved_embed_repo.imposta_colore(guild_id, scelto)
