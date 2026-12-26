"""
desktop/iyokai_desktop/tornei_elevazione.py
===========================================
La modalità torneo (D197): per un torneo con l'AC il programma si riavvia da solo chiedendo il permesso di amministratore (`runas`) e
resta elevato solo finché dura il torneo. Mai un avvio con Windows elevato: la voce «Avvia con Windows» è e resta quella normale, così
dopo il riavvio finale il programma riparte come utente normale. Fuori da Windows non fa niente.
Funzioni coperte: SPEC D.19 (#179, D197)
"""

from __future__ import annotations

import ctypes
import re
import subprocess
import sys

from . import nativo

SW_HIDE, SW_SHOWNORMAL = 0, 1
ARGOMENTO_TORNEO = "--modalita-torneo"


def e_windows(piattaforma: str | None = None) -> bool:
    return (piattaforma or sys.platform).startswith("win")


def e_amministratore(piattaforma: str | None = None) -> bool:
    return e_windows(piattaforma) and _amministratore()


def _amministratore() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())  # type: ignore[attr-defined]
    except (AttributeError, OSError):
        return False


def riga_di_comando(argomenti: list[str]) -> str:
    """Gli argomenti in una riga sola, ognuno tra virgolette se serve, come li rilegge un programma di Windows."""
    return subprocess.list2cmdline(argomenti)


def esegui_da_amministratore(exe: str, riga: str, visibile: bool) -> bool:
    """`runas`: Windows chiede il permesso alla persona. False se ha detto no. Nessuna shell."""
    try:
        esito = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, riga, None, SW_SHOWNORMAL if visibile else SW_HIDE)  # type: ignore[attr-defined]
    except (AttributeError, OSError):
        return False
    return int(esito) > 32  # ShellExecute: sopra 32 è riuscita


def serve_elevazione(torneo_in_corso: bool, amministratore: bool, piattaforma: str | None = None) -> bool:
    """Elevato solo per un torneo con l'AC in corso; chi lo è già non si riavvia, chi non ha un torneo non si eleva."""
    return e_windows(piattaforma) and torneo_in_corso and not amministratore


def riavvia_elevato(argomenti: list[str], congelato: bool | None = None, eseguibile: str | None = None) -> bool:
    """
    Rilancia il programma con `runas` (Windows chiede il permesso). True se Windows ha accettato la richiesta (poi il chiamante esce);
    False se la persona ha detto no o non siamo su Windows: il programma resta com'è e il torneo lo dirà. Gli argomenti sono una lista:
    nessuna shell, nessun testo di altri nella riga.
    """
    if not e_windows():
        return False
    congelato = bool(getattr(sys, "frozen", False)) if congelato is None else congelato
    exe = eseguibile or sys.executable
    parametri = list(argomenti) if congelato else ["-m", "iyokai_desktop", *argomenti]
    return esegui_da_amministratore(exe, riga_di_comando(parametri), True)


def pid_del_gioco(nome_gioco: str, elenco: str | None = None) -> int:
    """
    Il pid del processo del gioco del torneo (serve all'inventario delle finestre di `ac_overlay`): l'eseguibile ha il nome del gioco o viceversa
    (da 3 lettere in su). 0 se non c'è o fuori da Windows. `elenco`: il CSV di `tasklist`, per le prove.
    """
    if elenco is None and not e_windows():
        return 0
    return _pid_del_gioco(nome_gioco or "", _processi() if elenco is None else _dal_csv(elenco))


def _dal_csv(elenco: str) -> list[tuple[str, int]]:
    import csv
    import io

    return [(r[0], int(r[1])) for r in csv.reader(io.StringIO(elenco[:1_000_000])) if len(r) >= 2 and r[1].isdigit()]


def _processi() -> list[tuple[str, int]]:
    """Nome dell'eseguibile e PID di tutti i processi, vuoto se Windows non lo dice."""
    try:
        from . import cartella_sicura

        # il programma può essere elevato: percorso assoluto di System32, mai il nome nudo (Windows cercherebbe prima nella cartella del programma)
        comando = [cartella_sicura.percorso_tasklist(), "/FO", "CSV", "/NH"]
        return _dal_csv(subprocess.run(comando, capture_output=True, text=True, timeout=15, check=False).stdout)
    except Exception:  # noqa: BLE001 - nessun elenco: nessun pid
        return []


def _pid_del_gioco(nome_gioco: str, processi: list[tuple[str, int]]) -> int:
    def lettere(testo: str) -> str:
        return re.sub(r"[^a-z0-9]", "", testo.lower())

    gioco = lettere(nome_gioco)
    if len(gioco) < 3:
        return 0
    trovati = [pid for exe, pid in processi if len(nome := lettere(exe.lower().removesuffix(".exe"))) >= 3 and (nome in gioco or gioco in nome)]
    return min(trovati, default=0)


nativo.usa(globals(), "riga_di_comando", "_pid_del_gioco")
nativo.usa_su_windows(globals(), "_amministratore", "esegui_da_amministratore", "_processi")
