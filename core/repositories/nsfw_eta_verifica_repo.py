"""
core/repositories/nsfw_eta_verifica_repo.py
===========================================
Dati della verifica dell'età con selfie (migrazione 1088, D204, #94): l'esito per persona e le sessioni di verifica
monouso. Del selfie non c'è niente: solo esito, età stimata, fornitore e data.
Funzioni coperte: SPEC §16.10 (NF-23, D204)
"""

from __future__ import annotations

from datetime import datetime

import asyncpg


class NsfwEtaVerificaRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    async def verifica_di(self, user_id: int):
        return await self._pool.fetchrow("SELECT * FROM nsfw_eta_verifica WHERE user_id = $1", user_id)

    async def togli(self, user_id: int) -> None:
        """Solo lo staff (core/nsfw/nsfw_eta.py): toglie l'esito verificato e le sessioni aperte della persona."""
        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute("DELETE FROM nsfw_eta_verifica WHERE user_id = $1", user_id)
            await conn.execute("DELETE FROM nsfw_eta_sessioni WHERE user_id = $1", user_id)

    async def prenota_sessione(self, user_id: int, fornitore: str, riferimento: str, stato_hash: str, scade_il: datetime,
                               da: datetime, massimo: int) -> bool:
        """
        Prenota un tentativo PRIMA di chiamare il fornitore (W10): conta e scrive sotto un blocco per persona, così
        richieste insieme non superano `massimo` da `da` in poi. La riga prende l'ID vero con `conferma_sessione`.
        """
        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute("SELECT pg_advisory_xact_lock(hashtext($1))", f"nsfw_eta:{user_id}")
            # le sessioni vecchie della persona non servono più (scadute o usate da più di un giorno)
            await conn.execute(
                "DELETE FROM nsfw_eta_sessioni WHERE user_id = $1 AND (scade_il < now() - interval '1 day' "
                "OR (usata AND creata_il < now() - interval '1 day'))", user_id,
            )
            fatti = await conn.fetchval(
                "SELECT count(*) FROM nsfw_eta_sessioni WHERE user_id = $1 AND creata_il >= $2", user_id, da,
            )
            if fatti >= massimo:
                return False
            await conn.execute(
                "INSERT INTO nsfw_eta_sessioni (sessione_id, fornitore, user_id, riferimento, stato_hash, scade_il) "
                "VALUES ($1, $2, $3, $4, $5, $6)",
                f"prenotata:{riferimento}", fornitore, user_id, riferimento, stato_hash, scade_il,
            )
            return True

    async def conferma_sessione(self, riferimento: str, sessione_id: str) -> None:
        await self._pool.execute(
            "UPDATE nsfw_eta_sessioni SET sessione_id = $2 WHERE sessione_id = 'prenotata:' || $1", riferimento, sessione_id,
        )

    async def annulla_prenotazione(self, riferimento: str) -> None:
        """Il fornitore non ha aperto la sessione: il tentativo non conta."""
        await self._pool.execute("DELETE FROM nsfw_eta_sessioni WHERE sessione_id = 'prenotata:' || $1", riferimento)

    async def sessione_per_id(self, fornitore: str, sessione_id: str):
        return await self._pool.fetchrow(
            "SELECT * FROM nsfw_eta_sessioni WHERE fornitore = $1 AND sessione_id = $2", fornitore, sessione_id,
        )

    async def sessione_per_stato(self, stato_hash: str):
        return await self._pool.fetchrow("SELECT * FROM nsfw_eta_sessioni WHERE stato_hash = $1", stato_hash)

    async def consuma(self, sessione_id: str, fornitore: str, esito: str | None, eta_stimata: int | None) -> int | None:
        """
        Chiude la sessione una volta sola (nessun doppio uso, nessuna sessione scaduta). Con un esito (`maggiorenne` o
        `minorenne`) lo scrive; un minore verificato non si cambia più. Torna la persona, `None` se la sessione non vale più.
        """
        async with self._pool.acquire() as conn, conn.transaction():
            utente = await conn.fetchval(
                "UPDATE nsfw_eta_sessioni SET usata = TRUE WHERE fornitore = $1 AND sessione_id = $2 "
                "AND NOT usata AND scade_il > now() RETURNING user_id", fornitore, sessione_id,
            )
            if utente is None:
                return None
            if esito is not None:
                await conn.execute(
                    "INSERT INTO nsfw_eta_verifica (user_id, esito, eta_stimata, fornitore) VALUES ($1, $2, $3, $4) "
                    "ON CONFLICT (user_id) DO UPDATE SET esito = EXCLUDED.esito, eta_stimata = EXCLUDED.eta_stimata, "
                    "fornitore = EXCLUDED.fornitore, verificata_il = now() WHERE nsfw_eta_verifica.esito <> 'minorenne'",
                    utente, esito, eta_stimata, fornitore,
                )
            return utente


def _get_pool() -> asyncpg.Pool:
    from core.database import db

    return db.pool


nsfw_eta_verifica_repo = NsfwEtaVerificaRepository(pool_provider=_get_pool)
