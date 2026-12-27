"""
tests/test_desktop_aggiornamenti.py
===================================
AG voci 3 e 4, lato programma (#108, D163): firma del manifesto (buona, alterata, di un'altra chiave), confronto delle versioni
(mai indietro, mai un manifesto rimandato), scaricamento con ripresa e controllo di dimensione e SHA-256, installatore lanciato
solo dopo i controlli e senza shell, integrità dei file installati (file cambiato, tolto, in più, elenco manomesso), servizio
fermo con un'installazione modificata, intestazioni di versione e build.
"""

import ast
import base64
import hashlib
import io
import json
import urllib.error
from pathlib import Path
from threading import Event
from types import SimpleNamespace

import pytest

from core import rilasci as rilasci_bot
from desktop.iyokai_desktop import aggiornamenti as ag
from desktop.iyokai_desktop import integrita, libreria
from desktop.iyokai_desktop.impostazioni import ErroreImpostazioni, Impostazioni
from desktop.iyokai_desktop.servizio import ErroreServizio, Servizio
from tests.test_desktop_rilasci import _chiavi, firma_rilascio

RADICE = Path(__file__).resolve().parent.parent / "desktop" / "iyokai_desktop"


@pytest.fixture
def chiavi(tmp_path):
    privata, pubblica = _chiavi(tmp_path)
    return SimpleNamespace(sign=privata.sign, pubblica=pubblica)


def _manifesto(privata, versione="0.2.0", minima="0.1.0", canale="stabile", contenuto=b"installatore", **extra):
    m = {
        "versione": versione, "data": "2026-12-06", "firmato_il": 1_000, "canale": canale, "minima": minima, "build": "a" * 64,
        "installati": {"iYokaiDesktop.exe": "b" * 64}, "note": {"it": "Novità", "en-US": "News"},
        "file": [{
            "nome": "iyokai-desktop-setup.exe", "percorso": f"desktop/{versione}/iyokai-desktop-setup.exe",
            "sha256": hashlib.sha256(contenuto).hexdigest(), "dimensione": len(contenuto),
        }],
        **extra,
    }
    return {"manifesto": m, "firma": firma_rilascio.firma(privata, m)}


# ---------------------------------------------------------------- firma e manifesto
def test_firma_buona_alterata_di_un_altra_chiave_e_senza_chiave(chiavi, tmp_path):
    r = _manifesto(chiavi)
    assert ag.leggi_manifesto(r, "stabile", chiavi.pubblica)["versione"] == "0.2.0"
    alterato = json.loads(json.dumps(r))
    alterato["manifesto"]["file"][0]["sha256"] = "c" * 64
    with pytest.raises(ag.ErroreAggiornamento) as e:
        ag.leggi_manifesto(alterato, "stabile", chiavi.pubblica)
    assert e.value.codice == "firma_non_valida"
    _, altra = _chiavi(tmp_path, "altra")
    with pytest.raises(ag.ErroreAggiornamento) as e:
        ag.leggi_manifesto(r, "stabile", altra)
    assert e.value.codice == "firma_non_valida"
    with pytest.raises(ag.ErroreAggiornamento) as e:
        ag.leggi_manifesto(r, "stabile", "")
    assert e.value.codice == "nessuna_chiave"
    for storto in ({}, {"manifesto": r["manifesto"]}, {"manifesto": [], "firma": "x"}, {"manifesto": r["manifesto"], "firma": "!!"}):
        with pytest.raises(ag.ErroreAggiornamento):
            ag.leggi_manifesto(storto, "stabile", chiavi.pubblica)


def test_canale_o_forma_sbagliati_si_rifiutano_anche_con_firma_buona(chiavi):
    with pytest.raises(ag.ErroreAggiornamento) as e:
        ag.leggi_manifesto(_manifesto(chiavi, canale="prova"), "stabile", chiavi.pubblica)  # un manifesto di prova non vale per lo stabile
    assert e.value.codice == "manifesto_non_valido"
    for extra in ({"file": []}, {"file": [{"nome": "a.zip", "percorso": "x/y", "sha256": "a" * 64, "dimensione": 5}]},
                  {"minima": "x"}, {"firmato_il": None}, {"firmato_il": True}, {"firmato_il": 0}):
        with pytest.raises(ag.ErroreAggiornamento) as e:
            ag.leggi_manifesto(_manifesto(chiavi, **extra), "stabile", chiavi.pubblica)
        assert e.value.codice == "manifesto_non_valido"
    r = _manifesto(chiavi)
    r["manifesto"]["file"][0]["percorso"] = "desktop/../../x/setup.exe"
    r["firma"] = firma_rilascio.firma(chiavi, r["manifesto"])
    with pytest.raises(ag.ErroreAggiornamento):
        ag.leggi_manifesto(r, "stabile", chiavi.pubblica)


def test_le_forme_canoniche_e_la_build_coincidono_con_bot_e_script():
    dati = {"z": 1, "a": {"é": ["x", 2]}}
    assert ag.canonico(dati) == rilasci_bot.canonico(dati) == firma_rilascio.canonico(dati)
    installati = {"a.exe": "1" * 64, "b/c.dll": "2" * 64}
    assert ag.build_dei_file(installati) == rilasci_bot.build_dei_file_installati(installati) == firma_rilascio.build_id(installati)


# ---------------------------------------------------------------- versioni
def test_valuta_disponibile_obbligatorio_aggiornato_e_mai_indietro(chiavi):
    m = _manifesto(chiavi, "0.3.0", minima="0.2.0")["manifesto"]
    e = ag.valuta(m, "0.2.5", "it")
    assert (e.stato, e.versione, e.note) == ("disponibile", "0.3.0", "Novità") and e.file["dimensione"] == len(b"installatore")
    assert ag.valuta(m, "0.2.5", "en-US").note == "News" and ag.valuta(m, "0.2.5", "ja").note == "Novità"
    assert ag.valuta(m, "0.1.0").stato == "obbligatorio"  # sotto la minima
    assert ag.valuta(m, "0.3.0").stato == "aggiornato" and ag.valuta(m, "0.4.0").stato == "aggiornato"  # mai a una versione più vecchia
    assert ag.valuta(m, "0.3.0", reinstalla=True).stato == "disponibile"  # riparazione: la stessa versione di nuovo
    assert ag.valuta(m, "0.4.0", reinstalla=True).stato == "aggiornato"  # ma mai una più vecchia


def test_un_manifesto_piu_vecchio_dell_ultimo_visto_e_rimandato(chiavi):
    m = _manifesto(chiavi, "0.2.0")["manifesto"]
    with pytest.raises(ag.ErroreAggiornamento) as e:
        ag.valuta(m, "0.1.0", ultima_firma=1_001)
    assert e.value.codice == "manifesto_vecchio"
    assert ag.valuta(m, "0.1.0", ultima_firma=1_000).stato == "disponibile"


# ---------------------------------------------------------------- scaricamento
class Risposta:
    def __init__(self, corpo: bytes, status=200):
        self._f, self.status, self.headers = io.BytesIO(corpo), status, {}

    def read(self, n=-1):
        return self._f.read(n)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Rete:
    """Un `apri` finto che serve un file e ricorda le richieste."""

    def __init__(self, corpo: bytes, ignora_range=False, errore_range=False):
        self.corpo, self.ignora_range, self.errore_range, self.richieste = corpo, ignora_range, errore_range, []

    def __call__(self, richiesta, tempo):
        self.richieste.append(richiesta)
        intest = {k.lower(): v for k, v in richiesta.header_items()}
        if "range" in intest:
            if self.errore_range:
                self.errore_range = False
                raise urllib.error.HTTPError(richiesta.full_url, 416, "x", {}, io.BytesIO())
            if not self.ignora_range:
                inizio = int(intest["range"].split("=")[1].rstrip("-"))
                return Risposta(self.corpo[inizio:], 206)
        return Risposta(self.corpo)


CORPO = bytes(range(256)) * 2000  # 512000 byte
SHA = hashlib.sha256(CORPO).hexdigest()


def _scarica(tmp_path, rete, corpo=CORPO, sha=SHA, **kw):
    s = Servizio("https://pannello.test", "dsk_codice_segreto", apri=rete)
    s.scarica_rilascio("desktop/0.2.0/iyokai-desktop-setup.exe", tmp_path / "setup.exe", len(corpo), sha, **kw)
    return tmp_path / "setup.exe"


def test_scarica_controlla_sha_e_non_manda_mai_il_codice(tmp_path):
    rete = Rete(CORPO)
    avanzi = []
    file = _scarica(tmp_path, rete, avanzamento=lambda a, b: avanzi.append((a, b)))
    assert file.read_bytes() == CORPO and not (tmp_path / "setup.exe.part").exists()
    assert avanzi[-1] == (len(CORPO), len(CORPO))
    for r in rete.richieste:
        assert "authorization" not in {k.lower() for k in dict(r.header_items())}
        assert "dsk_codice_segreto" not in str(r.header_items())
    assert rete.richieste[0].full_url == "https://pannello.test/scarica/desktop/0.2.0/iyokai-desktop-setup.exe"


def test_riprende_da_un_pezzo_rimasto_con_range(tmp_path):
    (tmp_path / "setup.exe.part").write_bytes(CORPO[:100000])
    rete = Rete(CORPO)
    assert _scarica(tmp_path, rete).read_bytes() == CORPO
    assert dict(rete.richieste[0].header_items())["Range"] == "bytes=100000-"


def test_se_il_servizio_ignora_range_si_riparte_da_capo_e_su_416_si_ritenta(tmp_path):
    (tmp_path / "setup.exe.part").write_bytes(CORPO[:100000])
    assert _scarica(tmp_path, Rete(CORPO, ignora_range=True)).read_bytes() == CORPO
    (tmp_path / "setup.exe").unlink()
    (tmp_path / "setup.exe.part").write_bytes(CORPO[:100000])
    assert _scarica(tmp_path, Rete(CORPO, errore_range=True)).read_bytes() == CORPO


def test_sha_sbagliato_dimensione_sbagliata_e_troppi_byte_si_buttano(tmp_path):
    with pytest.raises(ErroreServizio) as e:
        _scarica(tmp_path, Rete(CORPO[:-1] + b"X"))
    assert e.value.codice == "file_non_valido"
    assert not (tmp_path / "setup.exe").exists() and not (tmp_path / "setup.exe.part").exists()
    with pytest.raises(ErroreServizio) as e:
        _scarica(tmp_path, Rete(CORPO + b"altro"))
    assert e.value.codice == "file_non_valido" and not (tmp_path / "setup.exe").exists()
    with pytest.raises(ErroreServizio) as e:
        _scarica(tmp_path, Rete(CORPO[:1000]))
    assert e.value.codice == "file_incompleto" and (tmp_path / "setup.exe.part").exists()  # il pezzo resta: si riprende
    assert not (tmp_path / "setup.exe").exists()


def test_scaricamento_annullato_e_rete_assente(tmp_path):
    fermati = Event()
    fermati.set()
    with pytest.raises(ErroreServizio) as e:
        _scarica(tmp_path, Rete(CORPO), fermati=fermati)
    assert e.value.codice == "annullato" and not (tmp_path / "setup.exe").exists()

    def giu(r, t):
        raise urllib.error.URLError("giù")

    with pytest.raises(ErroreServizio) as e:
        _scarica(tmp_path, giu)
    assert e.value.codice == "rete_non_raggiungibile"


def test_il_percorso_del_download_non_puo_uscire(tmp_path):
    s = Servizio("https://pannello.test", "dsk_x", apri=Rete(CORPO))
    for storto in ("../x/y", "desktop/../../x", "desktop", "a b/c", "http://evil/x"):
        with pytest.raises(AssertionError):
            s.scarica_rilascio(storto, tmp_path / "x", 5, SHA)


# ---------------------------------------------------------------- prepara e installa
def _esito(chiavi, authenticode=False):
    m = _manifesto(chiavi, "0.3.0", contenuto=CORPO, **({"authenticode": True} if authenticode else {}))["manifesto"]
    return ag.valuta(m, "0.2.0")


class ServizioFinto:
    def __init__(self, tmp):
        self.chiamate = []

    def scarica_rilascio(self, percorso, destinazione, dimensione, sha, avanzamento=None, fermati=None):
        self.chiamate.append((percorso, dimensione, sha))
        destinazione.write_bytes(CORPO)


def test_prepara_scarica_e_con_authenticode_controlla_prima_di_consegnare(chiavi, tmp_path):
    s = ServizioFinto(tmp_path)
    percorso = ag.prepara(s, _esito(chiavi), tmp_path)
    assert percorso == tmp_path / "iyokai-desktop-setup.exe" and s.chiamate[0][2] == SHA
    esito = _esito(chiavi, authenticode=True)
    assert esito.authenticode
    with pytest.raises(ag.ErroreAggiornamento) as e:
        ag.prepara(s, esito, tmp_path, firma_exe=lambda p: False)
    assert e.value.codice == "firma_exe_non_valida" and not percorso.exists()  # un file non firmato si butta
    assert ag.prepara(s, esito, tmp_path, firma_exe=lambda p: True).exists()


def test_authenticode_fuori_da_windows_non_vale_e_l_installatore_parte_senza_shell(tmp_path, monkeypatch):
    monkeypatch.setattr(ag.sys, "platform", "linux")
    assert ag.firma_authenticode_valida(tmp_path / "x.exe") is False
    chiamate = []
    ag.avvia_installatore(tmp_path / "setup.exe", lancia=lambda a, **kw: chiamate.append((a, kw)))
    argomenti, kw = chiamate[0]
    assert isinstance(argomenti, list) and argomenti[0] == str(tmp_path / "setup.exe")
    assert {"/VERYSILENT", "/SUPPRESSMSGBOXES", "/CLOSEAPPLICATIONS"} <= set(argomenti)
    assert "shell" not in kw


def test_authenticode_su_windows_usa_powershell_con_argomenti(tmp_path, monkeypatch):
    monkeypatch.setattr(ag.sys, "platform", "win32")
    visti = []

    def finto(args, **kw):
        visti.append((args, kw["env"]))
        return SimpleNamespace(returncode=0, stdout="Valid\n")

    assert ag.firma_authenticode_valida(tmp_path / "a b.exe", lancia=finto)
    args, ambiente = visti[0]
    assert isinstance(args, list) and ambiente["IYOKAI_FILE"] == str(tmp_path / "a b.exe")
    assert not any("a b.exe" in a or "$args" in a for a in args)  # con -Command un argomento in più è codice, e $args resta vuoto
    assert not ag.firma_authenticode_valida(tmp_path / "x.exe", lancia=lambda a, **k: SimpleNamespace(returncode=0, stdout="NotSigned"))


def test_il_codice_degli_aggiornamenti_non_usa_la_shell():
    for nome in ("aggiornamenti.py", "integrita.py", "servizio.py", "libreria.py"):
        albero = ast.parse((RADICE / nome).read_text(encoding="utf-8"))
        for nodo in ast.walk(albero):
            if isinstance(nodo, ast.keyword) and nodo.arg == "shell":
                assert not (isinstance(nodo.value, ast.Constant) and nodo.value.value), nome
            if isinstance(nodo, ast.Attribute) and nodo.attr in ("system", "popen"):
                assert not (isinstance(nodo.value, ast.Name) and nodo.value.id == "os"), nome


# ---------------------------------------------------------------- Programma
class ServizioProgramma:
    def __init__(self, base, codice, *a, risposta=None, **k):
        self.base, self.codice = base, codice

    risposta = None

    def versione(self, canale):
        return self.risposta

    def io(self):
        return {}


def _programma(tmp_path, monkeypatch, chiavi, risposta=None):
    monkeypatch.setattr(ag, "CHIAVE_PUBBLICA", chiavi.pubblica)
    ServizioProgramma.risposta = risposta
    imp = Impostazioni(tmp_path / "cfg", None)
    imp.imposta_servizio("https://pannello.test")
    return libreria.Programma(imp, servizio_di=ServizioProgramma), imp


def test_controlla_aggiornamento_ricorda_l_ultima_firma_vista(tmp_path, monkeypatch, chiavi):
    p, imp = _programma(tmp_path, monkeypatch, chiavi, _manifesto(chiavi, "9.0.0", minima="0.1.0", firmato_il=2_000))
    assert p.controlla_aggiornamento().stato == "disponibile" and imp.ultima_firma_vista() == 2_000
    ServizioProgramma.risposta = _manifesto(chiavi, "8.0.0")  # un manifesto vecchio rimandato dopo
    with pytest.raises(ag.ErroreAggiornamento) as e:
        p.controlla_aggiornamento()
    assert e.value.codice == "manifesto_vecchio"
    imp.imposta_aggiornamenti(canale="prova")
    ServizioProgramma.risposta = _manifesto(chiavi, "9.5.0", canale="prova")
    assert p.controlla_aggiornamento().versione == "9.5.0"
    ServizioProgramma.risposta = _manifesto(chiavi, "9.6.0", canale="stabile")  # il canale chiesto è «prova»
    with pytest.raises(ag.ErroreAggiornamento):
        p.controlla_aggiornamento()


def test_impostazioni_degli_aggiornamenti(tmp_path):
    imp = Impostazioni(tmp_path, None)
    assert imp.aggiornamenti() == {"canale": "stabile", "automatico": True}
    imp.imposta_aggiornamenti(canale="prova", automatico=False)
    assert Impostazioni(tmp_path, None).aggiornamenti() == {"canale": "prova", "automatico": False}
    for storto in ({"canale": "beta"}, {"automatico": "si"}, {"altro": 1}):
        with pytest.raises(ErroreImpostazioni) as e:
            imp.imposta_aggiornamenti(**storto)
        assert e.value.codice == "impostazione_aggiornamenti_non_valida"
    (tmp_path / "impostazioni.json").write_text(json.dumps({"aggiornamenti": {"canale": 5, "automatico": "x"}}))
    assert imp.aggiornamenti() == {"canale": "stabile", "automatico": True}
    imp.segna_firma_vista(2_000)
    imp.segna_firma_vista(1_000)  # mai indietro
    assert imp.ultima_firma_vista() == 2_000 and imp.ultima_firma_vista("prova") == 0


def test_le_intestazioni_di_versione_e_build_arrivano_al_servizio(monkeypatch):
    visti = []

    def apri(richiesta, tempo):
        visti.append(dict(richiesta.header_items()))
        return Risposta(b"{}")

    monkeypatch.setattr(integrita, "_build", "d" * 64)
    Servizio("https://pannello.test", "dsk_x", apri=apri).io()
    Servizio("https://pannello.test", "", apri=apri).versione("stabile")
    for h in visti:
        assert h["X-iyokai-versione"] == integrita.VERSIONE and h["X-iyokai-build"] == "d" * 64


# ---------------------------------------------------------------- integrità
def _installa(tmp_path, chiavi, versione=None):
    """Una cartella installata finta con `integrita.json` firmato (come la lascia `firma_rilascio.py integrita`)."""
    versione = versione or integrita.VERSIONE
    cartella = tmp_path / "inst"
    (cartella / "ffmpeg").mkdir(parents=True)
    (cartella / "iYokaiDesktop.exe").write_bytes(b"programma")
    (cartella / "lib.dll").write_bytes(b"libreria")
    (cartella / "ffmpeg" / "ffmpeg.exe").write_bytes(b"ffmpeg")
    (cartella / "unins000.exe").write_bytes(b"disinstalla")
    installati = firma_rilascio.elenco_installati(cartella)
    assert "unins000.exe" not in installati
    dati = {"versione": versione, "build": firma_rilascio.build_id(installati), "installati": installati}
    firma_rilascio.scrivi_firmato(cartella, "integrita", dati, chiavi)
    return cartella, dati


def test_installazione_integra(tmp_path, chiavi):
    cartella, dati = _installa(tmp_path, chiavi)
    e = integrita.controlla(cartella, chiavi.pubblica, compilato=True)
    assert e.ok and e.motivo == "ok" and e.build == dati["build"] and e.problemi == []


@pytest.mark.parametrize("guasto,atteso", [
    (lambda c: (c / "lib.dll").write_bytes(b"cambiata"), ["lib.dll"]),
    (lambda c: (c / "ffmpeg" / "ffmpeg.exe").unlink(), ["ffmpeg/ffmpeg.exe"]),
    (lambda c: (c / "plugin.dll").write_bytes(b"iniettata"), ["plugin.dll"]),
    (lambda c: (c / "ffmpeg" / "extra.exe").write_bytes(b"x"), ["ffmpeg/extra.exe"]),
])
def test_file_cambiato_tolto_o_in_piu_e_modificata(tmp_path, chiavi, guasto, atteso):
    cartella, _ = _installa(tmp_path, chiavi)
    guasto(cartella)
    e = integrita.controlla(cartella, chiavi.pubblica, compilato=True)
    assert not e.ok and e.motivo == "modificata" and e.problemi == atteso


def test_un_file_che_non_e_un_programma_in_piu_non_dà_problemi(tmp_path, chiavi):
    cartella, _ = _installa(tmp_path, chiavi)
    (cartella / "log.txt").write_text("x")
    (cartella / "profondo").mkdir()
    (cartella / "profondo" / "altro.dll").write_bytes(b"x")  # in fondo all'albero non si guarda: solo accanto al programma e in ffmpeg
    assert integrita.controlla(cartella, chiavi.pubblica, compilato=True).ok


def test_elenco_manomesso_firma_di_un_altro_e_file_mancanti(tmp_path, chiavi):
    cartella, dati = _installa(tmp_path, chiavi)
    # elenco cambiato a mano (lo SHA di un file sostituito): la firma non vale più
    dati2 = json.loads((cartella / "integrita.json").read_text())
    dati2["installati"]["lib.dll"] = hashlib.sha256(b"cambiata").hexdigest()
    dati2["build"] = firma_rilascio.build_id(dati2["installati"])
    (cartella / "integrita.json").write_bytes(ag.canonico(dati2))
    (cartella / "lib.dll").write_bytes(b"cambiata")
    e = integrita.controlla(cartella, chiavi.pubblica, compilato=True)
    assert not e.ok and e.motivo == "integrita_firma_non_valida"
    # firmato con un'altra chiave
    _altra = SimpleNamespace(sign=_chiavi(tmp_path, "k2")[0].sign)
    firma_rilascio.scrivi_firmato(cartella, "integrita", dati2, _altra)
    assert integrita.controlla(cartella, chiavi.pubblica, compilato=True).motivo == "integrita_firma_non_valida"
    # build che non corrisponde all'elenco, versione diversa, file spariti
    dati3 = {**dati2, "build": "0" * 64}
    firma_rilascio.scrivi_firmato(cartella, "integrita", dati3, chiavi)
    assert integrita.controlla(cartella, chiavi.pubblica, compilato=True).motivo == "integrita_storta"
    dati4 = {**dati2, "versione": "9.9.9"}
    firma_rilascio.scrivi_firmato(cartella, "integrita", dati4, chiavi)
    assert integrita.controlla(cartella, chiavi.pubblica, compilato=True).motivo == "integrita_storta"
    (cartella / "integrita.json").unlink()
    assert integrita.controlla(cartella, chiavi.pubblica, compilato=True).motivo == "integrita_mancante"


def test_un_percorso_che_esce_dalla_cartella_e_un_problema(tmp_path, chiavi):
    cartella, dati = _installa(tmp_path, chiavi)
    dati["installati"]["../fuori.exe"] = "a" * 64
    dati["build"] = firma_rilascio.build_id(dati["installati"])
    firma_rilascio.scrivi_firmato(cartella, "integrita", dati, chiavi)
    e = integrita.controlla(cartella, chiavi.pubblica, compilato=True)
    assert not e.ok and "../fuori.exe" in e.problemi


def test_in_sviluppo_o_senza_chiave_nessun_controllo(tmp_path, chiavi):
    cartella, _ = _installa(tmp_path, chiavi)
    (cartella / "lib.dll").write_bytes(b"cambiata")
    assert integrita.controlla(cartella, chiavi.pubblica, compilato=False).motivo == "sviluppo"
    assert integrita.controlla(cartella, "", compilato=True).motivo == "sviluppo"
    assert integrita.controlla(tmp_path / "vuota", chiavi.pubblica, compilato=True).motivo == "integrita_mancante"  # il programma costruito non si salva cancellando il file


def test_installazione_modificata_ferma_il_servizio_ma_non_gli_aggiornamenti(tmp_path, monkeypatch, chiavi):
    p, imp = _programma(tmp_path, monkeypatch, chiavi, _manifesto(chiavi, "9.0.0"))
    imp.salva_codice("dsk_codice")
    monkeypatch.setattr(integrita, "controlla", lambda cartella, *a, **k: integrita.Esito(False, "modificata", problemi=["lib.dll"]))
    assert not p.verifica_installazione().ok
    for chiamata in (p.servizio, lambda: p.collega_a_mano("dsk_x"), lambda: p.accoppia(None, lambda c, s: None, Event())):
        with pytest.raises(ErroreServizio) as e:
            chiamata()
        assert e.value.codice == "installazione_modificata"
    assert integrita.intestazioni().get("X-Iyokai-Build") is None
    assert p.controlla_aggiornamento().stato == "disponibile"  # il modo di ripararla resta aperto


def test_un_controllo_riuscito_imposta_la_build(tmp_path, monkeypatch, chiavi):
    p, _ = _programma(tmp_path, monkeypatch, chiavi)
    monkeypatch.setattr(integrita, "controlla", lambda cartella, *a, **k: integrita.Esito(True, "ok", build="e" * 64))
    monkeypatch.setattr(integrita, "_build", None)
    assert p.verifica_installazione().ok and integrita.intestazioni()["X-Iyokai-Build"] == "e" * 64
    monkeypatch.setattr(integrita, "_build", None)


# ---------------------------------------------------------------- script dell'owner: integrità e rilascio insieme
def test_la_catena_dello_script_e_del_programma(tmp_path, chiavi):
    """L'integrità fatta da `firma_rilascio.py integrita` è quella che il programma accetta."""
    cartella = tmp_path / "dist"
    (cartella / "sub").mkdir(parents=True)
    (cartella / "iYokaiDesktop.exe").write_bytes(b"exe")
    (cartella / "sub" / "a.dll").write_bytes(b"dll")
    dati = {"versione": integrita.VERSIONE}
    installati = firma_rilascio.elenco_installati(cartella)
    dati.update(build=firma_rilascio.build_id(installati), installati=installati)
    firma_rilascio.scrivi_firmato(cartella, "integrita", dati, chiavi)
    assert integrita.controlla(cartella, chiavi.pubblica, compilato=True).ok
    assert set(installati) == {"iYokaiDesktop.exe", "sub/a.dll"}  # i file di integrità non sono nell'elenco
