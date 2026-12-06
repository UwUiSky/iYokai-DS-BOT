"""
tests/test_desktop_tornei_punteggio.py
======================================
TM voce 4 (#108, D166): il punteggio di fine partita. Ricevitore locale dello stato del gioco (CS2) su 127.0.0.1 con token e
tetto sul corpo; il punteggio parte una volta sola a `gameover` e solo per chi gioca (non per chi guarda); senza fonte ufficiale
punteggio e indirizzo della schermata (su Discord) del capitano. Mai la memoria del gioco.
"""

import ast
import json
import urllib.error
import urllib.request
from pathlib import Path
from types import SimpleNamespace

import pytest

from desktop.iyokai_desktop import tornei_punteggio as tp
from desktop.iyokai_desktop.clip import ErroreClip
from desktop.iyokai_desktop.impostazioni import Impostazioni
from desktop.iyokai_desktop.libreria import Programma
from desktop.iyokai_desktop.moduli import ErroreModulo, GestoreModuli
from desktop.iyokai_desktop.servizio import ErroreServizio
from desktop.iyokai_desktop.tornei import Tornei
from tests.support.tornei_finto import AVVERSARIO, IO, ORA, ServizioTorneiFinto

PACCHETTO = Path(__file__).resolve().parent.parent / "desktop" / "iyokai_desktop"
TOKEN = "token-segreto-di-prova-1234"


def stato(fase="live", ct=5, t=7, squadra="CT", giocatore="76561", fornitore="76561", token=TOKEN):
    return {
        "auth": {"token": token}, "provider": {"steamid": fornitore}, "player": {"steamid": giocatore, "team": squadra},
        "map": {"phase": fase, "name": "de_dust2", "team_ct": {"score": ct}, "team_t": {"score": t}},
    }


def manda(porta, dati, metodo="POST", corpo=None, intestazioni=None):
    r = urllib.request.Request(f"http://127.0.0.1:{porta}/", data=corpo if corpo is not None else json.dumps(dati).encode(), method=metodo, headers=intestazioni or {})
    try:
        with urllib.request.urlopen(r, timeout=5) as risposta:
            return risposta.status
    except urllib.error.HTTPError as e:
        return e.code


# ------------------------------------------------------------ lo stato del gioco
def test_il_punteggio_e_di_chi_gioca_dal_lato_in_cui_sta():
    assert tp.estrai_cs2(stato(ct=13, t=9, squadra="CT")) == {
        "fase": "live", "mappa": "de_dust2", "lato": "ct", "mio": 13, "avversario": 9,
        "payload": {"map": {"phase": "live", "name": "de_dust2", "team_ct": {"score": 13}, "team_t": {"score": 9}}},
    }
    t = tp.estrai_cs2(stato(ct=13, t=9, squadra="T"))
    assert (t["lato"], t["mio"], t["avversario"]) == ("t", 9, 13)
    assert t["payload"]["map"]["team_ct"] == {"score": 13}  # al servizio vanno i punti per squadra, come li dà il gioco


def test_al_servizio_va_solo_la_mappa_senza_steamid_ne_token():
    payload = tp.estrai_cs2(stato(ct=13, t=9))["payload"]
    assert set(payload) == {"map"} and "76561" not in json.dumps(payload) and TOKEN not in json.dumps(payload)


def test_chi_guarda_un_altro_o_manda_dati_storti_non_da_un_punteggio():
    assert tp.estrai_cs2(stato(giocatore="999")) is None  # sta guardando un altro
    assert tp.estrai_cs2(stato(squadra="SPEC")) is None
    for storto in ({}, {"map": 1, "player": {}, "provider": {}}, stato(ct=-1), stato(ct=10 ** 6), stato(ct="tanti")):
        assert tp.estrai_cs2(storto) is None


def test_la_configurazione_del_gioco_punta_solo_al_proprio_pc_con_il_token():
    cfg = tp.testo_configurazione_gsi(49321, TOKEN + '"\n{evil')
    assert 'http://127.0.0.1:49321/' in cfg and f'"token" "{TOKEN}evil"' in cfg and "{evil" not in cfg and "\n{evil" not in cfg
    with pytest.raises(AssertionError):
        tp.testo_configurazione_gsi(0, TOKEN)


# ------------------------------------------------------------ il ricevitore locale
@pytest.fixture
def ricevitore():
    finali = []
    r = tp.RicevitoreGsi(TOKEN, finali.append)
    r.avvia()
    yield SimpleNamespace(r=r, porta=r.porta, finali=finali)
    r.ferma()


def test_ascolta_solo_su_127_0_0_1(ricevitore):
    assert ricevitore.r._server.server_address[0] == "127.0.0.1" and ricevitore.porta > 1023


def test_il_punteggio_parte_una_volta_sola_a_fine_partita(ricevitore):
    assert manda(ricevitore.porta, stato("live", 5, 7)) == 200 and ricevitore.finali == []
    assert manda(ricevitore.porta, stato("gameover", 13, 9)) == 200
    assert manda(ricevitore.porta, stato("gameover", 13, 9)) == 200
    assert len(ricevitore.finali) == 1
    f = ricevitore.finali[0]
    assert (f["nome_fonte"], f["lato"], f["mio"], f["avversario"]) == ("cs2_gsi", "ct", 13, 9) and f["payload"]["map"]["phase"] == "gameover"


def test_token_sbagliato_o_assente_non_vale_niente(ricevitore):
    assert manda(ricevitore.porta, stato("gameover", token="altro")) == 403
    sbagliato = stato("gameover")
    del sbagliato["auth"]
    assert manda(ricevitore.porta, sbagliato) == 403
    assert manda(ricevitore.porta, stato("gameover", token=5)) == 403
    assert ricevitore.finali == []


def test_corpo_troppo_grande_storto_o_metodo_sbagliato(ricevitore):
    assert manda(ricevitore.porta, None, corpo=b"x" * (tp.MAX_CORPO + 1)) == 413
    assert manda(ricevitore.porta, None, corpo=b"non json") == 400
    assert manda(ricevitore.porta, None, corpo=b"") == 400
    assert manda(ricevitore.porta, None, metodo="GET", corpo=None) in (405, 501)
    assert ricevitore.finali == []


def test_il_punteggio_di_chi_guarda_non_parte(ricevitore):
    assert manda(ricevitore.porta, stato("gameover", giocatore="999")) == 200  # il token è giusto, ma non è il suo punteggio
    assert ricevitore.finali == []


# ------------------------------------------------------------ punteggio a mano
def test_punteggio_a_mano_da_0_a_999():
    assert tp.punteggio_valido("13", 9) == (13, 9)
    for storto in ((-1, 0), (0, 1000), ("x", 1), (None, 1), (1.5, "a")):
        with pytest.raises(ErroreClip) as e:
            tp.punteggio_valido(*storto)
        assert e.value.codice == "punteggio_non_valido"


# ------------------------------------------------------------ nel modulo
class RicevitoreFinto:
    def __init__(self, token, su_finale, porta):
        self.token, self.su_finale, self.porta, self.attivo = token, su_finale, porta, False

    def avvia(self):
        self.attivo = True

    def ferma(self):
        self.attivo = False


@pytest.fixture
def modulo(tmp_path):
    ora = [ORA]
    servizio = ServizioTorneiFinto(lambda: ora[0])
    imp = Impostazioni(tmp_path / "cfg", None)
    imp.imposta_servizio("https://p.example")
    imp.salva_codice("dsk_prova")
    programma = Programma(imp, lambda base, codice: servizio)
    creati = []
    tornei = Tornei(programma, GestoreModuli(lambda: ora[0]), lambda: ora[0], ricevitore_di=lambda *a: creati.append(RicevitoreFinto(*a)) or creati[-1])
    tornei.accendi("tornei", 3600)
    tornei.tornei_della_persona()
    tornei.scegli_torneo(5)
    tornei.conferma_torneo("v7")
    return SimpleNamespace(ora=ora, servizio=servizio, tornei=tornei, creati=creati, imp=imp, tmp=tmp_path)


def _match(modulo, id=42):
    modulo.servizio.tornei[0]["match_attivo"] = id


FINALE = {"nome_fonte": "cs2_gsi", "lato": "ct", "mio": 13, "avversario": 9, "payload": {"map": {"phase": "gameover", "team_ct": {"score": 13}, "team_t": {"score": 9}}}}


def test_il_ricevitore_parte_col_match_e_si_ferma_alla_fine_e_porta_e_token_restano(modulo):
    t = modulo.tornei
    t.match_corrente()
    assert modulo.creati == []
    _match(modulo)
    t.match_corrente(), t.match_corrente()
    assert len(modulo.creati) == 1 and modulo.creati[0].attivo
    i = modulo.imp.tornei()
    assert 49152 <= i["gsi_porta"] <= 65000 and len(i["gsi_token"]) >= 16 and modulo.creati[0].token == i["gsi_token"] and modulo.creati[0].porta == i["gsi_porta"]
    nome, testo = t.configurazione_gsi()
    assert nome == "gamestate_integration_iyokai.cfg" and i["gsi_token"] in testo and modulo.imp.tornei() == i  # sempre gli stessi
    _match(modulo, None)
    t.match_corrente()
    assert not modulo.creati[0].attivo


def test_per_un_gioco_senza_fonte_ufficiale_non_si_apre_nessuna_porta(modulo):
    modulo.servizio.tornei[0]["gioco"] = "Valorant"
    modulo.tornei.tornei_della_persona()
    modulo.tornei.torneo["gioco"] = "Valorant"
    _match(modulo)
    modulo.tornei.match_corrente()
    assert modulo.creati == [] and modulo.tornei.fonte_ufficiale() is False


def test_la_fine_partita_dal_gioco_arriva_al_servizio_con_le_due_squadre(modulo):
    t = modulo.tornei
    _match(modulo)
    t.match_corrente()
    t.imposta_avversario(str(AVVERSARIO))
    modulo.creati[0].su_finale(FINALE)
    assert modulo.servizio.risultati == [{"match": 42, "fonte": "ufficiale", "nome_fonte": "cs2_gsi", "payload": FINALE["payload"], "squadre": {"ct": IO, "t": AVVERSARIO}}]
    assert t.punteggio_inviato == {"fonte": "ufficiale", "mio": 13, "avversario": 9}
    t.match_corrente()
    assert not modulo.creati[0].attivo  # inviato: non si ascolta più
    t.match_corrente()
    assert len(modulo.creati) == 1


def test_dal_lato_dei_terroristi_le_squadre_si_scambiano(modulo):
    _match(modulo)
    modulo.tornei.match_corrente()
    modulo.tornei.imposta_avversario(str(AVVERSARIO))
    modulo.creati[0].su_finale({**FINALE, "lato": "t"})
    assert modulo.servizio.risultati[0]["squadre"] == {"t": IO, "ct": AVVERSARIO}


def test_senza_l_avversario_il_punteggio_aspetta_e_parte_appena_lo_si_scrive(modulo):
    t = modulo.tornei
    _match(modulo)
    t.match_corrente()
    modulo.creati[0].su_finale(FINALE)
    assert modulo.servizio.risultati == [] and t.errore_punteggio == "avversario_sconosciuto" and t.finale_in_attesa is not None
    for storto in ("abc", "123", "1" * 21, ""):
        with pytest.raises(ErroreModulo) as e:
            t.imposta_avversario(storto)
        assert e.value.codice == "avversario_non_valido"
    t.imposta_avversario(str(AVVERSARIO))
    assert len(modulo.servizio.risultati) == 1 and t.finale_in_attesa is None and t.errore_punteggio is None


def test_un_match_nuovo_dimentica_avversario_e_punteggio_di_prima(modulo):
    t = modulo.tornei
    _match(modulo, 42)
    t.match_corrente()
    t.imposta_avversario(str(AVVERSARIO))
    modulo.creati[0].su_finale(FINALE)
    _match(modulo, 43)
    t.match_corrente()
    assert t.avversario_id is None and t.punteggio_inviato is None and t.ultimo_match == 43


def test_a_modulo_spento_il_punteggio_dal_gioco_non_parte(modulo):
    _match(modulo)
    modulo.tornei.match_corrente()
    modulo.tornei.imposta_avversario(str(AVVERSARIO))
    modulo.tornei.spegni("tornei")
    assert not modulo.creati[0].attivo  # lo spegnimento ferma anche il ricevitore
    modulo.creati[0].su_finale(FINALE)
    assert modulo.servizio.risultati == []


def test_il_servizio_che_rifiuta_il_punteggio_si_vede(modulo):
    _match(modulo)
    modulo.tornei.match_corrente()
    modulo.tornei.imposta_avversario(str(AVVERSARIO))
    modulo.servizio.ac_risultato_ufficiale = lambda *a: (_ for _ in ()).throw(ErroreServizio("ac_risultato_gia_chiuso", 409))
    modulo.creati[0].su_finale(FINALE)
    assert modulo.tornei.errore_punteggio == "ac_risultato_gia_chiuso" and modulo.tornei.punteggio_inviato is None


def test_il_capitano_manda_punteggio_e_indirizzo_della_schermata(modulo):
    t = modulo.tornei
    _match(modulo)
    t.match_corrente()
    link = "https://cdn.discordapp.com/attachments/1/2/s.png"
    with pytest.raises(ErroreModulo) as e:
        t.punteggio_manuale(13, 9, link)
    assert e.value.codice == "avversario_sconosciuto"
    t.imposta_avversario(str(AVVERSARIO))
    assert t.punteggio_manuale(13, 9, link) == {"stato": "da_confermare", "fonte": "capitano"}
    assert modulo.servizio.risultati[0] == {"match": 42, "fonte": "capitano", "punteggi": {str(IO): 13, str(AVVERSARIO): 9}, "screenshot": link}
    assert t.punteggio_inviato == {"fonte": "capitano", "mio": 13, "avversario": 9}
    with pytest.raises(ErroreClip):
        t.punteggio_manuale(1000, 0, link)


def test_il_punteggio_si_conferma_e_si_contesta_anche_a_match_chiuso(modulo):
    t = modulo.tornei
    _match(modulo)
    t.match_corrente()
    _match(modulo, None)
    t.match_corrente()
    assert t.match == {} and t.ultimo_match == 42
    assert t.punteggio_conferma() == {"ok": True} and ("conferma", 42) in modulo.servizio.chiamate
    for vuoto in ("", "   "):
        with pytest.raises(ErroreModulo) as e:
            t.punteggio_contesta(vuoto)
        assert e.value.codice == "motivo_mancante"
    assert t.punteggio_contesta("  punteggio sbagliato ") == {"ok": True} and ("contesta", 42, "punteggio sbagliato") in modulo.servizio.chiamate


def test_senza_match_niente_punteggio(modulo):
    for chiamata in (lambda: modulo.tornei.punteggio_manuale(1, 2, "x"), modulo.tornei.punteggio_conferma, lambda: modulo.tornei.punteggio_contesta("x")):
        with pytest.raises(ErroreModulo) as e:
            chiamata()
        assert e.value.codice == "nessun_match"


def test_il_punteggio_non_legge_la_memoria_del_gioco():
    """Solo http locale e json: niente ctypes, processi, ReadProcessMemory, file del gioco."""
    testo = (PACCHETTO / "tornei_punteggio.py").read_text(encoding="utf-8")
    importati = {n.names[0].name for n in ast.walk(ast.parse(testo)) if isinstance(n, ast.Import)} | {n.module for n in ast.walk(ast.parse(testo)) if isinstance(n, ast.ImportFrom)}
    assert not importati & {"ctypes", "subprocess", "os", "winreg", "psutil", "pymem", "shutil"}, importati
    assert "ReadProcessMemory" not in testo and "OpenProcess" not in testo
