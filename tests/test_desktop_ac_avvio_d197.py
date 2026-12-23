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


def test_il_pc_si_controlla_con_il_rapporto_firmato_tale_e_quale():
    chiamate = []

    class Srv:
        def ac_nonce(self):
            return NONCE

        def _chiama(self, metodo, percorso, query=None, corpo=None, **kw):
            chiamate.append((metodo, percorso, corpo))
            return {"pc": "ammesso"}

    testo = _rapporto_testo()
    c, _ = _client(testo)
    assert c.controlla_pc(Srv(), 42) == {"pc": "ammesso"}
    assert chiamate == [("POST", "/api/ac/pc", {"torneo": 42, "risposta": testo.decode()})]


def test_la_sessione_attiva_la_aik_del_tpm_con_il_bot():
    """D205: AIK ed EK vanno al bot, la credenziale torna al servizio (ATTIVA), il segreto aperto dal TPM va al bot."""
    chiamate = []
    credenziale = "d" * 600

    class Srv:
        def ac_nonce(self):
            return NONCE

        def _chiama(self, metodo, percorso, query=None, corpo=None, **kw):
            chiamate.append((percorso, corpo))
            return {"sessione": "registrata", "attivazione": credenziale} if percorso == "/api/ac/sessione" else {"aik": "attivata"}

    c, pipe = _client(_sessione_ok(aik="aa" * 300, ek_pub="ee" * 280), {"attiva": "ok", "segreto": "5" * 64})
    assert c.registra_sessione(Srv(), 42)["attivazione"] == credenziale
    assert pipe.richieste == [f"SESSIONE 42 {NONCE}".encode(), f"ATTIVA {credenziale}".encode()]
    assert chiamate[0][1]["aik"] == "aa" * 300 and chiamate[0][1]["ek_pub"] == "ee" * 280
    assert chiamate[1] == ("/api/ac/attiva", {"torneo": 42, "segreto": "5" * 64})
    # il TPM non apre la credenziale: la sessione resta, niente segreto al bot
    chiamate.clear()
    c, pipe = _client(_sessione_ok(aik="aa" * 300, ek_pub="ee" * 280), {"attiva": "errore", "codice": 5})
    assert c.registra_sessione(Srv(), 42)["sessione"] == "registrata"
    assert [p for p, _ in chiamate] == ["/api/ac/sessione"]
    with pytest.raises(A.ErroreAc):
        c.attiva("XYZ")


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
    # D210: prima l'autorizzazione del bot per la pulizia (qui il bot finto non la dà: fuori dal torneo il servizio non la chiede)
    assert mandati[0][:2] == ("POST", "/api/ac/torneo") and mandati[0][2]["azione"] == "pulizia"
    assert mandati[1:] == [("POST", "/api/ac/pulizia", {"torneo": 9, "risposta": testo.decode()})]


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


# ---------------------------------------------------------------- inventario degli overlay nel Desktop (niente aiutante)

def test_le_regole_delle_finestre_sono_quelle_del_servizio():
    assert O.copertura((0, 0, 50, 100), (0, 0, 100, 100)) == 50 and O.copertura((200, 0, 300, 10), (0, 0, 100, 100)) == 0
    assert O.esito_cattura(False, 10, 10) == O.CATTURA_FALLITA and O.esito_cattura(True, 0, 0) == O.CATTURA_FALLITA
    assert O.esito_cattura(True, 384, 0) == O.CATTURA_NERA and O.esito_cattura(True, 384, 5) == O.CATTURA_CONTENUTO
    trasparente_sopra = O.flag_finestra(0, 60, 0x80000 | 0x20 | 0x8, False)
    assert trasparente_sopra == O.F_COPRE_GIOCO | O.F_TRASPARENTE | O.F_IN_PRIMO_PIANO and O.interessa(trasparente_sopra)
    assert O.interessa(O.flag_finestra(0x11, 0, 0, True))                     # esclusa dalla cattura: si tiene sempre
    assert not O.interessa(O.flag_finestra(0, 90, 0x8, False))                # solo in primo piano: no


def test_i_dati_del_servizio_danno_programmi_e_cartelle_semplici():
    dati = O.carica_dati("# x\nprogramma|discord|discord.exe,discordptb.exe\nimpostazioni|discord|discord,..\\x,a/b\n"
                         "programma|vuoto|\nprogramma|steam|steam*.exe\n")
    assert [p["nome"] for p in dati] == ["discord", "steam"] and dati[0]["cartelle"] == ["discord"]
    assert O.programma_noto(dati, "DiscordPTB.exe") == 0 and O.programma_noto(dati, "steamwebhelper.exe") == 1
    assert O.programma_noto(dati, "gioco.exe") == -1


def test_delle_impostazioni_escono_solo_le_voci_overlay(tmp_path):
    voci, scartate = O.impostazioni_overlay('{"OPEN_ON_STARTUP": true, "overlayEnabled": false, "x": "overlay", "token": "segreto",'
                                            ' "OVERLAY_KEYBIND": "shift+`", "Overlay_Conta": 12, "altro": {"overlay_n": "\\u00e8"}}')
    assert {v["chiave"]: (v["valore"], v["tipo"]) for v in voci} == {
        "overlayEnabled": ("false", O.TIPO_BOOLEANO), "OVERLAY_KEYBIND": ("shift+`", O.TIPO_TESTO),
        "Overlay_Conta": ("12", O.TIPO_NUMERO), "overlay_n": ("?", O.TIPO_ALTRO)}
    assert scartate == 0 and "segreto" not in str(voci)
    molte, scartate = O.impostazioni_overlay("{" + ",".join(f'"overlay{i}": true' for i in range(20)) + "}")
    assert len(molte) == O.IMPOSTAZIONI_MAX and scartate == 12
    assert O.impostazioni_overlay("{rotto") == ([], 0)
    (tmp_path / "discord").mkdir()
    (tmp_path / "discord" / "settings.json").write_text('{"overlay": true}', encoding="utf-8")
    programmi = O.carica_dati("programma|discord|discord.exe\nimpostazioni|discord|discordptb,discord\n")
    assert O.leggi_impostazioni(programmi, str(tmp_path)) == ([{"chiave": "overlay", "valore": "true", "tipo": 1}], True, 0)


def test_fuori_da_windows_l_inventario_non_parte():
    with pytest.raises(OSError):
        O.inventario(0, False)
    c, pipe = _client()
    with pytest.raises(A.ErroreAc):
        c.giro_overlay(True)
    with pytest.raises(OSError):           # qui non c'è Windows: il giro non arriva alla pipe
        c.giro_overlay(4, cattura=True)
    assert not pipe.richieste


# ---------------------------------------------------------------- domande a sorpresa (D187)
class _SrvDomanda:
    def __init__(self, domanda):
        self.domanda, self.chiamate = domanda, []

    def _chiama(self, metodo, percorso, query=None, corpo=None, **kw):
        self.chiamate.append((metodo, percorso, query, corpo))
        return {"domanda": self.domanda, "tra": 90} if metodo == "GET" else {"esito": "giusta", "ms": 40}


def test_la_domanda_si_fa_firmare_e_si_risponde_subito():
    srv = _SrvDomanda({"id": 7, "sfida": NONCE, "entro_ms": 20000})
    c, pipe = _client({"domanda": "ok", "firma": "d" * 128})
    assert c.rispondi_domanda(srv, 42) == {"esito": "giusta", "ms": 40}
    assert pipe.richieste == [f"DOMANDA 42 {NONCE}".encode()]
    assert srv.chiamate[1] == ("POST", "/api/ac/domanda", None, {"id": 7, "firma": "d" * 128})


def test_senza_domanda_non_si_tocca_il_servizio_e_una_firma_storta_si_rifiuta():
    c, pipe = _client()
    assert c.rispondi_domanda(_SrvDomanda(None), 42) == {"tra": 90} and pipe.richieste == []
    c, _ = _client({"domanda": "ok", "firma": "X" * 128})
    with pytest.raises(A.ErroreAc):
        c.domanda(42, NONCE)
    c, pipe = _client()
    with pytest.raises(A.ErroreAc):
        c.domanda(42, "corta")
    assert pipe.richieste == []
