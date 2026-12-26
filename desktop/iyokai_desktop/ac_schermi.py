"""
desktop/iyokai_desktop/ac_schermi.py
====================================
Come rispondono i monitor sul canale DDC/CI per il servizio iYokai AC (D235). Un «fuser» che unisce l'immagine di un secondo PC può
rispondere al posto del monitor: il server confronta la risposta con quella degli altri monitor dello stesso modello. Il servizio sta
nella sessione 0 e non vede gli schermi, perciò li legge il Desktop in modalità torneo. SOLO lettura: capacità e codice C8h, mai un
comando che cambia qualcosa. Escono solo il modello, un'impronta e un numero, nella struttura fissa `IYAC_SCHERMI`
(`pezzi_analisi.h`), controllata dal servizio. Un monitor che non risponde (DDC spento, dock, KVM) non si manda: non è una colpa.
Le regole sono pure e provate ovunque; `collegati()` e `raccogli()` girano solo su Windows.
Funzioni coperte: SPEC D.19 (#187, D235)
"""

from __future__ import annotations

import ctypes
import re
import struct
import sys
import time

from . import nativo
from .ac_input import fnv

MAGIC = 0x31484353               # "SCH1"
SCHERMI_MAX = 8
TETTO_S = 20.0                   # oltre, i monitor che restano non si leggono
VCP_CONTROLLORE = 0xC8
CAPACITA_MAX = 16_384
ATTIVO = 0x1                     # DISPLAY_DEVICE_ACTIVE
CON_INTERFACCIA = 0x1            # EDD_GET_DEVICE_INTERFACE_NAME

_TESTA = struct.Struct("<3I")    # magic dimensione n
_VOCE = struct.Struct("<8s2I")   # modello modelloDdc controllore
DIMENSIONE = _TESTA.size + SCHERMI_MAX * _VOCE.size

_ID = re.compile(r"DISPLAY#([A-Z]{3}[0-9A-F]{4})#", re.IGNORECASE)
_MODELLO_DDC = re.compile(rb"model\s*\(([^()]{1,64})\)", re.IGNORECASE)


def modello_da_id(ident: str) -> str | None:
    """«GSM5B7F» dall'ID del dispositivo di Windows (`\\\\?\\DISPLAY#GSM5B7F#...`)."""
    trovato = _ID.search(ident)
    return trovato.group(1).upper() if trovato else None


def voce(ident: str, capacita: bytes | None, controllore: int | None) -> tuple[str, int, int] | None:
    """Una riga per il servizio, o None se il monitor non ha detto niente di utile."""
    modello = modello_da_id(ident)
    trovato = _MODELLO_DDC.search(capacita or b"")
    nome = trovato.group(1).strip().lower() if trovato else b""
    impronta = (fnv(nome) or 1) if nome else 0
    numero = (controllore or 0) & 0xFF
    return (modello, impronta, numero) if modello and (impronta or numero) else None


def impacchetta(voci: list[tuple[str, int, int]]) -> bytes:
    """La struttura fissa `IYAC_SCHERMI` (little endian): le voci non usate restano a zero."""
    voci = voci[:SCHERMI_MAX]
    corpo = b"".join(_VOCE.pack(m.encode("ascii"), impronta, numero) for m, impronta, numero in voci)
    return _TESTA.pack(MAGIC, DIMENSIONE, len(voci)) + corpo.ljust(SCHERMI_MAX * _VOCE.size, b"\0")


def collegati() -> tuple[str, ...]:
    """Gli ID degli schermi accesi. Veloce: chiede a Windows, non ai monitor. Solo Windows."""
    return tuple(sorted(i for _, identi in _Windows().schermi() for i in identi))


def raccogli() -> bytes:
    """Una lettura del DDC di ogni monitor. Può durare secondi: si chiama in un filo a parte. Solo Windows."""
    return impacchetta(_Windows().leggi())


class _Windows:
    """user32 per l'elenco degli schermi, dxva2 per le due letture DDC."""

    def __init__(self) -> None:
        if sys.platform != "win32":
            raise OSError("solo Windows")
        from ctypes import wintypes as w

        class DISPLAY_DEVICEW(ctypes.Structure):
            _fields_ = [("cb", w.DWORD), ("DeviceName", w.WCHAR * 32), ("DeviceString", w.WCHAR * 128), ("StateFlags", w.DWORD),
                        ("DeviceID", w.WCHAR * 128), ("DeviceKey", w.WCHAR * 128)]

        class MONITORINFOEXW(ctypes.Structure):
            _fields_ = [("cbSize", w.DWORD), ("rcMonitor", w.RECT), ("rcWork", w.RECT), ("dwFlags", w.DWORD), ("szDevice", w.WCHAR * 32)]

        class PHYSICAL_MONITOR(ctypes.Structure):
            _pack_ = 1
            _layout_ = "ms"
            _fields_ = [("hPhysicalMonitor", w.HANDLE), ("szDescription", w.WCHAR * 128)]

        self.w, self.Dispositivo, self.Info, self.Fisico = w, DISPLAY_DEVICEW, MONITORINFOEXW, PHYSICAL_MONITOR
        self.user32 = ctypes.WinDLL("user32", use_last_error=True)
        self.dxva2 = ctypes.WinDLL("dxva2", use_last_error=True)
        self.PROC = ctypes.WINFUNCTYPE(w.BOOL, w.HMONITOR, w.HDC, ctypes.POINTER(w.RECT), w.LPARAM)
        pd = ctypes.POINTER(w.DWORD)
        for f, argomenti in (
            (self.user32.EnumDisplayMonitors, [w.HDC, ctypes.POINTER(w.RECT), self.PROC, w.LPARAM]),
            (self.user32.GetMonitorInfoW, [w.HMONITOR, ctypes.POINTER(MONITORINFOEXW)]),
            (self.user32.EnumDisplayDevicesW, [w.LPCWSTR, w.DWORD, ctypes.POINTER(DISPLAY_DEVICEW), w.DWORD]),
            (self.dxva2.GetNumberOfPhysicalMonitorsFromHMONITOR, [w.HMONITOR, pd]),
            (self.dxva2.GetPhysicalMonitorsFromHMONITOR, [w.HMONITOR, w.DWORD, ctypes.POINTER(PHYSICAL_MONITOR)]),
            (self.dxva2.DestroyPhysicalMonitor, [w.HANDLE]),
            (self.dxva2.GetCapabilitiesStringLength, [w.HANDLE, pd]),
            (self.dxva2.CapabilitiesRequestAndCapabilitiesReply, [w.HANDLE, ctypes.c_char_p, w.DWORD]),
            (self.dxva2.GetVCPFeatureAndVCPFeatureReply, [w.HANDLE, w.BYTE, ctypes.c_void_p, pd, pd]),
        ):
            f.argtypes, f.restype = argomenti, w.BOOL

    def schermi(self) -> list[tuple[int, list[str]]]:
        """(HMONITOR, ID dei monitor accesi su quello schermo): più di uno se l'immagine è duplicata."""
        maniglie: list[int] = []

        def aggiungi(h, _dc, _rett, _dato):
            maniglie.append(h)
            return 1

        self.user32.EnumDisplayMonitors(None, None, self.PROC(aggiungi), 0)
        uscita = []
        for h in maniglie:
            info = self.Info(cbSize=ctypes.sizeof(self.Info))
            if not self.user32.GetMonitorInfoW(h, ctypes.byref(info)):
                continue
            identi, i = [], 0
            while i < 32:
                d = self.Dispositivo(cb=ctypes.sizeof(self.Dispositivo))
                if not self.user32.EnumDisplayDevicesW(info.szDevice, i, ctypes.byref(d), CON_INTERFACCIA):
                    break
                if d.StateFlags & ATTIVO:
                    identi.append(d.DeviceID)
                i += 1
            uscita.append((h, identi))
        return uscita

    def _ddc(self, h) -> tuple[bytes | None, int | None]:
        w, n = self.w, self.w.DWORD(0)
        capacita = None
        if self.dxva2.GetCapabilitiesStringLength(h, ctypes.byref(n)) and 0 < n.value <= CAPACITA_MAX:
            buf = ctypes.create_string_buffer(n.value)
            if self.dxva2.CapabilitiesRequestAndCapabilitiesReply(h, buf, n.value):
                capacita = buf.raw.split(b"\0", 1)[0]
        ora, massimo = w.DWORD(0), w.DWORD(0)
        letto = self.dxva2.GetVCPFeatureAndVCPFeatureReply(h, VCP_CONTROLLORE, None, ctypes.byref(ora), ctypes.byref(massimo))
        return capacita, ora.value if letto else None

    def leggi(self) -> list[tuple[str, int, int]]:
        voci, fine = [], time.monotonic() + TETTO_S
        for h, identi in self.schermi():
            n = self.w.DWORD(0)
            if time.monotonic() > fine:
                break
            # Con l'immagine duplicata non si sa quale monitor risponde: si salta.
            if len(identi) != 1 or not self.dxva2.GetNumberOfPhysicalMonitorsFromHMONITOR(h, ctypes.byref(n)) or n.value != 1:
                continue
            fisici = (self.Fisico * 1)()
            if not self.dxva2.GetPhysicalMonitorsFromHMONITOR(h, 1, fisici):
                continue
            try:
                trovata = voce(identi[0], *self._ddc(fisici[0].hPhysicalMonitor))
            finally:
                self.dxva2.DestroyPhysicalMonitor(fisici[0].hPhysicalMonitor)
            if trovata:
                voci.append(trovata)
        return voci


nativo.usa(globals(), "modello_da_id", "voce", "impacchetta")
nativo.usa_su_windows(globals(), "collegati", "raccogli")
