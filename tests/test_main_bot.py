"""
tests/test_main_bot.py
=========================
main.py non aveva NESSUN test — vuoto scoperto mentre si modificava
il file per aggiungere on_error (SPEC.md §1.6). Colmato qui, non
solo per la parte nuova.
"""

import discord
import logging
import pytest

from main import _elenco_intent_attivi, iYokaiBot


def test_iyokaibot_si_istanzia_senza_eccezioni():
    bot = iYokaiBot()
    assert bot.intents.members is True
    # R4: il contenuto dei messaggi serve ad AutoMod, trascrizioni,
    # spam-trap, mirror del backup e log dei messaggi.
    assert bot.intents.message_content is True
    # L'error handler dei comandi slash deve risultare registrato.
    assert bot.tree.on_error is not None
    # Il dizionario di cooldown per on_error parte vuoto.
    assert bot._last_error_alert_at == {}


def test_iyokaibot_ha_allowed_mentions_sicuro_di_default():
    # SEC-7: nessun testo esterno (titoli RSS, payload webhook,
    # nome di un server) deve poter pingare @everyone/@here o un
    # ruolo intero solo perché finisce nel testo di un messaggio.
    # I ping ai singoli utenti restano permessi (conferme, DM).
    bot = iYokaiBot()
    am = bot.allowed_mentions
    assert am.everyone is False
    assert am.roles is False
    assert am.users is True
    assert am.replied_user is False


def test_setup_logging_scrive_davvero_un_file_json_valido():
    # Integrazione reale, non solo unit test del formatter isolato
    # (già in tests/test_json_log_formatter.py): chiama la funzione
    # vera di main.py, logga qualcosa con un logger qualsiasi, e
    # legge il file JSON scritto su disco.
    import json
    from pathlib import Path
    from main import setup_logging

    setup_logging()

    logger_di_prova = logging.getLogger("test.setup_logging.integrazione")
    marcatore = "marcatore-unico-9f3a21"
    logger_di_prova.info("riga di prova con marcatore %s", marcatore)

    # Forza lo scaricamento su disco di tutti gli handler del file
    # (RotatingFileHandler bufferizza a livello di sistema operativo,
    # non serve altro, ma flush esplicito non fa mai male in un test).
    from core.log_coda import ferma_log_in_coda

    ferma_log_in_coda()  # la riga passa da una coda con un thread: si aspetta che sia scritta prima di leggere il file
    for handler in logging.getLogger().handlers:
        handler.flush()

    log_path = Path(__file__).parent.parent / "logs" / "iyokai.log"
    assert log_path.exists()

    contenuto = log_path.read_text(encoding="utf-8")
    righe_con_marcatore = [r for r in contenuto.splitlines() if marcatore in r]
    assert len(righe_con_marcatore) >= 1

    parsed = json.loads(righe_con_marcatore[-1])
    assert parsed["message"] == f"riga di prova con marcatore {marcatore}"
    assert parsed["logger"] == "test.setup_logging.integrazione"


class _FakeUser:
    def __init__(self) -> None:
        self.sent_messages: list[str] = []

    async def send(self, content: str) -> None:
        self.sent_messages.append(content)


@pytest.mark.asyncio
async def test_on_error_logga_e_avvisa_owner_al_primo_errore(monkeypatch):
    bot = iYokaiBot()
    fake_owner = _FakeUser()

    async def fake_fetch_user(user_id):
        return fake_owner

    monkeypatch.setattr(bot, "fetch_user", fake_fetch_user)

    try:
        raise RuntimeError("errore di prova")
    except RuntimeError:
        # on_error va chiamato DA DENTRO un blocco except, esattamente
        # come fa discord.py stesso — altrimenti sys.exc_info() non
        # avrebbe nulla da loggare (vedi commento in main.py).
        await bot.on_error("test_event")

    assert len(fake_owner.sent_messages) == 1
    assert "test_event" in fake_owner.sent_messages[0]


@pytest.mark.asyncio
async def test_on_error_rispetta_il_cooldown_tra_due_chiamate_ravvicinate(monkeypatch):
    bot = iYokaiBot()
    fake_owner = _FakeUser()

    async def fake_fetch_user(user_id):
        return fake_owner

    monkeypatch.setattr(bot, "fetch_user", fake_fetch_user)

    try:
        raise RuntimeError("primo errore")
    except RuntimeError:
        await bot.on_error("test_event")

    try:
        raise RuntimeError("secondo errore, subito dopo")
    except RuntimeError:
        await bot.on_error("test_event")

    # Il secondo errore è troppo ravvicinato al primo: un solo DM,
    # non due — è esattamente il cooldown che dovrebbe prevenire lo
    # spam durante un evento che fallisce ripetutamente in poco tempo.
    assert len(fake_owner.sent_messages) == 1


@pytest.mark.asyncio
async def test_on_error_eventi_diversi_hanno_cooldown_indipendenti(monkeypatch):
    bot = iYokaiBot()
    fake_owner = _FakeUser()

    async def fake_fetch_user(user_id):
        return fake_owner

    monkeypatch.setattr(bot, "fetch_user", fake_fetch_user)

    try:
        raise RuntimeError("errore in on_message")
    except RuntimeError:
        await bot.on_error("on_message")

    try:
        raise RuntimeError("errore in on_member_join")
    except RuntimeError:
        await bot.on_error("on_member_join")

    # Due event_method diversi: entrambi devono generare un alert,
    # il cooldown dell'uno non deve silenziare l'altro.
    assert len(fake_owner.sent_messages) == 2


class _FakePermissions:
    def __init__(self, send_messages: bool) -> None:
        self.send_messages = send_messages


class _FakeHTTPResponse:
    status = 500
    reason = "Internal Server Error"


class _FakeChannel:
    def __init__(self, name: str, can_send: bool, fail_on_send: bool = False) -> None:
        self.name = name
        self._can_send = can_send
        self._fail_on_send = fail_on_send
        self.sent_embeds: list = []

    def permissions_for(self, member) -> _FakePermissions:
        return _FakePermissions(send_messages=self._can_send)

    async def send(self, embed=None) -> None:
        if self._fail_on_send:
            raise discord.HTTPException(response=_FakeHTTPResponse(), message="errore simulato")
        self.sent_embeds.append(embed)


class _FakeOwner:
    def __init__(self) -> None:
        self.sent_embeds: list = []

    async def send(self, embed=None) -> None:
        self.sent_embeds.append(embed)


class _FakeGuildForWelcome:
    def __init__(
        self,
        system_channel=None,
        text_channels=None,
        owner=None,
        owner_fetch_result=None,
    ) -> None:
        self.id = 100
        self.name = "Server di prova"
        self.system_channel = system_channel
        self.text_channels = text_channels or []
        self.me = object()
        self.owner = owner
        self.owner_id = 999
        self._owner_fetch_result = owner_fetch_result

    async def fetch_member(self, member_id: int):
        if self._owner_fetch_result is None:
            raise discord.HTTPException(response=_FakeHTTPResponse(), message="non trovato")
        return self._owner_fetch_result


@pytest.mark.asyncio
async def test_welcome_usa_system_channel_quando_disponibile():
    bot = iYokaiBot()
    system = _FakeChannel("generale", can_send=True)
    guild = _FakeGuildForWelcome(system_channel=system, text_channels=[system])

    await bot._send_welcome_message(guild)

    assert len(system.sent_embeds) == 1


@pytest.mark.asyncio
async def test_welcome_usa_primo_canale_scrivibile_senza_system_channel():
    bot = iYokaiBot()
    non_scrivibile = _FakeChannel("annunci", can_send=False)
    scrivibile = _FakeChannel("chat", can_send=True)
    guild = _FakeGuildForWelcome(
        system_channel=None, text_channels=[non_scrivibile, scrivibile]
    )

    await bot._send_welcome_message(guild)

    assert len(scrivibile.sent_embeds) == 1
    assert len(non_scrivibile.sent_embeds) == 0


@pytest.mark.asyncio
async def test_welcome_system_channel_fallisce_ricade_sul_canale_scrivibile():
    bot = iYokaiBot()
    system_che_fallisce = _FakeChannel("generale", can_send=True, fail_on_send=True)
    scrivibile = _FakeChannel("chat", can_send=True)
    guild = _FakeGuildForWelcome(
        system_channel=system_che_fallisce,
        text_channels=[system_che_fallisce, scrivibile],
    )

    await bot._send_welcome_message(guild)

    assert len(scrivibile.sent_embeds) == 1


@pytest.mark.asyncio
async def test_welcome_nessun_canale_ricade_su_dm_owner_gia_in_cache():
    bot = iYokaiBot()
    owner = _FakeOwner()
    guild = _FakeGuildForWelcome(system_channel=None, text_channels=[], owner=owner)

    await bot._send_welcome_message(guild)

    assert len(owner.sent_embeds) == 1


@pytest.mark.asyncio
async def test_welcome_owner_non_in_cache_viene_recuperato_con_fetch():
    bot = iYokaiBot()
    owner_recuperato = _FakeOwner()
    guild = _FakeGuildForWelcome(
        system_channel=None,
        text_channels=[],
        owner=None,  # non in cache
        owner_fetch_result=owner_recuperato,
    )

    await bot._send_welcome_message(guild)

    assert len(owner_recuperato.sent_embeds) == 1


@pytest.mark.asyncio
async def test_welcome_fallimento_completo_non_solleva_eccezioni():
    # Nessun canale, nessun owner recuperabile: la catena si esaurisce,
    # ma il metodo deve concludersi normalmente (loggando un avviso),
    # non propagare un'eccezione che romperebbe on_guild_join.
    bot = iYokaiBot()
    guild = _FakeGuildForWelcome(
        system_channel=None, text_channels=[], owner=None, owner_fetch_result=None
    )

    await bot._send_welcome_message(guild)  # non deve sollevare eccezioni


@pytest.mark.asyncio
async def test_send_embed_with_fallback_restituisce_true_su_successo():
    # Il valore di ritorno non era mai stato testato direttamente:
    # _send_welcome_message (che chiamava questa stessa logica prima
    # dell'estrazione) non lo usava. /owner announce (SPEC.md §17.7)
    # ne ha bisogno per contare quanti server ha davvero raggiunto.
    bot = iYokaiBot()
    system = _FakeChannel("generale", can_send=True)
    guild = _FakeGuildForWelcome(system_channel=system, text_channels=[system])

    risultato = await bot._send_embed_with_fallback(guild, discord.Embed(title="Test"))

    assert risultato is True


@pytest.mark.asyncio
async def test_send_embed_with_fallback_restituisce_false_su_fallimento_completo():
    bot = iYokaiBot()
    guild = _FakeGuildForWelcome(
        system_channel=None, text_channels=[], owner=None, owner_fetch_result=None
    )

    risultato = await bot._send_embed_with_fallback(guild, discord.Embed(title="Test"))

    assert risultato is False


class _FakeGuildForBlacklistCheck(_FakeGuildForWelcome):
    """Estende la fake guild già usata per il welcome message (ha già
    tutti gli attributi che _send_welcome_message si aspetta), solo
    con .leave() e un ID parametrizzabile in più."""

    def __init__(self, guild_id: int) -> None:
        super().__init__(system_channel=None, text_channels=[], owner=None, owner_fetch_result=None)
        self.id = guild_id
        self.left = False

    async def leave(self) -> None:
        self.left = True


def _collega_singleton_per_test(monkeypatch, database):
    import main as main_module
    from core.repositories.blacklist_repo import BlacklistRepository

    monkeypatch.setattr(main_module, "db", database)
    monkeypatch.setattr(
        main_module, "blacklist_repo", BlacklistRepository(pool_provider=lambda: database.pool)
    )
    from core.repositories.guild_presence_repo import GuildPresenceRepository

    monkeypatch.setattr(
        main_module, "guild_presence_repo", GuildPresenceRepository(pool_provider=lambda: database.pool)
    )


class _FakeCreatorSideGuildPerTest:
    def __init__(self) -> None:
        self.chiamate_edit: list[dict] = []
        self.leave_chiamato = False

    async def edit(self, **kwargs) -> None:
        self.chiamate_edit.append(kwargs)

    async def leave(self) -> None:
        self.leave_chiamato = True


class _FakeCreatorClientPerTest:
    def __init__(self, guild_lato_creator) -> None:
        self._guild_lato_creator = guild_lato_creator

    def get_guild(self, guild_id: int):
        return self._guild_lato_creator


@pytest.mark.asyncio
async def test_on_guild_join_server_atteso_da_backup_job_viene_finalizzato_non_come_nuovo(
    monkeypatch,
):
    from core.database import Database
    from core.repositories.backup_repo import BackupRepository

    database = Database()
    await database.connect()
    try:
        await database.run_migrations()
        guild_id = 600000003
        await database.pool.execute("DELETE FROM guild_config WHERE guild_id = $1", guild_id)
        await database.pool.execute("DELETE FROM backup_jobs")

        _collega_singleton_per_test(monkeypatch, database)
        import main as main_module

        repo_di_test = BackupRepository(pool_provider=lambda: database.pool)
        monkeypatch.setattr(main_module, "backup_repo", repo_di_test)

        job_id = await repo_di_test.enqueue_linked_job(1, guild_id)
        await repo_di_test.mark_running(job_id)

        bot = iYokaiBot()
        guild_lato_creator = _FakeCreatorSideGuildPerTest()
        bot.backup_creator_client = _FakeCreatorClientPerTest(guild_lato_creator)

        guild = _FakeGuildForBlacklistCheck(guild_id)

        await bot.on_guild_join(guild)

        # Un server di backup passa dai controlli come tutti (configurazione e
        # presenza registrate), ma non riceve il benvenuto.
        riga = await database.pool.fetchrow(
            "SELECT 1 FROM guild_config WHERE guild_id = $1", guild_id
        )
        assert riga is not None

        # D8: il Creator resta (tiene il backup aggiornato), nessuna cessione.
        assert guild_lato_creator.leave_chiamato is False
        job = await repo_di_test.get_job(job_id)
        assert job.status == "running"
    finally:
        await database.pool.execute("DELETE FROM guild_config WHERE guild_id = 600000003")
        await database.pool.execute("DELETE FROM backup_jobs")
        await database.close()


@pytest.mark.asyncio
async def test_on_guild_join_esce_subito_se_il_server_e_in_blacklist(monkeypatch):
    from core.database import Database

    database = Database()
    await database.connect()
    try:
        await database.run_migrations()
        guild_id = 600000001
        await database.pool.execute(
            "DELETE FROM guild_blacklist WHERE guild_id = $1", guild_id
        )
        await database.pool.execute(
            "DELETE FROM guild_config WHERE guild_id = $1", guild_id
        )
        await database.pool.execute(
            "INSERT INTO guild_blacklist (guild_id, added_by) VALUES ($1, $2)",
            guild_id,
            1,
        )

        _collega_singleton_per_test(monkeypatch, database)

        bot = iYokaiBot()
        guild = _FakeGuildForBlacklistCheck(guild_id)

        await bot.on_guild_join(guild)

        assert guild.left is True
        # ensure_guild_exists NON deve essere stato chiamato: non ha
        # senso configurare un server che il bot sta per abbandonare.
        riga = await database.pool.fetchrow(
            "SELECT 1 FROM guild_config WHERE guild_id = $1", guild_id
        )
        assert riga is None
    finally:
        await database.pool.execute(
            "DELETE FROM guild_blacklist WHERE guild_id = 600000001"
        )
        await database.pool.execute(
            "DELETE FROM guild_config WHERE guild_id = 600000001"
        )
        await database.close()


@pytest.mark.asyncio
async def test_on_guild_join_server_non_bloccato_procede_normalmente(monkeypatch):
    from core.database import Database

    database = Database()
    await database.connect()
    try:
        await database.run_migrations()
        guild_id = 600000002
        await database.pool.execute(
            "DELETE FROM guild_config WHERE guild_id = $1", guild_id
        )

        _collega_singleton_per_test(monkeypatch, database)

        bot = iYokaiBot()
        guild = _FakeGuildForBlacklistCheck(guild_id)

        await bot.on_guild_join(guild)

        assert guild.left is False
        riga = await database.pool.fetchrow(
            "SELECT 1 FROM guild_config WHERE guild_id = $1", guild_id
        )
        assert riga is not None
    finally:
        await database.pool.execute(
            "DELETE FROM guild_config WHERE guild_id = 600000002"
        )
        await database.close()


class TestElencoIntentAttivi:
    """#36 (parte R0): il log di avvio deve mostrare gli intent
    VERAMENTE attivi, non un elenco fisso scritto a mano — così un
    disallineamento tra codice e Developer Portal si nota subito."""

    def test_elenca_solo_gli_intent_veramente_attivi(self):
        intents = discord.Intents.none()
        intents.guilds = True
        intents.members = True

        client = discord.Client(intents=intents)

        risultato = _elenco_intent_attivi(client)

        assert "guilds" in risultato
        assert "members" in risultato
        assert "message_content" not in risultato
        assert "presences" not in risultato

    def test_bot_principale_mostra_members_e_message_content(self):
        bot = iYokaiBot()

        risultato = _elenco_intent_attivi(bot)

        assert "members" in risultato
        assert "message_content" in risultato


def test_intent_presenze_solo_con_l_interruttore_dello_stato(monkeypatch):
    """AMD-018 (D63): spento di base il bot non chiede le presenze; acceso le chiede, o la regola «stato» non vede nulla."""
    monkeypatch.delenv("AUTOMOD_STATO_ATTIVO", raising=False)
    assert iYokaiBot().intents.presences is False
    monkeypatch.setenv("AUTOMOD_STATO_ATTIVO", "1")
    assert iYokaiBot().intents.presences is True
