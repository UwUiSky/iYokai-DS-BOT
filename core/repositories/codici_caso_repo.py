"""
core/repositories/codici_caso_repo.py
=====================================
Tabella `codici_caso` (migrazione 1013, D185): il codice che sostituisce il nome di chi chiede la cancellazione dei dati. Una
persona ha un codice solo, sempre lo stesso. Il legame codice -> ID lo legge solo il proprietario del bot.
Funzioni coperte: D185 (#182)
"""

from __future__ import annotations

import asyncpg


async def codice_esistente(conn, user_id: int) -> str | None:
    return await conn.fetchval("SELECT codice FROM codici_caso WHERE user_id = $1", user_id)


async def crea_codice(conn, user_id: int, codice: str) -> bool:
    """False se la persona ha già un codice o il codice è già preso (si riprova con un altro)."""
    riga = await conn.fetchval(
        "INSERT INTO codici_caso (codice, user_id) VALUES ($1, $2) ON CONFLICT DO NOTHING RETURNING codice", codice, user_id
    )
    return riga is not None


async def numero_del_ban(conn, user_id: int) -> int | None:
    return await conn.fetchval("SELECT numero FROM ban_vita WHERE user_id = $1", user_id)


class CodiciCasoRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    async def utente_di(self, codice: str) -> int | None:
        return await self._pool.fetchval("SELECT user_id FROM codici_caso WHERE codice = $1", codice)


def _get_pool() -> asyncpg.Pool:
    from core.database import db

    return db.pool


codici_caso_repo = CodiciCasoRepository(pool_provider=_get_pool)
