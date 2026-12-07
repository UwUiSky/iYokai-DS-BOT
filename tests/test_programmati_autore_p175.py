"""
tests/test_programmati_autore_p175.py
=====================================
Messaggi programmati: se l'autore esce dal server la serie si ferma (come i promemoria), e il permesso di
ping di ruolo si rilegge all'invio, non alla creazione (#175 voce 1, rapporto caccia utilità punto 12).
Funzioni coperte: UTL-110, UTL-111
"""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

import cogs.utility.scheduled_messages as sm

T0 = datetime(2026, 11, 9, 10, 0, tzinfo=timezone.utc)


def _membro(pinga: bool):
    m = MagicMock(spec=discord.Member)
    m.guild_permissions = discord.Permissions(mention_everyone=pinga)
    return m


def _canale():
    canale = MagicMock(spec=discord.TextChannel)
    canale.id = 5
    canale.send = AsyncMock(return_value=MagicMock(id=900))
    return canale


def _cog(monkeypatch, canale, membro):
    c = sm.ScheduledMessagesCog(MagicMock())
    c.bot.get_guild.return_value = MagicMock(get_channel=lambda _id: canale, get_member=lambda _id: membro)
    pianifica = AsyncMock(return_value=77)
    monkeypatch.setattr(sm.scheduler, "schedule", pianifica)
    monkeypatch.setattr(sm.scheduler, "list_pending_for_guild", AsyncMock(return_value=[]))
    monkeypatch.setattr(sm.everyone, "decidi", AsyncMock(return_value=sm.everyone.Esito.NESSUNA_MENZIONE))
    return c, pianifica


@pytest.mark.asyncio
async def test_autore_uscito_la_serie_si_ferma_senza_invio(monkeypatch):
    canale = _canale()
    c, pianifica = _cog(monkeypatch, canale, None)
    c._avvisa_autore = AsyncMock()
    payload = {"channel_id": 5, "message": "ciao", "ripeti": 3600, "quando": T0.isoformat()}
    await c.handle_scheduled_message_fire(1, 2, payload)
    canale.send.assert_not_called()
    pianifica.assert_not_called()  # niente giro dopo: la serie è chiusa
    c._avvisa_autore.assert_not_called()  # chi è uscito non si avvisa


@pytest.mark.asyncio
async def test_autore_uscito_anche_il_messaggio_singolo_non_parte(monkeypatch):
    canale = _canale()
    c, _ = _cog(monkeypatch, canale, None)
    await c.handle_scheduled_message_fire(1, 2, {"channel_id": 5, "message": "ciao"})
    canale.send.assert_not_called()


@pytest.mark.asyncio
async def test_il_permesso_di_ping_si_rilegge_all_invio(monkeypatch):
    canale = _canale()
    c, _ = _cog(monkeypatch, canale, _membro(pinga=False))  # alla creazione poteva, adesso no
    payload = {"channel_id": 5, "message": "<@&5>", "ping_ruoli": True, "ping_ruolo_id": 123}
    await c.handle_scheduled_message_fire(1, 2, payload)
    canale.send.assert_awaited_once()  # solo il messaggio: il ping breve del ruolo non parte
    assert canale.send.await_args.kwargs["allowed_mentions"].roles is False


@pytest.mark.asyncio
async def test_con_il_permesso_ancora_valido_il_ping_parte(monkeypatch):
    canale = _canale()
    c, _ = _cog(monkeypatch, canale, _membro(pinga=True))
    payload = {"channel_id": 5, "message": "<@&5>", "ping_ruoli": True, "ping_ruolo_id": 123}
    await c.handle_scheduled_message_fire(1, 2, payload)
    assert canale.send.await_count == 2
    assert canale.send.await_args_list[0].kwargs["allowed_mentions"].roles is True
    assert canale.send.await_args_list[1].args[0] == "<@&123>"
