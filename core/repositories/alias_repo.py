"""
core/repositories/alias_repo.py
===============================
Alias a prefisso del server (tabella `alias_comandi`, migrazione 0986). Una riga per alias;
`percorso` None = alias di base spento in questo server. Il tetto per server regge anche a
richieste in parallelo (`tetto_per_server`). Le regole (nomi, percorsi, alias di base) stanno
in `core/comandi/alias_servizio.py`: qui solo il database.
Funzioni coperte: #167
"""

from __future__ import annotations

import asyncpg

from core.repositories.tetto_server import tetto_per_server


class AliasRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    async def tutti(self, guild_id: int) -> dict[str, str | None]:
        """Gli alias propri del server: nome -> percorso (None = alias di base spento)."""
        righe = await self._pool.fetch("SELECT alias, percorso FROM alias_comandi WHERE guild_id = $1", guild_id)
        return {r["alias"]: r["percorso"] for r in righe}

    async def imposta(self, guild_id: int, alias: str, percorso: str | None, creato_da: int, massimo: int) -> str:
        """
        Scrive (o cambia) un alias. "ok", "tag" (il nome è di un comando personalizzato del server)
        o "pieno" (già `massimo` alias propri e questo è nuovo).
        """
        async with tetto_per_server(self._pool, "alias_comandi", guild_id) as conn:
            if await conn.fetchval(
                "SELECT 1 FROM custom_commands WHERE guild_id = $1 AND name = $2 "
                "UNION ALL SELECT 1 FROM tag_alias WHERE guild_id = $1 AND alias = $2",
                guild_id, alias,
            ):
                return "tag"
            esiste = await conn.fetchval("SELECT 1 FROM alias_comandi WHERE guild_id = $1 AND alias = $2", guild_id, alias)
            if not esiste and await conn.fetchval("SELECT count(*) FROM alias_comandi WHERE guild_id = $1", guild_id) >= massimo:
                return "pieno"
            await conn.execute(
                """
                INSERT INTO alias_comandi (guild_id, alias, percorso, creato_da) VALUES ($1, $2, $3, $4)
                ON CONFLICT (guild_id, alias) DO UPDATE SET percorso = EXCLUDED.percorso, creato_da = EXCLUDED.creato_da, creato_il = now()
                """,
                guild_id, alias, percorso, creato_da,
            )
            return "ok"

    async def togli(self, guild_id: int, alias: str) -> bool:
        """Toglie la riga dell'alias. Vero se c'era."""
        esito = await self._pool.execute("DELETE FROM alias_comandi WHERE guild_id = $1 AND alias = $2", guild_id, alias)
        return esito.endswith(" 1")

    async def conta(self, guild_id: int) -> int:
        return await self._pool.fetchval("SELECT count(*) FROM alias_comandi WHERE guild_id = $1", guild_id)


def _get_pool():
    from core.database import db
    return db.pool


alias_repo = AliasRepository(pool_provider=_get_pool)
