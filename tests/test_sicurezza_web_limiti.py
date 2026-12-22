"""
tests/test_sicurezza_web_limiti.py
==================================
W11: nell'API di Desktop e Android il limite viene prima di ogni query al database e di ogni chiamata a Discord.
Funzioni coperte: SPEC D.14
"""

from unittest.mock import AsyncMock

from core import desktop_api as api
from core import desktop_logic as dl
from tests.test_desktop_api import _auth, mondo  # noqa: F401


def _spia(monkeypatch, repo):
    spia = AsyncMock(side_effect=repo.token_valido)
    monkeypatch.setattr(repo, "token_valido", spia)
    return spia


async def test_token_a_raffica_non_arrivano_al_database(mondo, monkeypatch):  # noqa: F811
    spia = _spia(monkeypatch, mondo.repo)
    finto = dl.nuovo_token()
    stati = [(await mondo.client.get("/api/desktop/io", headers=_auth(mondo, finto))).status for _ in range(320)]
    assert spia.await_count <= api.LIMITE_PRIMA_PER_TOKEN and stati[-1] == 429


async def test_token_sempre_diversi_dallo_stesso_indirizzo(mondo, monkeypatch):  # noqa: F811
    spia = _spia(monkeypatch, mondo.repo)
    for _ in range(api.LIMITE_PRIMA_PER_INDIRIZZO + 20):
        await mondo.client.get("/api/desktop/io", headers=_auth(mondo, dl.nuovo_token()))
    assert spia.await_count <= api.LIMITE_PRIMA_PER_INDIRIZZO


async def test_oltre_il_limite_per_persona_niente_discord_ne_altre_query(mondo, monkeypatch):  # noqa: F811
    for _ in range(60):
        assert (await mondo.client.get("/api/desktop/io", headers=_auth(mondo))).status == 200
    presenza, blocco = AsyncMock(return_value=True), AsyncMock(return_value=None)
    monkeypatch.setattr(api, "_presenza", presenza)
    monkeypatch.setattr(mondo.repo, "motivo_di_blocco", blocco)
    assert (await mondo.client.get("/api/desktop/io", headers=_auth(mondo))).status == 429
    presenza.assert_not_awaited()
    blocco.assert_not_awaited()
