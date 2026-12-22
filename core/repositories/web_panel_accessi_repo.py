"""
core/repositories/web_panel_accessi_repo.py
===========================================
Le reti da cui una persona è entrata nel pannello (solo l'impronta) e la sua scelta sull'avviso in privato
(tabelle `web_panel_reti` e `web_panel_avviso_accesso`, migrazione 1301).
Funzioni coperte: SPEC §24.1 (W9)
"""

from __future__ import annotations

import asyncpg

MAX_RETI = 50  # per persona: si tengono le ultime


class WebPanelAccessiRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    async def segna_rete(self, user_id: int, rete_hash: str) -> bool:
        """Segna la rete. Vero se la persona non ci era mai entrata."""
        async with self._pool.acquire() as conn, conn.transaction():
            nuova = await conn.fetchval(
                "INSERT INTO web_panel_reti (user_id, rete_hash) VALUES ($1, $2) "
                "ON CONFLICT (user_id, rete_hash) DO UPDATE SET visto_il = now() RETURNING (xmax = 0)",
                user_id, rete_hash,
            )
            await conn.execute(
                "DELETE FROM web_panel_reti WHERE user_id = $1 AND rete_hash IN "
                "(SELECT rete_hash FROM web_panel_reti WHERE user_id = $1 ORDER BY visto_il DESC OFFSET $2)",
                user_id, MAX_RETI,
            )
        return bool(nuova)

    async def prenota_avviso(self, user_id: int, ore: int) -> bool:
        """Vero se l'avviso è acceso e non ne è partito uno nelle ultime `ore` (e da ora conta come partito)."""
        return await self._pool.fetchval(
            "INSERT INTO web_panel_avviso_accesso AS a (user_id, ultimo_il) VALUES ($1, now()) "
            "ON CONFLICT (user_id) DO UPDATE SET ultimo_il = now() "
            "WHERE a.attivo AND (a.ultimo_il IS NULL OR a.ultimo_il <= now() - make_interval(hours => $2)) RETURNING TRUE",
            user_id, ore,
        ) is not None

    async def avviso_attivo(self, user_id: int) -> bool:
        attivo = await self._pool.fetchval("SELECT attivo FROM web_panel_avviso_accesso WHERE user_id = $1", user_id)
        return True if attivo is None else attivo

    async def imposta_avviso(self, user_id: int, attivo: bool) -> None:
        await self._pool.execute(
            "INSERT INTO web_panel_avviso_accesso (user_id, attivo) VALUES ($1, $2) "
            "ON CONFLICT (user_id) DO UPDATE SET attivo = $2",
            user_id, attivo,
        )


def _get_pool() -> asyncpg.Pool:
    from core.database import db

    return db.pool


web_panel_accessi_repo = WebPanelAccessiRepository(pool_provider=_get_pool)
