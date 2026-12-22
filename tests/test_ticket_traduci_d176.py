"""
tests/test_ticket_traduci_d176.py
=================================
D176: nel messaggio di apertura del ticket e dove si mostrano motivi o dati scritti da una persona (log delle azioni con
dettaglio, esito della chiusura con motivo) c'è il bottone «Traduci» di `core/moderazione_traduci` (stesso custom_id: il
bottone persistente già registrato risponde). Dove non c'è testo di una persona il bottone non c'è. Discord finto.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from core.moderazione_traduci import CUSTOM_ID
from tests.support.discord_fakes import fake_guild, fake_interaction, fake_text_channel
from tests.support.area import area

modulo = area("cogs.tickets.tickets")


def _con_traduci(view) -> bool:
    return view is not None and sum(1 for c in view.children if getattr(c, "custom_id", None) == CUSTOM_ID) == 1


@pytest.fixture(autouse=True)
def _testi(monkeypatch):
    monkeypatch.setattr(modulo, "testo_guild", AsyncMock(side_effect=lambda g, k, **kw: "Traduci" if k == "modtrad_bottone" else k))
    monkeypatch.setattr(modulo, "_etichette_gestisci", AsyncMock(return_value={}))


async def test_il_benvenuto_ha_traduci_e_il_menu_dello_staff():
    i = fake_interaction()
    vista = await modulo._vista_benvenuto(i, None, SimpleNamespace(id=9))
    assert _con_traduci(vista) and any(isinstance(c, discord.ui.Select) or "MenuGestisci" in type(c).__name__ for c in vista.children)


async def test_il_benvenuto_tiene_anche_il_bottone_dell_assistente():
    from cogs.ai.ticket_ai import AssistenteTicketView

    i = fake_interaction()
    vista = await modulo._vista_benvenuto(i, AssistenteTicketView("it"), SimpleNamespace(id=9))
    assert _con_traduci(vista) and any(getattr(c, "custom_id", "") == "aitk:chiedi" for c in vista.children)


async def test_senza_ticket_il_benvenuto_ha_comunque_traduci():
    assert _con_traduci(await modulo._vista_benvenuto(fake_interaction(), None, None))


async def _log(monkeypatch, dettaglio):
    guild = fake_guild()
    monkeypatch.setattr(modulo.ticket_log_repo, "accese", AsyncMock(return_value={"chiuso"}))
    monkeypatch.setattr(modulo.db, "get_guild_setting", AsyncMock(return_value=None))
    monkeypatch.setattr(modulo.router, "destinazione", AsyncMock(return_value=object()))
    import core.moderazione_traduci as mt

    async def vista(g):
        return mt.VistaTraduci("Traduci")

    monkeypatch.setattr(mt, "vista_traduci", vista)
    invia = AsyncMock(return_value=True)
    monkeypatch.setattr(modulo.router, "invia_a", invia)
    await modulo.registra_azione(guild, "chiuso", SimpleNamespace(ticket_number=3, user_id=5), staff_id=7, dettaglio=dettaglio)
    return invia


async def test_il_log_con_un_motivo_ha_traduci(monkeypatch):
    invia = await _log(monkeypatch, "Problème résolu")
    invia.assert_awaited_once()
    kw = invia.await_args.kwargs
    assert _con_traduci(kw["view"]) and kw["allowed_mentions"].everyone is False


async def test_il_log_senza_dettaglio_non_ha_traduci(monkeypatch):
    invia = await _log(monkeypatch, None)
    invia.assert_awaited_once()
    assert "view" not in invia.await_args.kwargs


async def _chiudi(monkeypatch, motivo):
    cog = modulo.TicketsCog(MagicMock())
    i = fake_interaction(channel=fake_text_channel(55))
    ticket = SimpleNamespace(id=1, user_id=2, panel_id=None, ticket_number=4)
    monkeypatch.setattr(cog, "_chiudi_e_pianifica", AsyncMock(return_value=True))
    monkeypatch.setattr(modulo.ticket_repo, "get_ticket_by_channel", AsyncMock(return_value=ticket))
    monkeypatch.setattr(modulo, "_opzioni_pannello", AsyncMock(return_value=SimpleNamespace(chiusura_due_passi=False)))
    monkeypatch.setattr(modulo, "registra_azione", AsyncMock())
    monkeypatch.setattr(cog, "_transcript_senza_bloccare", AsyncMock())
    import core.moderazione_traduci as mt

    async def vista(g):
        return mt.VistaTraduci("Traduci")

    monkeypatch.setattr(mt, "vista_traduci", vista)
    try:
        await cog.esegui_close(i, ticket, motivo)
    except Exception:  # noqa: BLE001 - dopo la risposta il resto della chiusura non interessa qui
        pass
    return i.response.send_message.await_args.kwargs


async def test_la_chiusura_con_motivo_ha_traduci_e_senza_no(monkeypatch):
    con = await _chiudi(monkeypatch, "Risolto, grazie")
    assert _con_traduci(con["view"]) and con["allowed_mentions"].everyone is False
    senza = await _chiudi(monkeypatch, None)
    assert "view" not in senza
