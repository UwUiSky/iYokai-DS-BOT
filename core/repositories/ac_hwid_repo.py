"""
core/repositories/ac_hwid_repo.py
=================================
Impronte HMAC degli identificativi del PC per persona (migrazione 1087, D205): l'ultima riga e il salvataggio (una riga nuova
solo se qualcosa è cambiato, al massimo `MAX_RIGHE_PERSONA` per persona) e la prima riga di un'installazione di Windows.
Valori come parametri.
Funzioni coperte: SPEC D.19 (#179, D205, D205-bis)
"""

from __future__ import annotations

import json

MAX_RIGHE_PERSONA = 20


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

    async def salva(self, user_id: int, valori: dict, tpm_tipo: str) -> None:
        """Se le impronte sono le stesse dell'ultima riga si aggiorna `visto`; altrimenti riga nuova e tetto per persona."""
        testo = json.dumps(valori, sort_keys=True, separators=(",", ":"))
        async with self._pool.acquire() as conn, conn.transaction():
            ultima = await conn.fetchrow("SELECT id, valori FROM ac_hwid WHERE user_id = $1 ORDER BY id DESC LIMIT 1 FOR UPDATE",
                                         user_id)
            prima = None if ultima is None else (ultima["valori"] if isinstance(ultima["valori"], dict) else json.loads(ultima["valori"]))
            if prima == valori:
                await conn.execute("UPDATE ac_hwid SET visto = now() WHERE id = $1", ultima["id"])
                return
            await conn.execute("INSERT INTO ac_hwid (user_id, valori, tpm_tipo) VALUES ($1, $2::jsonb, $3)", user_id, testo, tpm_tipo[:32])
            await conn.execute(
                "DELETE FROM ac_hwid WHERE user_id = $1 AND id NOT IN "
                "(SELECT id FROM ac_hwid WHERE user_id = $1 ORDER BY id DESC LIMIT $2)", user_id, MAX_RIGHE_PERSONA)


def _get_pool():
    from core.database import db

    return db.pool


hwid_repo = HwidRepository(pool_provider=_get_pool)
