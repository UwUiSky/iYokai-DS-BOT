"""
tests/test_ac_avvisi.py
=======================
Avvisi del rischio di iYokai AC (D164, D190 §8): un rapporto sopra la soglia crea un avviso nello storico del giocatore con i
segnali leggibili, uno solo per salto di livello; «alto» avvisa anche l'owner, che decide; MAI un ban automatico e il punteggio
non esce mai verso il giocatore.
"""

import re
from pathlib import Path

import pytest

from core import ac_rischio_logic as K
from core import avvisi_giocatore
from core import iyokai_ac_api as api_ac
from core import iyokai_ac_servizio as S
from tests.support.ac_firma_finta import firmato
from tests.test_desktop_api import ME
from tests.test_ac_rapporto import _abi2
from tests.test_ac_rischio import _pulito
from tests.test_iyokai_ac_api import G, _consenso, _match_in_corso, _post, ac, mondo  # noqa: F401


def test_da_avvisare_solo_quando_il_livello_sale():
    assert not K.da_avvisare("ok", None) and not K.da_avvisare("ok", "avviso")
    assert K.da_avvisare("avviso", None) and K.da_avvisare("avviso", "ok")
    assert not K.da_avvisare("avviso", "avviso") and not K.da_avvisare("avviso", "alto")
    assert K.da_avvisare("alto", "avviso") and not K.da_avvisare("alto", "alto")


def test_i_segnali_leggibili_hanno_un_tetto():
    s = [{"nome": f"segnale_{i}", "peso": 9} for i in range(10)]
    testo = K.segnali_leggibili(s, 3)
    assert testo == "segnale 0 (9), segnale 1 (9), segnale 2 (9), +7"
    assert K.segnali_leggibili([]) == ""


def test_nessun_modulo_ac_del_server_banna():
    radice = Path(__file__).resolve().parents[1] / "core"
    for nome in ("ac_rischio_logic.py", "ac_rapporto_logic.py", "iyokai_ac_servizio.py", "iyokai_ac_api.py"):
        sorgente = (radice / nome).read_text(encoding="utf-8")
        assert not re.search(r"\.ban\(|propagate_ban|applica_ban|ban_rete\.conferma|timeout\(", sorgente), nome


@pytest.fixture
def storico(monkeypatch):
    scritte = []

    async def registra(guild_id, user_id, fonte, dettaglio, *, bot_id, lingua="it"):
        scritte.append((guild_id, user_id, fonte, dettaglio))
        return len(scritte)

    monkeypatch.setattr(avvisi_giocatore, "registra", registra)
    return scritte


async def _pronto_ac(ac):  # noqa: F811
    await _consenso(ac)
    m = await _match_in_corso(ac)
    await S.inizia_match(m["id"], G)
    return m


async def test_un_rapporto_pulito_non_avvisa_nessuno(ac, storico):  # noqa: F811
    m = await _pronto_ac(ac)
    r = await _post(ac, "/api/ac/rapporto", await firmato(m["id"], _pulito(), utente=ME))
    assert r.status == 200 and storico == [] and ac.avvisi == []


async def test_il_livello_avviso_scrive_nello_storico_e_non_disturba_l_owner(ac, storico):  # noqa: F811
    m = await _pronto_ac(ac)
    rapp = _pulito()
    rapp["segnali"] = ["tentativi_sul_processo_ac", "test_signing_attivo"]  # 60: da controllare
    r = await _post(ac, "/api/ac/rapporto", await firmato(m["id"], rapp, utente=ME))
    corpo = await r.json()
    assert r.status == 200 and "rischio" not in corpo and "punteggio" not in str(corpo)  # il giocatore non vede il punteggio
    assert len(storico) == 1 and storico[0][2] == avvisi_giocatore.FONTE_AC and storico[0][0] == G
    assert "60/100" in storico[0][3] and "tentativi sul processo ac" in storico[0][3] and "nessuna sanzione automatica" in storico[0][3]
    assert ac.avvisi == []
    r = await _post(ac, "/api/ac/rapporto", await firmato(m["id"], rapp, utente=ME))  # lo stesso livello: niente avviso doppio
    assert r.status == 200 and len(storico) == 1


async def test_il_livello_alto_avvisa_anche_l_owner_senza_nessun_ban(ac, storico):  # noqa: F811
    m = await _pronto_ac(ac)
    rapp = _pulito()
    rapp["segnali"] = ["sonda_scrittura_accettata", "dispositivo_dma_noto"]  # 100
    await _post(ac, "/api/ac/rapporto", await firmato(m["id"], rapp, utente=ME))
    assert len(storico) == 1 and len(ac.avvisi) == 1
    assert "100/100" in ac.avvisi[0] and "Nessun ban automatico" in ac.avvisi[0] and "/owner system ban-rete" in ac.avvisi[0]
    await _post(ac, "/api/ac/rapporto", await firmato(m["id"], rapp, utente=ME))
    assert len(storico) == 1 and len(ac.avvisi) == 1  # già «alto»: una volta sola


async def test_la_salita_da_avviso_ad_alto_avvisa_di_nuovo(ac, storico):  # noqa: F811
    m = await _pronto_ac(ac)
    rapp = _pulito()
    rapp["segnali"] = ["tentativi_sul_processo_ac", "test_signing_attivo"]
    await _post(ac, "/api/ac/rapporto", await firmato(m["id"], rapp, utente=ME))
    rapp["segnali"] += ["dispositivo_dma_noto"]
    await _post(ac, "/api/ac/rapporto", await firmato(m["id"], rapp, utente=ME))
    assert len(storico) == 2 and len(ac.avvisi) == 1


async def test_un_errore_nello_storico_non_ferma_la_risposta(ac, monkeypatch):  # noqa: F811
    async def rotto(*a, **k):
        raise RuntimeError("database giù")

    monkeypatch.setattr(avvisi_giocatore, "registra", rotto)
    m = await _pronto_ac(ac)
    rapp = _pulito()
    rapp["segnali"] = ["dispositivo_dma_noto", "sonda_scrittura_accettata"]
    r = await _post(ac, "/api/ac/rapporto", await firmato(m["id"], rapp, utente=ME))
    assert r.status == 200 and len(ac.avvisi) == 1
