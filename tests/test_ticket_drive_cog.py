"""
tests/test_ticket_drive_cog.py
==============================
TKT-073 (#157): la chiusura del ticket manda i file anche a Google Drive (mai blocca il resto), un rifiuto di Google avvisa lo
staff nel log dei ticket una volta sola, e `/admin-ticket archivio drive:...` usa lo stesso punto del pannello.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from core import ticket_archivio_drive as drive
from core.repositories.ticket_drive_repo import ticket_drive_repo as repo
from tests.test_ticket_archivio_drive import CHIAVE, Finto, _cfg
from tests.support.discord_fakes import fake_guild, fake_interaction, fake_text_channel
from tests.support.area import area

modulo = area("cogs.tickets.tickets")

GUILD = 9500


@pytest.fixture
async def conn(clean_db, monkeypatch):
    monkeypatch.setattr(repo, "_pool_provider", lambda: clean_db)
    monkeypatch.setattr(drive, "config", _cfg())
    return clean_db


@pytest.fixture
def cog(monkeypatch):
    monkeypatch.setattr(modulo.trascrizioni, "attiva", AsyncMock(return_value=False))
    monkeypatch.setattr(modulo.db, "get_guild_setting", AsyncMock(return_value=None))
    monkeypatch.setattr(modulo.router, "destinazione", AsyncMock(return_value=None))
    monkeypatch.setattr(modulo.archivio_canale, "invia", AsyncMock(return_value=0))
    monkeypatch.setattr(modulo, "testo_guild", AsyncMock(side_effect=lambda g, k, **kw: k))
    c = modulo.TicketsCog(MagicMock())
    monkeypatch.setattr(c, "_file_transcript", AsyncMock(return_value=[("t.html", b"<p>ciao</p>")]))
    return c


async def test_la_chiusura_manda_i_file_anche_a_drive(cog, monkeypatch):
    invia = AsyncMock(return_value=1)
    monkeypatch.setattr(modulo.archivio_drive, "invia", invia)
    guild = fake_guild(GUILD)
    await cog._deliver_transcript(guild, fake_text_channel(), SimpleNamespace(id=7, ticket_number=12, user_id=1), dm=False)
    invia.assert_awaited_once_with(GUILD, 12, [("t.html", b"<p>ciao</p>")])


async def test_il_rifiuto_di_google_avvisa_lo_staff_nel_log_dei_ticket(cog, monkeypatch):
    monkeypatch.setattr(modulo.archivio_drive, "invia", AsyncMock(side_effect=drive.DriveRifiutato))
    destinazione = object()
    monkeypatch.setattr(modulo.router, "destinazione", AsyncMock(return_value=destinazione))
    invia_a = AsyncMock()
    monkeypatch.setattr(modulo.router, "invia_a", invia_a)
    await cog._deliver_transcript(fake_guild(GUILD), fake_text_channel(), SimpleNamespace(id=7, ticket_number=12, user_id=1), dm=False)
    avvisi = [c for c in invia_a.await_args_list if "embed" in c.kwargs]
    assert len(avvisi) == 1
    embed = avvisi[0].kwargs["embed"]
    assert embed.title == "tickets_drive_rifiutato_titolo" and "token" not in (embed.description or "").lower()


async def test_un_errore_di_drive_non_toglie_il_dm_della_chiusura(cog, monkeypatch):
    monkeypatch.setattr(modulo.archivio_drive, "invia", AsyncMock(side_effect=RuntimeError("boom")))
    utente = MagicMock()
    utente.send = AsyncMock()
    guild = fake_guild(GUILD)
    guild.get_member = MagicMock(return_value=utente)
    monkeypatch.setattr(modulo, "lingua_risposta", AsyncMock(return_value="it"))
    await cog._deliver_transcript(guild, fake_text_channel(), SimpleNamespace(id=7, ticket_number=12, user_id=1), dm=True)
    utente.send.assert_awaited()


@pytest.fixture
def testi(monkeypatch):
    async def finto(interaction, chiave, **kw):
        return chiave + ("|" + ",".join(f"{k}={v}" for k, v in kw.items()) if kw else "")

    monkeypatch.setattr(modulo, "testo_per", finto)


async def _comando(cog, i, **kw):
    f = cog.ticket_archivio
    return await (f.callback(cog, i, **kw) if hasattr(f, "callback") else f(i, **kw))


def _scelta(valore):
    return discord.app_commands.Choice(name=valore, value=valore)


async def test_il_comando_mostra_lo_stato_e_scollega_dallo_stesso_punto_del_pannello(conn, cog, testi, monkeypatch):
    guild = fake_guild(GUILD)
    i = fake_interaction(guild=guild)
    await _comando(cog, i, drive=_scelta("stato"))
    assert i.response.send_message.await_args.args[0].startswith("ticket_drive_stato_no|link=https://pannello.example/server/9500/ticket/impostazioni")
    segreto = await drive.crea_stato(GUILD, 5, "a" * 64)

    async def si(g, u):
        return True

    await drive.completa_collegamento(segreto, "c", "a" * 64, ammesso=si, cliente=Finto())
    i = fake_interaction(guild=guild)
    await _comando(cog, i, drive=_scelta("stato"))
    assert i.response.send_message.await_args.args[0] == "ticket_drive_stato_si"
    monkeypatch.setattr(drive, "ClienteGoogle", Finto)
    i = fake_interaction(guild=guild)
    await _comando(cog, i, drive=_scelta("scollega"))
    i.response.defer.assert_awaited_once_with(ephemeral=True)  # la revoca può durare fino a 25 secondi
    assert i.followup.send.await_args.args[0] == "ticket_drive_scollegato" and await repo.leggi(GUILD) is None
    i = fake_interaction(guild=guild)
    await _comando(cog, i, drive=_scelta("scollega"))
    assert i.followup.send.await_args.args[0] == "ticket_drive_niente"


async def test_il_comando_dice_che_drive_non_e_disponibile_senza_chiavi(conn, cog, testi, monkeypatch):
    monkeypatch.setattr(drive, "config", _cfg(GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET=""))
    i = fake_interaction(guild=fake_guild(GUILD))
    await _comando(cog, i, drive=_scelta("stato"))
    assert i.response.send_message.await_args.args[0] == "ticket_drive_stato_spento"
