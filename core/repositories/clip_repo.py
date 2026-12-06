"""
core/repositories/clip_repo.py
==============================
Dati delle clip di iYokai Desktop (migrazione 0989, D159, #108): la clip (solo ID del messaggio nel canale archivio),
le condivisioni nei server, le segnalazioni «qualità troppo bassa» e i token cifrati dei connettori social.
Funzioni coperte: SPEC D.14 (#108)
"""

from __future__ import annotations

import asyncpg


class ClipRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    # ------------------------------------------------------------ clip
    async def crea(self, *, codice: str, user_id: int, titolo: str, gioco: str, durata_s: int, dimensione: int, tipo: str,
                   channel_id: int, message_id: int, attachment_id: int, filename: str):
        return await self._pool.fetchrow(
            "INSERT INTO clip (codice, user_id, titolo, gioco, durata_s, dimensione, tipo, channel_id, message_id, attachment_id, filename) "
            "VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11) RETURNING *",
            codice, user_id, titolo, gioco, durata_s, dimensione, tipo, channel_id, message_id, attachment_id, filename,
        )

    async def per_codice(self, codice: str):
        return await self._pool.fetchrow("SELECT * FROM clip WHERE codice = $1", codice)

    async def per_id(self, clip_id: int):
        return await self._pool.fetchrow("SELECT * FROM clip WHERE id = $1", clip_id)

    async def elenco_utente(self, user_id: int, limite: int = 100):
        return await self._pool.fetch(
            "SELECT c.*, (SELECT count(*) FROM clip_segnalazioni s WHERE s.clip_id = c.id) AS segnalazioni "
            "FROM clip c WHERE c.user_id = $1 ORDER BY c.created_at DESC LIMIT $2", user_id, limite,
        )

    async def conta_utente(self, user_id: int) -> int:
        return await self._pool.fetchval("SELECT count(*) FROM clip WHERE user_id = $1", user_id)

    async def conta_ultime_24_ore(self, user_id: int | None = None) -> int:
        if user_id is None:
            return await self._pool.fetchval("SELECT count(*) FROM clip WHERE created_at > now() - interval '24 hours'")
        return await self._pool.fetchval(
            "SELECT count(*) FROM clip WHERE user_id = $1 AND created_at > now() - interval '24 hours'", user_id
        )

    async def elimina(self, clip_id: int) -> None:
        await self._pool.execute("DELETE FROM clip WHERE id = $1", clip_id)

    # ------------------------------------------------------------ condivisioni e segnalazioni
    async def aggiungi_condivisione(self, clip_id: int, guild_id: int, channel_id: int, message_id: int) -> None:
        await self._pool.execute(
            "INSERT INTO clip_condivisioni (clip_id, guild_id, channel_id, message_id) VALUES ($1,$2,$3,$4)",
            clip_id, guild_id, channel_id, message_id,
        )

    async def condivisioni(self, clip_id: int):
        return await self._pool.fetch("SELECT * FROM clip_condivisioni WHERE clip_id = $1 ORDER BY id", clip_id)

    async def segnala_qualita(self, clip_id: int, user_id: int) -> tuple[bool, int]:
        """(nuova, totale): una persona conta una volta sola."""
        esito = await self._pool.execute(
            "INSERT INTO clip_segnalazioni (clip_id, user_id) VALUES ($1,$2) ON CONFLICT DO NOTHING", clip_id, user_id
        )
        totale = await self._pool.fetchval("SELECT count(*) FROM clip_segnalazioni WHERE clip_id = $1", clip_id)
        return esito.endswith(" 1"), totale

    # ------------------------------------------------------------ connettori social
    async def salva_connettore(self, user_id: int, piattaforma: str, token_cifrato: str) -> None:
        await self._pool.execute(
            "INSERT INTO clip_connettori (user_id, piattaforma, token_cifrato) VALUES ($1,$2,$3) "
            "ON CONFLICT (user_id, piattaforma) DO UPDATE SET token_cifrato = EXCLUDED.token_cifrato", user_id, piattaforma, token_cifrato,
        )

    async def token_connettore(self, user_id: int, piattaforma: str) -> str | None:
        return await self._pool.fetchval(
            "SELECT token_cifrato FROM clip_connettori WHERE user_id = $1 AND piattaforma = $2", user_id, piattaforma
        )

    async def piattaforme_collegate(self, user_id: int) -> list[str]:
        righe = await self._pool.fetch("SELECT piattaforma FROM clip_connettori WHERE user_id = $1 ORDER BY piattaforma", user_id)
        return [r["piattaforma"] for r in righe]

    async def scollega_connettore(self, user_id: int, piattaforma: str) -> bool:
        esito = await self._pool.execute("DELETE FROM clip_connettori WHERE user_id = $1 AND piattaforma = $2", user_id, piattaforma)
        return esito.endswith(" 1")

    # ------------------------------------------------------------ valori del bot (AU)
    async def valore_bot(self, chiave: str) -> str | None:
        return await self._pool.fetchval("SELECT valore FROM bot_valori WHERE chiave = $1", chiave)

    async def salva_valore_bot(self, chiave: str, valore: str) -> None:
        await self._pool.execute(
            "INSERT INTO bot_valori (chiave, valore) VALUES ($1, $2) "
            "ON CONFLICT (chiave) DO UPDATE SET valore = EXCLUDED.valore, updated_at = now()", chiave, valore)


def _get_pool():
    from core.database import db

    return db.pool


clip_repo = ClipRepository(pool_provider=_get_pool)
