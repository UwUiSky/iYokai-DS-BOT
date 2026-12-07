"""
tests/test_full_tree_chiusura.py
================================
`close_full_bot` (attrezzi dei test sull'albero completo) ferma anche i giri periodici: un giro rimasto vivo
tra un test e l'altro usava il database del test dopo (#154).
Funzioni coperte: tests/support/full_tree.py
"""

import asyncio

import discord
import pytest
from discord.ext import commands

from core import giro_periodico as gp
from tests.support.full_tree import close_full_bot


@pytest.fixture(autouse=True)
def _registro_pulito(monkeypatch):
    monkeypatch.setattr(gp, "GIRI", {})


async def test_close_full_bot_ferma_i_giri_ancora_vivi():
    @gp.giro_periodico(seconds=0.01, subito=True)
    async def lavoro():
        await asyncio.sleep(0)

    lavoro.start()
    await asyncio.sleep(0.05)
    assert lavoro.is_running()
    bot = commands.Bot(command_prefix="!", intents=discord.Intents.default())

    await close_full_bot(bot)

    assert not lavoro.is_running()
    task = lavoro.get_task()
    assert task is None or task.done()
