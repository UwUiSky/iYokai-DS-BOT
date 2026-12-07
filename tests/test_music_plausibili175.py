"""
tests/test_music_plausibili175.py
=================================
Plausibili di musica (#175): siti vietati anche per playlist salvate, coda ripristinata e playlist del server.
Funzioni coperte: MUS-064
"""

from __future__ import annotations

import pytest

import cogs.music.playlist as modulo
from core.music_playlist_logic import BranoSalvato
from core.music_settings_logic import MusicSettings


def _payload(i: int, uri: str) -> dict:
    return {
        "encoded": f"QAAA{i}",
        "info": {
            "identifier": uri, "isSeekable": True, "author": "a", "length": 1000, "isStream": False, "position": 0,
            "title": f"Brano {i}", "uri": uri, "artworkUrl": None, "isrc": None, "sourceName": "http",
        },
        "pluginInfo": {}, "userData": {},
    }


def _nodo(uris):
    class _Nodo:
        identifier = "n"

        async def send(self, metodo, *, path, data=None):
            return [_payload(i, u) for i, u in enumerate(uris, start=1)]

    return _Nodo()


URIS = ["https://cdn.discordapp.com/a.mp3", "https://sito-vietato.example.org/b.mp3", "https://sub.soundcloud.com/c"]


@pytest.fixture
def sicuro(monkeypatch):
    async def _s(url):
        return True

    monkeypatch.setattr(modulo, "url_e_sicuro", _s)
    # il filtro dei link diretti non c'entra: qui contano i siti ammessi dal server
    monkeypatch.setattr("core.music_playlist_logic.link_diretto_ammesso", lambda u: True)


@pytest.mark.asyncio
async def test_playlist_salvata_con_solo_siti_conosciuti_toglie_i_link_vietati(sicuro):
    brani = [BranoSalvato(f"B{i}", None, 1, f"QAAA{i}") for i in range(1, 4)]
    lista = await modulo.decodifica_brani(_nodo(URIS), "x", brani, MusicSettings(known_sites_only=True))
    assert [t.uri for t in lista] == [URIS[0], URIS[2]]


@pytest.mark.asyncio
async def test_senza_la_regola_passano_tutti(sicuro):
    brani = [BranoSalvato(f"B{i}", None, 1, f"QAAA{i}") for i in range(1, 4)]
    lista = await modulo.decodifica_brani(_nodo(URIS), "x", brani, MusicSettings(known_sites_only=False))
    assert len(list(lista)) == 3
    lista = await modulo.decodifica_brani(_nodo(URIS), "x", brani)
    assert len(list(lista)) == 3


@pytest.mark.asyncio
async def test_se_tutti_vietati_non_resta_nulla(sicuro):
    brani = [BranoSalvato("B", None, 1, "QAAA1")]
    assert await modulo.decodifica_brani(_nodo([URIS[1]]), "x", brani, MusicSettings(known_sites_only=True)) is None
