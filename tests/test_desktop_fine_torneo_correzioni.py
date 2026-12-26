"""
tests/test_desktop_fine_torneo_correzioni.py
============================================
Fine del torneo con l'AC (#179, D197): riavvio finale con shutdown.exe di System32, rapporto della pulizia salvato e rimandato.
Funzioni coperte: SPEC D.19 (#179, D197)
"""

from types import SimpleNamespace

import pytest

from desktop.iyokai_desktop import ac_avvio as A
from desktop.iyokai_desktop.servizio import ErroreServizio
from desktop.iyokai_desktop.tornei_flusso import Flusso
from desktop.iyokai_desktop.tornei_rapporti import Archivio


def test_il_riavvio_finale_usa_shutdown_con_il_percorso_assoluto(monkeypatch):
    monkeypatch.setattr("sys.platform", "win32")
    chiamate = []
    A.riavvia_windows(esegui=lambda cmd, **kw: chiamate.append((cmd, kw)) or SimpleNamespace(returncode=0), percorso="C:\\Windows\\System32\\shutdown.exe")
    cmd, kw = chiamate[0]
    assert cmd[0] == "C:\\Windows\\System32\\shutdown.exe" and "/r" in cmd and "/f" not in cmd and not kw.get("shell")


def test_se_shutdown_fallisce_l_errore_e_chiaro(monkeypatch):
    monkeypatch.setattr("sys.platform", "win32")
    with pytest.raises(A.ErroreAc) as e:
        A.riavvia_windows(esegui=lambda *a, **k: SimpleNamespace(returncode=1), percorso="x")
    assert e.value.codice == "riavvio_non_partito"


def test_il_rapporto_non_arrivato_si_salva_su_disco_e_si_rimanda(tmp_path):
    arch = Archivio(cartella=lambda: tmp_path)
    arch.salva(5, "RIGHE\nFIRMA")
    nuovo = Archivio(cartella=lambda: tmp_path)           # un altro avvio del programma
    assert nuovo.pendenti() == {5: "RIGHE\nFIRMA"}

    inviati = []

    class Srv:
        def _chiama(self, metodo, url, corpo=None):
            inviati.append((url, corpo))

    f = Flusso(SimpleNamespace(disponibile=False), lambda: 1000.0, servizio_di=lambda: Srv(), rapporti=nuovo)
    assert f.rimanda_rapporti() == 1 and inviati == [("/api/ac/pulizia", {"torneo": 5, "risposta": "RIGHE\nFIRMA"})]
    assert nuovo.pendenti() == {} and list(tmp_path.iterdir()) == []


def test_con_la_rete_assente_il_rapporto_resta(tmp_path):
    arch = Archivio(cartella=lambda: tmp_path)
    arch.salva(5, "x")

    class Srv:
        def _chiama(self, *a, **k):
            raise ErroreServizio("rete_non_raggiungibile")

    f = Flusso(SimpleNamespace(disponibile=False), lambda: 1000.0, servizio_di=lambda: Srv(), rapporti=arch)
    assert f.rimanda_rapporti() == 0 and arch.pendenti() == {5: "x"}


def test_un_file_strano_nella_cartella_dei_rapporti_si_ignora(tmp_path):
    (tmp_path / "abc.rapporto").write_text("x")
    (tmp_path / "7.rapporto.tmp").write_text("x")
    assert Archivio(cartella=lambda: tmp_path).pendenti() == {}


# ---------------------------------------------------------------- da elevati niente scritture nella cartella dell'utente (voce 6)
def test_da_elevati_la_registrazione_sta_nella_cartella_sicura(tmp_path, monkeypatch):
    from desktop.iyokai_desktop import cartella_sicura, tornei_elevazione
    from desktop.iyokai_desktop.tornei import Tornei

    sicura = tmp_path / "sicura"
    utente = tmp_path / "utente"
    t = Tornei.__new__(Tornei)
    t.p = SimpleNamespace(clip_base_buffer=lambda: utente)
    monkeypatch.setattr(tornei_elevazione, "e_windows", lambda *a: True)
    monkeypatch.setattr(cartella_sicura, "cartella_dati", lambda nome, api=None: sicura / nome)
    monkeypatch.setattr(tornei_elevazione, "e_amministratore", lambda *a, **k: True)
    assert t._base_sessioni() == sicura / "sessioni"
    monkeypatch.setattr(tornei_elevazione, "e_amministratore", lambda *a, **k: False)
    assert t._base_sessioni() == utente


def test_nessun_percorso_dell_utente_nella_registrazione_elevata():
    """Archivio dei match e sessioni non chiedono mai `clip_base_buffer` da soli: passano da `_base_sessioni`."""
    from pathlib import Path

    testo = (Path(__file__).resolve().parents[1] / "desktop" / "iyokai_desktop" / "tornei.py").read_text(encoding="utf-8")
    assert testo.count("clip_base_buffer()") == 1  # solo dentro `_base_sessioni`


# ---------------------------------------------------------------- cartelle sicure: collegamenti e cancellazione (voce 7)
def _api_su_disco(base, sddl_di=None):
    from pathlib import Path as P

    from desktop.iyokai_desktop import cartella_sicura as C

    class Api:
        def programdata(self):
            return base

        def system32(self):
            return P("C:/Windows/System32")

        def crea(self, percorso, sddl):
            percorso.mkdir()

        def leggi_sddl(self, percorso):
            return (sddl_di or {}).get(percorso, C.SDDL_SICURO)

    return Api()


def test_la_lettura_dei_permessi_non_segue_i_collegamenti():
    from pathlib import Path

    testo = (Path(__file__).resolve().parents[1] / "desktop" / "iyokai_desktop" / "cartella_sicura.py").read_text(encoding="utf-8")
    corpo = testo.split("def leggi_sddl", 1)[1].split("def _assicura", 1)[0]
    assert "0x00200000" in corpo and "FILE_ATTRIBUTE_REPARSE_POINT" in corpo and "GetSecurityInfo" in corpo
    assert "GetNamedSecurityInfoW" not in corpo  # quella segue il percorso


def test_non_si_cancella_se_un_livello_non_e_sicuro(tmp_path):
    from desktop.iyokai_desktop import cartella_sicura as C

    ac = tmp_path / "iYokai" / "AC"
    (ac / "pacchetto" / "x").mkdir(parents=True)
    (ac / "pacchetto" / "x" / "f.bin").write_text("1")
    api = _api_su_disco(tmp_path, {ac: "O:BUD:(A;;FA;;;WD)"})   # la cartella AC è di tutti
    C.togli_cartelle_di_lavoro(api)
    assert (ac / "pacchetto" / "x" / "f.bin").exists()


def test_se_tutto_e_sicuro_si_cancella(tmp_path):
    from desktop.iyokai_desktop import cartella_sicura as C

    ac = tmp_path / "iYokai" / "AC"
    (ac / "ffmpeg").mkdir(parents=True)
    (ac / "ffmpeg" / "ffmpeg.exe").write_text("1")
    C.togli_cartelle_di_lavoro(_api_su_disco(tmp_path))
    assert not (ac / "ffmpeg").exists()


def test_cancellando_un_collegamento_il_contenuto_dell_utente_resta(tmp_path):
    import os

    from desktop.iyokai_desktop import cartella_sicura as C

    utente = tmp_path / "utente"
    utente.mkdir()
    (utente / "prezioso.txt").write_text("1")
    ac = tmp_path / "iYokai" / "AC"
    (ac / "pacchetto").mkdir(parents=True)
    os.symlink(utente, ac / "pacchetto" / "giunzione", target_is_directory=True)
    C.togli_cartelle_di_lavoro(_api_su_disco(tmp_path))
    assert (utente / "prezioso.txt").exists() and not (ac / "pacchetto").exists()


# ---------------------------------------------------------------- l'installatore non si scambia tra controllo e runas (voce 8)
def test_l_installatore_si_ricontrolla_da_un_handle_tenuto_aperto(tmp_path):
    import hashlib

    from desktop.iyokai_desktop import aggiornamenti as ag

    f = tmp_path / "setup.exe"
    f.write_bytes(b"installatore")
    sha = hashlib.sha256(b"installatore").hexdigest()
    with ag.tieni_bloccato(f, sha) as aperto:
        assert aperto.read() == b"installatore"
    f.write_bytes(b"scambiato")                       # scambio prima del lancio
    with pytest.raises(ag.ErroreAggiornamento) as e, ag.tieni_bloccato(f, sha):
        pass
    assert e.value.codice == "installatore_modificato"


def test_senza_sha_atteso_l_installatore_non_parte(tmp_path):
    from desktop.iyokai_desktop import aggiornamenti as ag

    f = tmp_path / "x.exe"
    f.write_bytes(b"1")
    with pytest.raises(ag.ErroreAggiornamento) as e, ag.tieni_bloccato(f):
        pass
    assert e.value.codice == "installatore_non_verificato"


def test_il_lancio_runas_sta_dentro_il_blocco(monkeypatch, tmp_path):
    from desktop.iyokai_desktop import aggiornamenti as ag

    monkeypatch.setattr(ag.sys, "platform", "win32")
    eventi = []

    from contextlib import contextmanager

    @contextmanager
    def blocco(p, sha):
        eventi.append("blocca")
        yield
        eventi.append("sblocca")

    monkeypatch.setattr(ag.tornei_elevazione, "esegui_da_amministratore", lambda *a: eventi.append("runas") or True)
    ag.avvia_installatore(tmp_path / "s.exe", blocca=blocco)
    assert eventi == ["blocca", "runas", "sblocca"]


# ---------------------------------------------------------------- tasklist (voce 9)
def test_tasklist_si_lancia_con_il_percorso_assoluto_di_system32(monkeypatch):
    from desktop.iyokai_desktop import cartella_sicura, tornei_elevazione

    monkeypatch.setattr(tornei_elevazione, "e_windows", lambda *a: True)
    monkeypatch.setattr(cartella_sicura, "percorso_tasklist", lambda api=None: "C:\\Windows\\System32\\tasklist.exe")
    visti = []

    def esegui(cmd, **kw):
        visti.append(cmd)
        return SimpleNamespace(stdout='"cs2.exe","4321","Console","1","1 K"\n')

    monkeypatch.setattr(tornei_elevazione.subprocess, "run", esegui)
    assert tornei_elevazione.pid_del_gioco("CS2") == 4321
    assert visti[0][0] == "C:\\Windows\\System32\\tasklist.exe"
