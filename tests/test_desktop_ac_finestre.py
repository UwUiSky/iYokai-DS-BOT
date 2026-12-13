"""
tests/test_desktop_ac_finestre.py
=================================
L'inventario delle finestre per `OVERLAY` (D197, voce 5 di TR1): solo ciò che sta sopra il gioco, flag giuste, cattura di prova solo se copre,
impostazioni di Discord lette senza segreti; la struttura è quella fissa di `ac_overlay`. Con un'API Windows finta.
"""

import struct

from desktop.iyokai_desktop import ac_finestre as F
from desktop.iyokai_desktop import ac_overlay as O


def fin(hwnd, pid, exe, rect, z, **kw):
    base = {"hwnd": hwnd, "pid": pid, "exe": exe, "classe": "Classe", "rect": rect, "visibile": True, "topmost": False, "trasparente": False, "affinita": 0, "z": z}
    base.update(kw)
    return base


class ApiFinta:
    def __init__(self, finestre, catture=None, cartella=None):
        self._f, self.catture, self._c, self.catturate = finestre, catture or {}, cartella, []

    def finestre(self):
        return self._f

    def cattura(self, hwnd):
        self.catturate.append(hwnd)
        return self.catture.get(hwnd, O.CATTURA_CONTENUTO)

    def cartella_discord(self):
        return self._c


GIOCO = fin(1, 100, r"C:\Giochi\cs2.exe", (0, 0, 1920, 1080), z=5)


def _lette(dati):
    """Il numero di finestre scritto nella testa della struttura (campo 4)."""
    return struct.unpack_from("<IIIIIIi", dati)[3]


def test_il_gioco_si_trova_dal_nome_e_serve_il_gioco():
    assert F.trova_gioco([GIOCO, fin(2, 9, "notepad.exe", (0, 0, 10, 10), 1)], "CS2")["pid"] == 100
    assert F.trova_gioco([GIOCO], "xx") is None and F.trova_gioco([fin(2, 9, "a.exe", (0, 0, 1, 1), 1)], "Counter Strike") is None
    assert F.inventario(ApiFinta([fin(2, 9, "notepad.exe", (0, 0, 10, 10), 1)]), "CS2") is None  # gioco non in vista: niente da dire


def test_solo_le_finestre_sopra_il_gioco_con_i_loro_flag():
    sopra = fin(2, 200, r"C:\x\overlay.exe", (0, 0, 960, 1080), z=1, topmost=True, trasparente=True, affinita=0x11)
    sotto = fin(3, 300, "altro.exe", (0, 0, 1920, 1080), z=9, topmost=True)
    innocua = fin(4, 400, "chat.exe", (3000, 0, 3100, 100), z=2)  # sopra ma lontana dal gioco e senza flag
    mio = fin(5, 500, "iyokai.exe", (0, 0, 1920, 1080), z=0, topmost=True)
    api = ApiFinta([sotto, GIOCO, sopra, innocua, mio], catture={2: O.CATTURA_NERA})
    r = F.inventario(api, "CS2", pid_proprio=500)
    assert r["pid_gioco"] == 100 and _lette(r["dati"]) == 1 and api.catturate == [2]
    assert len(r["dati"]) == O.DIMENSIONE
    # la finestra nel buffer: hwnd, pid, flags, affinità, copre, cattura
    inizio = 28 + 8 + O.IMPOSTAZIONI_MAX * 100 + 4
    hwnd, pid, flags, aff, copre, cattura = struct.unpack_from("<QIIIIi", r["dati"], inizio)
    assert (hwnd, pid, aff, copre, cattura) == (2, 200, 0x11, 50, O.CATTURA_NERA)
    assert flags == O.F_ESCLUSA_CATTURA | O.F_COPRE_GIOCO | O.F_TRASPARENTE | O.F_IN_PRIMO_PIANO


def test_la_cattura_di_prova_solo_se_la_finestra_copre_abbastanza():
    piccola = fin(2, 200, "o.exe", (0, 0, 100, 100), z=1, topmost=True)  # copre meno del 5%
    api = ApiFinta([GIOCO, piccola])
    r = F.inventario(api, "CS2")
    assert _lette(r["dati"]) == 1 and api.catturate == []


def test_finestre_nascoste_non_contano():
    api = ApiFinta([GIOCO, fin(2, 200, "o.exe", (0, 0, 1920, 1080), z=1, topmost=True, visibile=False)])
    assert _lette(F.inventario(api, "CS2")["dati"]) == 0


def test_la_copertura():
    assert F.percentuale_coperta((0, 0, 100, 100), (0, 0, 50, 100)) == 50
    assert F.percentuale_coperta((0, 0, 100, 100), (200, 200, 300, 300)) == 0 and F.percentuale_coperta((0, 0, 0, 0), (0, 0, 5, 5)) == 0


def test_impostazioni_di_discord_solo_overlay_e_valori_semplici(tmp_path):
    (tmp_path / "settings.json").write_text('{"OVERLAY": true, "overlayScale": 1.5, "token": "segreto", "overlay_nome": "x", "overlayLista": [1], "tema": "scuro"}')
    voci, lette = F.impostazioni_overlay(tmp_path)
    assert lette and {v["chiave"]: (v["valore"], v["tipo"]) for v in voci} == {
        "OVERLAY": ("true", O.TIPO_BOOLEANO), "overlayScale": ("1.5", O.TIPO_NUMERO), "overlay_nome": ("x", O.TIPO_TESTO), "overlayLista": ("", O.TIPO_ALTRO)}
    assert F.impostazioni_overlay(tmp_path / "manca") == ([], False) and F.impostazioni_overlay(None) == ([], False)
    (tmp_path / "settings.json").write_text("non json")
    assert F.impostazioni_overlay(tmp_path) == ([], False)
