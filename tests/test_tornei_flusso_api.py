"""
tests/test_tornei_flusso_api.py
===============================
`/api/ac/tornei` per il flusso del torneo con l'AC (D197, voci 3 e 4 di TR1): inizio e riavvio a 5 minuti, uscite, tornei finiti.
"""

from datetime import datetime, timedelta, timezone

from core import iyokai_ac_servizio as S
from core import tornei_flusso_servizio as F
from tests.test_desktop_api import G, ME, _auth, mondo  # noqa: F401 - fixture
from tests.test_iyokai_ac_api import ac  # noqa: F401 - fixture


async def _elenco(m):
    return await (await m.client.get("/api/ac/tornei", headers=_auth(m))).json()


async def test_i_campi_del_flusso_e_l_ora_del_server(ac, monkeypatch):
    monkeypatch.setattr(F, "repo", ac.ac_repo)
    inizio = datetime.now(timezone.utc) + timedelta(hours=2)
    await S.iscrivi(ac.t["id"], G, ME)
    await ac.ac_repo.imposta_orari(ac.t["id"], inizio, inizio + timedelta(hours=3), True)
    dati = await _elenco(ac)
    t = dati["tornei"][0]
    assert t["ac_richiesto"] is True
    assert datetime.fromisoformat(t["riavvio_alle"]) == inizio - timedelta(minutes=5)
    assert datetime.fromisoformat(t["consenso_entro"]) == inizio - timedelta(minutes=10)
    assert t["fine_prevista"] and dati["esclusi"] == [] and dati["chiusi"] == [] and dati["ora_server"]


async def test_senza_l_ac_i_campi_di_riavvio_sono_vuoti(ac):
    await S.iscrivi(ac.t["id"], G, ME)
    t = (await _elenco(ac))["tornei"][0]
    assert t["ac_richiesto"] is False and t["riavvio_alle"] is None and t["consenso_entro"] is None and t["inizio_previsto"] is None


async def test_chi_e_uscito_lo_vede_e_chi_ha_finito_vede_il_torneo_chiuso(ac, monkeypatch):
    monkeypatch.setattr(F, "repo", ac.ac_repo)
    inizio = datetime.now(timezone.utc) + timedelta(hours=2)
    await S.iscrivi(ac.t["id"], G, ME)
    await ac.ac_repo.imposta_orari(ac.t["id"], inizio, None, True)
    assert (await F.giro_consenso(inizio))[0]["esclusi"][0]["user_id"] == ME
    dati = await _elenco(ac)
    assert dati["tornei"] == [] and dati["esclusi"] == [{"torneo": ac.t["id"], "nome": "Coppa", "motivo": "rifiuto_ac", "con_la_squadra": False}]
    # un torneo con l'AC chiuso da poco, a cui si era iscritti
    t2 = await S.crea_torneo(G, 1, "Seconda", "Gioco", "R", "ALFA", inizio=(inizio + timedelta(days=1)).strftime("%Y-%m-%d %H:%M"), anticheat=True)
    await S.imposta_stato(t2["id"], G, "aperto")
    await S.iscrivi(t2["id"], G, ME)
    assert (await _elenco(ac))["chiusi"] == []
    await S.imposta_stato(t2["id"], G, "chiuso")
    chiusi = (await _elenco(ac))["chiusi"]
    assert [c["id"] for c in chiusi] == [t2["id"]] and chiusi[0]["chiuso_il"]
