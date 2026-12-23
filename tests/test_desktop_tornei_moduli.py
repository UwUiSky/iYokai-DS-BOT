"""
tests/test_desktop_tornei_moduli.py
===================================
TM voci 1 e 2, parte logica (#108, D166): i moduli di iYokai Desktop sono spenti di base e non si ricordano da un avvio all'altro;
ogni accensione vuole il consenso della persona (per il torneo e il modulo anche quello del servizio, `/api/ac/consenso`); si
spengono da soli alla scadenza; spegnere avvisa il servizio; l'anticheat non si accende e non fa niente. Contro il servizio finto.
"""

import ast
from pathlib import Path

import pytest

from desktop.iyokai_desktop import moduli
from desktop.iyokai_desktop.impostazioni import Impostazioni
from desktop.iyokai_desktop.libreria import Programma
from desktop.iyokai_desktop.moduli import ErroreModulo, GestoreModuli
from desktop.iyokai_desktop.servizio import ErroreServizio
from desktop.iyokai_desktop.tornei import Tornei, dichiarazione_valida, epoca, torneo_valido
from tests.support.tornei_finto import AVVERSARIO, IO, ORA, ServizioTorneiFinto, dichiarazione, iso, torneo

PACCHETTO = Path(__file__).resolve().parent.parent / "desktop" / "iyokai_desktop"


class Orologio:
    def __init__(self):
        self.t = ORA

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


def _dentro(amb, durata=3600):
    """Modulo Tornei acceso e torneo 5 scelto con il consenso del servizio."""
    amb.tornei.accendi("tornei", durata)
    amb.tornei.tornei_della_persona()
    t = amb.tornei.scegli_torneo(5)
    amb.tornei.conferma_torneo(t["dichiarazione"]["versione"])


def _chiamate(amb, nome):
    return [c for c in amb.servizio.chiamate if c[0] == nome]


# ------------------------------------------------------------ spenti di base
def test_all_avvio_tutti_i_moduli_sono_spenti(amb):
    assert amb.tornei.moduli.attivi() == []
    assert {m: amb.tornei.moduli.stato(m) for m in moduli.MODULI} == {"tornei": "spento", "registrazione": "spento", "anticheat": "spento"}
    assert amb.servizio.chiamate == []


def test_lo_stato_dei_moduli_non_si_salva_mai(amb):
    amb.tornei.accendi("tornei", 3600)
    assert amb.tornei.moduli.acceso("tornei")
    salvato = (amb.imp.cartella / "impostazioni.json").read_text(encoding="utf-8")
    assert not any(parola in salvato for parola in ("consenso", "acceso", "scadenza"))
    nuovo = Tornei(amb.programma, GestoreModuli(amb.ora), amb.ora)  # un nuovo avvio del programma
    assert nuovo.moduli.attivi() == []


def test_l_impostazione_dei_tornei_ha_solo_tetto_e_ingresso_del_punteggio(amb):
    assert set(amb.imp.tornei()) == {"tetto_gb", "gsi_porta", "gsi_token"}
    amb.imp.imposta_tornei(tetto_gb=50)
    assert amb.imp.tornei()["tetto_gb"] == 50
    for storto in ({"tetto_gb": 7}, {"gsi_porta": 80}, {"gsi_token": "corto"}, {"acceso": True}):
        with pytest.raises(Exception) as e:
            amb.imp.imposta_tornei(**storto)
        assert e.value.codice == "impostazione_tornei_non_valida"


# ------------------------------------------------------------ primo passo: il modulo, in locale
def test_il_modulo_si_accende_in_locale_senza_chiamare_il_servizio(amb):
    amb.tornei.accendi("tornei", 3600)
    assert amb.tornei.moduli.acceso("tornei") and amb.servizio.chiamate == []  # il consenso del servizio viene col torneo


def test_la_durata_e_una_delle_scelte(amb):
    for durata in (0, 59, 12 * 3600, 3601):
        with pytest.raises(ErroreModulo) as e:
            amb.tornei.accendi("tornei", durata)
        assert e.value.codice == "durata_non_valida"
    assert not amb.tornei.moduli.acceso("tornei")


def test_il_modulo_si_spegne_da_solo_alla_scadenza(amb):
    visti = []
    amb.tornei.moduli.osserva(lambda m, motivo: visti.append((m, motivo)))
    amb.tornei.accendi("tornei", 1800)
    assert amb.tornei.moduli.restante("tornei") == 1800 and amb.tornei.moduli.scadenza("tornei") == amb.ora.t + 1800
    amb.ora.t += 1799
    assert amb.tornei.controlla() == [] and amb.tornei.moduli.acceso("tornei")
    amb.ora.t += 1
    assert amb.tornei.moduli.stato("tornei") == "scaduto" and not amb.tornei.moduli.acceso("tornei")  # anche prima del controllo
    assert amb.tornei.controlla() == ["tornei"] and visti == [("tornei", "scaduto")]
    assert amb.tornei.moduli.stato("tornei") == "scaduto"  # la persona lo vede finché non lo riguarda
    amb.tornei.moduli.visto("tornei")
    assert amb.tornei.moduli.stato("tornei") == "spento"


def test_il_gestore_rifiuta_scadenze_strane():
    ora = Orologio()
    g = GestoreModuli(ora)
    for scadenza in (ora.t - 5, ora.t, ora.t + 3600 * 24, True, "domani", None):
        with pytest.raises(ErroreModulo) as e:
            g.accendi("tornei", scadenza, 3600)
        assert e.value.codice == "durata_non_valida"
    assert g.attivi() == []


# ------------------------------------------------------------ secondo passo: il torneo e il consenso del servizio
def test_si_sceglie_il_torneo_e_il_servizio_riceve_la_versione_letta(amb):
    amb.tornei.accendi("tornei", 3600)
    elenco = amb.tornei.tornei_della_persona()
    assert [t["id"] for t in elenco] == [5] and elenco[0]["dichiarazione"]["versione"] == "v7"
    proposto = amb.tornei.scegli_torneo(5)
    assert amb.tornei.torneo is None  # scelto, non ancora «dentro»: servono i documenti accettati
    with pytest.raises(ErroreModulo) as e:
        amb.tornei.conferma_torneo("v1")  # un testo vecchio
    assert e.value.codice == "documenti_non_accettati" and _chiamate(amb, "consenso") == []
    amb.tornei.conferma_torneo(proposto["dichiarazione"]["versione"])
    assert amb.tornei.torneo["id"] == 5
    assert _chiamate(amb, "consenso") == [("consenso", 5, "v7", "tornei", 60, False)]  # i minuti che restano, mai l'invio ai partner
    assert amb.tornei.moduli.restante("tornei") == 3600


def test_il_servizio_che_cambia_i_documenti_blocca_il_consenso(amb):
    amb.tornei.accendi("tornei", 3600)
    amb.tornei.tornei_della_persona()
    amb.tornei.scegli_torneo(5)
    amb.servizio.tornei[0]["dichiarazione"]["versione"] = "v8"  # il servizio ha cambiato i documenti nel frattempo
    with pytest.raises(ErroreServizio) as e:
        amb.tornei.conferma_torneo("v7")
    assert e.value.codice == "ac_informativa_cambiata" and amb.tornei.torneo is None


def test_la_scadenza_piu_vicina_vince(amb):
    amb.tornei.accendi("tornei", 7200)
    amb.tornei.tornei_della_persona()
    amb.tornei.scegli_torneo(5)
    amb.servizio.ac_consenso = lambda *a, **k: {"cosa": [], "scade_il": iso(amb.ora.t + 1800)}  # il servizio dà meno
    amb.tornei.conferma_torneo("v7")
    assert amb.tornei.moduli.restante("tornei") == 1800


def test_un_consenso_con_la_data_storta_non_porta_dentro(amb):
    amb.tornei.accendi("tornei", 3600)
    amb.tornei.tornei_della_persona()
    amb.tornei.scegli_torneo(5)
    for risposta in ({"cosa": []}, {"scade_il": "ieri"}, {"scade_il": 5}, None):
        amb.servizio.ac_consenso = lambda *a, r=risposta, **k: r
        with pytest.raises(ErroreServizio) as e:
            amb.tornei.conferma_torneo("v7")
        assert e.value.codice == "risposta_non_valida"
    assert amb.tornei.torneo is None


def test_con_meno_di_dieci_minuti_si_riaccende_il_modulo(amb):
    amb.tornei.accendi("tornei", 1800)
    amb.tornei.tornei_della_persona()
    amb.tornei.scegli_torneo(5)
    amb.ora.t += 1800 - 599
    with pytest.raises(ErroreModulo) as e:
        amb.tornei.conferma_torneo("v7")
    assert e.value.codice == "durata_non_valida" and _chiamate(amb, "consenso") == []


def test_i_minuti_per_il_servizio_non_passano_otto_ore(amb):
    amb.tornei.accendi("tornei", 8 * 3600)
    amb.tornei.tornei_della_persona()
    amb.tornei.scegli_torneo(5)
    amb.tornei.conferma_torneo("v7")
    assert _chiamate(amb, "consenso")[0][4] == 480


def test_ogni_accensione_chiede_di_nuovo_il_consenso(amb):
    _dentro(amb)
    amb.tornei.spegni("tornei")
    _dentro(amb)
    assert len(_chiamate(amb, "consenso")) == 2


def test_senza_il_modulo_acceso_non_si_parla_col_servizio(amb):
    for chiamata in (lambda: amb.tornei.entra_con_codice("VOLPE-2026"), lambda: amb.tornei.scegli_torneo(5), lambda: amb.tornei.conferma_torneo("v7"), amb.tornei.match_corrente, amb.tornei.classifica):
        with pytest.raises(ErroreModulo):
            chiamata()
    assert amb.servizio.chiamate == []


def test_codice_torneo_e_documenti_del_server(amb):
    amb.tornei.accendi("tornei", 3600)
    for storto in ("a b", "", "x"):
        with pytest.raises(ErroreModulo) as e:
            amb.tornei.entra_con_codice(storto)
        assert e.value.codice == "codice_non_valido"
    with pytest.raises(ErroreServizio) as e:
        amb.tornei.entra_con_codice("ZZZZ-9999")
    assert e.value.codice == "ac_codice_non_valido" and amb.tornei.proposto is None
    t = amb.tornei.entra_con_codice("VOLPE-2026")
    assert t["nome"] == "Coppa Volpe" and [d["tipo"] for d in t["dichiarazione"]["documenti"]] == ["regolamento", "privacy"]
    assert amb.tornei.torneo is None and amb.tornei.proposto is t
    amb.tornei.conferma_torneo("v7")
    assert "fair play" in amb.tornei.regolamento()


def test_spegnere_tornei_dimentica_il_torneo_e_avvisa_il_servizio(amb):
    _dentro(amb)
    amb.tornei.spegni("tornei")
    assert amb.tornei.torneo is None and amb.tornei.match == {} and amb.tornei.proposto is None
    assert amb.tornei.revoca_pendenti() == 1 and amb.servizio.revocati == [(5, "tornei")]
    assert amb.tornei.revoca_pendenti() == 0  # una volta sola


def test_la_revoca_senza_rete_si_riprova(amb):
    _dentro(amb)
    amb.tornei.spegni("tornei")
    amb.servizio.errore_rete = True
    assert amb.tornei.revoca_pendenti() == 0 and amb.servizio.revocati == []
    amb.servizio.errore_rete = False
    assert amb.tornei.revoca_pendenti() == 1 and amb.servizio.revocati == [(5, "tornei")]


def test_alla_scadenza_non_serve_revocare(amb):
    _dentro(amb, 1800)
    amb.ora.t += 1800
    amb.tornei.controlla()
    assert amb.tornei.revoca_pendenti() == 0 and amb.servizio.revocati == []  # il consenso del servizio scade da solo


# ------------------------------------------------------------ registrazione e anticheat
def test_la_registrazione_vuole_tornei_e_un_torneo(amb):
    with pytest.raises(ErroreModulo) as e:
        amb.tornei.accendi("registrazione", 3600)
    assert e.value.codice == "registrazione_senza_tornei"
    with pytest.raises(ErroreModulo) as e:
        amb.tornei.accendi_registrazione("v7", 3600)
    assert e.value.codice == "registrazione_senza_tornei"
    amb.tornei.accendi("tornei", 3600)
    with pytest.raises(ErroreModulo) as e:
        amb.tornei.accendi_registrazione("v7", 3600)
    assert e.value.codice == "nessun_torneo"


def test_la_registrazione_ha_il_suo_consenso_nel_servizio(amb):
    _dentro(amb, 7200)
    amb.tornei.accendi_registrazione("v7", 3600)
    assert ("consenso", 5, "v7", "registrazione", 60, False) in amb.servizio.chiamate
    assert amb.tornei.moduli.restante("registrazione") == 3600
    with pytest.raises(ErroreModulo) as e:
        amb.tornei.accendi_registrazione("v1", 3600)
    assert e.value.codice == "documenti_non_accettati"


def test_la_registrazione_non_dura_piu_del_modulo_tornei(amb):
    _dentro(amb, 3600)
    amb.tornei.accendi_registrazione("v7", 8 * 3600)
    assert amb.tornei.moduli.restante("registrazione") == 3600


def test_spegnere_tornei_spegne_la_registrazione_e_avvisa_per_tutti_e_due(amb):
    _dentro(amb)
    amb.tornei.accendi_registrazione("v7", 3600)
    visti = []
    amb.tornei.moduli.osserva(lambda m, motivo: visti.append((m, motivo)))
    amb.tornei.spegni("tornei")
    assert amb.tornei.moduli.attivi() == [] and ("registrazione", "dipendenza") in visti
    assert amb.tornei.revoca_pendenti() == 2 and sorted(amb.servizio.revocati) == [(5, "registrazione"), (5, "tornei")]


def test_la_scadenza_di_tornei_spegne_anche_la_registrazione(amb):
    _dentro(amb, 1800)
    amb.tornei.accendi_registrazione("v7", 1800)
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
        amb.tornei.accendi("anticheat", 3600)
    assert e.value.codice == "anticheat_in_arrivo"
    with pytest.raises(ErroreModulo):
        amb.tornei.moduli.accendi("anticheat", amb.ora.t + 100, 3600)
    assert amb.servizio.chiamate == [] and amb.tornei.indicatori()["anticheat"] == {"stato": "spento", "restante_s": 0, "scadenza": None, "disponibile": False}


def test_il_file_dei_moduli_non_lancia_processi_ne_installa():
    albero = ast.parse((PACCHETTO / "moduli.py").read_text(encoding="utf-8"))
    importati = {n.names[0].name for n in ast.walk(albero) if isinstance(n, ast.Import)} | {n.module for n in ast.walk(albero) if isinstance(n, ast.ImportFrom)}
    assert not importati & {"subprocess", "os", "ctypes", "winreg", "shutil", "urllib", "socket", "re"}, importati


# ------------------------------------------------------------ match, classifica, indicatori
def test_il_match_attivo_viene_dall_elenco_dei_tornei(amb):
    _dentro(amb)
    assert amb.tornei.match_corrente() == {}
    amb.servizio.tornei[0]["match_attivo"] = 42
    assert amb.tornei.match_corrente() == {"id": 42} and amb.tornei.ultimo_match == 42
    amb.servizio.tornei[0]["match_attivo"] = {"id": 43}  # anche come oggetto
    assert amb.tornei.match_corrente() == {"id": 43}
    amb.servizio.tornei[0]["match_attivo"] = None
    assert amb.tornei.match_corrente() == {} and amb.tornei.ultimo_match == 43  # per confermare un punteggio anche dopo


def test_la_classifica_non_si_chiede_piu_di_ogni_trenta_secondi(amb):
    _dentro(amb)
    amb.tornei._avvia_diretta = lambda: None      # qui si prova il giro a tempo: con la diretta viva la classifica arriva da lì
    primo = amb.tornei.classifica()
    assert primo["righe"][0]["punti"] == 6 and amb.tornei.classifica() is primo
    amb.ora.t += 30
    amb.tornei.classifica()
    assert len(_chiamate(amb, "classifica")) == 2
    amb.tornei.classifica(forza=True)
    assert len(_chiamate(amb, "classifica")) == 3
    amb.servizio.classifica_dati = {"righe": "no"}
    with pytest.raises(ErroreServizio):
        amb.tornei.classifica(forza=True)


def test_i_dati_dal_servizio_si_puliscono():
    assert epoca("2026-01-01T00:00:00+00:00") == epoca("2026-01-01T00:00:00Z") == epoca("2026-01-01T00:00:00")
    with pytest.raises(ErroreServizio):
        epoca("boh")
    d = dichiarazione_valida(dichiarazione(documenti={"regolamento": "x" * 900_000, "vuoto": "  ", "privacy": "ok"}, partner=("A" * 200,), giorni=90))
    assert [x["tipo"] for x in d["documenti"]] == ["regolamento", "privacy"] and len(d["documenti"][0]["testo"]) == 300_000
    assert len(d["partner"][0]) == 60 and d["giorni"] == 90
    for storta in (None, {}, {"versione": "a b"}, dichiarazione(documenti={"EULA!": "x"}), dichiarazione(documenti={"eula": 5})):
        with pytest.raises(ErroreServizio):
            dichiarazione_valida(storta)
    for storto in (None, {**torneo(), "id": "5"}, {**torneo(), "id": True}, {**torneo(), "nome": ""}, {**torneo(), "match_attivo": "x"}, {**torneo(), "dichiarazione": None}):
        with pytest.raises(ErroreServizio):
            torneo_valido(storto)
    assert torneo_valido(torneo(match_attivo=9))["match_attivo"] == 9


def test_gli_indicatori_dicono_sempre_cosa_e_acceso(amb):
    assert amb.tornei.indicatori()["tornei"]["stato"] == "spento" and amb.tornei.indicatori()["registrazione"]["in_corso"] is False
    amb.tornei.accendi("tornei", 1800)
    i = amb.tornei.indicatori()
    assert i["tornei"] == {"stato": "acceso", "restante_s": 1800, "scadenza": amb.ora.t + 1800}
    amb.tornei.spegni_tutto()
    assert amb.tornei.moduli.attivi() == []
