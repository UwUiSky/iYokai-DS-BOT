"""
tests/test_desktop_ac_avvio_d197.py
===================================
Comandi nuovi della pipe del Desktop (D197): RIAVVIO forzato a T-5 con un solo rinvio, SESSIONE (chiave del torneo firmata col
segreto della build), OVERLAY (inventario fatto dal Desktop, struttura fissa dell'aiutante), PULIZIA (rapporto finale firmato).
Funzioni coperte: SPEC D.19 (#179, D197)
"""

import shutil
import subprocess

import pytest

from desktop.iyokai_desktop import ac_avvio as A
from desktop.iyokai_desktop import ac_overlay as O
from tests.test_desktop_ac_avvio import COPERTURA, NONCE, _client, _rapporto_testo

NECESSARIO = {**COPERTURA, "riavvio_necessario": True, "partito_con_windows": False}
SHA = "1f" * 32


# ------------------------------------------------------------------ riavvio forzato
def test_riavvio_forzato_poi_un_solo_rinvio_con_i_secondi_scelti():
    c, pipe = _client({"avvio": "ok", "codice": 0, "copertura": NECESSARIO},
                      {"riavvio": "ok", "codice": 0, "copertura": NECESSARIO},
                      {"riavvio": "ok", "codice": 0, "copertura": {**NECESSARIO, "rinvii": 1}})
    c.avvia()
    c.riavvio_forzato()
    avviso = c.avviso()
    assert avviso == {"azioni": ["rimanda"], "forzato": True, "scade_tra_s": A.RIAVVIO_FORZATO_S}
    c.rimanda_riavvio(120)
    assert c.avviso() == {"azioni": [], "forzato": True, "scade_tra_s": 120}
    with pytest.raises(A.ErroreAc) as e:
        c.rimanda_riavvio(60)
    assert e.value.codice == "rinvio_gia_usato"
    assert pipe.richieste[1:] == [b"RIAVVIO forzato", b"RIAVVIO rimanda 120"]


@pytest.mark.parametrize("secondi", [0, 29, 301, True, "60", 60.0])
def test_un_rinvio_storto_non_arriva_alla_pipe(secondi):
    c, pipe = _client()
    with pytest.raises(A.ErroreAc) as e:
        c.rimanda_riavvio(secondi)
    assert e.value.codice == "richiesta_non_valida" and pipe.richieste == []


def test_riavvio_non_necessario_ha_il_suo_codice():
    c, _ = _client({"riavvio": "errore", "codice": 0x20000003, "copertura": COPERTURA})
    with pytest.raises(A.ErroreAc) as e:
        c.riavvio_forzato()
    assert e.value.codice == "riavvio_non_necessario"


def test_fuori_da_windows_i_comandi_nuovi_non_aprono_niente():
    c = A.ClientAc(piattaforma="linux")
    for chiamata in (c.riavvio_forzato, lambda: c.sessione(1, NONCE), lambda: c.overlay(b"x"), lambda: c.pulizia(NONCE, []),
                     lambda: c.registra_sessione(None, 1), lambda: c.invia_pulizia(None, 1, [])):
        assert chiamata() is None


# ------------------------------------------------------------------ chiave del torneo
def _sessione_ok(**extra):
    return {"sessione": "ok", "chiave": "b" * 128, "fornitore": "tpm", "build": SHA, "firma_build": "c" * 128, **extra}


def test_sessione_chiede_al_servizio_e_registra_sul_bot():
    chiamate = []

    class Srv:
        def ac_nonce(self):
            return NONCE

        def _chiama(self, metodo, percorso, query=None, corpo=None, **kw):
            chiamate.append((metodo, percorso, corpo))
            return {"sessione": "registrata"}

    c, pipe = _client(_sessione_ok())
    assert c.registra_sessione(Srv(), 42) == {"sessione": "registrata"}
    assert pipe.richieste == [f"SESSIONE 42 {NONCE}".encode()]
    assert chiamate == [("POST", "/api/ac/sessione", {"torneo": 42, "sfida": NONCE, "chiave": "b" * 128, "fornitore": "tpm",
                                                       "build": SHA, "firma_build": "c" * 128})]


@pytest.mark.parametrize("risposta", [_sessione_ok(chiave="B" * 128), _sessione_ok(fornitore="disco"), _sessione_ok(build="x"),
                                      {"sessione": "ok"}])
def test_una_sessione_storta_si_rifiuta(risposta):
    c, _ = _client(risposta)
    with pytest.raises(A.ErroreAc) as e:
        c.sessione(1, NONCE)
    assert e.value.codice == "risposta_non_valida"


def test_build_senza_segreto_ha_il_suo_codice():
    c, _ = _client({"sessione": "errore", "codice": 0x20000004})
    with pytest.raises(A.ErroreAc) as e:
        c.sessione(1, NONCE)
    assert e.value.codice == "build_senza_segreto"


@pytest.mark.parametrize("torneo,sfida", [(0, NONCE), (True, NONCE), ("1", NONCE), (1, "AB" * 32), (1, "ab")])
def test_sessione_con_dati_storti_non_arriva_alla_pipe(torneo, sfida):
    c, pipe = _client()
    with pytest.raises(A.ErroreAc):
        c.sessione(torneo, sfida)
    assert pipe.richieste == []


# ------------------------------------------------------------------ overlay
def test_overlay_manda_la_struttura_fissa():
    dati = O.impacchetta(True, [{"hwnd": 0x1234, "pid": 99, "flags": O.F_ESCLUSA_CATTURA | O.F_COPRE_GIOCO, "affinita": 0x11,
                                 "copre": 80, "cattura": O.CATTURA_NERA, "exe": "overlay.exe", "classe": "Finestra"}],
                         [{"chiave": "enableOverlay", "valore": "false", "tipo": O.TIPO_BOOLEANO}], True, 2)
    assert len(dati) == O.DIMENSIONE == 11080
    c, pipe = _client({"overlay": "ok"})
    c.overlay(dati)
    assert pipe.richieste == [b"OVERLAY " + dati]
    c2, _ = _client({"overlay": "rifiutato"})
    with pytest.raises(A.ErroreAc) as e:
        c2.overlay(dati)
    assert e.value.codice == "overlay_rifiutato"


def test_overlay_tiene_i_tetti_e_pulisce_i_testi():
    finestre = [{"hwnd": i, "pid": i, "exe": "é\x01" + "a" * 200, "classe": "c"} for i in range(70)]
    dati = O.impacchetta(False, finestre)
    n_finestre, scartate = int.from_bytes(dati[12:16], "little"), int.from_bytes(dati[16:20], "little")
    assert (n_finestre, scartate) == (64, 6)
    exe = dati[840 + 28: 840 + 28 + 64]
    assert exe.startswith(b"??a") and exe[63] == 0
    for storta in ({"copre": 101}, {"flags": 0x20}, {"cattura": 3}, {"pid": -1}, {"exe": None}):
        with pytest.raises(O.DatiNonValidi):
            O.impacchetta(False, [{**storta}])


@pytest.mark.skipif(shutil.which("gcc") is None, reason="serve gcc")
def test_la_struttura_e_quella_che_il_servizio_convalida(tmp_path):
    """Si compila IyacAiutanteConvalida vera e le si danno i byte fatti in Python."""
    from pathlib import Path
    radice = Path(__file__).resolve().parents[1] / "ac_driver" / "servizio"
    prova = tmp_path / "p.c"
    prova.write_text('#include <stdio.h>\n#include "overlay_analisi.h"\n'
                     'int main(void){static IYAC_AIU_RISULTATO r; size_t n=fread(&r,1,sizeof(r)+1,stdin);'
                     'printf("%d %zu", IyacAiutanteConvalida(&r,(unsigned)n,4), sizeof(r)); return 0;}\n')
    exe = tmp_path / "p"
    subprocess.run(["gcc", "-I", str(radice), str(prova), str(radice / "overlay_analisi.c"), "-o", str(exe)], check=True,
                   capture_output=True, timeout=120)
    buono = O.impacchetta(True, [{"hwnd": 5, "pid": 7, "flags": 3, "copre": 60, "cattura": 1, "exe": "a.exe", "classe": "K"}],
                          [{"chiave": "overlay", "valore": "true", "tipo": 1}], True, 3)
    uscita = subprocess.run([str(exe)], input=buono, capture_output=True, timeout=30).stdout.decode()
    assert uscita == f"1 {O.DIMENSIONE}"
    cattivo = O.impacchetta(True, [], programma=4)   # indice oltre i programmi del file dei dati
    assert subprocess.run([str(exe)], input=cattivo, capture_output=True, timeout=30).stdout.decode().startswith("0 ")


# ------------------------------------------------------------------ pulizia
def test_pulizia_manda_le_impronte_e_restituisce_il_rapporto_firmato():
    sezione = {"copie_trovate": [{"percorso": "D:\\x\\iyac.sys", "sha256": SHA}], "file_rimossi": 6, "al_riavvio": 1,
               "riavvio_necessario": True}
    c, pipe = _client(_rapporto_testo(pulizia=sezione))
    esito = c.pulizia(NONCE, [SHA, SHA, "2e" * 32])
    assert pipe.richieste == [("PULIZIA " + NONCE + "\n" + SHA + "\n" + "2e" * 32).encode()]
    assert esito.pulizia == sezione and esito.firmato.rapporto["nonce"] == NONCE


def test_pulizia_senza_chiave_risponde_una_riga_non_firmata():
    c, _ = _client({"pulizia": {"copie_trovate": [], "file_rimossi": 3, "al_riavvio": 0, "riavvio_necessario": True}})
    esito = c.pulizia(NONCE, [])
    assert esito.firmato is None and esito.pulizia["file_rimossi"] == 3


@pytest.mark.parametrize("sha", [["AB" * 32], ["ab"], [SHA[:-1] + "g"], [f"{i:064x}" for i in range(65)], [1]])
def test_pulizia_con_impronte_storte_non_arriva_alla_pipe(sha):
    c, pipe = _client()
    with pytest.raises(A.ErroreAc):
        c.pulizia(NONCE, sha)
    assert pipe.richieste == []


def test_invia_pulizia_manda_il_rapporto_finale_al_bot():
    mandati = []

    class Srv:
        def ac_nonce(self):
            return NONCE

        def _chiama(self, metodo, percorso, query=None, corpo=None, **kw):
            mandati.append((metodo, percorso, corpo))
            return {}

    testo = _rapporto_testo(pulizia={"copie_trovate": [], "file_rimossi": 1, "al_riavvio": 0, "riavvio_necessario": True})
    c, _ = _client(testo)
    c.invia_pulizia(Srv(), 9, [SHA])
    assert mandati == [("POST", "/api/ac/pulizia", {"torneo": 9, "risposta": testo.decode()})]


def test_pulizia_con_rapporto_senza_sezione_si_rifiuta():
    c, _ = _client(_rapporto_testo())
    with pytest.raises(A.ErroreAc) as e:
        c.pulizia(NONCE, [])
    assert e.value.codice == "risposta_non_valida"


def test_pacchetto_chiede_il_torneo_giusto():
    chiamate = []

    class Srv:
        def _chiama(self, metodo, percorso, query=None, corpo=None, **kw):
            chiamate.append((metodo, percorso, query))
            return {"manifesto": {}, "firma": ""}

    A.ClientAc.pacchetto(Srv(), 5)
    assert chiamate == [("GET", "/api/ac/pacchetto", {"torneo": 5})]
    with pytest.raises(A.ErroreAc):
        A.ClientAc.pacchetto(Srv(), 0)
