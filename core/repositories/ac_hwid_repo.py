"""
core/repositories/ac_hwid_repo.py
=================================
Impronte HMAC degli identificativi del PC per persona (migrazione 1087, D205): l'ultima riga e il salvataggio (una riga nuova
solo se qualcosa è cambiato, al massimo `MAX_RIGHE_PERSONA` per persona), la prima riga di un'installazione di Windows, lo
storico della persona e quello degli esclusi (D231).
Valori come parametri.
Funzioni coperte: SPEC D.19 (#179, D205, D205-bis, D231)
"""

from __future__ import annotations

import json

MAX_RIGHE_PERSONA = 20
MAX_RIGHE_ESCLUSI = 2000
_COLONNE_STORICO = "h.valori, h.contatori, extract(epoch FROM now() - h.visto) / 3600 AS ore_passate"


def _riga(riga) -> dict:
    valori, contatori = (v if not isinstance(v, str) else json.loads(v) for v in (riga["valori"], riga["contatori"]))
    return {"valori": valori, "contatori": contatori, "ore_passate": float(riga["ore_passate"])}


class HwidRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self):
        return self._pool_provider()

    async def ultimo(self, user_id: int) -> dict | None:
        """Le impronte dell'ultima sessione della persona, o None."""
        valore = await self._pool.fetchval("SELECT valori FROM ac_hwid WHERE user_id = $1 ORDER BY id DESC LIMIT 1", user_id)
        if valore is None:
            return None
        return valore if isinstance(valore, dict) else json.loads(valore)

    async def ultimo_visto(self, user_id: int):
        """Le impronte dell'ultima sessione e quando sono state viste l'ultima volta (`valori`, `visto`), o None."""
        riga = await self._pool.fetchrow("SELECT valori, visto FROM ac_hwid WHERE user_id = $1 ORDER BY id DESC LIMIT 1", user_id)
        if riga is None:
            return None
        valori = riga["valori"] if isinstance(riga["valori"], dict) else json.loads(riga["valori"])
        return {"valori": valori, "visto": riga["visto"]}

    async def prima_di_installazione(self, user_id: int, installazione: str) -> dict | None:
        """La prima riga della persona con la stessa installazione di Windows (HMAC): gli ID «di partenza» (D205-bis)."""
        valore = await self._pool.fetchval(
            "SELECT valori FROM ac_hwid WHERE user_id = $1 AND valori->>'installazione' = $2 ORDER BY id LIMIT 1", user_id, installazione)
        if valore is None:
            return None
        return valore if isinstance(valore, dict) else json.loads(valore)

    async def storico(self, user_id: int) -> list[dict]:
        """D231: tutte le sessioni ricordate della persona, dalla più nuova: `{valori, contatori, ore_passate}`."""
        return [_riga(r) for r in await self._pool.fetch(
            f"SELECT {_COLONNE_STORICO} FROM ac_hwid h WHERE h.user_id = $1 ORDER BY h.id DESC", user_id)]

    async def esclusi(self, user_id: int) -> list[dict]:
        """D231: come `storico`, per le ALTRE persone bannate dall'anticheat o con una manomissione certa. Solo le più recenti."""
        return [_riga(r) for r in await self._pool.fetch(
            f"SELECT {_COLONNE_STORICO} FROM ac_hwid h WHERE h.user_id <> $1 AND (EXISTS (SELECT 1 FROM ac_ban b WHERE "
            "b.user_id = h.user_id AND b.tolto_il IS NULL) OR EXISTS (SELECT 1 FROM ac_manomissioni m WHERE m.user_id = h.user_id)) "
            "ORDER BY h.id DESC LIMIT $2", user_id, MAX_RIGHE_ESCLUSI)]

    async def salva(self, user_id: int, valori: dict, tpm_tipo: str, contatori: list[dict] | None = None) -> None:
        """Se le impronte sono le stesse dell'ultima riga si aggiornano `visto` e i contaore; altrimenti riga nuova e tetto per persona."""
        conta = json.dumps(contatori or [], sort_keys=True, separators=(",", ":"))
        testo = json.dumps(valori, sort_keys=True, separators=(",", ":"))
        async with self._pool.acquire() as conn, conn.transaction():
            ultima = await conn.fetchrow("SELECT id, valori FROM ac_hwid WHERE user_id = $1 ORDER BY id DESC LIMIT 1 FOR UPDATE",
                                         user_id)
            prima = None if ultima is None else (ultima["valori"] if isinstance(ultima["valori"], dict) else json.loads(ultima["valori"]))
            if prima == valori:
                await conn.execute("UPDATE ac_hwid SET visto = now(), contatori = $2::jsonb WHERE id = $1", ultima["id"], conta)
                return
            await conn.execute("INSERT INTO ac_hwid (user_id, valori, tpm_tipo, contatori) VALUES ($1, $2::jsonb, $3, $4::jsonb)",
                               user_id, testo, tpm_tipo[:32], conta)
            await conn.execute(
                "DELETE FROM ac_hwid WHERE user_id = $1 AND id NOT IN "
                "(SELECT id FROM ac_hwid WHERE user_id = $1 ORDER BY id DESC LIMIT $2)", user_id, MAX_RIGHE_PERSONA)


def _get_pool():
    from core.database import db

    return db.pool


hwid_repo = HwidRepository(pool_provider=_get_pool)
