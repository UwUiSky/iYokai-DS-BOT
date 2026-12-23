"""
core/repositories/desktop_repo.py
=================================
Dati di iYokai Desktop (migrazioni 0452, 0987, 0991 e 1015, SPEC D.1, D.5-D.7, D.9): token per dispositivo (solo impronta, con nome
e ambiti), accoppiamento con codice breve, scelte di avviso, eventi per l'utente e azioni dello staff. Ogni riga è dell'utente; cancellazione ed esportazione passano
dal registro dei dati.
Funzioni coperte: SPEC D.1, D.5-D.7, D.9 (#108)
"""

from __future__ import annotations

from dataclasses import dataclass

import hashlib

import asyncpg

from core.web_panel_logic import chiave_rete
from core.desktop_logic import (
    AMBITO_BASE, MAX_DISPOSITIVI, MAX_EVENTI_PER_UTENTE, NOME_PREDEFINITO, ACCOPPIAMENTO_MINUTI, PIATTAFORMA_PREDEFINITA,
)


VALIDITA_TOKEN_GIORNI = 90  # senza uso: ogni uso sposta la scadenza avanti; poi la persona rifà `/desktop collega`
USO_OGNI_MINUTI = 10  # `last_used_at` si scrive al massimo una volta ogni 10 minuti per token (non a ogni richiesta)


@dataclass(frozen=True)
class PreferenzeDesktop:
    menzioni: bool = False
    parole: tuple[str, ...] = ()


# Chi riceve gli avvisi: un programma o un telefono collegato, oppure le notifiche dell'app web accese (D230).
CHI_RICEVE = (
    "SELECT user_id FROM desktop_tokens WHERE scade_il > now() "
    "UNION SELECT user_id FROM app_web_iscrizioni WHERE vista_il > now() - interval '90 days'"
)


class DesktopRepository:
    MAX_APERTI_PER_RETE = 5  # codici aperti insieme dalla stessa rete (IPv4, o /64 dell'IPv6)

    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    # ---------------------------------------------------------------- token (uno per dispositivo)
    async def _inserisci_dispositivo(
        self, conn, user_id: int, impronta: str, nome: str, ambiti: tuple[str, ...], piattaforma: str = PIATTAFORMA_PREDEFINITA
    ) -> int | None:
        """Dentro una transazione già aperta: None se la persona ha già il massimo di dispositivi di quella piattaforma (D179)."""
        await conn.execute("SELECT pg_advisory_xact_lock(hashtextextended('desktop_tokens:' || ($1::bigint)::text, 0))", user_id)
        await conn.execute("DELETE FROM desktop_tokens WHERE user_id = $1 AND scade_il <= now()", user_id)
        presenti = await conn.fetchval("SELECT count(*) FROM desktop_tokens WHERE user_id = $1 AND piattaforma = $2", user_id, piattaforma)
        licenza = await conn.fetchrow("SELECT stato, max_dispositivi FROM desktop_licenze WHERE user_id = $1", user_id)
        if licenza is not None and licenza["stato"] == "revocata":
            return None  # una licenza revocata non fa nascere dispositivi nuovi
        if presenti >= (licenza["max_dispositivi"] if licenza else MAX_DISPOSITIVI):
            return None
        return await conn.fetchval(
            """INSERT INTO desktop_tokens (user_id, token_hash, nome, ambiti, scade_il, piattaforma)
               VALUES ($1, $2, $3, $4, now() + make_interval(days => $5), $6) RETURNING id""",
            user_id, impronta, nome, list(ambiti), VALIDITA_TOKEN_GIORNI, piattaforma,
        )

    async def imposta_token(
        self, user_id: int, impronta: str, nome: str = NOME_PREDEFINITO, ambiti: tuple[str, ...] = (AMBITO_BASE,)
    ) -> int | None:
        """
        Il collegamento a mano (`/desktop collega` senza codice): un token nuovo sostituisce quello dello stesso nome.
        Id del dispositivo, o None se ne ha già il massimo (e questo non sostituisce nulla).
        """
        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute("DELETE FROM desktop_tokens WHERE user_id = $1 AND nome = $2", user_id, nome)
            return await self._inserisci_dispositivo(conn, user_id, impronta, nome, ambiti)

    async def revoca_token(self, user_id: int) -> bool:
        """Scollega tutto: ogni dispositivo della persona."""
        esito = await self._pool.execute("DELETE FROM desktop_tokens WHERE user_id = $1", user_id)
        return not esito.endswith(" 0")

    async def revoca_dispositivo(self, user_id: int, dispositivo_id: int) -> bool:
        """Un dispositivo solo, e solo se è della persona."""
        esito = await self._pool.execute("DELETE FROM desktop_tokens WHERE user_id = $1 AND id = $2", user_id, dispositivo_id)
        return esito.endswith(" 1")

    async def dispositivi(self, user_id: int, piattaforma: str | None = None) -> list[asyncpg.Record]:
        """I dispositivi con un token ancora valido, dal più vecchio (di una sola piattaforma, se la si dice)."""
        return await self._pool.fetch(
            "SELECT id, nome, ambiti, created_at, last_used_at, scade_il, piattaforma FROM desktop_tokens "
            "WHERE user_id = $1 AND scade_il > now() AND ($2::text IS NULL OR piattaforma = $2) ORDER BY id",
            user_id, piattaforma,
        )

    async def imposta_ambiti(self, user_id: int, dispositivo_id: int, ambiti: tuple[str, ...]) -> bool:
        esito = await self._pool.execute(
            "UPDATE desktop_tokens SET ambiti = $3 WHERE user_id = $1 AND id = $2 AND scade_il > now()",
            user_id, dispositivo_id, list(ambiti),
        )
        return esito.endswith(" 1")

    async def token_valido(self, impronta: str) -> asyncpg.Record | None:
        """
        `id`, `user_id`, `ambiti`, `piattaforma` del token, se esiste e non è scaduto. L'ultimo uso si scrive al massimo ogni
        `USO_OGNI_MINUTI` minuti e sposta la scadenza avanti: il token scade dopo 90 giorni SENZA uso.
        """
        return await self._pool.fetchrow(
            """
            WITH valido AS (
                SELECT id, user_id, ambiti, piattaforma FROM desktop_tokens WHERE token_hash = $1 AND scade_il > now()
            ), segna AS (
                UPDATE desktop_tokens SET last_used_at = now(), scade_il = now() + make_interval(days => $3)
                WHERE token_hash = $1 AND scade_il > now()
                  AND (last_used_at IS NULL OR last_used_at < now() - make_interval(mins => $2))
            )
            SELECT id, user_id, ambiti, piattaforma FROM valido
            """,
            impronta, USO_OGNI_MINUTI, VALIDITA_TOKEN_GIORNI,
        )

    async def collegato(self, user_id: int) -> bool:
        return bool(await self._pool.fetchval("SELECT 1 FROM desktop_tokens WHERE user_id = $1 AND scade_il > now()", user_id))

    async def riceve_avvisi(self, user_id: int) -> bool:
        """Ha un programma o un telefono collegato, oppure le notifiche dell'app web."""
        return bool(await self._pool.fetchval(f"SELECT 1 FROM ({CHI_RICEVE}) r WHERE r.user_id = $1 LIMIT 1", user_id))  # noqa: S608 - testo fisso

    async def tutti_i_collegati(self) -> set[int]:
        """Chi ha almeno un dispositivo che riceve gli avvisi (quelli allo staff guardano solo questi, non ogni membro)."""
        return {r["user_id"] for r in await self._pool.fetch(CHI_RICEVE)}

    # ---------------------------------------------------------------- accoppiamento con codice breve
    async def crea_accoppiamento(
        self, id_: str, codice_hash: str, token_hash: str, nome: str, massimo: int | None = None, piattaforma: str = PIATTAFORMA_PREDEFINITA,
        rete: str | None = None,
    ) -> bool:
        """
        Falso se il codice esiste già (si riprova con un altro) o non c'è posto. Prima toglie quelli scaduti. Con `rete`
        (l'indirizzo di chi chiede) una sola rete non ne tiene aperti più di `MAX_APERTI_PER_RETE`; con `massimo` c'è il
        tetto di tutti. Si rifiuta chi arriva: un codice di un altro non si scarta mai (W3).
        """
        impronta_rete = hashlib.sha256(chiave_rete(rete).encode()).hexdigest() if rete else None
        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute("SELECT pg_advisory_xact_lock(hashtext('desktop_accoppiamenti'))")
            await conn.execute("DELETE FROM desktop_accoppiamenti WHERE scade_il <= now()")
            aperti = await conn.fetchrow(
                "SELECT count(*) AS tutti, count(*) FILTER (WHERE rete = $1) AS della_rete "
                "FROM desktop_accoppiamenti WHERE user_id IS NULL", impronta_rete,
            )
            if (massimo is not None and aperti["tutti"] >= massimo) or aperti["della_rete"] >= self.MAX_APERTI_PER_RETE:
                return False
            try:
                async with conn.transaction():
                    await conn.execute(
                        "INSERT INTO desktop_accoppiamenti (id, codice_hash, token_hash, nome, scade_il, piattaforma, rete) "
                        "VALUES ($1, $2, $3, $4, now() + make_interval(mins => $5), $6, $7)",
                        id_, codice_hash, token_hash, nome, ACCOPPIAMENTO_MINUTI, piattaforma, impronta_rete,
                    )
            except asyncpg.UniqueViolationError:
                return False
        return True

    # ---------------------------------------------------------------- licenza (AG, D163)
    async def licenza(self, user_id: int) -> dict:
        """`piano`, `stato`, `max_dispositivi`, `motivo` della persona; senza riga, il predefinito (gratis, attiva, 3)."""
        riga = await self._pool.fetchrow(
            "SELECT piano, stato, max_dispositivi, motivo FROM desktop_licenze WHERE user_id = $1", user_id
        )
        return dict(riga) if riga else {"piano": "gratis", "stato": "attiva", "max_dispositivi": MAX_DISPOSITIVI, "motivo": None}

    async def motivo_di_blocco(self, user_id: int) -> str | None:
        """`account_bloccato` (blacklist del bot), `licenza_revocata`, o None. Una richiesta sola al database."""
        riga = await self._pool.fetchrow(
            "SELECT EXISTS (SELECT 1 FROM user_blacklist WHERE user_id = $1) AS bloccato, "
            "(SELECT stato FROM desktop_licenze WHERE user_id = $1) AS stato",
            user_id,
        )
        if riga["bloccato"]:
            return "account_bloccato"
        return "licenza_revocata" if riga["stato"] == "revocata" else None

    async def imposta_licenza(
        self, user_id: int, da: int, *, stato: str | None = None, piano: str | None = None,
        max_dispositivi: int | None = None, motivo: str | None = None,
    ) -> dict:
        """Crea o cambia la licenza (solo i campi dati). Con `stato="revocata"` toglie anche tutti i dispositivi."""
        if stato not in (None, "attiva", "revocata") or piano not in (None, "gratis", "premium"):
            raise ValueError((stato, piano))
        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute(
                """INSERT INTO desktop_licenze (user_id, aggiornata_da) VALUES ($1, $2)
                   ON CONFLICT (user_id) DO NOTHING""", user_id, da,
            )
            await conn.execute(
                """UPDATE desktop_licenze SET
                       stato = COALESCE($3, stato), piano = COALESCE($4, piano),
                       max_dispositivi = COALESCE($5, max_dispositivi),
                       motivo = CASE WHEN $3 IS NULL THEN motivo ELSE $6 END,
                       aggiornata_da = $2, updated_at = now()
                   WHERE user_id = $1""",
                user_id, da, stato, piano, max_dispositivi, motivo[:200] if motivo else None,
            )
            if stato == "revocata":
                await conn.execute("DELETE FROM desktop_tokens WHERE user_id = $1", user_id)
        return await self.licenza(user_id)

    async def nome_dell_accoppiamento(self, codice_hash: str) -> tuple[str, str] | None:
        """(nome, piattaforma) del dispositivo che il programma ha dato, se il codice è valido e libero (non lo consuma)."""
        riga = await self._pool.fetchrow(
            "SELECT nome, piattaforma FROM desktop_accoppiamenti WHERE codice_hash = $1 AND user_id IS NULL AND scade_il > now()", codice_hash
        )
        return None if riga is None else (riga["nome"], riga["piattaforma"])

    async def completa_accoppiamento(self, user_id: int, codice_hash: str) -> tuple[str, str | None, int | None]:
        """
        La persona ha scritto il codice nell'app: crea il dispositivo con l'impronta del programma.
        Ritorna (esito, nome del dispositivo, id del dispositivo): esito `ok`, `non_trovato` (codice sbagliato,
        scaduto o già usato), `troppi` (ha già il massimo di dispositivi) o `duplicato` (impronta già in uso).
        """
        async with self._pool.acquire() as conn, conn.transaction():
            riga = await conn.fetchrow(
                "SELECT id, token_hash, nome, piattaforma FROM desktop_accoppiamenti "
                "WHERE codice_hash = $1 AND user_id IS NULL AND scade_il > now() FOR UPDATE",
                codice_hash,
            )
            if riga is None:
                return "non_trovato", None, None
            try:
                async with conn.transaction():
                    dispositivo = await self._inserisci_dispositivo(conn, user_id, riga["token_hash"], riga["nome"], (AMBITO_BASE,), riga["piattaforma"])
            except asyncpg.UniqueViolationError:
                return "duplicato", None, None
            if dispositivo is None:
                await conn.execute("UPDATE desktop_accoppiamenti SET esito = 'troppi' WHERE id = $1", riga["id"])
                return "troppi", None, None
            await conn.execute("UPDATE desktop_accoppiamenti SET user_id = $2 WHERE id = $1", riga["id"], user_id)
            return "ok", riga["nome"], dispositivo

    async def stato_accoppiamento(self, id_: str) -> asyncpg.Record | None:
        """`user_id` (vuoto finché in attesa), `nome`, `piattaforma`, `esito` (`troppi` se il codice è stato scritto ma il tetto era pieno), `scaduto`. None se non c'è (mai esistito, già ritirato, ripulito)."""
        return await self._pool.fetchrow(
            "SELECT user_id, nome, piattaforma, esito, scade_il <= now() AS scaduto FROM desktop_accoppiamenti WHERE id = $1", id_
        )

    async def ritira_accoppiamento(self, id_: str) -> asyncpg.Record | None:
        """Il programma ritira l'esito, una volta sola: la riga sparisce. None se non è ancora collegato (o già ritirato)."""
        return await self._pool.fetchrow(
            "DELETE FROM desktop_accoppiamenti WHERE id = $1 AND user_id IS NOT NULL RETURNING user_id, nome", id_
        )

    async def ultimo_evento_id(self, user_id: int) -> int:
        return await self._pool.fetchval("SELECT COALESCE(max(id), 0) FROM desktop_eventi WHERE user_id = $1", user_id)

    # ---------------------------------------------------------------- avvisi
    async def preferenze(self, user_id: int) -> PreferenzeDesktop:
        riga = await self._pool.fetchrow("SELECT menzioni, parole FROM desktop_prefs WHERE user_id = $1", user_id)
        return PreferenzeDesktop() if riga is None else PreferenzeDesktop(riga["menzioni"], tuple(riga["parole"]))

    async def imposta_menzioni(self, user_id: int, acceso: bool) -> None:
        await self._pool.execute(
            """INSERT INTO desktop_prefs (user_id, menzioni) VALUES ($1, $2)
               ON CONFLICT (user_id) DO UPDATE SET menzioni = EXCLUDED.menzioni""",
            user_id, acceso,
        )

    async def imposta_parole(self, user_id: int, parole: list[str]) -> None:
        await self._pool.execute(
            """INSERT INTO desktop_prefs (user_id, parole) VALUES ($1, $2)
               ON CONFLICT (user_id) DO UPDATE SET parole = EXCLUDED.parole""",
            user_id, parole,
        )

    async def utenti_con_avvisi(self) -> dict[int, list[str]]:
        """
        Chi ha acceso gli avvisi ed è collegato, con le sue parole chiave: la lista che il bot guarda a ogni
        messaggio. Dopo `scollega` non si salvano più testi di altri per nessuno.
        """
        righe = await self._pool.fetch(
            f"SELECT p.user_id, p.parole FROM desktop_prefs p JOIN ({CHI_RICEVE}) r ON r.user_id = p.user_id WHERE p.menzioni"  # noqa: S608 - testo fisso
        )
        return {r["user_id"]: list(r["parole"]) for r in righe}

    # ---------------------------------------------------------------- eventi
    async def aggiungi_evento(
        self, user_id: int, tipo: str, *, guild_id: int | None = None, channel_id: int | None = None,
        message_id: int | None = None, autore_id: int | None = None, autore_nome: str | None = None,
        canale_nome: str | None = None, testo: str | None = None, massimo: int = MAX_EVENTI_PER_UTENTE,
    ) -> None:
        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute(
                """INSERT INTO desktop_eventi (user_id, tipo, guild_id, channel_id, message_id, autore_id,
                                               autore_nome, canale_nome, testo)
                   VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)""",
                user_id, tipo, guild_id, channel_id, message_id, autore_id, autore_nome, canale_nome, testo,
            )
            await conn.execute(
                """DELETE FROM desktop_eventi WHERE user_id = $1 AND id NOT IN
                   (SELECT id FROM desktop_eventi WHERE user_id = $1 ORDER BY id DESC LIMIT $2)""",
                user_id, massimo,
            )

    async def eventi(
        self, user_id: int, dopo: int = 0, tipo: str | None = None, limite: int = 50
    ) -> list[asyncpg.Record]:
        """Dal più vecchio al più nuovo, dopo l'id dato (il programma ricorda l'ultimo visto)."""
        return await self._pool.fetch(
            """SELECT * FROM (
                   SELECT * FROM desktop_eventi WHERE user_id = $1 AND id > $2 AND ($3::text IS NULL OR tipo = $3)
                   ORDER BY id DESC LIMIT $4) ultimi ORDER BY id""",
            user_id, dopo, tipo, limite,
        )

    # ---------------------------------------------------------------- azioni dello staff
    async def registra_azione(self, user_id: int, guild_id: int, azione: str, dettaglio: str, esito: str) -> None:
        await self._pool.execute(
            "INSERT INTO desktop_azioni (user_id, guild_id, azione, dettaglio, esito) VALUES ($1, $2, $3, $4, $5)",
            user_id, guild_id, azione, dettaglio[:300], esito,
        )

    async def azioni_server(self, guild_id: int, limite: int = 25) -> list[asyncpg.Record]:
        return await self._pool.fetch(
            "SELECT * FROM desktop_azioni WHERE guild_id = $1 ORDER BY id DESC LIMIT $2", guild_id, limite
        )

    async def azioni_utente(self, user_id: int, limite: int = 25) -> list[asyncpg.Record]:
        return await self._pool.fetch(
            "SELECT * FROM desktop_azioni WHERE user_id = $1 ORDER BY id DESC LIMIT $2", user_id, limite
        )


def _get_pool() -> asyncpg.Pool:
    from core.database import db

    return db.pool


desktop_repo = DesktopRepository(pool_provider=_get_pool)
