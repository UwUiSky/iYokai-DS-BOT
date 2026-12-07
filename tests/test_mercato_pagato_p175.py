"""
tests/test_mercato_pagato_p175.py
=================================
Un oggetto messo sul mercato porta con sé il prezzo pagato (offerta del negozio): chi lo compra o lo
riprende non lo rivende al prezzo pieno (#175 voce 2, migrazione 1000).
Funzioni coperte: ECO-072, ECO-074
"""
from types import SimpleNamespace

import pytest

from core.repositories.inventario_repo import InventarioRepository
from core.repositories.leveling_repo import LevelingRepository
from core.repositories.mercato_repo import Esito, MercatoRepository
from core.repositories.shop_repo import ShopRepository

G = 100


@pytest.fixture
def r(clean_db):
    return SimpleNamespace(
        m=MercatoRepository(pool_provider=lambda: clean_db), shop=ShopRepository(pool_provider=lambda: clean_db),
        lev=LevelingRepository(pool_provider=lambda: clean_db), inv=InventarioRepository(pool_provider=lambda: clean_db), pool=clean_db,
    )


async def _item_pagato_meta(r):
    """Due pezzi di un oggetto da 1000 (regalabile) comprati a 500 dal venditore (utente 1)."""
    n = await r.shop.add_item(G, "Spada", 1000, None, None)
    item = await r.shop.get_item(n if isinstance(n, int) else n.id, G)
    await r.pool.execute("UPDATE shop_items SET regalabile = TRUE WHERE id = $1", item.id)
    await r.pool.execute(
        "INSERT INTO economia_inventario (guild_id, user_id, item_id, quantita, pagato_min) VALUES ($1, 1, $2, 2, 500)", G, item.id
    )
    return item


async def _pagato(r, utente, item):
    return await r.pool.fetchval(
        "SELECT pagato_min FROM economia_inventario WHERE guild_id = $1 AND user_id = $2 AND item_id = $3", G, utente, item.id
    )


@pytest.mark.asyncio
async def test_il_compratore_dell_annuncio_eredita_il_prezzo_pagato(r):
    item = await _item_pagato_meta(r)
    assert await r.m.pubblica(G, 1, item.id, 1, 900, 3) is Esito.FATTO
    await r.lev.add_coins(G, 2, 5000)
    annuncio = (await r.m.elenco(G))[0].id
    assert await r.m.compra(G, 2, annuncio) is Esito.FATTO
    assert await _pagato(r, 2, item) == 500
    mio = await r.inv.vendi(G, 1, item.id)  # il pezzo rimasto al venditore, stesso prezzo pagato
    suo = await r.inv.vendi(G, 2, item.id)
    assert suo.monete == mio.monete


@pytest.mark.asyncio
async def test_il_ritiro_riporta_il_prezzo_pagato_al_venditore(r):
    item = await _item_pagato_meta(r)
    assert await r.m.pubblica(G, 1, item.id, 2, 900, 3) is Esito.FATTO  # tutti e due i pezzi: la riga sparisce
    assert await _pagato(r, 1, item) is None
    annuncio = (await r.m.elenco(G))[0].id
    assert await r.m.ritira(G, 1, annuncio) is Esito.FATTO
    assert await _pagato(r, 1, item) == 500


@pytest.mark.asyncio
async def test_pezzo_senza_prezzo_noto_resta_senza(r):
    item = await _item_pagato_meta(r)
    await r.pool.execute("UPDATE economia_inventario SET pagato_min = NULL WHERE user_id = 1")
    assert await r.m.pubblica(G, 1, item.id, 1, 900, 3) is Esito.FATTO
    await r.lev.add_coins(G, 2, 5000)
    assert await r.m.compra(G, 2, (await r.m.elenco(G))[0].id) is Esito.FATTO
    assert await _pagato(r, 2, item) is None


@pytest.mark.asyncio
async def test_il_dono_al_fondo_e_il_ritiro_portano_il_prezzo_pagato(r):
    from core.repositories.mercato_repo import FONDO

    item = await _item_pagato_meta(r)
    assert await r.m.dona_oggetto(G, 1, item.id) is Esito.FATTO
    assert await _pagato(r, FONDO, item) == 500  # il pezzo nel fondo ricorda il prezzo
    assert await r.m.dai_dal_fondo(G, 2, item.id)
    assert await _pagato(r, 2, item) == 500  # e lo porta a chi lo riceve
    suo = await r.inv.vendi(G, 2, item.id)
    mio = await r.inv.vendi(G, 1, item.id)
    assert suo.monete == mio.monete
