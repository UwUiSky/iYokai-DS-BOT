"""
tests/test_hub_streamer_avvisi.py
=================================
Hub degli streamer (D158): l'avviso per Desktop quando un canale preferito passa a «live», dentro i giri di Twitch e Kick.
Solo il passaggio da non-in-onda a in-diretta (la prima osservazione è solo una nota), solo per chi ha collegato Desktop.
"""

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from core import hub_streamer_avvisi as avvisi
from core.kick_watcher import KickWatcherService
from core.repositories.desktop_repo import DesktopRepository
from core.repositories.hub_streamer_repo import HubStreamerRepository
from core.twitch_watcher import TwitchWatcherService
from tests.support.alert_finti import repo_opzioni_finto  # noqa: F401  (autouse)


@pytest.fixture(autouse=True)
def _ambiente(clean_db, monkeypatch):
    avvisi._visti.clear()
    hub = HubStreamerRepository(pool_provider=lambda: clean_db)
    desk = DesktopRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr(avvisi, "hub_streamer_repo", hub)
    monkeypatch.setattr("core.desktop_eventi.desktop_repo", desk)
    monkeypatch.setattr("core.twitch_watcher.config", type("C", (), {"TWITCH_CLIENT_ID": "id", "TWITCH_CLIENT_SECRET": "sec"})())
    monkeypatch.setenv("KICK_CLIENT_ID", "id")
    monkeypatch.setenv("KICK_CLIENT_SECRET", "sec")

    async def nessuna():
        return []

    for repo in ("core.twitch_watcher.twitch_subscription_repo", "core.kick_watcher.kick_subscription_repo"):
        monkeypatch.setattr(repo + ".get_all_subscriptions", nessuna)

    async def si(guild_id):
        return True

    monkeypatch.setattr("core.feed_alert_gate.modulo_alert_attivo", si)
    return hub, desk


def test_solo_il_passaggio_a_live_dopo_una_prima_osservazione():
    assert avvisi.e_appena_andato_live("twitch", "a", True) is False  # prima volta: solo una nota
    assert avvisi.e_appena_andato_live("twitch", "a", False) is False
    assert avvisi.e_appena_andato_live("twitch", "a", True) is True
    assert avvisi.e_appena_andato_live("twitch", "a", True) is False  # ancora in onda: niente di nuovo
    assert avvisi.e_appena_andato_live("kick", "a", False) is False
    assert avvisi.e_appena_andato_live("kick", "a", True) is True  # le piattaforme sono separate


async def test_avvisa_solo_chi_ha_il_preferito_e_collega_desktop(_ambiente, clean_db):
    hub, desk = _ambiente
    await desk.imposta_token(1, "a" * 64)  # collegato a Desktop
    await hub.aggiungi_preferito(1, "twitch", "zed")
    await hub.aggiungi_preferito(2, "twitch", "zed")  # non ha collegato Desktop: nessun avviso
    await hub.aggiungi_preferito(1, "kick", "zed")  # altra piattaforma
    assert await avvisi.avvisa_preferiti("twitch", {"zed": (False, "", "")}) == 0
    assert await avvisi.avvisa_preferiti("twitch", {"zed": (True, "Partita", "Chess")}) == 1
    righe = await clean_db.fetch("SELECT user_id, tipo, testo FROM desktop_eventi")
    assert [(r["user_id"], r["tipo"]) for r in righe] == [(1, "streamer")]
    assert "https://www.twitch.tv/zed" in righe[0]["testo"] and "Chess" in righe[0]["testo"]


async def test_il_giro_di_twitch_controlla_i_preferiti_e_avvisa(_ambiente, clean_db):
    hub, desk = _ambiente
    await desk.imposta_token(1, "a" * 64)
    await hub.aggiungi_preferito(1, "twitch", "zed")
    stato = {"live": False, "richieste": []}

    async def oauth(request):
        return web.json_response({"access_token": "t", "expires_in": 3600})

    async def streams(request):
        stato["richieste"].append(request.query.getall("user_login"))
        dati = [{"user_login": "zed", "type": "live", "title": "T", "game_name": "G", "viewer_count": 1}] if stato["live"] else []
        return web.json_response({"data": dati})

    app = web.Application()
    app.router.add_post("/oauth", oauth)
    app.router.add_get("/helix/streams", streams)
    server = TestServer(app)
    await server.start_server()
    base = f"http://{server.host}:{server.port}"
    tw = TwitchWatcherService(oauth_url=base + "/oauth", streams_url=base + "/helix/streams")
    try:
        await tw.tick(None)  # offline
        assert await clean_db.fetchval("SELECT count(*) FROM desktop_eventi") == 0
        stato["live"] = True
        await tw.tick(None)
        await tw.tick(None)  # ancora in onda: nessun secondo avviso
    finally:
        await tw.close()
        await server.close()
    assert stato["richieste"][0] == ["zed"]
    assert await clean_db.fetchval("SELECT count(*) FROM desktop_eventi WHERE tipo = 'streamer'") == 1


async def test_il_giro_di_kick_controlla_i_preferiti_e_avvisa(_ambiente, clean_db, monkeypatch):
    hub, desk = _ambiente
    await desk.imposta_token(1, "a" * 64)
    await hub.aggiungi_preferito(1, "kick", "kk")
    stato = {"live": False}

    async def oauth(request):
        return web.json_response({"access_token": "t", "expires_in": 3600})

    async def canali(request):
        return web.json_response({"data": [{"slug": "kk", "stream": {"is_live": stato["live"]}, "stream_title": "T", "category": {"name": "C"}}]})

    app = web.Application()
    app.router.add_post("/oauth", oauth)
    app.router.add_get("/ch", canali)
    server = TestServer(app)
    await server.start_server()
    base = f"http://{server.host}:{server.port}"
    kk = KickWatcherService(oauth_url=base + "/oauth", channels_url=base + "/ch")
    monkeypatch.setattr("core.kick_watcher.KICK_PAUSA_SECONDI", 0)
    try:
        await kk.tick(None)
        stato["live"] = True
        await kk.tick(None)
    finally:
        await kk.close()
        await server.close()
    assert await clean_db.fetchval("SELECT count(*) FROM desktop_eventi WHERE tipo = 'streamer'") == 1
