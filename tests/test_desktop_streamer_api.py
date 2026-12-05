"""
tests/test_desktop_streamer_api.py
==================================
Hub degli streamer (D158, #108): le rotte `/api/desktop/streamer…` con ambito base, risposte finte della piattaforma,
preferiti, limite della ricerca e dati storti.
"""

import pytest

from core import hub_streamer_logic as h
from core import hub_streamer_servizio as servizio
from core.repositories.hub_streamer_repo import HubStreamerRepository
from tests.test_desktop_api import ME, _auth, mondo  # noqa: F401 - `mondo` è una fixture


class Finto:
    def __init__(self):
        self.giu = False

    async def dirette(self, p, categoria=""):
        return None if self.giu else [h.DirettaHub(p, "uno", "Uno", spettatori=7)]

    async def categorie(self, p):
        return [h.CategoriaHub(p, "1", "Giochi")]

    async def cerca(self, testo):
        return [h.DirettaHub("twitch", "uno", "Uno")]

    async def canali(self, coppie):
        return {c: None for c in coppie}


@pytest.fixture
def hub(mondo, monkeypatch):
    finto = Finto()
    repo = HubStreamerRepository(pool_provider=lambda: mondo.repo._pool)
    monkeypatch.setattr(servizio, "_hub", finto)
    monkeypatch.setattr(servizio, "hub_streamer_repo", repo)

    async def nessuna():
        return []

    monkeypatch.setattr(servizio.twitch_subscription_repo, "get_all_subscriptions", nessuna)
    monkeypatch.setattr(servizio.kick_subscription_repo, "get_all_subscriptions", nessuna)
    return finto


async def test_elenco_categorie_e_ricerca(mondo, hub):
    r = await mondo.client.get("/api/desktop/streamer?piattaforma=kick", headers=_auth(mondo))
    dati = await r.json()
    assert r.status == 200 and dati["dirette"][0]["link"] == "https://kick.com/uno" and dati["iyokai"] == []
    r = await mondo.client.get("/api/desktop/streamer/categorie", headers=_auth(mondo))
    assert (await r.json())["categorie"][0]["nome"] == "Giochi"
    r = await mondo.client.get("/api/desktop/streamer/cerca?q=uno", headers=_auth(mondo))
    assert r.status == 200 and (await r.json())["risultati"][0]["canale"] == "uno"


async def test_ricerca_una_ogni_due_secondi_e_testo_valido(mondo, hub):
    assert (await mondo.client.get("/api/desktop/streamer/cerca?q=uno", headers=_auth(mondo))).status == 200
    assert (await mondo.client.get("/api/desktop/streamer/cerca?q=due", headers=_auth(mondo))).status == 429


async def test_ricerca_corta_e_piattaforma_storta_400(mondo, hub):
    assert (await mondo.client.get("/api/desktop/streamer/cerca?q=ab", headers=_auth(mondo))).status == 400
    assert (await mondo.client.get("/api/desktop/streamer?piattaforma=altro", headers=_auth(mondo))).status == 400


async def test_piattaforma_che_non_risponde_503(mondo, hub):
    hub.giu = True
    r = await mondo.client.get("/api/desktop/streamer", headers=_auth(mondo))
    assert r.status == 503 and (await r.json())["errore"] == "piattaforma_non_disponibile"


async def test_preferiti_aggiungi_leggi_togli(mondo, hub):
    u = "/api/desktop/streamer/preferiti"
    r = await mondo.client.post(u, headers=_auth(mondo), json={"piattaforma": "kick", "canale": "Zed"})
    assert r.status == 200
    assert (await mondo.client.post(u, headers=_auth(mondo), json={"piattaforma": "kick", "canale": "!!"})).status == 400
    dati = await (await mondo.client.get(u, headers=_auth(mondo))).json()
    assert [(p["piattaforma"], p["canale"], p["link"]) for p in dati["preferiti"]] == [("kick", "zed", "https://kick.com/zed")]
    assert (await mondo.client.delete(u, headers=_auth(mondo), json={"piattaforma": "kick", "canale": "zed"})).status == 200
    assert (await mondo.client.delete(u, headers=_auth(mondo), json={"piattaforma": "kick", "canale": "zed"})).status == 404


async def test_preferiti_pieni_409(mondo, hub, monkeypatch):
    monkeypatch.setattr("core.repositories.hub_streamer_repo.MAX_PREFERITI", 1)
    u = "/api/desktop/streamer/preferiti"
    await mondo.client.post(u, headers=_auth(mondo), json={"piattaforma": "kick", "canale": "a"})
    r = await mondo.client.post(u, headers=_auth(mondo), json={"piattaforma": "kick", "canale": "b"})
    assert r.status == 409 and (await r.json())["errore"] == "preferiti_pieni"


async def test_guarda_da_la_pagina_del_pannello_e_il_bottone_apri(mondo, hub):
    r = await mondo.client.get("/api/desktop/streamer/guarda?piattaforma=twitch&canale=Abc", headers=_auth(mondo))
    dati = await r.json()
    assert dati["pagina"] == "https://pannello.test/hub/guarda/twitch/abc" and dati["apri"] == "https://www.twitch.tv/abc"
    assert (await mondo.client.get("/api/desktop/streamer/guarda?piattaforma=twitch&canale=a/b", headers=_auth(mondo))).status == 400
