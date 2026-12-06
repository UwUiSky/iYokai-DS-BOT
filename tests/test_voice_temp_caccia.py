"""
tests/test_voice_temp_caccia.py
===============================
Correzioni della caccia ai bug sui vocali temporanei (issue #170, voci 1, 2, 4).

Database vero (clean_db); di Discord solo i finti fedeli. Usa la scena di
test_voice_temp_correzioni.
"""

from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

import cogs.voice_temp.voice_temp as modulo
from cogs.voice_temp.voice_temp import CreateVoiceView, VoiceTempCog
from core.repositories.voice_temp_repo import voice_temp_repo
from core.scheduler import scheduler
from tests.test_voice_temp_correzioni import (  # noqa: F401  (la fixture è autouse)
    ID_OSPITE,
    ID_PROPRIETARIO,
    ID_SERVER,
    Scena,
    _ambiente,
    _con_ruolo,
    _errore_http,
    _testo,
)


@pytest.fixture
def pronta(monkeypatch):
    """Server con categoria configurata, modulo attivo e scheduler finto."""
    scena = Scena()
    scena.canali[scena.categoria.id] = scena.categoria
    monkeypatch.setattr(modulo.db, "is_module_active_for_guild", AsyncMock(return_value=True))
    pianificate = []

    async def _schedule(guild_id, user_id, tipo, quando, payload=None):
        pianificate.append((guild_id, user_id, tipo, payload))
        return 1

    monkeypatch.setattr(scheduler, "schedule", _schedule)
    scena.pianificate = pianificate
    return scena


async def _clic(scena, utente):
    await voice_temp_repo.set_config(ID_SERVER, 1, scena.categoria.id)
    interazione = scena.interazione(utente)
    vista = CreateVoiceView()
    await vista.create_voice.callback(interazione)
    return interazione


# --- Voce 1: un canale per persona, via se resta vuoto ----------------------
async def test_secondo_clic_non_crea_un_altro_canale_e_rimanda_al_primo(pronta):
    utente = pronta.membro(ID_PROPRIETARIO)

    await _clic(pronta, utente)
    seconda = await _clic(pronta, utente)

    assert pronta.categoria.create_voice_channel.await_count == 1
    primo = next(c for c in pronta.canali.values() if c is not pronta.categoria)
    assert primo.mention in _testo(seconda.followup.send.call_args) or primo.mention in _testo(
        seconda.response.send_message.call_args
    )


async def test_clic_di_persone_diverse_creano_un_canale_a_testa(pronta):
    await _clic(pronta, pronta.membro(ID_PROPRIETARIO))
    await _clic(pronta, pronta.membro(ID_OSPITE))

    assert pronta.categoria.create_voice_channel.await_count == 2


async def test_il_canale_del_bottone_si_pianifica_per_la_pulizia_se_resta_vuoto(pronta):
    await _clic(pronta, pronta.membro(ID_PROPRIETARIO))

    assert [p[2] for p in pronta.pianificate] == [modulo.VOCALE_VUOTO_ACTION_TYPE]
    assert pronta.pianificate[0][3]["channel_id"] in pronta.canali


async def test_il_lavoro_cancella_il_canale_ancora_vuoto(pronta):
    canale = await pronta.crea_canale_di(pronta.membro(ID_PROPRIETARIO))
    canale.members.clear()
    bot = MagicMock()
    bot.get_guild.return_value = pronta.guild

    await VoiceTempCog(bot).handle_vocale_vuoto(ID_SERVER, ID_PROPRIETARIO, {"channel_id": canale.id})

    canale.delete.assert_awaited_once()
    assert await voice_temp_repo.get_owner(canale.id) is None


async def test_il_lavoro_lascia_il_canale_se_qualcuno_e_entrato(pronta):
    canale = await pronta.crea_canale_di(pronta.membro(ID_PROPRIETARIO))  # il proprietario è dentro
    bot = MagicMock()
    bot.get_guild.return_value = pronta.guild

    await VoiceTempCog(bot).handle_vocale_vuoto(ID_SERVER, ID_PROPRIETARIO, {"channel_id": canale.id})

    canale.delete.assert_not_awaited()
    assert await voice_temp_repo.get_owner(canale.id) == ID_PROPRIETARIO


# --- Voce 2: spostamento fallito = canale cancellato -------------------------
async def test_spostamento_fallito_cancella_il_canale_appena_creato(pronta):
    utente = pronta.membro(ID_PROPRIETARIO)
    canale = await pronta.crea_canale_di(utente)
    canale.members.clear()
    utente.move_to = AsyncMock(side_effect=_errore_http(400))

    await VoiceTempCog._sposta(utente, canale)

    canale.delete.assert_awaited_once()
    assert await voice_temp_repo.get_owner(canale.id) is None


async def test_spostamento_fallito_ma_canale_non_vuoto_non_si_cancella(pronta):
    utente = pronta.membro(ID_PROPRIETARIO)
    canale = await pronta.crea_canale_di(utente)  # c'è già qualcuno dentro
    utente.move_to = AsyncMock(side_effect=_errore_http(400))

    await VoiceTempCog._sposta(utente, canale)

    canale.delete.assert_not_awaited()


# --- Voce 4: /vocali deny su un ruolo non scollega i moderatori --------------
async def test_deny_ruolo_non_scollega_moderatori_e_risponde_con_defer(pronta):
    proprietario = _con_ruolo(pronta.membro(ID_PROPRIETARIO), 5)
    canale = await pronta.crea_canale_di(proprietario)
    pronta.guild.me.top_role = _con_ruolo(pronta.membro(1, bot=True), 50).top_role
    comune = pronta.entra(_con_ruolo(pronta.membro(30), 1), canale)
    moderatore = pronta.entra(
        _con_ruolo(pronta.membro(31), 1, moderate_members=True), canale
    )
    ruolo = MagicMock(spec=discord.Role)
    ruolo.is_default.return_value = False
    ruolo.permissions = discord.Permissions.none()
    ruolo.members = [comune, moderatore]
    ruolo.mention = "<@&7>"
    ruolo.__lt__ = lambda self, altro: True
    canale.overwrites_for.return_value = discord.PermissionOverwrite()
    cog = VoiceTempCog(bot=None)
    interazione = pronta.interazione(proprietario)

    await cog.deny.callback(cog, interazione, ruolo)

    comune.move_to.assert_awaited_once()
    moderatore.move_to.assert_not_awaited()
    interazione.response.defer.assert_awaited_once()
