"""
tests/test_automod_modifica_fuori_cache.py
==========================================
B5: un messaggio uscito dalla cache e modificato in phishing si controlla lo stesso, una volta sola e con un tetto.
"""

from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord
import pytest

from tests.support.area import area
automod_module = area("cogs.automod.automod")
from cogs.automod.automod import AutomodCog
from tests.test_automod_advanced_behavior import (  # noqa: F401
    GUILD_ID,
    _FakeGuild,
    _FakeMember,
    _FakeMessage,
    _FakeTextChannel,
    contesto,
)


def _payload(edited_at, cached=None, embeds=()):
    guild = _FakeGuild(GUILD_ID)
    m = _FakeMessage(guild, _FakeMember(42, guild), _FakeTextChannel(5), content="x")
    m.edited_at, m.embeds = edited_at, list(embeds)
    return SimpleNamespace(cached_message=cached, message=m)


@pytest.fixture
def cog(monkeypatch):
    automod_module._modifiche.__init__()
    c = AutomodCog(bot=None)
    monkeypatch.setattr(c, "_controlla", AsyncMock())
    return c


async def test_fuori_cache_si_controlla(cog):
    p = _payload(discord.utils.utcnow())
    await cog.on_raw_message_edit(p)
    cog._controlla.assert_awaited_once_with(p.message, modificato=True, solo_embed=False)


async def test_in_cache_no_perche_ci_pensa_on_message_edit(cog):
    await cog.on_raw_message_edit(_payload(discord.utils.utcnow(), cached=object()))
    cog._controlla.assert_not_awaited()


async def test_senza_modifica_del_testo_si_guardano_solo_gli_embed(cog):
    vecchio = discord.utils.utcnow() - timedelta(days=2)
    for quando in (None, vecchio):
        await cog.on_raw_message_edit(_payload(quando))
    cog._controlla.assert_not_awaited()
    p = _payload(None, embeds=[discord.Embed(description="x")])
    await cog.on_raw_message_edit(p)
    cog._controlla.assert_awaited_once_with(p.message, modificato=True, solo_embed=True)


async def test_ha_un_tetto(cog):
    for _ in range(automod_module.MAX_MODIFICHE_UTENTE + 5):
        await cog.on_raw_message_edit(_payload(discord.utils.utcnow()))
    assert cog._controlla.await_count == automod_module.MAX_MODIFICHE_UTENTE
