"""
desktop/iyokai_desktop/gui/windows.py
=====================================
Tutto ciò che è solo di Windows, dietro un controllo della piattaforma: avvio con Windows (chiave HKCU Run, spento di
base), tasti globali (RegisterHotKey di Windows, mai un hook della tastiera: il programma non vede ciò che scrivi) e
notifiche native con bottoni «Apri» e «Segna letto» (libreria windows-toasts). Su Linux e macOS le funzioni dicono
«non disponibile» e il programma parte lo stesso. Se Windows rifiuta un tasto o la libreria manca, la funzione torna
False e la finestra mostra il messaggio al suo posto.
Funzioni coperte: SPEC D.5, D.8
Dipende da: impostazioni.py (ErroreImpostazioni)
"""

from __future__ import annotations

import logging
import re
import sys

from PySide6.QtCore import QAbstractNativeEventFilter

from ..impostazioni import ErroreImpostazioni

logger = logging.getLogger("iyokai_desktop")

NOME_APP = "iYokai Desktop"
AUMID = "iYokai.Desktop"
CHIAVE_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
NOME_VALORE_RUN = "iYokaiDesktop"
WM_HOTKEY = 0x0312
MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, MOD_NOREPEAT = 0x1, 0x2, 0x4, 0x8, 0x4000
_MODIFICATORI = {"ctrl": MOD_CONTROL, "control": MOD_CONTROL, "alt": MOD_ALT, "shift": MOD_SHIFT, "meta": MOD_WIN, "win": MOD_WIN}
TASTI_CLIP = ("clip", "salienti")  # i soli tasti che ammettono F1-F24 da soli (e si registrano solo a buffer acceso)
_TASTO_F = re.compile(r"^F([1-9]|1\d|2[0-4])$")


def e_windows(piattaforma: str | None = None) -> bool:
    return (piattaforma or sys.platform).startswith("win")


# ---------------------------------------------------------------- tasti rapidi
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


class TastiGlobali(QAbstractNativeEventFilter):
    """
    I tasti rapidi del sistema. Si registra con `registra(nome, testo, azione)`; `azione()` parte quando Windows manda
    il messaggio del tasto. Solo su Windows: altrove `registra` ritorna False.
    """

    def __init__(self, e_win: bool | None = None, user32=None) -> None:
        super().__init__()
        self._attivo = e_windows() if e_win is None else e_win
        self._user32 = user32
        self._azioni: dict[int, object] = {}
        self._ids: dict[str, int] = {}
        self._prossimo = 1

    def _api(self):
        if self._user32 is None:
            import ctypes

            self._user32 = ctypes.windll.user32
        return self._user32

    def registra(self, nome: str, testo: str, azione) -> bool:
        """True se Windows ha accettato il tasto. Se il tasto è già di un altro programma, o non è valido, False."""
        self.libera(nome)
        if not self._attivo:
            return False
        try:
            mods, codice = analizza_tasto(testo, nome in TASTI_CLIP)
            numero = self._prossimo
            if not self._api().RegisterHotKey(None, numero, mods | MOD_NOREPEAT, codice):
                return False
        except (ErroreImpostazioni, OSError, AttributeError):
            return False
        self._prossimo += 1
        self._ids[nome], self._azioni[numero] = numero, azione
        return True

    def libera(self, nome: str) -> None:
        numero = self._ids.pop(nome, None)
        if numero is not None:
            self._azioni.pop(numero, None)
            try:
                self._api().UnregisterHotKey(None, numero)
            except (OSError, AttributeError):
                logger.debug("Tasto rapido non liberato.", exc_info=True)

    def libera_tutti(self) -> None:
        for nome in list(self._ids):
            self.libera(nome)

    def nativeEventFilter(self, tipo, messaggio):  # noqa: N802 - nome voluto da Qt
        if self._azioni and bytes(tipo) == b"windows_generic_MSG":
            import ctypes
            import ctypes.wintypes

            msg = ctypes.wintypes.MSG.from_address(int(messaggio))
            if msg.message == WM_HOTKEY and msg.wParam in self._azioni:
                self._azioni[msg.wParam]()
                return True, 0
        return False, 0


# ---------------------------------------------------------------- avvio con Windows
def comando_di_avvio(eseguibile: str | None = None, congelato: bool | None = None) -> str:
    """
    Il comando che Windows lancia all'accesso. Programma costruito (Nuitka): il suo exe. Da sorgente: lo stesso Python
    con `-m iyokai_desktop gui --nascosto`. Sempre tra virgolette e con `--nascosto` (parte nella barra, senza finestra).
    """
    eseguibile = eseguibile or sys.executable
    if congelato is None:
        congelato = "__compiled__" in globals() or getattr(sys, "frozen", False)
    if congelato:
        return f'"{eseguibile}" gui --nascosto'
    return f'"{eseguibile}" -m iyokai_desktop gui --nascosto'


def _registro():
    if not e_windows():
        return None
    import winreg

    return winreg


def avvio_attivo(registro=None) -> bool:
    registro = registro or _registro()
    if registro is None:
        return False
    try:
        with registro.OpenKey(registro.HKEY_CURRENT_USER, CHIAVE_RUN, 0, registro.KEY_QUERY_VALUE) as chiave:
            registro.QueryValueEx(chiave, NOME_VALORE_RUN)
        return True
    except OSError:
        return False


def imposta_avvio(attivo: bool, comando: str, registro=None) -> bool:
    """Accende o spegne l'avvio con Windows. True se è andato a buon fine (altrove o con errore del registro: False)."""
    registro = registro or _registro()
    if registro is None:
        return False
    try:
        with registro.OpenKey(registro.HKEY_CURRENT_USER, CHIAVE_RUN, 0, registro.KEY_SET_VALUE) as chiave:
            if attivo:
                registro.SetValueEx(chiave, NOME_VALORE_RUN, 0, registro.REG_SZ, comando)
            else:
                try:
                    registro.DeleteValue(chiave, NOME_VALORE_RUN)
                except FileNotFoundError:
                    pass  # era già spento
        return True
    except OSError:
        return False


# ---------------------------------------------------------------- notifiche native
class ToastWindows:
    """
    Notifiche native con i bottoni «Apri» e «Segna letto». `al_clic(azione, numero)`: azione è `apri`, `letto` o `corpo`
    (clic sul testo). Senza la libreria (o fuori da Windows) `disponibile()` è False e la finestra usa la barra.
    """

    def __init__(self, al_clic, e_win: bool | None = None) -> None:
        self._al_clic = al_clic
        self._attivo = e_windows() if e_win is None else e_win
        self._toaster = None
        self._provato = False

    def _crea(self):
        if self._provato:
            return self._toaster
        self._provato = True
        if not self._attivo:
            return None
        try:
            from windows_toasts import InteractableWindowsToaster

            self._toaster = InteractableWindowsToaster(NOME_APP, AUMID)
        except Exception:  # noqa: BLE001 - libreria assente o Windows senza WinRT: ripiego sulla barra
            logger.info("Notifiche native non disponibili: si usano i messaggi della barra.", exc_info=True)
        return self._toaster

    def disponibile(self) -> bool:
        return self._crea() is not None

    def mostra(self, titolo: str, testo: str, numero: int, etichetta_apri: str, etichetta_letto: str, extra=()) -> bool:
        """`extra`: bottoni in più, come coppie (etichetta, azione), tra «Apri» e «Segna letto» (per le dirette: «Apri su…»)."""
        toaster = self._crea()
        if toaster is None:
            return False
        try:
            from windows_toasts import Toast, ToastButton

            toast = Toast([titolo, testo])
            toast.AddAction(ToastButton(etichetta_apri, "apri"))
            for etichetta_extra, azione in extra:
                toast.AddAction(ToastButton(etichetta_extra, azione))
            toast.AddAction(ToastButton(etichetta_letto, "letto"))
            toast.on_activated = lambda argomenti: self._al_clic(str(getattr(argomenti, "arguments", "") or "corpo"), numero)
            toaster.show_toast(toast)
            return True
        except Exception:  # noqa: BLE001
            logger.info("Notifica nativa non mostrata.", exc_info=True)
            return False
