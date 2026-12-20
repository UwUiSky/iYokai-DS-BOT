"""
tests/test_sicurezza_lacune_sc5.py
==================================
Lacune SC5 (#150): sincronia dei ban tra server, gilde, tempban, vocali temporanei.
Funzioni coperte: SPEC §11.16, §25
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import discord
import pytest

import cogs.utility.backup as backup_module
from cogs.utility.backup import BackupCog
from core import server_sync_logic as sync
from tests.support.discord_fakes import fake_role
from tests.test_server_sync_logic import A, B, _Bot, _Server, _interazione, repos  # noqa: F401

AUTORE = 500


def _prepara(monkeypatch, *, autore=AUTORE, staff=True, ban_b_motivo=None, ban_b=True):
    """Server A e B in sincronia dei ban, con registro, livello e ban di B finti."""
    a, b = _Server(A), _Server(B)

    async def resolve(guild, azione, target_id=None, **kw):
        return None if autore is None else (autore, target_id)

    async def livello(guild, membro, lv):
        return staff and membro is not None and membro.id == AUTORE

    async def fetch_ban(utente):
        if not ban_b:
            raise discord.NotFound(SimpleNamespace(status=404, reason=""), "no")
        return SimpleNamespace(reason=ban_b_motivo, user=utente)

    b.fetch_ban = fetch_ban
    righe = []

    async def log(guild, embed):
        righe.append((guild.id, embed.description))

    monkeypatch.setattr(backup_module, "resolve_voce", resolve)
    monkeypatch.setattr(backup_module.command_access, "ha_livello", livello)
    monkeypatch.setattr(backup_module, "post_to_mod_log", log)
    monkeypatch.setattr(backup_module, "lingua_server", AsyncMock(return_value="it"))
    b.membri[AUTORE] = SimpleNamespace(id=AUTORE, top_role=fake_role(B * 10 + 3, "Mod", position=20))
    return a, b, righe


async def _attiva(cog, a):
    await cog.sincronia.callback(cog, _interazione(a), SimpleNamespace(value="attiva"), str(B), True, False)


async def test_ban_di_A_non_tocca_lo_staff_di_B(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch)
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    b.membri[77] = SimpleNamespace(id=77, top_role=fake_role(B * 10 + 5, "Admin", position=40))
    await cog.on_member_ban(a, SimpleNamespace(id=77))
    assert 77 not in b.bannati
    assert righe and righe[0][0] == B  # una riga nel log di B con il motivo


async def test_ban_si_copia_se_autore_staff_e_bersaglio_sotto(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch)
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    b.membri[78] = SimpleNamespace(id=78, top_role=fake_role(B * 10 + 6, "Utente", position=5))
    await cog.on_member_ban(a, SimpleNamespace(id=78))
    await cog.on_member_ban(a, SimpleNamespace(id=79))  # non membro di B: si copia
    assert b.bannati == [78, 79] and not righe


async def test_ban_non_si_copia_se_autore_non_staff_in_B(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch, staff=False)
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    await cog.on_member_ban(a, SimpleNamespace(id=79))
    assert b.bannati == [] and righe


async def test_ban_non_si_copia_se_il_registro_non_si_legge(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch, autore=None)
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    await cog.on_member_ban(a, SimpleNamespace(id=79))
    assert b.bannati == [] and righe


async def test_ban_non_tocca_il_proprietario_di_B(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch)
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    await cog.on_member_ban(a, SimpleNamespace(id=b.owner_id))
    assert b.bannati == []


async def test_ban_non_tocca_chi_sta_sopra_il_bot_o_pari_all_autore(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch)
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    b.membri[80] = SimpleNamespace(id=80, top_role=fake_role(B * 10 + 7, "SopraAutore", position=30))
    b.membri[81] = SimpleNamespace(id=81, top_role=fake_role(B * 10 + 8, "AltoBot", position=60))
    await cog.on_member_ban(a, SimpleNamespace(id=80))
    await cog.on_member_ban(a, SimpleNamespace(id=81))
    assert b.bannati == []


async def test_sban_di_A_non_toglie_il_ban_deciso_in_B(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch, ban_b_motivo="spam in B")
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    await cog.on_member_unban(a, SimpleNamespace(id=88))
    assert b.sbannati == []


async def test_sban_di_A_toglie_il_ban_nato_dalla_sincronia(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch, ban_b_motivo=sync.motivo_ban(A, "S"))
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    await cog.on_member_unban(a, SimpleNamespace(id=88))
    assert b.sbannati == [88]


async def test_sban_nato_da_un_altro_server_non_si_toglie(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch, ban_b_motivo=sync.motivo_ban(999, "Altro"))
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    await cog.on_member_unban(a, SimpleNamespace(id=88))
    assert b.sbannati == []


async def test_sban_con_autore_non_staff_non_si_copia(repos, monkeypatch):
    a, b, righe = _prepara(monkeypatch, staff=False, ban_b_motivo=sync.motivo_ban(A, "S"))
    cog = BackupCog(_Bot(a, b))
    await _attiva(cog, a)
    await cog.on_member_unban(a, SimpleNamespace(id=88))
    assert b.sbannati == [] and righe


def test_motivo_ban_riconoscibile():
    m = sync.motivo_ban(A, "S" * 600)
    assert len(m) == 512 and sync.ban_nato_dalla_sincronia(m, A) and not sync.ban_nato_dalla_sincronia(m, B)
    assert not sync.ban_nato_dalla_sincronia(None, A)
