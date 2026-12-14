"""
core/repositories/tornei_sessioni_repo.py
=========================================
Dati della registrazione cifrata dell'intera sessione (migrazione 1073, D197, TR1): una sessione per torneo e giocatore, pezzi in catena.
Valori sempre come parametri.
Funzioni coperte: SPEC D.20 (TR1, #179)
"""

from __future__ import annotations

import asyncpg


class SessioniRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    async def sessione(self, torneo_id: int, user_id: int):
        return await self._pool.fetchrow("SELECT * FROM tornei_sessioni_reg WHERE torneo_id = $1 AND user_id = $2", torneo_id, user_id)

    async def sessione_per_id(self, sessione_id: int):
        return await self._pool.fetchrow("SELECT * FROM tornei_sessioni_reg WHERE id = $1", sessione_id)

    async def crea(self, torneo_id: int, user_id: int, chiave_avvolta: str):
        """Una sola sessione per torneo e giocatore: se c'è già (corsa tra due avvii) torna quella esistente."""
        riga = await self._pool.fetchrow(
            "INSERT INTO tornei_sessioni_reg (torneo_id, user_id, chiave_avvolta) VALUES ($1,$2,$3) ON CONFLICT (torneo_id, user_id) DO NOTHING RETURNING *",
            torneo_id, user_id, chiave_avvolta)
        return riga or await self.sessione(torneo_id, user_id)

    async def aggiungi_pezzo(self, sessione_id: int, numero: int, byte: int, sha256: str, catena: str, firma: str) -> bool:
        """Aggiunge il pezzo solo se è il successivo dell'ultimo (si controlla nella stessa istruzione: due richieste insieme non si scavalcano)."""
        async with self._pool.acquire() as conn:
            async with conn.transaction():
                aggiornata = await conn.fetchval(
                    "UPDATE tornei_sessioni_reg SET ultimo_numero = $2, ultima_catena = $3, byte_totali = byte_totali + $4 "
                    "WHERE id = $1 AND stato = 'aperta' AND ultimo_numero = $2 - 1 RETURNING id", sessione_id, numero, catena, byte)
                if aggiornata is None:
                    return False
                await conn.execute("INSERT INTO tornei_sessioni_pezzi (sessione_id, numero, byte, sha256, catena, firma) VALUES ($1,$2,$3,$4,$5,$6)",
                                   sessione_id, numero, byte, sha256, catena, firma)
                return True

    async def pezzo(self, sessione_id: int, numero: int):
        return await self._pool.fetchrow("SELECT * FROM tornei_sessioni_pezzi WHERE sessione_id = $1 AND numero = $2", sessione_id, numero)

    async def pezzi(self, sessione_id: int) -> list:
        return await self._pool.fetch("SELECT * FROM tornei_sessioni_pezzi WHERE sessione_id = $1 ORDER BY numero", sessione_id)

    async def segna_caricato(self, sessione_id: int, numero: int) -> None:
        await self._pool.execute("UPDATE tornei_sessioni_pezzi SET caricato = TRUE WHERE sessione_id = $1 AND numero = $2", sessione_id, numero)

    async def chiudi(self, sessione_id: int, giorni: int) -> bool:
        """Chiude una sola volta e fissa la fine della finestra di revisione."""
        return bool(await self._pool.fetchval(
            "UPDATE tornei_sessioni_reg SET stato = 'chiusa', chiusa_il = now(), scade_il = now() + make_interval(days => $2) "
            "WHERE id = $1 AND stato = 'aperta' RETURNING id", sessione_id, giorni))

    async def aperte_di_tornei_chiusi(self) -> list:
        return await self._pool.fetch(
            "SELECT s.*, t.registrazione_giorni FROM tornei_sessioni_reg s JOIN tornei t ON t.id = s.torneo_id "
            "WHERE s.stato = 'aperta' AND s.creata_il < now() - interval '1 day' AND (t.stato = 'chiuso' OR "   # un giorno di tolleranza: il PC manda gli ultimi pezzi
            "(t.ac_richiesto AND COALESCE(t.fine_prevista + interval '24 hours', t.inizio_previsto + interval '48 hours', s.creata_il + interval '48 hours') < now()))")  # D199: mai chiuso dallo staff

    async def scadute(self, limite: int = 100) -> list:
        return await self._pool.fetch("SELECT * FROM tornei_sessioni_reg WHERE scade_il IS NOT NULL AND scade_il <= now() ORDER BY scade_il LIMIT $1", limite)

    async def togli(self, sessione_id: int) -> None:
        await self._pool.execute("DELETE FROM tornei_sessioni_reg WHERE id = $1", sessione_id)

    async def byte_del_torneo(self, torneo_id: int) -> int:
        return int(await self._pool.fetchval("SELECT COALESCE(sum(byte_totali), 0) FROM tornei_sessioni_reg WHERE torneo_id = $1", torneo_id))


def _get_pool():
    from core.database import db

    return db.pool


sessioni_repo = SessioniRepository(pool_provider=_get_pool)
