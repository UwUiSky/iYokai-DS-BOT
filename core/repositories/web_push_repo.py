"""
core/repositories/web_push_repo.py
==================================
Tabella `app_web_iscrizioni` (migrazione 1304): i dispositivi che ricevono le notifiche dell'app web. Ogni riga è della persona, è
legata all'ultima sessione del pannello usata da quel dispositivo (con «Esci» va via) e si cancella dopo 90 giorni senza aprire l'app.
Funzioni coperte: SPEC D.21 (D230)
"""

from __future__ import annotations

import asyncpg

MAX_ISCRIZIONI = 5  # per persona: telefono, tablet, un paio di browser
GIORNI_SENZA_USO = 90


class WebPushRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    async def salva(self, user_id: int, indirizzo: str, chiave: str, segreto: str, sessione: str) -> None:
        """Nuova o rinnovata. Lo stesso dispositivo passa a chi ha fatto l'accesso adesso; oltre il tetto va via il più vecchio."""
        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute("SELECT pg_advisory_xact_lock(hashtext('app_web_iscrizioni'), ($1 % 2147483647)::int)", user_id)
            await conn.execute(
                """INSERT INTO app_web_iscrizioni (user_id, indirizzo, chiave, segreto, sessione) VALUES ($1, $2, $3, $4, $5)
                   ON CONFLICT (indirizzo) DO UPDATE SET user_id = EXCLUDED.user_id, chiave = EXCLUDED.chiave,
                       segreto = EXCLUDED.segreto, sessione = EXCLUDED.sessione, vista_il = now()""",
                user_id, indirizzo, chiave, segreto, sessione,
            )
            await conn.execute(
                """DELETE FROM app_web_iscrizioni WHERE user_id = $1 AND id NOT IN
                   (SELECT id FROM app_web_iscrizioni WHERE user_id = $1 ORDER BY vista_il DESC, id DESC LIMIT $2)""",
                user_id, MAX_ISCRIZIONI,
            )

    async def della_persona(self, user_id: int) -> list[asyncpg.Record]:
        return await self._pool.fetch(
            "SELECT id, indirizzo, chiave, segreto FROM app_web_iscrizioni "
            "WHERE user_id = $1 AND vista_il > now() - make_interval(days => $2)", user_id, GIORNI_SENZA_USO,
        )

    async def togli(self, user_id: int, indirizzo: str) -> None:
        await self._pool.execute("DELETE FROM app_web_iscrizioni WHERE user_id = $1 AND indirizzo = $2", user_id, indirizzo)

    async def togli_scaduta(self, iscrizione_id: int) -> None:
        """Il servizio dice che quel dispositivo non c'è più."""
        await self._pool.execute("DELETE FROM app_web_iscrizioni WHERE id = $1", iscrizione_id)

    async def togli_sessione(self, sessione: str) -> None:
        await self._pool.execute("DELETE FROM app_web_iscrizioni WHERE sessione = $1", sessione)


def _get_pool() -> asyncpg.Pool:
    from core.database import db

    return db.pool


web_push_repo = WebPushRepository(pool_provider=_get_pool)
