"""
desktop/iyokai_desktop/ac_pipe_win.py
=====================================
Apertura della pipe `iyokai-ac` verso il servizio iYokai AC (SC4-5): CreateFileW con SECURITY_SQOS_PRESENT | SECURITY_IDENTIFICATION
(un server finto non può agire con l'identità di chi apre) e controllo che il server della pipe sia proprio il processo del
servizio `iYokaiAC` (GetNamedPipeServerProcessId contro il PID dato dal gestore dei servizi). Lettura in modo messaggio.
Solo Windows; le chiamate stanno in `Win32` e nelle prove si sostituiscono.
Funzioni coperte: SPEC D.19 (#179, SC4-5)
"""

from __future__ import annotations

import ctypes

from . import nativo

NOME_SERVIZIO = "iYokaiAC"
GENERIC_READ = 0x80000000
FILE_WRITE_DATA = 0x0002
FILE_WRITE_ATTRIBUTES = 0x0100       # serve a SetNamedPipeHandleState; niente FILE_APPEND_DATA (= crea istanze)
OPEN_EXISTING = 3
SECURITY_SQOS_PRESENT = 0x00100000
SECURITY_IDENTIFICATION = 0x00010000  # SecurityIdentification << 16
PIPE_READMODE_MESSAGE = 0x2
ERROR_MORE_DATA = 234
SC_MANAGER_CONNECT = 0x0001
SERVICE_QUERY_STATUS = 0x0004
SC_STATUS_PROCESS_INFO = 0
SERVICE_RUNNING = 4
BLOCCO = 64 * 1024


class _StatoServizio(ctypes.Structure):
    _fields_ = [(n, ctypes.c_uint32) for n in ("tipo", "stato", "controlli", "uscita", "uscita_servizio", "passo", "attesa", "pid", "flag")]


class Win32:
    """Le poche chiamate di Windows che servono, con ctypes. Ogni errore è un OSError."""

    def __init__(self) -> None:
        from ctypes import wintypes

        self._w = wintypes
        self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.adv = ctypes.WinDLL("advapi32", use_last_error=True)
        self.k32.CreateFileW.restype = wintypes.HANDLE
        self.k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                         wintypes.DWORD, wintypes.HANDLE]
        self.adv.OpenSCManagerW.restype = wintypes.HANDLE
        self.adv.OpenServiceW.restype = wintypes.HANDLE
        self.adv.OpenServiceW.argtypes = [wintypes.HANDLE, wintypes.LPCWSTR, wintypes.DWORD]

    def _errore(self) -> OSError:
        return OSError(ctypes.get_last_error(), "win32")

    def apri(self, nome: str) -> int:
        h = self.k32.CreateFileW(nome, GENERIC_READ | FILE_WRITE_DATA | FILE_WRITE_ATTRIBUTES, 0, None, OPEN_EXISTING,
                                 SECURITY_SQOS_PRESENT | SECURITY_IDENTIFICATION, None)
        if h is None or h == ctypes.c_void_p(-1).value:
            raise self._errore()
        return h

    def pid_server(self, h: int) -> int:
        pid = self._w.ULONG(0)
        if not self.k32.GetNamedPipeServerProcessId(self._w.HANDLE(h), ctypes.byref(pid)):
            raise self._errore()
        return int(pid.value)

    def pid_servizio(self, nome: str) -> int:
        """Il PID del servizio dal gestore dei servizi, 0 se non è in esecuzione."""
        scm = self.adv.OpenSCManagerW(None, None, SC_MANAGER_CONNECT)
        if not scm:
            raise self._errore()
        try:
            svc = self.adv.OpenServiceW(scm, nome, SERVICE_QUERY_STATUS)
            if not svc:
                raise self._errore()
            try:
                stato, serve = _StatoServizio(), self._w.DWORD(0)
                if not self.adv.QueryServiceStatusEx(self._w.HANDLE(svc), SC_STATUS_PROCESS_INFO, ctypes.byref(stato),
                                                     ctypes.sizeof(stato), ctypes.byref(serve)):
                    raise self._errore()
                return int(stato.pid) if stato.stato == SERVICE_RUNNING else 0
            finally:
                self.adv.CloseServiceHandle(self._w.HANDLE(svc))
        finally:
            self.adv.CloseServiceHandle(self._w.HANDLE(scm))

    def modo_messaggio(self, h: int) -> None:
        modo = self._w.DWORD(PIPE_READMODE_MESSAGE)
        if not self.k32.SetNamedPipeHandleState(self._w.HANDLE(h), ctypes.byref(modo), None, None):
            raise self._errore()

    def scrivi(self, h: int, dati: bytes) -> None:
        scritti = self._w.DWORD(0)
        if not self.k32.WriteFile(self._w.HANDLE(h), dati, len(dati), ctypes.byref(scritti), None) or scritti.value != len(dati):
            raise self._errore()

    def leggi(self, h: int, massimo: int) -> bytes:
        """Un messaggio intero (ERROR_MORE_DATA = continua), al massimo `massimo` byte."""
        parti, totale = [], 0
        while totale < massimo:
            buf, letti = ctypes.create_string_buffer(BLOCCO), self._w.DWORD(0)
            ok = self.k32.ReadFile(self._w.HANDLE(h), buf, BLOCCO, ctypes.byref(letti), None)
            parti.append(buf.raw[: letti.value])
            totale += letti.value
            if ok:
                break
            if ctypes.get_last_error() != ERROR_MORE_DATA:
                raise self._errore()
        return b"".join(parti)[:massimo]

    def chiudi(self, h: int) -> None:
        self.k32.CloseHandle(self._w.HANDLE(h))


class PipeServizio:
    """La pipe aperta verso il servizio vero, con le operazioni che usa `PipeWindows` (write, read, close)."""

    def __init__(self, nome: str, win32=None) -> None:
        self._w = win32 if win32 is not None else Win32()
        self._h = self._w.apri(nome)
        try:
            atteso = self._w.pid_servizio(NOME_SERVIZIO)
            if not atteso or self._w.pid_server(self._h) != atteso:
                raise OSError("il server della pipe non è il servizio iYokai AC")
            self._w.modo_messaggio(self._h)
        except OSError:
            self.close()
            raise

    def write(self, dati: bytes) -> int:
        self._w.scrivi(self._h, dati)
        return len(dati)

    def read(self, massimo: int) -> bytes:
        return self._w.leggi(self._h, massimo)

    def close(self) -> None:
        if self._h is not None:
            self._w.chiudi(self._h)
            self._h = None


def apri(nome: str, modo: str = "r+b") -> PipeServizio:
    """Come lo vuole `PipeWindows`: `apri(nome, modo)`. Il modo è sempre lettura e scrittura."""
    return PipeServizio(nome)


nativo.usa_su_windows(globals(), "apri")
