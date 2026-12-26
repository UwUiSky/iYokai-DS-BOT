"""
desktop/iyokai_desktop/tasti.py
===============================
I tasti rapidi scritti dalla persona («Ctrl+Alt+T»), tradotti nei numeri di Windows. Chi li registra è `gui/windows.py`.
Funzioni coperte: SPEC D.5
"""

from __future__ import annotations

import re

from . import nativo
from .impostazioni import ErroreImpostazioni

MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, MOD_NOREPEAT = 0x1, 0x2, 0x4, 0x8, 0x4000
_MODIFICATORI = {"ctrl": MOD_CONTROL, "control": MOD_CONTROL, "alt": MOD_ALT, "shift": MOD_SHIFT, "meta": MOD_WIN, "win": MOD_WIN}
_TASTO_F = re.compile(r"^F([1-9]|1\d|2[0-4])$")


def analizza_tasto(testo: str, f_da_solo: bool = False) -> tuple[int, int]:
    """
    «Ctrl+Alt+T» -> (modificatori, codice del tasto) come li vuole RegisterHotKey. Serve almeno Ctrl, Alt o Win (con il
    solo Maiusc si ruberebbe la digitazione) e un solo tasto: lettera, cifra, F1-F24 o Spazio. Con `f_da_solo` (solo i tasti
    delle clip) vale anche un tasto F1-F24 da solo o col Maiusc: non scrive nulla, ma RegisterHotKey lo toglie a tutto il sistema (F11 serve ai browser), perciò
    i tasti delle clip si registrano solo a buffer acceso. Errore: `tasto_non_valido`.
    """
    parti = [p.strip() for p in (testo or "").split("+")]
    if not parti or not all(parti):
        raise ErroreImpostazioni("tasto_non_valido")
    *modificatori, tasto = parti
    f_libero = f_da_solo and bool(_TASTO_F.match(tasto.upper()))
    if not modificatori and not f_libero:
        raise ErroreImpostazioni("tasto_non_valido")
    mods = 0
    for m in modificatori:
        valore = _MODIFICATORI.get(m.lower())
        if valore is None or mods & valore:
            raise ErroreImpostazioni("tasto_non_valido")
        mods |= valore
    if not mods & (MOD_CONTROL | MOD_ALT | MOD_WIN) and not f_libero:
        raise ErroreImpostazioni("tasto_non_valido")
    if len(tasto) == 1 and tasto.isascii() and tasto.isalnum():
        return mods, ord(tasto.upper())
    if _TASTO_F.match(tasto.upper()):
        return mods, 0x70 + int(tasto[1:]) - 1
    if tasto.lower() == "space":
        return mods, 0x20
    raise ErroreImpostazioni("tasto_non_valido")


nativo.usa(globals(), "analizza_tasto", errore=ErroreImpostazioni)
