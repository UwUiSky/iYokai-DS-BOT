"""
desktop/iyokai_desktop/registro.py
==================================
Le poche voci del registro di Windows che il programma usa: l'avvio con Windows e la vecchia installazione (parte dell'utente), più
l'identificativo del PC (parte della macchina, sola lettura). Solo su Windows.
Funzioni coperte: SPEC D.5, D183, D198
"""

from __future__ import annotations

from . import nativo

CHIAVE_DISINSTALLA = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\{6F1B7C52-3A4D-4E8B-9D21-5C0A7E94B3F1}_is1"
CHIAVE_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALORE_RUN = "iYokaiDesktop"
CHIAVE_PC = r"SOFTWARE\Microsoft\Cryptography"


class Registro:
    """Ogni errore è un `OSError`."""

    def __init__(self) -> None:
        import winreg

        self.w = winreg

    def _scrive(self):
        """La chiave nasce se manca: un utente di Windows appena creato non ce l'ha ancora."""
        return self.w.CreateKeyEx(self.w.HKEY_CURRENT_USER, CHIAVE_RUN, 0, self.w.KEY_SET_VALUE)

    def leggi_run(self) -> str | None:
        """Il comando dell'avvio con Windows, None se è spento."""
        try:
            with self.w.OpenKey(self.w.HKEY_CURRENT_USER, CHIAVE_RUN, 0, self.w.KEY_QUERY_VALUE) as k:
                return str(self.w.QueryValueEx(k, VALORE_RUN)[0])
        except OSError:
            return None

    def scrivi_run(self, valore: str) -> None:
        with self._scrive() as k:
            self.w.SetValueEx(k, VALORE_RUN, 0, self.w.REG_SZ, valore)

    def togli_run(self) -> None:
        """Spento anche se lo era già."""
        with self._scrive() as k:
            try:
                self.w.DeleteValue(k, VALORE_RUN)
            except FileNotFoundError:
                pass

    def togli_disinstallazione(self) -> None:
        try:
            self.w.DeleteKey(self.w.HKEY_CURRENT_USER, CHIAVE_DISINSTALLA)
        except OSError:
            pass

    def identificativo_pc(self) -> str:
        with self.w.OpenKey(self.w.HKEY_LOCAL_MACHINE, CHIAVE_PC) as k:
            return str(self.w.QueryValueEx(k, "MachineGuid")[0])


nativo.usa_su_windows(globals(), "Registro")
