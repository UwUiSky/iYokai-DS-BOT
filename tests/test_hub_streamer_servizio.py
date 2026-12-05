"""
tests/test_hub_streamer_servizio.py
===================================
Hub degli streamer (D158): elenco con sezione iYokai (solo con consenso), preferiti, indirizzi dei lettori, collegamento Kick.
"""

import pytest

from core import hub_streamer_logic as h
from core import hub_streamer_servizio as s
from core.repositories.hub_streamer_repo import HubStreamerRepository


class FintoHub:
    def __init__(self):
        self.dirette_ = [h.DirettaHub("twitch", f"c{i}", f"C{i}", spettatori=100 - i) for i in range(30)]
        self.kick = {"data": [{"slug": "xx"}]}

    async def dirette(self, p, categoria=""):
        return self.dirette_

    async def canali(self, coppie):
        return {c: (h.DirettaHub(c[0], c[1], c[1], spettatori=1) if c[1] in ("c1", "c2") else None) for c in coppie}

    async def kick_canale(self, slug):
        return self.kick


@pytest.fixture
def ambiente(clean_db, monkeypatch):
    finto = FintoHub()
    repo = HubStreamerRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr(s, "_hub", finto)
    monkeypatch.setattr(s, "hub_streamer_repo", repo)

    async def seguiti():
        return [("twitch", "c1"), ("twitch", "c2")]

    class Sub:
        def __init__(self, login):
            self.twitch_login = login

    async def tutte():
        return [Sub("c1"), Sub("c2")]

    async def nessuna():
        return []

    monkeypatch.setattr(s.twitch_subscription_repo, "get_all_subscriptions", tutte)
    monkeypatch.setattr(s.kick_subscription_repo, "get_all_subscriptions", nessuna)
    return finto, repo


async def test_elenco_a_pagine_con_sezione_iyokai_solo_con_consenso(ambiente):
    finto, repo = ambiente
    r = await s.elenco("twitch")
    assert len(r["dirette"]) == 24 and r["altre"] is True
    assert [d["canale"] for d in r["iyokai"]] == ["c1", "c2"]
    assert all(d["link"].startswith("https://www.twitch.tv/") for d in r["dirette"])
    # c2 ha collegato il canale e non vuole comparire: sparisce dalla sezione anche se un server lo segue
    await repo._pool.execute("INSERT INTO ruoli_collegati_twitch (user_id, twitch_id, twitch_login, tipo, twitch_token) VALUES (3,'1','c2','','x')")
    await repo.imposta_mostra(3, "twitch", False)
    assert [d["canale"] for d in (await s.elenco("twitch"))["iyokai"]] == ["c1"]
    assert "iyokai" not in await s.elenco("twitch", "123")  # una categoria non ha la sezione
    assert (await s.elenco("twitch", numero=2))["altre"] is False


async def test_dati_storti_si_rifiutano(ambiente):
    assert (await s.elenco("youtube"))["errore"] == "dati_non_validi"
    assert (await s.elenco("twitch", "1;drop"))["errore"] == "dati_non_validi"
    assert (await s.cerca("ab"))["errore"] == "dati_non_validi"
    assert await s.aggiungi_preferito(1, "twitch", "bad name!") == "dati_non_validi"
    assert s.guarda("twitch", "../x", "https://p.it") is None


async def test_preferiti_con_stato_in_diretta(ambiente):
    assert await s.aggiungi_preferito(1, "twitch", "C1") == "ok"
    assert await s.aggiungi_preferito(1, "kick", "zz") == "ok"
    r = (await s.preferiti(1))["preferiti"]
    assert [(x["canale"], x["in_diretta"]) for x in r] == [("c1", True), ("zz", False)]
    assert r[1]["link"] == "https://kick.com/zz"
    assert await s.togli_preferito(1, "twitch", "c1") and not await s.togli_preferito(1, "twitch", "c1")


def test_indirizzi_dei_lettori_ufficiali():
    t = s.indirizzi_lettore("twitch", "abc", "panel.iyokai.it")
    assert t["lettore"].startswith("https://player.twitch.tv/?channel=abc&parent=panel.iyokai.it")
    assert t["chat"].startswith("https://www.twitch.tv/embed/abc/chat?parent=panel.iyokai.it")
    k = s.indirizzi_lettore("kick", "abc", "x")
    assert k["lettore"] == "https://player.kick.com/abc" and k["apri"] == "https://kick.com/abc"
    assert s.dominio_pannello("https://panel.iyokai.it:8443/x") == "panel.iyokai.it"
    assert s.guarda("kick", "Abc", "https://p.it/")["pagina"] == "https://p.it/hub/guarda/kick/abc"


async def test_collega_kick_verifica_lo_slug(ambiente):
    finto, repo = ambiente
    assert await s.collega_kick(5, "https://kick.com/XX") == "ok"
    assert await repo.canali_della_persona(5) == {"kick": ("xx", True)}
    assert await s.collega_kick(5, "altro") == "non_trovato"
    finto.kick = None
    assert await s.collega_kick(5, "xx") == "non_raggiungibile"
    assert await s.collega_kick(5, "!!") == "dati_non_validi"
