"""
tests/test_chiavi_fuori_dagli_url.py
====================================
B11: le chiavi dei servizi di Google viaggiano nell'intestazione, mai nell'URL; gli errori nel log non riportano il
testo dell'eccezione (aiohttp ci scrive l'indirizzo intero).
"""

from __future__ import annotations

import logging

import aiohttp

from core import controllo_link_servizi, youtube_watcher
from core.config import config

CHIAVE = "chiave-segreta-di-prova"


class _Sessione:
    def __init__(self):
        self.chiamate = []

    def get(self, url, **kw):
        self.chiamate.append((url, kw))
        raise aiohttp.ClientError(f"{url}?key={CHIAVE} non risponde")


async def test_youtube_manda_la_chiave_nell_intestazione_e_non_la_scrive_nel_log(monkeypatch, caplog):
    monkeypatch.setattr(youtube_watcher, "config", type("C", (), {"YOUTUBE_API_KEY": CHIAVE})())
    sessione = _Sessione()
    watcher = youtube_watcher.YoutubeWatcherService.__new__(youtube_watcher.YoutubeWatcherService)
    watcher._videos_url = watcher._channels_url = "https://www.googleapis.com/youtube/v3/videos"
    monkeypatch.setattr(watcher, "_get_session", lambda: sessione)
    with caplog.at_level(logging.WARNING):
        assert await watcher._fetch_videos(["abc"]) is None
        assert await watcher.iscritti(["UC1"]) is None
    assert len(sessione.chiamate) == 2
    for url, kw in sessione.chiamate:
        assert CHIAVE not in url and CHIAVE not in str(kw["params"])
        assert kw["headers"] == {"x-goog-api-key": CHIAVE}
    assert CHIAVE not in caplog.text


async def test_safe_browsing_manda_la_chiave_nell_intestazione(monkeypatch):
    chiamate = []

    async def richiesta(url, **kw):
        chiamate.append((url, kw))
        return "{}"

    monkeypatch.setattr(controllo_link_servizi.TETTI["google"], "consuma", lambda: True)
    await controllo_link_servizi.google_safe_browsing("https://esempio.org", CHIAVE, richiesta=richiesta)
    url, kw = chiamate[0]
    assert CHIAVE not in url and kw["headers"]["x-goog-api-key"] == CHIAVE
