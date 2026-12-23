"""
core/backup/copia_server_logic.py
=================================
La copia di UN server in due file cifrati: i suoi dati nel database (impostazioni, livelli, economia, casi, risposte automatiche...) e il
server Discord (ruoli, canali, emoji, ban, membri). Qui: creazione, apertura e ripristino dei dati. Se ruoli e canali sono stati rifatti
hanno ID nuovi: nel ripristino si traducono per nome, così le impostazioni tornano a puntare a quelli giusti.
Restano fuori (vedi `inclusa`): i dati che scadono, i segreti, gli indirizzi IP, l'anticheat, il premium e ciò che è in corso.
Funzioni coperte: SPEC D.22 (D234)
Dipende da: core/base/data_registry.py, core/base/copie_db_logic.py
"""

from __future__ import annotations

import datetime as dt
import graphlib
import gzip
import io
import json
import re
from dataclasses import dataclass, field

import asyncpg

from core import copie_db_logic
from core.copie_db_logic import CopiaRotta
from core.data_registry import REGISTRO, UTENTE_CANCELLATO, TabellaDati, tabella

VERSIONE = 1
LOTTO = 500
_ID = re.compile(r"(?<!\d)\d{17,20}(?!\d)")
MAX_BYTE = 80 * 1024 * 1024  # file compresso: 10 allegati in un messaggio solo

# Famiglie che non escono mai dal database, anche se domani nasce una tabella nuova.
PREFISSI_FUORI = (
    "ac_", "tornei", "verify_", "premium_", "piani_", "guild_premium_", "rete_", "global_ban_", "backup_", "restore_", "telefono_",
    "ai_", "nsfw_", "giveaway", "lockdown_", "spam_trap_", "web_panel_", "whitelabel_", "voto_", "odio_", "immagini_trappola",
)
# Eccezioni alle famiglie qui sopra: impostazioni e contenuti del server, senza segreti.
DENTRO = frozenset({
    "verify_config", "verify_whitelist", "lockdown_config", "spam_trap_config", "giveaway_templates", "giveaway_opzioni",
    "web_panel_ruoli", "voto_impostazioni", "ai_conoscenza", "ai_personaggi", "ai_misteri", "ai_spiriti", "ai_frammenti",
    "ai_traduzione_canali",
})
FUORI = frozenset({
    # segreti: token, webhook, chiavi di altri servizi
    "custom_webhooks", "log_webhooks", "ticket_integrazioni", "ticket_drive", "command_permission_tokens",
    # in corso adesso: rimetterlo com'era farebbe ripartire cose già finite
    "anti_raid_lockdown", "automod_last_synced", "moderation_quarantena", "moderation_shadowban", "modmail_threads", "ticket_riserva", "voice_temp_channels", "music_sessions",
    "richieste_azzeramento", "config_orfani", "slash_server_stato", "everyone_invii", "log_istantanee_righe", "moderation_archivio_utente",
    "eventi_iscritti", "sondaggi_voti", "sondaggi_pesi", "twitch_eventi_creati", "clip_condivisioni", "custom_command_requests",
    "leveling_copie_righe", "leveling_copie_attivita", "economia_mercato_offerte", "copie_server", "module_subscriptions",
})
# Si aggiunge ciò che manca, senza toccare ciò che c'è: storici, contatori e ciò che segna «già annunciato».
SOLO_AGGIUNTA = frozenset({
    "moderation_cases", "moderation_case_counters", "moderation_notes", "tickets", "ticket_counters", "ticket_questionario_risposte",
    "ticket_etichette_assegnate", "ticket_automazioni_eseguite", "shop_purchases", "leveling_levelup_log", "economia_registro_conf",
    "feed_subscriptions", "twitch_subscriptions", "youtube_subscriptions", "kick_subscriptions", "picarto_subscriptions", "alert_options",
    "monthly_winners_config", "clan_leaderboard_config", "top_settimanale_conf", "log_forum_viste", "log_forum_post",
})
# Figlie di tabelle che si svuotano: andrebbero via con la madre. Si mettono da parte e si rimettono alla fine (quelle ancora valide).
DA_PARTE = ("clan_treasury_ledger", "form_responses", "ai_standard_allegati", "ticket_riserva", "ticket_etichette_assegnate",
            "ticket_automazioni_eseguite")


def inclusa(t: TabellaDati) -> bool:
    """Una tabella va nella copia se è del server, non scade e non è tra quelle riservate."""
    if not (t.colonna_server or t.filtro_server) or t.nome in FUORI:
        return False
    if t.nome in DENTRO:
        return True
    return t.server == "cancella" and t.scadenza is None and t.gestita_da is None and not t.nome.startswith(PREFISSI_FUORI)


def tabelle_incluse() -> tuple[TabellaDati, ...]:
    """Nell'ordine del registro: le figlie prima delle madri."""
    return tuple(t for t in REGISTRO if inclusa(t))


def _filtro(t: TabellaDati) -> str:
    return t.filtro_server or f"{t.colonna_server} = $1"


@dataclass(frozen=True)
class Aperta:
    origine: int                                   # il server da cui viene
    creata: dt.datetime
    nomi: dict[int, list]                          # ID di ruoli e canali di allora -> [tipo, nome]
    righe: dict[str, list[dict]] = field(default_factory=dict)


def _chiudi(gz: io.BytesIO, chiave: str) -> bytes:
    gz.seek(0)
    uscita = io.BytesIO()
    copie_db_logic.cifra(gz, uscita, chiave)
    return uscita.getvalue()


def cifra_json(dati: dict, chiave: str) -> bytes:
    """Il file del server Discord (ruoli, canali...)."""
    return _chiudi(io.BytesIO(gzip.compress(json.dumps(dati, ensure_ascii=False).encode(), mtime=0)), chiave)


def apri_json(dati: bytes, chiave: str) -> dict:
    return json.loads(gzip.decompress(b"".join(copie_db_logic.decifra(io.BytesIO(dati), chiave))))


async def crea(pool, guild_id: int, chiave: str, adesso: dt.datetime, nomi: dict[int, list] | None = None) -> tuple[bytes, int]:
    """Il file con i dati del server, letti tutti nello stesso istante, e quante righe contiene."""
    compresso, righe = io.BytesIO(), 0
    async with pool.acquire() as conn:
        esistenti = {r["tablename"] for r in await conn.fetch("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")}
        with gzip.GzipFile(fileobj=compresso, mode="wb", mtime=0) as f:
            f.write(json.dumps({"versione": VERSIONE, "server": guild_id, "creata": adesso.isoformat(), "nomi": nomi or {}}).encode() + b"\n")
            async with conn.transaction(isolation="repeatable_read", readonly=True):
                for t in tabelle_incluse():
                    if t.nome not in esistenti:
                        continue
                    # Nomi e filtri vengono dal registro, mai dall'utente.
                    sql = f"SELECT to_jsonb({t.nome})::text FROM {t.nome} WHERE {_filtro(t)} ORDER BY 1"  # nosec B608
                    async for r in conn.cursor(sql, guild_id, prefetch=LOTTO):
                        f.write(json.dumps(t.nome).encode() + b"\t" + r[0].encode() + b"\n")
                        righe += 1
                        if compresso.tell() > MAX_BYTE:
                            raise CopiaRotta("i dati del server sono troppi per un messaggio di Discord")
    return _chiudi(compresso, chiave), righe


def apri(dati: bytes, chiave: str) -> Aperta:
    """Solleva CopiaRotta se il file è rovinato o non è nostro."""
    chiaro = b"".join(copie_db_logic.decifra(io.BytesIO(dati), chiave))
    righe: dict[str, list[dict]] = {}
    with gzip.GzipFile(fileobj=io.BytesIO(chiaro)) as f:
        testa = json.loads(f.readline())
        if testa["versione"] != VERSIONE:
            raise CopiaRotta("copia di un'altra versione")
        for linea in f:
            nome, _, riga = linea.partition(b"\t")
            righe.setdefault(json.loads(nome), []).append(json.loads(riga))
    return Aperta(testa["server"], dt.datetime.fromisoformat(testa["creata"]), {int(k): v for k, v in testa["nomi"].items()}, righe)


def mappa_nuovi(vecchi: dict[int, list], attuali: dict[int, list]) -> dict[int, int]:
    """ID vecchio -> nuovo per ruoli e canali rifatti con lo stesso nome e tipo. Quelli che esistono ancora non cambiano."""
    per_nome = {tuple(v): k for k, v in attuali.items()}
    return {vecchio: per_nome[tuple(v)] for vecchio, v in vecchi.items() if vecchio not in attuali and tuple(v) in per_nome}


def traduci(valore, mappa: dict[int, int]):
    """Cambia gli ID ovunque siano: numeri, testi («<#123>»), elenchi e chiavi di impostazioni."""
    if isinstance(valore, bool) or valore is None:
        return valore
    if isinstance(valore, int):
        return mappa.get(valore, valore)
    if isinstance(valore, str):
        return _ID.sub(lambda m: str(mappa.get(int(m[0]), m[0])), valore)
    if isinstance(valore, list):
        return [traduci(v, mappa) for v in valore]
    if isinstance(valore, dict):
        return {traduci(k, mappa): traduci(v, mappa) for k, v in valore.items()}
    return valore


def _senza_cancellati(t: TabellaDati, righe: list[dict], cancellati: set[int]) -> list[dict]:
    """Chi ha chiesto di cancellare i suoi dati dopo la copia non deve tornare con il ripristino."""
    buone = []
    for r in righe:
        if t.utente != "conserva" and any(r.get(c) in cancellati for c in t.colonne_utente):
            continue
        buone.append(r | {c: UTENTE_CANCELLATO for c in t.attori_da_azzerare() if r.get(c) in cancellati})
    return buone


# Nelle query composte (nosec B608) i nomi di tabella, le colonne e i filtri vengono dal registro e dallo schema, mai da chi usa il bot.
async def _inserisci(conn, nome: str, colonne: list[str], righe: list[dict]) -> int:
    """Un lotto; se una riga non può entrare (per esempio un nome preso da un altro server) si salta solo quella."""
    elenco = ", ".join(f'"{c}"' for c in colonne)
    sql = (f"INSERT INTO {nome} ({elenco}) OVERRIDING SYSTEM VALUE SELECT {elenco} "  # nosec B608
           f"FROM jsonb_populate_recordset(NULL::{nome}, $1::text::jsonb) ON CONFLICT DO NOTHING")
    try:
        async with conn.transaction():
            return int((await conn.execute(sql, json.dumps(righe))).split()[-1])
    except asyncpg.IntegrityConstraintViolationError:
        if len(righe) == 1:
            return 0
        meta = len(righe) // 2
        return await _inserisci(conn, nome, colonne, righe[:meta]) + await _inserisci(conn, nome, colonne, righe[meta:])


async def _madri_prima(conn, nomi: set[str]) -> list[str]:
    """Le tabelle in ordine di inserimento: una riga figlia vuole già la sua madre."""
    legami: dict[str, set[str]] = {n: set() for n in nomi}
    for r in await conn.fetch("SELECT conrelid::regclass::text AS figlia, confrelid::regclass::text AS madre FROM pg_constraint WHERE contype = 'f'"):
        if r["figlia"] in nomi and r["madre"] in nomi and r["figlia"] != r["madre"]:
            legami[r["figlia"]].add(r["madre"])
    return list(graphlib.TopologicalSorter(legami).static_order())


async def _righe(conn, nome: str, guild_id: int) -> list[dict]:
    return [json.loads(r[0]) for r in await conn.fetch(
        f"SELECT to_jsonb({nome})::text FROM {nome} WHERE {_filtro(tabella(nome))}", guild_id)]  # nosec B608


async def ripristina(pool, guild_id: int, copia: Aperta, mappa: dict[int, int] | None = None) -> tuple[int, int]:
    """
    Riporta i dati del server a com'erano nella copia, in una transazione sola: o tutto o niente. Le tabelle riservate non si toccano;
    gli storici (casi, ticket) si completano e basta. Se `guild_id` è un server nuovo, i dati si spostano lì dal vecchio.
    Torna (righe rimesse, righe della copia).
    """
    creata, spostato = copia.creata, guild_id != copia.origine
    mappa = {**(mappa or {}), **({copia.origine: guild_id} if spostato else {})}
    righe = {nome: traduci(elenco, mappa) for nome, elenco in copia.righe.items()} if mappa else copia.righe
    incluse = {t.nome: t for t in tabelle_incluse()}
    async with pool.acquire() as conn, conn.transaction():
        await conn.execute("SELECT pg_advisory_xact_lock(hashtextextended('copia_server', $1))", guild_id)
        cancellati = {r["user_id"] for r in await conn.fetch(
            "SELECT DISTINCT user_id FROM data_deletion_requests WHERE stato = 'eseguita' AND deciso_il >= $1", creata)}
        colonne: dict[str, list[str]] = {}
        for r in await conn.fetch("SELECT table_name, column_name FROM information_schema.columns WHERE table_schema = 'public' "
                                  "AND is_generated = 'NEVER' ORDER BY ordinal_position"):
            colonne.setdefault(r["table_name"], []).append(r["column_name"])

        async def rimetti(nome: str, elenco: list[dict]) -> int:
            fatte = 0
            for i in range(0, len(elenco), LOTTO):
                presenti = [c for c in colonne[nome] if c in elenco[i]]  # una colonna nata dopo la copia tiene il suo valore di base
                fatte += await _inserisci(conn, nome, presenti, elenco[i:i + LOTTO])
            return fatte

        ordine = await _madri_prima(conn, {n for n in incluse if n in colonne})
        da_parte = {n: await _righe(conn, n, guild_id) for n in DA_PARTE}
        for nome in reversed(ordine):
            if nome not in SOLO_AGGIUNTA:
                await conn.execute(f"DELETE FROM {nome} WHERE {_filtro(incluse[nome])}", guild_id)  # nosec B608
            if spostato:
                await conn.execute(f"DELETE FROM {nome} WHERE {_filtro(incluse[nome])}", copia.origine)  # nosec B608
        rimesse = 0
        for nome in ordine:
            rimesse += await rimetti(nome, _senza_cancellati(incluse[nome], righe.get(nome, []), cancellati))
        for nome, elenco in da_parte.items():
            await rimetti(nome, elenco)
    return rimesse, sum(map(len, righe.values()))
