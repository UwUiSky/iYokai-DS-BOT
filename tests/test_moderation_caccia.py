"""
tests/test_moderation_caccia.py
===============================
Correzioni dalla caccia ai bug della moderazione (MOD1): gerarchia su untimeout/unmute,
permessi nel canale scelto, ecc.
Funzioni coperte: SPEC §moderazione
"""
from unittest.mock import AsyncMock, MagicMock

import pytest

from core.database import db
from tests.support.discord_fakes import fake_guild, fake_interaction, fake_member, fake_role

SERVER = 100


@pytest.fixture(autouse=True)
async def _ambiente(monkeypatch, clean_db):
    import core.database as database_module
    from cogs.moderation._shared import MODULE_ACTIONS

    monkeypatch.setattr(database_module.db, "_pool", clean_db)
    database_module.db._modules_cache.clear()
    await db.set_module_active_for_guild(SERVER, MODULE_ACTIONS, True)
    yield
    database_module.db._modules_cache.clear()


def _scena():
    """Moderatore con ruolo in posizione 3, bersaglio (un admin) in posizione 10, bot in 20."""
    bot = fake_member(999, bot=True, roles=[fake_role(role_id=20, position=20)])
    server = fake_guild(SERVER, owner_id=1, me=bot)
    moderatore = fake_member(7, roles=[fake_role(role_id=3, position=3)])
    admin = fake_member(55, roles=[fake_role(role_id=10, position=10)])
    moderatore.guild = server
    admin.guild = server
    server.get_member = MagicMock(side_effect=lambda i: {7: moderatore, 55: admin, 999: bot}.get(i))
    return server, moderatore, admin


async def test_controllo_della_scena_check_can_moderate_rifiuta():
    """La scena è giusta: sul timeout vero il moderatore viene fermato dalla gerarchia."""
    from cogs.moderation._shared import check_can_moderate

    server, moderatore, admin = _scena()
    interazione = fake_interaction(guild=server, user=moderatore)
    assert await check_can_moderate(interazione, admin) is False


async def test_untimeout_rispetta_la_gerarchia(monkeypatch):
    from cogs.moderation import actions

    monkeypatch.setattr(actions, "post_to_mod_log", AsyncMock())
    server, moderatore, admin = _scena()
    admin.timeout = AsyncMock()
    interazione = fake_interaction(guild=server, user=moderatore)
    cog = actions.ModerationActionsCog(MagicMock())

    await cog.untimeout.callback(cog, interazione, admin)

    admin.timeout.assert_not_awaited()


async def test_unmute_rispetta_la_gerarchia(monkeypatch):
    from cogs.moderation import softban_mute
    from cogs.moderation.softban_mute import SETTING_MUTE_ROLE_ID

    monkeypatch.setattr(softban_mute, "post_to_mod_log", AsyncMock())
    server, moderatore, admin = _scena()
    ruolo_mute = fake_role(role_id=4, position=4)
    admin.roles = [*admin.roles, ruolo_mute]
    server.get_role = MagicMock(side_effect=lambda i: ruolo_mute if i == 4 else None)
    await db.set_guild_setting(SERVER, SETTING_MUTE_ROLE_ID, 4)
    await db.set_guild_setting(SERVER, "mod_motivo_obbligatorio", False)
    admin.remove_roles = AsyncMock()
    admin.add_roles = AsyncMock()
    interazione = fake_interaction(guild=server, user=moderatore)
    cog = softban_mute.ModerationSoftbanMuteCog(MagicMock())

    await cog.unmute_role.callback(cog, interazione, admin, None)

    admin.remove_roles.assert_not_awaited()


async def test_unlock_controlla_i_permessi_nel_canale_scelto():
    """Chi ha solo «Moderare i membri» e non vede #annunci non deve poterlo aprire a tutti."""
    import discord
    from cogs.moderation._shared import MODULE_CHANNEL_CONTROL
    from cogs.moderation.channel_control import ModerationChannelControlCog
    from tests.support.discord_fakes import fake_text_channel

    await db.set_module_active_for_guild(SERVER, MODULE_CHANNEL_CONTROL, True)
    server, moderatore, _ = _scena()
    annunci = fake_text_channel(6006, "annunci")
    annunci.guild = server
    annunci.overwrites_for = MagicMock(return_value=discord.PermissionOverwrite(send_messages=False))
    annunci.permissions_for = MagicMock(return_value=discord.Permissions.none())  # il moderatore non lo vede
    annunci.set_permissions = AsyncMock()
    interazione = fake_interaction(guild=server, user=moderatore)
    cog = ModerationChannelControlCog(MagicMock())

    await cog.unlock.callback(cog, interazione, annunci)

    annunci.set_permissions.assert_not_awaited()


async def _canale_senza_permessi(server):
    import discord
    from cogs.moderation._shared import MODULE_CHANNEL_CONTROL
    from tests.support.discord_fakes import fake_text_channel

    await db.set_module_active_for_guild(SERVER, MODULE_CHANNEL_CONTROL, True)
    annunci = fake_text_channel(6006, "annunci")
    annunci.guild = server
    annunci.overwrites_for = MagicMock(return_value=discord.PermissionOverwrite())
    annunci.permissions_for = MagicMock(return_value=discord.Permissions.none())
    annunci.set_permissions = AsyncMock()
    annunci.edit = AsyncMock()
    return annunci


async def test_lock_controlla_i_permessi_nel_canale_scelto():
    from cogs.moderation.channel_control import ModerationChannelControlCog

    server, moderatore, _ = _scena()
    annunci = await _canale_senza_permessi(server)
    interazione = fake_interaction(guild=server, user=moderatore)
    cog = ModerationChannelControlCog(MagicMock())

    await cog.lock.callback(cog, interazione, annunci)

    annunci.set_permissions.assert_not_awaited()


async def test_slowmode_controlla_i_permessi_nel_canale_scelto():
    from cogs.moderation.channel_control import ModerationChannelControlCog

    server, moderatore, _ = _scena()
    annunci = await _canale_senza_permessi(server)
    interazione = fake_interaction(guild=server, user=moderatore)
    cog = ModerationChannelControlCog(MagicMock())

    await cog.slowmode.callback(cog, interazione, 10, annunci)

    annunci.edit.assert_not_awaited()


async def test_lock_con_il_permesso_nel_canale_funziona():
    import discord
    from cogs.moderation.channel_control import ModerationChannelControlCog

    server, moderatore, _ = _scena()
    annunci = await _canale_senza_permessi(server)
    annunci.permissions_for = MagicMock(
        return_value=discord.Permissions(view_channel=True, manage_channels=True)
    )
    interazione = fake_interaction(guild=server, user=moderatore)
    cog = ModerationChannelControlCog(MagicMock())

    await cog.lock.callback(cog, interazione, annunci)

    annunci.set_permissions.assert_awaited_once()


async def _warn_a(utente: int) -> int:
    from core.repositories.moderation_repo import moderation_repo

    return await moderation_repo.create_case(
        guild_id=SERVER, user_id=utente, moderator_id=1, action_type="warn", reason="prova"
    )


async def test_un_moderatore_non_toglie_i_warn_dati_a_se_stesso():
    from cogs.moderation._shared import MODULE_CASE_SYSTEM
    from cogs.moderation.case_system import ModerationCaseSystemCog
    from core.repositories.moderation_repo import moderation_repo

    await db.set_module_active_for_guild(SERVER, MODULE_CASE_SYSTEM, True)
    server, moderatore, _ = _scena()
    numero = await _warn_a(moderatore.id)
    interazione = fake_interaction(guild=server, user=moderatore)
    cog = ModerationCaseSystemCog(MagicMock())

    await cog.warn_remove.callback(cog, interazione, numero)

    assert (await moderation_repo.get_case(SERVER, numero)).active is True
    assert "a te stesso" in interazione.response.send_message.await_args.args[0]


async def test_un_moderatore_toglie_i_warn_degli_altri():
    from cogs.moderation._shared import MODULE_CASE_SYSTEM
    from cogs.moderation.case_system import ModerationCaseSystemCog
    from core.repositories.moderation_repo import moderation_repo

    await db.set_module_active_for_guild(SERVER, MODULE_CASE_SYSTEM, True)
    server, moderatore, admin = _scena()
    numero = await _warn_a(admin.id)
    interazione = fake_interaction(guild=server, user=moderatore)
    cog = ModerationCaseSystemCog(MagicMock())

    await cog.warn_remove.callback(cog, interazione, numero)

    assert (await moderation_repo.get_case(SERVER, numero)).active is False


async def test_il_proprietario_toglie_anche_i_suoi_warn():
    from cogs.moderation._shared import MODULE_CASE_SYSTEM
    from cogs.moderation.case_system import ModerationCaseSystemCog
    from core.repositories.moderation_repo import moderation_repo

    await db.set_module_active_for_guild(SERVER, MODULE_CASE_SYSTEM, True)
    server, _, _ = _scena()
    proprietario = fake_member(1)
    numero = await _warn_a(proprietario.id)
    interazione = fake_interaction(guild=server, user=proprietario)
    cog = ModerationCaseSystemCog(MagicMock())

    await cog.warn_remove.callback(cog, interazione, numero)

    assert (await moderation_repo.get_case(SERVER, numero)).active is False


def test_il_testo_delle_scelte_del_panico_e_nella_lingua_scelta():
    from cogs.security.lockdown import LockdownCog
    from core.repositories.lockdown_repo import ConfigBlocco

    config = ConfigBlocco(ruoli_avviso=(5,), categorie_escluse=(), sblocco_auto_minuti=30, solo_proprietario=True, automatico=False)
    it = LockdownCog._testo_config(config, "it")
    en = LockdownCog._testo_config(config, "en-US")
    assert "Ruoli avvisati" in it and "dopo 30 minuti" in it and "nessuna" in it
    assert "Roles notified" in en and "after 30 minutes" in en and "none" in en
    assert "Ruoli avvisati" not in en and "nessuna" not in en


def test_lo_stato_del_blocco_e_tradotto():
    from cogs.security.lockdown import _nome_stato

    assert _nome_stato("in_riapertura", "it") == "in riapertura"
    assert _nome_stato("in_riapertura", "en-US") == "reopening"
    assert _nome_stato("sconosciuto_x", "en-US") == "sconosciuto x"
