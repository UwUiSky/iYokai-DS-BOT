"""
tests/test_avvisi_app.py
========================
Gli avvisi nell'app (Desktop e Android) per i giveaway vinti, gli allarmi e le segnalazioni allo staff: solo a chi ha
collegato un dispositivo, solo a chi può saperlo, e mai un errore per chi li produce.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord
import pytest

import core.database as database_module
from core import desktop_eventi, giveaway_fine
from core.repositories.desktop_repo import DesktopRepository
from tests.support.discord_fakes import fake_guild, fake_member, fake_text_channel

SERVER = 7740001


@pytest.fixture(autouse=True)
def _ambiente(clean_db, monkeypatch):
    monkeypatch.setattr(database_module.db, "_pool", clean_db)
    repo = DesktopRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr(desktop_eventi, "desktop_repo", repo)
    desktop_eventi._detti.clear()
    return repo


async def _eventi(pool):
    return [(r["user_id"], r["tipo"], r["testo"]) for r in await pool.fetch("SELECT * FROM desktop_eventi ORDER BY user_id, id")]


def _server(**membri):
    guild = fake_guild(guild_id=SERVER, name="Tana")
    persone = {int(k[1:]): fake_member(user_id=int(k[1:]), guild_permissions=discord.Permissions(**{p: True for p in v})) for k, v in membri.items()}
    guild.get_member.side_effect = persone.get
    return guild


async def test_allarme_solo_a_chi_gestisce_e_ha_collegato(_ambiente, clean_db):
    for utente in (1, 2, 3):
        await _ambiente.imposta_token(utente, str(utente) * 64)
    guild = _server(u1=["manage_guild"], u2=["moderate_members"], u4=["manage_guild"])  # 3 non è nel server, 4 non ha l'app
    assert await desktop_eventi.avvisa_staff(guild, "Allarme anti-nuke") == 1
    assert await _eventi(clean_db) == [(1, "staff", "Tana: Allarme anti-nuke")]
    assert await desktop_eventi.avvisa_staff(guild, "Allarme anti-nuke") == 0  # lo stesso, subito dopo


async def test_segnalazione_a_chi_modera_e_vede_il_canale(_ambiente, clean_db):
    for utente in (1, 2, 3):
        await _ambiente.imposta_token(utente, str(utente) * 64)
    guild = _server(u1=["moderate_members"], u2=["moderate_members"], u3=[])
    canale = fake_text_channel()
    canale.permissions_for.side_effect = lambda m: discord.Permissions(view_channel=m.id != 2)
    assert await desktop_eventi.avvisa_staff(guild, "Segnalato: Tizio", canale=canale) == 1
    assert [e[0] for e in await _eventi(clean_db)] == [1]


async def test_database_fermo_non_ferma_l_allarme(monkeypatch):
    monkeypatch.setattr(desktop_eventi, "desktop_repo", SimpleNamespace(tutti_i_collegati=AsyncMock(side_effect=OSError("giù"))))
    assert await desktop_eventi.avvisa_staff(_server(u1=["manage_guild"]), "x") == 0


async def test_chi_vince_un_giveaway_lo_vede_nell_app(_ambiente, clean_db):
    await _ambiente.imposta_token(1, "a" * 64)
    giveaway = SimpleNamespace(id=9, prize="Nitro", channel_id=1, ruolo_premio=None)
    canale = fake_text_channel()
    await giveaway_fine.concludi(canale, _server(u1=[], u2=[]), giveaway, [1, 2], SimpleNamespace(msg_dm=None, canale_log=None), "it")
    assert await _eventi(clean_db) == [(1, "giveaway", "Hai vinto «Nitro» in Tana!")]
