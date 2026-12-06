"""
tests/test_restore_permessi.py
==============================
`/admin-backup ripristino utenti` e `modo` seguono i livelli BKP-018 come `promuovi` (#173 voce 2).
"""
from types import SimpleNamespace

import pytest

from tests.test_restore_cog_behavior import (  # noqa: F401
    _FakeBot, _FakeInteraction, _FakeUser, _patch_repos, database,
)
from cogs.utility.restore import RestoreCog


def _admin_non_owner(guild_id=200):
    i = _FakeInteraction(guild_id=guild_id)
    i.user = SimpleNamespace(id=77, guild_permissions=SimpleNamespace(administrator=True))
    return i


@pytest.mark.asyncio
async def test_utenti_rifiutato_a_un_admin_non_owner(database, monkeypatch):
    snap, _o, _v, brepo = _patch_repos(monkeypatch, database)
    import cogs.utility.restore as rm

    monkeypatch.setattr(rm, "db", database)
    await brepo.define_main(100)
    await brepo.define_backup(100, 200)
    await snap.save_snapshot(100, [(1, "U", None)])
    utente = _FakeUser(1)
    cog = RestoreCog(bot=_FakeBot({1: utente}))
    interaction = _admin_non_owner()
    await cog.restore_users.callback(cog, interaction, "100")
    assert utente.messaggi_ricevuti == []
    assert interaction.response.sent_messages, "serve una risposta che spiega il rifiuto"
    assert not interaction.response.deferred


@pytest.mark.asyncio
async def test_modo_rifiutato_a_un_admin_non_owner(database, monkeypatch):
    _patch_repos(monkeypatch, database)
    import cogs.utility.restore as rm

    monkeypatch.setattr(rm, "db", database)
    cog = RestoreCog(bot=_FakeBot({}))
    interaction = _admin_non_owner()
    scelta = SimpleNamespace(value="classic_invite", name="x")
    await cog.configura_restore.callback(cog, interaction, scelta)
    assert await database.get_guild_setting(200, "backup_restore_mode", "nessuno") == "nessuno"
    assert interaction.response.sent_messages
