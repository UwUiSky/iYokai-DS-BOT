"""
tests/test_economia_caccia.py
=============================
Correzioni della caccia a economia, livelli e giochi (#174, scheda EC1).
Funzioni coperte: ECO-072, ECO-075, ECO-082
"""

from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from core.leveling_logic import tasso_del_giorno
from core.repositories.inventario_repo import InventarioRepository
from core.repositories.leveling_repo import LevelingRepository
from core.repositories.negozio_repo import NegozioRepository
from core.repositories.shop_repo import EsitoAcquisto, ShopRepository


@pytest.fixture
def r(clean_db):
    p = lambda: clean_db  # noqa: E731
    return SimpleNamespace(
        shop=ShopRepository(p), neg=NegozioRepository(p), lev=LevelingRepository(p), inv=InventarioRepository(p), pool=clean_db,
    )


def _server_con_tasso_alto():
    oggi = datetime.now(timezone.utc).date()
    for g in range(1000, 100000):
        if tasso_del_giorno(g, oggi) >= 58:
            return g, tasso_del_giorno(g, oggi)
    raise AssertionError


async def _oggetto(r, g, prezzo=1000):
    n = await r.shop.add_item(g, "Gemma", prezzo)
    return await r.shop.get_item(n if isinstance(n, int) else n.id, g)


@pytest.mark.asyncio
async def test_rivendita_dopo_offerta_non_crea_monete(r):
    g, tasso = _server_con_tasso_alto()
    item = await _oggetto(r, g)
    assert await r.neg.crea_offerta(g, item.id, 50, 60, None, 9)
    await r.lev.add_coins(g, 1, 500)
    prezzo, _s = await r.neg.prezzo_oggi(g, item)
    a = await r.shop.buy_item(g, 1, item, prezzo_atteso=prezzo)
    assert a.esito is EsitoAcquisto.RIUSCITO
    v = await r.inv.vendi(g, 1, item.id)
    assert v.monete == 500 * tasso // 100  # sul prezzo pagato, non su quello pieno
    assert (await r.lev.get_totals(g, 1)).coins_total < 500


@pytest.mark.asyncio
async def test_rivendita_senza_offerta_resta_sul_prezzo_pieno(r):
    g, tasso = _server_con_tasso_alto()
    item = await _oggetto(r, g)
    await r.lev.add_coins(g, 1, 1000)
    a = await r.shop.buy_item(g, 1, item, prezzo_atteso=1000)
    assert a.esito is EsitoAcquisto.RIUSCITO
    assert (await r.inv.vendi(g, 1, item.id)).monete == 1000 * tasso // 100


@pytest.mark.asyncio
async def test_pezzo_senza_prezzo_pagato_vale_il_minimo_tra_oggi_e_pieno(r):
    g, tasso = _server_con_tasso_alto()
    item = await _oggetto(r, g)
    assert await r.neg.crea_offerta(g, item.id, 50, 60, None, 9)
    # pezzo già presente prima della correzione: nessun prezzo pagato
    await r.pool.execute(
        "INSERT INTO economia_inventario (guild_id, user_id, item_id, quantita) VALUES ($1, 1, $2, 1)", g, item.id
    )
    assert (await r.inv.vendi(g, 1, item.id)).monete == 500 * tasso // 100


@pytest.mark.asyncio
async def test_regalo_porta_con_se_il_prezzo_pagato(r):
    g, tasso = _server_con_tasso_alto()
    item = await _oggetto(r, g)
    assert await r.neg.crea_offerta(g, item.id, 50, 60, None, 9)
    await r.lev.add_coins(g, 1, 500)
    prezzo, _s = await r.neg.prezzo_oggi(g, item)
    await r.shop.buy_item(g, 1, item, prezzo_atteso=prezzo)
    await r.inv.regala(g, 1, 2, item.id)
    assert (await r.inv.vendi(g, 2, item.id)).monete == 500 * tasso // 100
