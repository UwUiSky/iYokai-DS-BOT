"""
tests/test_desktop_gui_incolla.py
=================================
«Incolla in Discord» (#108, D160): si preme solo Ctrl+V, mai Invio; solo con Discord davvero in primo piano; solo su
Windows. I cricchetti leggono il codice: nessun Invio/Return, nessun tasto scritto a caratteri, `SendInput` solo in
`gui/incolla.py`. Non serve PySide6 (`incolla.py` importa solo `windows.py`, che lo vuole: si salta senza).
"""

import ast
import ctypes
import re
from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from desktop.iyokai_desktop.gui import incolla  # noqa: E402
from desktop.iyokai_desktop.gui.incolla import ApiWindows, ErroreIncolla, IncollaInDiscord, Input  # noqa: E402

PACCHETTO = Path(__file__).resolve().parent.parent / "desktop" / "iyokai_desktop"


class ApiFinta:
    def __init__(self, finestre=(77,), primo_piano=(77,)):
        self.finestre, self.primi, self.chiamate = list(finestre), list(primo_piano), []

    def finestre_discord(self):
        return self.finestre

    def porta_in_primo_piano(self, f):
        self.chiamate.append(("primo_piano", f))

    def in_primo_piano(self):
        return self.primi.pop(0) if self.primi else 0

    def premi_ctrl_v(self):
        self.chiamate.append(("ctrl_v",))


def _incolla(api, e_win=True):
    return IncollaInDiscord(api, attendi=lambda s: None, e_win=e_win)


def test_porta_discord_in_primo_piano_e_preme_ctrl_v():
    api = ApiFinta()
    _incolla(api).porta_e_incolla()
    assert api.chiamate == [("primo_piano", 77), ("ctrl_v",)]


def test_aspetta_che_discord_arrivi_in_primo_piano():
    api = ApiFinta(primo_piano=(5, 5, 77))
    _incolla(api).porta_e_incolla()
    assert api.chiamate[-1] == ("ctrl_v",)


def test_se_discord_non_viene_in_primo_piano_non_preme_niente():
    api = ApiFinta(primo_piano=())
    with pytest.raises(ErroreIncolla) as e:
        _incolla(api).porta_e_incolla()
    assert e.value.codice == "discord_non_in_primo_piano" and ("ctrl_v",) not in api.chiamate


def test_senza_discord_o_fuori_da_windows_non_preme_niente():
    api = ApiFinta(finestre=())
    with pytest.raises(ErroreIncolla) as e:
        _incolla(api).porta_e_incolla()
    assert e.value.codice == "discord_non_trovato" and api.chiamate == []
    api = ApiFinta()
    with pytest.raises(ErroreIncolla) as e:
        _incolla(api, e_win=False).porta_e_incolla()
    assert e.value.codice == "solo_windows" and api.chiamate == []


def test_l_input_vero_e_solo_ctrl_v_su_e_giu():
    ricevuti = []

    def invia(n, eventi, misura):
        assert misura == ctypes.sizeof(Input)
        ricevuti.extend((e.tipo, e.dati.tasto.wVk, e.dati.tasto.dwFlags, e.dati.tasto.wScan) for e in eventi[:n])
        return n

    ApiWindows(invia=invia).premi_ctrl_v()
    assert ricevuti == [(1, 0x11, 0, 0), (1, 0x56, 0, 0), (1, 0x56, 2, 0), (1, 0x11, 2, 0)]
    assert not {t[1] for t in ricevuti} & {0x0D, 0x0A, 0x1B}  # mai Invio, a capo o Esc
    assert {t[2] for t in ricevuti} <= {0, 2}  # niente KEYEVENTF_UNICODE (0x4): non si scrive testo


def test_misura_dell_input_come_windows():
    assert ctypes.sizeof(Input) == (40 if ctypes.sizeof(ctypes.c_size_t) == 8 else 28)


def test_input_rifiutato_da_windows_e_un_errore():
    with pytest.raises(ErroreIncolla):
        ApiWindows(invia=lambda n, e, m: 0).premi_ctrl_v()


# ------------------------------------------------------------ cricchetti sul codice
def test_cricchetto_incolla_non_invia_mai():
    """Nel file non c'è niente che possa premere Invio o scrivere a caratteri: solo i codici di Ctrl e V."""
    albero = ast.parse((PACCHETTO / "gui" / "incolla.py").read_text(encoding="utf-8"))
    for nodo in ast.walk(albero):
        if isinstance(nodo, ast.Constant) and isinstance(nodo.value, int) and not isinstance(nodo.value, bool):
            assert nodo.value not in (0x0D, 0x0A, 0x1B, 0x6C), f"riga {nodo.lineno}: codice di Invio/a capo/Esc"
        if isinstance(nodo, ast.Constant) and isinstance(nodo.value, str):
            assert "\n" not in nodo.value and "\r" not in nodo.value or nodo is albero.body[0].value, f"riga {nodo.lineno}: a capo in un testo"
        nome = nodo.id if isinstance(nodo, ast.Name) else nodo.attr if isinstance(nodo, ast.Attribute) else ""
        assert not re.search(r"RETURN|ENTER|Return|Enter|KEYEVENTF_UNICODE|KEYEVENTF_SCANCODE|keybd_event|mouse_event|GetAsyncKeyState|SetWindowsHookEx", nome), f"riga {nodo.lineno}: {nome}"
    assert incola_solo_ctrl_v()


def incola_solo_ctrl_v() -> bool:
    return {incolla.VK_CONTROL, incolla.VK_V} == {0x11, 0x56}


def test_cricchetto_send_input_solo_in_incolla():
    """`SendInput` esiste in un solo file; gli altri restano senza (il cricchetto sulla tastiera di DK1 vale per tutti)."""
    con = [f.name for f in sorted(PACCHETTO.rglob("*.py")) if "SendInput" in f.read_text(encoding="utf-8")]
    assert con == ["incolla.py"]


def test_cricchetto_chi_preme_e_chiamato_solo_da_programma_dopo_il_flag():
    """`porta_e_incolla()` si chiama in un solo punto fuori da incolla.py, e quel punto è dopo il controllo del flag."""
    punti = []
    for f in sorted(PACCHETTO.rglob("*.py")):
        if f.name == "incolla.py":
            continue
        for nodo in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Attribute) and nodo.func.attr == "porta_e_incolla":
                punti.append(f.name)
    assert punti == ["libreria.py"]
    sorgente = (PACCHETTO / "libreria.py").read_text(encoding="utf-8")
    corpo = sorgente[sorgente.index("def incolla_in_discord"):]
    assert corpo.index('flag("incolla_discord")') < corpo.index("incollatore.porta_e_incolla()")
