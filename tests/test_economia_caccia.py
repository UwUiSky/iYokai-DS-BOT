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


# ---------------------------------------------------------------- voce 2: azzeramento e uscita
@pytest.fixture
def e(clean_db):
    from core.repositories.economia_repo import EconomiaRepository
    from core.repositories.mercato_repo import MercatoRepository
    from core.repositories.partite_repo import PartiteRepository
    from core.repositories.rischio_repo import RischioRepository

    p = lambda: clean_db  # noqa: E731
    return SimpleNamespace(
        eco=EconomiaRepository(p), ris=RischioRepository(p), par=PartiteRepository(p), mer=MercatoRepository(p),
        lev=LevelingRepository(p), shop=ShopRepository(p), pool=clean_db,
    )


async def _tutto_aperto(e, g, u=1):
    """1000 monete: 400 in banca, 300 nel deposito, 100 in una partita, 100 in un'offerta del mercato."""
    await e.lev.add_coins(g, u, 1000)
    await e.lev.add_coins(g, 99, 5)
    assert await e.ris.deposita(g, u, 400) is not None
    assert await e.ris.blocca(g, u, 300) == "ok"
    assert (await e.par.apri(g, u, "tris", 100, 0)).partita_id
    ann = await e.pool.fetchval(
        "INSERT INTO economia_mercato (guild_id, venditore, item_id, quantita, prezzo, scade_at) "
        "VALUES ($1, 99, 1, 1, 500, now() + interval '1 day') RETURNING id", g)
    await e.pool.execute("INSERT INTO economia_mercato_offerte (annuncio_id, offerente, importo) VALUES ($1, $2, 100)", ann, u)
    return ann


async def _resta(e, g, u=1):
    return {
        "banca": (await e.ris.banca(g, u)).banca,
        "deposito": await e.ris.deposito_di(g, u),
        "partite": await e.pool.fetchval("SELECT count(*) FROM economia_partite_aperte WHERE guild_id = $1 AND user_id = $2", g, u),
        "offerte": await e.pool.fetchval("SELECT count(*) FROM economia_mercato_offerte WHERE offerente = $1", u),
    }


@pytest.mark.asyncio
async def test_azzera_economia_toglie_banca_deposito_partite_e_offerte(e):
    g = 10
    await _tutto_aperto(e, g)
    await e.eco.azzera_economia(g)
    assert await _resta(e, g) == {"banca": 0, "deposito": None, "partite": 0, "offerte": 0}
    assert (await e.lev.get_totals(g, 1)).coins_total == 0
    assert (await e.lev.get_totals(g, 99)).coins_total == 0


@pytest.mark.asyncio
async def test_uscita_toglie_banca_deposito_partite_e_offerte_ma_non_degli_altri(e):
    g = 11
    await _tutto_aperto(e, g)
    await e.lev.add_coins(g, 2, 50)
    assert await e.eco.cancella_saldo(g, 1) == 500  # contanti rimasti (1000 - 400 in banca - 100 della partita)
    assert await _resta(e, g) == {"banca": 0, "deposito": None, "partite": 0, "offerte": 0}
    assert (await e.lev.get_totals(g, 2)).coins_total == 50


@pytest.mark.asyncio
async def test_partita_chiusa_dopo_azzeramento_non_paga(e):
    g = 12
    await e.lev.add_coins(g, 1, 1000)
    a = await e.par.apri(g, 1, "tris", 500, 0)
    await e.eco.azzera_economia(g)
    assert await e.par.chiudi(a.partita_id, g, 1, 1000) is None
    assert (await e.lev.get_totals(g, 1)).coins_total == 0


# ---------------------------------------------------------------- voce 3: evento con tetto non multiplo
@pytest.mark.asyncio
async def test_evento_con_tetto_non_multiplo_da_l_ultimo_resto_e_si_chiude(e):
    g, canale = 20, 555
    assert await e.eco.avvia_evento(g, canale, 300, 1000, 9) is not None
    dati = [await e.eco.premia_messaggio(g, canale, u) for u in (1, 2, 3, 4, 5)]
    assert dati == [300, 300, 300, 100, 0]  # l'ultimo prende il resto
    assert await e.eco.evento_attivo(g) is None
    assert await e.eco.avvia_evento(g, canale, 10, 100, 9) is not None  # si può avviare un altro evento


@pytest.mark.asyncio
async def test_evento_con_tetto_multiplo_si_chiude_all_ultimo(e):
    g, canale = 21, 556
    assert await e.eco.avvia_evento(g, canale, 500, 1000, 9) is not None
    assert [await e.eco.premia_messaggio(g, canale, u) for u in (1, 2, 3)] == [500, 500, 0]
    assert await e.eco.evento_attivo(g) is None


# ---------------------------------------------------------------- voce 4: partite lunghe
@pytest.mark.asyncio
async def test_partita_viva_oltre_15_minuti_non_si_rimborsa_e_paga_a_fine_gioco(e):
    g = 30
    for u in (1, 2):
        await e.lev.add_coins(g, u, 1000)
    a = await e.par.apri(g, 1, "tris", 500, 0)
    b = await e.par.apri(g, 2, "tris", 500, 0)
    await e.pool.execute("UPDATE economia_partite_aperte SET scade_at = now() - interval '1 second'")
    assert await e.par.rimborsa_scadute() == 0  # il gioco è ancora in corso
    assert await e.par.chiudi(a.partita_id, g, 1, 0) == (500, 500)
    assert await e.par.chiudi(b.partita_id, g, 2, 1000) is not None
    assert [(await e.lev.get_totals(g, u)).coins_total for u in (1, 2)] == [500, 1500]  # chi perde perde, chi vince incassa


@pytest.mark.asyncio
async def test_partita_abbandonata_si_rimborsa_dopo_riavvio_o_oltre_il_tetto(e):
    from core.repositories.partite_repo import PartiteRepository

    g = 32
    for u in (1, 2):
        await e.lev.add_coins(g, u, 1000)
    await e.par.apri(g, 1, "tris", 500, 0)
    b = await e.par.apri(g, 2, "blackjack", 500, 0)
    # riavvio: un'altra istanza non conosce nessuna partita viva
    await e.pool.execute("UPDATE economia_partite_aperte SET scade_at = now() - interval '1 second' WHERE user_id = 1")
    assert await PartiteRepository(lambda: e.pool).rimborsa_scadute() == 1
    # una «viva» mai chiusa si rimborsa comunque oltre il tetto di sicurezza
    await e.pool.execute("UPDATE economia_partite_aperte SET scade_at = now() - interval '3 hours' WHERE id = $1", b.partita_id)
    assert await e.par.rimborsa_scadute() == 1
    assert [(await e.lev.get_totals(g, u)).coins_total for u in (1, 2)] == [1000, 1000]


@pytest.mark.asyncio
async def test_gruppo_vivo_non_si_rimborsa_a_meta(e):
    g = 33
    for u in (1, 2):
        await e.lev.add_coins(g, u, 1000)
    esito, _chi = await e.par.apri_gruppo(g, [1, 2], "combattimento", 400, 0)
    assert esito.value == "aperta"
    await e.pool.execute("UPDATE economia_partite_aperte SET scade_at = now() - interval '1 second'")
    assert await e.par.rimborsa_scadute() == 0
    assert await e.par.chiudi_gruppo(g, "combattimento", {1: 800, 2: 0}) == {1: 800, 2: 0}
    assert [(await e.lev.get_totals(g, u)).coins_total for u in (1, 2)] == [1400, 600]
