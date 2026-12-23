"""
core/repositories/tornei_repo.py
================================
Dati dei tornei e di iYokai AC (migrazioni 0995-0998, 1075, D164, D167, D197, #108): tornei, iscritti, match, consensi (solo aggiunte), verdetti,
impronte e richieste di registrazione, coda delle segnalazioni ai partner, build per torneo e giocatore, chiave del torneo, pulizie.
Valori sempre come parametri.
Funzioni coperte: SPEC D.17 (#108), D.19 (#179)
"""

from __future__ import annotations

import json

import asyncpg

from core.iyokai_ac_logic import ErroreAC


class TorneiRepository:
    def __init__(self, pool_provider) -> None:
        self._pool_provider = pool_provider

    @property
    def _pool(self) -> asyncpg.Pool:
        return self._pool_provider()

    # ------------------------------------------------------------ tornei
    async def crea_torneo(self, *, guild_id: int, organizzatore_id: int, nome: str, gioco: str, regole: str,
                          privato: bool, partner: list[str], documenti: dict, versione: str,
                          inizio_previsto=None, fine_prevista=None, ac_richiesto: bool = False):
        return await self._pool.fetchrow(
            "INSERT INTO tornei (guild_id, organizzatore_id, nome, gioco, regole, privato, partner, documenti, versione_informativa, "
            "inizio_previsto, fine_prevista, ac_richiesto) VALUES ($1,$2,$3,$4,$5,$6,$7,$8::jsonb,$9,$10,$11,$12) RETURNING *",
            guild_id, organizzatore_id, nome, gioco, regole, privato, partner, json.dumps(documenti, ensure_ascii=False), versione,
            inizio_previsto, fine_prevista, ac_richiesto)

    async def imposta_orari(self, torneo_id: int, inizio_previsto, fine_prevista, ac_richiesto: bool) -> None:
        """Orari previsti e «torneo con l'AC» (D197). Se l'inizio cambia il giro del consenso, se non fatto, resta da fare."""
        await self._pool.execute("UPDATE tornei SET inizio_previsto = $2, fine_prevista = $3, ac_richiesto = $4 WHERE id = $1",
                                 torneo_id, inizio_previsto, fine_prevista, ac_richiesto)

    async def imposta_documenti(self, torneo_id: int, documenti: dict, versione: str) -> None:
        await self._pool.execute("UPDATE tornei SET documenti = $2::jsonb, versione_informativa = $3 WHERE id = $1",
                                 torneo_id, json.dumps(documenti, ensure_ascii=False), versione)

    # ------------------------------------------------------------ codici
    async def crea_codice(self, torneo_id: int, impronta: str, creato_da: int, ore: int) -> bool:
        esito = await self._pool.execute(
            "INSERT INTO tornei_codici (torneo_id, impronta, creato_da, scade_il) VALUES ($1,$2,$3, now() + make_interval(hours => $4)) "
            "ON CONFLICT DO NOTHING", torneo_id, impronta, creato_da, ore)
        return esito.endswith(" 1")

    async def torneo_dal_codice(self, impronta: str):
        return await self._pool.fetchrow(
            "SELECT t.* FROM tornei_codici c JOIN tornei t ON t.id = c.torneo_id WHERE c.impronta = $1 AND c.scade_il > now() "
            "AND t.stato = 'aperto'", impronta)

    async def torneo(self, torneo_id: int):
        return await self._pool.fetchrow("SELECT * FROM tornei WHERE id = $1", torneo_id)

    async def tornei_server(self, guild_id: int, solo_aperti: bool = False, limite: int = 25):
        return await self._pool.fetch(
            "SELECT * FROM tornei WHERE guild_id = $1 AND ($2 = FALSE OR stato = 'aperto') ORDER BY id DESC LIMIT $3",
            guild_id, solo_aperti, limite)

    async def conta_tornei_server(self, guild_id: int) -> int:
        return await self._pool.fetchval("SELECT count(*) FROM tornei WHERE guild_id = $1 AND stato <> 'chiuso'", guild_id)

    async def imposta_stato_torneo(self, torneo_id: int, stato: str) -> None:
        await self._pool.execute("UPDATE tornei SET stato = $2, chiuso_il = CASE WHEN $2 = 'chiuso' THEN COALESCE(chiuso_il, now()) ELSE chiuso_il END "
                                 "WHERE id = $1", torneo_id, stato)

    # ------------------------------------------------------------ iscritti
    async def iscrivi(self, torneo_id: int, user_id: int, piattaforma: str = "pc") -> bool:
        esito = await self._pool.execute(
            "INSERT INTO tornei_iscritti (torneo_id, user_id, piattaforma) VALUES ($1,$2,$3) ON CONFLICT DO NOTHING", torneo_id, user_id, piattaforma)
        return esito.endswith(" 1")

    # ------------------------------------------------------------ piattaforme (D202)
    async def piattaforma_di(self, torneo_id: int, user_id: int) -> str | None:
        """La piattaforma dichiarata da chi è iscritto; None se non è iscritto."""
        return await self._pool.fetchval("SELECT piattaforma FROM tornei_iscritti WHERE torneo_id = $1 AND user_id = $2", torneo_id, user_id)

    async def piattaforme_iscritti(self, torneo_id: int, limite: int = 500) -> dict[int, str]:
        righe = await self._pool.fetch("SELECT user_id, piattaforma FROM tornei_iscritti WHERE torneo_id = $1 ORDER BY created_at, user_id LIMIT $2", torneo_id, limite)
        return {r["user_id"]: r["piattaforma"] for r in righe}

    async def imposta_piattaforme_ammesse(self, torneo_id: int, piattaforme: list[str]) -> None:
        await self._pool.execute("UPDATE tornei SET piattaforme_ammesse = $2 WHERE id = $1", torneo_id, piattaforme)

    async def imposta_regola_controlli(self, torneo_id: int, testo: str | None) -> None:
        await self._pool.execute("UPDATE tornei SET regola_controlli = $2 WHERE id = $1", torneo_id, testo)

    async def cambia_piattaforma(self, torneo_id: int, user_id: int, nuova: str, staff_id: int) -> str | None:
        """Cambia la piattaforma di chi è iscritto e scrive lo storico (chi, quando, da dove a dove) nella stessa transazione. Torna la vecchia; None se non è iscritto."""
        async with self._pool.acquire() as conn, conn.transaction():
            vecchia = await conn.fetchval("SELECT piattaforma FROM tornei_iscritti WHERE torneo_id = $1 AND user_id = $2 FOR UPDATE", torneo_id, user_id)
            if vecchia is None:
                return None
            if vecchia != nuova:
                await conn.execute("UPDATE tornei_iscritti SET piattaforma = $3 WHERE torneo_id = $1 AND user_id = $2", torneo_id, user_id, nuova)
                await conn.execute("INSERT INTO tornei_piattaforme_storico (torneo_id, user_id, da, a, staff_id) VALUES ($1,$2,$3,$4,$5)",
                                   torneo_id, user_id, vecchia, nuova, staff_id)
        return vecchia

    async def corretti_a_pc(self, torneo_id: int) -> set[int]:
        """Chi lo staff ha corretto a PC: oggi iscritto come pc e con l'ultima correzione verso `pc` successiva all'ultima iscrizione (dopo un ritiro non conta più)."""
        righe = await self._pool.fetch(
            "SELECT s.user_id FROM (SELECT DISTINCT ON (user_id) user_id, a, created_at FROM tornei_piattaforme_storico WHERE torneo_id = $1 "
            "ORDER BY user_id, id DESC) s JOIN tornei_iscritti i ON i.torneo_id = $1 AND i.user_id = s.user_id "
            "WHERE s.a = 'pc' AND i.piattaforma = 'pc' AND s.created_at >= i.created_at", torneo_id)
        return {r["user_id"] for r in righe}

    async def salva_tipi_account(self, user_id: int, tipi: list[str]) -> None:
        await self._pool.execute(
            "INSERT INTO tornei_account_tipi (user_id, tipi) VALUES ($1,$2) ON CONFLICT (user_id) DO UPDATE SET tipi = EXCLUDED.tipi, controllato_il = now()",
            user_id, tipi)

    async def tipi_account(self, user_ids: list[int]) -> dict[int, list[str]]:
        if not user_ids:
            return {}
        righe = await self._pool.fetch("SELECT user_id, tipi FROM tornei_account_tipi WHERE user_id = ANY($1::bigint[])", user_ids)
        return {r["user_id"]: list(r["tipi"]) for r in righe}

    async def elimina_tipi_account(self, user_id: int) -> bool:
        esito = await self._pool.execute("DELETE FROM tornei_account_tipi WHERE user_id = $1", user_id)
        return esito.endswith(" 1")

    async def tornei_ac_sovrapposti(self, user_id: int, torneo_id: int, da, a) -> list:
        """I tornei aperti con l'AC a cui la persona è già iscritta e la cui finestra (inizio - 10 minuti → fine prevista o inizio + 12 ore) tocca [da, a]."""
        return await self._pool.fetch(
            "SELECT t.id, t.nome FROM tornei t JOIN tornei_iscritti i ON i.torneo_id = t.id WHERE i.user_id = $1 AND t.id <> $2 AND t.stato = 'aperto' "
            "AND i.piattaforma = 'pc' AND t.ac_richiesto AND t.inizio_previsto IS NOT NULL AND t.inizio_previsto - interval '10 minutes' < $4 "
            "AND COALESCE(t.fine_prevista, t.inizio_previsto + interval '12 hours') > $3 LIMIT 5", user_id, torneo_id, da, a)

    async def ritira(self, torneo_id: int, user_id: int) -> bool:
        async with self._pool.acquire() as conn, conn.transaction():
            esito = await conn.execute("DELETE FROM tornei_iscritti WHERE torneo_id = $1 AND user_id = $2", torneo_id, user_id)
            await conn.execute("DELETE FROM tornei_ammissioni WHERE torneo_id = $1 AND user_id = $2", torneo_id, user_id)   # D201: l'esenzione non sopravvive al ritiro
        return esito.endswith(" 1")

    async def e_iscritto(self, torneo_id: int, user_id: int) -> bool:
        return bool(await self._pool.fetchval(
            "SELECT 1 FROM tornei_iscritti WHERE torneo_id = $1 AND user_id = $2", torneo_id, user_id))

    async def conta_iscritti(self, torneo_id: int) -> int:
        return await self._pool.fetchval("SELECT count(*) FROM tornei_iscritti WHERE torneo_id = $1", torneo_id)

    async def tornei_della_persona(self, user_id: int):
        return await self._pool.fetch(
            "SELECT t.*, i.piattaforma FROM tornei t JOIN tornei_iscritti i ON i.torneo_id = t.id WHERE i.user_id = $1 AND t.stato = 'aperto' "
            "ORDER BY t.id DESC LIMIT 25", user_id)

    # ------------------------------------------------------------ flusso con l'AC (D197)
    async def tornei_da_controllare(self, limite: int = 25):
        """Tornei aperti con l'AC il cui giro del consenso non è ancora stato fatto e che hanno l'inizio (il confronto con l'ora lo fa il chiamante)."""
        return await self._pool.fetch(
            "SELECT * FROM tornei WHERE stato = 'aperto' AND ac_richiesto AND inizio_previsto IS NOT NULL AND consenso_controllato_il IS NULL "
            "ORDER BY inizio_previsto LIMIT $1", limite)

    async def reclama_controllo_consenso(self, torneo_id: int) -> bool:
        """True solo per il primo che lo chiede: il giro dei 10 minuti gira una volta sola per torneo."""
        esito = await self._pool.execute(
            "UPDATE tornei SET consenso_controllato_il = now() WHERE id = $1 AND consenso_controllato_il IS NULL", torneo_id)
        return esito.endswith(" 1")

    async def compagni_di_squadra(self, torneo_id: int, user_id: int) -> list[int]:
        """Chi gioca nella stessa squadra della persona in un match non finito del torneo."""
        righe = await self._pool.fetch(
            "SELECT DISTINCT b.user_id FROM tornei_match m JOIN tornei_match_giocatori a ON a.match_id = m.id "
            "JOIN tornei_match_giocatori b ON b.match_id = m.id AND b.squadra = a.squadra AND b.user_id <> a.user_id "
            "WHERE m.torneo_id = $1 AND a.user_id = $2 AND a.squadra IS NOT NULL AND m.stato IN ('programmato', 'in_corso') ORDER BY b.user_id",
            torneo_id, user_id)
        return [r["user_id"] for r in righe]

    async def escludi(self, torneo_id: int, user_id: int, motivo: str, squadra_di: int | None) -> bool:
        """Toglie la persona dagli iscritti e dai match non finiti e ne tiene il segno. False se era già esclusa."""
        async with self._pool.acquire() as conn, conn.transaction():
            nuovo = await conn.execute(
                "INSERT INTO tornei_esclusi (torneo_id, user_id, motivo, squadra_di) VALUES ($1,$2,$3,$4) ON CONFLICT DO NOTHING",
                torneo_id, user_id, motivo, squadra_di)
            await conn.execute("DELETE FROM tornei_iscritti WHERE torneo_id = $1 AND user_id = $2", torneo_id, user_id)
            await conn.execute(
                "DELETE FROM tornei_match_giocatori WHERE user_id = $2 AND match_id IN "
                "(SELECT id FROM tornei_match WHERE torneo_id = $1 AND stato IN ('programmato', 'in_corso'))", torneo_id, user_id)
        return nuovo.endswith(" 1")

    async def ammetti(self, torneo_id: int, user_id: int, staff_id: int, piattaforma: str = "pc") -> bool:
        """Iscrive la persona e scrive lo storico (chi e quando) nello stesso momento. False se era già iscritta (lo storico non si riscrive)."""
        async with self._pool.acquire() as conn, conn.transaction():
            nuovo = await conn.execute("INSERT INTO tornei_iscritti (torneo_id, user_id, piattaforma) VALUES ($1,$2,$3) ON CONFLICT DO NOTHING", torneo_id, user_id, piattaforma)
            if nuovo.endswith(" 1"):   # lo storico solo per un'iscrizione nuova: chi era già iscritto non diventa «ammesso»
                await conn.execute("INSERT INTO tornei_ammissioni (torneo_id, user_id, staff_id) VALUES ($1,$2,$3) ON CONFLICT DO NOTHING", torneo_id, user_id, staff_id)
        return nuovo.endswith(" 1")

    async def ammessi_a_mano(self, torneo_id: int, limite: int = 500) -> dict[int, dict]:
        """Chi è stato ammesso a mano: `{user_id: {staff_id, created_at}}`."""
        righe = await self._pool.fetch("SELECT user_id, staff_id, created_at FROM tornei_ammissioni WHERE torneo_id = $1 ORDER BY created_at LIMIT $2", torneo_id, limite)
        return {r["user_id"]: {"staff_id": r["staff_id"], "created_at": r["created_at"]} for r in righe}

    async def esclusioni_persona(self, user_id: int, limite: int = 10):
        """Dove la persona è uscita per l'AC, in tornei ancora aperti (il Desktop lo mostra e si ferma)."""
        return await self._pool.fetch(
            "SELECT e.torneo_id, e.motivo, e.squadra_di, t.nome FROM tornei_esclusi e JOIN tornei t ON t.id = e.torneo_id "
            "WHERE e.user_id = $1 AND t.stato = 'aperto' ORDER BY e.created_at DESC LIMIT $2", user_id, limite)

    async def tornei_chiusi_persona(self, user_id: int, ore: int = 48, limite: int = 10):
        """Tornei con l'AC chiusi da poco a cui la persona era iscritta: il Desktop fa la pulizia e il riavvio finale."""
        return await self._pool.fetch(
            "SELECT t.id, t.nome, t.chiuso_il FROM tornei t JOIN tornei_iscritti i ON i.torneo_id = t.id "
            "WHERE i.user_id = $1 AND t.stato = 'chiuso' AND t.ac_richiesto AND t.chiuso_il > now() - make_interval(hours => $2) "
            "ORDER BY t.chiuso_il DESC LIMIT $3", user_id, ore, limite)

    async def e_escluso(self, torneo_id: int, user_id: int) -> bool:
        return bool(await self._pool.fetchval("SELECT 1 FROM tornei_esclusi WHERE torneo_id = $1 AND user_id = $2", torneo_id, user_id))

    async def esclusi(self, torneo_id: int, limite: int = 200):
        return await self._pool.fetch("SELECT * FROM tornei_esclusi WHERE torneo_id = $1 ORDER BY created_at, user_id LIMIT $2", torneo_id, limite)

    # ------------------------------------------------------------ match
    async def crea_match(self, torneo_id: int, nome: str, giocatori: list[int], squadre: dict[int, int] | None = None, previsto_il=None):
        """`squadre`: `{giocatore: numero della squadra}` (facoltativo); `previsto_il`: l'orario previsto (facoltativo)."""
        squadre = squadre or {}
        async with self._pool.acquire() as conn, conn.transaction():
            riga = await conn.fetchrow("INSERT INTO tornei_match (torneo_id, nome, previsto_il) VALUES ($1,$2,$3) RETURNING *", torneo_id, nome, previsto_il)
            await conn.executemany(
                "INSERT INTO tornei_match_giocatori (match_id, user_id, squadra) VALUES ($1,$2,$3) ON CONFLICT DO NOTHING",
                [(riga["id"], g, squadre.get(g)) for g in giocatori])
        return riga

    async def match(self, match_id: int):
        return await self._pool.fetchrow("SELECT * FROM tornei_match WHERE id = $1", match_id)

    async def conta_match(self, torneo_id: int) -> int:
        return await self._pool.fetchval("SELECT count(*) FROM tornei_match WHERE torneo_id = $1", torneo_id)

    async def giocatori_match(self, match_id: int) -> list[int]:
        righe = await self._pool.fetch("SELECT user_id FROM tornei_match_giocatori WHERE match_id = $1 ORDER BY user_id", match_id)
        return [r["user_id"] for r in righe]

    async def squadre_match(self, match_id: int) -> dict[int, int | None]:
        righe = await self._pool.fetch("SELECT user_id, squadra FROM tornei_match_giocatori WHERE match_id = $1 ORDER BY user_id", match_id)
        return {r["user_id"]: r["squadra"] for r in righe}

    async def imposta_regole_match(self, torneo_id: int, microfono: str | None, revisione_giorni: int | None) -> None:
        """Microfono (`richiesto`, `vietato`, `facoltativo`) e giorni della finestra di revisione: quello che è `None` resta com'è."""
        if microfono not in (None, "richiesto", "vietato", "facoltativo"):
            raise ErroreAC("ac_regola_non_valida")
        await self._pool.execute("UPDATE tornei SET microfono = COALESCE($2, microfono), revisione_giorni = COALESCE($3, revisione_giorni) WHERE id = $1",
                                 torneo_id, microfono, revisione_giorni)

    async def cambia_stato_match(self, match_id: int, da: str, a: str) -> bool:
        """Passa da uno stato all'altro una volta sola (la condizione sta nella UPDATE)."""
        campo = {"in_corso": "inizio = now()", "chiuso": "fine = now()", "annullato": "fine = now()"}.get(a, "id = id")
        if a not in ("in_corso", "chiuso", "annullato") or da not in ("programmato", "in_corso"):
            raise ErroreAC("ac_stato_non_valido")
        esito = await self._pool.execute(
            f"UPDATE tornei_match SET stato = $3, {campo} WHERE id = $1 AND stato = $2", match_id, da, a)
        return esito.endswith(" 1")

    async def match_attivi_della_persona(self, user_id: int):
        return await self._pool.fetch(
            "SELECT m.*, t.nome AS torneo_nome, t.gioco, t.versione_informativa, t.partner FROM tornei_match m "
            "JOIN tornei t ON t.id = m.torneo_id JOIN tornei_match_giocatori g ON g.match_id = m.id "
            "WHERE g.user_id = $1 AND m.stato = 'in_corso' AND t.stato = 'aperto' ORDER BY m.id LIMIT 10", user_id)

    # ------------------------------------------------------------ consensi (solo aggiunte)
    async def aggiungi_consenso(self, user_id: int, torneo_id: int, modulo: str, versione: str, documenti: dict, azione: str,
                                cosa: list[str], durata_minuti: int):
        return await self._pool.fetchrow(
            "INSERT INTO ac_consensi (user_id, torneo_id, modulo, versione, documenti, azione, cosa, durata_minuti, scade_il) "
            "VALUES ($1,$2,$3,$4,$5::jsonb,$6,$7,$8, CASE WHEN $6 = 'accetta' THEN now() + make_interval(mins => $8) END) RETURNING *",
            user_id, torneo_id, modulo, versione, json.dumps(documenti, ensure_ascii=False), azione, cosa, durata_minuti)

    async def ultimo_consenso(self, user_id: int, torneo_id: int, modulo: str):
        return await self._pool.fetchrow(
            "SELECT * FROM ac_consensi WHERE user_id = $1 AND torneo_id = $2 AND modulo = $3 ORDER BY id DESC LIMIT 1",
            user_id, torneo_id, modulo)

    async def consensi_persona(self, user_id: int, limite: int = 25):
        return await self._pool.fetch(
            "SELECT c.*, t.nome AS torneo_nome FROM ac_consensi c JOIN tornei t ON t.id = c.torneo_id "
            "WHERE c.user_id = $1 ORDER BY c.id DESC LIMIT $2", user_id, limite)

    # ------------------------------------------------------------ verdetti e segnalazioni
    async def salva_verdetto(self, *, match_id: int, user_id: int, segnali: list[dict], esito: str, versione_client: str,
                             rapporto: dict | None = None, abi: int | None = None):
        return await self._pool.fetchrow(
            "INSERT INTO ac_verdetti (match_id, user_id, segnali, esito, versione_client, rapporto, abi) "
            "VALUES ($1,$2,$3::jsonb,$4,$5,$6::jsonb,$7) RETURNING *",
            match_id, user_id, json.dumps(segnali, ensure_ascii=False), esito, versione_client,
            None if rapporto is None else json.dumps(rapporto, ensure_ascii=False), abi)

    async def salva_rischio(self, verdetto_id: int, rischio: int, livello: str, segnali: list[dict]) -> None:
        await self._pool.execute("UPDATE ac_verdetti SET rischio = $2, livello_rischio = $3, segnali_rischio = $4::jsonb WHERE id = $1",
                                 verdetto_id, rischio, livello, json.dumps(segnali, ensure_ascii=False))

    # ------------------------------------------------------------ firma del rapporto: nonce
    async def emetti_nonce(self, user_id: int, impronta: str, secondi: int, massimo_aperti: int) -> None:
        """Un nonce nuovo (solo l'impronta). Tolti i scaduti e, sopra `massimo_aperti`, i più vecchi ancora non usati."""
        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute("DELETE FROM ac_nonce WHERE scade_il < now() - interval '8 days'")  # tenuti fino a 8 giorni: il rapporto di pulizia può arrivare tardi
            await conn.execute(
                "DELETE FROM ac_nonce WHERE user_id = $1 AND usato_il IS NULL AND impronta IN ("
                "SELECT impronta FROM ac_nonce WHERE user_id = $1 AND usato_il IS NULL ORDER BY created_at DESC OFFSET $2)",
                user_id, massimo_aperti - 1)
            await conn.execute("INSERT INTO ac_nonce (impronta, user_id, scade_il) VALUES ($1, $2, now() + make_interval(secs => $3))",
                               impronta, user_id, secondi)

    async def consuma_nonce(self, user_id: int, impronta: str) -> bool:
        """Vale una volta sola: True se il nonce era di questa persona, non scaduto e mai usato (un solo UPDATE, senza corse)."""
        return await self._pool.fetchval(
            "UPDATE ac_nonce SET usato_il = now() WHERE impronta = $1 AND user_id = $2 AND usato_il IS NULL AND scade_il > now() "
            "RETURNING TRUE", impronta, user_id) is True

    async def consuma_nonce_pulizia(self, user_id: int, impronta: str) -> bool:
        """Come `consuma_nonce`, ma anche se scaduto: per il rapporto di pulizia di un torneo chiuso da poco. Sempre una volta sola."""
        return await self._pool.fetchval(
            "UPDATE ac_nonce SET usato_il = now() WHERE impronta = $1 AND user_id = $2 AND usato_il IS NULL RETURNING TRUE", impronta, user_id) is True

    # ------------------------------------------------------------ build e chiave del torneo (D197: niente chiave fissa del PC)
    async def registra_build(self, *, torneo_id: int, user_id: int, sha_driver: str, sha_servizio: str, variante: str,
                             segreto_impronta: str, chiave_build: str, manifesto: dict, firma: str) -> int | None:
        """La build di una persona per un torneo. None se la stessa variante, lo stesso segreto o la stessa chiave c'erano già."""
        return await self._pool.fetchval(
            "INSERT INTO ac_build (torneo_id, user_id, sha_driver, sha_servizio, variante, segreto_impronta, chiave_build, manifesto, firma) "
            "VALUES ($1, $2, $3, $4, $5, $6, $7, $8::jsonb, $9) ON CONFLICT DO NOTHING RETURNING id",
            torneo_id, user_id, sha_driver, sha_servizio, variante, segreto_impronta, chiave_build,
            json.dumps(manifesto, ensure_ascii=False, sort_keys=True), firma)

    async def ultima_build_scaricata(self, torneo_id: int, user_id: int):
        return await self._pool.fetchrow(
            "SELECT * FROM ac_build WHERE torneo_id = $1 AND user_id = $2 AND scaricata_il IS NOT NULL ORDER BY scaricata_il DESC, id DESC LIMIT 1",
            torneo_id, user_id)

    async def build_per_variante(self, torneo_id: int, user_id: int, variante: str):
        return await self._pool.fetchrow(
            "SELECT * FROM ac_build WHERE torneo_id = $1 AND user_id = $2 AND variante = $3", torneo_id, user_id, variante)

    async def build_della_persona(self, torneo_id: int, user_id: int, limite: int = 32):
        """Le build ricevute dalla persona per il torneo (la chiave di verifica serve a riconoscere una firma di una sua build sostituita)."""
        return await self._pool.fetch(
            "SELECT id, variante, chiave_build FROM ac_build WHERE torneo_id = $1 AND user_id = $2 ORDER BY id DESC LIMIT $3", torneo_id, user_id, limite)

    async def prima_build_scaricata(self, torneo_id: int, user_id: int):
        """Quando la persona ha scaricato la sua prima build per il torneo (da lì il PC è «nel torneo»), o None."""
        return await self._pool.fetchval(
            "SELECT min(scaricata_il) FROM ac_build WHERE torneo_id = $1 AND user_id = $2", torneo_id, user_id)

    async def registra_sessione_ac(self, torneo_id: int, user_id: int, build_id: int, chiave: str, tpm: bool) -> None:
        """La chiave del torneo nata ora nel servizio: sostituisce quella di prima (un riavvio del PC ne fa nascere una nuova)."""
        await self._pool.execute(
            "INSERT INTO ac_sessioni (torneo_id, user_id, build_id, chiave, tpm) VALUES ($1, $2, $3, $4, $5) "
            "ON CONFLICT (torneo_id, user_id) DO UPDATE SET build_id = EXCLUDED.build_id, chiave = EXCLUDED.chiave, tpm = EXCLUDED.tpm, "
            "created_at = now(), pc_controllato_il = NULL", torneo_id, user_id, build_id, chiave, tpm)

    async def sessione_ac(self, torneo_id: int, user_id: int):
        """La chiave del torneo registrata e la variante della sua build, o None."""
        return await self._pool.fetchrow(
            "SELECT s.chiave, s.tpm, s.build_id, s.created_at, s.pc_controllato_il, b.variante, b.sha_driver, b.sha_servizio, b.scaricata_il FROM ac_sessioni s "
            "JOIN ac_build b ON b.id = s.build_id WHERE s.torneo_id = $1 AND s.user_id = $2", torneo_id, user_id)

    async def segna_pc_controllato(self, torneo_id: int, user_id: int) -> None:
        """D232: il PC di questa sessione è stato confrontato con i ban dell'hardware."""
        await self._pool.execute("UPDATE ac_sessioni SET pc_controllato_il = now() WHERE torneo_id = $1 AND user_id = $2", torneo_id, user_id)

    async def conta_build_scaduta(self, torneo_id: int, user_id: int) -> int:
        """Una volta in più con dati di una build già sostituita; 0 se non c'è sessione."""
        return await self._pool.fetchval(
            "UPDATE ac_sessioni SET scadute = scadute + 1 WHERE torneo_id = $1 AND user_id = $2 RETURNING scadute", torneo_id, user_id) or 0

    async def domande_tardive_quando(self, torneo_id: int, user_id: int, limite: int = 5) -> list:
        """Le ultime risposte tardive (ora di emissione e millisecondi), per l'avviso allo staff."""
        return await self._pool.fetch(
            "SELECT emessa_il, ms FROM ac_domande WHERE torneo_id = $1 AND user_id = $2 AND esito = 'tardiva' ORDER BY emessa_il DESC LIMIT $3",
            torneo_id, user_id, limite)

    async def salva_pulizia(self, torneo_id: int, user_id: int, copie: list[dict], file_rimossi: int, al_riavvio: int) -> bool:
        """
        Il rapporto finale della pulizia, una volta sola per torneo e persona, e la chiave del torneo cancellata nella stessa transazione.
        False se c'era già (il rapporto rimandato non conta due volte).
        """
        async with self._pool.acquire() as conn, conn.transaction():
            nuovo = await conn.fetchval(
                "INSERT INTO ac_pulizie (torneo_id, user_id, copie_trovate, file_rimossi, al_riavvio) VALUES ($1, $2, $3::jsonb, $4, $5) "
                "ON CONFLICT (torneo_id, user_id) DO NOTHING RETURNING TRUE",
                torneo_id, user_id, json.dumps(copie, ensure_ascii=False), file_rimossi, al_riavvio)
            await conn.execute("DELETE FROM ac_sessioni WHERE torneo_id = $1 AND user_id = $2", torneo_id, user_id)
            await conn.execute("DELETE FROM ac_tpm_attivazioni WHERE torneo_id = $1 AND user_id = $2", torneo_id, user_id)
        return nuovo is True

    # ------------------------------------------------------------ riserva delle varianti del driver (globale, D197)
    async def registra_variante_driver(self, sha_driver: str, lotto: str, attestata_il) -> bool:
        """Una variante attestata entra nella riserva. False se c'era già (attiva o ritirata: una ritirata non torna)."""
        return await self._pool.fetchval(
            "INSERT INTO ac_driver_varianti (sha_driver, lotto, attestata_il) VALUES ($1, $2, $3) ON CONFLICT (sha_driver) DO NOTHING RETURNING TRUE",
            sha_driver, lotto, attestata_il) is True

    async def ritira_variante_driver(self, sha_driver: str, motivo: str) -> bool:
        return await self._pool.fetchval(
            "UPDATE ac_driver_varianti SET stato = 'ritirata', ritirata_il = now(), motivo_ritiro = $2 WHERE sha_driver = $1 AND stato = 'attiva' "
            "RETURNING TRUE", sha_driver, motivo[:200]) is True

    async def varianti_driver_attive(self, limite: int = 1000) -> list[str]:
        return [r["sha_driver"] for r in await self._pool.fetch(
            "SELECT sha_driver FROM ac_driver_varianti WHERE stato = 'attiva' ORDER BY id LIMIT $1", limite)]

    async def riserva_driver(self):
        """Quante varianti per stato e lotto: per l'owner che decide il prossimo lotto."""
        return await self._pool.fetch(
            "SELECT lotto, stato, count(*) AS quante, max(attestata_il) AS ultima FROM ac_driver_varianti GROUP BY lotto, stato ORDER BY lotto DESC LIMIT 50")

    async def driver_attivo(self, sha_driver: str) -> bool:
        return bool(await self._pool.fetchval("SELECT 1 FROM ac_driver_varianti WHERE sha_driver = $1 AND stato = 'attiva'", sha_driver))

    # ------------------------------------------------------------ richieste di build (una per download)
    async def chiedi_build(self, torneo_id: int, user_id: int, sha_driver: str) -> bool:
        """Una richiesta in coda per persona e torneo: se ce n'è già una, resta quella (e il suo driver)."""
        return await self._pool.fetchval(
            "INSERT INTO ac_richieste_build (torneo_id, user_id, sha_driver) VALUES ($1, $2, $3) "
            "ON CONFLICT (torneo_id, user_id) WHERE stato = 'in_coda' DO NOTHING RETURNING TRUE", torneo_id, user_id, sha_driver) is True

    async def richieste_build_in_coda(self, limite: int = 20):
        return await self._pool.fetch(
            "SELECT r.id, r.torneo_id, r.user_id, r.sha_driver FROM ac_richieste_build r JOIN tornei t ON t.id = r.torneo_id "
            "WHERE r.stato = 'in_coda' AND t.stato <> 'chiuso' ORDER BY r.created_at LIMIT $1", limite)

    async def chiudi_richiesta_build(self, torneo_id: int, user_id: int, sha_driver: str) -> bool:
        """La build di una richiesta in coda è pronta: True se la richiesta c'era, con lo stesso driver."""
        return await self._pool.fetchval(
            "UPDATE ac_richieste_build SET stato = 'fatta' WHERE torneo_id = $1 AND user_id = $2 AND sha_driver = $3 AND stato = 'in_coda' "
            "RETURNING TRUE", torneo_id, user_id, sha_driver) is True

    async def prendi_build_da_scaricare(self, torneo_id: int, user_id: int):
        """L'ultima build pronta e mai scaricata, con il driver ancora attivo; segnata come scaricata nella stessa istruzione."""
        return await self._pool.fetchrow(
            "UPDATE ac_build SET scaricata_il = now() WHERE id = (SELECT b.id FROM ac_build b JOIN ac_driver_varianti v ON v.sha_driver = b.sha_driver "
            "WHERE b.torneo_id = $1 AND b.user_id = $2 AND b.scaricata_il IS NULL AND v.stato = 'attiva' ORDER BY b.id DESC LIMIT 1 FOR UPDATE OF b SKIP LOCKED) "
            "RETURNING *", torneo_id, user_id)

    # ---------------------------------------------------------------- domande a sorpresa (D187)
    async def ultima_domanda(self, torneo_id: int, user_id: int):
        return await self._pool.fetchrow(
            "SELECT * FROM ac_domande WHERE torneo_id = $1 AND user_id = $2 ORDER BY emessa_il DESC, id DESC LIMIT 1", torneo_id, user_id)

    async def nuova_domanda(self, torneo_id: int, user_id: int, build_id: int, sfida: str, prossima_s: int):
        """Una domanda nuova; quelle ancora in attesa diventano «mancata»."""
        async with self._pool.acquire() as con, con.transaction():
            await con.execute("UPDATE ac_domande SET esito = 'mancata' WHERE torneo_id = $1 AND user_id = $2 AND esito = 'in_attesa'",
                              torneo_id, user_id)
            return await con.fetchrow("INSERT INTO ac_domande (torneo_id, user_id, build_id, sfida, prossima_s) VALUES ($1, $2, $3, $4, $5) RETURNING *",
                                      torneo_id, user_id, build_id, sfida, prossima_s)

    async def chiudi_domanda(self, domanda_id: int, user_id: int, esito: str):
        """La risposta a una domanda in attesa (una volta sola): torna la riga con i millisecondi misurati dal server, o None."""
        return await self._pool.fetchrow(
            "UPDATE ac_domande SET esito = $3, risposta_il = now(), ms = (EXTRACT(EPOCH FROM (now() - emessa_il)) * 1000)::int "
            "WHERE id = $1 AND user_id = $2 AND esito = 'in_attesa' RETURNING *", domanda_id, user_id, esito)

    async def domanda(self, domanda_id: int, user_id: int):
        return await self._pool.fetchrow(
            "SELECT d.*, b.chiave_build, b.variante, (EXTRACT(EPOCH FROM (now() - d.emessa_il)) * 1000)::int AS ms_ora "
            "FROM ac_domande d JOIN ac_build b ON b.id = d.build_id WHERE d.id = $1 AND d.user_id = $2", domanda_id, user_id)

    async def domande_tardive(self, torneo_id: int, user_id: int) -> int:
        return await self._pool.fetchval(
            "SELECT count(*) FROM ac_domande WHERE torneo_id = $1 AND user_id = $2 AND esito = 'tardiva'", torneo_id, user_id)

    async def build_con_variante(self, variante: str):
        """Di chi è una variante (per dire se un'impronta sbagliata è di un altro torneo o di un altro giocatore)."""
        return await self._pool.fetchrow("SELECT id, torneo_id, user_id FROM ac_build WHERE variante = $1 LIMIT 1", variante)

    # ------------------------------------------------------------ manomissioni (D197)
    async def registra_manomissione(self, torneo_id: int, user_id: int, causa: str, dettaglio: dict) -> bool:
        """La prima prova di manomissione per torneo e persona. False se c'era già (l'esclusione parte una volta sola)."""
        return await self._pool.fetchval(
            "INSERT INTO ac_manomissioni (torneo_id, user_id, causa, dettaglio) VALUES ($1, $2, $3, $4::jsonb) "
            "ON CONFLICT (torneo_id, user_id) DO NOTHING RETURNING TRUE",
            torneo_id, user_id, causa, json.dumps(dettaglio, ensure_ascii=False)) is True

    async def manomissione(self, torneo_id: int, user_id: int):
        return await self._pool.fetchrow("SELECT * FROM ac_manomissioni WHERE torneo_id = $1 AND user_id = $2", torneo_id, user_id)

    async def salva_non_firmato(self, verdetto_id: int, motivo: str) -> None:
        """Il rapporto non firmato non ha punteggio: resta solo il segnale per lo staff."""
        await self._pool.execute("UPDATE ac_verdetti SET segnali_rischio = $2::jsonb WHERE id = $1", verdetto_id,
                                 json.dumps([{"nome": "rapporto_non_firmato", "peso": 0, "categoria": "server", "motivo": motivo}]))

    async def non_firmati_precedenti(self, match_id: int, user_id: int, escludi_verdetto: int) -> int:
        """Quanti rapporti non firmati ha già mandato la persona in questo match: l'avviso allo staff parte solo la prima volta."""
        return await self._pool.fetchval(
            "SELECT count(*) FROM ac_verdetti WHERE match_id = $1 AND user_id = $2 AND id <> $3 AND segnali_rischio @> '[{\"nome\": \"rapporto_non_firmato\"}]'::jsonb",
            match_id, user_id, escludi_verdetto)

    async def varianti_torneo(self, torneo_id: int):
        return await self._pool.fetch("SELECT * FROM ac_varianti_torneo WHERE torneo_id = $1 ORDER BY id LIMIT 50", torneo_id)

    async def aggiungi_variante(self, torneo_id: int, sha256: str, ore: int, massimo: int) -> bool:
        """Una variante nuova o rinnovata (stessa impronta = nuova scadenza). False se il torneo ne ha già `massimo`. Un blocco sul torneo evita il superamento del tetto."""
        async with self._pool.acquire() as conn, conn.transaction():
            await conn.fetchval("SELECT id FROM tornei WHERE id = $1 FOR UPDATE", torneo_id)
            esiste = await conn.fetchval("SELECT 1 FROM ac_varianti_torneo WHERE torneo_id = $1 AND sha256 = $2", torneo_id, sha256)
            if not esiste and await conn.fetchval("SELECT count(*) FROM ac_varianti_torneo WHERE torneo_id = $1", torneo_id) >= massimo:
                return False
            await conn.execute(
                "INSERT INTO ac_varianti_torneo (torneo_id, sha256, valida_da, scade_il) VALUES ($1, $2, now(), now() + make_interval(hours => $3)) "
                "ON CONFLICT (torneo_id, sha256) DO UPDATE SET valida_da = now(), scade_il = now() + make_interval(hours => $3)",
                torneo_id, sha256, ore)
            return True

    async def imposta_canale_staff(self, torneo_id: int, canale_id: int | None) -> None:
        await self._pool.execute("UPDATE tornei SET canale_staff_id = $2 WHERE id = $1", torneo_id, canale_id)

    async def togli_variante(self, torneo_id: int, sha256: str) -> bool:
        """True se la variante c'era."""
        return await self._pool.fetchval("DELETE FROM ac_varianti_torneo WHERE torneo_id = $1 AND sha256 = $2 RETURNING TRUE", torneo_id, sha256) is True

    async def rischio_precedente(self, match_id: int, user_id: int, escludi_verdetto: int) -> str | None:
        """Il livello di rischio più alto già registrato per questa persona in questo match (`alto` > `avviso` > `ok`), o None."""
        return await self._pool.fetchval(
            "SELECT CASE WHEN bool_or(livello_rischio = 'alto') THEN 'alto' WHEN bool_or(livello_rischio = 'avviso') THEN 'avviso' "
            "WHEN bool_or(livello_rischio = 'ok') THEN 'ok' END FROM ac_verdetti WHERE match_id = $1 AND user_id = $2 AND id <> $3",
            match_id, user_id, escludi_verdetto)

    async def varianti_profilo(self, chiave: str):
        """Le varianti della scheda; `campioni` = PERSONE diverse che l'hanno mandata pulita (mai il numero di rapporti)."""
        return await self._pool.fetch(
            "SELECT p.variante, p.contenuto, (SELECT count(*) FROM ac_profili_campioni c WHERE c.chiave = p.chiave AND c.variante = p.variante) "
            "AS campioni FROM ac_profili_scheda p WHERE p.chiave = $1 LIMIT 50", chiave)

    async def impara_profilo(self, chiave: str, variante: str, contenuto: dict, user_id: int, max_varianti: int, max_righe: int) -> bool:
        """
        Un campione pulito in più, contato una volta per persona. Una variante nuova entra solo sotto i tetti (per scheda e in
        tutto): niente tabella che cresce senza fine.
        """
        riga = await self._pool.fetchrow(
            "INSERT INTO ac_profili_scheda (chiave, variante, contenuto) "
            "SELECT $1, $2, $3::jsonb WHERE EXISTS (SELECT 1 FROM ac_profili_scheda WHERE chiave = $1 AND variante = $2) "
            "OR ((SELECT count(*) FROM ac_profili_scheda WHERE chiave = $1) < $4 AND (SELECT count(*) FROM ac_profili_scheda) < $5) "
            "ON CONFLICT (chiave, variante) DO UPDATE SET campioni = ac_profili_scheda.campioni + 1, aggiornato = now() RETURNING campioni",
            chiave, variante, json.dumps(contenuto, ensure_ascii=False, sort_keys=True), max_varianti, max_righe)
        if riga is None:
            return False
        await self._pool.execute(
            "INSERT INTO ac_profili_campioni (chiave, variante, user_id) VALUES ($1, $2, $3) ON CONFLICT DO NOTHING", chiave, variante, user_id)
        return True

    async def verdetti_match(self, match_id: int, limite: int = 25):
        return await self._pool.fetch(
            "SELECT * FROM ac_verdetti WHERE match_id = $1 ORDER BY (esito = 'sospetto') DESC, id DESC LIMIT $2", match_id, limite)

    async def verdetti_persona(self, user_id: int, limite: int = 25):
        return await self._pool.fetch("SELECT * FROM ac_verdetti WHERE user_id = $1 ORDER BY id DESC LIMIT $2", user_id, limite)

    async def accoda_segnalazione(self, verdetto_id: int, user_id: int, partner: str, payload: dict, stato: str = "in_coda"):
        return await self._pool.fetchrow(
            "INSERT INTO ac_segnalazioni (verdetto_id, user_id, partner, payload, stato) VALUES ($1,$2,$3,$4::jsonb,$5) RETURNING *",
            verdetto_id, user_id, partner, json.dumps(payload, ensure_ascii=False), stato)

    async def segnalazioni_da_inviare(self, limite: int = 20):
        return await self._pool.fetch(
            "SELECT * FROM ac_segnalazioni WHERE stato = 'in_coda' AND prossimo_invio <= now() ORDER BY id LIMIT $1", limite)

    async def segnalazioni_persona(self, user_id: int, limite: int = 25):
        return await self._pool.fetch("SELECT * FROM ac_segnalazioni WHERE user_id = $1 ORDER BY id DESC LIMIT $2", user_id, limite)

    async def esito_segnalazione(self, segnalazione_id: int, stato: str, errore: str = "", attesa_s: int = 0) -> None:
        if stato not in ("inviata", "errore", "in_coda", "non_configurato", "annullata"):
            raise ErroreAC("ac_stato_non_valido")
        await self._pool.execute(
            "UPDATE ac_segnalazioni SET stato = $2, tentativi = tentativi + 1, ultimo_errore = $3, "
            "prossimo_invio = now() + make_interval(secs => $4), inviata_il = CASE WHEN $2 = 'inviata' THEN now() ELSE inviata_il END, "
            "payload = CASE WHEN $2 = 'annullata' THEN '{}'::jsonb ELSE payload END WHERE id = $1",
            segnalazione_id, stato, errore[:200], float(attesa_s))

    async def cancella_dati_ac_persona(self, user_id: int) -> int:
        """Il diritto di cancellare: verdetti (e con loro le segnalazioni), impronte e richieste di registrazione della persona. I consensi restano finché non chiede la cancellazione dei dati."""
        async with self._pool.acquire() as conn, conn.transaction():
            await conn.execute("DELETE FROM ac_impronte WHERE user_id = $1", user_id)
            await conn.execute("DELETE FROM ac_richieste_registrazione WHERE user_id = $1", user_id)
            await conn.execute("DELETE FROM ac_segnalazioni WHERE user_id = $1", user_id)
            await conn.execute("DELETE FROM ac_nonce WHERE user_id = $1", user_id)
            await conn.execute("DELETE FROM ac_domande WHERE user_id = $1", user_id)
            await conn.execute("DELETE FROM ac_sessioni WHERE user_id = $1", user_id)
            await conn.execute("DELETE FROM ac_tpm_attivazioni WHERE user_id = $1", user_id)
            await conn.execute("DELETE FROM ac_pulizie WHERE user_id = $1", user_id)
            await conn.execute("DELETE FROM ac_build WHERE user_id = $1", user_id)
            await conn.execute("DELETE FROM ac_richieste_build WHERE user_id = $1", user_id)
            await conn.execute("DELETE FROM ac_manomissioni WHERE user_id = $1", user_id)
            esito = await conn.execute("DELETE FROM ac_verdetti WHERE user_id = $1", user_id)
        return int(esito.split()[-1])


    # ------------------------------------------------------------ punteggi (0996)
    async def imposta_formato(self, torneo_id: int, formato: str) -> None:
        if formato not in ("girone", "eliminazione"):
            raise ErroreAC("ac_formato_sconosciuto")
        await self._pool.execute("UPDATE tornei SET formato = $2 WHERE id = $1", torneo_id, formato)

    async def crea_match_turno(self, torneo_id: int, nome: str, turno: int, giocatori: list[int]):
        riga = await self.crea_match(torneo_id, nome, giocatori)
        await self._pool.execute("UPDATE tornei_match SET turno = $2 WHERE id = $1", riga["id"], turno)
        return riga

    async def match_del_torneo(self, torneo_id: int, limite: int = 200):
        return await self._pool.fetch("SELECT * FROM tornei_match WHERE torneo_id = $1 ORDER BY turno, id LIMIT $2", torneo_id, limite)

    async def risultato(self, match_id: int):
        return await self._pool.fetchrow("SELECT * FROM tornei_risultati WHERE match_id = $1", match_id)

    async def salva_risultato(self, *, match_id: int, fonte: str, stato: str, punteggi: dict, dichiarato_da: int, screenshot: str = ""):
        """Un risultato per match: uno nuovo sostituisce uno ancora in attesa o contestato, mai uno confermato o deciso."""
        return await self._pool.fetchrow(
            "INSERT INTO tornei_risultati (match_id, fonte, stato, punteggi, dichiarato_da, screenshot) VALUES ($1,$2,$3,$4::jsonb,$5,$6) "
            "ON CONFLICT (match_id) DO UPDATE SET fonte = EXCLUDED.fonte, stato = EXCLUDED.stato, punteggi = EXCLUDED.punteggi, "
            "dichiarato_da = EXCLUDED.dichiarato_da, screenshot = EXCLUDED.screenshot, confermato_da = NULL, contestato_da = NULL, "
            "motivo = '', updated_at = now() WHERE tornei_risultati.stato IN ('in_attesa', 'contestato') RETURNING *",
            match_id, fonte, stato, json.dumps(punteggi), dichiarato_da, screenshot)

    async def conferma_risultato(self, match_id: int, user_id: int) -> bool:
        esito = await self._pool.execute(
            "UPDATE tornei_risultati SET stato = 'confermato', confermato_da = $2, updated_at = now() "
            "WHERE match_id = $1 AND stato = 'in_attesa' AND dichiarato_da <> $2", match_id, user_id)
        return esito.endswith(" 1")

    async def contesta_risultato(self, match_id: int, user_id: int, motivo: str) -> bool:
        esito = await self._pool.execute(
            "UPDATE tornei_risultati SET stato = 'contestato', contestato_da = $2, motivo = $3, updated_at = now() "
            "WHERE match_id = $1 AND stato IN ('in_attesa', 'confermato')", match_id, user_id, motivo)
        return esito.endswith(" 1")

    async def decidi_risultato(self, match_id: int, punteggi: dict, deciso_da: int, motivo: str) -> None:
        await self._pool.execute(
            "INSERT INTO tornei_risultati (match_id, fonte, stato, punteggi, dichiarato_da, deciso_da, motivo) "
            "VALUES ($1,'moderatori','deciso',$2::jsonb,$3,$3,$4) ON CONFLICT (match_id) DO UPDATE SET fonte = 'moderatori', "
            "stato = 'deciso', punteggi = EXCLUDED.punteggi, deciso_da = EXCLUDED.deciso_da, motivo = EXCLUDED.motivo, updated_at = now()",
            match_id, json.dumps(punteggi), deciso_da, motivo)

    async def risultati_validi(self, torneo_id: int):
        """I risultati che contano per la classifica: confermati o decisi, con il match."""
        return await self._pool.fetch(
            "SELECT r.*, m.turno FROM tornei_risultati r JOIN tornei_match m ON m.id = r.match_id "
            "WHERE m.torneo_id = $1 AND r.stato IN ('confermato', 'deciso') ORDER BY m.turno, m.id", torneo_id)

    async def iscritti(self, torneo_id: int, limite: int = 500) -> list[int]:
        righe = await self._pool.fetch("SELECT user_id FROM tornei_iscritti WHERE torneo_id = $1 ORDER BY created_at, user_id LIMIT $2", torneo_id, limite)
        return [r["user_id"] for r in righe]

    async def salva_messaggio_classifica(self, torneo_id: int, canale_id: int, messaggio_id: int) -> None:
        await self._pool.execute("UPDATE tornei SET classifica_canale_id = $2, classifica_messaggio_id = $3 WHERE id = $1",
                                 torneo_id, canale_id, messaggio_id)


    # ------------------------------------------------------------ registrazioni (0997)
    async def salva_impronta(self, match_id: int, user_id: int, numero: int, sha256: str) -> str:
        """`nuova`, `uguale` (stesso pezzo rimandato) o `diversa` (il pezzo c'è già con un'altra impronta: non si riscrive mai)."""
        esito = await self._pool.execute(
            "INSERT INTO ac_impronte (match_id, user_id, numero, sha256) VALUES ($1,$2,$3,$4) ON CONFLICT DO NOTHING", match_id, user_id, numero, sha256)
        if esito.endswith(" 1"):
            return "nuova"
        presente = await self._pool.fetchval("SELECT sha256 FROM ac_impronte WHERE match_id = $1 AND user_id = $2 AND numero = $3", match_id, user_id, numero)
        return "uguale" if presente == sha256 else "diversa"

    async def impronte(self, match_id: int, user_id: int) -> dict[int, str]:
        righe = await self._pool.fetch("SELECT numero, sha256 FROM ac_impronte WHERE match_id = $1 AND user_id = $2", match_id, user_id)
        return {r["numero"]: r["sha256"] for r in righe}

    async def crea_richiesta_registrazione(self, match_id: int, user_id: int, richiesta_da: int | None, motivo: str, giorni: int):
        """Una richiesta per giocatore e match: se c'è già, resta quella (non si allunga né si cambia di nascosto)."""
        return await self._pool.fetchrow(
            "INSERT INTO ac_richieste_registrazione (match_id, user_id, richiesta_da, motivo, scade_il) "
            "VALUES ($1,$2,$3,$4, now() + make_interval(days => $5)) ON CONFLICT (match_id, user_id) DO NOTHING RETURNING *",
            match_id, user_id, richiesta_da, motivo, giorni)

    async def richiesta_registrazione(self, match_id: int, user_id: int):
        return await self._pool.fetchrow("SELECT * FROM ac_richieste_registrazione WHERE match_id = $1 AND user_id = $2", match_id, user_id)

    async def caricamenti(self, richiesta_id: int) -> dict[int, bool]:
        righe = await self._pool.fetch("SELECT numero, coincide FROM ac_caricamenti WHERE richiesta_id = $1", richiesta_id)
        return {r["numero"]: r["coincide"] for r in righe}

    async def salva_caricamento(self, richiesta_id: int, numero: int, sha256: str, coincide: bool) -> None:
        await self._pool.execute(
            "INSERT INTO ac_caricamenti (richiesta_id, numero, sha256, coincide) VALUES ($1,$2,$3,$4) "
            "ON CONFLICT (richiesta_id, numero) DO UPDATE SET sha256 = EXCLUDED.sha256, coincide = EXCLUDED.coincide, created_at = now()",
            richiesta_id, numero, sha256, coincide)

    async def segna_richiesta(self, richiesta_id: int, stato: str, problema: str = "") -> bool:
        """Chiude o segnala una richiesta ancora in attesa, una volta sola (la condizione sta nella UPDATE)."""
        esito = await self._pool.execute(
            "UPDATE ac_richieste_registrazione SET stato = $2, problema = $3 WHERE id = $1 AND stato = 'in_attesa'", richiesta_id, stato, problema)
        return esito.endswith(" 1")

    async def richieste_scadute(self, limite: int = 50):
        return await self._pool.fetch(
            "SELECT * FROM ac_richieste_registrazione WHERE stato = 'in_attesa' AND scade_il <= now() ORDER BY scade_il LIMIT $1", limite)

    async def imposta_regola_registrazione(self, torneo_id: int, da_turno: int | None, giorni: int) -> None:
        await self._pool.execute("UPDATE tornei SET registrazione_da_turno = $2, registrazione_giorni = $3 WHERE id = $1", torneo_id, da_turno, giorni)

    # ------------------------------------------------------------ spazio S3 del server e oggetti caricati (0998)
    async def spazio(self, guild_id: int):
        return await self._pool.fetchrow("SELECT * FROM tornei_spazi WHERE guild_id = $1", guild_id)

    async def salva_spazio(self, guild_id: int, endpoint: str, regione: str, bucket: str, chiave_cifrata: str, segreto_cifrato: str,
                           vincola: bool, provato_ok: bool, impostato_da: int) -> None:
        await self._pool.execute(
            "INSERT INTO tornei_spazi (guild_id, endpoint, regione, bucket, chiave_cifrata, segreto_cifrato, vincola, provato_ok, provato_il, impostato_da) "
            "VALUES ($1,$2,$3,$4,$5,$6,$7,$8, now(), $9) ON CONFLICT (guild_id) DO UPDATE SET endpoint = EXCLUDED.endpoint, regione = EXCLUDED.regione, "
            "bucket = EXCLUDED.bucket, chiave_cifrata = EXCLUDED.chiave_cifrata, segreto_cifrato = EXCLUDED.segreto_cifrato, vincola = EXCLUDED.vincola, "
            "provato_ok = EXCLUDED.provato_ok, provato_il = now(), impostato_da = EXCLUDED.impostato_da, updated_at = now()",
            guild_id, endpoint, regione, bucket, chiave_cifrata, segreto_cifrato, vincola, provato_ok, impostato_da)

    async def conta_oggetti_s3(self, guild_id: int) -> int:
        """Gli oggetti caricati nello spazio S3 del server e non ancora cancellati dal giro di pulizia."""
        return int(await self._pool.fetchval(
            "SELECT count(*) FROM ac_oggetti o JOIN tornei t ON t.id = o.torneo_id WHERE t.guild_id = $1 AND o.dove = 's3' AND o.stato <> 'firmato'", guild_id))

    async def togli_spazio(self, guild_id: int) -> bool:
        return (await self._pool.execute("DELETE FROM tornei_spazi WHERE guild_id = $1", guild_id)).endswith(" 1")

    async def oggetto(self, match_id: int, user_id: int, numero: int):
        return await self._pool.fetchrow("SELECT * FROM ac_oggetti WHERE match_id = $1 AND user_id = $2 AND numero = $3", match_id, user_id, numero)

    async def oggetti_giocatore(self, match_id: int, user_id: int, limite: int = 200):
        return await self._pool.fetch("SELECT * FROM ac_oggetti WHERE match_id = $1 AND user_id = $2 ORDER BY numero LIMIT $3", match_id, user_id, limite)

    async def prenota_oggetto(self, match_id: int, user_id: int, numero: int, torneo_id: int, dove: str, chiave: str, byte: int, sha256: str) -> bool:
        """Registra dove andrà il pezzo. Un pezzo già verificato non si riscrive mai (False); uno solo firmato o caricato sì."""
        esito = await self._pool.execute(
            "INSERT INTO ac_oggetti (match_id, user_id, numero, torneo_id, dove, chiave, byte, sha256) VALUES ($1,$2,$3,$4,$5,$6,$7,$8) "
            "ON CONFLICT (match_id, user_id, numero) DO UPDATE SET dove = EXCLUDED.dove, chiave = EXCLUDED.chiave, byte = EXCLUDED.byte, "
            "sha256 = EXCLUDED.sha256, stato = 'firmato', sha_reale = '', created_at = now() WHERE ac_oggetti.stato <> 'verificato'",
            match_id, user_id, numero, torneo_id, dove, chiave, byte, sha256)
        return esito.endswith(" 1")

    async def segna_oggetto(self, match_id: int, user_id: int, numero: int, stato: str, sha_reale: str) -> None:
        await self._pool.execute("UPDATE ac_oggetti SET stato = $4, sha_reale = $5 WHERE match_id = $1 AND user_id = $2 AND numero = $3",
                                 match_id, user_id, numero, stato, sha_reale)

    async def byte_ripiego(self, torneo_id: int) -> int:
        """Quanto occupano (o occuperanno) i pezzi tenuti sul nostro server per quel torneo."""
        return int(await self._pool.fetchval("SELECT COALESCE(sum(byte), 0) FROM ac_oggetti WHERE torneo_id = $1 AND dove = 'ripiego'", torneo_id))

    async def oggetti_da_cancellare(self, limite: int = 100):
        """Gli oggetti dei tornei chiusi la cui finestra di revisione è finita."""
        return await self._pool.fetch(
            "SELECT o.*, t.guild_id FROM ac_oggetti o JOIN tornei t ON t.id = o.torneo_id "
            "WHERE t.stato = 'chiuso' AND t.chiuso_il + make_interval(days => t.revisione_giorni) <= now() ORDER BY o.created_at LIMIT $1", limite)

    async def togli_oggetto(self, match_id: int, user_id: int, numero: int) -> None:
        await self._pool.execute("DELETE FROM ac_oggetti WHERE match_id = $1 AND user_id = $2 AND numero = $3", match_id, user_id, numero)


def _get_pool():
    from core.database import db

    return db.pool


tornei_repo = TorneiRepository(pool_provider=_get_pool)
