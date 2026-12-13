"""
tests/test_desktop_tornei_ac.py
===============================
iYokai AC nel Desktop (#179, D164, D188): il modulo anticheat si accende solo con il driver firmato (`ANTICHEAT_DISPONIBILE`), con il
consenso del servizio per il torneo; il pulsante, l'avviso «Riavvia ora» / tra 5 minuti e l'invio del rapporto firmato passano da
`ClientAc`; il nonce lo dà il bot e il testo del servizio parte tale e quale. Contro un servizio e una pipe finti.
"""

import pytest

from desktop.iyokai_desktop import ac_avvio as A
from desktop.iyokai_desktop import moduli
from desktop.iyokai_desktop.moduli import ErroreModulo, GestoreModuli
from desktop.iyokai_desktop.tornei import INTERVALLO_RAPPORTO_S, Tornei
from tests.support.tornei_finto import torneo
from tests.test_desktop_ac_avvio import PipeFinta, _rapporto_testo
from tests.test_desktop_tornei_moduli import amb  # noqa: F401


def _risposta_rapporto(richiesta: bytes) -> bytes:
    return _rapporto_testo(nonce=richiesta.split()[1].decode())


COPERTURA_NUOVA = {"avvio": "ok", "copertura": {"torneo_aperto": True, "partito_con_windows": False, "riavvio_necessario": True, "rinvii": 0}}
COPERTURA_PRONTA = {"avvio": "ok", "copertura": {"torneo_aperto": True, "partito_con_windows": True, "riavvio_necessario": False, "rinvii": 0}}


@pytest.fixture
def con_ac(amb, monkeypatch):  # noqa: F811
    """Driver firmato (finto), un Tornei con una pipe finta su «Windows», torneo 5 con un match attivo."""
    monkeypatch.setattr(moduli, "ANTICHEAT_DISPONIBILE", True)
    pipe = PipeFinta()
    client = A.ClientAc(pipe=pipe, piattaforma="win32", ora=amb.ora)
    amb.servizio.tornei = [torneo(match_attivo=9)]
    t = Tornei(amb.programma, GestoreModuli(amb.ora), amb.ora, client_ac=client)
    t.accendi("tornei", 3600)
    t.tornei_della_persona()
    prop = t.scegli_torneo(5)
    t.conferma_torneo(prop["dichiarazione"]["versione"])
    return type("C", (), {"t": t, "pipe": pipe, "amb": amb, "versione": prop["dichiarazione"]["versione"]})()


def _acceso(c):
    c.t.accendi_anticheat(c.versione, 3600)
    c.t.match_corrente()


def test_senza_driver_firmato_l_anticheat_resta_in_arrivo(amb):  # noqa: F811
    assert moduli.ANTICHEAT_DISPONIBILE is False
    for chiamata in (lambda: amb.tornei.accendi_anticheat("v", 3600), lambda: amb.tornei.ac_avvia(), lambda: amb.tornei.ac_riavvio("ora"),
                     lambda: amb.tornei.ac_rapporto_ora()):
        with pytest.raises(ErroreModulo) as e:
            chiamata()
        assert e.value.codice == "anticheat_in_arrivo"
    assert amb.tornei.ac_stato() == {"pulsante": "non_disponibile", "avviso": None, "rapporto": None} and amb.servizio.chiamate == []


def test_accendi_anticheat_chiede_il_consenso_del_servizio_per_il_torneo(con_ac):
    with pytest.raises(ErroreModulo) as e:
        con_ac.t.accendi("anticheat", 3600)  # per l'anticheat serve il torneo e il consenso: non basta il modulo
    assert e.value.codice == "anticheat_senza_tornei"
    with pytest.raises(ErroreModulo) as e:
        con_ac.t.accendi_anticheat("versione-vecchia", 3600)
    assert e.value.codice == "documenti_non_accettati"
    with pytest.raises(ErroreModulo) as e:
        con_ac.t.accendi_anticheat(con_ac.versione, 7)
    assert e.value.codice == "durata_non_valida"
    _acceso(con_ac)
    assert con_ac.t.moduli.acceso("anticheat") and con_ac.amb.servizio.consensi[-1]["modulo"] == "anticheat"
    assert con_ac.t.indicatori()["anticheat"]["disponibile"] is True


def test_senza_il_modulo_tornei_l_anticheat_non_si_accende_e_si_spegne_con_lui(con_ac):
    _acceso(con_ac)
    con_ac.t.spegni("tornei")
    assert not con_ac.t.moduli.acceso("anticheat")
    with pytest.raises(ErroreModulo) as e:
        con_ac.t.moduli.accendi("anticheat", con_ac.amb.ora() + 100, 3600)
    assert e.value.codice == "anticheat_senza_tornei"
    assert (5, "anticheat") in con_ac.t._da_revocare  # il consenso dato al servizio si revoca


def test_il_pulsante_e_l_avviso_del_riavvio_seguono_il_client(con_ac):
    con_ac.pipe.risposte += [COPERTURA_NUOVA, {"riavvio": "ok", "copertura": COPERTURA_NUOVA["copertura"]}]
    assert con_ac.t.ac_stato()["pulsante"] == "non_disponibile"  # il modulo non è ancora acceso
    _acceso(con_ac)
    assert con_ac.t.ac_stato()["pulsante"] == "avvia"
    stato = con_ac.t.ac_avvia()
    assert stato["pulsante"] == "riavvio_necessario" and stato["avviso"] == {"azioni": ["ora", "tra_5_minuti"], "scade_tra_s": None}
    stato = con_ac.t.ac_riavvio("tra_5_minuti")
    assert stato["avviso"]["azioni"] == ["ora", "tra_5_minuti", "rimanda"] and stato["avviso"]["scade_tra_s"] == A.ATTESA_RIAVVIO_S
    assert con_ac.pipe.richieste == [b"AVVIO apri", b"RIAVVIO attesa"]
    with pytest.raises(ErroreModulo) as e:
        con_ac.t.ac_riavvio("subito")
    assert e.value.codice == "richiesta_non_valida"


def test_dopo_il_riavvio_il_controllo_e_pronto(con_ac):
    con_ac.pipe.risposte += [COPERTURA_PRONTA]
    _acceso(con_ac)
    assert con_ac.t.ac_avvia()["pulsante"] == "pronto" and con_ac.t.ac_stato()["avviso"] is None


def test_il_rapporto_usa_il_nonce_del_bot_e_parte_tale_e_quale(con_ac):
    con_ac.pipe.risposte += [_risposta_rapporto]
    _acceso(con_ac)
    esito = con_ac.t.ac_rapporto_ora()
    assert esito["abi"] == 2 and con_ac.pipe.richieste == [b"RAPPORTO " + b"ab" * 32]  # il nonce del bot, non uno scelto dal programma
    chiamate = con_ac.amb.servizio.chiamate
    assert ("nonce",) in chiamate
    inviato = [c for c in chiamate if c[0] == "rapporto"][0]
    assert inviato[1] == 9 and inviato[2].endswith("FORNITORE tpm\n") and inviato[2].count("\n") == 4
    assert con_ac.t.ac_stato()["rapporto"] == esito


def test_un_rapporto_non_firmato_si_vede_ma_non_ferma_niente(con_ac):
    con_ac.amb.servizio.esito_rapporto = {"esito": "non_firmato", "motivo": "nonce"}
    con_ac.pipe.risposte += [_risposta_rapporto]
    _acceso(con_ac)
    assert con_ac.t.ac_rapporto_ora()["esito"] == "non_firmato" and con_ac.t.ac_stato()["rapporto"]["motivo"] == "nonce"


def test_senza_match_attivo_non_c_e_niente_da_mandare(con_ac):
    con_ac.t.accendi_anticheat(con_ac.versione, 3600)
    with pytest.raises(ErroreModulo) as e:
        con_ac.t.ac_rapporto_ora()
    assert e.value.codice == "nessun_match" and con_ac.pipe.richieste == []


def test_il_giro_manda_il_rapporto_a_inizio_match_e_poi_ogni_cinque_minuti(con_ac):
    con_ac.pipe.risposte += [_risposta_rapporto, _risposta_rapporto, _risposta_rapporto]
    _acceso(con_ac)
    n = lambda: len([c for c in con_ac.amb.servizio.chiamate if c[0] == "rapporto"])  # noqa: E731
    con_ac.t.tick()
    assert n() == 1
    con_ac.t.tick()
    assert n() == 1  # troppo presto
    con_ac.amb.ora.t += INTERVALLO_RAPPORTO_S + 1
    con_ac.t.tick()
    assert n() == 2


def test_se_il_rapporto_fallisce_il_giro_non_riprova_a_ogni_tick(con_ac):
    _acceso(con_ac)  # nessuna risposta in pipe: il servizio AC «non risponde»
    con_ac.pipe.risposte += [OSError("pipe")]
    with pytest.raises(A.ErroreAc):
        con_ac.t.tick()
    richieste = len(con_ac.pipe.richieste)
    con_ac.t.tick()
    assert len(con_ac.pipe.richieste) == richieste  # aspetta i 5 minuti


def test_spegnendo_l_anticheat_lo_stato_si_azzera(con_ac):
    con_ac.pipe.risposte += [_risposta_rapporto]
    _acceso(con_ac)
    con_ac.t.ac_rapporto_ora()
    con_ac.t.spegni("anticheat")
    assert con_ac.t.ac_stato() == {"pulsante": "non_disponibile", "avviso": None, "rapporto": None}
    assert con_ac.t.esito_rapporto is None
