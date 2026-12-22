"""
core/repositories/automod_advanced_repo.py
==============================================
Persistenza dei filtri AutoMod avanzati lato bot (SPEC.md
§6.3-§6.14): anti-link, anti-spam (messaggi/emoji/sticker/allegati),
anti-caps, anti-zalgo, anti-mass-mention, le eccezioni per
canale/ruolo (§6.11/§6.12), le azioni configurabili per violazione
(§6.13) e il canale di log (§6.14, la riga di log persistente vive
invece in `automod_action_log` più sotto).

Un'unica riga JSONB per server (stesso pattern di `guild_config.
settings`): la configurazione ha troppi campi annidati per
giustificare una colonna dedicata per ciascuno, e cresce ancora se in
futuro si aggiungono altri filtri.
"""

from __future__ import annotations

import json
from datetime import datetime
from dataclasses import dataclass

import asyncpg

from core.automod_calore_logic import config_a_json as calore_a_json, config_da_json as calore_da_json
from core.automod_advanced_logic import (
    AntiLinkConfig,
    AutomodAdvancedConfig,
    CapsFilterConfig,
    RateFilterConfig,
    ThresholdFilterConfig,
)

# Azioni valide per una violazione (SPEC.md §6.13). L'ordine qui è
# anche l'ordine di ESECUZIONE quando più azioni sono configurate
# insieme: "delete" va sempre prima (altrimenti mute/ban su un utente
# che se ne va per il ban lascerebbe comunque il messaggio incriminato
# visibile per una frazione di secondo in più del necessario).
VALID_ACTIONS = ("delete", "warn", "mute", "kick", "ban")

DEFAULT_MUTE_DURATION_SECONDS = 600  # 10 minuti — valore di default per inferenza, configurabile


@dataclass(frozen=True)
class AutomodAdvancedSettings:
    """Configurazione completa per un server: filtri + eccezioni + azioni + log."""

    guild_id: int
    config: AutomodAdvancedConfig
    exempt_channel_ids: tuple[int, ...]
    exempt_role_ids: tuple[int, ...]
    actions: dict  # {violation_key: tuple[str, ...]}
    mute_duration_seconds: int
    log_channel_id: int | None


def _default_settings(guild_id: int) -> AutomodAdvancedSettings:
    return AutomodAdvancedSettings(
        guild_id=guild_id,
        config=AutomodAdvancedConfig(),
        exempt_channel_ids=(),
        exempt_role_ids=(),
        actions={},
        mute_duration_seconds=DEFAULT_MUTE_DURATION_SECONDS,
        log_channel_id=None,
    )


def _to_json(settings: AutomodAdvancedSettings) -> str:
    config = settings.config
    return json.dumps(
        {
            "anti_link": {
                "mode": config.anti_link.mode,
                "whitelist": list(config.anti_link.whitelist),
                "blacklist": list(config.anti_link.blacklist),
            },
            "anti_spam_messages": {
                "enabled": config.anti_spam_messages.enabled,
                "max_count": config.anti_spam_messages.max_count,
                "window_seconds": config.anti_spam_messages.window_seconds,
            },
            "anti_spam_emoji": {
                "enabled": config.anti_spam_emoji.enabled,
                "max_count": config.anti_spam_emoji.max_count,
            },
            "anti_spam_sticker": {
                "enabled": config.anti_spam_sticker.enabled,
                "max_count": config.anti_spam_sticker.max_count,
                "window_seconds": config.anti_spam_sticker.window_seconds,
            },
            "anti_caps": {
                "enabled": config.anti_caps.enabled,
                "threshold_percent": config.anti_caps.threshold_percent,
                "min_length": config.anti_caps.min_length,
            },
            "anti_zalgo_enabled": config.anti_zalgo_enabled,
            "anti_phishing_enabled": config.anti_phishing_enabled,
            "phishing_accorciatori": config.phishing_accorciatori,
            "phishing_inviti_adulti": config.phishing_inviti_adulti,
            "phishing_siti": list(config.phishing_siti),
            "link_pericolosi": config.link_pericolosi,
            "phishing_azione_extra": config.phishing_azione_extra,
            "max_a_capo": config.max_a_capo,
            "max_lunghezza": config.max_lunghezza,
            "max_spoiler": config.max_spoiler,
            "anti_mass_mention": {
                "enabled": config.anti_mass_mention.enabled,
                "max_count": config.anti_mass_mention.max_count,
            },
            "anti_attachment_spam": {
                "enabled": config.anti_attachment_spam.enabled,
                "max_count": config.anti_attachment_spam.max_count,
                "window_seconds": config.anti_attachment_spam.window_seconds,
            },
            "max_ripetuti": config.max_ripetuti,
            "min_caratteri": config.min_caratteri,
            "link_nel_tempo": {
                "enabled": config.link_nel_tempo.enabled,
                "max_count": config.link_nel_tempo.max_count,
                "window_seconds": config.link_nel_tempo.window_seconds,
            },
            "menzioni_nel_tempo": {
                "enabled": config.menzioni_nel_tempo.enabled,
                "max_count": config.menzioni_nel_tempo.max_count,
                "window_seconds": config.menzioni_nel_tempo.window_seconds,
            },
            "controlla_embed": config.controlla_embed,
            "controlla_inoltrati": config.controlla_inoltrati,
            "estensioni_vietate": list(config.estensioni_vietate),
            "file_pericolosi": config.file_pericolosi,
            "canali_solo_media": list(config.canali_solo_media),
            "canali_senza_allegati": list(config.canali_senza_allegati),
            "calore": calore_a_json(config.calore),
            "exempt_channel_ids": list(settings.exempt_channel_ids),
            "exempt_role_ids": list(settings.exempt_role_ids),
            "actions": {k: list(v) for k, v in settings.actions.items()},
            "mute_duration_seconds": settings.mute_duration_seconds,
            "log_channel_id": settings.log_channel_id,
        }
    )


def _from_json(guild_id: int, raw: str) -> AutomodAdvancedSettings:
    data = json.loads(raw)
    link = data.get("anti_link", {})
    spam_msg = data.get("anti_spam_messages", {})
    spam_emoji = data.get("anti_spam_emoji", {})
    spam_sticker = data.get("anti_spam_sticker", {})
    caps = data.get("anti_caps", {})
    mention = data.get("anti_mass_mention", {})
    attach = data.get("anti_attachment_spam", {})
    link_t = data.get("link_nel_tempo", {})
    menz_t = data.get("menzioni_nel_tempo", {})

    config = AutomodAdvancedConfig(
        anti_link=AntiLinkConfig(
            mode=link.get("mode", "off"),
            whitelist=tuple(link.get("whitelist", [])),
            blacklist=tuple(link.get("blacklist", [])),
        ),
        anti_spam_messages=RateFilterConfig(
            enabled=spam_msg.get("enabled", False),
            max_count=spam_msg.get("max_count", 5),
            window_seconds=spam_msg.get("window_seconds", 10),
        ),
        anti_spam_emoji=ThresholdFilterConfig(
            enabled=spam_emoji.get("enabled", False),
            max_count=spam_emoji.get("max_count", 5),
        ),
        anti_spam_sticker=RateFilterConfig(
            enabled=spam_sticker.get("enabled", False),
            max_count=spam_sticker.get("max_count", 3),
            window_seconds=spam_sticker.get("window_seconds", 30),
        ),
        anti_caps=CapsFilterConfig(
            enabled=caps.get("enabled", False),
            threshold_percent=caps.get("threshold_percent", 70),
            min_length=caps.get("min_length", 10),
        ),
        anti_zalgo_enabled=data.get("anti_zalgo_enabled", False),
        anti_phishing_enabled=data.get("anti_phishing_enabled", False),
        phishing_accorciatori=data.get("phishing_accorciatori", False),
        phishing_inviti_adulti=data.get("phishing_inviti_adulti", False),
        phishing_siti=tuple(c for c in (data.get("phishing_siti") or ()) if c in ("ip_logger", "adulti", "malware")),
        link_pericolosi=data.get("link_pericolosi", 0) if data.get("link_pericolosi", 0) in (0, 1, 2) else 0,
        phishing_azione_extra=data.get("phishing_azione_extra", ""),
        max_a_capo=data.get("max_a_capo", 0),
        max_lunghezza=data.get("max_lunghezza", 0),
        max_spoiler=data.get("max_spoiler", 0),
        anti_mass_mention=ThresholdFilterConfig(
            enabled=mention.get("enabled", False),
            max_count=mention.get("max_count", 5),
        ),
        anti_attachment_spam=RateFilterConfig(
            enabled=attach.get("enabled", False),
            max_count=attach.get("max_count", 5),
            window_seconds=attach.get("window_seconds", 30),
        ),
        max_ripetuti=data.get("max_ripetuti", 0),
        min_caratteri=data.get("min_caratteri", 0),
        link_nel_tempo=RateFilterConfig(
            enabled=link_t.get("enabled", False),
            max_count=link_t.get("max_count", 5),
            window_seconds=link_t.get("window_seconds", 30),
        ),
        menzioni_nel_tempo=RateFilterConfig(
            enabled=menz_t.get("enabled", False),
            max_count=menz_t.get("max_count", 10),
            window_seconds=menz_t.get("window_seconds", 30),
        ),
        controlla_embed=data.get("controlla_embed", False),
        controlla_inoltrati=data.get("controlla_inoltrati", False),
        estensioni_vietate=tuple(data.get("estensioni_vietate", [])),
        # Acceso di base; chi aveva già scritto un suo elenco di estensioni tiene la sua scelta.
        file_pericolosi=bool(data.get("file_pericolosi", not data.get("estensioni_vietate"))),
        canali_solo_media=tuple(data.get("canali_solo_media", [])),
        canali_senza_allegati=tuple(data.get("canali_senza_allegati", [])),
        calore=calore_da_json(data.get("calore")),
    )

    return AutomodAdvancedSettings(
        guild_id=guild_id,
        config=config,
        exempt_channel_ids=tuple(data.get("exempt_channel_ids", [])),
        exempt_role_ids=tuple(data.get("exempt_role_ids", [])),
        actions={k: tuple(v) for k, v in data.get("actions", {}).items()},
        mute_duration_seconds=data.get("mute_duration_seconds", DEFAULT_MUTE_DURATION_SECONDS),
        log_channel_id=data.get("log_channel_id"),
    )


async def run_migrations(pool: asyncpg.Pool) -> None:
    await pool.execute(
        """
        CREATE TABLE IF NOT EXISTS automod_advanced_config (
            guild_id   BIGINT PRIMARY KEY,
            settings   JSONB NOT NULL DEFAULT '{}'::jsonb,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
        );

        -- Log persistente delle azioni AutoMod avanzate (SPEC.md
        -- §6.14) — distinto dal log dei comandi di moderazione
        -- (moderation_cases): qui ogni riga è un evento AUTOMATICO,
        -- non un'azione decisa da un moderatore umano.
        CREATE TABLE IF NOT EXISTS automod_action_log (
            id          SERIAL PRIMARY KEY,
            guild_id    BIGINT NOT NULL,
            user_id     BIGINT NOT NULL,
            channel_id  BIGINT NOT NULL,
            violation   TEXT NOT NULL,
            actions_taken JSONB NOT NULL DEFAULT '[]'::jsonb,
            content_excerpt TEXT,
            created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
        );

        CREATE INDEX IF NOT EXISTS idx_automod_action_log_guild
            ON automod_action_log (guild_id, created_at DESC);
        """
    )


class AutomodAdvancedRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    async def get_settings(self, guild_id: int) -> AutomodAdvancedSettings:
        row = await self._pool.fetchrow(
            "SELECT settings FROM automod_advanced_config WHERE guild_id = $1", guild_id
        )
        if row is None:
            return _default_settings(guild_id)
        return _from_json(guild_id, row["settings"])

    async def save_settings(self, settings: AutomodAdvancedSettings) -> None:
        await self._pool.execute(
            """
            INSERT INTO automod_advanced_config (guild_id, settings)
            VALUES ($1, $2::jsonb)
            ON CONFLICT (guild_id) DO UPDATE
                SET settings = EXCLUDED.settings, updated_at = now()
            """,
            settings.guild_id,
            _to_json(settings),
        )

    async def log_action(
        self,
        guild_id: int,
        user_id: int,
        channel_id: int,
        violation: str,
        actions_taken: tuple[str, ...],
        content_excerpt: str | None,
        regola_id: int | None = None,
        contatore: str | None = None,
    ) -> None:
        await self._pool.execute(
            """
            INSERT INTO automod_action_log
                (guild_id, user_id, channel_id, violation, actions_taken, content_excerpt, regola_id, contatore)
            VALUES ($1, $2, $3, $4, $5::jsonb, $6, $7, $8)
            """,
            guild_id,
            user_id,
            channel_id,
            violation,
            json.dumps(list(actions_taken)),
            content_excerpt,
            regola_id,
            contatore,
        )

    async def consuma_se_raggiunta(self, guild_id: int, user_id: int, nome: str, soglie: list[tuple[int, datetime]]) -> int | None:
        """
        AMD-059: la prima di `soglie` (quante violazioni, da quando) raggiunta dall'utente nel contatore `nome`; le violazioni
        contate si consumano. Conto e consumo sono un passo solo per utente: messaggi insieme non fanno scattare due volte.
        Torna la posizione in `soglie`, o None (usa l'indice della 0502).
        """
        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended($1::text, 0))", f"automod_contatore:{guild_id}:{user_id}:{nome}")
            for posto, (violazioni, dal) in enumerate(soglie):
                conta = await conn.fetchval(
                    "SELECT count(*) FROM automod_action_log WHERE guild_id = $1 AND user_id = $2 AND contatore = $3 "
                    "AND created_at >= $4", guild_id, user_id, nome, dal)
                if conta >= violazioni:
                    await self.svuota_contatore_utente(guild_id, user_id, nome, conn)
                    return posto
        return None

    async def svuota_contatore_utente(self, guild_id: int, user_id: int, nome: str, conn=None) -> int:
        """Dopo una soglia scattata le violazioni contate si consumano: il registro resta, il contatore riparte."""
        esito = await (conn or self._pool).execute(
            "UPDATE automod_action_log SET contatore = NULL WHERE guild_id = $1 AND user_id = $2 AND contatore = $3",
            guild_id, user_id, nome)
        return int(esito.split()[-1])

    async def conta_da_azzerare(self, guild_id: int, nome: str, dal: datetime | None, user_id: int | None) -> int:
        return await self._pool.fetchval(
            "SELECT count(*) FROM automod_action_log WHERE guild_id = $1 AND contatore = $2 "
            "AND ($3::timestamptz IS NULL OR created_at >= $3) AND ($4::bigint IS NULL OR user_id = $4)",
            guild_id, nome, dal, user_id)

    async def azzera_a_lotti(
        self, guild_id: int, nome: str, dal: datetime | None, user_id: int | None, lotto: int = 5000
    ) -> int:
        """AMD-066: azzera il contatore a lotti (mai un UPDATE enorme in una volta). Restituisce le righe toccate."""
        totale = 0
        while True:
            esito = await self._pool.execute(
                "UPDATE automod_action_log SET contatore = NULL WHERE id IN ("
                "SELECT id FROM automod_action_log WHERE guild_id = $1 AND contatore = $2 "
                "AND ($3::timestamptz IS NULL OR created_at >= $3) AND ($4::bigint IS NULL OR user_id = $4) LIMIT $5)",
                guild_id, nome, dal, user_id, lotto)
            fatte = int(esito.split()[-1])
            totale += fatte
            if fatte < lotto:
                return totale

    async def riepilogo_violazioni(self, guild_id: int, dal: datetime, limite: int, offset: int) -> tuple[list[dict], int]:
        """AMD-063: per ogni tipo di violazione quante volte e a quante persone, dalla più frequente."""
        righe = await self._pool.fetch(
            "SELECT violation, count(*) AS totale, count(DISTINCT user_id) AS utenti FROM automod_action_log "
            "WHERE guild_id = $1 AND created_at >= $2 GROUP BY violation ORDER BY totale DESC, violation LIMIT $3 OFFSET $4",
            guild_id, dal, limite, offset)
        gruppi = await self._pool.fetchval(
            "SELECT count(DISTINCT violation) FROM automod_action_log WHERE guild_id = $1 AND created_at >= $2",
            guild_id, dal)
        return [dict(r) for r in righe], gruppi

    async def recenti_pagina(self, guild_id: int, limite: int, offset: int) -> tuple[list[dict], int]:
        """AMD-064: le ultime violazioni del server, a pagine."""
        righe = await self._pool.fetch(
            "SELECT user_id, channel_id, violation, actions_taken, created_at FROM automod_action_log "
            "WHERE guild_id = $1 ORDER BY created_at DESC, id DESC LIMIT $2 OFFSET $3", guild_id, limite, offset)
        totale = await self._pool.fetchval("SELECT count(*) FROM automod_action_log WHERE guild_id = $1", guild_id)
        return [{**dict(r), "actions_taken": tuple(json.loads(r["actions_taken"]))} for r in righe], totale

    async def get_user_actions(
        self, guild_id: int, user_id: int, limit: int, offset: int = 0
    ) -> tuple[list[dict], int]:
        """AMD-062: le violazioni di un utente, dalla più recente, con il totale."""
        rows = await self._pool.fetch(
            """
            SELECT id, channel_id, violation, actions_taken, created_at
            FROM automod_action_log
            WHERE guild_id = $1 AND user_id = $2
            ORDER BY created_at DESC, id DESC
            LIMIT $3 OFFSET $4
            """,
            guild_id,
            user_id,
            limit,
            offset,
        )
        totale = await self._pool.fetchval(
            "SELECT count(*) FROM automod_action_log WHERE guild_id = $1 AND user_id = $2",
            guild_id,
            user_id,
        )
        return [
            {
                "id": r["id"],
                "channel_id": r["channel_id"],
                "violation": r["violation"],
                "actions_taken": tuple(json.loads(r["actions_taken"])),
                "created_at": r["created_at"],
            }
            for r in rows
        ], totale

    async def delete_action(self, guild_id: int, action_id: int) -> bool:
        """AMD-065: toglie una riga del registro, solo di questo server. True se c'era."""
        risultato = await self._pool.execute(
            "DELETE FROM automod_action_log WHERE guild_id = $1 AND id = $2", guild_id, action_id
        )
        return risultato.endswith(" 1")

    async def get_recent_actions(self, guild_id: int, limit: int = 20) -> list[dict]:
        """Serve a mostrare l'ultimo storico senza uscire da Discord."""
        rows = await self._pool.fetch(
            """
            SELECT user_id, channel_id, violation, actions_taken, content_excerpt, created_at
            FROM automod_action_log
            WHERE guild_id = $1
            ORDER BY created_at DESC
            LIMIT $2
            """,
            guild_id,
            limit,
        )
        return [
            {
                "user_id": r["user_id"],
                "channel_id": r["channel_id"],
                "violation": r["violation"],
                "actions_taken": tuple(json.loads(r["actions_taken"])),
                "content_excerpt": r["content_excerpt"],
                "created_at": r["created_at"],
            }
            for r in rows
        ]


def _get_pool():
    from core.database import db
    return db.pool


automod_advanced_repo = AutomodAdvancedRepository(pool_provider=_get_pool)
