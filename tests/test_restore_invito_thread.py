"""
tests/test_restore_invito_thread.py
===================================
L'invito classico del ripristino non si rompe se il comando parte da un thread (#173 voce 5).
"""
from types import SimpleNamespace
from unittest.mock import MagicMock

import discord
import pytest

from cogs.utility.restore import RestoreCog


class _Invito:
    url = "https://discord.gg/finto"


class _Testuale:
    def __init__(self, id_=10):
        self.id = id_
        self.chiamate = 0

    async def create_invite(self, **kw):
        self.chiamate += 1
        return _Invito()


def _thread(genitore):
    th = MagicMock(spec=discord.Thread)  # un Thread vero non ha create_invite
    th.parent = genitore
    return th


def _interazione(canale, canali_server=()):
    guild = SimpleNamespace(id=200, text_channels=list(canali_server), me=None)
    return SimpleNamespace(guild=guild, channel=canale)


@pytest.mark.asyncio
async def test_da_un_thread_si_usa_il_canale_padre():
    padre = _Testuale()
    url = await RestoreCog(bot=None)._crea_invito_classico(_interazione(_thread(padre)))
    assert url == _Invito.url and padre.chiamate == 1


@pytest.mark.asyncio
async def test_thread_senza_padre_usa_un_canale_testuale_del_server():
    altro = _Testuale(11)
    url = await RestoreCog(bot=None)._crea_invito_classico(_interazione(_thread(None), [altro]))
    assert url == _Invito.url and altro.chiamate == 1


@pytest.mark.asyncio
async def test_nessun_canale_adatto_restituisce_vuoto_senza_eccezioni():
    assert await RestoreCog(bot=None)._crea_invito_classico(_interazione(_thread(None), [])) == ""
