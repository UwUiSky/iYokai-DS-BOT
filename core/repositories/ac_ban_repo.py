"""
core/repositories/ac_ban_repo.py
================================
Ban dell'hardware di iYokai AC (migrazione 1305): chi è bannato, i pezzi dei suoi PC (solo HMAC) e lo storico degli eventi.
Funzioni coperte: SPEC D.19 (#179, D232)
"""

from __future__ import annotations

import json

MIN_PC_VALORE_COMUNE = 5      # chi è fermato dal ban non entra in ac_hwid: un bannato non può rendere «comune» un suo pezzo


class AcBanRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self):
        return self._pool_provider()

    async def attivo(self, user_id: int) -> dict | None:
        riga = await self._pool.fetchrow("SELECT * FROM ac_ban WHERE user_id = $1 AND tolto_il IS NULL", user_id)
        return dict(riga) if riga else None

    async def bannati_tra(self, utenti: list[int]) -> set[int]:
        righe = await self._pool.fetch("SELECT user_id FROM ac_ban WHERE tolto_il IS NULL AND user_id = ANY($1::bigint[])", utenti)
        return {r["user_id"] for r in righe}

    async def banna(self, user_id: int, motivo: str, creato_da: int | None, collegato_a: int | None = None) -> bool:
        """True se il ban è nuovo; chi è già bannato tiene il ban di prima."""
        return await self._pool.fetchval(
            "INSERT INTO ac_ban (user_id, motivo, creato_da, collegato_a) VALUES ($1, $2, $3, $4) "
            "ON CONFLICT (user_id) DO UPDATE SET motivo = EXCLUDED.motivo, creato_da = EXCLUDED.creato_da, "
            "collegato_a = EXCLUDED.collegato_a, creato_il = now(), tolto_il = NULL WHERE ac_ban.tolto_il IS NOT NULL "
            "RETURNING TRUE", user_id, motivo, creato_da, collegato_a) or False

    async def sblocca(self, user_id: int) -> list[int]:
        """Toglie il ban alla persona e agli account bannati solo perché collegati a lei; i loro pezzi si cancellano e possono rientrare nei tornei."""
        async with self._pool.acquire() as conn, conn.transaction():
            righe = await conn.fetch(
                "WITH RECURSIVE catena AS (SELECT user_id FROM ac_ban WHERE user_id = $1 AND tolto_il IS NULL "
                "UNION SELECT b.user_id FROM ac_ban b JOIN catena c ON b.collegato_a = c.user_id WHERE b.tolto_il IS NULL) "
                "UPDATE ac_ban SET tolto_il = now() WHERE user_id IN (SELECT user_id FROM catena) RETURNING user_id", user_id)
            tolti = sorted(r["user_id"] for r in righe)
            await conn.execute("DELETE FROM ac_ban_pezzi WHERE user_id = ANY($1::bigint[])", tolti)
            await conn.execute("DELETE FROM tornei_esclusi WHERE motivo = 'ban_ac' AND user_id = ANY($1::bigint[])", tolti)
        return tolti

    async def aggiungi_pezzi(self, user_id: int, pezzi: set[tuple[str, str]]) -> list[str]:
        """I tipi dei pezzi che non aveva ancora."""
        if not pezzi:
            return []
        elenco = sorted(pezzi)
        righe = await self._pool.fetch(
            "INSERT INTO ac_ban_pezzi (user_id, tipo, valore) SELECT $1, t, v FROM unnest($2::text[], $3::text[]) AS x(t, v) "
            "ON CONFLICT DO NOTHING RETURNING tipo", user_id, [t for t, _ in elenco], [v for _, v in elenco])
        return sorted({r["tipo"] for r in righe})

    async def tipi_di_pezzi(self, user_id: int) -> list[str]:
        return [r["tipo"] for r in await self._pool.fetch("SELECT DISTINCT tipo FROM ac_ban_pezzi WHERE user_id = $1 ORDER BY tipo", user_id)]

    async def chi_ha(self, user_id: int, pezzi: set[tuple[str, str]]) -> dict[int, set[str]]:
        """Bannato -> tipi di pezzi in comune, senza la persona stessa. I pezzi con un seriale uguale su tanti PC non contano."""
        if not pezzi:
            return {}
        elenco = sorted(pezzi)
        righe = await self._pool.fetch(
            "SELECT DISTINCT p.user_id, p.tipo, p.valore FROM ac_ban_pezzi p JOIN ac_ban b ON b.user_id = p.user_id AND b.tolto_il IS NULL "
            "JOIN unnest($2::text[], $3::text[]) AS x(t, v) ON p.tipo = x.t AND p.valore = x.v WHERE p.user_id <> $1",
            user_id, [t for t, _ in elenco], [v for _, v in elenco])
        comuni = await self._comuni({r["valore"] for r in righe if r["tipo"] != "tpm"})   # la chiave del TPM è unica per natura
        esito: dict[int, set[str]] = {}
        for r in righe:
            if r["valore"] in comuni:
                continue
            esito.setdefault(r["user_id"], set()).add(r["tipo"])
        return esito

    async def _comuni(self, valori: set[str]) -> set[str]:
        """I valori visti su almeno `MIN_PC_VALORE_COMUNE` PC diversi di persone non bannate: seriali di fabbrica o Windows clonati."""
        trovati = set()
        for valore in valori:
            pc = await self._pool.fetchval(
                "SELECT greatest(count(DISTINCT h.valori->>'machine_guid'), count(DISTINCT h.valori->>'scheda_seriale'), "
                "count(DISTINCT h.valori->>'uuid')) FROM ac_hwid h WHERE h.valori::text LIKE '%' || $1 || '%' "
                "AND NOT EXISTS (SELECT 1 FROM ac_ban b WHERE b.user_id = h.user_id AND b.tolto_il IS NULL)", valore)
            if pc >= MIN_PC_VALORE_COMUNE:
                trovati.add(valore)
        return trovati

    async def stessa_rete(self, user_id: int) -> set[int]:
        """I bannati con lo stesso indirizzo IP (impronta) della persona. L'indirizzo non esce mai da qui."""
        righe = await self._pool.fetch(
            "SELECT DISTINCT a.user_id FROM account_segnali s JOIN account_segnali a ON a.tipo = s.tipo AND a.impronta = s.impronta "
            "AND a.user_id <> s.user_id JOIN ac_ban b ON b.user_id = a.user_id AND b.tolto_il IS NULL "
            "WHERE s.user_id = $1 AND s.tipo = 'ip'", user_id)
        return {r["user_id"] for r in righe}

    async def persone_sul_pc(self, user_id: int, scheda: str | None, uuid: str | None) -> int:
        """Quante altre persone non bannate hanno giocato con la stessa scheda madre."""
        return await self._pool.fetchval(
            "SELECT count(DISTINCT h.user_id) FROM ac_hwid h WHERE h.user_id <> $1 AND (h.valori->>'scheda_seriale' = $2 "
            "OR h.valori->>'uuid' = $3) AND NOT EXISTS (SELECT 1 FROM ac_ban b WHERE b.user_id = h.user_id AND b.tolto_il IS NULL)",
            user_id, scheda, uuid)

    async def storia_impronte(self, user_id: int) -> list[dict]:
        righe = await self._pool.fetch("SELECT valori FROM ac_hwid WHERE user_id = $1 ORDER BY id DESC", user_id)
        return [r["valori"] if isinstance(r["valori"], dict) else json.loads(r["valori"]) for r in righe]

    async def evento(self, user_id: int, azione: str, dettaglio: dict) -> None:
        await self._pool.execute("INSERT INTO ac_ban_eventi (user_id, azione, dettaglio) VALUES ($1, $2, $3::jsonb)",
                                 user_id, azione, json.dumps(dettaglio, sort_keys=True))

    async def eventi(self, user_id: int, limite: int = 10) -> list[dict]:
        righe = await self._pool.fetch(
            "SELECT azione, dettaglio, creato FROM ac_ban_eventi WHERE user_id = $1 ORDER BY id DESC LIMIT $2", user_id, limite)
        return [{"azione": r["azione"], "creato": r["creato"],
                 "dettaglio": r["dettaglio"] if isinstance(r["dettaglio"], dict) else json.loads(r["dettaglio"])} for r in righe]


def _get_pool():
    from core.database import db

    return db.pool


ac_ban_repo = AcBanRepository(pool_provider=_get_pool)
