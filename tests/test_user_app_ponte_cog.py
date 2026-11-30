"""
tests/test_user_app_ponte_cog.py
================================
`/canale riassumi|traduci|cerca|promemoria` di iYokai App (D154, #107): con il bot nel server e senza, permessi del
canale mancanti, utente che non vede il canale (niente lettura), politica dei comandi, promemoria nel canale.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

import cogs.user_app.ponte as pc
from core import app_ponte
from core.command_policy import Politica
from tests.test_app_ponte import LEGGE_E_SCRIVE, SOLO_LEGGE, _msg, _scenario


@pytest.fixture(autouse=True)
def senza_database(monkeypatch):
    monkeypatch.setattr(app_ponte, "leggi_politica", AsyncMock(return_value=Politica()))
    monkeypatch.setattr(pc, "lingua_interazione", AsyncMock(return_value="it"))
    monkeypatch.setattr(pc, "_lingua_di", AsyncMock(return_value="it"))


def _cog(app):
    c = pc.PonteCog.__new__(pc.PonteCog)
    c.bot = app
    return c


def _pronta(i, storia=()):
    i.response = MagicMock(defer=AsyncMock(), send_message=AsyncMock())
    i.followup = MagicMock(send=AsyncMock())
    letti = []

    def history(**kw):
        letti.append(kw)

        async def gen():
            for m in storia:
                yield m
        return gen()

    return history, letti


def _chiave_rifiuto(i):
    return i.response.send_message.await_args.args[0]


async def test_senza_il_bot_nel_server_ogni_comando_dice_che_qui_non_si_puo(monkeypatch):
    for nome in ("riassumi", "traduci"):
        i, app, guild, canale, _ = _scenario(in_server=False)
        _pronta(i)
        await getattr(_cog(app), nome).callback(_cog(app), i)
        i.response.defer.assert_not_awaited()
        assert i.response.send_message.await_args.kwargs["ephemeral"] is True
    i, app, *_ = _scenario(in_server=False)
    _pronta(i)
    await _cog(app).cerca.callback(_cog(app), i, "ciao")
    i.response.defer.assert_not_awaited()


async def test_utente_che_non_vede_il_canale_niente_lettura(monkeypatch):
    i, app, guild, canale, _ = _scenario(permessi_utente=discord.Permissions.none())
    canale.history, letti = _pronta(i)
    await _cog(app).riassumi.callback(_cog(app), i)
    assert letti == []  # il bot non ha letto niente per chi non potrebbe leggere lui stesso


async def test_permessi_mancanti_al_bot_niente_lettura():
    i, app, guild, canale, _ = _scenario(permessi_bot=SOLO_LEGGE)
    canale.history, letti = _pronta(i)
    await _cog(app).cerca.callback(_cog(app), i, "ciao")
    assert letti == []


async def test_la_politica_del_server_blocca_i_comandi_del_ponte(monkeypatch):
    monkeypatch.setattr(app_ponte, "leggi_politica", AsyncMock(return_value=Politica(canali_no=frozenset({6}))))
    monkeypatch.setattr(pc, "testo_per", AsyncMock(side_effect=lambda i, chiave, **kw: chiave))
    i, app, guild, canale, _ = _scenario()
    canale.history, letti = _pronta(i)
    await _cog(app).riassumi.callback(_cog(app), i)
    assert _chiave_rifiuto(i) == "pol_canale_vietato" and letti == []


async def test_riassumi_legge_con_il_bot_e_usa_le_regole_ai_del_server(monkeypatch):
    chiesto = {}

    async def finto(utente, funzione, tipo, testo, istruzioni, lingua, **altro):
        chiesto.update(funzione=funzione, testo=testo, **altro)
        return "Ecco il riassunto", None

    monkeypatch.setattr(pc, "chiedi_ai_app", finto)
    monkeypatch.setattr(pc, "istruzioni_ai", lambda f, lingua: "")
    i, app, guild, canale, _ = _scenario()
    canale.history, letti = _pronta(i, [_msg(3, 2, "terzo"), _msg(2, 1, "secondo"), _msg(1, 2, "primo")])
    await _cog(app).riassumi.callback(_cog(app), i, 30, False)
    assert letti[0]["limit"] == 30
    assert chiesto["testo"].splitlines() == ["u2: primo", "u1: secondo", "u2: terzo"]
    assert chiesto["guild_id"] == 5 and chiesto["channel_id"] == 6 and chiesto["funzione"] == "app_riassumi_canale"
    i.response.defer.assert_awaited_once_with(ephemeral=True)
    assert i.followup.send.await_args.args[0] == "Ecco il riassunto"


async def test_canale_vuoto_dice_che_non_c_e_niente(monkeypatch):
    chiede = AsyncMock()
    monkeypatch.setattr(pc, "chiedi_ai_app", chiede)
    i, app, guild, canale, _ = _scenario()
    canale.history, _ = _pronta(i, [_msg(1, 1, "  ")])
    await _cog(app).traduci.callback(_cog(app), i, 5, False)
    chiede.assert_not_awaited()
    assert "messaggi" in i.followup.send.await_args.args[0]


async def test_cerca_trova_nei_messaggi_recenti_e_legge_oltre_100_in_due_richieste():
    i, app, guild, canale, _ = _scenario()
    cento = [_msg(n, 1, "niente") for n in range(100, 0, -1)]
    cento[5] = _msg(95, 3, "Parlo di GATTI qui")
    canale.history, letti = _pronta(i, cento)
    await _cog(app).cerca.callback(_cog(app), i, "gatti", 150, False)
    assert len(letti) == 2 and letti[1]["limit"] == 50
    embed = i.followup.send.await_args.kwargs["embed"]
    assert "GATTI" in embed.description and "channels/5/6/95" in embed.description
    assert i.followup.send.await_args.kwargs["ephemeral"] is True


async def test_cerca_senza_risultati():
    i, app, guild, canale, _ = _scenario()
    canale.history, _ = _pronta(i, [_msg(1, 1, "ciao")])
    await _cog(app).cerca.callback(_cog(app), i, "zzz", 10, False)
    assert "zzz" in i.followup.send.await_args.args[0]


async def test_promemoria_nel_canale_si_programma_con_server_e_canale(monkeypatch):
    prog = AsyncMock(return_value=4)
    monkeypatch.setattr(pc, "programma_promemoria", prog)
    i, app, *_ = _scenario()
    _pronta(i)
    await _cog(app).promemoria.callback(_cog(app), i, "2h", "chiamare Anna")
    assert prog.await_args.kwargs["canale"] == (5, 6) and prog.await_args.args[2] == "chiamare Anna"
    assert "4" in i.response.send_message.await_args.args[0]


async def test_promemoria_nel_canale_non_si_programma_dove_l_utente_non_scrive(monkeypatch):
    prog = AsyncMock()
    monkeypatch.setattr(pc, "programma_promemoria", prog)
    i, app, *_ = _scenario(permessi_utente=SOLO_LEGGE)
    _pronta(i)
    await _cog(app).promemoria.callback(_cog(app), i, "2h", "x")
    prog.assert_not_awaited()


async def test_consegna_nel_canale_menziona_solo_chi_l_ha_chiesto_e_altrimenti_va_in_dm(monkeypatch):
    i, app, guild, canale, _ = _scenario()
    canale.send = AsyncMock()
    cog = _cog(app)
    await cog.consegna(5, 7, {"message": "ciao @everyone", "guild_id": 5, "channel_id": 6})
    menz = canale.send.await_args.kwargs["allowed_mentions"]
    assert menz.everyone is False and [u.id for u in menz.users] == [7]
    assert "<@7>" in canale.send.await_args.args[0]
    # il bot non può più scrivere: ripiego in DM
    dm = AsyncMock()
    monkeypatch.setattr(pc, "consegna_in_dm", dm)
    canale.permissions_for.side_effect = lambda chi: discord.Permissions.none()
    await cog.consegna(5, 7, {"message": "ciao", "guild_id": 5, "channel_id": 6})
    dm.assert_awaited_once()


async def test_setup_solo_sul_client_dell_app():
    principale = MagicMock(istanza=None)
    principale.add_cog = AsyncMock()
    await pc.setup(principale)
    principale.add_cog.assert_not_awaited()


def test_il_cog_e_tra_quelli_dell_app_e_i_comandi_stanno_in_un_gruppo():
    from core.user_app_bot import MODULI_COG

    assert "cogs.user_app.ponte" in MODULI_COG
    assert {c.name for c in pc.PonteCog.canale.commands} == {"riassumi", "traduci", "cerca", "promemoria"}
