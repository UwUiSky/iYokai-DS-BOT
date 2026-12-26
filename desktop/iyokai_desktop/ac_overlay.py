"""
desktop/iyokai_desktop/ac_overlay.py
====================================
Inventario degli overlay per il servizio iYokai AC (D188, D197): il servizio sta nella sessione 0 e non vede il desktop, perciò in
modalità torneo lo guarda il Desktop (finestre sopra il gioco, affinità di cattura, trasparenza, copertura, cattura di prova con
`PrintWindow`, voci «overlay» del settings.json di Discord dell'utente) e lo manda con `OVERLAY <dati>`. I dati sono la struttura
fissa `IYAC_AIU_RISULTATO` di `ac_driver/servizio/overlay_analisi.h` (x64): solo flag, conteggi e nomi di eseguibili e classi,
mai immagini, mai titoli, mai memoria di altri processi. Il servizio la controlla con `IyacAiutanteConvalida`.
`inventario()` fa il giro su Windows; le regole (copertura, flag, cattura, impostazioni) sono funzioni pure provate ovunque.
Funzioni coperte: SPEC D.19 (#179, D188, D197)
"""

from __future__ import annotations

import ctypes
import fnmatch
import json
import os
import struct
import sys
from pathlib import Path

from . import nativo

MAGIC = 0x31554941               # "AIU1"
FINESTRE_MAX = 64
IMPOSTAZIONI_MAX = 8
CAMPO = 64                       # IYAC_OV_CAMPO
TESTO_IMPOSTAZIONE = 48          # IYAC_OV_IMPOSTAZIONE_TESTO
FLAG_VALIDI = 0x1F

F_ESCLUSA_CATTURA, F_COPRE_GIOCO, F_TRASPARENTE, F_IN_PRIMO_PIANO, F_PROGRAMMA_NOTO = 0x01, 0x02, 0x04, 0x08, 0x10
CATTURA_NON_PROVATA, CATTURA_FALLITA, CATTURA_CONTENUTO, CATTURA_NERA = -1, 0, 1, 2
TIPO_ALTRO, TIPO_BOOLEANO, TIPO_NUMERO, TIPO_TESTO = 0, 1, 2, 3

_VOCE = struct.Struct(f"<{TESTO_IMPOSTAZIONE}s{TESTO_IMPOSTAZIONE}si")          # 100 byte
_FINESTRA = struct.Struct(f"<QIIIIi{CAMPO}s{CAMPO}s4x")                         # 160 byte (allineata a 8)
_TESTA = struct.Struct("<IIIIIIi")                                               # 28 byte
DIMENSIONE = _TESTA.size + 8 + IMPOSTAZIONI_MAX * _VOCE.size + 4 + FINESTRE_MAX * _FINESTRA.size   # 11080


class DatiNonValidi(ValueError):
    pass


def _testo(valore, cap: int) -> bytes:
    """ASCII stampabile, chiuso dallo zero: quello che accetta il servizio. Il resto diventa «?», il troppo si taglia."""
    if not isinstance(valore, str):
        raise DatiNonValidi("testo")
    pulito = "".join(c if 0x20 <= ord(c) < 0x7F else "?" for c in valore)[: cap - 1]
    return pulito.encode("ascii")


def _intero(valore, minimo: int, massimo: int) -> int:
    if isinstance(valore, bool) or not isinstance(valore, int) or not minimo <= valore <= massimo:
        raise DatiNonValidi("numero")
    return valore


def impacchetta(gioco_visto: bool, finestre: list[dict], impostazioni: list[dict] | None = None, impostazioni_lette: bool = False,
                programma: int = -1, scartate: int = 0) -> bytes:
    """
    `finestre`: dict con `hwnd`, `pid`, `flags` (F_*), `affinita`, `copre` (0-100), `cattura` (CATTURA_*), `exe`, `classe`.
    `impostazioni`: dict con `chiave`, `valore`, `tipo` (TIPO_*). Oltre i tetti si conta in `scartate` e si tiene il resto.
    `programma`: indice dell'overlay nel file dei dati del servizio a cui appartengono le impostazioni, -1 se nessuno.
    """
    finestre = list(finestre or ())
    voci = list(impostazioni or ())
    scartate = _intero(scartate, 0, 0xFFFFFFFF) + max(0, len(finestre) - FINESTRE_MAX)
    finestre, voci_scartate, voci = finestre[:FINESTRE_MAX], max(0, len(voci) - IMPOSTAZIONI_MAX), voci[:IMPOSTAZIONI_MAX]
    parti = [_TESTA.pack(MAGIC, DIMENSIONE, 1 if gioco_visto else 0, len(finestre), min(scartate, 0xFFFFFFFF),
                         1 if impostazioni_lette else 0, _intero(programma, -1, 0x7FFFFFFF)),
             struct.pack("<II", len(voci), voci_scartate)]
    for i in range(IMPOSTAZIONI_MAX):
        if i < len(voci):
            v = voci[i]
            parti.append(_VOCE.pack(_testo(v.get("chiave"), TESTO_IMPOSTAZIONE), _testo(v.get("valore"), TESTO_IMPOSTAZIONE),
                                    _intero(v.get("tipo"), 0, 3)))
        else:
            parti.append(bytes(_VOCE.size))
    parti.append(bytes(4))
    for i in range(FINESTRE_MAX):
        if i < len(finestre):
            f = finestre[i]
            flags = _intero(f.get("flags", 0), 0, FLAG_VALIDI)
            parti.append(_FINESTRA.pack(_intero(f.get("hwnd", 0), 0, 2**64 - 1), _intero(f.get("pid", 0), 0, 0xFFFFFFFF), flags,
                                        _intero(f.get("affinita", 0), 0, 0xFFFFFFFF), _intero(f.get("copre", 0), 0, 100),
                                        _intero(f.get("cattura", CATTURA_NON_PROVATA), -1, 2),
                                        _testo(f.get("exe", ""), CAMPO), _testo(f.get("classe", ""), CAMPO)))
        else:
            parti.append(bytes(_FINESTRA.size))
    dati = b"".join(parti)
    assert len(dati) == DIMENSIONE
    return dati


# ---------------------------------------------------------------- funzioni pure (le stesse regole di overlay_analisi.c)

SOGLIA_COPERTURA = 50            # % del gioco coperta perché una finestra «copra il gioco»
CATTURE_MAX = 4                  # catture di prova per giro
PIXEL_MAX = 4096 * 2304          # finestre più grandi: niente cattura
FILE_IMPOSTAZIONI_MAX = 256 * 1024
DATI_PREDEFINITI = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "iYokai AC" / "dati" / "overlay_noti.txt"


def carica_dati(testo: str) -> list[dict]:
    """Righe `programma|nome|exe,...` e `impostazioni|nome|cartella,...` del file dei dati del servizio (stesso ordine)."""
    programmi: list[dict] = []
    for riga in testo.splitlines():
        riga = riga.rstrip("\r ")
        if not riga or riga.startswith("#"):
            continue
        campi = riga.split("|")
        if campi[0] == "programma" and len(campi) == 3 and 0 < len(campi[1]) < CAMPO:
            exe = [e for e in campi[2].split(",")[:8] if 0 < len(e) < CAMPO]
            if exe:
                programmi.append({"nome": campi[1], "exe": exe, "cartelle": []})
        elif campi[0] == "impostazioni" and len(campi) == 3:
            for p in programmi:
                if p["nome"].lower() == campi[1].lower():
                    p["cartelle"] = [c for c in campi[2].split(",") if 0 < len(c) < CAMPO and not any(x in c for x in "\\/:")
                                     and ".." not in c][:4]
    return programmi


def programma_noto(programmi: list[dict], exe: str) -> int:
    for i, p in enumerate(programmi):
        if any(fnmatch.fnmatchcase(exe.lower(), m.lower()) for m in p["exe"]):
            return i
    return -1


def copertura(a: tuple, b: tuple) -> int:
    """Percentuale del rettangolo `b` (il gioco) coperta da `a`; rettangoli (sinistra, alto, destra, basso)."""
    sx, al, dx, ba = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    area = (b[2] - b[0]) * (b[3] - b[1])
    if dx <= sx or ba <= al or area <= 0:
        return 0
    return min(100, (dx - sx) * (ba - al) * 100 // area)


def esito_cattura(riuscita: bool, campioni: int, non_neri: int) -> int:
    if not riuscita or campioni == 0:
        return CATTURA_FALLITA
    return CATTURA_NERA if non_neri * 1000 // campioni == 0 else CATTURA_CONTENUTO


def flag_finestra(affinita: int, copre: int, stile_ex: int, noto: bool) -> int:
    """Flag di una finestra (WS_EX_LAYERED 0x80000, WS_EX_TRANSPARENT 0x20, WS_EX_TOPMOST 0x8)."""
    flags = 0
    if affinita:
        flags |= F_ESCLUSA_CATTURA
    if copre >= SOGLIA_COPERTURA:
        flags |= F_COPRE_GIOCO
    if stile_ex & 0x80000 and stile_ex & 0x20:
        flags |= F_TRASPARENTE
    if stile_ex & 0x8:
        flags |= F_IN_PRIMO_PIANO
    if noto:
        flags |= F_PROGRAMMA_NOTO
    return flags


def interessa(flags: int) -> bool:
    """Si tiene solo ciò che conta: esclusa dalla cattura, oppure trasparente e sopra il gioco."""
    return bool(flags & F_ESCLUSA_CATTURA) or (flags & (F_TRASPARENTE | F_COPRE_GIOCO)) == (F_TRASPARENTE | F_COPRE_GIOCO)


def _valore(v) -> tuple[str, int]:
    if isinstance(v, bool):
        return ("true" if v else "false"), TIPO_BOOLEANO
    if isinstance(v, (int, float)):
        testo = repr(v)
        return (testo, TIPO_NUMERO) if len(testo) < TESTO_IMPOSTAZIONE else ("?", TIPO_ALTRO)
    if isinstance(v, str) and len(v) < TESTO_IMPOSTAZIONE and all(0x20 <= ord(c) < 0x7F for c in v):
        return v, TIPO_TESTO
    return "?", TIPO_ALTRO


def impostazioni_overlay(testo: str) -> tuple[list[dict], int]:
    """Solo le voci con «overlay» nel nome (a ogni livello), in sola lettura; il resto del file non esce. Torna (voci, scartate)."""
    try:
        dati = json.loads(testo[:FILE_IMPOSTAZIONI_MAX])
    except (ValueError, RecursionError):  # storto, o con migliaia di parentesi una dentro l'altra
        return [], 0
    voci: list[dict] = []
    scartate = 0
    pila = [dati]
    while pila:
        nodo = pila.pop()
        if isinstance(nodo, list):
            pila.extend(reversed(nodo))
            continue
        if not isinstance(nodo, dict):
            continue
        for chiave, v in nodo.items():
            if isinstance(v, (dict, list)):
                pila.append(v)
            if not isinstance(chiave, str) or "overlay" not in chiave.lower():
                continue
            if len(voci) >= IMPOSTAZIONI_MAX:
                scartate += 1
                continue
            valore, tipo = _valore(v)
            voci.append({"chiave": chiave, "valore": valore, "tipo": tipo})
    return voci, scartate


def leggi_impostazioni(programmi: list[dict], roaming: str | None = None) -> tuple[list[dict], bool, int]:
    """settings.json dell'utente che usa il Desktop (solo il suo %APPDATA%): il primo file trovato tra le cartelle note."""
    roaming = roaming or os.environ.get("APPDATA")
    if not roaming:
        return [], False, -1
    for i, p in enumerate(programmi):
        for cartella in p["cartelle"]:
            percorso = Path(roaming) / cartella / "settings.json"
            try:
                with open(percorso, "rb") as f:
                    grezzo = f.read(FILE_IMPOSTAZIONI_MAX)
            except OSError:
                continue
            voci, _ = impostazioni_overlay(grezzo.decode("utf-8", "replace"))
            return voci, True, i
    return [], False, -1


# ---------------------------------------------------------------- inventario su Windows (sessione dell'utente)

def inventario(pid_gioco: int = 0, cattura: bool = False, dati: Path = DATI_PREDEFINITI) -> bytes:
    """
    Il giro completo: finestre sopra il gioco, affinità, trasparenza, copertura, cattura di prova (al massimo CATTURE_MAX, solo
    per le finestre escluse dalla cattura; si contano i pixel con colore, l'immagine si butta) e impostazioni. Solo Windows.
    """
    if sys.platform != "win32":
        raise OSError("solo Windows")
    try:
        testo = Path(dati).read_text(encoding="utf-8", errors="replace")[:64 * 1024]
    except OSError:
        testo = ""
    return _giro(pid_gioco, cattura, testo)


def _giro(pid_gioco: int, cattura: bool, dati: str) -> bytes:
    programmi = carica_dati(dati)
    finestre, scartate, gioco = _Windows().finestre(pid_gioco, cattura, programmi)
    voci, lette, programma = leggi_impostazioni(programmi)
    return impacchetta(gioco, finestre, voci, lette, programma, scartate)


class _Windows:
    """Chiamate user32/gdi32/dwmapi per le finestre. Mai titoli, mai memoria di altri processi."""

    def __init__(self):
        from ctypes import wintypes as w
        self.w = w
        self.user32 = ctypes.WinDLL("user32", use_last_error=True)
        self.gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
        self.kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.dwm = ctypes.WinDLL("dwmapi")
        self.user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
        self.user32.GetWindowLongPtrW.argtypes = [w.HWND, ctypes.c_int]
        self.user32.GetDC.restype = w.HDC
        self.gdi32.CreateCompatibleDC.restype = w.HDC
        self.gdi32.CreateCompatibleBitmap.restype = w.HBITMAP
        self.gdi32.SelectObject.restype = w.HGDIOBJ
        self.kernel32.OpenProcess.restype = w.HANDLE
        self.Proc = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)

    def _rect(self, h) -> tuple | None:
        r = self.w.RECT()
        if not self.user32.GetWindowRect(h, ctypes.byref(r)):
            return None
        return (r.left, r.top, r.right, r.bottom)

    def _pid(self, h) -> int:
        pid = self.w.DWORD()
        self.user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        return pid.value

    def _exe(self, pid: int) -> str:
        proc = self.kernel32.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
        if not proc:
            return "?"
        try:
            buf = ctypes.create_unicode_buffer(1024)
            n = self.w.DWORD(len(buf))
            if not self.kernel32.QueryFullProcessImageNameW(proc, 0, buf, ctypes.byref(n)):
                return "?"
            return os.path.basename(buf.value).lower() or "?"
        finally:
            self.kernel32.CloseHandle(proc)

    def _elenco(self) -> list:
        trovate = []
        cb = self.Proc(lambda h, _l: trovate.append(h) or True)
        self.user32.EnumWindows(cb, 0)
        return trovate

    def _prova_cattura(self, h) -> int:
        if self.user32.IsHungAppWindow(h):
            return CATTURA_FALLITA
        r = self._rect(h)
        if r is None:
            return CATTURA_FALLITA
        larg, alt = r[2] - r[0], r[3] - r[1]
        if larg < 8 or alt < 8 or larg * alt > PIXEL_MAX:
            return CATTURA_FALLITA
        schermo = self.user32.GetDC(None)
        if not schermo:
            return CATTURA_FALLITA
        mem = self.gdi32.CreateCompatibleDC(schermo)
        bmp = self.gdi32.CreateCompatibleBitmap(schermo, larg, alt) if mem else None
        campioni = non_neri = 0
        riuscita = False
        if bmp:
            vecchio = self.gdi32.SelectObject(mem, bmp)
            riuscita = bool(self.user32.PrintWindow(h, mem, 2))   # PW_RENDERFULLCONTENT
            if riuscita:
                for y in range(16):
                    for x in range(24):
                        c = self.gdi32.GetPixel(mem, x * (larg - 1) // 23, y * (alt - 1) // 15)
                        if c == 0xFFFFFFFF:
                            continue
                        campioni += 1
                        non_neri += 1 if c & 0xFFFFFF else 0
            self.gdi32.SelectObject(mem, vecchio)
            self.gdi32.DeleteObject(bmp)
        if mem:
            self.gdi32.DeleteDC(mem)
        self.user32.ReleaseDC(None, schermo)
        return esito_cattura(riuscita, campioni, non_neri)

    def finestre(self, pid_gioco: int, cattura: bool, programmi: list[dict]) -> tuple[list[dict], int, bool]:
        tutte = self._elenco()
        gioco, area = None, 0
        for h in tutte:
            if pid_gioco and self._pid(h) == pid_gioco and self.user32.IsWindowVisible(h):
                r = self._rect(h)
                if r and (r[2] - r[0]) * (r[3] - r[1]) > area:
                    gioco, area = r, (r[2] - r[0]) * (r[3] - r[1])
        visto = gioco is not None
        if not visto:   # gioco non indicato o senza finestra: tutto lo schermo principale
            gioco = (0, 0, self.user32.GetSystemMetrics(0), self.user32.GetSystemMetrics(1))
        proprio = os.getpid()
        tenute, scartate, catture = [], 0, 0
        for h in tutte:
            pid = self._pid(h)
            if pid in (pid_gioco, proprio) or not self.user32.IsWindowVisible(h) or self.user32.IsIconic(h):
                continue
            r = self._rect(h)
            if r is None:
                continue
            nascosta = self.w.DWORD()
            if self.dwm.DwmGetWindowAttribute(h, 14, ctypes.byref(nascosta), 4) == 0 and nascosta.value:   # DWMWA_CLOAKED
                continue
            affinita = self.w.DWORD()
            if not self.user32.GetWindowDisplayAffinity(h, ctypes.byref(affinita)):
                affinita.value = 0
            exe = self._exe(pid)
            flags = flag_finestra(affinita.value, copertura(r, gioco), self.user32.GetWindowLongPtrW(h, -20),
                                  programma_noto(programmi, exe) >= 0)
            if not interessa(flags):
                continue
            if len(tenute) >= FINESTRE_MAX:
                scartate += 1
                continue
            classe = ctypes.create_unicode_buffer(CAMPO)
            self.user32.GetClassNameW(h, classe, CAMPO)
            esito = CATTURA_NON_PROVATA
            if cattura and flags & F_ESCLUSA_CATTURA and catture < CATTURE_MAX:
                catture += 1
                esito = self._prova_cattura(h)
            tenute.append({"hwnd": int(h or 0), "pid": pid, "flags": flags, "affinita": affinita.value, "copre": copertura(r, gioco),
                           "cattura": esito, "exe": exe, "classe": classe.value})
        return tenute, scartate, visto


nativo.usa(globals(), "carica_dati", "programma_noto", "copertura", "esito_cattura", "flag_finestra", "interessa",
           "impostazioni_overlay", "leggi_impostazioni")
nativo.usa(globals(), "impacchetta", errore=DatiNonValidi)
nativo.usa_su_windows(globals(), "_giro", errore=DatiNonValidi)

__all__ = ["DIMENSIONE", "DatiNonValidi", "carica_dati", "copertura", "esito_cattura", "flag_finestra", "impacchetta",
           "impostazioni_overlay", "interessa", "inventario", "leggi_impostazioni", "programma_noto"]
