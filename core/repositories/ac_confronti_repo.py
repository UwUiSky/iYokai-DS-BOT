"""
core/repositories/ac_confronti_repo.py
======================================
Dati dei confronti tra PC di iYokai AC (migrazione 1080, AC6): chi ha mandato quale impronta per quale chiave. Le letture
escludono sempre la persona del rapporto (non si confronta con sé stessa) e restituiscono solo conteggi. Valori come parametri.
Funzioni coperte: SPEC D.19 (#179, D187 §7.1, D190 §7.5, AC6)
"""

from __future__ import annotations

import asyncpg

MAX_RIGHE_DISTRIBUZIONE = 2000


class ConfrontiRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    async def uguali(self, tipi: list[str], chiavi: list[str], valori: list[str], user_id: int) -> dict:
        """Per ogni (tipo, chiave, valore): quante ALTRE persone l'hanno mandato."""
        righe = await self._pool.fetch(
            "SELECT c.tipo, c.chiave, c.valore, count(*) AS persone FROM ac_confronti c "
            "JOIN unnest($1::text[], $2::text[], $3::text[]) AS v(tipo, chiave, valore) "
            "ON c.tipo = v.tipo AND c.chiave = v.chiave AND c.valore = v.valore "
            "WHERE c.user_id <> $4 GROUP BY 1, 2, 3", tipi, chiavi, valori, user_id)
        return {(r["tipo"], r["chiave"], r["valore"]): r["persone"] for r in righe}

    async def modelli(self, tipi: list[str], chiavi: list[str], user_id: int) -> dict:
        """Per ogni (tipo, chiave): righe e valori diversi delle ALTRE persone."""
        righe = await self._pool.fetch(
            "SELECT c.tipo, c.chiave, count(*) AS righe, count(DISTINCT c.valore) AS valori FROM ac_confronti c "
            "JOIN (SELECT DISTINCT * FROM unnest($1::text[], $2::text[]) AS x(tipo, chiave)) v "
            "ON c.tipo = v.tipo AND c.chiave = v.chiave WHERE c.user_id <> $3 GROUP BY 1, 2", tipi, chiavi, user_id)
        return {(r["tipo"], r["chiave"]): (r["righe"], r["valori"]) for r in righe}

    async def distribuzioni(self, tipi: list[str], chiavi: list[str], user_id: int) -> dict:
        """Per ogni (tipo, chiave): {valore: persone} delle ALTRE persone (i valori più comuni, con tetto)."""
        righe = await self._pool.fetch(
            "SELECT c.tipo, c.chiave, c.valore, count(*) AS persone FROM ac_confronti c "
            "JOIN (SELECT DISTINCT * FROM unnest($1::text[], $2::text[]) AS x(tipo, chiave)) v "
            "ON c.tipo = v.tipo AND c.chiave = v.chiave WHERE c.user_id <> $3 GROUP BY 1, 2, 3 ORDER BY persone DESC LIMIT $4",
            tipi, chiavi, user_id, MAX_RIGHE_DISTRIBUZIONE)
        esito: dict = {}
        for r in righe:
            esito.setdefault((r["tipo"], r["chiave"]), {})[r["valore"]] = r["persone"]
        return esito

    async def impara(self, tipi: list[str], chiavi: list[str], valori: list[str], user_id: int) -> None:
        """Una riga per persona e valore; se c'è già, si aggiorna solo quando è stata vista."""
        await self._pool.execute(
            "INSERT INTO ac_confronti (tipo, chiave, valore, user_id) "
            "SELECT tipo, chiave, valore, $4 FROM unnest($1::text[], $2::text[], $3::text[]) AS v(tipo, chiave, valore) "
            "ON CONFLICT (tipo, chiave, valore, user_id) DO UPDATE SET visto = now()", tipi, chiavi, valori, user_id)


def _get_pool():
    from core.database import db

    return db.pool


confronti_repo = ConfrontiRepository(pool_provider=_get_pool)
