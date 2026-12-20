"""
tests/test_web_panel_hub.py
===========================
Hub degli streamer nel pannello (D158, #108): accesso richiesto, CSP con `frame-src` solo sulle pagine hub (il resto del
pannello resta senza frame), lettori ufficiali (Twitch con `parent` del pannello, Kick player.kick.com), bottoni «Apri su»
sempre presenti, griglia a 4 (mai più di 6) con audio su uno, preferiti e consenso con CSRF.
"""

import re

import pytest

from core import hub_streamer_logic as h
from core import hub_streamer_servizio as servizio
from core.web_panel_logic import LimiteFrequenza
from core.repositories.hub_streamer_repo import HubStreamerRepository
from tests.test_web_panel_server import _client, _csrf, _entra, ambiente  # noqa: F401 - `ambiente` è una fixture


class FintoHub:
    descrizione = ""

    async def dirette(self, p, categoria=""):
        return [h.DirettaHub(p, "uno", "Uno", titolo="Una partita", spettatori=12, anteprima="https://static-cdn.jtvnw.net/a.jpg", id_diretta="1")]

    async def categorie(self, p):
        return [h.CategoriaHub(p, "7", "Scacchi")]

    async def cerca(self, testo):
        return [h.DirettaHub("twitch", "trovato", "Trovato")]

    async def canali(self, coppie):
        return {c: None for c in coppie}

    async def kick_canale(self, slug):
        return {"data": [{"slug": slug, "channel_description": self.descrizione}]}


@pytest.fixture
def hub(ambiente, monkeypatch):
    monkeypatch.setattr(servizio, "_hub", FintoHub())
    monkeypatch.setattr(servizio, "_dichiarazioni_kick", LimiteFrequenza(100, 60))
    monkeypatch.setattr(servizio, "_tentativi_kick", LimiteFrequenza(100, 60))
    monkeypatch.setattr(servizio, "hub_streamer_repo", HubStreamerRepository(pool_provider=lambda: ambiente.pool))
    import core.web_panel_hub as pagine

    monkeypatch.setattr(pagine, "hub_streamer_repo", servizio.hub_streamer_repo)

    async def nessuna():
        return []

    monkeypatch.setattr(servizio.twitch_subscription_repo, "get_all_subscriptions", nessuna)
    monkeypatch.setattr(servizio.kick_subscription_repo, "get_all_subscriptions", nessuna)
    return ambiente


def _frame_src(risposta):
    m = re.search(r"frame-src ([^;]+)", risposta.headers["Content-Security-Policy"])
    return m.group(1).split() if m else None


async def test_senza_accesso_porta_all_accesso(hub):
    client = await _client(hub.app)
    try:
        for percorso in ("/hub", "/hub/griglia", "/hub/guarda/twitch/abc"):
            r = await client.get(percorso, allow_redirects=False)
            assert r.status == 302 and r.headers["Location"] == "/accedi", percorso
    finally:
        await client.close()


async def test_csp_con_frame_src_solo_sulle_pagine_hub(hub):
    client = await _client(hub.app)
    try:
        await _entra(client)
        for percorso in ("/hub", "/hub/griglia", "/hub/guarda/kick/abc"):
            r = await client.get(percorso)
            assert r.status == 200 and sorted(_frame_src(r)) == sorted(
                ["https://player.twitch.tv", "https://www.twitch.tv", "https://player.kick.com", "https://kick.com"]
            ), percorso
            assert "script-src" not in r.headers["Content-Security-Policy"] and "frame-ancestors 'none'" in r.headers["Content-Security-Policy"]
        for percorso in ("/", "/privacy", "/miei-dati", "/miei-inviti"):
            r = await client.get(percorso)
            assert _frame_src(r) is None and r.headers["X-Frame-Options"] == "DENY", percorso
    finally:
        await client.close()


async def test_pagina_hub_con_apri_su_e_anteprima(hub):
    client = await _client(hub.app)
    try:
        await _entra(client)
        testo = await (await client.get("/hub?p=kick")).text()
        assert "https://kick.com/uno" in testo and "Apri su Kick" in testo and "static-cdn.jtvnw.net/a.jpg" in testo
        assert "Scacchi" in testo and "/hub/guarda/kick/uno" in testo
        testo = await (await client.get("/hub?q=trov")).text()
        assert "Trovato" in testo and "https://www.twitch.tv/trovato" in testo and "Apri su Twitch" in testo
    finally:
        await client.close()


async def test_guarda_twitch_con_parent_e_chat_kick_senza_chat(hub):
    client = await _client(hub.app)
    try:
        await _entra(client)
        testo = (await (await client.get("/hub/guarda/twitch/Abc_1")).text()).replace("&amp;", "&")
        assert "https://player.twitch.tv/?channel=abc_1&parent=pannello.test" in testo
        assert "https://www.twitch.tv/embed/abc_1/chat?parent=pannello.test" in testo and "Apri su Twitch" in testo
        testo = await (await client.get("/hub/guarda/kick/xx")).text()
        assert "https://player.kick.com/xx" in testo and "Apri su Kick" in testo and "hub-chat" not in testo
        assert (await client.get("/hub/guarda/twitch/a%20b")).status == 404
        assert (await client.get("/hub/guarda/youtube/abc")).status == 404
    finally:
        await client.close()


async def test_griglia_mai_oltre_6_e_audio_su_uno(hub):
    client = await _client(hub.app)
    try:
        await _entra(client)
        query = "&".join(f"c=twitch:canale{i}" for i in range(9)) + "&audio=2"
        testo = (await (await client.get("/hub/griglia?" + query)).text()).replace("&amp;", "&")
        assert testo.count('class="hub-cella"') == 6 and "muted=false" in testo and testo.count("muted=true") == 5
        assert "canale6" not in testo
        quattro = await (await client.get("/hub/griglia?c=twitch:a&c=kick:b&c=twitch:c&c=kick:d")).text()
        assert quattro.count('class="hub-cella"') == 4 and "hub-colonne-2" in quattro
        assert "https://player.kick.com/d?muted=true" in quattro.replace("&amp;", "&")
        aggiunto = await (await client.get("/hub/griglia?c=twitch:a&p=kick&n=zz")).text()
        assert "https://player.kick.com/zz" in aggiunto
    finally:
        await client.close()


async def test_preferiti_e_consenso_con_csrf(hub):
    client = await _client(hub.app)
    try:
        await _entra(client)
        csrf = await _csrf(client, "/hub")
        r = await client.post("/hub/preferiti", data={"csrf": "sbagliato", "piattaforma": "kick", "canale": "uno", "azione": "aggiungi"})
        assert r.status == 403
        r = await client.post("/hub/preferiti", data={"csrf": csrf, "piattaforma": "kick", "canale": "uno", "azione": "aggiungi"}, allow_redirects=False)
        assert r.status == 302 and "esito=preferito" in r.headers["Location"]
        assert "Togli dai preferiti" in await (await client.get("/hub?p=kick")).text()
        r = await client.post("/hub/canale", data={"csrf": csrf, "azione": "kick_collega", "canale": "https://kick.com/Mio"}, allow_redirects=False)
        assert "esito=prova" in r.headers["Location"]
        codice = await hub.pool.fetchval("SELECT kick_codice FROM hub_canali WHERE piattaforma = 'kick'")
        testo = await (await client.get("/hub?p=kick&esito=prova")).text()
        assert codice in testo and "Nascondimi" not in testo  # da provare: il codice si vede, il canale non è collegato
        r = await client.post("/hub/canale", data={"csrf": csrf, "azione": "kick_verifica"}, allow_redirects=False)
        assert "esito=codice_assente" in r.headers["Location"]
        servizio.hub().descrizione = f"sono io {codice}"
        r = await client.post("/hub/canale", data={"csrf": csrf, "azione": "kick_verifica"}, allow_redirects=False)
        assert "esito=collegato" in r.headers["Location"]
        testo = await (await client.get("/hub")).text()
        assert "mio" in testo and "Nascondimi" in testo
        await client.post("/hub/canale", data={"csrf": csrf, "azione": "mostra_no", "piattaforma": "kick"})
        assert await hub.pool.fetchval("SELECT mostra FROM hub_canali WHERE piattaforma = 'kick'") is False
        r = await client.post("/hub/canale", data={"csrf": csrf, "azione": "kick_collega", "canale": "!!"}, allow_redirects=False)
        assert "esito=dati" in r.headers["Location"]
    finally:
        await client.close()
