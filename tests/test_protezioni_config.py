"""
tests/test_protezioni_config.py
===============================
B1: reset, import e rollback della configurazione non spengono le protezioni.
Chi non è proprietario né extra owner fa il resto; i moduli di sicurezza e le
chiavi riservate restano com'erano e la risposta lo dice.
"""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

import core.database as database_module
from cogs.utility.config_history import ConfigHistoryCog, ResetConfirmView, RollbackConfirmView
from core.database import db
from core.premium import PremiumModule, registry
from core.repositories.security_repo import security_repo
from core.security_logic import TRUST_KIND_USER, TRUST_LEVEL_EXTRA_OWNER, TrustEntry
from tests.support.discord_fakes import fake_guild, fake_interaction, fake_member

GUILD = 7710001
PROPRIETARIO, AIUTANTE, EXTRA = 1, 42, 77
MODULO = "anti_nuke"


@pytest.fixture(autouse=True)
def _pool(monkeypatch, clean_db, reset_premium_registry):
    monkeypatch.setattr(database_module.db, "_pool", clean_db)
    database_module.db._modules_cache.clear()
    for nome in (MODULO, "verify", "musica_prova"):
        if registry.get(nome) is None:
            registry.register(PremiumModule(category="security", name=nome, display_name=nome, description="d"))


@pytest.fixture
def server():
    g = fake_guild(guild_id=GUILD, owner_id=PROPRIETARIO)
    g.owner = fake_member(user_id=PROPRIETARIO)
    return g


async def _prepara():
    await db.set_module_active_for_guild(GUILD, MODULO, True)
    await db.set_module_active_for_guild(GUILD, "musica_prova", True)
    await db.set_guild_setting(GUILD, "verify_blocca_vpn", True)
    await db.set_guild_setting(GUILD, "mod_ruoli_immuni", [5])
    await db.set_guild_setting(GUILD, "report_channel_id", 9)


async def _extra_owner():
    imp = await security_repo.get_settings(GUILD)
    voce = TrustEntry(target_id=EXTRA, kind=TRUST_KIND_USER, level=TRUST_LEVEL_EXTRA_OWNER)
    await security_repo.save_settings(replace(imp, anti_nuke=replace(imp.anti_nuke, trust_entries=(voce,))))


def _ix(server, user_id):
    return fake_interaction(guild=server, user=fake_member(user_id=user_id))


async def _reset(server, user_id):
    ix = _ix(server, user_id)
    await ResetConfirmView(GUILD, user_id).confirm.callback(ix)
    return ix.response.edit_message.call_args.kwargs["content"]


async def _stato():
    cfg = await db.get_full_config(GUILD)
    return cfg["modules"], cfg["settings"]


async def test_reset_di_un_aiutante_lascia_le_protezioni(server):
    await _prepara()
    testo = await _reset(server, AIUTANTE)
    moduli, impostazioni = await _stato()
    assert moduli == {MODULO: True}
    assert impostazioni == {"verify_blocca_vpn": True, "mod_ruoli_immuni": [5]}
    assert MODULO in testo and "mod_ruoli_immuni" in testo
    server.owner.send.assert_not_awaited()


async def test_reset_del_proprietario_azzera_tutto(server):
    await _prepara()
    await _reset(server, PROPRIETARIO)
    assert await _stato() == ({}, {})


async def test_reset_di_un_extra_owner_azzera_e_avvisa_il_proprietario(server):
    await _prepara()
    await _extra_owner()
    await _reset(server, EXTRA)
    assert await _stato() == ({}, {})
    server.owner.send.assert_awaited_once()


async def _importa(server, user_id, moduli, impostazioni):
    ix = _ix(server, user_id)
    dati = json.dumps({"modules": moduli, "settings": impostazioni, "language": "it"}).encode()

    class _File:
        size = len(dati)

        async def read(self):
            return dati

    cog = ConfigHistoryCog(bot=None)
    await cog.import_config.callback(cog, ix, _File())
    return ix.response.send_message.call_args.args[0]


async def test_import_di_un_aiutante_lascia_le_protezioni(server):
    await _prepara()
    testo = await _importa(server, AIUTANTE, {MODULO: False, "musica_prova": False}, {})
    moduli, impostazioni = await _stato()
    assert moduli[MODULO] is True and moduli["musica_prova"] is False
    assert impostazioni == {"verify_blocca_vpn": True, "mod_ruoli_immuni": [5]}
    assert "✅" in testo and MODULO in testo


async def test_import_del_proprietario_spegne(server):
    await _prepara()
    await _importa(server, PROPRIETARIO, {MODULO: False}, {})
    assert (await _stato())[0] == {MODULO: False}


async def _ultima_voce(tipo, chiave):
    return await db.pool.fetchval(
        "SELECT id FROM guild_config_history WHERE guild_id=$1 AND change_type=$2 AND key_name=$3 ORDER BY id DESC LIMIT 1",
        GUILD, tipo, chiave,
    )


async def _rollback(server, user_id, voce):
    ix = _ix(server, user_id)
    await RollbackConfirmView(voce, user_id).confirm.callback(ix)
    return ix.response.edit_message.call_args.kwargs["content"]


async def test_rollback_di_un_modulo_di_sicurezza_da_aiutante_rifiutato(server):
    await db.set_module_active_for_guild(GUILD, MODULO, True)
    testo = await _rollback(server, AIUTANTE, await _ultima_voce("module", MODULO))
    assert (await _stato())[0] == {MODULO: True}
    assert "✅" not in testo and MODULO in testo


@pytest.mark.parametrize("chiave,valore", [("mod_ruoli_immuni", [5]), ("verify_blocca_vpn", True)])
async def test_rollback_della_prima_scrittura_passa_dallo_stesso_controllo(server, chiave, valore):
    await db.set_guild_setting(GUILD, chiave, valore)  # old_value None: il rollback la toglierebbe
    testo = await _rollback(server, AIUTANTE, await _ultima_voce("setting", chiave))
    assert (await _stato())[1] == {chiave: valore}
    assert "✅" not in testo


async def test_rollback_di_un_import_da_aiutante_fa_solo_il_resto(server):
    await db.set_guild_setting(GUILD, "report_channel_id", 1)
    await db.import_full_config(GUILD, {MODULO: True}, {"report_channel_id": 2}, "it")
    voce = await _ultima_voce("import", "guild_config")
    testo = await _rollback(server, AIUTANTE, voce)
    moduli, impostazioni = await _stato()
    assert moduli == {MODULO: True} and impostazioni == {"report_channel_id": 1}
    assert "✅" in testo and MODULO in testo


async def test_rollback_del_proprietario_spegne_e_non_avvisa_se_stesso(server):
    await db.set_module_active_for_guild(GUILD, MODULO, True)
    await _rollback(server, PROPRIETARIO, await _ultima_voce("module", MODULO))
    assert (await _stato())[0] == {MODULO: False}
    server.owner.send.assert_not_awaited()
