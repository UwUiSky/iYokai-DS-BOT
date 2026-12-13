"""
tests/test_tornei_flusso_orari.py
=================================
Orari previsti del torneo e «torneo con l'AC» (D197, voce 1 di TR1): regole pure, funzione unica di comando e pannello, tetti e errori.
"""

from datetime import datetime, timedelta, timezone

import pytest

from core import iyokai_ac_servizio as S
from core import tornei_flusso_logic as L
from core.iyokai_ac_logic import ErroreAC
from tests.test_ac_registrazioni import G, ORG
from tests.test_ac_spazio import repo  # noqa: F401 - fixture

ORA = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)


def test_orari_si_leggono_si_tolgono_e_restano():
    r = L.risolvi_orari("2026-12-14 18:00", "2026-12-14 22:00", None, None, ORA)
    assert r == {"inizio_previsto": datetime(2026, 12, 14, 18, 0, tzinfo=timezone.utc),
                 "fine_prevista": datetime(2026, 12, 14, 22, 0, tzinfo=timezone.utc), "ac_richiesto": False}
    assert L.risolvi_orari(None, "-", None, r, ORA)["fine_prevista"] is None  # «-» toglie
    assert L.risolvi_orari(None, None, None, r, ORA) == r                     # None lascia


def test_la_fine_viene_dopo_l_inizio():
    for inizio, fine in (("2026-12-14 18:00", "2026-12-14 18:00"), ("2026-12-14 18:00", "2026-12-14 17:00")):
        with pytest.raises(ErroreAC) as e:
            L.risolvi_orari(inizio, fine, None, None, ORA)
        assert e.value.chiave == "ac_orari_incoerenti"


def test_con_l_ac_serve_l_inizio_lontano_almeno_15_minuti():
    with pytest.raises(ErroreAC) as e:
        L.risolvi_orari(None, None, True, None, ORA)
    assert e.value.chiave == "ac_orario_inizio_mancante"
    with pytest.raises(ErroreAC) as e:
        L.risolvi_orari("2026-12-13 12:10", None, True, None, ORA)
    assert e.value.chiave == "ac_orario_troppo_vicino"
    assert L.risolvi_orari("2026-12-13 12:15", None, True, None, ORA)["ac_richiesto"] is True
    with pytest.raises(ErroreAC):
        L.risolvi_orari("2026-12-14 18:00", None, "si", None, ORA)  # non è un booleano


def test_tolti_l_inizio_con_l_ac_acceso_non_si_puo():
    attuali = {"inizio_previsto": ORA + timedelta(hours=3), "fine_prevista": None, "ac_richiesto": True}
    with pytest.raises(ErroreAC) as e:
        L.risolvi_orari("-", None, None, attuali, ORA)
    assert e.value.chiave == "ac_orario_inizio_mancante"


def test_finestre_dei_10_e_dei_5_minuti():
    inizio = datetime(2026, 12, 14, 18, 0, tzinfo=timezone.utc)
    assert L.scadenza_consenso(inizio) == inizio - timedelta(minutes=10)
    assert L.momento_riavvio(inizio) == inizio - timedelta(minutes=5)


async def test_crea_e_imposta_orari_con_la_stessa_funzione(repo):
    ora = datetime.now(timezone.utc)
    inizio = (ora + timedelta(days=1)).strftime("%Y-%m-%d %H:%M")
    t = await S.crea_torneo(G, ORG, "Coppa", "CS2", inizio=inizio, anticheat=True)
    assert t["ac_richiesto"] is True and t["inizio_previsto"] is not None and t["fine_prevista"] is None
    with pytest.raises(ErroreAC):  # senza l'inizio l'AC non si accende e il torneo non nasce
        await S.crea_torneo(G, ORG, "Senza orario", "CS2", anticheat=True)
    assert len(await repo.tornei_server(G)) == 1
    fine = (ora + timedelta(days=1, hours=3)).strftime("%Y-%m-%d %H:%M")
    r = await S.imposta_orari(t["id"], G, fine=fine)
    assert r["fine_prevista"] is not None and r["ac_richiesto"] is True
    r = await S.imposta_orari(t["id"], G, anticheat=False)
    assert r["ac_richiesto"] is False
    with pytest.raises(ErroreAC) as e:  # un altro server non tocca il torneo
        await S.imposta_orari(t["id"], G + 1, fine="-")
    assert e.value.chiave == "ac_torneo_sconosciuto"


async def test_dopo_il_giro_del_consenso_inizio_e_ac_non_cambiano(repo):
    ora = datetime.now(timezone.utc)
    t = await S.crea_torneo(G, ORG, "Coppa", "CS2", inizio=(ora + timedelta(days=1)).strftime("%Y-%m-%d %H:%M"), anticheat=True)
    await repo._pool.execute("UPDATE tornei SET consenso_controllato_il = now() WHERE id = $1", t["id"])
    for kw in ({"inizio": (ora + timedelta(days=2)).strftime("%Y-%m-%d %H:%M")}, {"anticheat": False}):
        with pytest.raises(ErroreAC) as e:
            await S.imposta_orari(t["id"], G, **kw)
        assert e.value.chiave == "ac_flusso_gia_partito"
    assert (await S.imposta_orari(t["id"], G, fine=(ora + timedelta(days=3)).strftime("%Y-%m-%d %H:%M")))["fine_prevista"] is not None
