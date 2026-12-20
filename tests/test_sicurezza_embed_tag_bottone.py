"""
tests/test_sicurezza_embed_tag_bottone.py
=========================================
SC2-6 (#150): il bottone «mostra tag» di un embed passa dagli stessi cancelli dell'innesco (permesso, vietati, gruppo, pausa).
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
from discord.ext import commands

import cogs.utility.embed_avanzati as ea
import cogs.utility.custom_commands as cc
from tests.support.discord_fakes import fake_guild, fake_interaction, fake_member

G = 666


async def test_il_bottone_dell_embed_rispetta_i_limiti_del_tag(monkeypatch):
    tag = SimpleNamespace(
        name="staff", guild_id=G, response="ok", permesso="manage_guild", solo_nsfw=False, bersaglio=False,
        utenti_vietati=(555,), ruoli_vietati=(), canali_vietati=(), cancella_messaggi=False, gruppo=None,
        role_id=42, role_action="dai", created_by=1,
    )
    monkeypatch.setattr(ea.tag_inneschi_repo, "bottone", AsyncMock(return_value=None))
    monkeypatch.setattr(ea.embed_bottoni_repo, "prendi", AsyncMock(return_value=SimpleNamespace(tipo="tag", valore="staff")))
    monkeypatch.setattr(ea.custom_command_repo, "get_tag", AsyncMock(return_value=tag))
    monkeypatch.setattr(ea, "lingua_interazione", AsyncMock(return_value="it"))
    monkeypatch.setattr(cc, "lingua_server", AsyncMock(return_value="it"))
    monkeypatch.setattr(cc.custom_command_repo, "get_risposte", AsyncMock(return_value=[]))

    bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
    cog = cc.CustomCommandsCog(bot)
    ruolo_dato = AsyncMock(return_value=None)
    monkeypatch.setattr(cog, "_applica_ruolo", ruolo_dato)

    guild = fake_guild(G)
    utente = fake_member(555)  # nessun permesso, e per di più tra gli utenti vietati del tag
    utente.guild = guild
    inter = fake_interaction(guild=guild, user=utente)
    inter.client = MagicMock()
    inter.client.get_cog = MagicMock(return_value=cog)

    assert cog._rifiuto(tag, utente, inter.channel, None) is not None  # col comando il tag è rifiutato
    await ea.BottoneTag(G, "regole", 0).callback(inter)
    assert not ruolo_dato.await_count, "il bottone dell'embed applica il ruolo del tag a chi il tag lo vieta"
    inter.followup.send.assert_awaited()  # a chi preme resta un avviso privato col motivo
