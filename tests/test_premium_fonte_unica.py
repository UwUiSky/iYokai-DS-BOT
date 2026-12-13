"""
tests/test_premium_fonte_unica.py
=================================
Il punto unico `livelli_funzione.server_puo_usare` (D16, D59, #151): un modulo non premium è
libero, uno premium chiede `premium.guild_has_premium_access`; i vecchi punti lo usano.
Funzioni coperte: D16, D59
"""

from __future__ import annotations

import pytest

from core import livelli_funzione as lf
from core import premium


@pytest.fixture
def modulo_premium(monkeypatch):
    attivi = {"mod_x"}
    monkeypatch.setattr(premium.registry, "is_module_premium", lambda nome: nome in attivi)
    return attivi


async def test_modulo_non_premium_e_libero_senza_leggere_nulla(monkeypatch, modulo_premium):
    async def mai(*a, **k):
        raise AssertionError("non si deve leggere l'accesso")

    monkeypatch.setattr(premium, "guild_has_premium_access", mai)
    assert await lf.server_puo_usare(1, "libero") is True


async def test_modulo_premium_chiede_chi_ha_cosa(monkeypatch, modulo_premium):
    chiamate = []

    async def accesso(guild_id, modulo, bot=None):
        chiamate.append((guild_id, modulo))
        return guild_id == 7

    monkeypatch.setattr(premium, "guild_has_premium_access", accesso)
    assert await lf.server_puo_usare(7, "mod_x") is True
    assert await lf.server_puo_usare(8, "mod_x") is False
    assert chiamate == [(7, "mod_x"), (8, "mod_x")]


async def test_premium_sbloccato_e_il_controllo_del_registro_stanno_sul_punto_unico(monkeypatch, modulo_premium):
    from core import security_access

    async def accesso(guild_id, modulo, bot=None):
        return False

    monkeypatch.setattr(premium, "guild_has_premium_access", accesso)
    assert await security_access.premium_sbloccato(1, "mod_x") is False
    assert await security_access.premium_sbloccato(1, "libero") is True


async def test_il_decoratore_requires_module_usa_il_punto_unico(monkeypatch, modulo_premium):
    from types import SimpleNamespace

    visti = []

    async def punto_unico(guild_id, modulo, bot=None):
        visti.append((guild_id, modulo))
        return True

    monkeypatch.setattr(lf, "server_puo_usare", punto_unico)
    controllo = premium.requires_module("mod_x")

    @controllo
    async def comando(interaction):  # pragma: no cover - solo per leggere i controlli
        pass

    interazione = SimpleNamespace(guild=SimpleNamespace(id=5), client=None)
    assert await comando.__discord_app_commands_checks__[0](interazione) is True
    assert visti == [(5, "mod_x")]
