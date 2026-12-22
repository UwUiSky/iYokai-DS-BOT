"""
tests/test_sicurezza_web_android.py
===================================
W7: con `ANDROID_VERSIONE_MINIMA` una versione vecchia (o senza versione) dell'app Android riceve 426, come il Desktop.
Funzioni coperte: SPEC D.14 (#181)
"""

from types import SimpleNamespace

import pytest

from core import desktop_api as api
from core import desktop_logic as dl
from tests.support import desktop_aiuti as aiuti
from tests.test_desktop_api import ME, _auth, mondo  # noqa: F401


@pytest.fixture
async def telefono(mondo, monkeypatch):  # noqa: F811
    monkeypatch.setattr(api, "config_bot", SimpleNamespace(ANDROID_VERSIONE_MINIMA="1.2.0"))
    token = dl.nuovo_token()
    await aiuti.aggiungi_dispositivo(mondo.repo, ME, dl.impronta(token), "Telefono", piattaforma="android")
    return SimpleNamespace(m=mondo, token=token)


async def _chiedi(t, versione, *, dichiara=True, token=None):
    intestazioni = _auth(t.m, token or t.token)
    if dichiara:
        intestazioni["X-Iyokai-Piattaforma"] = "android"
    if versione is not None:
        intestazioni["X-Iyokai-Versione"] = versione
    r = await t.m.client.get("/api/desktop/io", headers=intestazioni)
    return r.status, (await r.json()).get("errore")


@pytest.mark.parametrize("versione", ["1.1.9", "0.0.1", None, "boh"])
async def test_versione_android_vecchia_o_assente_426(telefono, versione):
    assert await _chiedi(telefono, versione) == (426, "aggiornamento_richiesto")
    # anche senza dichiararsi Android: conta la piattaforma del token
    assert await _chiedi(telefono, versione, dichiara=False) == (426, "aggiornamento_richiesto")


async def test_versione_android_giusta_e_computer_non_toccato(telefono, monkeypatch):
    assert (await _chiedi(telefono, "1.2.0"))[0] == 200
    assert (await _chiedi(telefono, "2.0.0"))[0] == 200
    assert (await _chiedi(telefono, None, dichiara=False, token=telefono.m.token))[0] == 200  # un PC
    monkeypatch.setattr(api, "config_bot", SimpleNamespace(ANDROID_VERSIONE_MINIMA=""))
    assert (await _chiedi(telefono, "0.0.1"))[0] == 200  # spento se non impostato
