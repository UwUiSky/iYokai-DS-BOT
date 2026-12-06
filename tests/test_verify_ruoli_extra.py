"""
tests/test_verify_ruoli_extra.py
================================
Verify: ruolo «non verificato» all'ingresso, ruoli extra alla verifica,
verifica a mano, ricerca tentativi e statistiche (VER-014, 015, 016, 030, 031).
"""

import pytest
from unittest.mock import AsyncMock


from cogs.security.verify import (
    SETTING_RUOLI_EXTRA,
    SETTING_RUOLO_NON_VERIFICATO,
)
from core.database import db
from core.repositories.verify_repo import VerifyConfig, verify_repo
from tests.support.discord_fakes import fake_interaction, fake_member, fake_role
from tests.test_verify_risposta_subito import GUILD_ID, UTENTE_ID, Scenario, scenario  # noqa: F401


def _ruoli(scena):
    scena.extra = fake_role(role_id=501, name="Extra", position=1)
    scena.non_ver = fake_role(role_id=502, name="Non verificato", position=1)
    mappa = {r.id: r for r in (scena.ruolo, scena.extra, scena.non_ver)}
    scena.server.get_role.side_effect = lambda i: mappa.get(i)


@pytest.fixture
def config_rimasta_in_cache():
    """Come se un test di prima avesse lasciato la configurazione in cache (età minima 10 giorni)."""
    verify_repo._config_cache.set(GUILD_ID, VerifyConfig(GUILD_ID, "button", 1, None, None, None, 10, 0, False))
    yield
    verify_repo._config_cache.clear()


# #169: la cache della configurazione di un test non passa al test dopo (il database si svuota, la cache no).
async def test_la_configurazione_in_cache_non_passa_da_un_test_all_altro(config_rimasta_in_cache, scenario):
    assert (await verify_repo.get_config(GUILD_ID)).min_account_age_days == 0


async def test_all_ingresso_arriva_il_ruolo_non_verificato(scenario):
    _ruoli(scenario)
    await db.set_guild_setting(GUILD_ID, SETTING_RUOLO_NON_VERIFICATO, scenario.non_ver.id)
    nuovo = fake_member(UTENTE_ID)
    nuovo.guild = scenario.server
    nuovo.add_roles = AsyncMock()

    await scenario.cog.on_member_join(nuovo)

    assert nuovo.add_roles.call_args.args[0].id == 502


async def test_senza_impostazione_nessun_ruolo_all_ingresso(scenario):
    _ruoli(scenario)
    nuovo = fake_member(UTENTE_ID)
    nuovo.guild = scenario.server
    nuovo.add_roles = AsyncMock()
    await scenario.cog.on_member_join(nuovo)
    nuovo.add_roles.assert_not_awaited()


async def test_verifica_dona_ruoli_extra_e_toglie_non_verificato(scenario):
    _ruoli(scenario)
    await scenario.configura(captcha=False)
    await db.set_guild_setting(GUILD_ID, SETTING_RUOLI_EXTRA, [501])
    await db.set_guild_setting(GUILD_ID, SETTING_RUOLO_NON_VERIFICATO, 502)
    scenario.utente.roles = [scenario.non_ver]
    scenario.utente.remove_roles = AsyncMock()
    scenario.utente.add_roles = AsyncMock()

    esito = await scenario.cog.run_checks_and_finalize(scenario.server, scenario.utente, True)

    assert esito.success
    assert [r.id for r in scenario.utente.add_roles.call_args.args] == [500, 501]
    assert scenario.utente.remove_roles.call_args.args[0].id == 502


async def test_verifica_a_mano_senza_controlli_e_registrata(scenario, clean_db):
    _ruoli(scenario)
    await scenario.configura(captcha=True)
    scenario.utente.add_roles = AsyncMock()
    staff = fake_interaction(guild=scenario.server, user=fake_member(1))

    await scenario.cog.manual_cmd.callback(scenario.cog, staff, scenario.utente)

    scenario.utente.add_roles.assert_awaited()
    tentativi = await verify_repo.get_recent_attempts(GUILD_ID, UTENTE_ID)
    assert tentativi[0][0] is True and "a mano" in tentativi[0][1]


async def test_tentativi_e_statistiche(scenario):
    await verify_repo.log_attempt(GUILD_ID, UTENTE_ID, False, "Captcha verification failed.")
    await verify_repo.log_attempt(GUILD_ID, UTENTE_ID, True, "All checks passed.")
    await verify_repo.log_attempt(GUILD_ID, 77, True, "All checks passed.")

    assert (await verify_repo.statistiche(GUILD_ID, 7))["completate"] == 2
    assert (await verify_repo.statistiche(999, 7))["completate"] == 0

    staff = fake_interaction(guild=scenario.server, user=fake_member(1))
    await scenario.cog.attempts_cmd.callback(scenario.cog, staff, scenario.utente, False)
    assert "Captcha" in staff.response.send_message.call_args.kwargs["embed"].description
    await scenario.cog.stats_cmd.callback(scenario.cog, staff, 7)
    assert "2" in staff.response.send_message.call_args.args[0]  # completate


async def test_non_verificato_uguale_al_ruolo_di_verifica_non_viene_tolto(scenario):
    _ruoli(scenario)
    await scenario.configura(captcha=False)
    await db.set_guild_setting(GUILD_ID, SETTING_RUOLO_NON_VERIFICATO, scenario.ruolo.id)
    scenario.utente.roles = [scenario.ruolo]
    scenario.utente.remove_roles = AsyncMock()
    scenario.utente.add_roles = AsyncMock()

    assert await scenario.cog.dai_ruoli_di_verifica(scenario.server, scenario.utente, scenario.ruolo.id)

    scenario.utente.remove_roles.assert_not_awaited()


async def test_ruolo_di_verifica_sopra_il_bot_non_completa_e_tiene_il_non_verificato(scenario):
    _ruoli(scenario)
    await scenario.configura(captcha=False)
    scenario.ruolo.position = 99  # sopra il bot (50)
    await db.set_guild_setting(GUILD_ID, SETTING_RUOLO_NON_VERIFICATO, scenario.non_ver.id)
    scenario.utente.roles = [scenario.non_ver]
    scenario.utente.remove_roles = AsyncMock()
    scenario.utente.add_roles = AsyncMock()

    assert not await scenario.cog.dai_ruoli_di_verifica(scenario.server, scenario.utente, scenario.ruolo.id)

    scenario.utente.add_roles.assert_not_awaited()
    scenario.utente.remove_roles.assert_not_awaited()
    esito = await scenario.cog.run_checks_and_finalize(scenario.server, scenario.utente, True)
    assert "non sono riuscito a darti il ruolo" in esito.reason


async def test_non_verificato_sopra_il_bot_non_si_prova_a_togliere(scenario):
    _ruoli(scenario)
    await scenario.configura(captcha=False)
    scenario.non_ver.position = 99
    await db.set_guild_setting(GUILD_ID, SETTING_RUOLO_NON_VERIFICATO, scenario.non_ver.id)
    scenario.utente.roles = [scenario.non_ver]
    scenario.utente.remove_roles = AsyncMock()
    scenario.utente.add_roles = AsyncMock()

    assert await scenario.cog.dai_ruoli_di_verifica(scenario.server, scenario.utente, scenario.ruolo.id)

    scenario.utente.remove_roles.assert_not_awaited()


async def test_opzioni_salva_non_verificato_e_massimo_tre_extra(scenario):
    _ruoli(scenario)
    extra = [fake_role(role_id=600 + i, name=f"E{i}", position=1) for i in range(3)]
    scenario.server.get_role.side_effect = None
    admin = fake_member(1)
    inter = fake_interaction(guild=scenario.server, user=admin)
    admin.top_role = fake_role(role_id=7, position=40)

    await scenario.cog.options_cmd.callback(
        scenario.cog, inter, scenario.non_ver, extra[0], extra[1], extra[2], False
    )

    assert await db.get_guild_setting(GUILD_ID, SETTING_RUOLO_NON_VERIFICATO) == 502
    assert await db.get_guild_setting(GUILD_ID, SETTING_RUOLI_EXTRA) == [600, 601, 602]


async def test_opzioni_rifiuta_un_ruolo_non_assegnabile(scenario):
    _ruoli(scenario)
    alto = fake_role(role_id=700, name="Alto", position=99)  # sopra il bot
    admin = fake_member(1)
    admin.top_role = fake_role(role_id=7, position=120)
    inter = fake_interaction(guild=scenario.server, user=admin)

    await scenario.cog.options_cmd.callback(scenario.cog, inter, alto, None, None, None, False)

    assert await db.get_guild_setting(GUILD_ID, SETTING_RUOLO_NON_VERIFICATO) is None
    assert "sopra" in inter.response.send_message.call_args.args[0]


async def test_opzioni_azzera_toglie_le_impostazioni(scenario):
    await db.set_guild_setting(GUILD_ID, SETTING_RUOLO_NON_VERIFICATO, 502)
    await db.set_guild_setting(GUILD_ID, SETTING_RUOLI_EXTRA, [501])
    inter = fake_interaction(guild=scenario.server, user=fake_member(1))

    await scenario.cog.options_cmd.callback(scenario.cog, inter, None, None, None, None, True)

    assert await db.get_guild_setting(GUILD_ID, SETTING_RUOLO_NON_VERIFICATO) is None
    assert not await db.get_guild_setting(GUILD_ID, SETTING_RUOLI_EXTRA)


async def test_ingresso_di_un_bot_o_a_modulo_spento_non_da_il_ruolo(scenario):
    from cogs.security.verify import MODULE_VERIFY

    _ruoli(scenario)
    await db.set_guild_setting(GUILD_ID, SETTING_RUOLO_NON_VERIFICATO, scenario.non_ver.id)
    robot = fake_member(UTENTE_ID, bot=True)
    robot.guild = scenario.server
    robot.add_roles = AsyncMock()
    await scenario.cog.on_member_join(robot)
    robot.add_roles.assert_not_awaited()

    await db.set_module_active_for_guild(GUILD_ID, MODULE_VERIFY, False)
    persona = fake_member(UTENTE_ID)
    persona.guild = scenario.server
    persona.add_roles = AsyncMock()
    await scenario.cog.on_member_join(persona)
    persona.add_roles.assert_not_awaited()


async def test_extra_non_assegnabili_sono_saltati_ma_la_verifica_riesce(scenario):
    _ruoli(scenario)
    scenario.extra.position = 99  # sopra il bot: non assegnabile
    await db.set_guild_setting(GUILD_ID, SETTING_RUOLI_EXTRA, [501])
    scenario.utente.roles = []
    scenario.utente.add_roles = AsyncMock()

    assert await scenario.cog.dai_ruoli_di_verifica(scenario.server, scenario.utente, scenario.ruolo.id)

    assert [r.id for r in scenario.utente.add_roles.call_args.args] == [500]


async def test_verifica_a_mano_senza_configurazione_non_fa_niente(scenario):
    scenario.utente.add_roles = AsyncMock()
    inter = fake_interaction(guild=scenario.server, user=fake_member(1))

    await scenario.cog.manual_cmd.callback(scenario.cog, inter, scenario.utente)

    scenario.utente.add_roles.assert_not_awaited()
    assert "Configura" in inter.response.send_message.call_args.args[0]


def canale_finto(canale_id):
    from unittest.mock import MagicMock

    import discord

    canale = MagicMock(spec=discord.TextChannel)
    canale.id = canale_id
    return canale


async def test_log_compatto_si_salva_dalle_opzioni_e_cambia_la_scheda(scenario):
    """VER-029: una riga sola (description) invece dei campi Utente e Motivo."""
    from unittest.mock import create_autospec

    import discord
    from discord import app_commands

    from cogs.security.verify import SETTING_LOG_COMPATTO

    canale = create_autospec(discord.TextChannel, instance=True)
    scenario.server.get_channel.side_effect = lambda i: canale if i == 77 else None
    admin = fake_member(user_id=1, name="owner")
    await scenario.cog.setup_cmd.callback(
        scenario.cog, fake_interaction(guild=scenario.server, user=admin),
        app_commands.Choice(name="Button", value="button"), scenario.ruolo, 0, 0, False, canale_finto(77),
    )

    await scenario.cog.run_checks_and_finalize(scenario.server, scenario.utente, True)
    completa = canale.send.call_args.kwargs["embed"]
    assert len(completa.fields) == 2 and not completa.description

    scenario.utente.roles = []
    interazione = fake_interaction(guild=scenario.server, user=admin)
    await scenario.cog.options_cmd.callback(scenario.cog, interazione, log_compatto=True)
    assert await db.get_guild_setting(GUILD_ID, SETTING_LOG_COMPATTO) is True

    await scenario.cog.run_checks_and_finalize(scenario.server, scenario.utente, True)
    compatta = canale.send.call_args.kwargs["embed"]
    assert not compatta.fields and str(UTENTE_ID) in compatta.description
