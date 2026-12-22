"""
core/repositories/ticket_drive_repo.py
======================================
Il collegamento del server a Google Drive e gli stati monouso del collegamento (TKT-073, #157). Qui si salva solo il dato già
cifrato; la cifratura sta in `core/ticket/ticket_drive_logic.py`.
Funzioni coperte: SPEC §13.22 (TKT-073)
Dipende da: core/migrations/1084_ticket_drive.sql
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import asyncpg

MAX_STATI_PER_UTENTE = 5  # chi preme «Collega» mille volte non riempie la tabella


@dataclass(frozen=True)
class Collegamento:
    cifrato: str
    cartella_id: str | None
    attiva: bool


@dataclass(frozen=True)
class StatoCollegamento:
    guild_id: int
    discord_user_id: int
    sessione_impronta: str


class TicketDriveRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    async def leggi(self, guild_id: int) -> Collegamento | None:
        r = await self._pool.fetchrow("SELECT cifrato, cartella_id, attiva FROM ticket_drive WHERE guild_id=$1", guild_id)
        return Collegamento(r["cifrato"], r["cartella_id"], r["attiva"]) if r else None

    async def salva(self, guild_id: int, cifrato: str, cartella_id: str | None, attore_id: int | None) -> None:
        """Un collegamento nuovo (o rifatto) accende l'archivio."""
        await self._pool.execute(
            """INSERT INTO ticket_drive (guild_id, cifrato, cartella_id, attiva, spenta_il, collegata_da, collegata_il)
               VALUES ($1, $2, $3, TRUE, NULL, $4, now())
               ON CONFLICT (guild_id) DO UPDATE SET cifrato = EXCLUDED.cifrato, cartella_id = EXCLUDED.cartella_id, attiva = TRUE,
                   spenta_il = NULL, collegata_da = EXCLUDED.collegata_da, collegata_il = now()""",
            guild_id, cifrato, cartella_id, attore_id,
        )

    async def imposta_cartella(self, guild_id: int, cartella_id: str) -> None:
        await self._pool.execute("UPDATE ticket_drive SET cartella_id=$2 WHERE guild_id=$1", guild_id, cartella_id)

    async def togli(self, guild_id: int) -> bool:
        return (await self._pool.execute("DELETE FROM ticket_drive WHERE guild_id=$1", guild_id)).endswith(" 1")

    async def spegni(self, guild_id: int) -> bool:
        """Spegne l'archivio. Vero solo se era acceso: chi avvisa lo staff lo fa una volta sola."""
        riga = await self._pool.fetchval(
            "UPDATE ticket_drive SET attiva = FALSE, spenta_il = now() WHERE guild_id=$1 AND attiva RETURNING 1", guild_id
        )
        return riga is not None

    async def crea_stato(self, impronta: str, guild_id: int, user_id: int, sessione_impronta: str, minuti: int) -> None:
        await self._pool.execute("DELETE FROM ticket_drive_stati WHERE scade_il < now()")
        await self._pool.execute(
            """DELETE FROM ticket_drive_stati WHERE impronta IN (
                   SELECT impronta FROM ticket_drive_stati WHERE discord_user_id=$1 ORDER BY scade_il DESC OFFSET $2)""",
            user_id, MAX_STATI_PER_UTENTE - 1,
        )
        await self._pool.execute(
            "INSERT INTO ticket_drive_stati (impronta, guild_id, discord_user_id, sessione_impronta, scade_il) VALUES ($1,$2,$3,$4,$5)",
            impronta, guild_id, user_id, sessione_impronta, datetime.now(timezone.utc) + timedelta(minutes=minuti),
        )

    async def consuma_stato(self, impronta: str) -> StatoCollegamento | None:
        """Atomico: lo stato vale una volta sola."""
        r = await self._pool.fetchrow(
            """DELETE FROM ticket_drive_stati WHERE impronta=$1 AND scade_il > now()
               RETURNING guild_id, discord_user_id, sessione_impronta""",
            impronta,
        )
        return StatoCollegamento(r["guild_id"], r["discord_user_id"], r["sessione_impronta"]) if r else None


def _get_pool():
    from core.database import db

    return db.pool


ticket_drive_repo = TicketDriveRepository(pool_provider=_get_pool)
