"""
tests/test_restore_web_lingua.py
================================
Le pagine della callback OAuth parlano la lingua del browser, poi quella del server, poi l'italiano (#173 voce 8).
"""
import pytest
from aiohttp.test_utils import TestClient, TestServer

from core.restore_web_server import build_app
from tests.test_restore_web_server import (  # noqa: F401
    CHIAVE, _FakeOAuthRepo, _FakeOrchestrator, _FakeVerifyRepo, _nessun_server, _nonce_nel_database, _url_di_callback,
)


def _app(orchestra=None):
    return build_app(
        orchestrator=orchestra or _FakeOrchestrator(token=None), oauth_repo=_FakeOAuthRepo(), verify_repo_=_FakeVerifyRepo(),
        client_id="1", client_secret="s", redirect_uri="https://e/cb", bot_token="b",
        oauth_encryption_key=CHIAVE, get_guild=_nessun_server,
    )


async def _get(url, lingua=None, orchestra=None):
    intest = {"Accept-Language": lingua} if lingua else {}
    async with TestClient(TestServer(_app(orchestra))) as c:
        r = await c.get(url, headers=intest)
        return r.status, await r.text()


@pytest.mark.asyncio
async def test_link_incompleto_in_inglese_e_in_giapponese():
    _, en = await _get("/oauth/callback", "en-GB,en;q=0.8")
    _, ja = await _get("/oauth/callback", "ja")
    assert "incomplete" in en.lower() and "Link incompleto" not in en
    assert "Link incompleto" not in ja and 'lang="ja"' in ja


@pytest.mark.asyncio
async def test_senza_intestazione_resta_italiano():
    _, it = await _get("/oauth/callback")
    assert "Link incompleto o scaduto." in it and 'lang="it"' in it


@pytest.mark.asyncio
async def test_pagina_di_successo_nella_lingua_del_browser():
    from core.restore_orchestrator import ExchangedToken
    from datetime import datetime, timedelta, timezone

    token = ExchangedToken(access_token="a", refresh_token="r", expires_at=datetime.now(timezone.utc) + timedelta(days=7))
    stato, testo = await _get(_url_di_callback(100, 0), "de-DE,de;q=0.9", _FakeOrchestrator(token=token))
    assert stato == 200 and "gespeichert" in testo.lower() and "Autorizzazione" not in testo


@pytest.mark.asyncio
async def test_lingua_del_server_se_il_browser_non_aiuta(clean_db):
    from core.database import db

    await db.ensure_guild_exists(100, language="en")
    _, testo = await _get("/oauth/callback?code=x&state=non-valido.firma", "xx-YY")
    # lo state non si decodifica: nessun server noto, quindi italiano; con uno state buono si usa il server
    assert "Link non valido" in testo
    from core.restore_orchestrator import ExchangedToken
    from datetime import datetime, timedelta, timezone

    token = ExchangedToken(access_token="a", refresh_token="r", expires_at=datetime.now(timezone.utc) + timedelta(days=7))
    stato, testo = await _get(_url_di_callback(100, 0), "xx-YY", _FakeOrchestrator(token=token))
    assert stato == 200 and "Autorizzazione" not in testo and "saved" in testo.lower()
