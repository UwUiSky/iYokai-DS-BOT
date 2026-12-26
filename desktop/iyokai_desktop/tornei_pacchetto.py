r"""
desktop/iyokai_desktop/tornei_pacchetto.py
==========================================
Il pacchetto di iYokai AC di un torneo (D197): costruito di nuovo per quel torneo e quel giocatore, si scarica da `GET /api/ac/pacchetto`
e si installa solo se il manifesto (firmato dall'owner con la chiave dei rilasci alla costruzione, senza nonce: quello sta nella risposta) è di QUEL
torneo e ogni file ha dimensione e SHA-256 attesi. Il primo file è `iyac-ac.zip`: tutto avviene in una cartella di `%ProgramData%\iYokai\AC\pacchetto\<casuale>` (solo SYSTEM e
Administrators, `cartella_sicura.py`), mai nel %TEMP% dell'utente; dopo l'estrazione OGNI file si ricontrolla contro `contenuto` del manifesto
firmato (uno in più o diverso = stop) e solo allora si lancia `powershell.exe` (System32 vero) con `installa.ps1 -Sorgente <cartella> -DesktopExe <iYokai.exe>`. Le impronte di `installati` (`build`) restano sul PC fino alla pulizia finale: servono
per cercare sui dischi le copie dei file.
Funzioni coperte: SPEC D.19 (#179, D197)
Dipende da: ac_avvio.py, aggiornamenti.py, servizio.py
"""

from __future__ import annotations

import hashlib
import ntpath
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from .aggiornamenti import MAX_DIMENSIONE_INSTALLATORE, _PERCORSO, ErroreAggiornamento, verifica_firma
from .ac_avvio import ErroreAc
from .chiave_rilasci import CHIAVE_PUBBLICA
from . import cartella_sicura, nativo

MAX_FILE_PACCHETTO = 20
MAX_VOCI_ZIP = 200
MAX_BYTE_ZIP = 200 * 1024 * 1024
NOME_ZIP = "iyac-ac.zip"
_NONCE = re.compile(r"[0-9a-f]{64}")
_SHA = re.compile(r"[0-9a-f]{64}")
_NOME_ZIP = re.compile(r"[A-Za-z0-9._-]{1,64}(/[A-Za-z0-9._-]{1,64}){0,3}")


def _file_valido(v) -> bool:
    """Un file del pacchetto: percorso del rilascio, impronta, peso e nome sicuro (lo zip del pacchetto, o un eseguibile)."""
    return (
        isinstance(v, dict) and isinstance(v.get("percorso"), str) and bool(_PERCORSO.fullmatch(v["percorso"])) and ".." not in v["percorso"]
        and isinstance(v.get("sha256"), str) and bool(_SHA.fullmatch(v["sha256"]))
        and type(v.get("dimensione")) is int and 0 < v["dimensione"] <= MAX_DIMENSIONE_INSTALLATORE
        and isinstance(v.get("nome"), str) and bool(re.fullmatch(r"[A-Za-z0-9._-]{1,64}\.(zip|exe)", v["nome"]))
    )


def _controlla_pacchetto(risposta, torneo: int, chiave: str) -> None:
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
    contenuto = manifesto.get("contenuto")
    if not isinstance(contenuto, dict) or not 0 < len(contenuto) <= MAX_VOCI_ZIP or "installa.ps1" not in contenuto or not all(
            isinstance(p, str) and _NOME_ZIP.fullmatch(p) and isinstance(v, str) and _SHA.fullmatch(v) for p, v in contenuto.items()):
        raise ErroreAggiornamento("pacchetto_non_valido")
    if any(contenuto.get(p) != v for p, v in installati.items()):
        raise ErroreAggiornamento("pacchetto_non_valido")


def leggi_pacchetto(risposta, torneo: int, chiave: str | None = None) -> dict:
    """
    Il manifesto della risposta, solo se la firma vale, è di questo torneo, ha da 1 a 20 file validi e le impronte `installati` (da dare alla
    pulizia). Il `nonce` è della risposta, non del manifesto. Errori: `pacchetto_non_valido`, `pacchetto_firma_non_valida`, `pacchetto_torneo_diverso`.
    """
    chiave = CHIAVE_PUBBLICA if chiave is None else chiave
    _controlla_pacchetto(risposta, torneo, chiave)
    return risposta["manifesto"]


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
    return {"file": percorsi, "build": list(dict.fromkeys(manifesto["installati"].values())), "contenuto": dict(manifesto["contenuto"])}


def _sha_file(percorso: Path) -> str:
    h = hashlib.sha256()
    with open(percorso, "rb") as f:
        for blocco in iter(lambda: f.read(1024 * 1024), b""):
            h.update(blocco)
    return h.hexdigest()


def estrai(archivio: Path, cartella: Path, contenuto: dict) -> Path:
    """
    Estrae lo zip in una cartella NUOVA e poi ricontrolla OGNI file contro `contenuto` (SHA-256 del manifesto firmato): le voci dello zip devono
    essere esattamente quelle attese, nessun file in più sul disco, nessun collegamento, nessun file diverso. Altrimenti `installazione_non_riuscita`.
    """
    if cartella.exists():
        shutil.rmtree(cartella, ignore_errors=True)
    cartella.mkdir(parents=True)
    radice = cartella.resolve()
    try:
        with zipfile.ZipFile(archivio) as z:
            voci = [v for v in z.infolist() if not v.is_dir()]
            if len(voci) > MAX_VOCI_ZIP or sum(v.file_size for v in voci) > MAX_BYTE_ZIP or sorted(v.filename for v in voci) != sorted(contenuto):
                raise ErroreAc("installazione_non_riuscita")
            for v in voci:
                dest = (cartella / v.filename).resolve()
                if radice not in dest.parents:
                    raise ErroreAc("installazione_non_riuscita")
            z.extractall(cartella)
        trovati = {p.relative_to(cartella).as_posix(): p for p in cartella.rglob("*") if p.is_file() or p.is_symlink()}
        if set(trovati) != set(contenuto) or any(p.is_symlink() or _sha_file(p) != contenuto[n] for n, p in trovati.items()):
            raise ErroreAc("installazione_non_riuscita")
    except (zipfile.BadZipFile, OSError):
        raise ErroreAc("installazione_non_riuscita") from None
    return cartella


def _desktop_installato(exe: str | None, programmi: str) -> str:
    if not isinstance(exe, str) or not exe or "\x00" in exe or not programmi:
        raise ErroreAc("desktop_non_installato")
    atteso = ntpath.normcase(ntpath.join(ntpath.normpath(programmi), "iYokai", "iYokai.exe"))
    if ".." in exe.replace("/", "\\").split("\\") or ntpath.normcase(ntpath.normpath(exe)) != atteso:
        raise ErroreAc("desktop_non_installato")
    return ntpath.normpath(exe)


def desktop_installato(exe: str | None, ambiente=None) -> str:
    """
    SC4-6: il programma che il servizio ammette sulla pipe è SOLO `iYokai.exe` sotto `%ProgramFiles%\\iYokai` (cartella scrivibile solo
    dagli amministratori). Mai `python.exe` (Desktop lanciato dai sorgenti: ogni script di ogni utente passerebbe il controllo).
    Torna il percorso normalizzato o `ErroreAc("desktop_non_installato")`.
    """
    return _desktop_installato(exe, (ambiente if ambiente is not None else os.environ).get("ProgramFiles") or "")


def installa(archivio: Path, contenuto: dict, desktop_exe: str | None = None, lancia=subprocess.run, powershell: str | None = None) -> None:
    """
    `archivio` è in una cartella sicura (`cartella_sicura.crea_cartella_di_lavoro`): lo zip si estrae lì accanto, ogni file si ricontrolla e poi
    parte `installa.ps1 -Sorgente <cartella> -DesktopExe <iYokai.exe>` con il `powershell.exe` di System32 (percorso assoluto). Niente shell.
    Errori: `desktop_non_installato` (non è iYokai.exe installato, SC4-6), `installazione_non_riuscita`.
    """
    exe = desktop_installato(desktop_exe or sys.executable)   # prima di estrarre: dai sorgenti non si installa niente
    cartella = estrai(archivio, archivio.parent / "installa", contenuto)
    script = cartella / "installa.ps1"
    try:
        r = lancia([powershell or cartella_sicura.percorso_powershell(), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(script),
                    "-Sorgente", str(cartella), "-DesktopExe", exe], stdin=subprocess.DEVNULL, capture_output=True, timeout=600, check=False, cwd=str(cartella))
    except (OSError, subprocess.SubprocessError):
        raise ErroreAc("installazione_non_riuscita") from None
    if r.returncode != 0:
        raise ErroreAc("installazione_non_riuscita")


nativo.usa(globals(), "_controlla_pacchetto", errore=ErroreAggiornamento)
nativo.usa(globals(), "_desktop_installato", errore=ErroreAc)
