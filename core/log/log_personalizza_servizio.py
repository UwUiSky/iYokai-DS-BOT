"""
core/log/log_personalizza_servizio.py
=====================================
I punti unici (D16) dei log personalizzati: il canale di un singolo evento (LOG-016), il testo scritto dal server per un evento (LOG-026) e
il forum delle viste (un post per canale o per caso). Li usano i comandi `/admin-log rotta|formato|vista-forum` e la pagina «Log» del pannello.
Gli errori sono `ErroreTesto` con la chiave del testo: chi li mostra li traduce.
Funzioni coperte: LOG-016, LOG-026, SPEC §24.15 (WP1, #91)
Dipende da: core/utilita/channel_router.py, core/log/log_forum_service.py, repository dei log
"""

from __future__ import annotations

import discord

from core import channel_router as router
from core import log_forum_service
from core.channel_router import SETTING_LOG_CHANNEL
from core.database import db
from core.i18n import ErroreTesto
from core.log_eventi_logic import INTERRUTTORI
from core.log_forum_logic import DIM_CANALI, DIM_CASI, MAX_POST_PER_DIMENSIONE
from core.log_personalizza_logic import FORMATI_DATA
from core.repositories.log_personalizza_repo import log_personalizza_repo

PERMESSI_ROTTA = ("view_channel", "send_messages", "embed_links")
DIMENSIONI = (DIM_CANALI, DIM_CASI)


def _mancanti(permessi: discord.Permissions, richiesti: tuple[str, ...]) -> list[str]:
    return [p for p in richiesti if not getattr(permessi, p)]


async def imposta_rotta(guild: discord.Guild, evento: str, canale: discord.TextChannel | None) -> bool:
    """Manda l'evento in `canale`; `canale` None toglie la scelta (ritorna se c'era). Ritorna True se ha scritto o tolto qualcosa."""
    if evento not in INTERRUTTORI:
        raise ErroreTesto("logpers_evento_sconosciuto")
    if canale is None:
        return await log_personalizza_repo.togli_rotta(guild.id, evento)
    if canale.guild.id != guild.id or router.canale_nascosto(canale):
        raise ErroreTesto("logpers_rotta_canale_no")
    mancano = _mancanti(canale.permissions_for(guild.me), PERMESSI_ROTTA)
    if mancano:
        raise ErroreTesto("logpers_rotta_permessi", mention=canale.mention, permessi=", ".join(mancano))
    # La rotta cambia dove va un evento già acceso: senza un canale dei log il modulo non scrive nulla.
    if await db.get_guild_setting(guild.id, SETTING_LOG_CHANNEL) is None and not any(r.esplicito for r in await router.output_channel_repo.elenco(guild.id)):
        raise ErroreTesto("logpers_rotta_serve_canale_log")
    await log_personalizza_repo.imposta_rotta(guild.id, evento, canale.id)
    return True


async def imposta_formato(guild_id: int, evento: str, testo: str | None, data: str) -> bool:
    """Scrive il testo dell'evento; `testo` None o vuoto toglie quello del server (ritorna se c'era)."""
    if evento not in INTERRUTTORI or data not in FORMATI_DATA:
        raise ErroreTesto("logpers_evento_sconosciuto")
    if not testo:
        return await log_personalizza_repo.togli_formato(guild_id, evento)
    await log_personalizza_repo.imposta_formato(guild_id, evento, testo, data)
    return True


async def imposta_forum(guild: discord.Guild, dimensione: str, forum: discord.ForumChannel | None) -> bool:
    """Sceglie il forum di una vista; `forum` None la spegne (ritorna se era accesa)."""
    if dimensione not in DIMENSIONI:
        raise ErroreTesto("logpers_evento_sconosciuto")
    repo = log_forum_service.log_forum_repo
    if forum is None:
        tolta = await repo.togli_forum(guild.id, dimensione)
        log_forum_service.invalida(guild.id)
        return tolta
    mancano = _mancanti(forum.permissions_for(guild.me), log_forum_service.PERMESSI_FORUM)
    if mancano:
        raise ErroreTesto("log_config_nel_forum_mi_mancano_dei", mention=forum.mention, permessi=", ".join(mancano))
    await repo.imposta_forum(guild.id, dimensione, forum.id)
    log_forum_service.invalida(guild.id)
    return True


__all__ = ["DIMENSIONI", "MAX_POST_PER_DIMENSIONE", "imposta_forum", "imposta_formato", "imposta_rotta"]
