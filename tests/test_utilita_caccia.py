"""
tests/test_utilita_caccia.py
============================
Correzioni dalla caccia a utilità e NSFW (issue #176, scheda UT1): una classe per voce.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from tests.support.discord_fakes import fake_guild, fake_interaction, fake_member, fake_role


def _bot(posizione=10):
    ruolo = fake_role(role_id=900, name="Bot", position=posizione)
    return fake_member(
        user_id=999, name="Yokai Bot", bot=True, roles=[ruolo],
        guild_permissions=discord.Permissions(manage_roles=True),
    )


def _utente(posizione=3):
    return fake_member(user_id=42, name="admin", roles=[fake_role(role_id=901, name="Admin bot", position=posizione)])


# ------------------------------------------------------------------ 1. ruolo premio del giveaway
@pytest.mark.asyncio
async def test_consegna_non_da_un_ruolo_con_permessi_pericolosi():
    from core.giveaway_fine import dai_ruolo_premio

    ruolo = fake_role(role_id=77, name="Moderatore", position=2, permissions=discord.Permissions(ban_members=True))
    guild = fake_guild(1, me=_bot())
    guild.get_role = MagicMock(return_value=ruolo)
    membro = _utente()
    membro.add_roles = AsyncMock()
    guild.get_member = MagicMock(return_value=membro)
    riusciti, falliti = await dai_ruolo_premio(guild, SimpleNamespace(id=4, ruolo_premio=77), [42])
    assert (riusciti, falliti) == (0, 1)
    membro.add_roles.assert_not_awaited()


@pytest.mark.asyncio
async def test_consegna_normale_resta_possibile():
    from core.giveaway_fine import dai_ruolo_premio

    ruolo = fake_role(role_id=77, name="Fan", position=2)
    guild = fake_guild(1, me=_bot())
    guild.get_role = MagicMock(return_value=ruolo)
    membro = _utente()
    membro.add_roles = AsyncMock()
    guild.get_member = MagicMock(return_value=membro)
    assert await dai_ruolo_premio(guild, SimpleNamespace(id=4, ruolo_premio=77), [42]) == (1, 0)


def test_motivo_per_attore_guarda_gerarchia_e_permessi_di_chi_crea():
    from core.giveaway_logic import motivo_ruolo_per_attore

    guild = fake_guild(1, me=_bot())
    utente = _utente(posizione=3)
    sopra = fake_role(role_id=5, name="Capo", position=5)
    pericoloso = fake_role(role_id=6, name="Mod", position=2, permissions=discord.Permissions(manage_roles=True))
    buono = fake_role(role_id=7, name="Fan", position=2)
    assert motivo_ruolo_per_attore(guild, sopra, utente) is not None
    assert motivo_ruolo_per_attore(guild, pericoloso, utente) is not None
    assert motivo_ruolo_per_attore(guild, buono, utente) is None


@pytest.mark.asyncio
async def test_il_comando_di_conteggio_rifiuta_il_ruolo_pericoloso(monkeypatch):
    import cogs.utility.conteggio as modulo

    repo = MagicMock()
    repo.imposta_regole = AsyncMock(return_value=True)
    monkeypatch.setattr(modulo, "counting_game_repo", repo)
    db = MagicMock()
    db.is_module_active_for_guild = AsyncMock(return_value=True)
    monkeypatch.setattr(modulo, "db", db)
    cog = modulo.ConteggioCog(MagicMock())
    guild = fake_guild(1, me=_bot())
    pericoloso = fake_role(role_id=6, name="Mod", position=2, permissions=discord.Permissions(ban_members=True))
    i = fake_interaction(guild=guild, user=_utente())
    canale = MagicMock()
    canale.id = 5
    await cog.conteggio_regole.callback(cog, i, canale, None, pericoloso, False)
    repo.imposta_regole.assert_not_awaited()
    i.response.send_message.assert_awaited_once()


# ------------------------------------------------------------------ 2. compleanni
@pytest.fixture
def repo_compleanni(clean_db):
    from core.repositories.birthday_repo import BirthdayRepository

    return BirthdayRepository(pool_provider=lambda: clean_db)


@pytest.mark.asyncio
async def test_cambiare_la_data_non_riannuncia_lo_stesso_anno(repo_compleanni):
    from datetime import date

    repo = repo_compleanni
    oggi = date(2026, 12, 6)
    await repo.set_birthday(1, 5, 6, 12)
    assert await repo.claim_due(1, oggi) == [5]
    await repo.set_birthday(1, 5, 7, 12)  # cambia data
    await repo.set_birthday(1, 5, 6, 12)  # torna a oggi
    assert await repo.claim_due(1, oggi) == []
    assert await repo.claim_due(1, date(2027, 12, 6)) == [5]  # l'anno dopo gli auguri tornano
