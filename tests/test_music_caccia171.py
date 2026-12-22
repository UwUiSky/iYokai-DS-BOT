"""
tests/test_music_caccia171.py
=============================
Correzioni della caccia alla musica (issue #171): bottoni del canale richieste con modalità DJ e voto,
nonstop con modalità DJ, e le altre voci della scheda MU1. Player finto, cog veri.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import cogs.music.request_channel as request_module
from cogs.music.request_channel import MusicRequestCog
from tests.test_music_controllo import _Persona, _prepara
from tests.test_music_queue_cmds import _player, _t
from tests.support.area import area


def _player_richieste(tracce=(), corrente=None):
    p = _player(list(tracce), corrente=corrente)
    p.paused, p.pause, p.stop = False, AsyncMock(), AsyncMock()
    return p


def _cog_richieste(musica, monkeypatch):
    monkeypatch.setattr(request_module, "music_request_repo", SimpleNamespace(set_voice_channel=AsyncMock()))
    cog = MusicRequestCog(SimpleNamespace(get_cog=lambda nome: musica, get_channel=lambda cid: None))
    cog.aggiorna = AsyncMock()
    return cog


# ---------------------------------------------------------------- voce 1
@pytest.mark.asyncio
@pytest.mark.parametrize("azione", ["pausa", "stop", "mescola", "ripeti"])
async def test_bottoni_con_modalita_dj_chiusi_ai_non_dj(monkeypatch, azione):
    player = _player_richieste([_t("a", 2)])
    _c, musica, i = _prepara(player, monkeypatch, {"music_dj_mode": True, "music_dj_role_id": 50})
    cog = _cog_richieste(musica, monkeypatch)
    await cog.premi(i, azione)
    player.pause.assert_not_called()
    player.stop.assert_not_called()
    assert player.queue.mode is None and len(player.queue) == 1
    assert "DJ" in i.response.inviati[0]


@pytest.mark.asyncio
async def test_bottone_pausa_per_il_dj(monkeypatch):
    player = _player_richieste([_t("a", 2)])
    _c, musica, i = _prepara(
        player, monkeypatch, {"music_dj_mode": True, "music_dj_role_id": 50}, utente=_Persona(1, ruoli=[50])
    )
    cog = _cog_richieste(musica, monkeypatch)
    await cog.premi(i, "pausa")
    player.pause.assert_awaited_once()


@pytest.mark.asyncio
async def test_bottone_salta_passa_dal_voto(monkeypatch):
    player = _player_richieste([_t("a", 2)], corrente=_t("in corso", 2))
    _c, musica, i = _prepara(player, monkeypatch)  # tre ascoltatori, utente non DJ e non richiedente
    cog = _cog_richieste(musica, monkeypatch)
    await cog.premi(i, "salta")
    player.skip.assert_not_called()  # un voto solo non basta
    assert i.response.inviati  # risposta del voto


@pytest.mark.asyncio
async def test_bottone_salta_chi_ha_messo_il_brano_salta(monkeypatch):
    player = _player_richieste([], corrente=_t("mio", 1))
    _c, musica, i = _prepara(player, monkeypatch)
    cog = _cog_richieste(musica, monkeypatch)
    await cog.premi(i, "salta")
    player.skip.assert_awaited_once()


# ---------------------------------------------------------------- voce 2
@pytest.mark.asyncio
@pytest.mark.parametrize("nome", ["nonstop_on", "nonstop_off"])
async def test_nonstop_con_modalita_dj_chiuso_ai_non_dj(monkeypatch, nome):
    player = _player_richieste([_t("a", 2)])
    player.is_nonstop = False
    _c, musica, i = _prepara(player, monkeypatch, {"music_dj_mode": True, "music_dj_role_id": 50})
    await getattr(musica, nome).callback(musica, i)
    assert player.is_nonstop is False and player.queue.mode is None
    assert "DJ" in i.response.inviati[0]


# ---------------------------------------------------------------- voce 3
async def _avvia_da_mondo(monkeypatch, url):
    """Lancia `/music radio` e preme la stazione `url`; restituisce le chiamate fatte a `accoda` (cog veri)."""
    import cogs.music.mondo as mondo
    from core.music_radio_mondo import PaginaStazioni, Stazione
    from tests.test_music_queue_cmds import _cog

    musica = _cog(_player([]), monkeypatch)
    musica.controlli_base = AsyncMock(return_value=True)
    chiamate = []

    async def accoda(guild, membro, query, rispondi, **kw):
        chiamate.append((query, kw))

    musica.accoda = accoda
    cog = mondo.MusicMondoCog(SimpleNamespace(get_cog=lambda n: musica))
    risposta = SimpleNamespace(defer=AsyncMock(), send_message=AsyncMock())
    seguito = SimpleNamespace(send=AsyncMock())
    inter = SimpleNamespace(guild=SimpleNamespace(id=1), user=SimpleNamespace(id=5), response=risposta, followup=seguito)
    monkeypatch.setattr(mondo, "lingua_interazione", AsyncMock(return_value="it"))
    monkeypatch.setattr(mondo, "testo_per", AsyncMock(return_value="x"))
    monkeypatch.setattr(
        mondo, "cerca_stazioni",
        AsyncMock(return_value=PaginaStazioni((Stazione("Radio", url, "it"),), False)),
    )
    await cog.radio.callback(cog, inter, "rock")
    vista = seguito.send.await_args.kwargs["view"]
    await vista._avvia(inter, Stazione("Radio", url, "it"))
    return musica, chiamate


@pytest.mark.asyncio
async def test_mondo_radio_arriva_a_lavalink_con_url_pubblico(monkeypatch):
    import wavelink

    url = "https://8.8.8.8/stream.mp3"  # IP pubblico scritto per esteso: nessun DNS
    musica, chiamate = await _avvia_da_mondo(monkeypatch, url)
    assert len(chiamate) == 1 and chiamate[0][0] == url
    trovata = [SimpleNamespace(title="radio")]
    cercate = []

    async def cerca_wl(testo, **kw):
        cercate.append(testo)
        return trovata

    monkeypatch.setattr(wavelink.Playable, "search", cerca_wl)
    nodo = SimpleNamespace(identifier="n")
    risultati, nodo_usato = await chiamate[0][1]["cerca"](nodo, None)  # il vero percorso della stazione
    assert risultati == trovata and cercate == [url] and nodo_usato is nodo


@pytest.mark.asyncio
@pytest.mark.parametrize("url", [
    "https://127.0.0.1/s", "http://10.0.0.5/s", "http://169.254.169.254/latest", "https://8.8.8.8:8443/s", "ftp://8.8.8.8/s",
])
async def test_mondo_radio_rifiuta_indirizzi_non_pubblici(monkeypatch, url):
    import wavelink

    musica, chiamate = await _avvia_da_mondo(monkeypatch, url)
    monkeypatch.setattr(wavelink.Playable, "search", AsyncMock(side_effect=AssertionError("non deve uscire")))
    risultati, _nodo = await chiamate[0][1]["cerca"](SimpleNamespace(identifier="n"), None)
    assert not risultati


# ---------------------------------------------------------------- voce 4
def test_brano_http_importato_con_identifier_fuori_elenco_rifiutato():
    from core.music_playlist_logic import riferimenti_traccia

    buono = {"sourceName": "http", "uri": "https://archive.org/a.mp3", "identifier": "https://archive.org/a.mp3"}
    assert riferimenti_traccia(buono) is not None
    for identifier in ("http://host-mio.example/x.mp3", "https://host-mio.example/x.mp3", "", None):
        info = dict(buono, identifier=identifier)
        assert riferimenti_traccia(info) is None, identifier
    assert riferimenti_traccia(dict(buono, uri="https://host-mio.example/x.mp3")) is None


# ---------------------------------------------------------------- voce 5
def _segreta():
    return SimpleNamespace(title="Titolo Segreto", author="x", length=1000, encoded="QAAA1", uri=None, extras=SimpleNamespace())


@pytest.fixture
def partita_aperta():
    from core.music_indovina_logic import segna_in_gioco, togli_in_gioco

    segna_in_gioco(900)
    yield
    togli_in_gioco(900)


@pytest.mark.asyncio
async def test_testo_non_rivela_il_brano_durante_il_gioco(monkeypatch, partita_aperta):
    player = _player_richieste([], corrente=_t("Titolo Segreto", 2))
    c, _m, i = _prepara(player, monkeypatch)
    assert await c._player_per_testi(i) is None
    assert "titol" in i.response.inviati[0].lower() or i.response.inviati  # risposta di rifiuto, nessun titolo
    assert "Titolo Segreto" not in " ".join(i.response.inviati)


@pytest.mark.asyncio
@pytest.mark.parametrize("nome", ["salva", "server_salva"])
async def test_salva_playlist_non_rivela_il_brano_durante_il_gioco(monkeypatch, partita_aperta, nome):
    import cogs.music.playlist as playlist_module

    player = _player_richieste([], corrente=_segreta())
    _c, musica, i = _prepara(player, monkeypatch, utente=_Persona(1, staff=True))
    i.guild_id = 900
    cog = playlist_module.MusicPlaylistCog(SimpleNamespace(get_cog=lambda n: musica))
    salvate = AsyncMock()
    monkeypatch.setattr(playlist_module.music_playlist_repo, "save", salvate)
    monkeypatch.setattr(playlist_module.music_guild_playlist_repo, "save", salvate)
    argomenti = {"nome": "mia"} if nome == "server_salva" else {"nome": "mia", "link": None}
    await getattr(cog, nome).callback(cog, i, **argomenti)
    salvate.assert_not_called()
    assert i.response.inviati and "Titolo Segreto" not in " ".join(i.response.inviati)


@pytest.mark.asyncio
async def test_cuore_non_salva_durante_il_gioco(monkeypatch, partita_aperta):
    player = _player_richieste([], corrente=_segreta())
    _c, musica, i = _prepara(player, monkeypatch)
    i.guild_id = 900
    cog = _cog_richieste(musica, monkeypatch)
    crea = AsyncMock()
    monkeypatch.setattr(request_module.music_playlist_repo, "crea_vuota", crea)
    testo = await cog.salva_preferito(i, player)
    crea.assert_not_called()
    assert "Titolo Segreto" not in testo and "salvat" not in testo.lower()


# ---------------------------------------------------------------- voce 6
@pytest.mark.asyncio
async def test_play_non_finisce_nella_coda_dell_altro_canale(monkeypatch):
    player_module = area("cogs.music.player")

    player = _player_richieste([_t("gia", 2)])
    _c, musica, _i = _prepara(player, monkeypatch)
    player.channel = SimpleNamespace(id=22)  # il worker è stato spostato nel canale 22
    monkeypatch.setattr(player_module, "lingua_risposta", AsyncMock(return_value="it"))
    risposte = []

    async def rispondi(testo):
        risposte.append(testo)

    worker_guild = SimpleNamespace(voice_client=player)
    esito = await musica._play_nel_canale(
        900, 1, "query", False, SimpleNamespace(), SimpleNamespace(), worker_guild, 11, rispondi
    )
    assert esito is False and risposte and "altro canale" in risposte[0]
    assert [t.title for t in player.queue] == ["gia"]


@pytest.mark.asyncio
async def test_comandi_sulla_coda_rifiutati_se_il_bot_e_in_un_altro_canale(monkeypatch):
    player = _player_richieste([_t("a", 1)])
    _c, musica, i = _prepara(player, monkeypatch)
    player.channel = SimpleNamespace(id=22, members=[])  # l'utente è nel canale 11
    assert await musica._giocatore_attivo(i) is None
    assert "altro canale" in i.response.inviati[0]
    player.channel = SimpleNamespace(id=11, members=[])
    i2 = _prepara(player, monkeypatch)[2]
    assert await musica._giocatore_attivo(i2) is player


@pytest.mark.asyncio
async def test_worker_spostato_dove_c_e_un_altro_bot_viene_scollegato():
    from core.music_fleet import handle_worker_voice_update
    import core.music_fleet as modulo

    scollegati = []

    class _Vc:
        async def disconnect(self):
            scollegati.append(1)

    guild = SimpleNamespace(id=900, voice_client=_Vc())
    membro = SimpleNamespace(id=42, guild=guild)
    bot = SimpleNamespace(user=SimpleNamespace(id=42))

    def stato(cid):
        return SimpleNamespace(channel=SimpleNamespace(id=cid))

    class _Repo:
        def __init__(self, esito):
            self.esito = esito

        async def move_session(self, g, a, b):
            return self.esito

    from unittest.mock import patch

    with patch.object(modulo, "music_session_repo", _Repo(True)):
        await handle_worker_voice_update(SimpleNamespace(), bot, membro, stato(11), stato(22))
    assert scollegati == []
    with patch.object(modulo, "music_session_repo", _Repo(False)):
        await handle_worker_voice_update(SimpleNamespace(), bot, membro, stato(11), stato(22))
    assert scollegati == [1]


# ---------------------------------------------------------------- voce 7
@pytest.mark.asyncio
async def test_subito_ritrova_il_brano_dopo_il_defer(monkeypatch):
    a, b, c = _t("A", 1), _t("B", 1), _t("C", 1)
    player = _player_richieste([a, b, c])
    ctl, _m, i = _prepara(player, monkeypatch, utente=_Persona(1, staff=True))
    antica = i.response.defer

    async def defer_con_modifica(**kw):  # mentre si aspetta, un altro toglie A: B passa in testa
        await antica(**kw)
        player.queue.tracce.remove(a)

    i.response.defer = defer_con_modifica
    await ctl.coda_subito.callback(ctl, i, posizione=2)  # voleva B
    assert [t.title for t in player.queue] == ["B", "C"]
    assert "B" in i.followup.inviati[0] or i.followup.inviati


@pytest.mark.asyncio
async def test_subito_con_brano_sparito_non_va_in_errore(monkeypatch):
    a, b = _t("A", 1), _t("B", 1)
    player = _player_richieste([a, b])
    ctl, _m, i = _prepara(player, monkeypatch, utente=_Persona(1, staff=True))
    antica = i.response.defer

    async def defer_con_modifica(**kw):
        await antica(**kw)
        player.queue.tracce.remove(b)

    i.response.defer = defer_con_modifica
    await ctl.coda_subito.callback(ctl, i, posizione=2)  # B sparisce: niente IndexError, niente salto
    player.skip.assert_not_called()
    assert [t.title for t in player.queue] == ["A"] and i.followup.inviati


@pytest.mark.asyncio
async def test_previous_legge_lo_storico_dopo_il_defer(monkeypatch):
    p1 = _t("P1", 1)
    player = _player_richieste([], corrente=_t("ora", 1))
    player.queue.history.extend([p1, player.current])
    player.queue.put_at = lambda n, x: player.queue.tracce.insert(n, x)
    _c, musica, i = _prepara(player, monkeypatch)
    antica = i.response.defer

    async def defer_con_modifica(**kw):  # lo storico si svuota mentre si aspetta
        await antica(**kw)
        player.queue.history.clear()

    i.response.defer = defer_con_modifica
    await musica.previous.callback(musica, i)  # prima: IndexError; ora: messaggio, nessuna riproduzione
    player.play.assert_not_called()
    assert i.followup.inviati


# ---------------------------------------------------------------- voce 8
@pytest.mark.asyncio
async def test_cog_unload_ferma_giri_e_ascoltatori(monkeypatch):
    modulo = area("cogs.music.player")

    class _Gestore:
        def __init__(self):
            self.chiuso = False

        def avvia(self, bot, chiave):
            return None

        async def su_nodo_pronto(self, *a):
            pass

        async def su_nodo_disconnesso(self, *a):
            pass

        async def close(self):
            self.chiuso = True

    class _Bot:
        def __init__(self):
            self.ascoltatori = []
            self.music_nodes = _Gestore()
            self.music_fleet = None

        def add_listener(self, f, ev):
            self.ascoltatori.append((f, ev))

        def remove_listener(self, f, ev):
            self.ascoltatori.remove((f, ev))

    class _Giro:
        cancellato = False

        def cancel(self):
            self.cancellato = True

    giro = _Giro()
    monkeypatch.setattr(modulo, "avvia_sorveglianza", lambda bot, gestore, flotta: [giro])
    monkeypatch.setattr(modulo, "avvisa_se_manca_il_nodo_locale", AsyncMock())
    bot = _Bot()
    await modulo._connetti_lavalink_in_background(bot)
    assert bot.ascoltatori and bot.music_giri == [giro]

    cog = modulo.MusicCog.__new__(modulo.MusicCog)
    cog.bot, cog.task_connessione = bot, None
    monkeypatch.setattr(modulo.CogConGruppi, "cog_unload", AsyncMock(), raising=False)
    await modulo.MusicCog.cog_unload(cog)
    assert giro.cancellato and bot.ascoltatori == [] and bot.music_nodes.chiuso


# ---------------------------------------------------------------- voce 9
def test_frasi_fisse_della_musica_seguono_la_lingua():
    from core.music_logic import MSG_QUERY_RIFIUTATA, build_queue_display
    from core.music_playlist_logic import leggi_file_importazione
    from core.music_queue_logic import coda_come_testo, format_share
    from core.music_settings_logic import MusicSettings, channel_not_allowed, msg_brano_troppo_lungo, site_not_allowed
    from core.i18n import t

    en = build_queue_display("A", ["B"] * 12, 10, "en-US")
    assert "Now playing" in en and "In the queue" in en and "more tracks" in en and "In riproduzione" not in en
    assert "The queue is empty" in build_queue_display(None, [], 10, "en-US")
    assert "In riproduzione" in build_queue_display("A", [], 10, "it")
    assert "track" in format_share([(1, 1, 100)], lingua="en-US") and "brano" in format_share([(1, 1, 100)])
    assert coda_come_testo(None, [], "en-US").startswith("The queue is empty")
    assert coda_come_testo(("", "", ""), [], "en-US").startswith("Now playing: (untitled)")
    assert leggi_file_importazione(b"xx", "en-US")[1] == "The file is not valid JSON."
    assert "Il file" in leggi_file_importazione(b"xx")[1]
    assert "voice channel" in channel_not_allowed(5, MusicSettings(allowed_voice_channel_id=9), "en-US")
    assert "known sites" in site_not_allowed("https://evil.example.com/a", MusicSettings(known_sites_only=True), "en-US")
    assert "minutes" in msg_brano_troppo_lungo("x", 9_000_000, MusicSettings(max_track_minutes=10), "en-US")
    assert t(MSG_QUERY_RIFIUTATA, "en-US").startswith("This search is not valid")


# ---------------------------------------------------------------- tetto della coda
def test_tetto_della_coda_da_variabile(monkeypatch):
    from core.music_logic import posti_in_coda, tetto_coda

    monkeypatch.delenv("MUSIC_QUEUE_MAX", raising=False)
    assert tetto_coda() == 1000 and posti_in_coda(990) == 10 and posti_in_coda(1500) == 0
    monkeypatch.setenv("MUSIC_QUEUE_MAX", "50")
    assert tetto_coda() == 50
    monkeypatch.setenv("MUSIC_QUEUE_MAX", "abc")
    assert tetto_coda() == 1000
    monkeypatch.setenv("MUSIC_QUEUE_MAX", "1")
    assert tetto_coda() == 10


@pytest.mark.asyncio
async def test_coda_piena_non_accetta_altri_brani(monkeypatch):
    player_module = area("cogs.music.player")

    monkeypatch.setenv("MUSIC_QUEUE_MAX", "10")
    player = _player_richieste([_t(f"b{n}", 2) for n in range(10)])
    _c, musica, _i = _prepara(player, monkeypatch)
    player.channel = SimpleNamespace(id=11, members=[])
    player.node = SimpleNamespace(identifier="n")
    monkeypatch.setattr(player_module, "lingua_risposta", AsyncMock(return_value="it"))
    monkeypatch.setattr(musica, "_cerca", AsyncMock(return_value=([SimpleNamespace(
        title="nuovo", length=1000, is_stream=False, extras={}, author="a")], player.node)))
    risposte = []

    async def rispondi(testo):
        risposte.append(testo)

    from core.music_settings_logic import MusicSettings

    esito = await musica._play_nel_canale(
        900, 1, "nuovo", False, MusicSettings(), SimpleNamespace(), SimpleNamespace(voice_client=player), 11, rispondi
    )
    assert esito is False and "piena" in risposte[0] and len(player.queue) == 10


# ---------------------------------------------------------------- join sotto il blocco
@pytest.mark.asyncio
async def test_due_join_insieme_fanno_un_solo_connect_e_non_rilasciano_lo_slot(monkeypatch):
    import asyncio

    player_module = area("cogs.music.player")
    from tests.support.flotta_finta import FlottaFinta
    from tests.test_music_queue_cmds import _Interazione, _senza_impostazioni

    monkeypatch.setattr(
        player_module, "db", SimpleNamespace(
            is_module_active_for_guild=AsyncMock(return_value=True), get_guild_setting=_senza_impostazioni
        ),
    )
    guild_w = SimpleNamespace(voice_client=None, get_channel=lambda cid: object())
    worker = SimpleNamespace(worker_index=1, get_guild=lambda gid: guild_w)
    rilasci = []

    class _F(FlottaFinta):
        async def get_or_assign_worker_for_channel(self, g, c):
            return 1, worker

        async def release_session(self, g, c, worker_index=None):
            rilasci.append((g, c))

    cog = player_module.MusicCog(bot=SimpleNamespace(
        music_fleet=_F(), music_nodes=SimpleNamespace(node_for=lambda k, *_: object())
    ))
    connessioni = []

    async def entra(canale, nodo, volume=None, sordo=True, lingua="it"):
        connessioni.append(1)
        await asyncio.sleep(0.01)  # il connect vero è lento: l'altro join arriva qui in mezzo
        guild_w.voice_client = SimpleNamespace(channel=SimpleNamespace(id=11))
        return guild_w.voice_client, None

    monkeypatch.setattr(cog, "entra_in_canale", entra)
    i1, i2 = _Interazione(), _Interazione()
    await asyncio.gather(cog.join.callback(cog, i1), cog.join.callback(cog, i2))
    assert connessioni == [1]
    assert rilasci == []  # il bot è in vocale: lo slot resta
