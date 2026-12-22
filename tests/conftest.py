"""
tests/conftest.py
====================
Configurazione condivisa dei test. Due responsabilità:

1. Imposta variabili d'ambiente FITTIZIE prima che qualsiasi modulo
   del progetto venga importato. core/base/config.py valida tutto
   all'import (è la sua caratteristica principale, vedi quel file)
   quindi nei test serve popolare comunque tutte le variabili
   obbligatorie — con valori finti per Discord (non serve un vero
   bot online per testare la logica o il database), ma con un
   DATABASE_URL VERO che punta al database Postgres locale di test
   installato nel container.

2. Fornisce una fixture `db_pool` che apre/chiude un pool reale
   verso quel database per i test che ne hanno bisogno, e una
   fixture `clean_db` che pulisce le tabelle tra un test e l'altro
   così i test non si influenzano a vicenda.
"""

import os

# Deve avvenire PRIMA di ogni import da "core.*": core/base/config.py
# valida le variabili al momento dell'import del modulo stesso.
os.environ.setdefault("YOKAI_BOT_TOKEN", "test-token-fittizio")
os.environ.setdefault("YOKAI_CREATOR_TOKEN", "test-token-fittizio")
for i in range(1, 6):
    os.environ.setdefault(f"MUSIC_TOKEN_{i}", "test-token-fittizio")
os.environ.setdefault("NSFW_TOKEN", "test-token-fittizio")
os.environ.setdefault("OWNER_ID", "123456789")
os.environ.setdefault("MAIN_GUILD_ID", "987654321")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql://postgres:testpass@127.0.0.1:5432/iyokai_test",
)
# Con pytest-xdist (`-n 4`) ogni processo ha il suo database: iyokai_test_gw0, iyokai_test_gw1, …
_PROCESSO = os.environ.get("PYTEST_XDIST_WORKER", "")
if _PROCESSO:
    _base, _, _opzioni = os.environ["DATABASE_URL"].partition("?")
    if not _base.endswith(f"_{_PROCESSO}"):
        os.environ["DATABASE_URL"] = f"{_base}_{_PROCESSO}" + (f"?{_opzioni}" if _opzioni else "")
os.environ.setdefault("ENVIRONMENT", "development")
os.environ.setdefault("LINK_LISTE_ATTIVE", "nessuna")  # AMD-030: i test non scaricano le liste dei siti pericolosi

import asyncio

import aiohttp
import asyncpg
import pytest
import pytest_asyncio


def pytest_sessionstart(session):
    """Un processo di pytest-xdist crea il suo database, se manca. Senza xdist non fa niente."""
    if _PROCESSO:
        asyncio.run(_crea_database(os.environ["DATABASE_URL"]))


async def _crea_database(dsn: str) -> None:
    base, _, nome = dsn.partition("?")[0].rpartition("/")
    conn = await asyncpg.connect(f"{base}/postgres")
    try:
        if not await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", nome):
            await conn.execute(f'CREATE DATABASE "{nome}" TEMPLATE template0')
    except asyncpg.DuplicateDatabaseError:
        pass
    finally:
        await conn.close()


# Impronta dello schema dopo le ultime migrazioni di questo processo: se è uguale, le migrazioni non si rilanciano.
_SCHEMA_PRONTO: dict[str, tuple] = {}


async def _impronta_schema(conn) -> tuple:
    """Tabelle, indici, colonne, vincoli e migrazioni registrate: cambia se un test tocca lo schema."""
    if await conn.fetchval("SELECT to_regclass('public.schema_migrations')") is None:
        return ()
    return tuple(await conn.fetchrow(
        """
        SELECT
          (SELECT count(*) FROM pg_class WHERE relnamespace = 'public'::regnamespace),
          (SELECT sum(oid::bigint) FROM pg_class WHERE relnamespace = 'public'::regnamespace),
          (SELECT count(*) FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid
            WHERE c.relnamespace = 'public'::regnamespace AND NOT a.attisdropped),
          (SELECT sum(hashtext(a.attname || a.atttypid || a.attnotnull || a.atthasdef)::bigint)
             FROM pg_attribute a JOIN pg_class c ON c.oid = a.attrelid
            WHERE c.relnamespace = 'public'::regnamespace AND NOT a.attisdropped),
          (SELECT sum(oid::bigint) FROM pg_constraint WHERE connamespace = 'public'::regnamespace),
          (SELECT sum(version) FROM schema_migrations)
        """
    ))


@pytest_asyncio.fixture
async def db_pool():
    """
    Pool reale, aperto e chiuso per ogni test che lo richiede.
    Scope "function" (default): ogni test parte con un pool pulito,
    niente stato condiviso accidentale tra test diversi.
    """
    pool = await asyncpg.create_pool(
        dsn=os.environ["DATABASE_URL"], min_size=1, max_size=3,
        server_settings={"synchronous_commit": "off"},  # dati di prova: non serve aspettare il disco
    )
    yield pool
    await pool.close()


@pytest_asyncio.fixture
async def clean_db(db_pool):
    """
    Applica le migration e SVUOTA le tabelle prima di ogni test.

    DB-1/#25: prima questa fixture duplicava a mano l'elenco di TUTTE
    le run_migrations() dei repository (una copia "tenuta in sync
    manualmente" con core/base/database.py, il problema che DB-1 doveva
    risolvere) e un elenco fisso di tabelle da svuotare. Ora chiama
    lo STESSO runner usato in produzione (core.migrations.
    run_all_migrations) e legge l'elenco delle tabelle da svuotare
    direttamente da information_schema — nessuna delle due liste va
    più aggiornata a mano quando si aggiunge un repository.
    """
    from core.migrations import run_all_migrations

    # Riusiamo lo stesso pool del test per le migration, invece di
    # farne aprire uno secondo al singleton: gli passiamo il pool
    # direttamente (run_all_migrations prende un pool, non il
    # singleton Database). Se lo schema è già quello lasciato
    # dall'ultima volta non c'è niente da applicare.
    dsn = os.environ["DATABASE_URL"]
    async with db_pool.acquire() as conn:
        pronto = _SCHEMA_PRONTO.get(dsn) == await _impronta_schema(conn)
    if not pronto:
        await run_all_migrations(db_pool)

    # Pulizia: TRUNCATE solo delle tabelle che hanno pagine su disco
    # (una tabella mai scritta, o già svuotata, pesa 0). Sono più di
    # 500: svuotarle tutte a ogni test costava più di un secondo.
    # schema_migrations resta ESCLUSA apposta: svuotarla farebbe
    # riapplicare ad ogni test le migrazioni numerate, che non sono
    # tutte sicure da rieseguire (a differenza delle run_migrations()
    # idempotenti di base).
    async with db_pool.acquire() as conn:
        righe = await conn.fetch(
            """
            SELECT relname FROM pg_class
            WHERE relnamespace = 'public'::regnamespace AND relkind = 'r'
              AND relname != 'schema_migrations' AND pg_relation_size(oid) > 0
            """
        )
        if righe:
            tabelle = ", ".join(f'"{riga["relname"]}"' for riga in righe)
            await conn.execute(f"TRUNCATE TABLE {tabelle} CASCADE")
        if not pronto:
            _SCHEMA_PRONTO[dsn] = await _impronta_schema(conn)

    # Le tabelle sono vuote: le copie in memoria del singleton (moduli e
    # impostazioni per server, M 14.9/14.10) non devono sopravvivere al test.
    from core.database import db as _db_singleton

    _db_singleton._modules_cache.clear()
    _db_singleton._settings_cache.clear()
    # Blocco C: anche le sospensioni dal gioco stanno in memoria per 30 secondi.
    from core import economia_sospensioni as _sospensioni

    _sospensioni.dimentica_tutto()

    yield db_pool


# ============================================================================
# RT-3 — Igiene della suite (PIANO_FIX.md).
#
# Modalità SOLO AVVISO: raccoglie, per ogni test, le aiohttp.ClientSession
# rimaste aperte e le eccezioni di task asyncio mai lette, e le stampa in
# un riepilogo a fine sessione — senza far fallire nessun test. Quando
# l'elenco sarà vuoto, questa fixture va resa bloccante (assert invece di
# solo warning) come richiesto dal piano.
# ============================================================================

@pytest.fixture(scope="session", autouse=True)
def _servizio_sandbox_di_prova(tmp_path_factory):
    """
    Il servizio `iyokai-sandbox` vero (core/immagini/immagini_servizio.py) in un thread, su un socket di prova: la sandbox
    e' obbligatoria e senza servizio ogni lavoro sui file degli utenti viene rifiutato. I worker sono processi veri.
    """
    import threading

    from core import immagini_sandbox as sb
    from core import immagini_servizio as servizio

    percorso = str(tmp_path_factory.mktemp("sbx") / "sock")
    quarantena = tmp_path_factory.mktemp("quarantena-di-prova")
    precedente_q = os.environ.get("IYOKAI_QUARANTENA_DIR")
    os.environ["IYOKAI_QUARANTENA_DIR"] = str(quarantena)
    anello = asyncio.new_event_loop()
    pronto = threading.Event()

    def corri():
        asyncio.set_event_loop(anello)
        anello.run_until_complete(servizio.serve(percorso))
        pronto.set()
        anello.run_forever()

    filo = threading.Thread(target=corri, daemon=True, name="sandbox-di-prova")
    filo.start()
    pronto.wait(10)
    precedente = os.environ.get(sb.VARIABILE_SOCKET)
    os.environ[sb.VARIABILE_SOCKET] = percorso
    yield percorso
    if precedente is None:
        os.environ.pop(sb.VARIABILE_SOCKET, None)
    else:
        os.environ[sb.VARIABILE_SOCKET] = precedente
    anello.call_soon_threadsafe(anello.stop)
    if precedente_q is None:
        os.environ.pop("IYOKAI_QUARANTENA_DIR", None)
    else:
        os.environ["IYOKAI_QUARANTENA_DIR"] = precedente_q


@pytest.fixture(autouse=True)
def _rete_isolata_di_prova(monkeypatch):
    """Nei test il processo ha la rete: si dichiara isolato il servizio di prova. I test del rifiuto lo rimettono com'e'."""
    from core import immagini_sandbox as sb

    monkeypatch.setattr(sb, "_interfacce_di_rete", lambda: ["lo"])


_SESSIONI_NON_CHIUSE_PER_TEST: dict[str, int] = {}
_ECCEZIONI_TASK_PER_TEST: dict[str, list[str]] = {}
_ClientSession_init_originale = aiohttp.ClientSession.__init__


@pytest.fixture(autouse=True)
def _nessun_messaggio_cancellato_residuo():
    """L'elenco in memoria dei messaggi cancellati di recente (core/log/message_log_logic.py) parte vuoto in ogni test."""
    from core.message_log_logic import cancellati_recenti

    cancellati_recenti._canali.clear()
    yield


@pytest.fixture(autouse=True)
def _registri_come_prima():
    """Il bot registrato per i limiti e i moduli premium aggiunti da un test (spesso finti) non passano al test dopo."""
    from core import piani
    from core.premium import registry

    bot, moduli = piani._bot_registrato, dict(registry._modules)
    accesi = {nome: m.is_premium_active for nome, m in moduli.items()}
    yield
    piani._bot_registrato, registry._modules = bot, moduli
    for nome, acceso in accesi.items():
        moduli[nome].is_premium_active = acceso


@pytest.fixture(autouse=True)
def _alert_live_senza_attese_residue():
    """Le attese dopo un invio fallito (core/alert/live_alert_flow.py) non passano da un test all'altro."""
    from core import live_alert_flow

    live_alert_flow._FALLITI.clear()
    yield
    live_alert_flow._FALLITI.clear()


@pytest.fixture(autouse=True)
async def _rt3_igiene_risorse(request):
    """
    Traccia le ClientSession aperte durante il singolo test e installa
    un exception handler sul loop del test per catturare le eccezioni
    di task mai lette (quelle che altrimenti finiscono solo nei log
    come "Task exception was never retrieved").
    """
    sessioni_create: list[aiohttp.ClientSession] = []

    def _init_tracciato(self, *args, **kwargs):
        _ClientSession_init_originale(self, *args, **kwargs)
        sessioni_create.append(self)

    aiohttp.ClientSession.__init__ = _init_tracciato

    eccezioni_catturate: list[str] = []
    loop = asyncio.get_running_loop()
    handler_originale = loop.get_exception_handler()

    def _handler_tracciato(loop, context):
        eccezioni_catturate.append(context.get("message", str(context)))
        if handler_originale is not None:
            handler_originale(loop, context)
        else:
            loop.default_exception_handler(context)

    loop.set_exception_handler(_handler_tracciato)

    try:
        yield
    finally:
        aiohttp.ClientSession.__init__ = _ClientSession_init_originale
        loop.set_exception_handler(handler_originale)

        non_chiuse = [s for s in sessioni_create if not s.closed]
        if non_chiuse:
            _SESSIONI_NON_CHIUSE_PER_TEST[request.node.nodeid] = len(non_chiuse)
        if eccezioni_catturate:
            _ECCEZIONI_TASK_PER_TEST[request.node.nodeid] = eccezioni_catturate


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    """RT-3: riepilogo a fine sessione, solo avviso (non fa fallire nulla)."""
    if _SESSIONI_NON_CHIUSE_PER_TEST:
        terminalreporter.section("RT-3: aiohttp.ClientSession non chiuse")
        for nodeid, conteggio in sorted(_SESSIONI_NON_CHIUSE_PER_TEST.items()):
            terminalreporter.write_line(f"  {nodeid}: {conteggio} sessione/i")

    if _ECCEZIONI_TASK_PER_TEST:
        terminalreporter.section("RT-3: eccezioni di task asyncio mai lette")
        for nodeid, messaggi in sorted(_ECCEZIONI_TASK_PER_TEST.items()):
            for messaggio in messaggi:
                terminalreporter.write_line(f"  {nodeid}: {messaggio}")


@pytest.fixture
def reset_premium_registry():
    """
    Fixture riusabile (NON autouse) per i test che devono osservare il
    PremiumRegistry isolato dalle registrazioni fatte dagli altri cog
    già importati nel processo di test. Salva lo stato attuale e lo
    ripristina dopo il test, invece di svuotarlo (svuotarlo romperebbe
    i test successivi nello stesso processo, che si aspettano i moduli
    reali già registrati).
    """
    from core.premium import registry

    stato_originale = dict(registry._modules)
    # I moduli sono oggetti condivisi: la copia del dizionario non basta,
    # va salvata anche la spunta "premium" di ciascuno.
    spunte_originali = {nome: m.is_premium_active for nome, m in stato_originale.items()}
    yield registry
    registry._modules = stato_originale
    for nome, modulo in stato_originale.items():
        modulo.is_premium_active = spunte_originali[nome]
