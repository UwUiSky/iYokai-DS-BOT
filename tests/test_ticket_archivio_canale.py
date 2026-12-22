"""
tests/test_ticket_archivio_canale.py
====================================
TKT-073 (D66): la copia del transcript nel canale di archivio scelto dal server. Il canale si salva senza toccare giorni e
interruttore, il comando rifiuta canali o permessi sbagliati, l'invio non menziona nessuno, salta i file troppo grandi e non
solleva mai. Database vero, Discord finto.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from core import data_registry, ticket_archivio_canale as archivio
from core.repositories.ticket_trascrizioni_repo import ticket_trascrizioni_repo as repo
from tests.support.discord_fakes import fake_guild, fake_interaction, fake_text_channel
from tests.support.area import area

modulo = area("cogs.tickets.tickets")

GUILD = 9200


@pytest.fixture
async def conn(clean_db, monkeypatch):
    monkeypatch.setattr(repo, "_pool_provider", lambda: clean_db)
    return clean_db


def _canale(permessi_ok=True, id_=4321):
    canale = fake_text_channel(id_)
    canale.send = AsyncMock()
    canale.mention = f"<#{id_}>"
    canale.permissions_for = MagicMock(return_value=discord.Permissions(view_channel=permessi_ok, send_messages=permessi_ok, attach_files=permessi_ok))
    return canale


def _server(canale, limite=8 * 1024 * 1024):
    guild = fake_guild(GUILD)
    guild.get_channel_or_thread = MagicMock(return_value=canale)
    guild.filesize_limit = limite
    return guild


async def test_il_canale_si_salva_senza_toccare_giorni_e_interruttore(conn):
    await repo.imposta_opzioni(GUILD, False, 30)
    await archivio.imposta(GUILD, 4321)
    o = await repo.opzioni(GUILD)
    assert (o.attiva, o.giorni, o.canale_archivio_id) == (False, 30, 4321)
    await repo.imposta_opzioni(GUILD, True, 60)  # le opzioni del pannello non cancellano il canale
    assert (await repo.opzioni(GUILD)).canale_archivio_id == 4321
    await archivio.imposta(GUILD, None)
    assert await archivio.canale_scelto(GUILD) is None


async def test_senza_riga_il_canale_non_c_e(conn):
    assert await archivio.canale_scelto(GUILD + 1) is None


async def test_invio_senza_menzioni_un_file_per_messaggio(conn):
    await archivio.imposta(GUILD, 4321)
    canale = _canale()
    n = await archivio.invia(_server(canale), SimpleNamespace(id=1), [("a.html", b"<p>x</p>"), ("b.txt", b"x")], "Archivio del ticket #0001 @everyone")
    assert n == 2 and canale.send.await_count == 2
    kw = canale.send.await_args.kwargs
    assert kw["allowed_mentions"].everyone is False and kw["allowed_mentions"].users is False and kw["allowed_mentions"].roles is False


async def test_file_troppo_grande_e_errore_di_discord_non_fermano_gli_altri(conn):
    await archivio.imposta(GUILD, 4321)
    canale = _canale()
    errore = discord.HTTPException(MagicMock(status=500, reason="x"), "boom")
    canale.send = AsyncMock(side_effect=[errore, None])
    n = await archivio.invia(_server(canale, limite=10), SimpleNamespace(id=1), [("grande.html", b"x" * 50), ("uno.html", b"1"), ("due.html", b"2")], "t")
    assert n == 1 and canale.send.await_count == 2  # il grande e' saltato, il primo e' fallito, il secondo e' arrivato


async def test_canale_sparito_o_senza_permessi_non_invia_e_non_solleva(conn):
    await archivio.imposta(GUILD, 4321)
    assert await archivio.invia(_server(None), SimpleNamespace(id=1), [("a.html", b"x")], "t") == 0
    canale = _canale(permessi_ok=False)
    guild = _server(canale)
    guild.me = MagicMock()
    assert await archivio.invia(guild, SimpleNamespace(id=1), [("a.html", b"x")], "t") == 0
    canale.send.assert_not_awaited()


async def test_senza_canale_scelto_non_fa_niente(conn):
    canale = _canale()
    assert await archivio.invia(_server(canale), SimpleNamespace(id=1), [("a.html", b"x")], "t") == 0
    canale.send.assert_not_awaited()


async def test_un_forum_o_un_vocale_non_sono_canali_validi():
    assert archivio.canale_valido(fake_text_channel()) is True
    from tests.support.discord_fakes import fake_forum_channel, fake_voice_channel

    assert archivio.canale_valido(fake_forum_channel()) is False and archivio.canale_valido(fake_voice_channel()) is False


@pytest.fixture
def testi(monkeypatch):
    async def finto(interaction, chiave, **kw):
        return chiave + ("|" + ",".join(f"{k}={v}" for k, v in kw.items()) if kw else "")

    monkeypatch.setattr(modulo, "testo_per", finto)


async def _comando(cog, i, **kw):
    f = cog.ticket_archivio
    f = getattr(f, "callback", f)
    return await (f(i, **kw) if not hasattr(cog.ticket_archivio, "callback") else f(cog, i, **kw))


async def test_il_comando_rifiuta_permessi_mancanti_e_accetta_il_canale_giusto(conn, testi):
    cog = modulo.TicketsCog(MagicMock())
    guild = fake_guild(GUILD)
    guild.me = MagicMock()
    i = fake_interaction(guild=guild)
    cattivo = _canale(permessi_ok=False)
    await _comando(cog, i, canale=cattivo)
    assert i.response.send_message.await_args.args[0].startswith("ticket_archivio_permessi")
    assert await archivio.canale_scelto(GUILD) is None
    i = fake_interaction(guild=guild)
    await _comando(cog, i, canale=_canale())
    assert i.response.send_message.await_args.args[0].startswith("ticket_archivio_impostato")
    assert await archivio.canale_scelto(GUILD) == 4321
    i = fake_interaction(guild=guild)
    await _comando(cog, i)  # senza parametri: mostra
    assert i.response.send_message.await_args.args[0].startswith("ticket_archivio_attuale")
    i = fake_interaction(guild=guild)
    await _comando(cog, i, togli=True)
    assert i.response.send_message.await_args.args[0] == "ticket_archivio_tolto" and await archivio.canale_scelto(GUILD) is None


async def test_il_comando_rifiuta_un_forum(conn, testi):
    from tests.support.discord_fakes import fake_forum_channel

    cog = modulo.TicketsCog(MagicMock())
    guild = fake_guild(GUILD)
    guild.me = MagicMock()
    i = fake_interaction(guild=guild)
    await _comando(cog, i, canale=fake_forum_channel())
    assert i.response.send_message.await_args.args[0] == "ticket_archivio_non_valido"


def test_la_scadenza_e_il_canale_sono_nel_registro_dei_dati():
    voci = {t.nome: t for t in data_registry.REGISTRO}
    assert voci["ticket_trascrizioni"].scadenza is not None
    assert "canale" in voci["ticket_trascrizioni_opzioni"].descrizione


async def test_la_chiusura_manda_la_copia_nel_canale_di_archivio(conn, monkeypatch):
    """`_deliver_transcript` chiama l'archivio con i file del transcript anche se il log dei ticket non c'e'."""
    cog = modulo.TicketsCog(MagicMock())
    guild = fake_guild(GUILD)
    ticket = SimpleNamespace(id=7, ticket_number=12, user_id=1)
    file_pronti = [("t.html", b"<p>ciao</p>")]
    monkeypatch.setattr(modulo.trascrizioni, "attiva", AsyncMock(return_value=False))
    monkeypatch.setattr(cog, "_file_transcript", AsyncMock(return_value=file_pronti))
    monkeypatch.setattr(modulo.db, "get_guild_setting", AsyncMock(return_value=None))
    monkeypatch.setattr(modulo.router, "destinazione", AsyncMock(return_value=None))
    monkeypatch.setattr(modulo, "testo_guild", AsyncMock(side_effect=lambda g, k, **kw: f"{k}:{kw.get('numero', '')}"))
    invia = AsyncMock(return_value=1)
    monkeypatch.setattr(modulo.archivio_canale, "invia", invia)
    await cog._deliver_transcript(guild, fake_text_channel(), ticket, dm=False)
    invia.assert_awaited_once_with(guild, ticket, file_pronti, "ticket_archivio_contenuto:0012")
