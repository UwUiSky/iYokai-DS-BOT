"""
core/repositories/ac_ban_repo.py
================================
Ban dell'hardware di iYokai AC (migrazioni 1305 e 1306): chi è bannato, i pezzi dei suoi PC (solo HMAC), la whitelist, le persone
di fiducia e lo storico degli eventi.
Funzioni coperte: SPEC D.19 (#179, D232, D233)
"""

from __future__ import annotations

import json

OVUNQUE = 0                   # `ac_whitelist.guild_id`: vale in tutti i server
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

    async def bannati_tra(self, utenti: list[int], guild_id: int) -> set[int]:
        """I bannati che in questo server non possono giocare: chi è nella whitelist del server non c'è."""
        righe = await self._pool.fetch(
            "SELECT user_id FROM ac_ban b WHERE tolto_il IS NULL AND user_id = ANY($1::bigint[]) "
            "AND NOT EXISTS (SELECT 1 FROM ac_whitelist s WHERE s.user_id = b.user_id AND s.guild_id = $2)", utenti, guild_id)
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
            await conn.execute("DELETE FROM ac_whitelist WHERE user_id = ANY($1::bigint[])", tolti)
            await conn.execute("DELETE FROM tornei_esclusi WHERE motivo = 'ban_ac' AND user_id = ANY($1::bigint[])", tolti)
        return tolti

    # ------------------------------------------------------------ whitelist e persone di fiducia (D233)
    async def whitelist_di(self, user_id: int) -> set[int]:
        """I server in cui la persona può giocare lo stesso; `OVUNQUE` = tutti."""
        return {r["guild_id"] for r in await self._pool.fetch("SELECT guild_id FROM ac_whitelist WHERE user_id = $1", user_id)}

    async def in_whitelist(self, guild_id: int, user_id: int, da: int) -> None:
        """Mette la persona nella whitelist di un server (o `OVUNQUE`): lì può rientrare nei tornei da cui il ban l'ha fatta uscire."""
        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute("INSERT INTO ac_whitelist (guild_id, user_id, deciso_da) VALUES ($1, $2, $3) ON CONFLICT DO NOTHING", guild_id, user_id, da)
            await conn.execute("DELETE FROM tornei_esclusi e USING tornei t WHERE t.id = e.torneo_id AND e.motivo = 'ban_ac' AND e.user_id = $1 "
                               "AND ($2 = 0 OR t.guild_id = $2)", user_id, guild_id)

    async def fuori_whitelist(self, guild_id: int, user_id: int) -> bool:
        return bool(await self._pool.fetchval("DELETE FROM ac_whitelist WHERE guild_id = $1 AND user_id = $2 RETURNING TRUE", guild_id, user_id))

    async def svuota_whitelist(self, user_id: int) -> None:
        await self._pool.execute("DELETE FROM ac_whitelist WHERE user_id = $1", user_id)

    async def elenco_whitelist(self, guild_id: int, limite: int) -> list[dict]:
        return [dict(r) for r in await self._pool.fetch(
            "SELECT user_id, deciso_da, deciso_il FROM ac_whitelist WHERE guild_id = $1 ORDER BY deciso_il DESC, user_id LIMIT $2", guild_id, limite)]

    async def fidati(self) -> list[int]:
        """Le persone di fiducia. Una persona bannata non conta, finché lo è."""
        return [r["user_id"] for r in await self._pool.fetch(
            "SELECT user_id FROM ac_ban_fidati f WHERE NOT EXISTS (SELECT 1 FROM ac_ban b WHERE b.user_id = f.user_id AND b.tolto_il IS NULL) "
            "ORDER BY aggiunto_il, user_id")]

    async def aggiungi_fidato(self, user_id: int, da: int) -> None:
        await self._pool.execute("INSERT INTO ac_ban_fidati (user_id, aggiunto_da) VALUES ($1, $2) ON CONFLICT DO NOTHING", user_id, da)

    async def togli_fidato(self, user_id: int) -> None:
        await self._pool.execute("DELETE FROM ac_ban_fidati WHERE user_id = $1", user_id)

    async def server_del_torneo(self, torneo_id: int) -> int | None:
        return await self._pool.fetchval("SELECT guild_id FROM tornei WHERE id = $1", torneo_id)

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
