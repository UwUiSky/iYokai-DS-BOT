"""
core/repositories/ticket_integrazioni_repo.py
=============================================
Le chiavi dei servizi esterni dei ticket, per server (TKT-088, D66). Qui si salva solo il dato già cifrato; la cifratura
sta in `core/ticket/ticket_integrazioni_logic.py`.
Funzioni coperte: SPEC §13 (TKT-088)
Dipende da: core/migrations/1055_ticket_integrazioni.sql
"""

from __future__ import annotations

from dataclasses import dataclass

import asyncpg

from core.ticket_integrazioni_logic import SERVIZI


@dataclass(frozen=True)
class Integrazione:
    cifrato: str
    attiva: bool


def _servizio(servizio: str) -> str:
    if servizio not in SERVIZI:
        raise ValueError(servizio)  # errore di programmazione, mai mostrato agli utenti
    return servizio


class TicketIntegrazioniRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    async def leggi(self, guild_id: int, servizio: str) -> Integrazione | None:
        r = await self._pool.fetchrow(
            "SELECT cifrato, attiva FROM ticket_integrazioni WHERE guild_id=$1 AND servizio=$2", guild_id, _servizio(servizio)
        )
        return Integrazione(r["cifrato"], r["attiva"]) if r else None

    async def salva(self, guild_id: int, servizio: str, cifrato: str, attore_id: int | None) -> None:
        """Una chiave nuova (o rimessa) accende l'integrazione."""
        await self._pool.execute(
            """INSERT INTO ticket_integrazioni (guild_id, servizio, cifrato, attiva, spenta_il, aggiornata_da, aggiornata_il)
               VALUES ($1, $2, $3, TRUE, NULL, $4, now())
               ON CONFLICT (guild_id, servizio) DO UPDATE SET cifrato = EXCLUDED.cifrato, attiva = TRUE, spenta_il = NULL,
                   aggiornata_da = EXCLUDED.aggiornata_da, aggiornata_il = now()""",
            guild_id, _servizio(servizio), cifrato, attore_id,
        )

    async def togli(self, guild_id: int, servizio: str) -> bool:
        stato = await self._pool.execute(
            "DELETE FROM ticket_integrazioni WHERE guild_id=$1 AND servizio=$2", guild_id, _servizio(servizio)
        )
        return stato.endswith(" 1")

    async def spegni(self, guild_id: int, servizio: str) -> bool:
        """Spegne l'integrazione. Vero solo se era accesa: chi avvisa lo staff lo fa una volta sola."""
        riga = await self._pool.fetchval(
            """UPDATE ticket_integrazioni SET attiva = FALSE, spenta_il = now()
               WHERE guild_id=$1 AND servizio=$2 AND attiva RETURNING 1""",
            guild_id, _servizio(servizio),
        )
        return riga is not None


def _get_pool():
    from core.database import db

    return db.pool


ticket_integrazioni_repo = TicketIntegrazioniRepository(pool_provider=_get_pool)
