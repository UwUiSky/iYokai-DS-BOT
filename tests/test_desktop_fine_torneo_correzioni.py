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
