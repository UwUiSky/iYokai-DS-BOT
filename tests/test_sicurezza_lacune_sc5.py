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


# ---------------------------------------------------------------------------
# SC5-5: tempban e sban fatto a mano
# ---------------------------------------------------------------------------
from datetime import datetime, timedelta, timezone  # noqa: E402
from unittest.mock import MagicMock  # noqa: E402

import cogs.moderation.actions as actions  # noqa: E402
import cogs.moderation.ban_appeal as ban_appeal_module  # noqa: E402
from core.repositories.moderation_repo import moderation_repo  # noqa: E402
from core.scheduler import scheduler  # noqa: E402
from tests.support.discord_fakes import fake_member  # noqa: E402
from tests.test_moderation_appelli import G, UTENTE, amb  # noqa: E402,F401


async def _tempban_con_scadenza(motivo="1 giorno"):
    caso = await moderation_repo.create_case(guild_id=G, user_id=UTENTE, moderator_id=1, action_type="tempban", reason=motivo)
    numero = getattr(caso, "case_number", caso)
    await scheduler.schedule(G, UTENTE, actions.SCHEDULED_TEMPBAN_EXPIRE, datetime.now(timezone.utc) + timedelta(days=1),
                             {"case_number": numero, "modo": actions.MODO_FUORI})
    return numero


def _cog(bot, monkeypatch):
    sbanna = AsyncMock()
    monkeypatch.setattr(actions.bot_roles, "sbanna", sbanna)
    monkeypatch.setattr(actions, "post_to_mod_log", AsyncMock())
    cog = actions.ModerationActionsCog.__new__(actions.ModerationActionsCog)
    cog.bot = bot
    bot.user.id = 999
    return cog, sbanna


async def test_sban_manuale_cancella_la_scadenza_del_tempban(amb, monkeypatch):
    server, _, bot = amb
    await _tempban_con_scadenza()
    server.fetch_ban = AsyncMock(side_effect=discord.NotFound(MagicMock(status=404), "no"))
    await ban_appeal_module.chiudi_casi_dopo_sban(server, fake_member(UTENTE), 999)
    assert await scheduler.list_pending_for_user(UTENTE, actions.SCHEDULED_TEMPBAN_EXPIRE, 10) == []


async def test_scadenza_non_sbanna_se_il_caso_e_chiuso(amb, monkeypatch):
    server, _, bot = amb
    numero = await _tempban_con_scadenza()
    await moderation_repo.revoke_case(G, numero, revoked_by=1)
    cog, sbanna = _cog(bot, monkeypatch)
    server.fetch_ban = AsyncMock(return_value=SimpleNamespace(reason="1 giorno", user=None))
    await cog.handle_tempban_expire(G, UTENTE, {"case_number": numero, "modo": actions.MODO_FUORI})
    assert not sbanna.await_count


async def test_scadenza_non_sbanna_un_ban_di_un_altro_motivo(amb, monkeypatch):
    server, _, bot = amb
    numero = await _tempban_con_scadenza()
    cog, sbanna = _cog(bot, monkeypatch)
    server.fetch_ban = AsyncMock(return_value=SimpleNamespace(reason="Ban permanente a mano", user=None))
    await cog.handle_tempban_expire(G, UTENTE, {"case_number": numero, "modo": actions.MODO_FUORI})
    assert not sbanna.await_count


async def test_scadenza_sbanna_il_ban_del_tempban(amb, monkeypatch):
    server, _, bot = amb
    numero = await _tempban_con_scadenza()
    cog, sbanna = _cog(bot, monkeypatch)
    server.fetch_ban = AsyncMock(return_value=SimpleNamespace(reason="1 giorno", user=None))
    await cog.handle_tempban_expire(G, UTENTE, {"case_number": numero, "modo": actions.MODO_FUORI})
    assert sbanna.await_count == 1
