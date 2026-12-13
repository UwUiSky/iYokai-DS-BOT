"""
desktop/iyokai_desktop/tornei_pacchetto.py
==========================================
Il pacchetto di iYokai AC di un torneo (D197): costruito di nuovo per quel torneo e quel giocatore, si scarica da `GET /api/ac/pacchetto`
e si installa solo se il manifesto (firmato dall'owner con la chiave dei rilasci alla costruzione, senza nonce: quello sta nella risposta) è di QUEL
torneo e ogni file ha dimensione e SHA-256 attesi. Il primo file è `iyac-ac.zip`: si estrae in una cartella nuova e si lancia `installa.ps1
-Sorgente <cartella> -DesktopExe <iYokai.exe>` da elevati. Le impronte di `installati` (`build`) restano sul PC fino alla pulizia finale: servono
per cercare sui dischi le copie dei file.
Funzioni coperte: SPEC D.19 (#179, D197)
Dipende da: ac_avvio.py, aggiornamenti.py, servizio.py
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from .aggiornamenti import MAX_DIMENSIONE_INSTALLATORE, _PERCORSO, ErroreAggiornamento, verifica_firma
from .ac_avvio import ErroreAc
from .chiave_rilasci import CHIAVE_PUBBLICA

MAX_FILE_PACCHETTO = 20
MAX_VOCI_ZIP = 200
MAX_BYTE_ZIP = 200 * 1024 * 1024
NOME_ZIP = "iyac-ac.zip"
_NONCE = re.compile(r"[0-9a-f]{64}")
_SHA = re.compile(r"[0-9a-f]{64}")


def _file_valido(v) -> bool:
    """Un file del pacchetto: percorso del rilascio, impronta, peso e nome sicuro (lo zip del pacchetto, o un eseguibile)."""
    return (
        isinstance(v, dict) and isinstance(v.get("percorso"), str) and bool(_PERCORSO.match(v["percorso"])) and ".." not in v["percorso"]
        and isinstance(v.get("sha256"), str) and bool(_SHA.fullmatch(v["sha256"]))
        and type(v.get("dimensione")) is int and 0 < v["dimensione"] <= MAX_DIMENSIONE_INSTALLATORE
        and isinstance(v.get("nome"), str) and bool(re.fullmatch(r"[A-Za-z0-9._-]{1,64}\.(zip|exe)", v["nome"]))
    )


def leggi_pacchetto(risposta, torneo: int, chiave: str | None = None) -> dict:
    """
    Il manifesto della risposta, solo se la firma vale, è di questo torneo, ha da 1 a 20 file validi e le impronte `installati` (da dare alla
    pulizia). Il `nonce` è della risposta, non del manifesto. Errori: `pacchetto_non_valido`, `pacchetto_firma_non_valida`, `pacchetto_torneo_diverso`.
    """
    chiave = CHIAVE_PUBBLICA if chiave is None else chiave
    if not chiave:
        raise ErroreAggiornamento("nessuna_chiave")
    if not isinstance(risposta, dict):
        raise ErroreAggiornamento("pacchetto_non_valido")
    manifesto, firma, nonce = risposta.get("manifesto"), risposta.get("firma"), risposta.get("nonce")
    if not isinstance(manifesto, dict) or not isinstance(firma, str) or not isinstance(nonce, str) or not _NONCE.fullmatch(nonce):
        raise ErroreAggiornamento("pacchetto_non_valido")
    if not verifica_firma(manifesto, firma, chiave):
        raise ErroreAggiornamento("pacchetto_firma_non_valida")
    if manifesto.get("torneo") != torneo or isinstance(manifesto.get("torneo"), bool):
        raise ErroreAggiornamento("pacchetto_torneo_diverso")
    elenco, installati = manifesto.get("file"), manifesto.get("installati")
    if not isinstance(elenco, list) or not 0 < len(elenco) <= MAX_FILE_PACCHETTO or not all(_file_valido(v) for v in elenco):
        raise ErroreAggiornamento("pacchetto_non_valido")
    if not isinstance(installati, dict) or not 0 < len(installati) <= MAX_FILE_PACCHETTO or not all(
            isinstance(v, str) and _SHA.fullmatch(v) for v in installati.values()):
        raise ErroreAggiornamento("pacchetto_non_valido")
    return manifesto


def scarica_pacchetto(servizio, ac, torneo: int, cartella: Path, chiave: str | None = None, avanzamento=None, fermati=None) -> dict:
    """
    Chiede il pacchetto, controlla il manifesto e scarica ogni file (dimensione e SHA-256 li controlla `scarica_rilascio`). Torna
    `{file: [percorsi], build: [sha256 di installati]}`; il primo file è lo zip del pacchetto.
    """
    manifesto = leggi_pacchetto(ac.pacchetto(servizio, torneo), torneo, chiave)
    cartella.mkdir(parents=True, exist_ok=True)
    percorsi: list[Path] = []
    try:
        for voce in manifesto["file"]:
            destinazione = cartella / voce["nome"]
            servizio.scarica_rilascio(voce["percorso"], destinazione, voce["dimensione"], voce["sha256"], avanzamento, fermati)
            percorsi.append(destinazione)
    except Exception:
        for p in percorsi:
            p.unlink(missing_ok=True)
        raise
    return {"file": percorsi, "build": list(dict.fromkeys(manifesto["installati"].values()))}


def estrai(archivio: Path, cartella: Path) -> Path:
    """Estrae lo zip in una cartella NUOVA: niente percorsi che escono, niente voci strane, tetti su numero e peso. Ritorna la cartella."""
    if cartella.exists():
        shutil.rmtree(cartella, ignore_errors=True)
    cartella.mkdir(parents=True)
    radice = cartella.resolve()
    try:
        with zipfile.ZipFile(archivio) as z:
            voci = z.infolist()
            if len(voci) > MAX_VOCI_ZIP or sum(v.file_size for v in voci) > MAX_BYTE_ZIP:
                raise ErroreAc("installazione_non_riuscita")
            for v in voci:
                dest = (cartella / v.filename).resolve()
                if radice != dest and radice not in dest.parents:
                    raise ErroreAc("installazione_non_riuscita")
            z.extractall(cartella)
    except (zipfile.BadZipFile, OSError):
        raise ErroreAc("installazione_non_riuscita") from None
    return cartella


def installa(archivio: Path, desktop_exe: str | None = None, lancia=subprocess.run) -> None:
    """
    Estrae `iyac-ac.zip` e lancia `installa.ps1 -Sorgente <cartella> -DesktopExe <iYokai.exe>` (il programma è già elevato: modalità torneo).
    Niente shell, un solo argomento per voce. Errore: `installazione_non_riuscita`.
    """
    cartella = estrai(archivio, archivio.parent / "installa")
    script = cartella / "installa.ps1"
    if not script.is_file():
        raise ErroreAc("installazione_non_riuscita")
    exe = desktop_exe or sys.executable
    try:
        r = lancia(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(script),
                    "-Sorgente", str(cartella), "-DesktopExe", exe], stdin=subprocess.DEVNULL, capture_output=True, timeout=600, check=False)
    except (OSError, subprocess.SubprocessError):
        raise ErroreAc("installazione_non_riuscita") from None
    if r.returncode != 0:
        raise ErroreAc("installazione_non_riuscita")
