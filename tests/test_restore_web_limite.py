"""
tests/test_restore_web_limite.py
================================
La callback OAuth con un 429 di Discord dà una pagina chiara (503) e non consuma il link (#173 voce 7).
"""
import pytest
from aiohttp.test_utils import TestClient, TestServer

from core.restore_orchestrator import LimiteDiFrequenza
from core.restore_web_server import build_app
from tests.test_restore_web_server import (  # noqa: F401
    CHIAVE, _FakeOAuthRepo, _FakeOrchestrator, _FakeVerifyRepo, _nessun_server, _nonce_nel_database, _url_di_callback,
)


class _Orchestra429(_FakeOrchestrator):
    async def exchange_code_for_token(self, **kw):
        raise LimiteDiFrequenza()


def _app(orchestra):
    return build_app(
        orchestrator=orchestra, oauth_repo=_FakeOAuthRepo(), verify_repo_=_FakeVerifyRepo(),
        client_id="1", client_secret="s", redirect_uri="https://e/cb", bot_token="b",
        oauth_encryption_key=CHIAVE, get_guild=_nessun_server,
    )


@pytest.mark.asyncio
async def test_429_dello_scambio_da_una_pagina_riprova_tra_poco(_nonce_nel_database):
    async with TestClient(TestServer(_app(_Orchestra429()))) as c:
        r = await c.get(_url_di_callback(100, 200))
        testo = await r.text()
    assert r.status == 503
    assert "riprova" in testo.lower() and "Internal Server Error" not in testo


@pytest.mark.asyncio
async def test_dopo_un_429_lo_stesso_link_vale_ancora(_nonce_nel_database):
    url = _url_di_callback(100, 200)
    async with TestClient(TestServer(_app(_Orchestra429()))) as c:
        assert (await c.get(url)).status == 503
        assert (await c.get(url)).status == 503  # non «già usato» (400)
