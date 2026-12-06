"""
tests/test_desktop_tornei_moduli.py
===================================
TM voci 1 e 2, parte logica (#108, D166): i moduli di iYokai Desktop sono spenti di base e non si ricordano da un avvio all'altro;
ogni accensione vuole i documenti accettati e un consenso del servizio; si spengono da soli alla scadenza; ogni chiamata porta
l'id del consenso; l'anticheat non si accende e non fa niente. Contro il servizio finto dei tornei.
"""

import ast
from pathlib import Path

import pytest

from desktop.iyokai_desktop import moduli
from desktop.iyokai_desktop.impostazioni import Impostazioni
from desktop.iyokai_desktop.libreria import Programma
from desktop.iyokai_desktop.moduli import ErroreModulo, GestoreModuli
from desktop.iyokai_desktop.servizio import ErroreServizio
from desktop.iyokai_desktop.tornei import Tornei, match_valido
from tests.support.tornei_finto import DOCUMENTI_MODULO, DOCUMENTI_TORNEO, ServizioTorneiFinto

PACCHETTO = Path(__file__).resolve().parent.parent / "desktop" / "iyokai_desktop"


class Orologio:
    def __init__(self):
        self.t = 1_000_000.0

    def __call__(self):
        return self.t


@pytest.fixture
def amb(tmp_path):
    ora = Orologio()
    servizio = ServizioTorneiFinto(ora)
    imp = Impostazioni(tmp_path / "cfg", None)
    imp.imposta_servizio("https://p.example")
    imp.salva_codice("dsk_prova")
    programma = Programma(imp, lambda base, codice: servizio)
    tornei = Tornei(programma, GestoreModuli(ora), ora)
    return type("A", (), {"ora": ora, "servizio": servizio, "imp": imp, "programma": programma, "tornei": tornei, "tmp": tmp_path})()


def _accetta(amb, modulo="tornei", durata=3600):
    docs = amb.tornei.documenti_modulo(modulo)
    amb.tornei.accendi(modulo, docs, [(d["tipo"], d["versione"]) for d in docs], durata)


# ------------------------------------------------------------ spenti di base
def test_all_avvio_tutti_i_moduli_sono_spenti(amb):
    assert amb.tornei.moduli.attivi() == []
    assert {m: amb.tornei.moduli.stato(m) for m in moduli.MODULI} == {"tornei": "spento", "registrazione": "spento", "anticheat": "spento"}
    assert not any(c[0] == "consenso" for c in amb.servizio.chiamate)


def test_lo_stato_dei_moduli_non_si_salva_mai(amb):
    _accetta(amb)
    assert amb.tornei.moduli.acceso("tornei")
    salvato = (amb.imp.cartella / "impostazioni.json").read_text(encoding="utf-8")
    assert not any(parola in salvato for parola in ("consenso", "acceso", "scadenza", "cns_"))
    nuovo = Tornei(amb.programma, GestoreModuli(amb.ora), amb.ora)  # un nuovo avvio del programma
    assert nuovo.moduli.attivi() == [] and nuovo.moduli.consenso_id("tornei") is None


def test_l_impostazione_dei_tornei_ha_solo_tetto_e_ingresso_del_punteggio(amb):
    assert set(amb.imp.tornei()) == {"tetto_gb", "gsi_porta", "gsi_token"}
    amb.imp.imposta_tornei(tetto_gb=50)
    assert amb.imp.tornei()["tetto_gb"] == 50
    for storto in ({"tetto_gb": 7}, {"gsi_porta": 80}, {"gsi_token": "corto"}, {"acceso": True}):
        with pytest.raises(Exception) as e:
            amb.imp.imposta_tornei(**storto)
        assert e.value.codice == "impostazione_tornei_non_valida"


# ------------------------------------------------------------ consenso e accensione
def test_si_accende_solo_con_i_documenti_accettati(amb):
    docs = amb.tornei.documenti_modulo("tornei")
    assert [d["tipo"] for d in docs] == ["eula", "privacy"]
    for accettati in ([], [("eula", "3")], [("eula", "3"), ("privacy", "1")], [("eula", "3"), ("privacy", "2"), ("altro", "1")]):
        with pytest.raises(ErroreModulo) as e:
            amb.tornei.accendi("tornei", docs, accettati, 3600)
        assert e.value.codice == "documenti_non_accettati"
    assert not any(c[0] == "consenso" for c in amb.servizio.chiamate) and not amb.tornei.moduli.acceso("tornei")
    amb.tornei.accendi("tornei", docs, [(d["tipo"], d["versione"]) for d in docs], 3600)
    assert amb.tornei.moduli.acceso("tornei")
    assert ("consenso", "tornei", (("eula", "3"), ("privacy", "2")), 3600, None) in amb.servizio.chiamate  # le versioni vanno al servizio


def test_la_durata_e_una_delle_scelte(amb):
    docs = amb.tornei.documenti_modulo("tornei")
    for durata in (0, 59, 12 * 3600, 3601):
        with pytest.raises(ErroreModulo) as e:
            amb.tornei.accendi("tornei", docs, [(d["tipo"], d["versione"]) for d in docs], durata)
        assert e.value.codice == "durata_non_valida"
    assert not amb.tornei.moduli.acceso("tornei")


def test_ogni_accensione_chiede_di_nuovo_il_consenso(amb):
    _accetta(amb)
    amb.tornei.spegni("tornei")
    _accetta(amb)
    assert [c[0] for c in amb.servizio.chiamate].count("consenso") == 2 and [c[0] for c in amb.servizio.chiamate].count("documenti") == 2


def test_il_modulo_si_spegne_da_solo_alla_scadenza(amb):
    visti = []
    amb.tornei.moduli.osserva(lambda m, motivo: visti.append((m, motivo)))
    _accetta(amb, durata=1800)
    assert amb.tornei.moduli.restante("tornei") == 1800 and amb.tornei.moduli.scadenza("tornei") == amb.ora.t + 1800
    amb.ora.t += 1799
    assert amb.tornei.controlla() == [] and amb.tornei.moduli.acceso("tornei")
    amb.ora.t += 1
    assert amb.tornei.moduli.stato("tornei") == "scaduto" and not amb.tornei.moduli.acceso("tornei")  # anche prima del controllo
    assert amb.tornei.controlla() == ["tornei"] and visti == [("tornei", "scaduto")]
    assert amb.tornei.moduli.stato("tornei") == "scaduto"  # la persona lo vede finché non lo riguarda
    with pytest.raises(ErroreModulo) as e:
        amb.tornei.moduli.intestazione("tornei")
    assert e.value.codice == "modulo_spento"
    amb.tornei.moduli.visto("tornei")
    assert amb.tornei.moduli.stato("tornei") == "spento"


def test_ogni_chiamata_dei_moduli_porta_il_consenso_e_dopo_la_scadenza_non_parte(amb):
    _accetta(amb)
    t = amb.tornei.entra_con_codice("VOLPE-2026")
    amb.tornei.conferma_torneo([(d["tipo"], d["versione"]) for d in t["documenti"]])
    assert amb.tornei.match_corrente()["id"] == "m1" and amb.tornei.classifica()["righe"]
    amb.ora.t += 3600
    amb.tornei.controlla()
    chiamate_prima = len(amb.servizio.chiamate)
    for chiamata in (amb.tornei.match_corrente, amb.tornei.classifica):
        with pytest.raises(ErroreModulo):
            chiamata()
    assert len(amb.servizio.chiamate) == chiamate_prima  # niente è partito verso il servizio


def test_il_servizio_che_da_un_consenso_strano_non_accende(amb):
    docs = amb.tornei.documenti_modulo("tornei")
    accettati = [(d["tipo"], d["versione"]) for d in docs]
    cattivi = [
        {"consenso_id": "corto", "scadenza": amb.ora.t + 3600},
        {"consenso_id": "cns_ok_0000_xx", "scadenza": amb.ora.t - 5},
        {"consenso_id": "cns_ok_0000_xx", "scadenza": amb.ora.t + 3600 * 24},  # molto oltre la durata chiesta
        {"consenso_id": "cns ok\r\n", "scadenza": amb.ora.t + 3600},
        {"consenso_id": "cns_ok_0000_xx", "scadenza": True},
        {"consenso_id": "cns_ok_0000_xx"},
    ]
    for c in cattivi:
        amb.servizio.moduli_consenso = lambda *a, c=c, **k: c
        with pytest.raises(ErroreModulo) as e:
            amb.tornei.accendi("tornei", docs, accettati, 3600)
        assert e.value.codice == "consenso_non_valido"
    assert amb.tornei.moduli.attivi() == []


# ------------------------------------------------------------ registrazione e anticheat
def test_la_registrazione_si_accende_solo_con_tornei_acceso_e_si_spegne_con_lui(amb):
    docs = amb.tornei.documenti_modulo("registrazione")
    with pytest.raises(ErroreModulo) as e:
        amb.tornei.accendi("registrazione", docs, [(d["tipo"], d["versione"]) for d in docs], 3600)
    assert e.value.codice == "registrazione_senza_tornei"
    _accetta(amb, "tornei")
    _accetta(amb, "registrazione")
    visti = []
    amb.tornei.moduli.osserva(lambda m, motivo: visti.append((m, motivo)))
    amb.tornei.spegni("tornei")
    assert amb.tornei.moduli.attivi() == [] and ("registrazione", "dipendenza") in visti


def test_la_scadenza_di_tornei_spegne_anche_la_registrazione(amb):
    _accetta(amb, "tornei", 1800)
    _accetta(amb, "registrazione", 7200)
    amb.ora.t += 1800
    assert sorted(amb.tornei.controlla()) == ["registrazione", "tornei"] and amb.tornei.moduli.attivi() == []


def test_l_anticheat_non_si_accende_non_chiede_niente_e_non_installa_niente(amb, monkeypatch):
    import subprocess

    def vietato(*a, **k):
        raise AssertionError("l'anticheat non deve lanciare processi")

    monkeypatch.setattr(subprocess, "Popen", vietato)
    monkeypatch.setattr(subprocess, "run", vietato)
    assert moduli.ANTICHEAT_DISPONIBILE is False
    with pytest.raises(ErroreModulo) as e:
        amb.tornei.documenti_modulo("anticheat")
    assert e.value.codice == "anticheat_in_arrivo"
    with pytest.raises(ErroreModulo) as e:
        amb.tornei.accendi("anticheat", DOCUMENTI_MODULO, [("eula", "3"), ("privacy", "2")], 3600)
    assert e.value.codice == "anticheat_in_arrivo"
    with pytest.raises(ErroreModulo):
        amb.tornei.moduli.accendi("anticheat", {"consenso_id": "cns_ok_0000_xx", "scadenza": amb.ora.t + 100}, 3600)
    assert amb.servizio.chiamate == [] and amb.tornei.indicatori()["anticheat"] == {"stato": "spento", "restante_s": 0, "scadenza": None, "disponibile": False}


def test_il_file_dei_moduli_non_lancia_processi_ne_installa():
    albero = ast.parse((PACCHETTO / "moduli.py").read_text(encoding="utf-8"))
    importati = {n.names[0].name for n in ast.walk(albero) if isinstance(n, ast.Import)} | {n.module for n in ast.walk(albero) if isinstance(n, ast.ImportFrom)}
    assert not importati & {"subprocess", "os", "ctypes", "winreg", "shutil", "urllib", "socket"}, importati


# ------------------------------------------------------------ codice del torneo, match, classifica
def test_codice_torneo_documenti_del_server_e_consenso_legato_al_torneo(amb):
    _accetta(amb)
    with pytest.raises(ErroreModulo) as e:
        amb.tornei.entra_con_codice("a b")
    assert e.value.codice == "codice_non_valido"
    for codice, errore in (("ZZZZ-9999", "torneo_non_trovato"), ("SCADUTO-1", "codice_scaduto")):
        with pytest.raises(ErroreServizio) as e:
            amb.tornei.entra_con_codice(codice)
        assert e.value.codice == errore
    assert amb.tornei.torneo is None
    t = amb.tornei.entra_con_codice("VOLPE-2026")
    assert t["torneo"]["nome"] == "Coppa Volpe" and t["documenti"] == DOCUMENTI_TORNEO and "Regola uno" in t["regolamento"]
    assert amb.tornei.torneo is None  # trovato, non ancora «dentro»: servono i documenti accettati
    with pytest.raises(ErroreModulo) as e:
        amb.tornei.conferma_torneo([])
    assert e.value.codice == "documenti_non_accettati"
    amb.tornei.conferma_torneo([("regolamento", "7")])
    assert amb.tornei.torneo["torneo"]["id"] == "t1" and ("consenso", "tornei", (("regolamento", "7"),), 3600, "t1") in amb.servizio.chiamate
    assert amb.tornei.moduli.restante("tornei") == 3600  # resta la scadenza scelta


def test_spegnere_tornei_dimentica_il_torneo(amb):
    _accetta(amb)
    amb.tornei.entra_con_codice("VOLPE-2026")
    amb.tornei.conferma_torneo([("regolamento", "7")])
    amb.tornei.spegni("tornei")
    assert amb.tornei.torneo is None and amb.tornei.match == {} and amb.tornei.proposto is None


def test_documenti_con_dati_storti_o_troppo_grandi_si_rifiutano(amb):
    amb.servizio.documenti_modulo = [{"tipo": "EULA!", "versione": "1", "titolo": "x", "testo": "y"}]
    with pytest.raises(ErroreServizio) as e:
        amb.tornei.documenti_modulo("tornei")
    assert e.value.codice == "risposta_non_valida"
    amb.servizio.documenti_modulo = [{"tipo": "eula", "versione": "1", "titolo": "T" * 900, "testo": "x" * 900_000}]
    d = amb.tornei.documenti_modulo("tornei")[0]
    assert len(d["titolo"]) == 200 and len(d["testo"]) == 300_000
    amb.servizio.documenti_modulo = []
    with pytest.raises(ErroreServizio):
        amb.tornei.documenti_modulo("tornei")


def test_il_match_dal_servizio_si_pulisce():
    assert match_valido({"match": None}) == {} and match_valido({}) == {}
    m = match_valido({"match": {"id": "m9", "stato": "in_corso", "avversari": ["A" * 200] * 30, "registrazione": {"attiva": True, "durata_massima_s": 10 ** 9, "finestra_fino": -5}, "punteggio": {"fonte": "boh", "proposto": [3, 1]}}})
    assert len(m["avversari"]) == 20 and len(m["avversari"][0]) == 60
    assert m["registrazione"]["durata_massima_s"] == 4 * 3600 and m["registrazione"]["finestra_fino"] is None
    assert m["punteggio"] == {"fonte": "manuale", "proposto": [3, 1], "da_confermare": False}
    for storto in ({"match": {"id": "../x", "stato": "in_corso"}}, {"match": {"id": "m1", "stato": "boh"}}, [1]):
        with pytest.raises(ErroreServizio):
            match_valido(storto)


def test_classifica_con_etag_tiene_la_copia(amb):
    _accetta(amb)
    amb.tornei.entra_con_codice("VOLPE-2026")
    amb.tornei.conferma_torneo([("regolamento", "7")])
    primo = amb.tornei.classifica()
    assert amb.tornei.classifica() == primo
    assert [c[2] for c in amb.servizio.chiamate if c[0] == "classifica"] == [None, "e1"]


def test_gli_indicatori_dicono_sempre_cosa_e_acceso(amb):
    assert amb.tornei.indicatori()["tornei"]["stato"] == "spento" and amb.tornei.indicatori()["registrazione"]["in_corso"] is False
    _accetta(amb, durata=1800)
    i = amb.tornei.indicatori()
    assert i["tornei"] == {"stato": "acceso", "restante_s": 1800, "scadenza": amb.ora.t + 1800}
    amb.tornei.spegni_tutto()
    assert amb.tornei.moduli.attivi() == []
