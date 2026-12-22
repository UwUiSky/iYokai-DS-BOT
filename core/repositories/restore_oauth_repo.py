"""
core/repositories/restore_oauth_repo.py
============================================
Persistenza dei token OAuth2 altrui usati per il restore massivo
(SPEC.md §11.11) — SEMPRE cifrati a riposo (core/web/oauth_crypto.py,
AES-256-GCM), mai in chiaro nel DB, con la retention concordata
esplicitamente con l'utente:

- Uscita SPONTANEA dell'utente dal server main → il token resta,
  ma da quel momento decorre una scadenza di 90 giorni: la applica la
  pulizia del registro dei dati (core/base/data_registry.py, `scadenza` di
  `restore_oauth_tokens`, eseguita da core/backup/retention_worker.py), non
  questo file.
- KICK → il token viene PRESERVATO senza scadenza, ma marcato
  "kicked_flagged": se l'utente rientra nel server, il chiamante
  (listener on_member_join) può avvisare gli admin in chat.
- BAN → il token viene PRESERVATO senza scadenza, marcato
  "banned_blacklisted": serve a impedire che un futuro restore lo
  riutilizzi per far rientrare qualcuno che è stato bannato (il
  chiamante controlla lo status prima di usare un token).
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime

import asyncpg

from cryptography.exceptions import InvalidTag

from core.oauth_crypto import decrypt_token, encrypt_token

logger = logging.getLogger("iyokai.restore_oauth_repo")

STATUS_ACTIVE = "active"
STATUS_KICKED_FLAGGED = "kicked_flagged"
STATUS_BANNED_BLACKLISTED = "banned_blacklisted"


@dataclass(frozen=True)
class RestoreOAuthToken:
    source_guild_id: int
    user_id: int
    # SEC-16: repr=False — decifrati in memoria dopo la lettura dal
    # repository, un log di debug con questo oggetto non deve
    # stamparli in chiaro.
    access_token: str = field(repr=False)
    refresh_token: str = field(repr=False)
    expires_at: datetime
    status: str
    granted_at: datetime
    left_at: datetime | None


async def run_migrations(pool: asyncpg.Pool) -> None:
    await pool.execute(
        """
        CREATE TABLE IF NOT EXISTS restore_oauth_tokens (
            source_guild_id         BIGINT NOT NULL,
            user_id                 BIGINT NOT NULL,
            encrypted_access_token  TEXT NOT NULL,
            encrypted_refresh_token TEXT NOT NULL,
            expires_at              TIMESTAMPTZ NOT NULL,
            status                  TEXT NOT NULL DEFAULT 'active',
            granted_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
            left_at                 TIMESTAMPTZ,
            PRIMARY KEY (source_guild_id, user_id)
        );

        CREATE INDEX IF NOT EXISTS idx_restore_oauth_tokens_status
            ON restore_oauth_tokens (status);
        """
    )


class RestoreOAuthRepository:
    def __init__(self, pool_provider, encryption_key_provider) -> None:
        self._pool_provider = pool_provider
        self._encryption_key_provider = encryption_key_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    @property
    def _key(self) -> str:
        return self._encryption_key_provider()

    @staticmethod
    def _aad(source_guild_id: int, user_id: int) -> bytes:
        """Dato associato (M 12.15): il cifrato vale solo per questa riga."""
        return f"{source_guild_id}:{user_id}".encode("ascii")

    def _row_to_token(self, row) -> RestoreOAuthToken:
        aad = self._aad(row["source_guild_id"], row["user_id"])
        return RestoreOAuthToken(
            source_guild_id=row["source_guild_id"],
            user_id=row["user_id"],
            access_token=decrypt_token(row["encrypted_access_token"], self._key, aad=aad),
            refresh_token=decrypt_token(row["encrypted_refresh_token"], self._key, aad=aad),
            expires_at=row["expires_at"],
            status=row["status"],
            granted_at=row["granted_at"],
            left_at=row["left_at"],
        )

    async def save_token(
        self,
        source_guild_id: int,
        user_id: int,
        access_token: str,
        refresh_token: str,
        expires_at: datetime,
    ) -> bool:
        """
        Salva/aggiorna un token — cifrato PRIMA di lasciare questo
        metodo, non dopo. Un nuovo consenso dell'utente riporta lo
        stato a 'active' e azzera left_at (rifà da capo il conto dei
        90 giorni se in precedenza era uscito e poi è rientrato/ha
        ri-autorizzato).

        SEC-19: l'unica eccezione è chi è 'banned_blacklisted' — la
        riga non viene toccata e il metodo restituisce False: un
        nuovo consenso non cancella un ban. True in tutti gli altri
        casi.
        """
        if await self.e_bannato(source_guild_id, user_id):
            return False  # D169: il ban nel server principale vale anche senza una riga di token
        aad = self._aad(source_guild_id, user_id)
        cifrato_access = encrypt_token(access_token, self._key, aad=aad)
        cifrato_refresh = encrypt_token(refresh_token, self._key, aad=aad)
        risultato = await self._pool.execute(
            """
            INSERT INTO restore_oauth_tokens
                (source_guild_id, user_id, encrypted_access_token,
                 encrypted_refresh_token, expires_at, status, left_at)
            VALUES ($1, $2, $3, $4, $5, $6, NULL)
            ON CONFLICT (source_guild_id, user_id) DO UPDATE SET
                encrypted_access_token = EXCLUDED.encrypted_access_token,
                encrypted_refresh_token = EXCLUDED.encrypted_refresh_token,
                expires_at = EXCLUDED.expires_at,
                status = EXCLUDED.status,
                left_at = NULL
            WHERE restore_oauth_tokens.status <> $7
            """,
            source_guild_id,
            user_id,
            cifrato_access,
            cifrato_refresh,
            expires_at,
            STATUS_ACTIVE,
            STATUS_BANNED_BLACKLISTED,
        )
        # "INSERT 0 1" se la riga è stata scritta, "INSERT 0 0" se il
        # WHERE ha fermato l'aggiornamento.
        return risultato.endswith(" 1")

    async def get_token(self, source_guild_id: int, user_id: int) -> RestoreOAuthToken | None:
        row = await self._pool.fetchrow(
            "SELECT * FROM restore_oauth_tokens WHERE source_guild_id = $1 AND user_id = $2",
            source_guild_id,
            user_id,
        )
        if row is None:
            return None
        try:
            return self._row_to_token(row)
        except (InvalidTag, ValueError):
            # M 12.15: una riga rovinata non blocca il resto. Chi chiama controlla lo
            # stato in chiaro (get_stato): un bannato resta bannato, e una riga
            # illeggibile non è mai un permesso a rientrare.
            logger.error(
                "Token OAuth illeggibile (riga rovinata o chiave diversa): server %s, utente %s.",
                source_guild_id,
                user_id,
            )
            return None

    async def get_stato(self, source_guild_id: int, user_id: int) -> str | None:
        """Lo stato in chiaro della riga (senza decifrare). None se la riga non esiste."""
        return await self._pool.fetchval(
            "SELECT status FROM restore_oauth_tokens WHERE source_guild_id = $1 AND user_id = $2",
            source_guild_id,
            user_id,
        )

    @asynccontextmanager
    async def blocco_restore(self, target_guild_id: int, source_guild_id: int | None = None):
        """
        Un solo ripristino alla volta per server di destinazione e, se dato, per server d'origine
        (advisory lock di PostgreSQL su una connessione dedicata): i token rinnovati stanno
        sull'origine, e due destinazioni sulla stessa origine rinnoverebbero lo stesso refresh token.
        Restituisce True se i blocchi sono stati presi, altrimenti False: c'è già un ripristino in corso.
        """
        chiavi = [target_guild_id | (1 << 62)]
        if source_guild_id is not None:
            chiavi.append(source_guild_id | (1 << 61))
        async with self._pool.acquire() as conn:
            presi: list[int] = []
            try:
                for chiave in chiavi:
                    if not await conn.fetchval("SELECT pg_try_advisory_lock($1)", chiave):
                        break
                    presi.append(chiave)
                yield len(presi) == len(chiavi)
            finally:
                for chiave in presi:
                    await conn.fetchval("SELECT pg_advisory_unlock($1)", chiave)

    async def salva_consenso(self, guild_id: int, user_id: int) -> None:
        """M 12.12: l'utente accetta un DM se il server va ripristinato."""
        await self._pool.execute(
            "INSERT INTO restore_consensi (guild_id, user_id) VALUES ($1, $2) "
            "ON CONFLICT (guild_id, user_id) DO UPDATE SET dato_il = now()",
            guild_id, user_id,
        )

    async def ritira_consenso(self, guild_id: int, user_id: int) -> None:
        await self._pool.execute(
            "DELETE FROM restore_consensi WHERE guild_id = $1 AND user_id = $2", guild_id, user_id
        )

    async def ha_consenso(self, guild_id: int, user_id: int) -> bool:
        """True se l'utente ha accettato i DM di ripristino o ha già dato il consenso OAuth."""
        riga = await self._pool.fetchval(
            """
            SELECT 1 FROM restore_consensi WHERE guild_id = $1 AND user_id = $2
            UNION ALL
            SELECT 1 FROM restore_oauth_tokens WHERE source_guild_id = $1 AND user_id = $2
            LIMIT 1
            """,
            guild_id, user_id,
        )
        return riga is not None

    async def gia_contattato(
        self, target_guild_id: int, source_guild_id: int, user_id: int, giorni: int = 7
    ) -> bool:
        """True se l'utente ha già ricevuto un DM di rientro negli ultimi ``giorni``."""
        riga = await self._pool.fetchval(
            """
            SELECT 1 FROM restore_contacts
            WHERE target_guild_id = $1 AND source_guild_id = $2 AND user_id = $3
              AND contacted_at > now() - make_interval(days => $4)
            """,
            target_guild_id, source_guild_id, user_id, giorni,
        )
        return riga is not None

    async def segna_contattato(
        self, target_guild_id: int, source_guild_id: int, user_id: int, tipo: str
    ) -> None:
        await self._pool.execute(
            """
            INSERT INTO restore_contacts (target_guild_id, source_guild_id, user_id, kind)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (target_guild_id, source_guild_id, user_id)
            DO UPDATE SET kind = EXCLUDED.kind, contacted_at = now()
            """,
            target_guild_id, source_guild_id, user_id, tipo,
        )

    async def aggiorna_token(
        self,
        source_guild_id: int,
        user_id: int,
        access_token: str,
        refresh_token: str,
        expires_at: datetime,
    ) -> None:
        """Dopo un rinnovo (M 12.10): cambia solo i token e la scadenza, lo stato resta."""
        aad = self._aad(source_guild_id, user_id)
        await self._pool.execute(
            """
            UPDATE restore_oauth_tokens
            SET encrypted_access_token = $3, encrypted_refresh_token = $4, expires_at = $5
            WHERE source_guild_id = $1 AND user_id = $2 AND status <> $6
            """,
            source_guild_id,
            user_id,
            encrypt_token(access_token, self._key, aad=aad),
            encrypt_token(refresh_token, self._key, aad=aad),
            expires_at,
            STATUS_BANNED_BLACKLISTED,
        )

    async def mark_left_voluntarily(self, source_guild_id: int, user_id: int) -> None:
        await self._pool.execute(
            "UPDATE restore_oauth_tokens SET left_at = now() "
            "WHERE source_guild_id = $1 AND user_id = $2 AND status = $3",
            source_guild_id,
            user_id,
            STATUS_ACTIVE,
        )

    async def segna_rientrato(self, source_guild_id: int, user_id: int) -> None:
        """È rientrato nel server principale: l'uscita volontaria non vale più."""
        await self._pool.execute(
            "UPDATE restore_oauth_tokens SET left_at = NULL "
            "WHERE source_guild_id = $1 AND user_id = $2 AND left_at IS NOT NULL",
            source_guild_id,
            user_id,
        )

    async def mark_kicked(self, source_guild_id: int, user_id: int) -> None:
        await self._pool.execute(
            "UPDATE restore_oauth_tokens SET status = $3 "
            "WHERE source_guild_id = $1 AND user_id = $2",
            source_guild_id,
            user_id,
            STATUS_KICKED_FLAGGED,
        )

    async def mark_banned(self, source_guild_id: int, user_id: int) -> None:
        """
        D169: scrive il segno di ban (anche senza token) e cancella i token cifrati:
        resta solo il segno, che non va via con la cancellazione dei dati dell'utente.
        """
        async with self._pool.acquire() as conn:
            async with conn.transaction():
                await conn.execute(
                    "INSERT INTO restore_ban_server (source_guild_id, user_id) VALUES ($1, $2) "
                    "ON CONFLICT DO NOTHING",
                    source_guild_id,
                    user_id,
                )
                await conn.execute(
                    "DELETE FROM restore_oauth_tokens WHERE source_guild_id = $1 AND user_id = $2",
                    source_guild_id,
                    user_id,
                )

    async def e_bannato(self, source_guild_id: int, user_id: int) -> bool:
        """True se l'utente è bannato dal server principale (segno di ban, D169)."""
        riga = await self._pool.fetchval(
            "SELECT 1 FROM restore_ban_server WHERE source_guild_id = $1 AND user_id = $2",
            source_guild_id,
            user_id,
        )
        return riga is not None

    async def togli_ban(self, source_guild_id: int, user_id: int) -> None:
        """Il ban è stato tolto nel server principale: cade anche il segno."""
        await self._pool.execute(
            "DELETE FROM restore_ban_server WHERE source_guild_id = $1 AND user_id = $2",
            source_guild_id,
            user_id,
        )

    async def delete_token(self, source_guild_id: int, user_id: int) -> None:
        await self._pool.execute(
            "DELETE FROM restore_oauth_tokens WHERE source_guild_id = $1 AND user_id = $2",
            source_guild_id,
            user_id,
        )


def _get_pool():
    from core.database import db
    return db.pool


def _get_encryption_key() -> str:
    from core.config import config
    return config.OAUTH_ENCRYPTION_KEY


restore_oauth_repo = RestoreOAuthRepository(
    pool_provider=_get_pool, encryption_key_provider=_get_encryption_key
)
