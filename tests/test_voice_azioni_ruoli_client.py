"""
tests/test_voice_azioni_ruoli_client.py
=======================================
Se il server vieta un'azione al ruolo del proprietario, dal client non deve poterla fare (VOC-017, #175):
niente «Gestisci canali» sul suo canale. Database vero, canali creati dal codice di produzione.
Funzioni coperte: VOC-017
"""

from unittest.mock import AsyncMock

import discord
import pytest

import cogs.voice_temp.voice_temp as modulo
from core import voice_azioni_ruoli as va
from tests.support.discord_fakes import fake_role
from tests.test_voice_temp_correzioni import ID_PROPRIETARIO, Scena, _ambiente  # noqa: F401


# VOC-017
def test_la_logica_dice_se_il_proprietario_puo_gestire_dal_client():
    assert va.puo_gestire_dal_client({}, {10}) is True
    assert va.puo_gestire_dal_client({"rename": [10]}, {10, 5}) is False  # una sola azione vietata basta
    assert va.puo_gestire_dal_client({"rename": [10]}, {5}) is True  # il divieto è di un altro ruolo


# VOC-017
@pytest.mark.asyncio
async def test_un_canale_nuovo_non_da_gestisci_canali_se_il_ruolo_ha_un_divieto(monkeypatch):
    monkeypatch.setattr(modulo.azioni_ruoli, "leggi", AsyncMock(return_value={"rename": [10]}))
    scena = Scena()
    proprietario = scena.membro(ID_PROPRIETARIO)
    proprietario.roles = [fake_role(role_id=10, name="limitato", position=1)]
    await scena.crea_canale_di(proprietario)
    sovrascritture = scena.categoria.create_voice_channel.call_args.kwargs["overwrites"]
    assert sovrascritture[proprietario].manage_channels is not True


# VOC-017
@pytest.mark.asyncio
async def test_un_canale_nuovo_da_gestisci_canali_se_nessun_divieto_tocca_il_ruolo(monkeypatch):
    monkeypatch.setattr(modulo.azioni_ruoli, "leggi", AsyncMock(return_value={"rename": [99]}))
    scena = Scena()
    proprietario = scena.membro(ID_PROPRIETARIO)
    proprietario.roles = [fake_role(role_id=10, name="libero", position=1)]
    await scena.crea_canale_di(proprietario)
    sovrascritture = scena.categoria.create_voice_channel.call_args.kwargs["overwrites"]
    assert sovrascritture[proprietario].manage_channels is True


# VOC-017
@pytest.mark.asyncio
async def test_se_le_impostazioni_non_si_leggono_si_chiude(monkeypatch):
    monkeypatch.setattr(modulo.azioni_ruoli, "leggi", AsyncMock(side_effect=RuntimeError("db giù")))
    scena = Scena()
    proprietario = scena.membro(ID_PROPRIETARIO)
    await scena.crea_canale_di(proprietario)
    sovrascritture = scena.categoria.create_voice_channel.call_args.kwargs["overwrites"]
    assert sovrascritture[proprietario].manage_channels is not True


# VOC-017
@pytest.mark.asyncio
async def test_il_nuovo_proprietario_dopo_il_passaggio_segue_la_stessa_regola(monkeypatch):
    monkeypatch.setattr(modulo.azioni_ruoli, "leggi", AsyncMock(return_value={"kick": [10]}))
    permessi = await modulo.permessi_proprietario(_membro_con_ruolo(10))
    assert permessi.get("manage_channels") is not True
    permessi = await modulo.permessi_proprietario(_membro_con_ruolo(11))
    assert permessi == modulo.OWNER_PERMISSIONS


def _membro_con_ruolo(ruolo_id: int):
    from tests.support.discord_fakes import fake_member

    return fake_member(1, roles=[fake_role(role_id=ruolo_id, name="r", position=1)])
