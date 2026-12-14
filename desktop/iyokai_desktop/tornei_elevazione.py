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
import subprocess
import sys

SW_SHOWNORMAL = 1
ARGOMENTO_TORNEO = "--modalita-torneo"


def e_windows(piattaforma: str | None = None) -> bool:
    return (piattaforma or sys.platform).startswith("win")


def e_amministratore(shell32=None, piattaforma: str | None = None) -> bool:
    if not e_windows(piattaforma):
        return False
    try:
        return bool((shell32 or ctypes.windll.shell32).IsUserAnAdmin())  # type: ignore[attr-defined]
    except (AttributeError, OSError):
        return False


def serve_elevazione(torneo_in_corso: bool, amministratore: bool, piattaforma: str | None = None) -> bool:
    """Elevato solo per un torneo con l'AC in corso; chi lo è già non si riavvia, chi non ha un torneo non si eleva."""
    return e_windows(piattaforma) and torneo_in_corso and not amministratore


def riavvia_elevato(argomenti: list[str], congelato: bool | None = None, shell32=None, eseguibile: str | None = None) -> bool:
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
    try:
        esito = (shell32 or ctypes.windll.shell32).ShellExecuteW(None, "runas", exe, subprocess.list2cmdline(parametri), None, SW_SHOWNORMAL)  # type: ignore[attr-defined]
    except (AttributeError, OSError):
        return False
    return int(esito) > 32  # ShellExecute: sopra 32 è riuscita


def pid_del_gioco(nome_gioco: str, elenco: str | None = None, esegui=subprocess.run) -> int:
    """
    Il pid del processo del gioco del torneo (serve all'inventario delle finestre di `ac_overlay`): l'eseguibile ha il nome del gioco o viceversa
    (da 3 lettere in su). Si legge l'elenco dei processi di Windows (`tasklist`, CSV); 0 se non c'è o fuori da Windows.
    """
    import csv
    import io
    import re

    gioco = re.sub(r"[^a-z0-9]", "", (nome_gioco or "").lower())
    if len(gioco) < 3:
        return 0
    if elenco is None:
        if not e_windows():
            return 0
        try:
            from . import cartella_sicura

            # il programma può essere elevato: percorso assoluto di System32, mai il nome nudo (Windows cercherebbe prima nella cartella del programma)
            elenco = esegui([cartella_sicura.percorso_tasklist(), "/FO", "CSV", "/NH"], capture_output=True, text=True, timeout=15, check=False).stdout
        except Exception:  # noqa: BLE001 - nessun elenco: nessun pid
            return 0
    trovati = []
    for riga in csv.reader(io.StringIO(elenco[:1_000_000])):
        if len(riga) < 2 or not riga[1].isdigit():
            continue
        nome = re.sub(r"[^a-z0-9]", "", riga[0].lower().removesuffix(".exe"))
        if len(nome) >= 3 and (nome in gioco or gioco in nome):
            trovati.append(int(riga[1]))
    return min(trovati) if trovati else 0
