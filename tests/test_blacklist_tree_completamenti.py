"""
tests/test_blacklist_tree_completamenti.py
==========================================
Il livello di abbonamento (D57) nega all'esecuzione del comando, non ai completamenti: chi non ha il livello vede
le scelte e riceve il rifiuto solo quando lancia il comando (#151).
Funzioni coperte: D57, D16
"""

from __future__ import annotations

import discord
import pytest
from discord.ext import commands

import core.blacklist_tree as albero
from core.blacklist_tree import BlacklistAwareCommandTree
from tests.test_blacklist_tree import _FakeInteraction, _collega


async def _tree(monkeypatch, clean_db, negato):
    _collega(monkeypatch, clean_db)

    async def livello(interaction):
        livello.chiamate += 1
        return negato

    livello.chiamate = 0
    monkeypatch.setattr(albero, "motivo_negato_livello", livello)
    bot = commands.Bot(command_prefix="!", intents=discord.Intents.default(), tree_cls=BlacklistAwareCommandTree)
    return bot.tree, livello


async def test_il_completamento_non_chiede_il_livello(monkeypatch, clean_db):
    tree, livello = await _tree(monkeypatch, clean_db, "Serve Premium")
    inter = _FakeInteraction(user_id=1, guild_id=100)
    inter.type = discord.InteractionType.autocomplete
    assert await tree.interaction_check(inter) is True
    assert livello.chiamate == 0
    assert inter.response.sent_messages == []


async def test_l_esecuzione_senza_livello_resta_negata(monkeypatch, clean_db):
    tree, livello = await _tree(monkeypatch, clean_db, "Serve Premium")
    inter = _FakeInteraction(user_id=1, guild_id=100)
    inter.type = discord.InteractionType.application_command
    assert await tree.interaction_check(inter) is False
    assert inter.response.sent_messages == ["Serve Premium"]
    assert livello.chiamate == 1
