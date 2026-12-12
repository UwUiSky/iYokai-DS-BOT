"""
core/repositories/nsfw_eta_repo.py
==================================
Dati della data di nascita dichiarata per il bot NSFW (migrazione 1035, D195, #94): una riga per persona e il registro
delle azioni dello staff (blocco, sblocco, correzione) con chi, quando e perché.
Funzioni coperte: SPEC §16.10 (NF-23, D195)
"""

from __future__ import annotations

from datetime import date, datetime

import asyncpg


class NsfwEtaRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    async def per_utente(self, user_id: int):
        return await self._pool.fetchrow("SELECT * FROM nsfw_eta WHERE user_id = $1", user_id)

    async def dichiara(self, user_id: int, nascita: date, quando: datetime, versione: str, esito: str):
        """Scrive la dichiarazione solo se non ce n'è già una (chiave primaria): `None` se c'era."""
        return await self._pool.fetchrow(
            "INSERT INTO nsfw_eta (user_id, data_nascita, dichiarata_il, versione_testo, esito, bloccato, motivo) "
            "VALUES ($1, $2, $3, $4, $5, $5 = 'minorenne', CASE WHEN $5 = 'minorenne' THEN 'dichiarata minorenne' END) "
            "ON CONFLICT (user_id) DO NOTHING RETURNING *",
            user_id, nascita, quando, versione, esito,
        )

    async def blocca(self, user_id: int, staff_id: int, guild_id: int | None, motivo: str) -> None:
        """Segnalazione di un minorenne: blocco subito (anche senza dichiarazione) e riga nel registro."""
        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute(
                "INSERT INTO nsfw_eta (user_id, esito, bloccato, motivo) VALUES ($1, 'minorenne', TRUE, $2) "
                "ON CONFLICT (user_id) DO UPDATE SET esito = 'minorenne', bloccato = TRUE, motivo = EXCLUDED.motivo, "
                "aggiornato_il = now()",
                user_id, motivo,
            )
            await self._registra(conn, user_id, staff_id, guild_id, "segnala_minorenne", motivo)

    async def sblocca(self, user_id: int, staff_id: int, motivo: str, maggiore: bool) -> str:
        """
        Sblocco dello staff iYokai. Torna 'sbloccato', 'tolta' (senza data dichiarata la riga sparisce: dovrà dichiarare),
        'assente' o 'data_minorenne' (la data dice minorenne: serve `correggi`, non basta sbloccare).
        """
        async with self._pool.acquire() as conn, conn.transaction():
            riga = await conn.fetchrow("SELECT * FROM nsfw_eta WHERE user_id = $1 FOR UPDATE", user_id)
            if riga is None:
                return "assente"
            if riga["data_nascita"] is None:
                await conn.execute("DELETE FROM nsfw_eta WHERE user_id = $1", user_id)
                esito = "tolta"
            elif not maggiore:
                return "data_minorenne"
            else:
                await conn.execute(
                    "UPDATE nsfw_eta SET esito = 'maggiorenne', bloccato = FALSE, motivo = $2, aggiornato_il = now() "
                    "WHERE user_id = $1", user_id, motivo,
                )
                esito = "sbloccato"
            await self._registra(conn, user_id, staff_id, None, "sblocca", motivo)
            return esito

    async def correggi(self, user_id: int, nascita: date, esito: str, staff_id: int, motivo: str) -> bool:
        """Nuova data scritta dallo staff iYokai: `False` se la persona non ha nessuna riga."""
        async with self._pool.acquire() as conn, conn.transaction():
            presente = await conn.fetchval("SELECT 1 FROM nsfw_eta WHERE user_id = $1 FOR UPDATE", user_id)
            if presente is None:
                return False
            await conn.execute(
                "UPDATE nsfw_eta SET data_nascita = $2, esito = $3, bloccato = ($3 = 'minorenne'), motivo = $4, "
                "aggiornato_il = now() WHERE user_id = $1",
                user_id, nascita, esito, motivo,
            )
            await self._registra(conn, user_id, staff_id, None, "correggi", motivo)
            return True

    @staticmethod
    async def _registra(conn, user_id: int, staff_id: int, guild_id: int | None, azione: str, motivo: str) -> None:
        await conn.execute(
            "INSERT INTO nsfw_eta_registro (user_id, staff_id, guild_id, azione, motivo) VALUES ($1, $2, $3, $4, $5)",
            user_id, staff_id, guild_id, azione, motivo,
        )


def _get_pool() -> asyncpg.Pool:
    from core.database import db

    return db.pool


nsfw_eta_repo = NsfwEtaRepository(pool_provider=_get_pool)
