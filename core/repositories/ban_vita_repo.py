"""
core/repositories/ban_vita_repo.py
==================================
Il segno di ban a vita (tabella `ban_vita`, migrazione 1010, D183): solo ID Discord, numero del ban, data e motivo.
Funzioni coperte: D183 (#182)
"""

from __future__ import annotations

import asyncpg

COLONNE = "user_id, numero, creato_il, motivo, collegato_a"


class BanVitaRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    async def segna(self, user_id: int, motivo: str, collegato_a: int | None = None) -> dict:
        """Crea il segno; se c'è già, lo lascia com'è (stesso numero, stesso motivo) e lo restituisce."""
        await self._pool.execute(
            "INSERT INTO ban_vita (user_id, motivo, collegato_a) VALUES ($1, $2, $3) ON CONFLICT (user_id) DO NOTHING",
            user_id, motivo, collegato_a,
        )
        return await self.get(user_id)

    async def get(self, user_id: int) -> dict | None:
        riga = await self._pool.fetchrow(f"SELECT {COLONNE} FROM ban_vita WHERE user_id = $1", user_id)
        return dict(riga) if riga else None


def _get_pool() -> asyncpg.Pool:
    from core.database import db

    return db.pool


ban_vita_repo = BanVitaRepository(pool_provider=_get_pool)
