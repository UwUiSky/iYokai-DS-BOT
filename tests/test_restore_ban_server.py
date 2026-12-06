"""
tests/test_restore_ban_server.py
================================
Il ban nel server principale resta anche senza token e dopo la cancellazione dei dati
dell'utente (D169, #173 voce 1).
"""
import dataclasses
from datetime import datetime, timedelta, timezone

import pytest

import tests.test_restore_cog_behavior as T
from tests.test_restore_cog_behavior import (  # noqa: F401
    CHIAVE_TEST, _consenso, _FakeBot, _FakeInteraction, _FakeUser, _patch_repos, database,
)
from cogs.utility.restore import RestoreCog
from core.forget_user_service import dimentica_utente


class _G:
    id = 100


@pytest.fixture
async def pulito(database):
    await database.pool.execute("DELETE FROM restore_ban_server")
    yield database
    await database.pool.execute("DELETE FROM restore_ban_server")


def _scadenza():
    return datetime.now(timezone.utc) + timedelta(days=7)


async def _prepara(database, monkeypatch, utente_id=1):
    snap, oauth, _v, brepo = _patch_repos(monkeypatch, database)
    import cogs.utility.restore as rm

    monkeypatch.setattr(rm, "db", database)
    monkeypatch.setattr(rm, "config", dataclasses.replace(rm.config, OAUTH_ENCRYPTION_KEY=CHIAVE_TEST))
    await brepo.define_main(100)
    await brepo.define_backup(100, 200)
    await snap.save_snapshot(100, [(utente_id, "Utente", None)])
    await _consenso(database, 100, [utente_id])
    return oauth


@pytest.mark.asyncio
async def test_bannato_senza_token_non_riceve_il_link(pulito, monkeypatch):
    oauth = await _prepara(pulito, monkeypatch)
    utente = _FakeUser(1)
    cog = RestoreCog(bot=_FakeBot({1: utente}))
    await cog.on_member_ban(_G(), utente)
    interaction = _FakeInteraction(guild_id=200)
    await cog.restore_users.callback(cog, interaction, "100")
    assert utente.messaggi_ricevuti == []
    assert await oauth.save_token(100, 1, "a", "r", _scadenza()) is False


@pytest.mark.asyncio
async def test_il_ban_resta_dopo_la_cancellazione_dei_dati(pulito, monkeypatch):
    oauth = await _prepara(pulito, monkeypatch)
    await oauth.save_token(100, 1, "a", "r", _scadenza())
    cog = RestoreCog(bot=_FakeBot({}))
    await cog.on_member_ban(_G(), _FakeUser(1))
    await dimentica_utente(pulito.pool, 1)
    assert await oauth.e_bannato(100, 1) is True
    assert await oauth.save_token(100, 1, "a", "r", _scadenza()) is False


@pytest.mark.asyncio
async def test_il_ban_toglie_i_token_cifrati(pulito, monkeypatch):
    oauth = await _prepara(pulito, monkeypatch)
    await oauth.save_token(100, 1, "a", "r", _scadenza())
    await RestoreCog(bot=_FakeBot({})).on_member_ban(_G(), _FakeUser(1))
    assert await oauth.get_token(100, 1) is None
    assert await pulito.pool.fetchval(
        "SELECT count(*) FROM restore_oauth_tokens WHERE source_guild_id = 100 AND user_id = 1"
    ) == 0


@pytest.mark.asyncio
async def test_lo_sban_toglie_il_segno(pulito, monkeypatch):
    oauth = await _prepara(pulito, monkeypatch)
    cog = RestoreCog(bot=_FakeBot({}))
    await cog.on_member_ban(_G(), _FakeUser(1))
    await cog.on_member_unban(_G(), _FakeUser(1))
    assert await oauth.e_bannato(100, 1) is False
    assert await oauth.save_token(100, 1, "a", "r", _scadenza()) is True
