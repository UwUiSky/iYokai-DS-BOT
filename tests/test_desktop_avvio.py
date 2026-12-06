"""
tests/test_desktop_avvio.py
===========================
Caccia al pannello (#177, WB1) voce 1 e 9: il riavvio del bot non scollega i dispositivi Desktop.
Si revoca solo quando l'assenza della persona è certa.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord

from tests.test_desktop_api import ME, _auth, mondo  # noqa: F401


def _non_trovato() -> discord.NotFound:
    return discord.NotFound(SimpleNamespace(status=404, reason="x"), "Unknown Member")


async def test_bot_non_pronto_non_revoca_niente(mondo):
    mondo.bot.is_ready = MagicMock(return_value=False)
    mondo.bot.guilds = []
    r = await mondo.client.get("/api/desktop/io", headers=_auth(mondo))
    assert r.status == 503 and (await r.json())["errore"] == "bot_non_pronto"
    assert await mondo.repo.collegato(ME)
    mondo.bot.is_ready = MagicMock(return_value=True)
    mondo.bot.guilds = [mondo.guild]
    assert (await mondo.client.get("/api/desktop/io", headers=_auth(mondo))).status == 200


async def test_cache_membri_non_piena_si_chiede_a_discord(mondo):
    mondo.guild.get_member.side_effect = lambda u: None
    mondo.guild.chunked = False
    mondo.guild.fetch_member = AsyncMock(return_value=SimpleNamespace(id=ME))
    assert (await mondo.client.get("/api/desktop/io", headers=_auth(mondo))).status == 200
    assert await mondo.repo.collegato(ME)


async def test_assenza_certa_dopo_fetch_revoca(mondo):
    mondo.guild.get_member.side_effect = lambda u: None
    mondo.guild.chunked = False
    mondo.guild.fetch_member = AsyncMock(side_effect=_non_trovato())
    r = await mondo.client.get("/api/desktop/io", headers=_auth(mondo))
    assert r.status == 401 and (await r.json())["errore"] == "token_revocato"
    assert not await mondo.repo.collegato(ME)


async def test_errore_di_rete_nel_fetch_non_revoca(mondo):
    mondo.guild.get_member.side_effect = lambda u: None
    mondo.guild.chunked = False
    mondo.guild.fetch_member = AsyncMock(side_effect=discord.HTTPException(SimpleNamespace(status=500, reason="x"), "boom"))
    r = await mondo.client.get("/api/desktop/io", headers=_auth(mondo))
    assert r.status == 200
    assert await mondo.repo.collegato(ME)


async def test_tetto_di_fetch_non_revoca(mondo):
    altri = []
    for n in range(8):
        g = MagicMock()
        g.id, g.chunked = 900 + n, False
        g.get_member = MagicMock(return_value=None)
        g.fetch_member = AsyncMock(side_effect=_non_trovato())
        altri.append(g)
    mondo.guild.get_member.side_effect = lambda u: None
    mondo.bot.guilds = altri
    r = await mondo.client.get("/api/desktop/io", headers=_auth(mondo))
    assert r.status == 200 and await mondo.repo.collegato(ME)


async def test_solo_in_un_server_del_marchio_non_perde_il_token(mondo):
    mondo.guild.get_member.side_effect = lambda u: None
    marchio = MagicMock()
    marchio.is_ready = MagicMock(return_value=True)
    sede = MagicMock()
    sede.id = 777
    sede.fetch_member = AsyncMock(return_value=SimpleNamespace(id=ME))
    marchio.guilds = [sede]
    mondo.bot.get_cog = MagicMock(return_value=SimpleNamespace(gestore=SimpleNamespace(client_attivi=lambda: [marchio])))
    assert (await mondo.client.get("/api/desktop/io", headers=_auth(mondo))).status == 200
    assert await mondo.repo.collegato(ME)


async def test_marchio_non_ancora_pronto_non_revoca(mondo):
    mondo.guild.get_member.side_effect = lambda u: None
    marchio = MagicMock()
    marchio.is_ready = MagicMock(return_value=False)
    marchio.guilds = []
    mondo.bot.get_cog = MagicMock(return_value=SimpleNamespace(gestore=SimpleNamespace(client_attivi=lambda: [marchio])))
    assert (await mondo.client.get("/api/desktop/io", headers=_auth(mondo))).status == 200
    assert await mondo.repo.collegato(ME)
