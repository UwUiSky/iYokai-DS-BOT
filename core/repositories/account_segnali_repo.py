"""
core/repositories/account_segnali_repo.py
=========================================
IP e impronta del dispositivo già cifrati da `core/sicurezza/account_segnali.py` (tabella `account_segnali`, migrazione 1011,
D183). Qui non c'è mai un valore in chiaro né la chiave.
Funzioni coperte: D183 (#182)
"""

from __future__ import annotations

import asyncpg

MASSIMO_PER_PERSONA = 40


class AccountSegnaliRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    async def salva(self, user_id: int, tipo: str, impronta: str, cifrato: str, fonte: str) -> None:
        """Una riga per (persona, tipo, impronta); oltre il tetto per persona si tolgono le più vecchie."""
        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute(
                """
                INSERT INTO account_segnali (user_id, tipo, impronta, cifrato, fonte) VALUES ($1, $2, $3, $4, $5)
                ON CONFLICT (user_id, tipo, impronta) DO UPDATE SET ultimo_il = now(), fonte = EXCLUDED.fonte
                """,
                user_id, tipo, impronta, cifrato, fonte,
            )
            await conn.execute(
                """
                DELETE FROM account_segnali WHERE user_id = $1 AND (tipo, impronta) IN (
                    SELECT tipo, impronta FROM account_segnali WHERE user_id = $1
                    ORDER BY ultimo_il DESC OFFSET $2)
                """,
                user_id, MASSIMO_PER_PERSONA,
            )

    async def della_persona(self, user_id: int) -> list[asyncpg.Record]:
        return await self._pool.fetch(
            "SELECT tipo, cifrato, fonte, ultimo_il FROM account_segnali WHERE user_id = $1 ORDER BY ultimo_il DESC, tipo",
            user_id,
        )

    async def corrispondenze(self, user_id: int) -> list[asyncpg.Record]:
        """I bannati dalla rete con la stessa impronta (tipo e valore) di questa persona: (tipo, altro, numero del ban)."""
        return await self._pool.fetch(
            """
            SELECT DISTINCT s.tipo, a.user_id AS altro, b.numero
            FROM account_segnali s
            JOIN account_segnali a ON a.tipo = s.tipo AND a.impronta = s.impronta AND a.user_id <> s.user_id
            JOIN ban_vita b ON b.user_id = a.user_id
            WHERE s.user_id = $1
            ORDER BY s.tipo, b.numero
            """,
            user_id,
        )


def _get_pool() -> asyncpg.Pool:
    from core.database import db

    return db.pool


account_segnali_repo = AccountSegnaliRepository(pool_provider=_get_pool)
