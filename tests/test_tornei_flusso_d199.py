"""
tests/test_tornei_flusso_d199.py
================================
Giro T-10 che si può riprendere e tornei con l'AC sovrapposti (D199, #179).
Funzioni coperte: SPEC D.17 (#179, D199)
"""

from datetime import timedelta

import pytest

from core import iyokai_ac_servizio as S
from core import tornei_flusso_servizio as F
from core.iyokai_ac_logic import ErroreAC
from tests.test_ac_registrazioni import G, ORG
from tests.test_tornei_flusso_consenso import A, B, INIZIO, _accetta, _torneo
from tests.test_tornei_flusso_consenso import flusso  # noqa: F401 - fixture
from tests.test_ac_spazio import repo  # noqa: F401 - fixture


async def test_un_errore_a_meta_del_giro_lascia_il_torneo_da_riprendere(flusso, monkeypatch):  # noqa: F811
    t = await _torneo(flusso, giocatori=(A, B))
    originale = flusso.escludi

    async def guasto(*a, **k):
        raise RuntimeError("database")

    monkeypatch.setattr(flusso, "escludi", guasto)
    with pytest.raises(RuntimeError):
        await F.giro_consenso(INIZIO)
    assert (await flusso.torneo(t["id"]))["consenso_controllato_il"] is None
    monkeypatch.setattr(flusso, "escludi", originale)
    esiti = await F.giro_consenso(INIZIO)
    assert sorted(e["user_id"] for e in esiti[0]["esclusi"]) == [A, B]
    assert (await flusso.torneo(t["id"]))["consenso_controllato_il"] is not None
    assert await F.giro_consenso(INIZIO) == []


async def test_dopo_t_meno_10_si_entra_solo_con_il_consenso_gia_dato(flusso):  # noqa: F811
    t = await _torneo(flusso, giocatori=(A,))
    await _accetta(flusso, t, A)
    await S.ritira(t["id"], G, A)
    with pytest.raises(ErroreAC) as e:
        await S.iscrivi(t["id"], G, B, INIZIO - timedelta(minutes=9))
    assert e.value.chiave == "ac_iscrizione_senza_consenso"
    assert await S.iscrivi(t["id"], G, A, INIZIO - timedelta(minutes=9)) is True   # A aveva già accettato


async def test_prima_di_t_meno_10_si_entra_liberamente(flusso):  # noqa: F811
    t = await _torneo(flusso, giocatori=())
    assert await S.iscrivi(t["id"], G, B, INIZIO - timedelta(hours=2)) is True


async def test_due_tornei_con_l_ac_sovrapposti_non_si_iscrivono_insieme(flusso):  # noqa: F811
    primo = await _torneo(flusso, giocatori=(A,))
    secondo = await S.crea_torneo(G, ORG, "Altra", "CS2")
    await S.imposta_stato(secondo["id"], G, "aperto")
    await flusso._pool.execute("UPDATE tornei SET ac_richiesto = TRUE, inizio_previsto = $2 WHERE id = $1", secondo["id"], INIZIO + timedelta(hours=3))
    with pytest.raises(ErroreAC) as e:
        await S.iscrivi(secondo["id"], G, A)
    assert e.value.chiave == "ac_torneo_sovrapposto"
    terzo = await S.crea_torneo(G, ORG, "Domani", "CS2")
    await S.imposta_stato(terzo["id"], G, "aperto")
    await flusso._pool.execute("UPDATE tornei SET ac_richiesto = TRUE, inizio_previsto = $2 WHERE id = $1", terzo["id"], INIZIO + timedelta(days=2))
    assert await S.iscrivi(terzo["id"], G, A) is True
    assert primo["id"] != terzo["id"]
