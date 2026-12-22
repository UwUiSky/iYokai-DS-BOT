"""
core/repositories/moderation_repo.py
=======================================
Tutto l'accesso al database per il modulo di moderazione passa da
qui — coerente con la regola generale (vedi core/base/database.py): nessun
cog scrive SQL direttamente.

Case system: come funziona la numerazione
--------------------------------------------
Ogni azione di moderazione (warn, kick, ban...) diventa un "caso",
numerato PROGRESSIVAMENTE PER SERVER (il caso #1 del server A non ha
nulla a che fare con il caso #1 del server B — ogni server riparte
da 1). Per farlo in modo sicuro con scritture concorrenti (due
moderatori che bannano due persone nello stesso istante) serve una
tabella contatore con incremento ATOMICO dentro una transazione,
altrimenti due richieste simultanee potrebbero ricevere lo stesso
numero di caso.
Dopo ogni caso aperto o revocato il registro avvisa la vista su forum
(`core/log/log_forum_service.py`, §8.17).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import asyncpg

from core import caso_eventi, log_forum_service
from core.moderation_casi_logic import caso_puo_scadere



@dataclass(frozen=True)
class ModerationCase:
    case_number: int
    guild_id: int
    user_id: int
    moderator_id: int
    action_type: str
    reason: str | None
    duration_seconds: int | None
    active: bool
    created_at: datetime
    revoked_at: datetime | None
    revoked_by: int | None


@dataclass(frozen=True)
class ModerationNote:
    id: int
    guild_id: int
    user_id: int
    moderator_id: int
    note: str
    created_at: datetime


async def run_migrations(pool: asyncpg.Pool) -> None:
    """Chiamato da core/base/database.py in sequenza con le altre migration."""
    await pool.execute(
        """
        -- Contatore per-server dei numeri di caso. Una riga per
        -- guild, incrementata atomicamente ad ogni nuovo caso.
        CREATE TABLE IF NOT EXISTS moderation_case_counters (
            guild_id    BIGINT PRIMARY KEY,
            next_number INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS moderation_cases (
            id               SERIAL PRIMARY KEY,
            guild_id         BIGINT NOT NULL,
            case_number      INTEGER NOT NULL,
            user_id          BIGINT NOT NULL,
            moderator_id     BIGINT NOT NULL,
            action_type      TEXT NOT NULL,   -- 'warn','kick','ban','tempban','timeout'...
            reason           TEXT,
            duration_seconds INTEGER,         -- NULL = azione permanente
            active           BOOLEAN NOT NULL DEFAULT TRUE,
            created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
            revoked_at       TIMESTAMPTZ,
            revoked_by       BIGINT,
            UNIQUE (guild_id, case_number)
        );

        -- La query più frequente è "storico di un utente in un
        -- server": questo indice la serve direttamente.
        CREATE INDEX IF NOT EXISTS idx_moderation_cases_guild_user
            ON moderation_cases (guild_id, user_id);

        -- SEC-12: trovare i casi ATTIVI di un utente su TUTTI i
        -- server (es. "in quale server ha un ban attivo dello
        -- spam-trap chi mi ha appena scritto in DM") deve essere UNA
        -- query, non un giro su ogni server con cui il bot condivide
        -- una guild — con migliaia di server sarebbe una query per
        -- ogni singolo DM ricevuto.
        CREATE INDEX IF NOT EXISTS idx_moderation_cases_user_type_active
            ON moderation_cases (user_id, action_type)
            WHERE active = TRUE;

        CREATE TABLE IF NOT EXISTS moderation_notes (
            id           SERIAL PRIMARY KEY,
            guild_id     BIGINT NOT NULL,
            user_id      BIGINT NOT NULL,
            moderator_id BIGINT NOT NULL,
            note         TEXT NOT NULL,
            created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
        );

        CREATE INDEX IF NOT EXISTS idx_moderation_notes_guild_user
            ON moderation_notes (guild_id, user_id);
        """
    )


class ModerationRepository:
    """
    Un'istanza per pool (di solito una sola, condivisa — vedi
    `moderation_repo` in fondo al file). Non tiene stato proprio:
    ogni metodo apre/usa il pool passato al costruttore.
    """

    def __init__(self, pool_provider) -> None:
        """
        `pool_provider` è una funzione che restituisce il pool
        attuale (es. `lambda: db.pool`), non il pool direttamente:
        così se il pool viene riaperto (raro, ma capita nei test),
        il repository segue sempre quello corrente invece di
        restare agganciato a uno vecchio e chiuso.
        """
        self._pool_provider = pool_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    async def create_case(
        self,
        guild_id: int,
        user_id: int,
        moderator_id: int,
        action_type: str,
        reason: str | None = None,
        duration_seconds: int | None = None,
        origine: str = "manuale",
        conta_antinuke: bool = True,
    ) -> int:
        """
        Crea un nuovo caso, con numerazione atomica. Restituisce il
        case_number assegnato. `origine`: manuale (base), automod, esterno: chi
        crea un caso AutoMod lo dice. I casi AutoMod scadono dopo i giorni
        scelti dal server (0 = mai, MOD-048).

        Un caso `manuale` è un'azione fatta tramite il bot e conta per l'anti-nuke sul moderatore (B6):
        `conta_antinuke=False` per i casi solo registrati e per le azioni di massa, che hanno il loro tetto.
        """
        scade_il = None
        if origine == "automod" and caso_puo_scadere(action_type):
            from core import moderation_opzioni  # chiave e tetto da un solo punto (D16)

            giorni = await self._pool.fetchval(
                "SELECT settings ->> $2 FROM guild_config WHERE guild_id = $1",
                guild_id, moderation_opzioni.SETTING_SCADENZA_AUTOMOD,
            )
            giorni = moderation_opzioni.giorni_scadenza_validi(giorni)
            if giorni:
                scade_il = datetime.now(timezone.utc) + timedelta(days=giorni)
        async with self._pool.acquire() as conn:
            async with conn.transaction():
                # UPSERT del contatore + incremento atomico in una
                # sola query: evita la race condition di un
                # SELECT-poi-UPDATE separato, dove due richieste
                # concorrenti potrebbero leggere lo stesso valore
                # prima che l'una o l'altra scriva l'incremento.
                case_number = await conn.fetchval(
                    """
                    INSERT INTO moderation_case_counters (guild_id, next_number)
                    VALUES ($1, 2)
                    ON CONFLICT (guild_id) DO UPDATE
                        SET next_number = moderation_case_counters.next_number + 1
                    RETURNING next_number - 1
                    """,
                    guild_id,
                )

                await conn.execute(
                    """
                    INSERT INTO moderation_cases
                        (guild_id, case_number, user_id, moderator_id,
                         action_type, reason, duration_seconds, origine, expires_at)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                    """,
                    guild_id,
                    case_number,
                    user_id,
                    moderator_id,
                    action_type,
                    reason,
                    duration_seconds,
                    origine,
                    scade_il,
                )

        # 8.17: la vista su forum, un post per caso (spenta se il server non l'ha scelta).
        await log_forum_service.notifica_caso(
            guild_id, case_number, action_type, user_id=user_id, moderator_id=moderator_id, motivo=reason
        )
        if conta_antinuke and origine == "manuale":
            caso_eventi.notifica_azione(guild_id, user_id, moderator_id, action_type)
        # AMD-075: chi si è registrato (regole AutoMod sul «caso») lo viene a sapere da qui, un solo punto.
        caso_eventi.notifica(guild_id, case_number, user_id, moderator_id, action_type, origine, reason)  # in un compito a parte
        return case_number

    async def get_case(self, guild_id: int, case_number: int) -> ModerationCase | None:
        row = await self._pool.fetchrow(
            """
            SELECT case_number, guild_id, user_id, moderator_id, action_type,
                   reason, duration_seconds, active, created_at,
                   revoked_at, revoked_by
            FROM moderation_cases
            WHERE guild_id = $1 AND case_number = $2
            """,
            guild_id,
            case_number,
        )
        return _row_to_case(row) if row else None

    async def list_cases_for_user(
        self, guild_id: int, user_id: int, limit: int = 10, action_type: str | None = None
    ) -> list[ModerationCase]:
        rows = await self._pool.fetch(
            """
            SELECT case_number, guild_id, user_id, moderator_id, action_type,
                   reason, duration_seconds, active, created_at,
                   revoked_at, revoked_by
            FROM moderation_cases
            WHERE guild_id = $1 AND user_id = $2
              AND ($4::text IS NULL OR action_type = $4)
            ORDER BY case_number DESC
            LIMIT $3
            """,
            guild_id,
            user_id,
            limit,
            action_type,
        )
        return [_row_to_case(row) for row in rows]

    async def count_cases_by_type(self, guild_id: int, user_id: int) -> dict[str, tuple[int, int]]:
        """Per ogni tipo di caso di un utente: (attivi, totali). I casi nascosti non contano (MOD-106)."""
        rows = await self._pool.fetch(
            "SELECT action_type, count(*) FILTER (WHERE active) AS attivi, count(*) AS totali "
            "FROM moderation_cases WHERE guild_id = $1 AND user_id = $2 AND NOT hidden GROUP BY action_type",
            guild_id, user_id,
        )
        return {r["action_type"]: (r["attivi"], r["totali"]) for r in rows}

    async def list_visible_cases_for_user(self, guild_id: int, user_id: int, limit: int = 10) -> list[ModerationCase]:
        """I casi di un utente che può vedere lui stesso (MOD-114): mai i nascosti. Dal più recente."""
        rows = await self._pool.fetch(
            """
            SELECT case_number, guild_id, user_id, moderator_id, action_type,
                   reason, duration_seconds, active, created_at, revoked_at, revoked_by
            FROM moderation_cases
            WHERE guild_id = $1 AND user_id = $2 AND NOT hidden
            ORDER BY case_number DESC LIMIT $3
            """,
            guild_id, user_id, limit,
        )
        return [_row_to_case(row) for row in rows]

    async def count_notes_for_user(self, guild_id: int, user_id: int) -> int:
        return await self._pool.fetchval("SELECT count(*) FROM moderation_notes WHERE guild_id = $1 AND user_id = $2", guild_id, user_id)

    async def count_active_cases(self, guild_id: int, user_id: int, action_type: str) -> int:
        """Quanti casi attivi di un tipo ha un utente (es. i warn non tolti)."""
        return await self._pool.fetchval(
            "SELECT count(*) FROM moderation_cases "
            "WHERE guild_id = $1 AND user_id = $2 AND action_type = $3 AND active = TRUE AND NOT hidden",
            guild_id, user_id, action_type,
        )

    async def list_cases_by_moderator(
        self, guild_id: int, moderator_id: int, limit: int = 25, action_type: str | None = None
    ) -> list[ModerationCase]:
        """Casi fatti da un moderatore, dal più recente (MOD-041)."""
        rows = await self._pool.fetch(
            """
            SELECT case_number, guild_id, user_id, moderator_id, action_type,
                   reason, duration_seconds, active, created_at,
                   revoked_at, revoked_by
            FROM moderation_cases
            WHERE guild_id = $1 AND moderator_id = $2
              AND ($4::text IS NULL OR action_type = $4)
            ORDER BY case_number DESC
            LIMIT $3
            """,
            guild_id, moderator_id, limit, action_type,
        )
        return [_row_to_case(row) for row in rows]

    async def statistiche_moderatore(self, guild_id: int, moderator_id: int) -> dict:
        """MOD-040: i casi di un moderatore per tipo e negli ultimi 7, 30 e 90 giorni (i nascosti non contano)."""
        per_tipo = await self._pool.fetch(
            "SELECT action_type, COUNT(*) AS n FROM moderation_cases WHERE guild_id = $1 AND moderator_id = $2 "
            "AND NOT hidden GROUP BY action_type ORDER BY n DESC, action_type",
            guild_id, moderator_id,
        )
        periodi = await self._pool.fetchrow(
            "SELECT COUNT(*) FILTER (WHERE created_at > now() - INTERVAL '7 days') AS g7, "
            "COUNT(*) FILTER (WHERE created_at > now() - INTERVAL '30 days') AS g30, "
            "COUNT(*) FILTER (WHERE created_at > now() - INTERVAL '90 days') AS g90 "
            "FROM moderation_cases WHERE guild_id = $1 AND moderator_id = $2 AND NOT hidden",
            guild_id, moderator_id,
        )
        return {
            "per_tipo": {r["action_type"]: r["n"] for r in per_tipo},
            "periodi": {7: periodi["g7"], 30: periodi["g30"], 90: periodi["g90"]},
        }

    async def moderator_ranking(self, guild_id: int, limit: int = 10) -> list[tuple[int, int]]:
        """(moderatore, numero di azioni), dal più attivo (MOD-039)."""
        rows = await self._pool.fetch(
            """
            SELECT moderator_id, COUNT(*) AS n
            FROM moderation_cases
            WHERE guild_id = $1 AND NOT hidden
            GROUP BY moderator_id
            ORDER BY n DESC, moderator_id
            LIMIT $2
            """,
            guild_id, limit,
        )
        return [(r["moderator_id"], r["n"]) for r in rows]

    async def warn_ranking(self, guild_id: int, limit: int = 10) -> list[tuple[int, int]]:
        """(utente, warn attivi), dal più avvisato (MOD-031)."""
        rows = await self._pool.fetch(
            """
            SELECT user_id, COUNT(*) AS n
            FROM moderation_cases
            WHERE guild_id = $1 AND action_type = 'warn' AND active = TRUE AND NOT hidden
            GROUP BY user_id
            ORDER BY n DESC, user_id
            LIMIT $2
            """,
            guild_id, limit,
        )
        return [(r["user_id"], r["n"]) for r in rows]

    async def update_case_reason(self, guild_id: int, case_number: int, reason: str) -> bool:
        """Cambia il motivo di un caso (MOD-037). False se il caso non esiste."""
        result = await self._pool.execute(
            "UPDATE moderation_cases SET reason = $3 WHERE guild_id = $1 AND case_number = $2",
            guild_id, case_number, reason,
        )
        return result.endswith(" 1")

    async def delete_case(self, guild_id: int, case_number: int) -> bool:
        """Elimina un caso (MOD-044). La numerazione non si riusa."""
        result = await self._pool.execute(
            """
            WITH prove AS (DELETE FROM moderation_prove WHERE guild_id = $1 AND case_number = $2),
                 registro AS (DELETE FROM moderation_chat_log WHERE guild_id = $1 AND case_number = $2),
                 archivio AS (DELETE FROM moderation_archivio_utente WHERE guild_id = $1 AND case_number = $2)
            DELETE FROM moderation_cases WHERE guild_id = $1 AND case_number = $2
            """,
            guild_id, case_number,
        )
        return result.endswith(" 1")

    async def update_case_duration(self, guild_id: int, case_number: int, secondi: int) -> bool:
        """Cambia la durata scritta nel caso (MOD-012)."""
        result = await self._pool.execute(
            "UPDATE moderation_cases SET duration_seconds = $3 WHERE guild_id = $1 AND case_number = $2",
            guild_id, case_number, secondi,
        )
        return result.endswith(" 1")

    async def set_case_hidden(self, guild_id: int, case_number: int, nascosto: bool) -> bool:
        """Nasconde o riattiva un caso: non conta più in classifiche, avvisi e rischio (MOD-045)."""
        result = await self._pool.execute(
            "UPDATE moderation_cases SET hidden = $3 WHERE guild_id = $1 AND case_number = $2",
            guild_id, case_number, nascosto,
        )
        return result.endswith(" 1")

    async def count_active_warns(self, guild_id: int) -> int:
        return await self._pool.fetchval(
            "SELECT count(*) FROM moderation_cases "
            "WHERE guild_id = $1 AND action_type = 'warn' AND active AND NOT hidden",
            guild_id,
        )

    async def list_active_warns(self, guild_id: int, limit: int, offset: int = 0) -> list[ModerationCase]:
        """Warn attivi di tutto il server, dal più recente (MOD-027)."""
        rows = await self._pool.fetch(
            """
            SELECT case_number, guild_id, user_id, moderator_id, action_type,
                   reason, duration_seconds, active, created_at, revoked_at, revoked_by
            FROM moderation_cases
            WHERE guild_id = $1 AND action_type = 'warn' AND active AND NOT hidden
            ORDER BY case_number DESC LIMIT $2 OFFSET $3
            """,
            guild_id, limit, offset,
        )
        return [_row_to_case(row) for row in rows]

    async def revoke_all_warns(self, guild_id: int, revoked_by: int) -> int:
        """
        Toglie in una query i warn attivi del server (MOD-030). Ritorna quanti. I nascosti
        restano: non sono nel numero che lo staff conferma (count_active_warns).
        """
        result = await self._pool.execute(
            """
            UPDATE moderation_cases SET active = FALSE, revoked_at = now(), revoked_by = $2
            WHERE guild_id = $1 AND action_type = 'warn' AND active AND NOT hidden
            """,
            guild_id, revoked_by,
        )
        return int(result.split()[-1])

    async def expire_due_cases(self) -> int:
        """Chiude i casi con la scadenza passata (AutoMod, MOD-048). Ritorna quanti."""
        result = await self._pool.execute(
            """
            UPDATE moderation_cases SET active = FALSE, revoked_at = now()
            WHERE active AND expires_at IS NOT NULL AND expires_at <= now()
            """
        )
        return int(result.split()[-1])

    async def list_all_cases_for_user(self, guild_id: int, user_id: int, limit: int = 5000) -> list[ModerationCase]:
        """Tutti i casi di un utente, dal più vecchio, per l'esportazione (MOD-043)."""
        rows = await self._pool.fetch(
            """
            SELECT case_number, guild_id, user_id, moderator_id, action_type,
                   reason, duration_seconds, active, created_at, revoked_at, revoked_by
            FROM moderation_cases WHERE guild_id = $1 AND user_id = $2
            ORDER BY case_number LIMIT $3
            """,
            guild_id, user_id, limit,
        )
        return [_row_to_case(row) for row in rows]

    async def get_latest_active_case(
        self, guild_id: int, user_id: int, action_type: str
    ) -> ModerationCase | None:
        """
        Trova l'ultimo caso ATTIVO di un certo tipo per un utente.
        Usato ad esempio da /mod-ban unban per sapere quale caso "ban" (o
        "tempban") revocare quando qualcuno viene sbannato.
        """
        row = await self._pool.fetchrow(
            """
            SELECT case_number, guild_id, user_id, moderator_id, action_type,
                   reason, duration_seconds, active, created_at,
                   revoked_at, revoked_by
            FROM moderation_cases
            WHERE guild_id = $1 AND user_id = $2 AND action_type = $3
              AND active = TRUE
            ORDER BY case_number DESC
            LIMIT 1
            """,
            guild_id,
            user_id,
            action_type,
        )
        return _row_to_case(row) if row else None

    async def get_active_cases_for_user_across_guilds(
        self, user_id: int, action_type: str
    ) -> list[ModerationCase]:
        """
        Come get_latest_active_case, ma su TUTTI i server insieme in
        UNA query (indice idx_moderation_cases_user_type_active) — a
        differenza di quello, qui non serve sapere già in quale
        server cercare. Usato dallo spam-trap per capire, da un
        singolo DM, in quale server (o server) chi scrive ha un ban
        attivo dello spam-trap (SEC-12): senza questo, la stessa
        domanda richiederebbe una query per ogni server con cui il
        bot condivide una guild.
        """
        rows = await self._pool.fetch(
            """
            SELECT case_number, guild_id, user_id, moderator_id, action_type,
                   reason, duration_seconds, active, created_at,
                   revoked_at, revoked_by
            FROM moderation_cases
            WHERE user_id = $1 AND action_type = $2 AND active = TRUE
            ORDER BY case_number DESC
            """,
            user_id,
            action_type,
        )
        return [_row_to_case(row) for row in rows]

    async def revoke_case(
        self, guild_id: int, case_number: int, revoked_by: int
    ) -> bool:
        """
        Marca un caso come non più attivo (es. un ban è stato
        revocato con /mod-ban unban). Restituisce True se una riga è stata
        effettivamente aggiornata, False se il caso non esisteva o
        era già inattivo — così il chiamante distingue "fatto" da
        "non c'era nulla da fare".
        """
        riga = await self._pool.fetchrow(
            """
            UPDATE moderation_cases
            SET active = FALSE, revoked_at = now(), revoked_by = $3
            WHERE guild_id = $1 AND case_number = $2 AND active = TRUE
            RETURNING user_id, moderator_id, action_type
            """,
            guild_id,
            case_number,
            revoked_by,
        )
        if riga is None:
            return False
        await log_forum_service.notifica_caso(
            guild_id, case_number, riga["action_type"], user_id=riga["user_id"],
            moderator_id=riga["moderator_id"], revocato_da=revoked_by,
        )
        return True

    async def revoke_active_cases_for_user(
        self, guild_id: int, user_id: int, action_type: str, revoked_by: int
    ) -> int:
        """
        Revoca TUTTI i casi attivi di un certo tipo per un utente in
        un server e restituisce quanti ne ha revocati. Serve quando
        un utente può avere più casi attivi dello stesso tipo (es.
        bannato due volte dallo spam-trap, BUG-24).
        """
        result = await self._pool.execute(
            """
            UPDATE moderation_cases
            SET active = FALSE, revoked_at = now(), revoked_by = $4
            WHERE guild_id = $1 AND user_id = $2 AND action_type = $3
              AND active = TRUE
            """,
            guild_id,
            user_id,
            action_type,
            revoked_by,
        )
        # asyncpg restituisce una stringa tipo "UPDATE 2".
        return int(result.split()[-1])

    async def add_note(
        self, guild_id: int, user_id: int, moderator_id: int, note: str
    ) -> int:
        row = await self._pool.fetchrow(
            """
            INSERT INTO moderation_notes (guild_id, user_id, moderator_id, note)
            VALUES ($1, $2, $3, $4)
            RETURNING id
            """,
            guild_id,
            user_id,
            moderator_id,
            note,
        )
        return row["id"]

    async def add_nota_unica_del_giorno(self, guild_id: int, user_id: int, moderator_id: int, note: str) -> int | None:
        """Come `add_note`, ma None se la stessa nota (stesso testo, stesso bot) c'è già da meno di un giorno (avvisi, D190)."""
        row = await self._pool.fetchrow(
            """
            INSERT INTO moderation_notes (guild_id, user_id, moderator_id, note)
            SELECT $1, $2, $3, $4
            WHERE NOT EXISTS (
                SELECT 1 FROM moderation_notes WHERE guild_id = $1 AND user_id = $2 AND moderator_id = $3 AND note = $4
                  AND created_at > now() - interval '1 day')
            RETURNING id
            """,
            guild_id, user_id, moderator_id, note,
        )
        return row["id"] if row else None

    async def conta_prove(self, guild_id: int, *, case_number: int | None = None, nota_id: int | None = None) -> int:
        """MOD-038: quante prove ha gia' il caso o la nota."""
        return await self._pool.fetchval(
            """
            SELECT count(*) FROM moderation_prove
            WHERE guild_id = $1 AND case_number IS NOT DISTINCT FROM $2 AND nota_id IS NOT DISTINCT FROM $3
            """,
            guild_id, case_number, nota_id,
        )

    async def add_prova(
        self, guild_id: int, user_id: int, autore_id: int, *, case_number: int | None, nota_id: int | None,
        nome_file: str, tipo: str, sha256: str, dati: bytes,
    ) -> int:
        row = await self._pool.fetchrow(
            """
            INSERT INTO moderation_prove
                (guild_id, user_id, autore_id, case_number, nota_id, nome_file, tipo, sha256, dimensione, dati)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            RETURNING id
            """,
            guild_id, user_id, autore_id, case_number, nota_id, nome_file, tipo, sha256, len(dati), dati,
        )
        return row["id"]

    async def list_prove(self, guild_id: int, *, case_number: int | None = None, nota_id: int | None = None) -> list:
        """Le prove di un caso o di una nota, senza i byte (solo nome, tipo, dimensione)."""
        return await self._pool.fetch(
            """
            SELECT id, nome_file, tipo, dimensione, created_at FROM moderation_prove
            WHERE guild_id = $1 AND case_number IS NOT DISTINCT FROM $2 AND nota_id IS NOT DISTINCT FROM $3
            ORDER BY id
            """,
            guild_id, case_number, nota_id,
        )

    async def get_immagini_prova(self, guild_id: int, case_number: int, limite: int = 3) -> list:
        """Le copie ricodificate delle immagini di un caso (per mostrarle allo staff)."""
        return await self._pool.fetch(
            """
            SELECT id, nome_file, dati FROM moderation_prove
            WHERE guild_id = $1 AND case_number = $2 AND tipo = 'immagine' ORDER BY id LIMIT $3
            """,
            guild_id, case_number, limite,
        )

    async def list_notes_for_user(
        self, guild_id: int, user_id: int, limit: int = 20
    ) -> list[ModerationNote]:
        rows = await self._pool.fetch(
            """
            SELECT id, guild_id, user_id, moderator_id, note, created_at
            FROM moderation_notes
            WHERE guild_id = $1 AND user_id = $2
            ORDER BY created_at DESC, id DESC
            LIMIT $3
            """,
            guild_id,
            user_id,
            limit,
        )
        return [
            ModerationNote(
                id=r["id"],
                guild_id=r["guild_id"],
                user_id=r["user_id"],
                moderator_id=r["moderator_id"],
                note=r["note"],
                created_at=r["created_at"],
            )
            for r in rows
        ]

    async def delete_note(self, guild_id: int, note_id: int) -> bool:
        """Toglie una nota (MOD-054). Solo se è di questo server."""
        result = await self._pool.execute(  # le prove di una nota non restano senza la nota (MOD-038)
            """
            WITH prove AS (DELETE FROM moderation_prove WHERE guild_id = $1 AND nota_id = $2)
            DELETE FROM moderation_notes WHERE guild_id = $1 AND id = $2
            """,
            guild_id, note_id,
        )
        return result.endswith(" 1")

    async def update_note(self, guild_id: int, note_id: int, testo: str) -> bool:
        """Cambia il testo di una nota (MOD-055)."""
        result = await self._pool.execute(
            "UPDATE moderation_notes SET note = $3 WHERE guild_id = $1 AND id = $2",
            guild_id, note_id, testo,
        )
        return result.endswith(" 1")

    async def delete_notes_for_user(self, guild_id: int, user_id: int) -> int:
        """Cancella tutte le note di un membro (MOD-056); quante."""
        result = await self._pool.execute(
            """
            WITH prove AS (
                DELETE FROM moderation_prove WHERE guild_id = $1 AND nota_id IN
                    (SELECT id FROM moderation_notes WHERE guild_id = $1 AND user_id = $2)
            )
            DELETE FROM moderation_notes WHERE guild_id = $1 AND user_id = $2
            """,
            guild_id, user_id,
        )
        return int(result.split()[-1])

    # ------------------------------------------------------------
    # Appelli contro i ban manuali (NF-30)
    # ------------------------------------------------------------
    async def create_appeal_if_allowed(
        self, guild_id: int, user_id: int, case_number: int | None, testo: str,
        attesa: timedelta,
    ) -> tuple[int | None, datetime | None]:
        """
        Crea l'appello solo se l'ultimo ha più di `attesa`: controllo e scrittura
        sotto lo stesso blocco (tre invii insieme valgono uno).
        Restituisce (id, None) se creato, (None, ora dell'ultimo) se bisogna attendere.
        """
        async with self._pool.acquire() as conn:
            async with conn.transaction():
                await conn.execute(
                    "SELECT pg_advisory_xact_lock($1, $2)", guild_id % 2**31, user_id % 2**31
                )
                ultimo = await conn.fetchval(
                    "SELECT MAX(creato_il) FROM ban_appelli WHERE guild_id = $1 AND user_id = $2",
                    guild_id, user_id,
                )
                if ultimo is not None and ultimo + attesa > datetime.now(timezone.utc):
                    return None, ultimo
                appello_id = await conn.fetchval(
                    """
                    INSERT INTO ban_appelli (guild_id, user_id, case_number, testo)
                    VALUES ($1, $2, $3, $4) RETURNING id
                    """,
                    guild_id, user_id, case_number, testo,
                )
                return appello_id, None

    async def segna_senza_appello(self, guild_id: int, case_number: int) -> None:
        """MOD-008: il caso non si può contestare (niente bottone, appello rifiutato)."""
        await self._pool.execute(
            "UPDATE moderation_cases SET senza_appello = TRUE WHERE guild_id = $1 AND case_number = $2",
            guild_id, case_number,
        )

    async def caso_senza_appello(self, guild_id: int, case_number: int) -> bool:
        return bool(
            await self._pool.fetchval(
                "SELECT senza_appello FROM moderation_cases WHERE guild_id = $1 AND case_number = $2",
                guild_id, case_number,
            )
        )

    async def close_open_appeals(self, guild_id: int, user_id: int, deciso_da: int) -> int:
        """Un unban chiude gli appelli ancora aperti dell'utente (come accettati)."""
        result = await self._pool.execute(
            """
            UPDATE ban_appelli SET stato = 'accettato', deciso_da = $3, deciso_il = now()
            WHERE guild_id = $1 AND user_id = $2 AND stato = 'aperto'
            """,
            guild_id, user_id, deciso_da,
        )
        return int(result.split()[-1])

    async def delete_appeal(self, appeal_id: int) -> None:
        """Toglie un appello che non è arrivato allo staff (non deve bloccare le 24 ore)."""
        await self._pool.execute("DELETE FROM ban_appelli WHERE id = $1", appeal_id)

    async def get_appeal(self, appeal_id: int) -> dict | None:
        row = await self._pool.fetchrow("SELECT * FROM ban_appelli WHERE id = $1", appeal_id)
        return dict(row) if row else None

    async def decide_appeal(self, appeal_id: int, stato: str, deciso_da: int) -> bool:
        """Chiude un appello ancora aperto; False se era già deciso (due click insieme)."""
        result = await self._pool.execute(
            """
            UPDATE ban_appelli SET stato = $2, deciso_da = $3, deciso_il = now()
            WHERE id = $1 AND stato = 'aperto'
            """,
            appeal_id, stato, deciso_da,
        )
        return result.endswith(" 1")

    async def list_appeals(self, guild_id: int, stato: str | None = None, limit: int = 15) -> list[dict]:
        rows = await self._pool.fetch(
            """
            SELECT * FROM ban_appelli
            WHERE guild_id = $1 AND ($2::text IS NULL OR stato = $2)
            ORDER BY creato_il DESC LIMIT $3
            """,
            guild_id, stato, limit,
        )
        return [dict(r) for r in rows]

    # ------------------------------------------------------------
    # Ban temporaneo con rientro / isolamento (issue #138)
    # ------------------------------------------------------------
    async def save_tempban_state(
        self,
        guild_id: int,
        user_id: int,
        modo: str,
        ruoli: list[int],
        finisce_il: datetime,
        invito_codice: str | None = None,
        case_number: int | None = None,
        oauth_rientro: bool = False,
    ) -> None:
        await self._pool.execute(
            """
            INSERT INTO tempban_stato
                (guild_id, user_id, modo, ruoli, invito_codice, case_number, finisce_il,
                 oauth_rientro)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
            ON CONFLICT (guild_id, user_id) DO UPDATE
                SET modo = $3, ruoli = $4, invito_codice = $5, case_number = $6,
                    finisce_il = $7, scaduto = FALSE, oauth_rientro = $8
            """,
            guild_id, user_id, modo, ruoli, invito_codice, case_number, finisce_il,
            oauth_rientro,
        )

    async def set_tempban_state_case(self, guild_id: int, user_id: int, case_number: int) -> None:
        await self._pool.execute(
            "UPDATE tempban_stato SET case_number = $3 WHERE guild_id = $1 AND user_id = $2",
            guild_id, user_id, case_number,
        )

    async def cancel_tempban_jobs(self, guild_id: int, user_id: int) -> int:
        """
        Cancella le scadenze automatiche ancora in attesa per l'utente: dopo un
        unban, un appello accettato o un nuovo tempban non devono più scattare.
        """
        result = await self._pool.execute(
            """
            DELETE FROM scheduled_actions
            WHERE guild_id = $1 AND user_id = $2
              AND action_type = 'moderation_tempban_expire' AND executed = FALSE
            """,
            guild_id, user_id,
        )
        return int(result.split()[-1])

    async def get_tempban_state(self, guild_id: int, user_id: int) -> dict | None:
        row = await self._pool.fetchrow(
            "SELECT * FROM tempban_stato WHERE guild_id = $1 AND user_id = $2",
            guild_id, user_id,
        )
        return dict(row) if row else None

    async def mark_tempban_state_expired(self, guild_id: int, user_id: int) -> None:
        """Il ban è finito: al rientro l'utente riprende i ruoli salvati."""
        await self._pool.execute(
            "UPDATE tempban_stato SET scaduto = TRUE WHERE guild_id = $1 AND user_id = $2",
            guild_id, user_id,
        )

    async def delete_tempban_state(self, guild_id: int, user_id: int) -> None:
        await self._pool.execute(
            "DELETE FROM tempban_stato WHERE guild_id = $1 AND user_id = $2",
            guild_id, user_id,
        )


    # ------------------------------------------------------------
    # Mute con ruolo: a tempo, hardmute, rientro (MOD-014, 015, 021)
    # ------------------------------------------------------------
    async def salva_quarantena(
        self, guild_id: int, user_id: int, ruoli: list[int], case_number: int | None, finisce_il, dato_da: int
    ) -> None:
        """MOD-016: i ruoli di prima e la fine; si scrive prima di toccare il membro."""
        await self._pool.execute(
            """
            INSERT INTO moderation_quarantena (guild_id, user_id, ruoli, case_number, finisce_il, dato_da)
            VALUES ($1, $2, $3, $4, $5, $6)
            ON CONFLICT (guild_id, user_id) DO UPDATE
                SET ruoli = $3, case_number = $4, finisce_il = $5, dato_da = $6
            """,
            guild_id, user_id, ruoli, case_number, finisce_il, dato_da,
        )

    async def get_quarantena(self, guild_id: int, user_id: int) -> dict | None:
        r = await self._pool.fetchrow(
            "SELECT ruoli, case_number, finisce_il FROM moderation_quarantena WHERE guild_id = $1 AND user_id = $2",
            guild_id, user_id,
        )
        return dict(r) if r else None

    async def elimina_quarantena(self, guild_id: int, user_id: int) -> None:
        await self._pool.execute(
            "DELETE FROM moderation_quarantena WHERE guild_id = $1 AND user_id = $2", guild_id, user_id
        )

    # ---- D127: shadowban
    async def prenota_shadowban(
        self, guild_id: int, user_id: int, ruoli: list[int], finisce_il, dato_da: int
    ) -> bool:
        """
        Scrive lo stato PRIMA di toccare il membro. True se questa chiamata ha preso il posto, False se la persona
        era già in shadowban (due comandi insieme: ne vince uno solo, la chiave unica decide).
        """
        riga = await self._pool.fetchrow(
            """
            INSERT INTO moderation_shadowban (guild_id, user_id, ruoli, finisce_il, dato_da)
            VALUES ($1, $2, $3, $4, $5)
            ON CONFLICT (guild_id, user_id) DO NOTHING
            RETURNING user_id
            """,
            guild_id, user_id, ruoli, finisce_il, dato_da,
        )
        return riga is not None

    async def collega_caso_shadowban(self, guild_id: int, user_id: int, case_number: int) -> None:
        await self._pool.execute(
            "UPDATE moderation_shadowban SET case_number = $3 WHERE guild_id = $1 AND user_id = $2",
            guild_id, user_id, case_number,
        )

    async def get_shadowban(self, guild_id: int, user_id: int) -> dict | None:
        r = await self._pool.fetchrow(
            "SELECT ruoli, case_number, finisce_il FROM moderation_shadowban WHERE guild_id = $1 AND user_id = $2",
            guild_id, user_id,
        )
        return dict(r) if r else None

    async def elimina_shadowban(self, guild_id: int, user_id: int) -> None:
        await self._pool.execute(
            "DELETE FROM moderation_shadowban WHERE guild_id = $1 AND user_id = $2", guild_id, user_id
        )

    async def get_shadowban_config(self, guild_id: int) -> dict:
        r = await self._pool.fetchrow(
            "SELECT ruolo_id, canale_testo_id, canale_vocale_id FROM moderation_shadowban_config WHERE guild_id = $1",
            guild_id,
        )
        return dict(r) if r else {"ruolo_id": None, "canale_testo_id": None, "canale_vocale_id": None}

    async def salva_shadowban_config(
        self, guild_id: int, ruolo_id: int | None, canale_testo_id: int | None, canale_vocale_id: int | None
    ) -> None:
        await self._pool.execute(
            """
            INSERT INTO moderation_shadowban_config (guild_id, ruolo_id, canale_testo_id, canale_vocale_id)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (guild_id) DO UPDATE
                SET ruolo_id = $2, canale_testo_id = $3, canale_vocale_id = $4
            """,
            guild_id, ruolo_id, canale_testo_id, canale_vocale_id,
        )

    # ---- MOD-103: storico dei nomi
    async def registra_nome(
        self, guild_id: int, user_id: int, tipo: str, prima: str | None, dopo: str | None, tetto: int = 30
    ) -> None:
        """Una riga per cambio; per persona se ne tengono al massimo `tetto` (le più nuove)."""
        await self._pool.execute(
            "INSERT INTO moderation_nomi (guild_id, user_id, tipo, prima, dopo) VALUES ($1, $2, $3, $4, $5)",
            guild_id, user_id, tipo, (prima or None) and prima[:100], (dopo or None) and dopo[:100],
        )
        await self._pool.execute(
            "DELETE FROM moderation_nomi WHERE id IN (SELECT id FROM moderation_nomi WHERE guild_id = $1 AND user_id = $2 "
            "ORDER BY quando DESC, id DESC OFFSET $3)", guild_id, user_id, tetto,
        )

    async def elenco_nomi(self, guild_id: int, user_id: int, limite: int = 25) -> list[dict]:
        righe = await self._pool.fetch(
            "SELECT tipo, prima, dopo, quando FROM moderation_nomi WHERE guild_id = $1 AND user_id = $2 "
            "ORDER BY quando DESC, id DESC LIMIT $3", guild_id, user_id, limite,
        )
        return [dict(r) for r in righe]

    # ---- MOD-104: soprannome e mute vocale per chi rientra
    async def salva_persistenza(self, guild_id: int, user_id: int, nick: str | None, mute: bool, deaf: bool) -> None:
        if not nick and not mute and not deaf:
            await self._pool.execute(
                "DELETE FROM moderation_persistenza WHERE guild_id = $1 AND user_id = $2", guild_id, user_id
            )
            return
        await self._pool.execute(
            "INSERT INTO moderation_persistenza (guild_id, user_id, nick, mute, deaf) VALUES ($1, $2, $3, $4, $5) "
            "ON CONFLICT (guild_id, user_id) DO UPDATE SET nick = $3, mute = $4, deaf = $5, quando = NOW()",
            guild_id, user_id, nick, mute, deaf,
        )

    async def leggi_persistenza(self, guild_id: int, user_id: int) -> dict | None:
        r = await self._pool.fetchrow(
            "SELECT nick, mute, deaf FROM moderation_persistenza WHERE guild_id = $1 AND user_id = $2", guild_id, user_id
        )
        return dict(r) if r else None

    async def togli_persistenza(self, guild_id: int, user_id: int) -> None:
        await self._pool.execute(
            "DELETE FROM moderation_persistenza WHERE guild_id = $1 AND user_id = $2", guild_id, user_id
        )

    async def save_mute_state(
        self,
        guild_id: int,
        user_id: int,
        hard: bool,
        ruoli: list[int],
        case_number: int | None,
        finisce_il: datetime | None,
    ) -> None:
        await self._pool.execute(
            """
            INSERT INTO mute_stato (guild_id, user_id, hard, ruoli, case_number, finisce_il)
            VALUES ($1, $2, $3, $4, $5, $6)
            ON CONFLICT (guild_id, user_id) DO UPDATE
                SET hard = $3, ruoli = $4, case_number = $5, finisce_il = $6
            """,
            guild_id, user_id, hard, ruoli, case_number, finisce_il,
        )

    async def get_mute_state(self, guild_id: int, user_id: int) -> dict | None:
        row = await self._pool.fetchrow(
            "SELECT * FROM mute_stato WHERE guild_id = $1 AND user_id = $2",
            guild_id, user_id,
        )
        return dict(row) if row else None

    async def delete_mute_state(self, guild_id: int, user_id: int) -> None:
        await self._pool.execute(
            "DELETE FROM mute_stato WHERE guild_id = $1 AND user_id = $2",
            guild_id, user_id,
        )

    async def list_mute_states(self, guild_id: int, limit: int = 25) -> list[dict]:
        """I mute in corso del server: prima quelli che finiscono prima, poi i senza fine."""
        rows = await self._pool.fetch(
            "SELECT * FROM mute_stato WHERE guild_id = $1 "
            "ORDER BY finisce_il NULLS LAST, user_id LIMIT $2",
            guild_id, limit,
        )
        return [dict(r) for r in rows]


    # --- sorveglianza della voce (MOD-112) ---

    async def add_vocale_sorveglia(self, guild_id: int, user_id: int, staff_id: int, scade_at) -> None:
        await self._pool.execute(
            "INSERT INTO moderation_vocale_sorveglia (guild_id, user_id, staff_id, scade_at) "
            "VALUES ($1, $2, $3, $4) "
            "ON CONFLICT (guild_id, user_id, staff_id) DO UPDATE SET scade_at = EXCLUDED.scade_at",
            guild_id, user_id, staff_id, scade_at,
        )

    async def vocale_sorveglianti(self, guild_id: int, user_id: int) -> list[int]:
        """Lo staff che aspetta l'ingresso in vocale di `user_id` (solo sorveglianze non scadute)."""
        rows = await self._pool.fetch(
            "SELECT staff_id FROM moderation_vocale_sorveglia "
            "WHERE guild_id = $1 AND user_id = $2 AND scade_at > now() ORDER BY staff_id",
            guild_id, user_id,
        )
        return [r["staff_id"] for r in rows]

    async def delete_vocale_sorveglia(self, guild_id: int, user_id: int) -> None:
        await self._pool.execute(
            "DELETE FROM moderation_vocale_sorveglia WHERE guild_id = $1 AND user_id = $2", guild_id, user_id
        )

    async def count_vocale_sorveglia(self, guild_id: int) -> int:
        return await self._pool.fetchval(
            "SELECT count(*) FROM moderation_vocale_sorveglia WHERE guild_id = $1 AND scade_at > now()", guild_id
        )

    async def utenti_sorvegliati(self) -> list[tuple[int, int, object]]:
        """(server, utente, scadenza più lontana) delle sorveglianze attive: riempie la cache all'avvio."""
        rows = await self._pool.fetch(
            "SELECT guild_id, user_id, max(scade_at) AS scade_at FROM moderation_vocale_sorveglia "
            "WHERE scade_at > now() GROUP BY guild_id, user_id"
        )
        return [(r["guild_id"], r["user_id"], r["scade_at"]) for r in rows]


    # --- motivi pronti (MOD-113) ---

    async def list_motivi(self, guild_id: int) -> list[dict]:
        rows = await self._pool.fetch(
            "SELECT id, nome, testo, severita, azione, durata_s FROM moderation_motivi WHERE guild_id = $1 ORDER BY lower(nome)",
            guild_id,
        )
        return [dict(r) for r in rows]

    async def get_motivo(self, guild_id: int, nome: str) -> dict | None:
        r = await self._pool.fetchrow(
            "SELECT id, nome, testo, severita, azione, durata_s FROM moderation_motivi "
            "WHERE guild_id = $1 AND lower(nome) = lower($2)",
            guild_id, nome,
        )
        return dict(r) if r else None

    async def count_motivi(self, guild_id: int) -> int:
        return await self._pool.fetchval("SELECT count(*) FROM moderation_motivi WHERE guild_id = $1", guild_id)

    async def add_motivo(
        self, guild_id: int, nome: str, testo: str, autore_id: int,
        severita: str | None = None, azione: str | None = None, durata_s: int | None = None,
    ) -> int | None:
        """L'id del motivo nuovo; None se esiste già uno con lo stesso nome (maiuscole non contano)."""
        return await self._pool.fetchval(
            "INSERT INTO moderation_motivi (guild_id, nome, testo, autore_id, severita, azione, durata_s) "
            "VALUES ($1, $2, $3, $4, $5, $6, $7) ON CONFLICT DO NOTHING RETURNING id",
            guild_id, nome, testo, autore_id, severita, azione, durata_s,
        )

    async def update_motivo(self, guild_id: int, nome: str, campi: dict) -> bool:
        """Cambia testo, severita, azione e durata_s (solo le chiavi in `campi`). False se il motivo non c'è."""
        ammessi = [c for c in ("testo", "severita", "azione", "durata_s") if c in campi]
        if not ammessi:
            return await self.get_motivo(guild_id, nome) is not None
        imposta = ", ".join(f"{c} = ${i + 3}" for i, c in enumerate(ammessi))
        esito = await self._pool.execute(
            f"UPDATE moderation_motivi SET {imposta} WHERE guild_id = $1 AND lower(nome) = lower($2)",
            guild_id, nome, *[campi[c] for c in ammessi],
        )
        return esito.endswith(" 1")

    async def semina_motivi(self, guild_id: int, elenco: tuple[dict, ...], tetto: int) -> bool:
        """D68: dà al server l'elenco di base una volta sola (fino al tetto, senza nomi doppi). True se l'ha dato ora."""
        async with self._pool.acquire() as conn, conn.transaction():
            nuovo = await conn.fetchval(
                "INSERT INTO moderation_motivi_semina (guild_id) VALUES ($1) ON CONFLICT DO NOTHING RETURNING guild_id", guild_id
            )
            if nuovo is None:
                return False
            presenti = await conn.fetchval("SELECT count(*) FROM moderation_motivi WHERE guild_id = $1", guild_id)
            for m in elenco:
                if presenti >= tetto:
                    break
                id_nuovo = await conn.fetchval(
                    "INSERT INTO moderation_motivi (guild_id, nome, testo, autore_id, severita, azione, durata_s) "
                    "VALUES ($1, $2, $3, 0, $4, $5, $6) ON CONFLICT DO NOTHING RETURNING id",
                    guild_id, m["nome"], m["testo"], m["severita"], m["azione"], m["durata_s"],
                )
                presenti += 1 if id_nuovo else 0
            return True

    async def delete_motivo(self, guild_id: int, nome: str) -> bool:
        esito = await self._pool.execute(
            "DELETE FROM moderation_motivi WHERE guild_id = $1 AND lower(nome) = lower($2)", guild_id, nome
        )
        return esito.endswith(" 1")


    # --- slowmode lungo (MOD-099) ---

    async def set_slowmode_lungo(self, guild_id: int, channel_id: int, secondi: int) -> None:
        await self._pool.execute(
            "INSERT INTO moderation_slowmode_lungo (guild_id, channel_id, secondi) VALUES ($1, $2, $3) "
            "ON CONFLICT (guild_id, channel_id) DO UPDATE SET secondi = EXCLUDED.secondi",
            guild_id, channel_id, secondi,
        )

    async def list_slowmode_lungo(self, guild_id: int) -> list[tuple[int, int]]:
        rows = await self._pool.fetch(
            "SELECT channel_id, secondi FROM moderation_slowmode_lungo WHERE guild_id = $1 ORDER BY channel_id", guild_id
        )
        return [(r["channel_id"], r["secondi"]) for r in rows]

    async def all_slowmode_lungo(self) -> dict[int, int]:
        """Tutti i canali con slowmode lungo (canale -> secondi): riempie la cache del listener."""
        rows = await self._pool.fetch("SELECT channel_id, secondi FROM moderation_slowmode_lungo")
        return {r["channel_id"]: r["secondi"] for r in rows}

    async def delete_slowmode_lungo(self, guild_id: int, channel_id: int) -> None:
        await self._pool.execute(
            "DELETE FROM moderation_slowmode_lungo WHERE guild_id = $1 AND channel_id = $2", guild_id, channel_id
        )
        await self._pool.execute(
            "DELETE FROM moderation_slowmode_ultimi WHERE guild_id = $1 AND channel_id = $2", guild_id, channel_id
        )

    async def set_slowmode_ultimo(self, guild_id: int, channel_id: int, user_id: int, quando) -> None:
        await self._pool.execute(
            "INSERT INTO moderation_slowmode_ultimi (guild_id, channel_id, user_id, ultimo_at) VALUES ($1, $2, $3, $4) "
            "ON CONFLICT (guild_id, channel_id, user_id) DO UPDATE SET ultimo_at = EXCLUDED.ultimo_at",
            guild_id, channel_id, user_id, quando,
        )

    async def get_slowmode_ultimo(self, guild_id: int, channel_id: int, user_id: int):
        return await self._pool.fetchval(
            "SELECT ultimo_at FROM moderation_slowmode_ultimi WHERE guild_id = $1 AND channel_id = $2 AND user_id = $3",
            guild_id, channel_id, user_id,
        )


def _row_to_case(row) -> ModerationCase:
    return ModerationCase(
        case_number=row["case_number"],
        guild_id=row["guild_id"],
        user_id=row["user_id"],
        moderator_id=row["moderator_id"],
        action_type=row["action_type"],
        reason=row["reason"],
        duration_seconds=row["duration_seconds"],
        active=row["active"],
        created_at=row["created_at"],
        revoked_at=row["revoked_at"],
        revoked_by=row["revoked_by"],
    )


def _get_pool():
    """Provider di default: usa il pool del singleton globale db."""
    from core.database import db
    return db.pool


# Istanza condivisa dal resto del progetto, agganciata al pool globale.
moderation_repo = ModerationRepository(pool_provider=_get_pool)
