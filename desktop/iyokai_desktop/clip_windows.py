"""
desktop/iyokai_desktop/clip_windows.py
======================================
La parte delle clip che è solo di Windows, dietro un controllo della piattaforma: il nome del processo della finestra in
primo piano (solo il nome del file, mai il titolo della finestra né il percorso) per riconoscere il gioco, e se quella finestra
copre tutto lo schermo (i momenti salienti non aprono l'editor sopra un gioco). Altrove ritorna None / False.
Funzioni coperte: SPEC D.14
"""

from __future__ import annotations

import ctypes
import sys

from . import nativo
from .clip import GIOCO_PREDEFINITO, nome_cartella_gioco

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
MONITOR_DEFAULTTONEAREST = 2


class _Rettangolo(ctypes.Structure):
    _fields_ = [("sinistra", ctypes.c_long), ("alto", ctypes.c_long), ("destra", ctypes.c_long), ("basso", ctypes.c_long)]


class _InfoMonitor(ctypes.Structure):
    _fields_ = [("dimensione", ctypes.c_ulong), ("monitor", _Rettangolo), ("lavoro", _Rettangolo), ("segni", ctypes.c_ulong)]


def e_windows(piattaforma: str | None = None) -> bool:
    return (piattaforma or sys.platform).startswith("win")


class _Api:
    """Le chiamate di Windows che servono (si sostituiscono nelle prove)."""

    def __init__(self) -> None:
        self.user32, self.kernel32 = ctypes.windll.user32, ctypes.windll.kernel32  # type: ignore[attr-defined]

    def finestra(self) -> int:
        return int(self.user32.GetForegroundWindow() or 0)

    def processo_della_finestra(self, hwnd: int) -> int:
        numero = ctypes.c_ulong(0)
        self.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(numero))
        return int(numero.value)

    def a_schermo_intero(self, hwnd: int) -> bool:
        """La finestra copre tutto il monitor su cui sta (un gioco a schermo intero o senza bordi)."""
        self.user32.MonitorFromWindow.restype = ctypes.c_void_p
        self.user32.MonitorFromWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        self.user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(_InfoMonitor)]
        self.user32.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(_Rettangolo)]
        finestra, info = _Rettangolo(), _InfoMonitor()
        info.dimensione = ctypes.sizeof(_InfoMonitor)
        if not self.user32.GetWindowRect(hwnd, ctypes.byref(finestra)):
            return False
        schermo = self.user32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
        if not schermo or not self.user32.GetMonitorInfoW(schermo, ctypes.byref(info)):
            return False
        m = info.monitor
        return finestra.sinistra <= m.sinistra and finestra.alto <= m.alto and finestra.destra >= m.destra and finestra.basso >= m.basso

    def nome_del_processo(self, pid: int) -> str | None:
        mano = self.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not mano:
            return None
        try:
            spazio = ctypes.create_unicode_buffer(1024)
            lunghezza = ctypes.c_ulong(1024)
            if not self.kernel32.QueryFullProcessImageNameW(mano, 0, spazio, ctypes.byref(lunghezza)):
                return None
            return spazio.value
        finally:
            self.kernel32.CloseHandle(mano)


def finestra_in_primo_piano(api=None, e_win: bool | None = None) -> int | None:
    """Il numero della finestra in primo piano (serve alla cattura di una finestra); None altrove o se non c'è."""
    if not (e_windows() if e_win is None else e_win):
        return None
    try:
        return (api or _Api()).finestra() or None
    except (OSError, AttributeError):
        return None


def processo_in_primo_piano(api=None, e_win: bool | None = None) -> str | None:
    """Il nome del file del programma in primo piano («Game.exe»), solo quello. None altrove o se Windows non lo dà."""
    if not (e_windows() if e_win is None else e_win):
        return None
    try:
        api = api or _Api()
        hwnd = api.finestra()
        if not hwnd:
            return None
        percorso = api.nome_del_processo(api.processo_della_finestra(hwnd))
    except (OSError, AttributeError):
        return None
    return percorso.replace("\\", "/").rsplit("/", 1)[-1] if percorso else None


def gioco_a_schermo_intero(api=None, e_win: bool | None = None) -> bool:
    """
    C'è in primo piano un programma (non il desktop né la barra di Windows) che copre tutto lo schermo? Serve ai momenti
    salienti: sopra un gioco si segna soltanto, l'editor si apre dopo. Altrove, o se Windows non risponde, False.
    """
    if not (e_windows() if e_win is None else e_win):
        return False
    try:
        api = api or _Api()
        hwnd = api.finestra()
        if not hwnd or not api.a_schermo_intero(hwnd):
            return False
        nome = api.nome_del_processo(api.processo_della_finestra(hwnd))
    except (OSError, AttributeError):
        return False
    return nome_cartella_gioco(nome) != GIOCO_PREDEFINITO


nativo.usa_su_windows(globals(), "_Api")
