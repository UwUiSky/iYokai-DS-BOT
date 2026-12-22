"""
tests/test_ticket_bloxlink_modulo.py
====================================
TKT-088 (D66): la finestra della chiave Bloxlink (solo chi gestisce il server, mai la chiave nelle risposte, campo vuoto
toglie) e l'avviso allo staff quando Bloxlink rifiuta la chiave. Discord e servizio finti.
"""

from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from core import ticket_integrazioni_servizio as servizio
from core import ticket_roblox
from tests.support.discord_fakes import fake_guild, fake_interaction, fake_member, fake_text_channel
from tests.support.area import area

modulo = area("cogs.tickets.tickets")

CHIAVE = "chiave-segreta-di-prova-1"


@pytest.fixture(autouse=True)
def _testi(monkeypatch):
    async def finto(interaction, chiave, **kw):
        return chiave

    monkeypatch.setattr(modulo, "testo_per", finto)


def _modulo(valore):
    m = modulo.ModuloBloxlink("t", "c", "p")
    m.chiave._value = valore  # il valore scritto dall'utente
    return m


def _interazione(gestore: bool):
    permessi = discord.Permissions(manage_guild=gestore)
    return fake_interaction(user=fake_member(guild_permissions=permessi))


async def test_la_finestra_ha_i_limiti_e_il_campo_e_facoltativo():
    m = modulo.ModuloBloxlink("t" * 80, "c" * 80, "p" * 200)
    assert len(m.title) <= 45 and len(m.chiave.label) <= 45 and len(m.chiave.placeholder) <= 100
    assert m.chiave.max_length == 200 and m.chiave.required is False


async def test_chi_non_gestisce_il_server_e_rifiutato_e_niente_si_salva(monkeypatch):
    imposta = AsyncMock()
    monkeypatch.setattr(modulo.integrazioni_servizio, "imposta", imposta)
    i = _interazione(False)
    await _modulo(CHIAVE).on_submit(i)
    imposta.assert_not_awaited()
    assert i.response.send_message.await_args.args[0] == "tickets_bloxlink_solo_gestori"


async def test_il_salvataggio_risponde_in_privato_senza_ripetere_la_chiave(monkeypatch):
    imposta = AsyncMock(return_value=servizio.Esito.SALVATA)
    monkeypatch.setattr(modulo.integrazioni_servizio, "imposta", imposta)
    i = _interazione(True)
    await _modulo(CHIAVE).on_submit(i)
    assert imposta.await_args.args == (i.guild.id, CHIAVE, i.user.id)
    args, kw = i.response.send_message.await_args
    assert args[0] == "tickets_bloxlink_salvata" and kw["ephemeral"] is True and CHIAVE not in str(args) + str(kw)


@pytest.mark.parametrize("esito", list(servizio.Esito))
async def test_ogni_esito_ha_un_testo_nel_catalogo(esito):
    import json

    for lingua in ("it", "en-US", "de", "es-ES", "fr", "ja", "ko", "ru", "uk", "zh-CN"):
        testi = json.load(open(f"locales/{lingua}/testi.json", encoding="utf-8"))
        assert testi[f"tickets_bloxlink_{esito.value}"]


async def test_il_comando_apre_la_finestra_solo_a_chi_gestisce(monkeypatch):
    cog = modulo.TicketsCog(MagicMock())
    comando = cog.ticket_bloxlink.callback if hasattr(cog.ticket_bloxlink, "callback") else cog.ticket_bloxlink
    i = _interazione(False)
    await comando(cog, i) if comando is not cog.ticket_bloxlink else await comando(i)
    i.response.send_modal.assert_not_awaited()
    i = _interazione(True)
    await comando(cog, i) if comando is not cog.ticket_bloxlink else await comando(i)
    i.response.send_modal.assert_awaited_once()
    assert isinstance(i.response.send_modal.await_args.args[0], modulo.ModuloBloxlink)


async def _prepara(monkeypatch, *, destinazione):
    guild = fake_guild()
    canale = fake_text_channel()
    canale.send = AsyncMock()
    monkeypatch.setattr(modulo, "lingua_risposta", AsyncMock(return_value="it"))
    monkeypatch.setattr(modulo.db, "get_guild_setting", AsyncMock(return_value=True))
    monkeypatch.setattr(ticket_roblox, "disponibile", AsyncMock(return_value=True))
    monkeypatch.setattr(ticket_roblox, "profilo", AsyncMock(side_effect=ticket_roblox.ChiaveRifiutata))
    monkeypatch.setattr(modulo.router, "destinazione", AsyncMock(return_value=destinazione))
    invia = AsyncMock()
    monkeypatch.setattr(modulo.router, "invia_a", invia)
    return guild, canale, invia


async def test_chiave_rifiutata_avvisa_il_log_dei_ticket(monkeypatch):
    guild, canale, invia = await _prepara(monkeypatch, destinazione=object())
    await modulo._profilo_roblox(canale, guild, fake_member())
    invia.assert_awaited_once()
    assert "bloxlink" in invia.await_args.kwargs["embed"].description.lower()
    canale.send.assert_not_awaited()


async def test_senza_log_l_avviso_va_nel_ticket(monkeypatch):
    guild, canale, invia = await _prepara(monkeypatch, destinazione=None)
    await modulo._profilo_roblox(canale, guild, fake_member())
    invia.assert_not_awaited()
    canale.send.assert_awaited_once()
    assert canale.send.await_args.kwargs["allowed_mentions"].everyone is False
