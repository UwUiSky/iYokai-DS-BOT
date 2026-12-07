"""
core/repositories/backup_mirror_messaggi_repo.py
================================================
Collega ogni messaggio copiato dallo specchio (o dalla sincronia) alla sua copia nel server di backup,
così cancellazioni e modifiche del principale arrivano anche alla copia. Solo id, nessun testo.
Funzioni coperte: SPEC §11.9, #175 voce 12
"""

from __future__ import annotations

from collections.abc import Sequence


class BackupMirrorMessaggiRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self):
        return self._pool_provider()

    async def salva(self, fonte: str, messaggio_id: int, canale_id: int, guild_id: int, copia_id: int) -> None:
        await self._pool.execute(
            "INSERT INTO backup_mirror_messaggi (fonte, main_message_id, main_channel_id, main_guild_id, copia_id) "
            "VALUES ($1, $2, $3, $4, $5) ON CONFLICT (fonte, main_message_id) DO UPDATE SET copia_id = $5",
            fonte, messaggio_id, canale_id, guild_id, copia_id,
        )

    async def copie(self, fonte: str, messaggi_id: Sequence[int]) -> dict[int, int]:
        """Per i messaggi dati: id del messaggio originale -> id della copia (solo quelli copiati)."""
        if not messaggi_id:
            return {}
        righe = await self._pool.fetch(
            "SELECT main_message_id, copia_id FROM backup_mirror_messaggi "
            "WHERE fonte = $1 AND main_message_id = ANY($2::bigint[])",
            fonte, list(messaggi_id),
        )
        return {r["main_message_id"]: r["copia_id"] for r in righe}

    async def togli(self, fonte: str, messaggi_id: Sequence[int]) -> None:
        if messaggi_id:
            await self._pool.execute(
                "DELETE FROM backup_mirror_messaggi WHERE fonte = $1 AND main_message_id = ANY($2::bigint[])",
                fonte, list(messaggi_id),
            )


def _get_pool():
    from core.database import db
    return db.pool


backup_mirror_messaggi_repo = BackupMirrorMessaggiRepository(pool_provider=_get_pool)
