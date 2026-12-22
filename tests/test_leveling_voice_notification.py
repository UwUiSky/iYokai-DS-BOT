"""
tests/test_leveling_voice_notification.py
==============================================
Test della notifica di level-up per XP vocale (SPEC.md §15.12) — il
comportamento REALE di _process_guild_voice_xp(), non solo che il
cog carica. Mandata nel canale VOCALE stesso (discord.VoiceChannel
eredita da Messageable, verificato prima di scrivere il codice), non
in un canale testuale a parte.
"""

import pytest

from cogs.leveling.leveling import LevelingCog
from core.repositories.leveling_repo import VoiceMinuteGrant
from tests.support.area import area


class _FakeVoiceState:
    def __init__(self, self_deaf: bool = False, self_mute: bool = False) -> None:
        self.self_deaf = self_deaf
        self.self_mute = self_mute


class _FakeMember:
    def __init__(self, member_id: int, bot: bool = False, voice=None) -> None:
        self.id = member_id
        self.bot = bot
        self.voice = voice or _FakeVoiceState()
        self.mention = f"<@{member_id}>"


class _FakeVoiceChannel:
    def __init__(self, channel_id: int, members: list[_FakeMember]) -> None:
        self.id = channel_id
        self.members = members
        self.sent_messages: list[str] = []

    async def send(self, content: str, **kwargs) -> None:
        self.sent_messages.append(content)


class _FakeGuild:
    def __init__(self, guild_id: int, voice_channels: list[_FakeVoiceChannel]) -> None:
        self.id = guild_id
        self.voice_channels = voice_channels
        self.afk_channel = None


@pytest.fixture
async def cog_e_repo(monkeypatch):
    leveling_module = area("cogs.leveling.leveling")

    # SEC-10: _process_guild_voice_xp ora controlla anche la
    # blacklist per ogni membro — qui non è quello sotto test, quindi
    # si disattiva (nessun utente in blacklist).
    async def mai_bloccato(user_ids):
        return set()

    monkeypatch.setattr(leveling_module.blacklist_repo, "blacklisted_among", mai_bloccato)

    cog = LevelingCog(bot=None)
    cog.cog_unload()  # ferma subito il task periodico avviato nel costruttore

    chiamate_add_voice_minute: list = []

    class _RepoFinto:
        async def add_voice_minutes(self, guild_id, presenze, **_impostazioni):
            return {utente: chiamate_add_voice_minute.pop(0) for utente, _, _ in presenze}

    class _RewardRepoFinto:
        async def get_rewards_up_to_level(self, guild_id, level):
            return []  # nessun ruolo-premio configurato - non è quello sotto test qui

        async def ha_requisiti_vocali(self, guild_id):
            return False

    monkeypatch.setattr(leveling_module, "leveling_repo", _RepoFinto())
    monkeypatch.setattr(leveling_module, "level_reward_repo", _RewardRepoFinto())
    return cog, chiamate_add_voice_minute


@pytest.mark.asyncio
async def test_level_up_vocale_manda_la_notifica_nel_canale_vocale(cog_e_repo):
    cog, risultati_preimpostati = cog_e_repo

    membro = _FakeMember(member_id=1)
    canale = _FakeVoiceChannel(channel_id=100, members=[membro])
    guild = _FakeGuild(guild_id=1, voice_channels=[canale])

    risultati_preimpostati.append(
        VoiceMinuteGrant(xp_granted=10, coins_granted=1, leveled_up=True, new_level=5)
    )

    await cog._process_guild_voice_xp(guild)

    assert len(canale.sent_messages) == 1
    assert "livello **5**" in canale.sent_messages[0]
    assert membro.mention in canale.sent_messages[0]


@pytest.mark.asyncio
async def test_nessun_level_up_non_manda_nulla(cog_e_repo):
    cog, risultati_preimpostati = cog_e_repo

    membro = _FakeMember(member_id=1)
    canale = _FakeVoiceChannel(channel_id=100, members=[membro])
    guild = _FakeGuild(guild_id=1, voice_channels=[canale])

    risultati_preimpostati.append(
        VoiceMinuteGrant(xp_granted=10, coins_granted=1, leveled_up=False, new_level=4)
    )

    await cog._process_guild_voice_xp(guild)

    assert canale.sent_messages == []


@pytest.mark.asyncio
async def test_grant_none_non_manda_nulla_ne_solleva(cog_e_repo):
    cog, risultati_preimpostati = cog_e_repo

    membro = _FakeMember(member_id=1)
    canale = _FakeVoiceChannel(channel_id=100, members=[membro])
    guild = _FakeGuild(guild_id=1, voice_channels=[canale])

    risultati_preimpostati.append(None)  # non idoneo (anti-farm)

    await cog._process_guild_voice_xp(guild)  # non deve sollevare

    assert canale.sent_messages == []
