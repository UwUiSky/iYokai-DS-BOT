"""
core/repositories/copie_server_repo.py
======================================
Il post di ogni server nel forum delle copie e la data dell'ultima (tabella `copie_server`, migrazione 1307).
Funzioni coperte: D234
"""

from __future__ import annotations

import datetime as dt

from core.database import db


class CopieServerRepository:
    async def tutti(self) -> dict[int, dict]:
        """Server -> post, ultima copia, e se il post va tolto (i dati del server sono stati cancellati)."""
        righe = await db.pool.fetch("SELECT guild_id, thread_id, ultima_il, da_togliere FROM copie_server")
        return {r["guild_id"]: dict(r) for r in righe}

    async def server_del_post(self, thread_id: int) -> int | None:
        return await db.pool.fetchval("SELECT guild_id FROM copie_server WHERE thread_id = $1", thread_id)

    async def segna(self, guild_id: int, thread_id: int, quando: dt.datetime | None) -> None:
        await db.pool.execute(
            "INSERT INTO copie_server (guild_id, thread_id, ultima_il) VALUES ($1, $2, $3) "
            "ON CONFLICT (guild_id) DO UPDATE SET thread_id = $2, ultima_il = $3, da_togliere = false", guild_id, thread_id, quando)

    async def togli(self, guild_id: int) -> None:
        await db.pool.execute("DELETE FROM copie_server WHERE guild_id = $1", guild_id)


copie_server_repo = CopieServerRepository()
