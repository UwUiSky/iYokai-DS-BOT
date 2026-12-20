"""
core/repositories/hub_streamer_repo.py
======================================
Dati dell'hub degli streamer (migrazione 0988, D158, #108): canale collegato e consenso a comparire, preferiti. La sezione
«iYokai» legge i canali collegati (Twitch dai ruoli collegati, Kick dichiarato) e quelli seguiti dagli avvisi live.
Funzioni coperte: SPEC D.13 (#108)
"""

from __future__ import annotations

from datetime import datetime

import asyncpg

from core.hub_streamer_logic import MAX_PREFERITI

OK, GIA, PIENO = "ok", "gia", "pieno"


class HubStreamerRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    # ------------------------------------------------------------ canale collegato e consenso
    async def collega_kick(self, user_id: int, slug: str, codice: str = "", scade_il: datetime | None = None) -> None:
        """Dichiara il canale Kick con il suo codice di prova. NON provato: compare nell'hub solo dopo `prova_kick` (D207)."""
        await self._pool.execute(
            "INSERT INTO hub_canali (user_id, piattaforma, canale, kick_provato, kick_codice, kick_codice_scade) "
            "VALUES ($1, 'kick', $2, FALSE, $3, $4) "
            "ON CONFLICT (user_id, piattaforma) DO UPDATE SET canale = EXCLUDED.canale, kick_provato = FALSE, "
            "kick_codice = EXCLUDED.kick_codice, kick_codice_scade = EXCLUDED.kick_codice_scade",
            user_id, slug, codice, scade_il,
        )

    async def richiesta_kick(self, user_id: int) -> dict | None:
        """La dichiarazione di Kick della persona (provata o no): slug, codice, scadenza, provato."""
        riga = await self._pool.fetchrow(
            "SELECT canale, kick_codice, kick_codice_scade, kick_provato FROM hub_canali "
            "WHERE user_id = $1 AND piattaforma = 'kick' AND canale <> ''", user_id,
        )
        return None if riga is None else {
            "canale": riga["canale"], "codice": riga["kick_codice"], "scade_il": riga["kick_codice_scade"], "provato": riga["kick_provato"],
        }

    async def prova_kick(self, user_id: int, slug: str) -> list[int]:
        """
        La persona ha provato che il canale è suo: segna la dichiarazione come provata e toglie quelle (false) degli altri
        sullo stesso canale. Lo streamer vero può sempre togliere un collegamento falso al suo canale. Torna chi è stato tolto.
        """
        async with self._pool.acquire() as conn, conn.transaction():
            aggiornate = await conn.execute(
                "UPDATE hub_canali SET kick_provato = TRUE, kick_codice = '', kick_codice_scade = NULL "
                "WHERE user_id = $1 AND piattaforma = 'kick' AND lower(canale) = lower($2)", user_id, slug,
            )
            if not aggiornate.endswith(" 1"):
                return []
            tolti = await conn.fetch(
                "DELETE FROM hub_canali WHERE piattaforma = 'kick' AND lower(canale) = lower($1) AND user_id <> $2 RETURNING user_id", slug, user_id,
            )
            return [r["user_id"] for r in tolti]

    async def scollega_kick(self, user_id: int) -> bool:
        esito = await self._pool.execute("DELETE FROM hub_canali WHERE user_id = $1 AND piattaforma = 'kick'", user_id)
        return esito.endswith(" 1")

    async def imposta_mostra(self, user_id: int, piattaforma: str, mostra: bool) -> None:
        await self._pool.execute(
            "INSERT INTO hub_canali (user_id, piattaforma, mostra) VALUES ($1, $2, $3) "
            "ON CONFLICT (user_id, piattaforma) DO UPDATE SET mostra = EXCLUDED.mostra", user_id, piattaforma, mostra,
        )

    async def canali_della_persona(self, user_id: int) -> dict[str, tuple[str, bool]]:
        """piattaforma -> (canale, mostra) di ciò che la persona ha collegato (Twitch dai ruoli collegati)."""
        righe = await self._pool.fetch(
            """SELECT 'twitch' AS piattaforma, r.twitch_login AS canale, COALESCE(h.mostra, TRUE) AS mostra
                 FROM ruoli_collegati_twitch r LEFT JOIN hub_canali h
                   ON h.user_id = r.user_id AND h.piattaforma = 'twitch' WHERE r.user_id = $1
               UNION ALL
               SELECT piattaforma, canale, mostra FROM hub_canali
                WHERE user_id = $1 AND piattaforma = 'kick' AND canale <> '' AND kick_provato""", user_id,
        )
        return {r["piattaforma"]: (r["canale"], r["mostra"]) for r in righe}

    async def collegati(self) -> list[tuple[str, str, bool]]:
        """(piattaforma, canale, mostra) di tutte le persone che hanno collegato un canale."""
        righe = await self._pool.fetch(
            """SELECT 'twitch' AS p, lower(r.twitch_login) AS c, COALESCE(h.mostra, TRUE) AS m
                 FROM ruoli_collegati_twitch r LEFT JOIN hub_canali h
                   ON h.user_id = r.user_id AND h.piattaforma = 'twitch'
               UNION ALL
               SELECT piattaforma, lower(canale), mostra FROM hub_canali WHERE piattaforma = 'kick' AND canale <> '' AND kick_provato"""
        )
        return [(r["p"], r["c"], r["m"]) for r in righe]

    # ------------------------------------------------------------ preferiti
    async def preferiti(self, user_id: int) -> list[tuple[str, str]]:
        righe = await self._pool.fetch(
            "SELECT piattaforma, canale FROM hub_preferiti WHERE user_id = $1 ORDER BY created_at, canale", user_id
        )
        return [(r["piattaforma"], r["canale"]) for r in righe]

    async def aggiungi_preferito(self, user_id: int, piattaforma: str, canale: str) -> str:
        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute("SELECT pg_advisory_xact_lock(hashtextextended('hub_preferiti:' || ($1::bigint)::text, 0))", user_id)
            if await conn.fetchval(
                "SELECT 1 FROM hub_preferiti WHERE user_id = $1 AND piattaforma = $2 AND canale = $3", user_id, piattaforma, canale
            ):
                return GIA
            if await conn.fetchval("SELECT count(*) FROM hub_preferiti WHERE user_id = $1", user_id) >= MAX_PREFERITI:
                return PIENO
            await conn.execute(
                "INSERT INTO hub_preferiti (user_id, piattaforma, canale) VALUES ($1, $2, $3)", user_id, piattaforma, canale
            )
            return OK

    async def togli_preferito(self, user_id: int, piattaforma: str, canale: str) -> bool:
        esito = await self._pool.execute(
            "DELETE FROM hub_preferiti WHERE user_id = $1 AND piattaforma = $2 AND canale = $3", user_id, piattaforma, canale
        )
        return esito.endswith(" 1")

    async def preferiti_da_seguire(self, piattaforma: str, limite: int) -> list[str]:
        """I canali preferiti (distinti, solo di chi ha collegato Desktop) che il giro degli avvisi controlla in più."""
        righe = await self._pool.fetch(
            """SELECT p.canale FROM hub_preferiti p JOIN desktop_tokens d ON d.user_id = p.user_id AND d.scade_il > now()
               WHERE p.piattaforma = $1 GROUP BY p.canale ORDER BY count(*) DESC, p.canale LIMIT $2""", piattaforma, limite,
        )
        return [r["canale"] for r in righe]

    async def chi_ha_come_preferito(self, piattaforma: str, canale: str) -> list[int]:
        righe = await self._pool.fetch(
            "SELECT user_id FROM hub_preferiti WHERE piattaforma = $1 AND canale = $2", piattaforma, canale
        )
        return [r["user_id"] for r in righe]


def _get_pool():
    from core.database import db

    return db.pool


hub_streamer_repo = HubStreamerRepository(pool_provider=_get_pool)
