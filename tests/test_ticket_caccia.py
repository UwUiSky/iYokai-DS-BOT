"""
tests/test_ticket_caccia.py
===========================
Correzioni della caccia ai bug sui ticket (issue #170, voci 3, 5, 6, 10, 12).
Database vero; Discord finto (stessa scena di test_ticket_chiusi).
"""

from unittest.mock import AsyncMock, MagicMock

import discord

from core.repositories.ticket_form_repo import ticket_form_repo
from core.repositories.ticket_repo import ticket_repo
from tests.support.discord_fakes import fake_member, fake_role
from tests.test_ticket_chiusi import (  # noqa: F401  (fixture autouse e di scena)
    CANALE,
    GUILD_ID,
    UTENTE,
    _inter,
    _pannello_con_ticket,
    _pool,
    _scena,
    cog,
)
from tests.support.area import area

modulo = area("cogs.tickets.tickets")


def _con_cog(i, cog):
    i.client = MagicMock()
    i.client.get_cog.return_value = cog
    return i


# --- Voce 3: /ticket remove non toglie il bot --------------------------------
async def test_remove_rifiuta_il_bot_stesso(cog):
    await _pannello_con_ticket()
    guild, canale, utente, manager = _scena()
    i = _inter(guild, canale, manager)

    await cog.remove.callback(cog, i, guild.me, None)

    canale.set_permissions.assert_not_awaited()
    assert i.response.send_message.await_count == 1


# --- Voce 5: «Elimina» del ticket chiuso = livello admin ---------------------
async def test_elimina_del_ticket_chiuso_non_e_per_un_addetto_non_admin(cog, monkeypatch):
    await _pannello_con_ticket(chiusura_due_passi=True)
    guild, canale, utente, manager = _scena()
    await cog.close.callback(cog, _inter(guild, canale, utente), None)
    ticket = await ticket_repo.get_ticket_by_channel(CANALE)
    monkeypatch.setattr(modulo, "_ruoli_staff", AsyncMock(return_value=[600]))
    monkeypatch.setattr(modulo, "_ruoli_admin", AsyncMock(return_value={601}))
    addetto = fake_member(40, roles=[fake_role(600, "Addetti")])
    cog._elimina_canale = AsyncMock()

    i = _con_cog(_inter(guild, canale, addetto), cog)
    await modulo.BottoneChiuso(ticket.id, "e").callback(i)

    cog._elimina_canale.assert_not_awaited()
    assert "admin" in str(i.response.send_message.call_args)


# --- Voce 6: riapertura in un'altra lingua ------------------------------------
async def test_riapri_in_inglese_toglie_comunque_i_bottoni(cog, monkeypatch):
    await _pannello_con_ticket(chiusura_due_passi=True)
    guild, canale, utente, manager = _scena()
    await cog.close.callback(cog, _inter(guild, canale, utente), None)
    ticket = await ticket_repo.get_ticket_by_channel(CANALE)
    monkeypatch.setattr(modulo, "lingua_interazione", AsyncMock(return_value="en-US"))
    i = _con_cog(_inter(guild, canale, manager), cog)
    i.message = MagicMock()
    i.message.edit = AsyncMock()

    await modulo.BottoneChiuso(ticket.id, "r").callback(i)

    assert (await ticket_repo.get_ticket_by_channel(CANALE)).status == "open"
    i.message.edit.assert_awaited_once_with(view=None)


# --- Voce 10: il log si scrive dopo la risposta -------------------------------
async def test_chiusura_risponde_prima_di_scrivere_il_log(cog, monkeypatch):
    await _pannello_con_ticket()
    guild, canale, utente, _ = _scena()
    ordine = []
    i = _inter(guild, canale, utente)
    i.response.send_message.side_effect = lambda *a, **k: ordine.append("risposta")
    monkeypatch.setattr(modulo, "registra_azione", AsyncMock(side_effect=lambda *a, **k: ordine.append("log")))
    cog.bot = MagicMock()
    cog.bot.get_guild.return_value = guild

    await cog.close.callback(cog, i, None)

    assert ordine == ["risposta", "log"]


async def test_voto_risponde_prima_di_scrivere_il_log(cog, monkeypatch):
    await _pannello_con_ticket()
    ticket = await ticket_repo.get_ticket_by_channel(CANALE)
    ordine = []
    guild, canale, utente, _ = _scena()
    i = _inter(guild, canale, utente)
    i.client = MagicMock()
    i.response.edit_message.side_effect = lambda *a, **k: ordine.append("risposta")
    monkeypatch.setattr(modulo, "registra_azione", AsyncMock(side_effect=lambda *a, **k: ordine.append("log")))
    monkeypatch.setattr(modulo.ticket_repo, "set_rating", AsyncMock(return_value=True))
    monkeypatch.setattr(modulo.ticket_form_repo, "questionario_in_attesa", AsyncMock(return_value=None))

    await modulo.BottoneVoto(ticket.id, 5).callback(i)

    assert ordine == ["risposta", "log"]


# --- Voce 12: un ticket che non si chiude non ferma gli altri -----------------
async def test_uscita_dell_utente_chiude_gli_altri_ticket_anche_se_uno_fallisce(cog):
    p1 = await ticket_form_repo.crea_pannello(GUILD_ID, "Uno", 1, "Uno")
    p2 = await ticket_form_repo.crea_pannello(GUILD_ID, "Due", 1, "Due")
    await ticket_repo.create_ticket(GUILD_ID, UTENTE, 300, ticket_number=1, panel_id=p1.id, max_aperti=2)
    await ticket_repo.create_ticket(GUILD_ID, UTENTE, 301, ticket_number=2, panel_id=p2.id, max_aperti=2)
    guild, canale, utente, _ = _scena()
    guild.get_channel_or_thread = MagicMock(side_effect=lambda cid: MagicMock(id=cid))
    utente.guild = guild
    chiusi = []

    async def _chiudi(guild_, channel, ticket, **kw):
        chiusi.append(ticket.channel_id)
        if len(chiusi) == 1:
            raise RuntimeError("scheduler giù")

    cog._chiudi_da_sistema = _chiudi

    await cog.on_member_remove(utente)

    assert sorted(chiusi) == [300, 301]


# --- Voce 7: i motivi salvati seguono la lingua del server --------------------
async def test_motivo_di_chiusura_per_uscita_e_nella_lingua_del_server(cog, monkeypatch):
    import core.i18n as i18n

    monkeypatch.setattr(i18n, "lingua_risposta", AsyncMock(return_value="en-US"))
    await _pannello_con_ticket()
    guild, canale, utente, _ = _scena()
    guild.get_channel_or_thread = MagicMock(return_value=canale)
    utente.guild = guild
    ricevuti = {}

    async def _chiudi(guild_, channel, ticket, **kw):
        ricevuti.update(kw)

    cog._chiudi_da_sistema = _chiudi

    await cog.on_member_remove(utente)

    assert ricevuti["ragione"] == "The user left the server"
    assert "left the server" in ricevuti["motivo"]
