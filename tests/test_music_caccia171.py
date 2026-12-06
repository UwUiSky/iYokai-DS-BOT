"""
tests/test_music_caccia171.py
=============================
Correzioni della caccia alla musica (issue #171): bottoni del canale richieste con modalità DJ e voto,
nonstop con modalità DJ, e le altre voci della scheda MU1. Player finto, cog veri.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import cogs.music.request_channel as request_module
from cogs.music.request_channel import MusicRequestCog
from tests.test_music_controllo import _Persona, _prepara
from tests.test_music_queue_cmds import _player, _t


def _player_richieste(tracce=(), corrente=None):
    p = _player(list(tracce), corrente=corrente)
    p.paused, p.pause, p.stop = False, AsyncMock(), AsyncMock()
    return p


def _cog_richieste(musica, monkeypatch):
    monkeypatch.setattr(request_module, "music_request_repo", SimpleNamespace(set_voice_channel=AsyncMock()))
    cog = MusicRequestCog(SimpleNamespace(get_cog=lambda nome: musica, get_channel=lambda cid: None))
    cog.aggiorna = AsyncMock()
    return cog


# ---------------------------------------------------------------- voce 1
@pytest.mark.asyncio
@pytest.mark.parametrize("azione", ["pausa", "stop", "mescola", "ripeti"])
async def test_bottoni_con_modalita_dj_chiusi_ai_non_dj(monkeypatch, azione):
    player = _player_richieste([_t("a", 2)])
    _c, musica, i = _prepara(player, monkeypatch, {"music_dj_mode": True, "music_dj_role_id": 50})
    cog = _cog_richieste(musica, monkeypatch)
    await cog.premi(i, azione)
    player.pause.assert_not_called()
    player.stop.assert_not_called()
    assert player.queue.mode is None and len(player.queue) == 1
    assert "DJ" in i.response.inviati[0]


@pytest.mark.asyncio
async def test_bottone_pausa_per_il_dj(monkeypatch):
    player = _player_richieste([_t("a", 2)])
    _c, musica, i = _prepara(
        player, monkeypatch, {"music_dj_mode": True, "music_dj_role_id": 50}, utente=_Persona(1, ruoli=[50])
    )
    cog = _cog_richieste(musica, monkeypatch)
    await cog.premi(i, "pausa")
    player.pause.assert_awaited_once()


@pytest.mark.asyncio
async def test_bottone_salta_passa_dal_voto(monkeypatch):
    player = _player_richieste([_t("a", 2)], corrente=_t("in corso", 2))
    _c, musica, i = _prepara(player, monkeypatch)  # tre ascoltatori, utente non DJ e non richiedente
    cog = _cog_richieste(musica, monkeypatch)
    await cog.premi(i, "salta")
    player.skip.assert_not_called()  # un voto solo non basta
    assert i.response.inviati  # risposta del voto


@pytest.mark.asyncio
async def test_bottone_salta_chi_ha_messo_il_brano_salta(monkeypatch):
    player = _player_richieste([], corrente=_t("mio", 1))
    _c, musica, i = _prepara(player, monkeypatch)
    cog = _cog_richieste(musica, monkeypatch)
    await cog.premi(i, "salta")
    player.skip.assert_awaited_once()


# ---------------------------------------------------------------- voce 2
@pytest.mark.asyncio
@pytest.mark.parametrize("nome", ["nonstop_on", "nonstop_off"])
async def test_nonstop_con_modalita_dj_chiuso_ai_non_dj(monkeypatch, nome):
    player = _player_richieste([_t("a", 2)])
    player.is_nonstop = False
    _c, musica, i = _prepara(player, monkeypatch, {"music_dj_mode": True, "music_dj_role_id": 50})
    await getattr(musica, nome).callback(musica, i)
    assert player.is_nonstop is False and player.queue.mode is None
    assert "DJ" in i.response.inviati[0]
