"""
core/repositories/copie_server_repo.py
======================================
Dove si mandano le copie dei dati di ogni server e qual è stata l'ultima (tabella `copie_server`, migrazione 1307).
Funzioni coperte: SPEC D.22 (D234)
"""

from __future__ import annotations

import datetime as dt

from core.database import db


class CopieServerRepository:
    async def leggi(self, guild_id: int) -> dict | None:
        riga = await db.pool.fetchrow("SELECT channel_id, impronta, ultima_il FROM copie_server WHERE guild_id = $1", guild_id)
        return dict(riga) if riga else None

    async def imposta_canale(self, guild_id: int, channel_id: int) -> None:
        """Un canale nuovo è vuoto: la prossima copia si manda anche se i dati non sono cambiati."""
        await db.pool.execute(
            "INSERT INTO copie_server (guild_id, channel_id) VALUES ($1, $2) "
            "ON CONFLICT (guild_id) DO UPDATE SET channel_id = $2, impronta = '', ultima_il = NULL", guild_id, channel_id)

    async def segna(self, guild_id: int, impronta: str, quando: dt.datetime) -> None:
        await db.pool.execute("UPDATE copie_server SET impronta = $2, ultima_il = $3 WHERE guild_id = $1", guild_id, impronta, quando)

    async def fatti_il(self, giorno: dt.date) -> set[int]:
        return {r["guild_id"] for r in await db.pool.fetch(
            "SELECT guild_id FROM copie_server WHERE (ultima_il AT TIME ZONE 'UTC')::date = $1", giorno)}

    async def configurati_senza_canale(self) -> set[int]:
        """Server già configurati che non hanno mai avuto il canale. Se gli admin lo cancellano non lo si rifà di nascosto: lo rifà il setup."""
        return {r["guild_id"] for r in await db.pool.fetch(
            "SELECT guild_id FROM guild_config g WHERE (settings <> '{}'::jsonb OR modules <> '{}'::jsonb) "
            "AND NOT EXISTS (SELECT 1 FROM copie_server c WHERE c.guild_id = g.guild_id)")}


copie_server_repo = CopieServerRepository()
