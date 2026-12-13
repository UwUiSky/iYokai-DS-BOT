"""
tests/test_livelli_funzione_chiamanti.py
========================================
`imposta_livello` ha chiamanti veri (#151): `/owner premium piano livello` e il ponte del pannello. Il cambio
vale subito: `/premium` e `/vip` nascono senza riavvio e il comando parte con il nuovo livello.
Funzioni coperte: D16, D57, D59
"""

from __future__ import annotations

from unittest.mock import MagicMock

import discord
import pytest
from discord.ext import commands

from cogs.utility.livelli_comandi import LivelliComandiCog
from core import livelli_funzione as lf
from core import panel_bridge
from core.command_sync import SincronizzatoreDifferito
from core.config import config
from core.piani_comandi import esegui_owner

BASE = dict(livello=None, periodo=None, chiave=None, valore=None, utente_id=None, server_id=None, owner_id=1)


@pytest.fixture(autouse=True)
def _pulito(monkeypatch, clean_db):
    from core import database as database_module

    monkeypatch.setattr(database_module.db, "_pool", clean_db)
    lf.azzera_livelli()
    monkeypatch.setitem(lf.FUNZIONI, "finta", ("Funzione finta", ("fun dice",)))
    yield
    lf.azzera_livelli()


class _Sync:
    async def __call__(self):
        return None


async def _cog():
    bot = commands.Bot(command_prefix="!", intents=discord.Intents.default())
    cog = LivelliComandiCog(bot, SincronizzatoreDifferito(_Sync(), attesa=0.01, intervallo_minimo=0))
    await cog.cog_load()
    return bot, cog


async def test_il_comando_owner_cambia_il_livello_e_il_gruppo_nasce_senza_riavvio(clean_db):
    bot, cog = await _cog()
    assert bot.tree.get_command("premium") is None
    testo = await esegui_owner("livello", **{**BASE, "chiave": "finta", "livello": "premium"})
    assert "finta" in testo and "Premium" in testo
    assert lf.livello_di("finta") == lf.PREMIUM
    assert bot.tree.get_command("premium") is not None
    assert (await clean_db.fetchval("SELECT livello FROM livelli_funzione WHERE funzione = 'finta'")) == "premium"
    await esegui_owner("livello", **{**BASE, "chiave": "finta", "livello": "gratuito"})
    assert bot.tree.get_command("premium") is None
    await cog.cog_unload()


async def test_il_comando_parte_con_il_nuovo_livello_subito():
    inter = MagicMock()
    inter.user.id = 999
    inter.command.qualified_name = "fun dice"
    assert await lf.motivo_negato(inter) is None
    await esegui_owner("livello", **{**BASE, "chiave": "finta", "livello": "ultra"})
    assert "Ultra" in await lf.motivo_negato(inter)


async def test_comando_owner_senza_livello_mostra_e_funzione_sconosciuta_si_rifiuta():
    assert "gratuito" in await esegui_owner("livello", **{**BASE, "chiave": "finta"})
    assert "sconosciuta" in await esegui_owner("livello", **{**BASE, "chiave": "non_esiste", "livello": "vip"})
    assert "Serve" in await esegui_owner("livello", **BASE)
    assert lf.livello_di("non_esiste") == lf.GRATUITO


async def test_il_ponte_del_pannello_chiama_imposta_livello_solo_per_l_owner(clean_db):
    with pytest.raises(PermissionError):
        await panel_bridge.applica_livello_funzione("finta", "vip", config.OWNER_ID + 1)
    assert lf.livello_di("finta") == lf.GRATUITO
    assert await panel_bridge.applica_livello_funzione("finta", "vip", config.OWNER_ID) is True
    assert lf.livello_di("finta") == lf.VIP
    assert await panel_bridge.applica_livello_funzione("finta", "vip", config.OWNER_ID) is False
    with pytest.raises(lf.LivelloNonValido):
        await panel_bridge.applica_livello_funzione("finta", "oro", config.OWNER_ID)
