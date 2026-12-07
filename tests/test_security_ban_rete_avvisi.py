"""
tests/test_security_ban_rete_avvisi.py
======================================
D190 §8 (#182): ogni segnale (AC o secondo account) diventa un avviso nello storico del giocatore, visibile ad admin e
moderatori. Il ban globale sulla rete iYokai parte solo con la conferma di una persona dello staff iYokai (comando owner) e il
bot lo annuncia nei server della rete che lo vogliono.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

import core.database as database_module
from core import avvisi_giocatore, ban_rete, ban_vita
from core.repositories.ban_vita_repo import BanVitaRepository
from core.repositories.moderation_repo import moderation_repo
from tests.support.discord_fakes import fake_guild

G, U = 9700, 920001


@pytest.fixture(autouse=True)
def _db(monkeypatch, clean_db):
    monkeypatch.setattr(database_module.db, "_pool", clean_db)
    monkeypatch.setattr("core.repositories.ban_vita_repo.ban_vita_repo", BanVitaRepository(lambda: clean_db))


# ------------------------------------------------------------------ avvisi
@pytest.mark.asyncio
async def test_un_segnale_diventa_una_nota_del_bot_nello_storico():
    numero = await avvisi_giocatore.registra(G, U, avvisi_giocatore.FONTE_AC, "Torneo X, partita Y", bot_id=999)
    note = await moderation_repo.list_notes_for_user(G, U)
    assert numero is not None and len(note) == 1
    assert note[0].moderator_id == 999 and "Torneo X, partita Y" in note[0].note and note[0].note.startswith("[")
    assert len(note[0].note) <= 1000


@pytest.mark.asyncio
async def test_il_dettaglio_si_accorcia_e_la_fonte_deve_essere_nota():
    await avvisi_giocatore.registra(G, U, avvisi_giocatore.FONTE_SECONDO_ACCOUNT, "x" * 5000, bot_id=999)
    assert len((await moderation_repo.list_notes_for_user(G, U))[0].note) <= 1000
    with pytest.raises(ValueError):
        await avvisi_giocatore.registra(G, U, "inventata", "x", bot_id=999)


@pytest.mark.asyncio
async def test_lo_stesso_segnale_non_si_ripete_nello_stesso_giorno():
    for _ in range(3):
        await avvisi_giocatore.registra(G, U, avvisi_giocatore.FONTE_AC, "stesso", bot_id=999)
    assert len(await moderation_repo.list_notes_for_user(G, U)) == 1


@pytest.mark.asyncio
async def test_il_secondo_account_lascia_l_avviso_nello_storico(monkeypatch):
    from core import secondi_account
    from tests.support.discord_fakes import fake_member

    guild = fake_guild(guild_id=G, owner_id=1)
    membro = fake_member(U)
    monkeypatch.setattr(secondi_account, "_canale_avvisi", AsyncMock(return_value=None))
    await secondi_account._avvisa(guild, membro, secondi_account.Esito("quarantena", 77, 3), "it")
    note = await moderation_repo.list_notes_for_user(G, U)
    assert len(note) == 1 and "77" in note[0].note and "3" in note[0].note


# ------------------------------------------------------------------ ban della rete
def _server(gid, owner=1):
    g = fake_guild(guild_id=gid, owner_id=owner)
    g.get_member = MagicMock(return_value=None)
    return g


@pytest.mark.asyncio
async def test_il_ban_della_rete_segna_a_vita_e_annuncia_solo_ai_server_che_lo_vogliono(monkeypatch):
    s1, s2, s3 = _server(1), _server(2), _server(3)
    manda = AsyncMock(return_value=True)
    monkeypatch.setattr(ban_rete, "_manda", manda)
    monkeypatch.setattr(ban_rete, "_testo", AsyncMock(side_effect=lambda g, k, **v: f"{k}:{v.get('numero')}"))
    esito = await ban_rete.conferma(MagicMock(), U, "truffe ripetute su piu server", [s1, s3], salta=AsyncMock(return_value=False))
    assert esito.numero == (await ban_vita.segno_di(U))["numero"] and esito.annunciati == 2 and not esito.gia_segnato
    assert [c.args[1].id for c in manda.await_args_list] == [1, 3]
    assert s2.id not in [c.args[1].id for c in manda.await_args_list]


@pytest.mark.asyncio
async def test_non_si_annuncia_dove_la_persona_e_staff_e_non_si_riannuncia(monkeypatch):
    s1, s2 = _server(1), _server(2)
    manda = AsyncMock(return_value=True)
    monkeypatch.setattr(ban_rete, "_manda", manda)
    monkeypatch.setattr(ban_rete, "_testo", AsyncMock(return_value="t"))
    salta = AsyncMock(side_effect=lambda g, u: g.id == 1)
    esito = await ban_rete.conferma(MagicMock(), U, "motivo valido qui", [s1, s2], salta=salta)
    assert esito.annunciati == 1
    manda.reset_mock()
    ancora = await ban_rete.conferma(MagicMock(), U, "motivo valido qui", [s1, s2], salta=salta)
    assert ancora.gia_segnato and ancora.annunciati == 0 and ancora.numero == esito.numero
    manda.assert_not_awaited()


@pytest.mark.asyncio
async def test_il_proprietario_e_i_bot_non_si_bannano_dalla_rete(monkeypatch):
    from core.config import config

    with pytest.raises(ban_rete.ErroreBanRete):
        await ban_rete.conferma(MagicMock(), config.OWNER_ID, "motivo valido qui", [], salta=AsyncMock(return_value=False))
    assert await ban_vita.segno_di(config.OWNER_ID) is None


@pytest.mark.asyncio
async def test_un_server_che_non_risponde_non_ferma_gli_altri(monkeypatch):
    s1, s2 = _server(1), _server(2)
    manda = AsyncMock(side_effect=[RuntimeError("boom"), True])
    monkeypatch.setattr(ban_rete, "_manda", manda)
    monkeypatch.setattr(ban_rete, "_testo", AsyncMock(return_value="t"))
    esito = await ban_rete.conferma(MagicMock(), U, "motivo valido qui", [s1, s2], salta=AsyncMock(return_value=False))
    assert esito.annunciati == 1 and manda.await_count == 2


@pytest.mark.asyncio
async def test_il_comando_owner_rifiuta_gli_altri():
    from cogs.security.global_ban import GlobalBanCog

    cog = GlobalBanCog(MagicMock())
    inter = MagicMock()
    inter.user.id = 424242
    inter.response.send_message = AsyncMock()
    await cog.ban_rete_cmd.callback(cog, inter, MagicMock(id=U), "motivo valido qui")
    inter.response.send_message.assert_awaited_once()
    assert await ban_vita.segno_di(U) is None


def test_i_testi_ci_sono_in_tutte_le_lingue():
    import json
    from pathlib import Path

    chiavi = ("avviso_fonte_ac", "avviso_fonte_secondo_account", "avviso_corpo", "banrete_titolo", "banrete_corpo",
              "banrete_conferma", "banrete_annulla", "banrete_domanda", "banrete_fatto", "banrete_gia")
    for cartella in Path(__file__).resolve().parents[1].joinpath("locales").iterdir():
        if cartella.is_dir():
            testi = json.loads((cartella / "testi.json").read_text(encoding="utf-8"))
            assert all(str(testi.get(k, "")).strip() for k in chiavi), cartella.name


@pytest.mark.asyncio
async def test_il_verdetto_sospetto_dell_ac_lascia_l_avviso_nel_server_del_torneo():
    from core import iyokai_ac_api

    bot = MagicMock()
    bot.get_guild = MagicMock(return_value=fake_guild(guild_id=G, owner_id=1))
    esito = {"torneo": {"guild_id": G, "nome": "Coppa"}, "match": {"nome": "Finale"}}
    await iyokai_ac_api._avviso_nello_storico(bot, esito, U)
    note = await moderation_repo.list_notes_for_user(G, U)
    assert len(note) == 1 and "Coppa" in note[0].note and "Finale" in note[0].note
