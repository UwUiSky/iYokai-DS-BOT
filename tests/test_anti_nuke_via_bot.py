"""
tests/test_anti_nuke_via_bot.py
===============================
B6: ban, kick, softban e tempban fatti TRAMITE il bot contano per l'anti-nuke sul moderatore vero, una volta sola,
dal punto in cui nasce il caso.
"""

import asyncio
from unittest.mock import AsyncMock

import pytest

from core import caso_eventi
from core.command_groups import CogConGruppi
from core.repositories.moderation_repo import moderation_repo
from core.security_logic import AntiNukeConfig
from tests.test_anti_nuke_behavior import (  # noqa: F401
    ACTOR_ID,
    BOT_ID,
    GUILD_ID,
    _FakeGuild,
    _FakeMember,
    _FakeUser,
    _bot_finto,
    _salva_config,
    contesto,
)
from cogs.security.anti_nuke import AntiNukeCog


@pytest.fixture
async def scena(contesto, monkeypatch):
    monkeypatch.setattr(moderation_repo, "_pool_provider", lambda: contesto.pool)
    await contesto.pool.execute("DELETE FROM moderation_cases WHERE guild_id = $1", GUILD_ID)
    await contesto.pool.execute("DELETE FROM moderation_case_counters WHERE guild_id = $1", GUILD_ID)
    await _salva_config(AntiNukeConfig(enabled=True, ban_kick_max=2, punish_action="strip_roles"))
    guild = _FakeGuild(GUILD_ID, _FakeUser(1), owner_id=1)
    membro = _FakeMember(ACTOR_ID, guild)
    guild._members[ACTOR_ID] = membro
    bot = _bot_finto()
    bot.get_guild.return_value = guild
    cog = AntiNukeCog(bot=bot)
    # i gruppi di comandi qui non servono (il bot è finto): si prova la registrazione dell'anti-nuke
    monkeypatch.setattr(CogConGruppi, "cog_load", AsyncMock())
    monkeypatch.setattr(CogConGruppi, "cog_unload", AsyncMock())
    await cog.cog_load()
    yield membro
    await cog.cog_unload()


async def _casi(quanti, azione="ban", moderatore=ACTOR_ID, **kw):
    for i in range(quanti):
        await moderation_repo.create_case(GUILD_ID, 5000 + i, moderatore, azione, **kw)
    await asyncio.gather(*list(caso_eventi._in_corso))


@pytest.mark.parametrize("azione", ["ban", "kick", "softban", "tempban"])
async def test_il_moderatore_rubato_si_ferma(scena, azione):
    await _casi(3, azione)
    assert scena.roles_removed


@pytest.mark.parametrize("kw", [
    {"moderatore": BOT_ID},  # azioni automatiche del bot
    {"moderatore": 1},  # il proprietario
    {"origine": "automod"},
    {"origine": "esterno"},  # fatte fuori dal bot: le conta già il registro di Discord
    {"conta_antinuke": False},  # azioni di massa (hanno il loro tetto) e casi solo registrati
    {"azione": "warn"},
])
async def test_cosa_non_conta(scena, kw):
    await _casi(5, **kw)
    assert not scena.roles_removed


async def test_ogni_caso_conta_una_volta(scena):
    await _casi(2)
    assert not scena.roles_removed
