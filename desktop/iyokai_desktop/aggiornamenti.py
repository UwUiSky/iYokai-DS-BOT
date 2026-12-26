"""
desktop/iyokai_desktop/aggiornamenti.py
=======================================
L'aggiornamento automatico di iYokai Desktop (AG, D163, #108). Chiede al servizio il manifesto firmato
(`/api/desktop/versione`), controlla la firma Ed25519 con la chiave pubblica incorporata (firma sbagliata: si ignora e si
avvisa), confronta le versioni (mai una versione più vecchia, mai un manifesto più vecchio dell'ultimo visto), scarica
l'installatore con ripresa, ne controlla dimensione e SHA-256 (e Authenticode, se il rilascio è firmato) e solo allora lo
lancia in silenzio. Un file che non ha passato i controlli non si esegue mai: si butta.
Funzioni coperte: SPEC D.16
Dipende da: servizio.py, impostazioni.py, chiave_rilasci.py
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from . import VERSIONE
from .chiave_rilasci import CHIAVE_PUBBLICA
from . import cartella_sicura, nativo

CANALI = ("stabile", "prova")
INTERVALLO_SECONDI = 6 * 3600
ARGOMENTI_INSTALLATORE = ("/VERYSILENT", "/SUPPRESSMSGBOXES", "/CLOSEAPPLICATIONS", "/NORESTART")
_VERSIONE = re.compile(r"[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}")
_SHA = re.compile(r"[0-9a-f]{64}")
_PERCORSO = re.compile(r"[A-Za-z0-9._\-]{1,120}(/[A-Za-z0-9._\-]{1,120}){1,2}")
MAX_DIMENSIONE_INSTALLATORE = 1024 * 1024 * 1024


class ErroreAggiornamento(Exception):
    """`codice`: `firma_non_valida`, `manifesto_non_valido`, `manifesto_vecchio`, `nessuna_chiave`, `file_non_valido`, `firma_exe_non_valida`..."""

    def __init__(self, codice: str) -> None:
        super().__init__(codice)
        self.codice = codice


@dataclass(frozen=True)
class Esito:
    stato: str  # aggiornato, disponibile, obbligatorio
    versione: str
    note: str = ""
    minima: str = ""
    file: dict | None = None
    authenticode: bool = False


def canonico(dati) -> bytes:
    """La forma che si firma (uguale a `core/rilasci.canonico` del bot e a `scripts/firma_rilascio.py`)."""
    return json.dumps(dati, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def build_dei_file(installati: dict) -> str:
    return hashlib.sha256(canonico(installati)).hexdigest()


def versione_tupla(testo) -> tuple[int, int, int] | None:
    if not isinstance(testo, str) or not _VERSIONE.fullmatch(testo):
        return None
    a, b, c = testo.split(".")
    return int(a), int(b), int(c)


def verifica_firma(dati: dict, firma_b64: str, chiave_b64: str) -> bool:
    try:
        chiave = base64.b64decode(chiave_b64.strip(), validate=True)
        Ed25519PublicKey.from_public_bytes(chiave).verify(base64.b64decode(firma_b64.strip(), validate=True), canonico(dati))
        return True
    except (InvalidSignature, ValueError, TypeError, AttributeError):
        return False


def _file_valido(v) -> bool:
    return (
        isinstance(v, dict) and isinstance(v.get("percorso"), str) and bool(_PERCORSO.fullmatch(v["percorso"])) and ".." not in v["percorso"]
        and isinstance(v.get("sha256"), str) and bool(_SHA.fullmatch(v["sha256"]))
        and type(v.get("dimensione")) is int and 0 < v["dimensione"] <= MAX_DIMENSIONE_INSTALLATORE
        and isinstance(v.get("nome"), str) and v["nome"].lower().endswith(".exe")
    )


def leggi_manifesto(risposta: dict, canale: str, chiave: str | None = None) -> dict:
    """Il manifesto della risposta del servizio, solo se la firma vale, il canale è quello chiesto e la forma è giusta."""
    manifesto = risposta.get("manifesto")
    _controlla_manifesto(manifesto, risposta.get("firma"), canale, CHIAVE_PUBBLICA if chiave is None else chiave)
    return manifesto


def _controlla_manifesto(manifesto, firma, canale: str, chiave: str) -> None:
    if not chiave:
        raise ErroreAggiornamento("nessuna_chiave")
    if not isinstance(manifesto, dict) or not isinstance(firma, str) or not verifica_firma(manifesto, firma, chiave):
        raise ErroreAggiornamento("firma_non_valida")
    if (
        manifesto.get("canale") != canale or versione_tupla(manifesto.get("versione")) is None or versione_tupla(manifesto.get("minima")) is None
        or type(manifesto.get("firmato_il")) is not int or manifesto["firmato_il"] <= 0
        or not isinstance(manifesto.get("file"), list) or not manifesto["file"] or not all(_file_valido(v) for v in manifesto["file"])
    ):
        raise ErroreAggiornamento("manifesto_non_valido")


def valuta(manifesto: dict, corrente: str = VERSIONE, lingua: str = "it", ultima_firma: int = 0, reinstalla: bool = False) -> Esito:
    """
    `aggiornato` (stessa versione o più nuova di quella offerta: mai tornare indietro), `disponibile` o `obbligatorio` (la versione
    in uso è sotto la `minima`). `reinstalla`: la stessa versione si offre di nuovo (riparazione). Un manifesto firmato prima dell'ultimo già visto (`ultima_firma`) è un
    manifesto rimandato: si rifiuta, sempre. Per ritirare un rilascio l'owner firma di nuovo quello di prima.
    """
    stato, note = _giudica(manifesto, corrente, lingua, ultima_firma, reinstalla)
    if stato == "aggiornato":
        return Esito(stato, manifesto["versione"], minima=manifesto["minima"])
    return Esito(stato, manifesto["versione"], note, manifesto["minima"], manifesto["file"][0], bool(manifesto.get("authenticode")))


def _giudica(manifesto: dict, corrente: str, lingua: str, ultima_firma: int, reinstalla: bool) -> tuple[str, str]:
    """Lo stato e le note nella lingua dell'utente."""
    offerta, adesso, minima = versione_tupla(manifesto["versione"]), versione_tupla(corrente), versione_tupla(manifesto["minima"])
    if manifesto["firmato_il"] < ultima_firma:
        raise ErroreAggiornamento("manifesto_vecchio")
    obbligatorio = adesso is None or adesso < minima
    if adesso is not None and (offerta < adesso or (offerta == adesso and not reinstalla)):
        return "aggiornato", ""
    note = manifesto.get("note") or {}
    testo = note.get(lingua) or note.get(lingua.split("-")[0]) or note.get("it") or ""
    return "obbligatorio" if obbligatorio else "disponibile", str(testo)[:600]


def sha256_file(percorso: Path) -> str:
    h = hashlib.sha256()
    with open(percorso, "rb") as f:
        for pezzo in iter(lambda: f.read(1024 * 1024), b""):
            h.update(pezzo)
    return h.hexdigest()


def firma_authenticode_valida(percorso: Path, lancia=subprocess.run) -> bool:
    """Solo su Windows: `Get-AuthenticodeSignature` dice `Valid`. Lista di argomenti, nessuna shell, il percorso non diventa codice."""
    if not sys.platform.startswith("win"):
        return False
    try:
        r = lancia(
            [cartella_sicura.powershell_sicuro(), "-NoProfile", "-NonInteractive", "-Command", "(Get-AuthenticodeSignature -LiteralPath $args[0]).Status", str(percorso)],
            capture_output=True, text=True, timeout=60, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return r.returncode == 0 and r.stdout.strip() == "Valid"


def cartella_scarico() -> Path:
    """Una cartella dentro la temporanea, sempre la stessa (così un download interrotto riprende)."""
    cartella = Path(tempfile.gettempdir()) / "iyokai-desktop-aggiornamento"
    cartella.mkdir(parents=True, exist_ok=True)
    return cartella


_SHA_ATTESI: dict[str, str] = {}  # percorso dell'installatore scaricato -> SHA-256 del manifesto firmato (ricontrollato prima del lancio)


@contextmanager
def tieni_bloccato(percorso: Path, sha256: str | None = None):
    """
    Il file dell'installatore si apre con condivisione solo in LETTURA (su Windows nessun altro può scriverlo, sostituirlo o cancellarlo finché
    questo handle è aperto), si ricontrolla lo SHA-256 DA QUELL'HANDLE e solo allora si lancia: tra il controllo e `runas` non c'è modo di
    scambiare il file. (La cartella sicura di `cartella_sicura` non va bene: un programma senza permessi di amministratore non ci può scrivere.)
    `installatore_modificato` se lo SHA non torna, `installatore_non_verificato` se non c'è uno SHA con cui confrontarlo.
    """
    atteso = sha256 or _SHA_ATTESI.get(str(percorso))
    if not atteso:
        raise ErroreAggiornamento("installatore_non_verificato")
    if sys.platform.startswith("win"):
        import ctypes
        import msvcrt
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateFileW.restype = ctypes.c_void_p
        kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
        # GENERIC_READ; FILE_SHARE_READ soltanto (niente scrittura, niente cancellazione); OPEN_EXISTING; FILE_FLAG_OPEN_REPARSE_POINT: un collegamento non si segue
        handle = kernel.CreateFileW(str(percorso), 0x80000000, 0x1, None, 3, 0x00200000, None)
        if handle in (None, ctypes.c_void_p(-1).value):
            raise ErroreAggiornamento("installatore_non_avviato")
        f = os.fdopen(msvcrt.open_osfhandle(handle, os.O_RDONLY), "rb")
    else:
        try:
            f = open(percorso, "rb")
        except OSError:
            raise ErroreAggiornamento("installatore_non_avviato") from None
    with f:
        h = hashlib.sha256()
        for pezzo in iter(lambda: f.read(1024 * 1024), b""):
            h.update(pezzo)
        if h.hexdigest() != atteso:
            raise ErroreAggiornamento("installatore_modificato")
        f.seek(0)
        yield f


def prepara(servizio, esito: Esito, cartella: Path, avanzamento=None, fermati=None, firma_exe=firma_authenticode_valida) -> Path:
    """
    Scarica l'installatore (con ripresa), controlla dimensione e SHA-256 (fatto da `servizio.scarica_rilascio`) e, se il
    rilascio è firmato, Authenticode. Torna il percorso pronto da lanciare. Un file che non passa si cancella.
    """
    assert esito.file is not None and esito.stato != "aggiornato"
    voce = esito.file
    destinazione = cartella / voce["nome"]
    servizio.scarica_rilascio(voce["percorso"], destinazione, voce["dimensione"], voce["sha256"], avanzamento, fermati)
    if esito.authenticode and not firma_exe(destinazione):
        destinazione.unlink(missing_ok=True)
        raise ErroreAggiornamento("firma_exe_non_valida")
    _SHA_ATTESI[str(destinazione)] = voce["sha256"]
    return destinazione


def avvia_installatore(percorso: Path, lancia=None, shell32=None, sha256: str | None = None, blocca=None) -> None:
    """
    Lancia Inno Setup in silenzio, staccato dal programma (che poi si chiude). Mai con una shell. L'installatore è per macchina (D198): su
    Windows parte con `ShellExecute runas`, cioè Windows chiede il permesso (una volta per aggiornamento); `Popen` non può avviare un eseguibile
    che chiede l'amministratore (errore 740). Il file resta aperto senza permesso di scrittura e SHA-256 ricontrollato fino al lancio (`tieni_bloccato`):
    il %TEMP% lo può scrivere ogni programma dell'utente. `lancia`, `blocca` servono alle prove.
    """
    if lancia is None and sys.platform.startswith("win"):
        import ctypes

        with (blocca or tieni_bloccato)(percorso, sha256):
            esito = (shell32 or ctypes.windll.shell32).ShellExecuteW(None, "runas", str(percorso), subprocess.list2cmdline(list(ARGOMENTI_INSTALLATORE)), None, 0)  # type: ignore[attr-defined]
        if int(esito) <= 32:  # la persona ha detto no al permesso, o Windows non l'ha avviato
            raise ErroreAggiornamento("installatore_non_avviato")
        return
    flag = 0
    if sys.platform.startswith("win"):
        flag = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    (lancia or subprocess.Popen)([str(percorso), *ARGOMENTI_INSTALLATORE], close_fds=True, creationflags=flag, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


nativo.usa(globals(), "canonico", "build_dei_file", "versione_tupla", "verifica_firma", "sha256_file")
nativo.usa(globals(), "_controlla_manifesto", "_giudica", errore=ErroreAggiornamento)
