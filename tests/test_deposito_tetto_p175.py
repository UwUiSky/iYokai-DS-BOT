"""
tests/test_deposito_tetto_p175.py
=================================
Il deposito vincolato rispetta il tetto al saldo del server (D170, #175 voce 8).
Funzioni coperte: ECO-005, ECO-003
"""
from types import SimpleNamespace

import pytest

from core.repositories.leveling_repo import LevelingRepository
from core.repositories.leveling_settings_repo import LevelingSettingsRepository
from core.repositories.rischio_repo import RischioRepository

G = 100


@pytest.fixture
def r(clean_db):
    return SimpleNamespace(
        rk=RischioRepository(pool_provider=lambda: clean_db),
        lev=LevelingRepository(pool_provider=lambda: clean_db),
        imp=LevelingSettingsRepository(pool_provider=lambda: clean_db),
        pool=clean_db,
    )


async def _banca(r, soldi):
    await r.lev.add_coins(G, 1, soldi)
    await r.rk.deposita(G, 1, soldi)


async def _scaduto(r):
    await r.pool.execute("UPDATE economia_depositi SET scade_at = now() - interval '1 second'")


@pytest.mark.asyncio
async def test_importo_sopra_il_tetto_e_rifiutato_senza_scrivere(r):
    await _banca(r, 5000)
    await r.imp.set_options(G, tetto_saldo=1000)
    assert await r.rk.blocca(G, 1, 1001) == "troppo"
    assert (await r.rk.banca(G, 1)).banca == 5000 and await r.rk.deposito_di(G, 1) is None
    assert await r.rk.blocca(G, 1, 1000) == "ok"


@pytest.mark.asyncio
async def test_interesse_si_ferma_al_tetto_di_banca_e_deposito(r):
    await _banca(r, 950)
    await r.imp.set_options(G, tetto_saldo=1000)
    assert await r.rk.blocca(G, 1, 900) == "ok"  # banca 50, deposito 900: tetto 1000
    await _scaduto(r)
    assert await r.rk.sblocca(G, 1) == ("ok", 950)  # l'interesse pieno sarebbe 90: ne entrano 50
    assert (await r.rk.banca(G, 1)).banca == 50 + 950


@pytest.mark.asyncio
async def test_sopra_il_tetto_si_riprende_l_importo_senza_interesse(r):
    await _banca(r, 900)
    assert await r.rk.blocca(G, 1, 900) == "ok"
    await r.imp.set_options(G, tetto_saldo=500)  # tetto abbassato dopo
    await _scaduto(r)
    assert await r.rk.sblocca(G, 1) == ("ok", 900)  # mai meno dell'importo versato


@pytest.mark.asyncio
async def test_senza_tetto_l_interesse_resta_del_dieci_per_cento(r):
    await _banca(r, 1000)
    assert await r.rk.blocca(G, 1, 1000) == "ok"
    await _scaduto(r)
    assert await r.rk.sblocca(G, 1) == ("ok", 1100)
