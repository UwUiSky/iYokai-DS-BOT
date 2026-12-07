"""
tests/test_panel_blacklist.py
=============================
Caccia al pannello (#177, WB1) voce 8: chi è nella blacklist del bot non gestisce niente dal sito (SEC-10, come nel Desktop).
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from core import panel_bridge as ponte


def _guild():
    g = MagicMock()
    g.id, g.owner_id = 5, 1
    return g


async def test_chi_e_in_blacklist_non_ha_nessun_livello(monkeypatch):
    monkeypatch.setattr(ponte, "blacklist_repo", SimpleNamespace(is_user_blacklisted=AsyncMock(return_value=True)))
    puo = AsyncMock(return_value=True)
    monkeypatch.setattr(ponte, "puo_gestire", puo)
    assert await ponte.livello_accesso(_guild(), 10) is None
    puo.assert_not_awaited()


async def test_server_gestibile_e_gestibili_rifiutano_chi_e_in_blacklist(monkeypatch):
    monkeypatch.setattr(ponte, "blacklist_repo", SimpleNamespace(is_user_blacklisted=AsyncMock(return_value=True)))
    monkeypatch.setattr(ponte, "puo_gestire", AsyncMock(return_value=True))
    guild = _guild()
    bot = SimpleNamespace(get_guild=lambda g: guild, guilds=[guild])
    assert await ponte.server_gestibile(bot, 5, 10) is None
    assert await ponte.server_gestibili(bot, 10) == []


async def test_senza_blacklist_resta_admin_e_l_owner_non_si_blocca(monkeypatch):
    blocco = AsyncMock(return_value=False)
    monkeypatch.setattr(ponte, "blacklist_repo", SimpleNamespace(is_user_blacklisted=blocco))
    monkeypatch.setattr(ponte, "puo_gestire", AsyncMock(return_value=True))
    assert await ponte.livello_accesso(_guild(), 10) == "admin"
    blocco.return_value = True
    monkeypatch.setattr(ponte, "config", SimpleNamespace(OWNER_ID=99))
    assert await ponte.livello_accesso(_guild(), 99) == "admin"
