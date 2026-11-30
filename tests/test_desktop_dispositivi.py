"""
tests/test_desktop_dispositivi.py
=================================
SPEC D.1 (#108): l'avviso «nuovo dispositivo collegato» (messaggio privato, senza menzioni, mai un errore).
"""

from unittest.mock import AsyncMock, MagicMock

import discord

from core import desktop_dispositivi as dd


def _client(utente):
    client = MagicMock()
    client.get_user = MagicMock(return_value=utente)
    client.fetch_user = AsyncMock(return_value=utente)
    return client


async def test_il_messaggio_privato_porta_il_nome_e_non_menziona_nessuno():
    utente = MagicMock()
    utente.send = AsyncMock()
    assert await dd.avvisa_nuovo_dispositivo(_client(utente), 7, "PC di casa") is True
    testo = utente.send.await_args.args[0]
    assert "PC di casa" in testo
    assert utente.send.await_args.kwargs["allowed_mentions"].everyone is False


async def test_dm_chiusi_o_utente_sconosciuto_non_solleva():
    chiuso = MagicMock()
    chiuso.send = AsyncMock(side_effect=discord.Forbidden(MagicMock(status=403), "chiusi"))
    assert await dd.avvisa_nuovo_dispositivo(_client(chiuso), 7, "PC") is False
    client = _client(None)
    client.fetch_user = AsyncMock(side_effect=discord.NotFound(MagicMock(status=404), "no"))
    assert await dd.avvisa_nuovo_dispositivo(client, 7, "PC") is False
