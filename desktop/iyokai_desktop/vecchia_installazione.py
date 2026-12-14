"""
desktop/iyokai_desktop/vecchia_installazione.py
===============================================
Toglie la vecchia installazione per utente (`%LOCALAPPDATA%\\Programs\\iYokai Desktop`, D198) al primo avvio del programma nuovo. Lo fa solo il
programma NON elevato: l'installatore da amministratore non tocca niente in una cartella che l'utente può scrivere (D198). Si toglie solo
se la cartella è davvero quella di iYokai (c'è l'eseguibile e il disinstallatore di Inno Setup), senza seguire giunzioni né collegamenti, più la voce
di disinstallazione nel registro dell'utente. «Avvia con Windows» che puntava alla vecchia cartella passa al programma nuovo. Altrove non fa niente.
Funzioni coperte: SPEC D.20 (#179, D198)
"""

from __future__ import annotations

import os
import stat
import sys
from pathlib import Path

NOME_VECCHIA = Path("Programs") / "iYokai Desktop"
CHIAVE_DISINSTALLA = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\{6F1B7C52-3A4D-4E8B-9D21-5C0A7E94B3F1}_is1"
CHIAVE_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALORE_RUN = "iYokaiDesktop"
_REPARSE = 0x400
MAX_ELEMENTI = 20000


def e_collegamento(percorso: Path) -> bool:
    """Link simbolico o giunzione (reparse point): da non seguire mai."""
    try:
        st = percorso.lstat()
    except OSError:
        return True
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & _REPARSE)


def e_la_vecchia_di_iyokai(cartella: Path) -> bool:
    """Una vera cartella (non un collegamento) con l'eseguibile di iYokai e il disinstallatore di Inno Setup."""
    if e_collegamento(cartella) or not cartella.is_dir():
        return False
    exe = any((cartella / n).is_file() and not e_collegamento(cartella / n) for n in ("iYokai.exe", "iYokaiDesktop.exe"))
    return exe and (cartella / "unins000.exe").is_file()


def togli_albero(cartella: Path) -> None:
    """Cancella senza seguire i collegamenti: un collegamento si toglie lui, mai ciò a cui punta. Errori ignorati (si riprova al prossimo avvio)."""
    contati = 0
    pila = [cartella]
    cartelle = []
    while pila:
        corrente = pila.pop()
        cartelle.append(corrente)
        try:
            voci = list(os.scandir(corrente))
        except OSError:
            continue
        for v in voci:
            contati += 1
            if contati > MAX_ELEMENTI:
                return
            p = Path(v.path)
            try:
                if e_collegamento(p):
                    try:
                        os.unlink(p)
                    except (PermissionError, IsADirectoryError, OSError):
                        os.rmdir(p)  # giunzione: rmdir toglie la giunzione, non il contenuto
                elif v.is_dir(follow_symlinks=False):
                    pila.append(p)
                else:
                    os.chmod(p, stat.S_IWRITE)
                    os.unlink(p)
            except OSError:
                pass
    for c in reversed(cartelle):
        try:
            os.rmdir(c)
        except OSError:
            pass


class _Registro:
    """HKCU (winreg). Provato sul PC vero."""

    def __init__(self) -> None:
        import winreg

        self.w = winreg

    def leggi_run(self) -> str | None:
        try:
            with self.w.OpenKey(self.w.HKEY_CURRENT_USER, CHIAVE_RUN) as k:
                return str(self.w.QueryValueEx(k, VALORE_RUN)[0])
        except OSError:
            return None

    def scrivi_run(self, valore: str) -> None:
        with self.w.OpenKey(self.w.HKEY_CURRENT_USER, CHIAVE_RUN, 0, self.w.KEY_SET_VALUE) as k:
            self.w.SetValueEx(k, VALORE_RUN, 0, self.w.REG_SZ, valore)

    def togli_disinstallazione(self) -> None:
        try:
            self.w.DeleteKey(self.w.HKEY_CURRENT_USER, CHIAVE_DISINSTALLA)
        except OSError:
            pass


def togli_la_vecchia(localappdata: str | None = None, attuale: Path | None = None, amministratore: bool | None = None, registro=None,
                     piattaforma: str | None = None) -> bool:
    """
    Al primo avvio non elevato. True se la vecchia cartella è stata tolta. Non alza errori. Mai da elevati e mai con una cartella che non è quella di
    iYokai; la cartella in uso adesso non si tocca.
    """
    from . import tornei_elevazione

    try:
        if not tornei_elevazione.e_windows(piattaforma):
            return False
        if (tornei_elevazione.e_amministratore() if amministratore is None else amministratore):
            return False
        base = localappdata if localappdata is not None else os.environ.get("LOCALAPPDATA", "")
        if not base:
            return False
        vecchia = Path(base) / NOME_VECCHIA
        attuale = Path(attuale or Path(sys.executable).parent).resolve()
        if not vecchia.exists() and not e_collegamento(vecchia):
            return False
        if not e_la_vecchia_di_iyokai(vecchia) or vecchia.resolve() == attuale or vecchia.resolve() in attuale.parents:
            return False
        registro = registro or _Registro()
        run = registro.leggi_run()
        togli_albero(vecchia)
        if vecchia.exists():
            return False
        registro.togli_disinstallazione()
        if run and str(vecchia).lower() in run.lower():
            registro.scrivi_run(f'"{attuale / "iYokai.exe"}" gui --nascosto')
        return True
    except Exception:  # noqa: BLE001 - non deve mai fermare l'avvio
        return False
