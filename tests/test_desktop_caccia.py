"""
tests/test_desktop_caccia.py
============================
Correzioni dalla caccia al programma per PC (DK1, #178): consenso per torneo, spegnimento senza rete, giri, rete.
Funzioni coperte: SPEC D.19
"""
from desktop.iyokai_desktop.impostazioni import Impostazioni
from desktop.iyokai_desktop.libreria import Programma
from desktop.iyokai_desktop.moduli import GestoreModuli
from desktop.iyokai_desktop.tornei import Tornei
from tests.support.tornei_finto import ORA, ServizioTorneiFinto, torneo


def _amb(tmp_path, ora=lambda: ORA, **kw):
    servizio = ServizioTorneiFinto(ora, tornei=[torneo(5), torneo(6, nome="Altra coppa")])
    imp = Impostazioni(tmp_path / "cfg", None)
    imp.imposta_servizio("https://p.example")
    imp.salva_codice("dsk_prova")
    p = Programma(imp, lambda b, c: servizio)
    p.clip_base_buffer = lambda: tmp_path / "buf"
    t = Tornei(p, GestoreModuli(ora), ora)
    t.accendi("tornei", 7200)
    t.tornei_della_persona()
    return servizio, t


# ---------------------------------------------------------------- voci 1 e 2: il consenso vale per un torneo
def test_cambio_torneo_spegne_la_registrazione_e_il_microfono(tmp_path):
    servizio, t = _amb(tmp_path)
    t.scegli_torneo(5); t.conferma_torneo("v7")
    t.accendi_registrazione("v7", 3600)
    t.microfono_accettato = True
    t.scegli_torneo(6); t.conferma_torneo("v7")
    assert not t.moduli.acceso("registrazione")
    assert t.microfono_accettato is False
    avviate = []
    t.registrazione_avvia = lambda match_id, mic=False: avviate.append(match_id)
    servizio.tornei[1]["match_attivo"] = 99
    t.match_corrente()
    assert avviate == []  # niente consenso alla registrazione per il 6


def test_stesso_torneo_riconfermato_non_spegne_la_registrazione(tmp_path):
    _, t = _amb(tmp_path)
    t.scegli_torneo(5); t.conferma_torneo("v7")
    t.accendi_registrazione("v7", 3600)
    t.scegli_torneo(5); t.conferma_torneo("v7")
    assert t.moduli.acceso("registrazione")


def test_cambio_torneo_revoca_i_consensi_del_vecchio(tmp_path):
    servizio, t = _amb(tmp_path)
    t.scegli_torneo(5); t.conferma_torneo("v7")
    t.accendi_registrazione("v7", 3600)
    t.scegli_torneo(6); t.conferma_torneo("v7")
    t.revoca_pendenti()
    assert sorted(servizio.revocati) == [(5, "registrazione"), (5, "tornei")]
    t.spegni("tornei")
    t.revoca_pendenti()
    assert (6, "tornei") in servizio.revocati


# ---------------------------------------------------------------- voce 3: spegnere non tocca la rete né ffmpeg nel filo che chiama
import threading

import pytest

from desktop.iyokai_desktop.servizio import ErroreServizio


class _Reg:
    def __init__(self, mid):
        self.match_id, self.fermata, self.filo = mid, False, None

    def attiva(self):
        return self.match_id is not None

    def ferma(self):
        self.fermata, self.filo, self.match_id = True, threading.current_thread().name, None

    def tick(self):
        return []


def _con_registrazione(tmp_path, ora=lambda: ORA):
    servizio, t = _amb(tmp_path, ora)
    t.scegli_torneo(5); t.conferma_torneo("v7")
    t.accendi_registrazione("v7", 1800)
    t.archivio().scrivi("424242424242", {"match_id": "424242424242", "pezzi": [{"indice": 0, "sha256": "a" * 64}]})
    t._registrazione = _Reg("424242424242")
    return servizio, t


def test_spegni_non_ferma_ffmpeg_ne_chiama_la_rete(tmp_path):
    servizio, t = _con_registrazione(tmp_path)
    chiamate = len(servizio.chiamate)
    t.spegni("tornei")  # nel filo grafico
    assert not t._registrazione.fermata and len(servizio.chiamate) == chiamate


def test_chiudi_pendenti_ferma_manda_impronte_e_revoca(tmp_path):
    servizio, t = _con_registrazione(tmp_path)
    t.spegni("tornei")
    t.chiudi_pendenti()
    assert t._registrazione.fermata and (424242424242, 0) in servizio.impronte
    assert sorted(servizio.revocati) == [(5, "registrazione"), (5, "tornei")]


def test_errore_del_servizio_sulle_impronte_non_ferma_la_revoca_e_si_riprova(tmp_path):
    servizio, t = _con_registrazione(tmp_path)
    t.spegni("tornei")
    originale = servizio.ac_impronta

    def no(*a):
        raise ErroreServizio("bot_non_pronto", 503)

    servizio.ac_impronta = no
    with pytest.raises(ErroreServizio):
        t.chiudi_pendenti()
    assert t._registrazione.fermata  # ffmpeg è fermo comunque
    assert sorted(servizio.revocati) == [(5, "registrazione"), (5, "tornei")]
    servizio.ac_impronta = originale
    t.chiudi_pendenti()  # le impronte restano da mandare: si riprova
    assert (424242424242, 0) in servizio.impronte


def test_revoca_con_503_o_401_resta_in_coda(tmp_path):
    servizio, t = _amb(tmp_path)
    t.scegli_torneo(5); t.conferma_torneo("v7")
    t.spegni("tornei")
    for codice, stato in (("bot_non_pronto", 503), ("token_non_valido", 401)):
        def no(*a, c=codice, s=stato):
            raise ErroreServizio(c, s)

        servizio.ac_revoca = no
        assert t.revoca_pendenti() == 0 and t._da_revocare == [(5, "tornei")]
    del servizio.ac_revoca
    assert t.revoca_pendenti() == 1 and servizio.revocati == [(5, "tornei")]


def test_chiudi_pendenti_gira_nel_filo_di_lavoro(tmp_path):
    servizio, t = _con_registrazione(tmp_path)
    t.spegni("tornei")
    filo = threading.Thread(target=t.chiudi_pendenti, name="lavoro-prova")
    filo.start(); filo.join()
    assert t._registrazione.filo == "lavoro-prova"


# ---------------------------------------------------------------- voce 4: impostazioni, blocco e scrittura atomica
import json
import os
import time
from pathlib import Path

from desktop.iyokai_desktop.impostazioni import ErroreImpostazioni


def test_due_fili_che_scrivono_non_si_cancellano_a_vicenda(tmp_path, monkeypatch):
    imp = Impostazioni(tmp_path, None)
    imp.imposta_servizio("https://p.example")
    originale = Impostazioni._dati

    def lenta(self):
        dati = originale(self)
        time.sleep(0.05)  # il filo vicino scrive proprio adesso
        return dati

    monkeypatch.setattr(Impostazioni, "_dati", lenta)
    fili = [threading.Thread(target=imp.imposta_tema, args=("chiaro",)), threading.Thread(target=imp.imposta_lingua, args=("de",))]
    for f in fili:
        f.start()
    for f in fili:
        f.join()
    monkeypatch.undo()
    assert (imp.tema(), imp.lingua(), imp.leggi("servizio")) == ("chiaro", "de", "https://p.example")


def test_scrittura_interrotta_lascia_il_file_com_era(tmp_path, monkeypatch):
    imp = Impostazioni(tmp_path, None)
    imp.imposta_servizio("https://p.example")
    prima = (tmp_path / "impostazioni.json").read_bytes()

    def spento(*a, **k):
        raise OSError("spegnimento")

    monkeypatch.setattr(os, "replace", spento)
    with pytest.raises(OSError):
        imp.imposta_lingua("de")
    assert (tmp_path / "impostazioni.json").read_bytes() == prima
    assert [p.name for p in tmp_path.iterdir()] == ["impostazioni.json"]  # niente file temporaneo rimasto


def test_file_illeggibile_non_si_sovrascrive(tmp_path, monkeypatch):
    imp = Impostazioni(tmp_path, None)
    imp.imposta_servizio("https://p.example")
    prima = (tmp_path / "impostazioni.json").read_bytes()
    letto = Path.read_text

    def nega(self, *a, **k):
        if self.name == "impostazioni.json":
            raise PermissionError("in uso")
        return letto(self, *a, **k)

    monkeypatch.setattr(Path, "read_text", nega)
    with pytest.raises(ErroreImpostazioni) as e:
        imp.imposta_tema("chiaro")
    assert e.value.codice == "impostazioni_illeggibili"
    monkeypatch.undo()
    assert (tmp_path / "impostazioni.json").read_bytes() == prima


def test_file_rotto_si_tiene_da_parte_e_si_riparte(tmp_path):
    (tmp_path / "impostazioni.json").write_text('{"servizio": "https://p.exa', encoding="utf-8")
    imp = Impostazioni(tmp_path, None)
    assert imp.lingua() == "it"  # in lettura vale il predefinito
    imp.imposta_lingua("de")
    assert imp.lingua() == "de"
    assert (tmp_path / "impostazioni.json.rotto").read_text(encoding="utf-8") == '{"servizio": "https://p.exa'


# ---------------------------------------------------------------- voce 5: ultima versione vista, una per canale
from desktop.iyokai_desktop import aggiornamenti as ag
from tests.test_desktop_aggiornamenti import _manifesto, chiavi  # noqa: F401


def _programma_canali(chiavi, tmp_path, monkeypatch, ora=None):
    monkeypatch.setattr(ag, "CHIAVE_PUBBLICA", chiavi.pubblica)
    risposte = {}

    class S:
        def __init__(self, base, codice):
            pass

        def versione(self, canale):
            return risposte[canale]

    imp = Impostazioni(tmp_path / "cfg", None)
    if ora is not None:
        imp._ora = ora
    imp.imposta_servizio("https://p.example")
    return Programma(imp, S), imp, risposte


def test_la_versione_vista_su_prova_non_blocca_stabile(chiavi, tmp_path, monkeypatch):
    p, imp, risposte = _programma_canali(chiavi, tmp_path, monkeypatch)
    risposte["prova"] = _manifesto(chiavi, "0.3.0", canale="prova", firmato_il=3_000)
    risposte["stabile"] = _manifesto(chiavi, "0.2.0", canale="stabile")
    imp.imposta_aggiornamenti(canale="prova")
    assert p.controlla_aggiornamento().versione == "0.3.0"
    imp.imposta_aggiornamenti(canale="stabile")
    assert p.controlla_aggiornamento().versione == "0.2.0"  # nessun «firma non valida» falso
    assert imp.ultima_firma_vista("prova") == 3_000 and imp.ultima_firma_vista("stabile") == 1_000


def test_un_manifesto_rimandato_si_rifiuta_anche_dopo_mesi(chiavi, tmp_path, monkeypatch):
    """Un server bucato non può riproporre un rilascio vecchio con una falla nota: la memoria non scade."""
    ora = [ORA]
    p, imp, risposte = _programma_canali(chiavi, tmp_path, monkeypatch, lambda: ora[0])
    risposte["stabile"] = _manifesto(chiavi, "9.0.0", minima="0.1.0", firmato_il=2_000)
    p.controlla_aggiornamento()
    risposte["stabile"] = _manifesto(chiavi, "8.0.0", firmato_il=1_999)
    for giorni in (0, 13, 15, 400):
        ora[0] = ORA + giorni * 86400
        with pytest.raises(ag.ErroreAggiornamento) as e:
            p.controlla_aggiornamento()
        assert e.value.codice == "manifesto_vecchio"


def test_un_rilascio_ritirato_si_rifirma_e_vale_subito(chiavi, tmp_path, monkeypatch):
    p, imp, risposte = _programma_canali(chiavi, tmp_path, monkeypatch)
    risposte["stabile"] = _manifesto(chiavi, "9.0.0", minima="0.1.0", firmato_il=2_000)
    p.controlla_aggiornamento()
    risposte["stabile"] = _manifesto(chiavi, "8.0.0", firmato_il=2_001)  # l'owner ritira 9.0.0 e firma di nuovo 8.0.0
    assert p.controlla_aggiornamento().versione == "8.0.0"
    assert imp.ultima_firma_vista() == 2_001


def test_firma_vista_in_un_formato_storto_si_ignora(tmp_path):
    for storto in ("0.3.0", {"stabile": "x"}, {"stabile": True}, {"stabile": -1}):
        (tmp_path / "impostazioni.json").write_text(json.dumps({"ultima_firma_vista": storto}))
        assert Impostazioni(tmp_path, None).ultima_firma_vista() == 0


# ---------------------------------------------------------------- voce 6: «Più tardi» con l'installatore pronto non riscarica
from tests.test_desktop_aggiornamenti import CORPO, Rete, _scarica  # noqa: E402
from tests.test_desktop_gui_aggiornamento import _e, mondo  # noqa: E402,F401


def test_installatore_gia_scaricato_e_controllato_non_si_riscarica(tmp_path):
    rete = Rete(CORPO)
    _scarica(tmp_path, rete)
    avanzi = []
    file = _scarica(tmp_path, rete, avanzamento=lambda a, b: avanzi.append((a, b)))
    assert len(rete.richieste) == 1 and file.read_bytes() == CORPO
    assert avanzi == [(len(CORPO), len(CORPO))]


def test_file_gia_presente_ma_diverso_si_scarica_di_nuovo(tmp_path):
    rete = Rete(CORPO)
    file = _scarica(tmp_path, rete)
    file.write_bytes(b"x" * len(CORPO))  # stessa dimensione, contenuto cambiato
    _scarica(tmp_path, rete)
    assert len(rete.richieste) == 2 and file.read_bytes() == CORPO


def test_piu_tardi_da_pronto_non_riscarica_al_controllo_successivo(mondo, tmp_path):
    m = mondo(esito=_e())
    pronto = tmp_path / "setup.exe"
    pronto.write_bytes(b"ok")

    def scarica(esito, avanzamento=None, fermati=None):
        m.p.scaricati.append(esito.versione)
        return pronto

    m.p.scarica_aggiornamento = scarica
    m.barra.controlla()
    assert m.barra.modo == "pronto" and m.p.scaricati == ["0.9.0"]
    m.barra.secondario.click()  # «Più tardi»
    m.barra.controlla()  # il controllo delle 6 ore
    assert m.p.scaricati == ["0.9.0"] and m.barra.modo == "pronto"
    m.barra.principale.click()
    assert m.p.installati == [pronto]


def test_se_il_file_pronto_sparisce_si_riscarica(mondo, tmp_path):
    m = mondo(esito=_e())
    pronto = tmp_path / "setup.exe"
    pronto.write_bytes(b"ok")
    m.p.scarica_aggiornamento = lambda esito, avanzamento=None, fermati=None: (m.p.scaricati.append(esito.versione), pronto)[1]
    m.barra.controlla()
    m.barra.secondario.click()
    pronto.unlink()
    m.barra.controlla()
    assert m.p.scaricati == ["0.9.0", "0.9.0"]


# ---------------------------------------------------------------- voce 7: un solo giro alla volta, impronte una volta sola
def test_due_giri_insieme_mandano_l_impronta_una_volta_e_il_secondo_salta(tmp_path):
    servizio, t = _con_registrazione(tmp_path)
    t.moduli.spegni("tornei")  # niente richieste: solo il lavoro sulle impronte
    t._chiudi = False
    t._registrazione = _Reg("424242424242")
    inviate, dentro = [], threading.Event()
    originale = servizio.ac_impronta

    def lenta(match, numero, sha):
        dentro.set()
        time.sleep(0.2)  # rete lenta
        inviate.append((match, numero))
        return originale(match, numero, sha)

    servizio.ac_impronta = lenta
    primo = threading.Thread(target=t.tick)
    primo.start()
    assert dentro.wait(2)
    inizio = time.monotonic()
    t.tick()  # il giro successivo, mentre il primo aspetta la rete: salta
    assert time.monotonic() - inizio < 0.1
    primo.join()
    assert inviate == [(424242424242, 0)]


# ---------------------------------------------------------------- voce 8: risposte troncate e corpi d'errore storti
import http.client
import io
import urllib.error

from desktop.iyokai_desktop.servizio import Servizio


class _Tronca:
    status, headers = 200, {}

    def __init__(self, errore):
        self.errore = errore

    def read(self, n=-1):
        raise self.errore

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.mark.parametrize("errore", [http.client.IncompleteRead(b"abc", 100), http.client.BadStatusLine("''"), http.client.RemoteDisconnected("chiuso")])
def test_risposta_troncata_o_riga_di_stato_storta_e_rete_non_raggiungibile(tmp_path, errore):
    s = Servizio("https://p.example", "dsk_x", apri=lambda r, t: _Tronca(errore))
    with pytest.raises(ErroreServizio) as e:
        s.versione("stabile")
    assert e.value.codice == "rete_non_raggiungibile"
    with pytest.raises(ErroreServizio) as e:
        s.scarica_rilascio("desktop/0.2.0/a.exe", tmp_path / "a.exe", 100, "a" * 64)
    assert e.value.codice == "rete_non_raggiungibile"


def test_anteprima_con_risposta_troncata(tmp_path):
    from desktop.iyokai_desktop import servizio as modulo

    with pytest.raises(ErroreServizio) as e:
        modulo.scarica_anteprima("https://static-cdn.jtvnw.net/x.png", apri=lambda r, t: _Tronca(http.client.IncompleteRead(b"", 1)))
    assert e.value.codice == "rete_non_raggiungibile"


@pytest.mark.parametrize("corpo", [b"null", b"[1,2]", b'"testo"', b"42", b"", b'{"errore": {"a": 1}}'])
def test_corpo_d_errore_non_dizionario_non_rompe(corpo):
    def apri(richiesta, tempo):
        raise urllib.error.HTTPError(richiesta.full_url, 503, "x", {}, io.BytesIO(corpo))

    s = Servizio("https://p.example", "dsk_x", apri=apri)
    with pytest.raises(ErroreServizio) as e:
        s.io()
    assert e.value.stato == 503 and len(e.value.codice) <= 80


# ---------------------------------------------------------------- voce 9: ogni codice d'errore che la persona può vedere ha il suo testo
import ast
import re

RADICE = Path(__file__).resolve().parent.parent
PACCHETTO = RADICE / "desktop" / "iyokai_desktop"
# Codici di programmazione o che la finestra non mostra mai alle persone: restano nel generico.
SENZA_TESTO_AMMESSI = {
    "lingua_non_valida", "tema_non_valido", "tasto_non_valido", "risposta_non_trovata", "strumento_mancante", "lettura_fallita", "scrittura_fallita",
    "appunti_troppo_lunghi", "traduzione_vuota", "accoppiamento_scaduto",
    "client_id_non_valido", "frame_non_valido", "frame_troppo_grande", "lunghezza_mancante",  # protocollo locale con Discord (ipc.py)
}


def _costanti(nodo) -> set[str]:
    """I testi fissi di un argomento: `"x"`, oppure i due rami di `"x" if ... else "y"`. Altro (calcolato, f-string) non conta."""
    if isinstance(nodo, ast.Constant) and isinstance(nodo.value, str):
        return {nodo.value}
    if isinstance(nodo, ast.IfExp):
        return _costanti(nodo.body) | _costanti(nodo.orelse)
    return set()


def _codici_del_client() -> set[str]:
    codici = set()
    for percorso in [*PACCHETTO.glob("*.py"), *(PACCHETTO / "gui").rglob("*.py")]:
        for nodo in ast.walk(ast.parse(percorso.read_text(encoding="utf-8"))):
            if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Name) and nodo.func.id.startswith("Errore") and nodo.args:
                a = nodo.args[0]
                codici |= {v for v in _costanti(a) if re.fullmatch(r"[a-z][a-z0-9_]*", v)}
    return codici


def _codici_del_servizio() -> set[str]:
    testo = (RADICE / "core" / "app" / "desktop_api.py").read_text(encoding="utf-8")
    return set(re.findall(r'_errore\(\d+, "([a-z][a-z0-9_]*)"', testo))


def test_ogni_codice_d_errore_mostrato_ha_il_testo_in_italiano():
    it = json.loads((PACCHETTO / "lingue" / "it.json").read_text(encoding="utf-8"))
    mancano = sorted(c for c in _codici_del_client() | _codici_del_servizio() if f"err_{c}" not in it and c not in SENZA_TESTO_AMMESSI)
    assert not mancano, f"codici senza `err_<codice>` in it.json: {mancano}"


def test_le_chiavi_err_sono_le_stesse_in_tutte_le_lingue():
    insiemi = {f.stem: {k for k in json.loads(f.read_text(encoding="utf-8")) if k.startswith("err_")} for f in (PACCHETTO / "lingue").glob("*.json")}
    it = insiemi["it"]
    for lingua, chiavi in insiemi.items():
        assert chiavi == it, f"{lingua}: diverso da it ({sorted(chiavi ^ it)})"


# ---------------------------------------------------------------- voce 11: cambiare indirizzo del servizio non porta il codice al nuovo host
def _programma_collegato(tmp_path):
    imp = Impostazioni(tmp_path / "cfg", None)
    imp.imposta_servizio("https://vecchio.example")
    imp.salva_codice("dsk_codice_personale")
    return Programma(imp, lambda b, c: None), imp


def test_nuovo_indirizzo_dimentica_il_codice(tmp_path):
    p, imp = _programma_collegato(tmp_path)
    assert p.configura(servizio="https://nuovo.example") is True  # va ricollegato
    assert imp.leggi("servizio") == "https://nuovo.example" and imp.codice() is None


def test_stesso_indirizzo_o_il_primo_non_toccano_il_codice(tmp_path):
    p, imp = _programma_collegato(tmp_path)
    assert p.configura(servizio="https://VECCHIO.example/") is False
    assert imp.codice() == "dsk_codice_personale"
    assert p.configura(app_id="123456789012345678") is False
    vuoto = Impostazioni(tmp_path / "altra", None)
    assert Programma(vuoto, lambda b, c: None).configura(servizio="https://nuovo.example") is False


def test_indirizzo_non_valido_non_cancella_il_codice(tmp_path):
    p, imp = _programma_collegato(tmp_path)
    with pytest.raises(ErroreImpostazioni):
        p.configura(servizio="http://non-sicuro.example")
    assert imp.codice() == "dsk_codice_personale" and imp.leggi("servizio") == "https://vecchio.example"


# ---------------------------------------------------------------- voce 13: all'uscita le revoche partono (con un tempo massimo) o restano salvate
def test_la_coda_delle_revoche_si_salva_e_riparte_al_prossimo_avvio(tmp_path):
    servizio, t = _amb(tmp_path)
    t.scegli_torneo(5); t.conferma_torneo("v7")
    t.spegni("tornei")
    assert t.p.imp.revoche_in_coda() == [(5, "tornei")]
    # il programma si chiude senza aver mandato la revoca; al prossimo avvio un Tornei nuovo la ritrova
    nuovo = Tornei(t.p, GestoreModuli(lambda: ORA), lambda: ORA)
    assert nuovo._da_revocare == [(5, "tornei")] and nuovo.in_sospeso()
    assert nuovo.revoca_pendenti() == 1 and servizio.revocati == [(5, "tornei")]
    assert t.p.imp.revoche_in_coda() == []


def test_coda_delle_revoche_rovinata_si_ignora(tmp_path):
    imp = Impostazioni(tmp_path, None)
    (tmp_path / "impostazioni.json").write_text(json.dumps({"revoche_in_coda": [[5, "tornei"], ["x", "y"], [6, "altro"], "storto", [7, "registrazione"]] + [[i, "tornei"] for i in range(100, 160)]}))
    coda = imp.revoche_in_coda()
    assert coda[:2] == [(5, "tornei"), (7, "registrazione")] and len(coda) <= 20


def test_revoche_gia_in_coda_non_si_duplicano(tmp_path):
    servizio, t = _amb(tmp_path)
    t.scegli_torneo(5); t.conferma_torneo("v7")
    t.spegni("tornei")
    t._da_revocare.clear()
    t._metti_in_coda((5, "tornei"))
    t._metti_in_coda((5, "tornei"))
    assert t._da_revocare == [(5, "tornei")]


# ---------------------------------------------------------------- voce 14: il lettore resta sul sito del pannello
from desktop.iyokai_desktop import libreria as _libreria  # noqa: E402

PANNELLO = "https://Pannello.example"


def test_origine_del_pannello():
    assert _libreria.origine_del_pannello("https://Pannello.example:8443/x/") == "https://pannello.example:8443/"
    assert _libreria.origine_del_pannello("https://pannello.example") == "https://pannello.example/"
    for storto in ("", "http://pannello.example", "file:///x", "https://u:p@pannello.example"):
        assert _libreria.origine_del_pannello(storto) == ""  # nessuna origine: la vista non lascia navigare


@pytest.mark.parametrize("url,ok", [
    ("https://pannello.example/hub/guarda/twitch/uno", True),
    ("https://PANNELLO.example/hub/griglia?c=twitch%3Auno", True),
    ("https://pannello.example/login", True),  # la stessa origine: il sito può anche portare ad altre sue pagine
    ("https://pannello.example.evil.com/hub/griglia", False),
    ("https://pannello.example@evil.com/", False),
    ("https://evil.com/?https://pannello.example/", False),
    ("http://pannello.example/hub/griglia", False),
    ("https://pannello.example:8443/hub/griglia", False),
    ("javascript:alert(1)", False),
    ("file:///C:/x.html", False),
    ("", False),
])
def test_navigazione_consentita_solo_sulla_stessa_origine(url, ok):
    assert _libreria.navigazione_consentita(PANNELLO, url) is ok


def test_la_vista_del_lettore_blocca_la_navigazione_fuori_dall_origine():
    testo = (PACCHETTO / "gui" / "lettore.py").read_text(encoding="utf-8")
    assert "onNavigationRequested" in testo and "IgnoreRequest" in testo and "origine" in testo
    # chiude per difetto: senza origine non si naviga; i riquadri interni (video) non sono la pagina principale
    assert 'origine !== ""' in testo and "isMainFrame" in testo


def test_i_link_che_escono_si_aprono_nel_browser_di_sistema_solo_se_https(tmp_path):
    imp = Impostazioni(tmp_path, None)
    imp.imposta_servizio("https://pannello.example")
    p = Programma(imp, lambda b, c: None)
    aperti = []
    apri = lambda link: aperti.append(link) or True  # noqa: E731
    assert p.apri_link_esterno("https://www.twitch.tv/uno", apri) is True and aperti == ["https://www.twitch.tv/uno"]
    for no in ("http://x.example", "file:///C:/x", "javascript:alert(1)", "https://u:p@x.example", "https://x.example/a\nb", "https://x.example/" + "a" * 3000, "", None):
        assert p.apri_link_esterno(no, apri) is False
    assert aperti == ["https://www.twitch.tv/uno"]
