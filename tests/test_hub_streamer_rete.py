"""
tests/test_hub_streamer_rete.py
===============================
Hub degli streamer (D158): richieste vere a un server aiohttp locale che imita Twitch e Kick. Prova la cache condivisa,
il 429 con attesa da Ratelimit-*, il tetto di 1 richiesta al secondo verso Kick e il riuso dei dati del giro degli avvisi.
"""

import time

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from core import hub_streamer_logic as h
from core.hub_streamer_rete import HubStreamer, registra_dirette_twitch
from core.kick_watcher import KickWatcherService
from core.twitch_watcher import TwitchWatcherService


@pytest.fixture(autouse=True)
def _credenziali(monkeypatch):
    monkeypatch.setattr("core.twitch_watcher.config", type("C", (), {"TWITCH_CLIENT_ID": "id", "TWITCH_CLIENT_SECRET": "sec"})())
    monkeypatch.setenv("KICK_CLIENT_ID", "id")
    monkeypatch.setenv("KICK_CLIENT_SECRET", "sec")


@pytest.fixture
async def finto():
    stato = {"streams": 0, "kick": 0, "tempi_kick": [], "limita_twitch": False}

    async def oauth(request):
        return web.json_response({"access_token": "tok", "expires_in": 3600})

    async def streams(request):
        stato["streams"] += 1
        if stato["limita_twitch"]:
            return web.Response(status=429, headers={"Retry-After": "60"})
        return web.json_response({"data": [
            {"user_login": "alfa", "user_name": "Alfa", "type": "live", "viewer_count": 5, "id": "1", "game_name": "G"},
            {"user_login": "beta", "user_name": "Beta", "type": "live", "viewer_count": 50, "id": "2", "game_name": "G"},
        ]})

    async def kick(request):
        stato["kick"] += 1
        stato["tempi_kick"].append(time.monotonic())
        return web.json_response({"data": [{"slug": "kk", "viewer_count": 9, "category": {"id": 1, "name": "C"}}]})

    app = web.Application()
    app.router.add_post("/oauth", oauth)
    app.router.add_get("/helix/streams", streams)
    app.router.add_get("/kick/v2/livestreams", kick)
    server = TestServer(app)
    await server.start_server()
    base = f"http://{server.host}:{server.port}"
    tw = TwitchWatcherService(oauth_url=base + "/oauth", streams_url=base + "/helix/streams")
    kk = KickWatcherService(oauth_url=base + "/oauth", channels_url=base + "/kick/v1/channels")
    yield stato, tw, kk, base
    await tw.close()
    await kk.close()
    await server.close()


async def test_dirette_twitch_ordinate_e_in_cache(finto, monkeypatch):
    stato, tw, kk, base = finto
    hub = HubStreamer(tw, kk, h.CacheHub())
    uno = await hub.dirette(h.TWITCH)
    due = await hub.dirette(h.TWITCH)
    assert [d.canale for d in uno] == ["beta", "alfa"] and uno == due
    assert stato["streams"] == 1  # la seconda volta viene dalla cache


async def test_429_ferma_le_richieste_per_il_tempo_indicato(finto):
    stato, tw, kk, base = finto
    stato["limita_twitch"] = True
    hub = HubStreamer(tw, kk, h.CacheHub())
    assert await hub.dirette(h.TWITCH) is None
    assert tw.in_pausa()
    assert await hub.dirette(h.TWITCH, "77") is None
    assert stato["streams"] == 1  # nella pausa non parte nessuna richiesta


async def test_kick_al_massimo_una_richiesta_al_secondo(finto, monkeypatch):
    stato, tw, kk, base = finto
    monkeypatch.setattr("core.hub_streamer_rete.KICK_BASE", base + "/kick")
    monkeypatch.setattr("core.kick_watcher.KICK_PAUSA_SECONDI", 0.3)
    hub = HubStreamer(tw, kk, h.CacheHub())
    await hub.dirette(h.KICK)
    await hub.dirette(h.KICK, "2")
    assert stato["kick"] == 2
    assert stato["tempi_kick"][1] - stato["tempi_kick"][0] >= 0.29


async def test_il_giro_degli_avvisi_riempie_la_cache_dei_canali(finto):
    from core.hub_streamer_rete import cache_hub

    stato, tw, kk, base = finto
    registra_dirette_twitch({"data": [{"user_login": "alfa", "type": "live", "viewer_count": 3}]})
    esito = await HubStreamer(tw, kk, cache_hub).canali([(h.TWITCH, "alfa")])
    assert esito[(h.TWITCH, "alfa")].spettatori == 3 and stato["streams"] == 0
