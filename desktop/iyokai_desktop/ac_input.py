"""
desktop/iyokai_desktop/ac_input.py
==================================
Tempi e movimento di mouse e controller per il servizio iYokai AC (AC6, D197): il servizio sta nella sessione 0 e non riceve
l'input, perciò in modalità torneo lo guarda il Desktop per pochi secondi con Raw Input, SOLO mouse (1/2), joystick (1/4) e
gamepad (1/5): la tastiera non si registra mai. Dei mouse si usa lo spostamento relativo, mai i pulsanti; dei controller solo
l'istante del rapporto, mai il contenuto. Escono solo conteggi e statistiche nella struttura fissa `IYAC_AIN_RISULTATO`
(`input_analisi.h`), mandata con `INPUT <dati>` e controllata dal servizio con `IyacAinConvalida`. Segnale debole (D164).
Le regole (`Movimento`, `impacchetta`) sono pure e provate ovunque; `raccogli()` gira solo su Windows.
Funzioni coperte: SPEC D.19 (#179, D197, AC6 voce 2)
"""

from __future__ import annotations

import ctypes
import math
import struct
import sys
import time

from . import nativo

MAGIC = 0x314E4941               # "AIN1"
DISP_MAX = 8
T_MOUSE, T_GAMEPAD = 1, 2
DURATA_MS = 10_000
DURATA_MAX_MS = 60_000
FNV_BASE = 2166136261

# Soglie del movimento: le stesse di input_analisi.h (IYAC_IN_*).
PAUSA_US = 100_000
TRATTO_PAUSA_US = 30_000
TRATTO_MIN = 20
TRATTO_PERCORSO = 50.0
LINEARE_MIN = 0.998
ACC_RELATIVA = 0.05
SCATTO_MIN = 40
SCATTO_VOLTE = 8
INVERSIONE_MIN = 20
UGUALI_MIN = 12
UGUALI_PASSO = 3

_STAT = struct.Struct("<16I")    # vid pid id tipo rapporti intervalli mediaUs cvX1000 minUs tratti lineari accCostante scatti inversioni uguali movimenti
_TESTA = struct.Struct("<5I")    # magic dimensione durataMs nDispositivi scartati
DIMENSIONE = _TESTA.size + DISP_MAX * _STAT.size


def fnv(dati: bytes, h: int = FNV_BASE) -> int:
    for b in dati:
        h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    return h


def _modulo(dx: int, dy: int) -> int:
    v = math.sqrt(float(dx) * dx + float(dy) * dy)
    return 1_000_000_000 if v > 1e9 else int(v + 0.5)


class Movimento:
    """Statistiche di un dispositivo, come `IYAC_IN_MOVIMENTO`: solo conteggi, nessuna sequenza di movimenti si tiene."""

    def __init__(self) -> None:
        self.ultimo_us = 0
        self.ha_ultimo = False
        self.rapporti = self.intervalli = self.min_int_us = 0
        self.somma_int = self.somma_int2 = 0.0
        self.dx1 = self.dy1 = self.dx2 = self.dy2 = 0
        self.t1 = self.t2 = 0
        self.n1 = self.n2 = 0
        self.tratto_n = 0
        self.sx = self.sy = 0
        self.percorso = self.v_prec = self.somma_v = self.somma_a = self.somma_a2 = 0.0
        self.n_a = 0
        self.ultimo_mov_us = 0
        self.dx_ug = self.dy_ug = 0
        self.uguali = 0
        self.tratti = self.lineari = self.acc_costante = self.scatti = self.inversioni = self.sequenze_uguali = self.movimenti = 0

    def _chiudi_tratto(self) -> None:
        if self.tratto_n >= TRATTO_MIN and self.percorso >= TRATTO_PERCORSO:
            corda = math.sqrt(float(self.sx) * self.sx + float(self.sy) * self.sy)
            media = self.somma_v / self.tratto_n
            self.tratti += 1
            if corda / self.percorso >= LINEARE_MIN:
                self.lineari += 1
            if self.n_a >= 2 and media >= 2.0:
                ma = self.somma_a / self.n_a
                var = max(0.0, self.somma_a2 / self.n_a - ma * ma)
                if math.sqrt(var) <= ACC_RELATIVA * media:
                    self.acc_costante += 1
        if self.uguali >= UGUALI_MIN:
            self.sequenze_uguali += 1
        self.tratto_n = 0
        self.sx = self.sy = 0
        self.percorso = self.v_prec = self.somma_v = self.somma_a = self.somma_a2 = 0.0
        self.n_a = 0
        self.uguali = 0
        self.dx_ug = self.dy_ug = 0

    def _giudica_mezzo(self, us: int, dx: int, dy: int, dopo_valido: bool) -> None:
        a = _modulo(self.dx1, self.dy1)
        prima = _modulo(self.dx2, self.dy2) if self.n2 and self.t1 - self.t2 <= TRATTO_PAUSA_US else 0
        dopo = _modulo(dx, dy) if dopo_valido and us - self.t1 <= TRATTO_PAUSA_US else 0
        vicino = max(prima, dopo, 1)
        if a >= SCATTO_MIN and a >= SCATTO_VOLTE * vicino:
            self.scatti += 1
        if (dopo_valido and us - self.t1 <= 1500 and a >= INVERSIONE_MIN and _modulo(dx, dy) >= INVERSIONE_MIN
                and self.dx1 * dx + self.dy1 * dy < 0):
            self.inversioni += 1

    def aggiungi(self, us: int, dx: int = 0, dy: int = 0) -> None:
        if self.ha_ultimo and us >= self.ultimo_us:
            dt = us - self.ultimo_us
            if dt <= PAUSA_US:
                self.intervalli += 1
                self.somma_int += dt
                self.somma_int2 += float(dt) * dt
                if self.min_int_us == 0 or (0 < dt < self.min_int_us):
                    self.min_int_us = 1 if dt == 0 else dt
        if self.ha_ultimo and us < self.ultimo_us:
            us = self.ultimo_us                     # orologio che torna indietro: si tiene l'ultimo
        self.ultimo_us = us
        self.ha_ultimo = True
        self.rapporti += 1
        if dx == 0 and dy == 0:
            return
        if not (-100_000 <= dx <= 100_000 and -100_000 <= dy <= 100_000):
            return                                   # valori assurdi: non sono movimento
        self.movimenti += 1
        if self.n1:
            self._giudica_mezzo(us, dx, dy, True)
        if self.tratto_n > 0 and us - self.ultimo_mov_us > TRATTO_PAUSA_US:
            self._chiudi_tratto()
        v = _modulo(dx, dy)
        if self.tratto_n > 0:
            acc = float(v) - self.v_prec
            self.somma_a += acc
            self.somma_a2 += acc * acc
            self.n_a += 1
        self.v_prec = float(v)
        self.somma_v += v
        self.percorso += v
        self.sx += dx
        self.sy += dy
        self.tratto_n += 1
        if dx == self.dx_ug and dy == self.dy_ug and v >= UGUALI_PASSO:
            self.uguali += 1
        else:
            if self.uguali >= UGUALI_MIN:
                self.sequenze_uguali += 1
            self.uguali = 1
            self.dx_ug, self.dy_ug = dx, dy
        self.ultimo_mov_us = us
        self.dx2, self.dy2, self.t2, self.n2 = self.dx1, self.dy1, self.t1, self.n1
        self.dx1, self.dy1, self.t1, self.n1 = dx, dy, us, 1

    def chiudi(self) -> None:
        if self.n1:
            self._giudica_mezzo(0, 0, 0, False)
        self.n1 = self.n2 = 0
        self._chiudi_tratto()

    def media_us(self) -> int:
        return int(self.somma_int / self.intervalli + 0.5) if self.intervalli else 0

    def cv_x1000(self) -> int:
        if self.intervalli < 2:
            return 0
        media = self.somma_int / self.intervalli
        if media <= 0:
            return 0
        var = math.sqrt(max(0.0, self.somma_int2 / self.intervalli - media * media)) / media * 1000.0
        return 1_000_000 if var > 1_000_000.0 else int(var + 0.5)

    def stat(self) -> dict:
        return {"rapporti": self.rapporti, "intervalli": self.intervalli, "media_us": self.media_us(), "cv_x1000": self.cv_x1000(),
                "min_us": self.min_int_us, "tratti": self.tratti, "lineari": self.lineari, "acc_costante": self.acc_costante,
                "scatti": self.scatti, "inversioni": self.inversioni, "uguali": self.sequenze_uguali, "movimenti": self.movimenti}


_CAMPI = ("vid", "pid", "id", "tipo", "rapporti", "intervalli", "media_us", "cv_x1000", "min_us", "tratti", "lineari",
          "acc_costante", "scatti", "inversioni", "uguali", "movimenti")


def impacchetta(durata_ms: int, dispositivi: list[dict], scartati: int = 0) -> bytes:
    """La struttura fissa `IYAC_AIN_RISULTATO` (x64, little endian): le voci non usate restano a zero."""
    if not 0 < durata_ms <= DURATA_MAX_MS or len(dispositivi) > DISP_MAX:
        raise ValueError("forma")
    corpo = b"".join(_STAT.pack(*(int(d[c]) & 0xFFFFFFFF for c in _CAMPI)) for d in dispositivi)
    corpo += bytes(_STAT.size * (DISP_MAX - len(dispositivi)))
    return _TESTA.pack(MAGIC, DIMENSIONE, durata_ms, len(dispositivi), scartati & 0xFFFFFFFF) + corpo


def vid_pid_id(nome: str) -> tuple[int, int, int]:
    """VID, PID e impronta FNV-1a (UTF-16, maiuscolo) dal nome del dispositivo; 0 se mancano. L'id 0 è dell'input iniettato."""
    alto = nome.upper()

    def campo(tag: str) -> int:
        i = alto.find(tag)
        cifre = alto[i + len(tag):i + len(tag) + 4] if i >= 0 else ""
        return int(cifre, 16) if len(cifre) == 4 and all(c in "0123456789ABCDEF" for c in cifre) else 0

    return campo("VID_"), campo("PID_"), fnv(alto.encode("utf-16-le")) or 1


class Raccolta:
    """I dispositivi visti in un giro: al massimo `DISP_MAX`, gli altri si contano come scartati."""

    def __init__(self) -> None:
        self.voci: dict[tuple, dict] = {}
        self.scartati = 0

    def voce(self, chiave, tipo: int, nome: str | None) -> dict | None:
        trovata = self.voci.get((chiave, tipo))
        if trovata is not None:
            return trovata
        if len(self.voci) >= DISP_MAX:
            self.scartati += 1
            return None
        vid, pid, ident = vid_pid_id(nome) if nome else (0, 0, 0)    # senza dispositivo: input mandato da un programma
        trovata = {"vid": vid, "pid": pid, "id": ident, "tipo": tipo, "m": Movimento()}
        self.voci[(chiave, tipo)] = trovata
        return trovata

    def risultato(self, durata_ms: int) -> bytes:
        dispositivi = []
        for v in self.voci.values():
            v["m"].chiudi()
            dispositivi.append({**{k: v[k] for k in ("vid", "pid", "id", "tipo")}, **v["m"].stat()})
        self.voci.clear()
        return impacchetta(durata_ms, dispositivi, self.scartati)


def raccogli(durata_ms: int = DURATA_MS) -> bytes:
    """Un giro di Raw Input su mouse e controller (mai la tastiera) per `durata_ms`. Solo Windows."""
    if sys.platform != "win32":
        raise OSError("solo Windows")
    durata_ms = durata_ms if 0 < durata_ms <= DURATA_MAX_MS else DURATA_MS
    return _Windows().giro(durata_ms)


class _Windows:
    """Finestra solo messaggi e Raw Input. Si leggono solo tipo, dispositivo, flag e spostamento del mouse e il numero di rapporti HID."""

    RIM_TYPEMOUSE, RIM_TYPEHID = 0, 2
    RIDEV_INPUTSINK, RIDEV_REMOVE = 0x00000100, 0x00000001
    RID_INPUT, RIDI_DEVICENAME = 0x10000003, 0x20000007
    WM_INPUT, PM_REMOVE, QS_ALLINPUT = 0x00FF, 0x0001, 0x04FF
    MOUSE_MOVE_ABSOLUTE = 0x01

    def __init__(self) -> None:
        from ctypes import wintypes as w
        self.w = w
        self.user32 = ctypes.WinDLL("user32", use_last_error=True)
        self.kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.puntatore = ctypes.sizeof(ctypes.c_void_p)
        self.testa = 8 + 2 * self.puntatore          # RAWINPUTHEADER
        self.raccolta = Raccolta()
        self.inizio = time.perf_counter_ns()

    def _nome(self, h) -> str | None:
        n = ctypes.c_uint(512)
        buf = ctypes.create_unicode_buffer(512)
        if self.user32.GetRawInputDeviceInfoW(ctypes.c_void_p(h), self.RIDI_DEVICENAME, buf, ctypes.byref(n)) in (0xFFFFFFFF, -1):
            return ""
        return buf.value[:511]

    def _rapporto(self, lparam) -> None:
        ora = (time.perf_counter_ns() - self.inizio) // 1000
        dim = ctypes.c_uint(1024)
        buf = ctypes.create_string_buffer(1024)
        letti = self.user32.GetRawInputData(ctypes.c_void_p(lparam), self.RID_INPUT, buf, ctypes.byref(dim), self.testa)
        if letti in (0xFFFFFFFF, -1) or letti < self.testa:
            return
        dati = buf.raw[:letti]
        tipo = struct.unpack_from("<I", dati, 0)[0]
        h = struct.unpack_from("<Q" if self.puntatore == 8 else "<I", dati, 8)[0]
        if tipo == self.RIM_TYPEMOUSE and letti >= self.testa + 20:
            voce = self.raccolta.voce(h, T_MOUSE, self._nome(h) if h else None)
            if voce is None:
                return
            flag = struct.unpack_from("<H", dati, self.testa)[0]
            dx, dy = (0, 0) if flag & self.MOUSE_MOVE_ABSOLUTE else struct.unpack_from("<ii", dati, self.testa + 12)
            voce["m"].aggiungi(ora, dx, dy)          # i pulsanti (offset 4-11) non si leggono
        elif tipo == self.RIM_TYPEHID and letti >= self.testa + 8:
            voce = self.raccolta.voce(h, T_GAMEPAD, self._nome(h) if h else None)
            if voce is None:
                return
            quanti = min(struct.unpack_from("<I", dati, self.testa + 4)[0], 64)   # solo quanti rapporti, mai il contenuto
            for _ in range(quanti):
                voce["m"].aggiungi(ora)

    def giro(self, durata_ms: int) -> bytes:
        w = self.w

        class RAWINPUTDEVICE(ctypes.Structure):
            _fields_ = [("usUsagePage", w.USHORT), ("usUsage", w.USHORT), ("dwFlags", w.DWORD), ("hwndTarget", w.HWND)]

        WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)

        class WNDCLASSW(ctypes.Structure):
            _fields_ = [("style", w.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                        ("hInstance", w.HINSTANCE), ("hIcon", w.HICON), ("hCursor", w.HANDLE), ("hbrBackground", w.HBRUSH),
                        ("lpszMenuName", w.LPCWSTR), ("lpszClassName", w.LPCWSTR)]

        self.user32.DefWindowProcW.restype = ctypes.c_ssize_t
        self.user32.DefWindowProcW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]

        def procedura(hwnd, msg, wparam, lparam):
            if msg == self.WM_INPUT:
                try:
                    self._rapporto(lparam)
                except (OSError, struct.error):
                    pass                             # un rapporto illeggibile non ferma il giro
            return self.user32.DefWindowProcW(hwnd, msg, wparam, lparam)

        callback = WNDPROC(procedura)
        istanza = self.kernel32.GetModuleHandleW(None)
        classe = WNDCLASSW(lpfnWndProc=callback, hInstance=istanza, lpszClassName="iYokaiAcInput")
        self.user32.RegisterClassW(ctypes.byref(classe))
        self.user32.CreateWindowExW.restype = w.HWND
        finestra = self.user32.CreateWindowExW(0, "iYokaiAcInput", "", 0, 0, 0, 0, 0, w.HWND(-3), None, istanza, None)
        if not finestra:
            raise OSError("finestra")
        # Solo mouse (1/2), joystick (1/4) e gamepad (1/5). La tastiera (1/6) NON si registra.
        dispositivi = (RAWINPUTDEVICE * 3)(*(RAWINPUTDEVICE(0x01, uso, self.RIDEV_INPUTSINK, finestra) for uso in (0x02, 0x04, 0x05)))
        try:
            if not self.user32.RegisterRawInputDevices(dispositivi, 3, ctypes.sizeof(RAWINPUTDEVICE)):
                raise OSError("raw input")
            fine = time.monotonic() + durata_ms / 1000
            messaggio = w.MSG()
            while (resta := fine - time.monotonic()) > 0:
                self.user32.MsgWaitForMultipleObjects(0, None, False, int(resta * 1000) + 1, self.QS_ALLINPUT)
                while self.user32.PeekMessageW(ctypes.byref(messaggio), None, 0, 0, self.PM_REMOVE):
                    self.user32.DispatchMessageW(ctypes.byref(messaggio))
        finally:
            for d in dispositivi:
                d.dwFlags, d.hwndTarget = self.RIDEV_REMOVE, None
            self.user32.RegisterRawInputDevices(dispositivi, 3, ctypes.sizeof(RAWINPUTDEVICE))
            self.user32.DestroyWindow(finestra)
            self.user32.UnregisterClassW("iYokaiAcInput", istanza)
        return self.raccolta.risultato(durata_ms)


nativo.usa(globals(), "fnv", "vid_pid_id", "Movimento", "impacchetta")
nativo.usa_su_windows(globals(), "raccogli")
