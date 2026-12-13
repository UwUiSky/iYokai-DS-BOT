"""
desktop/iyokai_desktop/ac_finestre.py
=====================================
L'inventario delle finestre per il servizio iYokai AC (D197): in modalità torneo il Desktop (che vede il desktop dell'utente, a differenza del
servizio nella sessione 0) elenca le finestre che stanno sopra il gioco, se Windows le esclude dalla cattura (`GetWindowDisplayAffinity`),
se sono trasparenti o in primo piano, quanto coprono e se una cattura di prova (`PrintWindow`) mostra qualcosa. Niente immagini, niente titoli:
solo flag, conteggi, nome dell'eseguibile e classe della finestra. Il risultato è la struttura fissa di `ac_overlay.impacchetta`.
Windows vero dietro `ApiWindows` (ctypes); nelle prove si passa un'API finta.
Funzioni coperte: SPEC D.19 (#179, D197)
Dipende da: ac_overlay.py, ac_avvio.py
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from . import ac_overlay as O

MAX_FINESTRE_ESAMINATE = 400   # tetto al giro: un PC con troppe finestre non blocca il programma
MIN_COPERTURA_PER_CATTURA = 5  # la cattura di prova solo per finestre che coprono almeno il 5% del gioco
_SOLO_NOME = re.compile(r"[^a-z0-9]")


def stem(nome_exe: str) -> str:
    return _SOLO_NOME.sub("", os.path.splitext(os.path.basename(nome_exe or ""))[0].lower())


def trova_gioco(finestre: list[dict], nome_gioco: str) -> dict | None:
    """La finestra del gioco: l'eseguibile ha il nome del gioco del torneo (o viceversa, da 3 lettere in su) ed è la più grande."""
    gioco = _SOLO_NOME.sub("", (nome_gioco or "").lower())
    if len(gioco) < 3:
        return None
    candidate = [f for f in finestre if len(stem(f["exe"])) >= 3 and (stem(f["exe"]) in gioco or gioco in stem(f["exe"]))]
    return max(candidate, key=lambda f: (f["rect"][2] - f["rect"][0]) * (f["rect"][3] - f["rect"][1]), default=None)


def percentuale_coperta(gioco: tuple[int, int, int, int], sopra: tuple[int, int, int, int]) -> int:
    """Quanta parte (0-100) dell'area del gioco è coperta dall'altra finestra."""
    area = max(0, gioco[2] - gioco[0]) * max(0, gioco[3] - gioco[1])
    if area == 0:
        return 0
    larg = min(gioco[2], sopra[2]) - max(gioco[0], sopra[0])
    alt = min(gioco[3], sopra[3]) - max(gioco[1], sopra[1])
    return min(100, max(0, larg) * max(0, alt) * 100 // area)


def inventario(api, nome_gioco: str, pid_proprio: int = 0) -> dict | None:
    """
    `{pid_gioco, dati}`: `dati` sono i byte per `OVERLAY`. None se il gioco non si vede (niente da dire al servizio). `api` dà `finestre()` (dict
    `hwnd, pid, exe, classe, rect, visibile, topmost, trasparente, affinita, z`; la z più piccola sta più in alto) e `cattura(hwnd)`.
    """
    tutte = [f for f in api.finestre()[:MAX_FINESTRE_ESAMINATE] if f["visibile"]]
    gioco = trova_gioco(tutte, nome_gioco)
    if gioco is None:
        return None
    finestre = []
    for f in sorted(tutte, key=lambda x: x["z"]):
        if f["pid"] in (gioco["pid"], pid_proprio) or f["z"] > gioco["z"]:
            continue  # solo ciò che sta SOPRA il gioco, e mai il gioco o questo programma
        copre = percentuale_coperta(gioco["rect"], f["rect"])
        flags = (O.F_ESCLUSA_CATTURA if f["affinita"] else 0) | (O.F_COPRE_GIOCO if copre else 0) | (O.F_TRASPARENTE if f["trasparente"] else 0) \
            | (O.F_IN_PRIMO_PIANO if f["topmost"] else 0)
        if not flags:
            continue
        cattura = api.cattura(f["hwnd"]) if copre >= MIN_COPERTURA_PER_CATTURA else O.CATTURA_NON_PROVATA
        finestre.append({"hwnd": f["hwnd"], "pid": f["pid"], "flags": flags, "affinita": f["affinita"], "copre": copre, "cattura": cattura,
                         "exe": os.path.basename(f["exe"]), "classe": f["classe"]})
    voci, lette = impostazioni_overlay(api.cartella_discord())
    return {"pid_gioco": gioco["pid"], "dati": O.impacchetta(True, finestre, voci, lette, -1)}


def impostazioni_overlay(cartella: Path | None) -> tuple[list[dict], bool]:
    """Le voci «overlay» del `settings.json` di Discord dell'utente (solo chiavi con «overlay» nel nome, valori semplici). `(voci, lette)`."""
    if cartella is None:
        return [], False
    try:
        dati = json.loads((Path(cartella) / "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return [], False
    if not isinstance(dati, dict):
        return [], False
    voci = []
    for chiave, valore in dati.items():
        if "overlay" not in str(chiave).lower():
            continue
        if isinstance(valore, bool):
            voci.append({"chiave": str(chiave), "valore": "true" if valore else "false", "tipo": O.TIPO_BOOLEANO})
        elif isinstance(valore, (int, float)):
            voci.append({"chiave": str(chiave), "valore": str(valore), "tipo": O.TIPO_NUMERO})
        elif isinstance(valore, str):
            voci.append({"chiave": str(chiave), "valore": valore, "tipo": O.TIPO_TESTO})
        else:
            voci.append({"chiave": str(chiave), "valore": "", "tipo": O.TIPO_ALTRO})
    return voci, True


class ApiWindows:
    """Windows vero (ctypes, solo sul PC dell'utente): finestre di primo livello, affinità di cattura, cattura di prova con `PrintWindow`."""

    GWL_EXSTYLE, WS_EX_TOPMOST, WS_EX_LAYERED, WS_EX_TRANSPARENT = -20, 0x8, 0x80000, 0x20
    PW_RENDERFULLCONTENT = 2
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

    def __init__(self) -> None:
        import ctypes
        from ctypes import wintypes

        self.c, self.w = ctypes, wintypes
        self.user32, self.gdi32, self.kernel32 = ctypes.windll.user32, ctypes.windll.gdi32, ctypes.windll.kernel32  # type: ignore[attr-defined]

    def _exe(self, pid: int) -> str:
        c = self.c
        h = self.kernel32.OpenProcess(self.PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not h:
            return ""
        try:
            buf, n = c.create_unicode_buffer(520), c.c_ulong(520)
            return buf.value if self.kernel32.QueryFullProcessImageNameW(h, 0, buf, c.byref(n)) else ""
        finally:
            self.kernel32.CloseHandle(h)

    def finestre(self) -> list[dict]:
        c, w = self.c, self.w
        trovate: list[dict] = []
        ordine = [0]

        @c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
        def passo(hwnd, _l):
            ordine[0] += 1  # EnumWindows va dall'alto verso il basso
            if len(trovate) >= MAX_FINESTRE_ESAMINATE:
                return False
            rect, pid, aff, classe = w.RECT(), w.DWORD(), w.DWORD(), c.create_unicode_buffer(128)
            self.user32.GetWindowRect(hwnd, c.byref(rect))
            self.user32.GetWindowThreadProcessId(hwnd, c.byref(pid))
            self.user32.GetWindowDisplayAffinity(hwnd, c.byref(aff))
            self.user32.GetClassNameW(hwnd, classe, 128)
            stile = self.user32.GetWindowLongW(hwnd, self.GWL_EXSTYLE)
            trovate.append({"hwnd": int(hwnd or 0), "pid": pid.value, "exe": self._exe(pid.value), "classe": classe.value,
                            "rect": (rect.left, rect.top, rect.right, rect.bottom), "visibile": bool(self.user32.IsWindowVisible(hwnd)),
                            "topmost": bool(stile & self.WS_EX_TOPMOST), "trasparente": bool(stile & (self.WS_EX_LAYERED | self.WS_EX_TRANSPARENT)),
                            "affinita": aff.value, "z": ordine[0]})
            return True

        self.user32.EnumWindows(passo, 0)
        return trovate

    def cattura(self, hwnd: int) -> int:
        """`PrintWindow` in una bitmap in memoria: tutta nera = `CATTURA_NERA`, altrimenti `CATTURA_CONTENUTO`. L'immagine non esce mai da qui."""
        c, w = self.c, self.w
        rect = w.RECT()
        if not self.user32.GetWindowRect(hwnd, c.byref(rect)):
            return O.CATTURA_FALLITA
        larg, alt = min(rect.right - rect.left, 256), min(rect.bottom - rect.top, 256)
        if larg <= 0 or alt <= 0:
            return O.CATTURA_FALLITA
        dc = self.user32.GetDC(None)
        mem = self.gdi32.CreateCompatibleDC(dc)
        bmp = self.gdi32.CreateCompatibleBitmap(dc, larg, alt)
        try:
            self.gdi32.SelectObject(mem, bmp)
            if not self.user32.PrintWindow(hwnd, mem, self.PW_RENDERFULLCONTENT):
                return O.CATTURA_FALLITA
            tutto_nero = True
            for x in range(0, larg, 16):
                for y in range(0, alt, 16):
                    if self.gdi32.GetPixel(mem, x, y) not in (0, 0xFFFFFFFF):
                        tutto_nero = False
            return O.CATTURA_NERA if tutto_nero else O.CATTURA_CONTENUTO
        finally:
            self.gdi32.DeleteObject(bmp)
            self.gdi32.DeleteDC(mem)
            self.user32.ReleaseDC(None, dc)

    @staticmethod
    def cartella_discord() -> Path | None:
        base = os.environ.get("APPDATA")
        return Path(base) / "discord" if base else None
