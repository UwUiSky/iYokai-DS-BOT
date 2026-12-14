"""
desktop/iyokai_desktop/cartella_sicura.py
=========================================
Le cartelle di lavoro del programma ELEVATO (modalità torneo, D197): pacchetto dell'AC e copia di ffmpeg. Stanno in
`%ProgramData%\\iYokai\\AC\\...`, create con una DACL esplicita (solo SYSTEM e Administrators, controllo completo, niente ereditarietà), mai nel
%TEMP% dell'utente, che qualsiasi suo programma può scrivere. Ogni cartella (anche quelle già esistenti, anche i livelli sopra) si rilegge e si
controlla: proprietario SYSTEM o Administrators, DACL protetta e con soli quei due SID; se non torna ci si ferma (`cartella_non_sicura`). Anche il
percorso di PowerShell si chiede a Windows (System32 vero), non al PATH. Fuori da Windows non fa niente.
Funzioni coperte: SPEC D.20 (TR1, #179, D197)
Dipende da: ac_avvio.py (ErroreAc, importato al momento: ac_avvio importa aggiornamenti, che importa questo modulo)
"""

from __future__ import annotations

import re
import secrets
import shutil
import sys
from pathlib import Path


def _errore():
    from .ac_avvio import ErroreAc

    return ErroreAc("cartella_non_sicura")

# proprietario Administrators; DACL protetta (P) e senza ereditarietà dall'alto; solo SYSTEM e Administrators, controllo completo, ereditato dai figli
SDDL_SICURO = "O:BAD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)"
_SID_AMMESSI = {"SY", "BA", "S-1-5-18", "S-1-5-32-544"}
_ACE = re.compile(r"\(([^()]*)\)")


def sddl_sicuro(sddl: str) -> bool:
    """True solo se il proprietario è SYSTEM o Administrators e la DACL è protetta e dà accesso solo a quei due SID (nessun ACE di rifiuto strano)."""
    if not isinstance(sddl, str) or len(sddl) > 2000:
        return False
    m = re.fullmatch(r"O:([^:()]+)(?:G:[^:()]*)?D:([A-Z]*)((?:\([^()]*\))+)(?:S:.*)?", sddl)
    if not m or m.group(1) not in _SID_AMMESSI or "P" not in m.group(2):
        return False
    voci = _ACE.findall(m.group(3))
    if not voci:
        return False
    for v in voci:
        parti = v.split(";")
        if len(parti) != 6 or parti[0] != "A" or parti[5] not in _SID_AMMESSI or parti[2] not in ("FA", "0x1f01ff"):
            return False
    return True


class ApiWindows:
    """Le chiamate a Windows (ctypes). Provate sul PC vero: qui non si possono provare."""

    def __init__(self) -> None:
        import ctypes
        from ctypes import wintypes

        self.c, self.w = ctypes, wintypes
        self.advapi = ctypes.WinDLL("advapi32", use_last_error=True)
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.shell = ctypes.WinDLL("shell32", use_last_error=True)

    def programdata(self) -> Path:
        buf = self.c.create_unicode_buffer(520)
        if self.shell.SHGetFolderPathW(None, 0x23, None, 0, buf) != 0:  # CSIDL_COMMON_APPDATA
            raise _errore()
        return Path(buf.value)

    def system32(self) -> Path:
        buf = self.c.create_unicode_buffer(520)
        if not self.kernel.GetSystemDirectoryW(buf, 520):
            raise _errore()
        return Path(buf.value)

    def crea(self, percorso: Path, sddl: str) -> None:
        """CreateDirectoryW con la DACL già dentro (nessun momento in cui la cartella è aperta a tutti). Errore se esiste già."""
        class SA(self.c.Structure):
            _fields_ = [("nLength", self.w.DWORD), ("lpSecurityDescriptor", self.c.c_void_p), ("bInheritHandle", self.w.BOOL)]

        sd = self.c.c_void_p()
        if not self.advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW(sddl, 1, self.c.byref(sd), None):
            raise _errore()
        try:
            sa = SA(self.c.sizeof(SA), sd, False)
            if not self.kernel.CreateDirectoryW(str(percorso), self.c.byref(sa)):
                raise FileExistsError(str(percorso))
        finally:
            self.kernel.LocalFree(sd)

    def leggi_sddl(self, percorso: Path) -> str:
        sd, testo = self.c.c_void_p(), self.c.c_wchar_p()
        # OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION, SE_FILE_OBJECT
        if self.advapi.GetNamedSecurityInfoW(str(percorso), 1, 0x1 | 0x4, None, None, None, None, self.c.byref(sd)) != 0:
            raise _errore()
        try:
            if not self.advapi.ConvertSecurityDescriptorToStringSecurityDescriptorW(sd, 1, 0x1 | 0x4, self.c.byref(testo), None):
                raise _errore()
            valore = testo.value
            self.kernel.LocalFree(testo)
            return valore
        finally:
            self.kernel.LocalFree(sd)


def _assicura(api, percorso: Path) -> None:
    """Il livello c'è e vale: se non c'è si crea con la DACL giusta, se c'è si rilegge. Mai fidarsi di una cartella già lì."""
    try:
        api.crea(percorso, SDDL_SICURO)
    except FileExistsError:
        pass
    if not sddl_sicuro(api.leggi_sddl(percorso)):
        raise _errore()


def radice_ac(api=None) -> Path:
    """`%ProgramData%\\iYokai\\AC`, con tutti e due i livelli controllati."""
    api = api or ApiWindows()
    radice = api.programdata() / "iYokai"
    _assicura(api, radice)
    radice = radice / "AC"
    _assicura(api, radice)
    return radice


def crea_cartella_di_lavoro(nome: str, api=None) -> Path:
    """Una cartella NUOVA e casuale in `<radice>\\<nome>\\`, creata ed esclusiva (non può esserci già). Solo Windows."""
    if not re.fullmatch(r"[a-z]{3,20}", nome):
        raise _errore()
    api = api or ApiWindows()
    contenitore = radice_ac(api) / nome
    _assicura(api, contenitore)
    lavoro = contenitore / secrets.token_hex(16)
    api.crea(lavoro, SDDL_SICURO)  # esiste già = FileExistsError: ci si ferma
    if not sddl_sicuro(api.leggi_sddl(lavoro)):
        raise _errore()
    return lavoro


def togli_lavoro(lavoro: Path) -> None:
    """Cancella una cartella di lavoro creata da `crea_cartella_di_lavoro` (dopo l'installazione, riuscita o no). Non alza errori."""
    shutil.rmtree(lavoro, ignore_errors=True)


def togli_cartelle_di_lavoro(api=None) -> None:
    """Alla pulizia finale e dopo l'installazione: via pacchetto e copia di ffmpeg. Non alza errori."""
    if not sys.platform.startswith("win") and api is None:
        return
    try:
        api = api or ApiWindows()
        for nome in ("pacchetto", "ffmpeg"):
            shutil.rmtree(api.programdata() / "iYokai" / "AC" / nome, ignore_errors=True)
    except Exception:  # noqa: BLE001 - non deve mai fermare la pulizia
        pass


def percorso_powershell(api=None) -> str:
    """`<System32 vero>\\WindowsPowerShell\\v1.0\\powershell.exe`: lo dà Windows (GetSystemDirectoryW), non il PATH né una variabile d'ambiente."""
    api = api or ApiWindows()
    return str(api.system32() / "WindowsPowerShell" / "v1.0" / "powershell.exe")


def powershell_sicuro() -> str:
    """Per ogni uso di PowerShell: su Windows il percorso assoluto di System32 (mai il nome nudo: Windows cercherebbe prima nella cartella del programma). Altrove il nome."""
    if not sys.platform.startswith("win"):
        return "powershell"
    try:
        return percorso_powershell()
    except Exception:  # noqa: BLE001 - non deve mai fermare la pulizia
        return "powershell"
