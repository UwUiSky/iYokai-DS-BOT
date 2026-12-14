"""
tests/test_desktop_vecchia_installazione.py
===========================================
La vecchia installazione per utente la toglie solo il programma non elevato, senza seguire collegamenti (#179, D198).
Funzioni coperte: SPEC D.20 (#179, D198)
"""

import os
from pathlib import Path

from desktop.iyokai_desktop import vecchia_installazione as V


class Reg:
    def __init__(self, run=None):
        self.run, self.tolta, self.scritto = run, False, None

    def leggi_run(self):
        return self.run

    def scrivi_run(self, v):
        self.scritto = v

    def togli_disinstallazione(self):
        self.tolta = True


def _vecchia(base: Path, con_unins=True) -> Path:
    v = base / "Programs" / "iYokai Desktop"
    (v / "sotto").mkdir(parents=True)
    (v / "iYokai.exe").write_bytes(b"x")
    (v / "sotto" / "a.dll").write_bytes(b"x")
    if con_unins:
        (v / "unins000.exe").write_bytes(b"x")
    return v


def _togli(base, attuale, reg, admin=False):
    return V.togli_la_vecchia(str(base), attuale, admin, reg, piattaforma="win32")


def test_toglie_la_vecchia_cartella_e_la_voce_di_disinstallazione(tmp_path):
    v = _vecchia(tmp_path)
    nuova = tmp_path / "Programmi" / "iYokai"
    nuova.mkdir(parents=True)
    reg = Reg(run=f'"{v}\\iYokai.exe" gui --nascosto')
    assert _togli(tmp_path, nuova, reg) is True
    assert not v.exists() and reg.tolta
    assert reg.scritto and "Programmi" in reg.scritto  # «Avvia con Windows» passa al programma nuovo


def test_da_elevati_non_tocca_niente(tmp_path):
    v = _vecchia(tmp_path)
    reg = Reg()
    assert _togli(tmp_path, tmp_path / "nuova", reg, admin=True) is False
    assert v.exists() and not reg.tolta


def test_una_cartella_che_non_e_quella_di_iyokai_resta(tmp_path):
    v = _vecchia(tmp_path, con_unins=False)
    reg = Reg()
    assert _togli(tmp_path, tmp_path / "nuova", reg) is False
    assert v.exists() and not reg.tolta


def test_un_collegamento_al_posto_della_cartella_non_si_segue(tmp_path):
    bersaglio = _vecchia(tmp_path / "altro")
    (tmp_path / "Programs").mkdir()
    (tmp_path / "Programs" / "iYokai Desktop").symlink_to(bersaglio, target_is_directory=True)
    assert _togli(tmp_path, tmp_path / "nuova", Reg()) is False
    assert (bersaglio / "unins000.exe").exists()


def test_un_collegamento_dentro_la_cartella_si_toglie_ma_il_contenuto_resta(tmp_path):
    v = _vecchia(tmp_path)
    fuori = tmp_path / "preziosa"
    fuori.mkdir()
    (fuori / "dato.txt").write_text("x")
    os.symlink(fuori, v / "sotto" / "giunzione", target_is_directory=True)
    assert _togli(tmp_path, tmp_path / "nuova", Reg()) is True
    assert not v.exists() and (fuori / "dato.txt").exists()


def test_fuori_da_windows_non_fa_niente(tmp_path):
    v = _vecchia(tmp_path)
    assert V.togli_la_vecchia(str(tmp_path), tmp_path / "n", False, Reg(), piattaforma="linux") is False
    assert v.exists()
