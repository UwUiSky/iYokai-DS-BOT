"""
desktop/iyokai_desktop/cartella_sicura.py
=========================================
Le cartelle di lavoro del programma ELEVATO (modalità torneo, D197): pacchetto dell'AC e copia di ffmpeg. Stanno in
`%ProgramData%\\iYokai\\AC\\...`, create con una DACL esplicita (solo SYSTEM e Administrators, controllo completo, niente ereditarietà), mai nel
%TEMP% dell'utente, che qualsiasi suo programma può scrivere. Ogni cartella (anche quelle già esistenti, anche i livelli sopra) si rilegge e si
controlla: proprietario SYSTEM o Administrators, DACL protetta e con soli quei due SID; se non torna ci si ferma (`cartella_non_sicura`). Anche il
percorso di PowerShell e di shutdown.exe si chiede a Windows (System32 vero), non al PATH. Fuori da Windows non fa niente.
Funzioni coperte: SPEC D.20 (TR1, #179, D197, D199, D200)
Dipende da: ac_avvio.py (ErroreAc, importato al momento: ac_avvio importa aggiornamenti, che importa questo modulo)
"""

from __future__ import annotations

import re
import secrets
import sys
from pathlib import Path

from . import nativo


def _errore(_codice: str = ""):
    from .ac_avvio import ErroreAc

    return ErroreAc("cartella_non_sicura")

# proprietario Administrators; DACL protetta (P) e senza ereditarietà dall'alto; solo SYSTEM e Administrators, controllo completo, ereditato dai figli
SDDL_SICURO = "O:BAD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)"
_SID_AMMESSI = {"SY", "BA", "S-1-5-18", "S-1-5-32-544"}
_ACE = re.compile(r"\(([^()]*)\)")
FILE_ATTRIBUTE_REPARSE_POINT = 0x400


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

    def programmi(self) -> list[Path]:
        """Le cartelle Programmi che dice Windows (64 e 32 bit), mai le variabili d'ambiente."""
        trovate = []
        for csidl in (0x26, 0x2A):  # CSIDL_PROGRAM_FILES, CSIDL_PROGRAM_FILESX86
            buf = self.c.create_unicode_buffer(520)
            if self.shell.SHGetFolderPathW(None, csidl, None, 0, buf) == 0 and buf.value:
                trovate.append(Path(buf.value))
        return trovate

    def sid_processo(self) -> str:
        """Il SID dell'utente del token del processo (TokenUser), come testo. Mai da variabili d'ambiente."""
        c, w = self.c, self.w
        self.advapi.OpenProcessToken.argtypes = [c.c_void_p, w.DWORD, c.POINTER(c.c_void_p)]
        self.kernel.GetCurrentProcess.restype = c.c_void_p
        token = c.c_void_p()
        if not self.advapi.OpenProcessToken(self.kernel.GetCurrentProcess(), 0x8, c.byref(token)):  # TOKEN_QUERY
            raise _errore()
        try:
            return self._sid_del_token(token)
        finally:
            self.kernel.CloseHandle(token)

    def _sid_del_token(self, token) -> str:
        c, w = self.c, self.w
        self.advapi.GetTokenInformation.argtypes = [c.c_void_p, w.DWORD, c.c_void_p, w.DWORD, c.POINTER(w.DWORD)]
        dimensione = w.DWORD()
        self.advapi.GetTokenInformation(token, 1, None, 0, c.byref(dimensione))  # TokenUser; la prima chiamata dice quanto serve
        if not 0 < dimensione.value <= 1024:
            raise _errore()
        buf = c.create_string_buffer(dimensione.value)
        if not self.advapi.GetTokenInformation(token, 1, buf, dimensione.value, c.byref(dimensione)):
            raise _errore()
        sid_ptr = c.cast(buf, c.POINTER(c.c_void_p))[0]
        testo = c.c_wchar_p()
        if not self.advapi.ConvertSidToStringSidW(c.c_void_p(sid_ptr), c.byref(testo)):
            raise _errore()
        valore = testo.value
        self.kernel.LocalFree(testo)
        return valore

    def sid_interattivo(self) -> str:
        """
        L'utente che siede al PC: da WTSQueryUserToken sulla sessione della console (serve il privilegio di SYSTEM); se non c'è (programma elevato da un
        amministratore normale) vale il token del processo, che con l'UAC dello stesso account è la stessa persona.
        """
        c, w = self.c, self.w
        try:
            wts = c.WinDLL("wtsapi32", use_last_error=True)
            sessione = self.kernel.WTSGetActiveConsoleSessionId()
            token = c.c_void_p()
            wts.WTSQueryUserToken.argtypes = [w.ULONG, c.POINTER(c.c_void_p)]
            if sessione != 0xFFFFFFFF and wts.WTSQueryUserToken(sessione, c.byref(token)):
                try:
                    return self._sid_del_token(token)
                finally:
                    self.kernel.CloseHandle(token)
        except OSError:
            pass
        return self.sid_processo()

    def leggi_file(self, percorso: Path, tetto: int) -> bytes:
        """
        Un file letto da un handle aperto SENZA seguire i collegamenti: se è un reparse point o una cartella, o più grande del `tetto`, ci si ferma.
        Attributi, dimensione e contenuto vengono dallo stesso handle.
        """
        c, w = self.c, self.w

        class INFO(c.Structure):
            _fields_ = [("attributi", w.DWORD), ("creazione", w.DWORD * 2), ("accesso", w.DWORD * 2), ("scrittura", w.DWORD * 2),
                        ("serie", w.DWORD), ("alto", w.DWORD), ("basso", w.DWORD), ("link", w.DWORD), ("indice_alto", w.DWORD), ("indice_basso", w.DWORD)]

        self.kernel.CreateFileW.restype = c.c_void_p
        self.kernel.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, c.c_void_p, w.DWORD, w.DWORD, c.c_void_p]
        self.kernel.CloseHandle.argtypes = [c.c_void_p]
        self.kernel.GetFileInformationByHandle.argtypes = [c.c_void_p, c.POINTER(INFO)]
        self.kernel.ReadFile.argtypes = [c.c_void_p, c.c_void_p, w.DWORD, c.POINTER(w.DWORD), c.c_void_p]
        # GENERIC_READ; condivisione lettura e cancellazione; OPEN_EXISTING; OPEN_REPARSE_POINT
        handle = self.kernel.CreateFileW(str(percorso), 0x80000000, 5, None, 3, 0x00200000, None)
        if handle in (None, c.c_void_p(-1).value):
            raise OSError("file non apribile")
        try:
            info = INFO()
            if not self.kernel.GetFileInformationByHandle(handle, c.byref(info)) or info.attributi & (FILE_ATTRIBUTE_REPARSE_POINT | 0x10):
                raise OSError("collegamento o cartella")
            if info.alto or info.basso > tetto:
                raise OSError("file troppo grande")
            buf = c.create_string_buffer(max(1, info.basso))
            letti = w.DWORD()
            if info.basso and not self.kernel.ReadFile(handle, buf, info.basso, c.byref(letti), None):
                raise OSError("lettura non riuscita")
            return buf.raw[:letti.value] if info.basso else b""
        finally:
            self.kernel.CloseHandle(handle)

    def apri_file(self, percorso: Path):
        """Come `leggi_file`, ma senza leggere tutto: dà un file Python sull'handle controllato (attributi dallo stesso handle)."""
        import msvcrt
        import os

        c, w = self.c, self.w

        class INFO(c.Structure):
            _fields_ = [("attributi", w.DWORD), ("creazione", w.DWORD * 2), ("accesso", w.DWORD * 2), ("scrittura", w.DWORD * 2),
                        ("serie", w.DWORD), ("alto", w.DWORD), ("basso", w.DWORD), ("link", w.DWORD), ("indice_alto", w.DWORD), ("indice_basso", w.DWORD)]

        self.kernel.CreateFileW.restype = c.c_void_p
        self.kernel.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, c.c_void_p, w.DWORD, w.DWORD, c.c_void_p]
        self.kernel.CloseHandle.argtypes = [c.c_void_p]
        self.kernel.GetFileInformationByHandle.argtypes = [c.c_void_p, c.POINTER(INFO)]
        handle = self.kernel.CreateFileW(str(percorso), 0x80000000, 5, None, 3, 0x00200000, None)  # GENERIC_READ; lettura e cancellazione condivise; OPEN_REPARSE_POINT
        if handle in (None, c.c_void_p(-1).value):
            raise OSError("file non apribile")
        info = INFO()
        if not self.kernel.GetFileInformationByHandle(handle, c.byref(info)) or info.attributi & (FILE_ATTRIBUTE_REPARSE_POINT | 0x10):
            self.kernel.CloseHandle(handle)
            raise OSError("collegamento o cartella")
        return os.fdopen(msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY), "rb")  # type: ignore[attr-defined]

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
        """
        Proprietario e DACL letti da un handle aperto SENZA seguire i collegamenti (FILE_FLAG_OPEN_REPARSE_POINT): se il livello è una giunzione o un
        link simbolico (reparse point) ci si ferma (`cartella_non_sicura`). Attributi e DACL vengono dallo stesso handle: niente scambio in mezzo.
        """
        c, w = self.c, self.w

        class INFO(c.Structure):
            _fields_ = [("attributi", w.DWORD), ("creazione", w.DWORD * 2), ("accesso", w.DWORD * 2), ("scrittura", w.DWORD * 2),
                        ("serie", w.DWORD), ("alto", w.DWORD), ("basso", w.DWORD), ("link", w.DWORD), ("indice_alto", w.DWORD), ("indice_basso", w.DWORD)]

        self.kernel.CreateFileW.restype = c.c_void_p
        self.kernel.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, c.c_void_p, w.DWORD, w.DWORD, c.c_void_p]
        self.kernel.CloseHandle.argtypes = [c.c_void_p]
        self.kernel.GetFileInformationByHandle.argtypes = [c.c_void_p, c.POINTER(INFO)]
        self.advapi.GetSecurityInfo.argtypes = [c.c_void_p, w.DWORD, w.DWORD, c.c_void_p, c.c_void_p, c.c_void_p, c.c_void_p, c.POINTER(c.c_void_p)]
        # READ_CONTROL | FILE_READ_ATTRIBUTES; condivisione piena; OPEN_EXISTING; BACKUP_SEMANTICS | OPEN_REPARSE_POINT
        handle = self.kernel.CreateFileW(str(percorso), 0x20000 | 0x80, 7, None, 3, 0x02000000 | 0x00200000, None)
        if handle in (None, c.c_void_p(-1).value):
            raise _errore()
        sd, testo = c.c_void_p(), c.c_wchar_p()
        try:
            info = INFO()
            if not self.kernel.GetFileInformationByHandle(handle, c.byref(info)) or info.attributi & FILE_ATTRIBUTE_REPARSE_POINT:
                raise _errore()
            # OWNER_SECURITY_INFORMATION | DACL_SECURITY_INFORMATION, SE_FILE_OBJECT
            if self.advapi.GetSecurityInfo(handle, 1, 0x1 | 0x4, None, None, None, None, c.byref(sd)) != 0:
                raise _errore()
        finally:
            self.kernel.CloseHandle(handle)
        try:
            if not self.advapi.ConvertSecurityDescriptorToStringSecurityDescriptorW(sd, 1, 0x1 | 0x4, c.byref(testo), None):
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
    """Cancella una cartella di lavoro creata da `crea_cartella_di_lavoro` (dopo l'installazione, riuscita o no), senza seguire collegamenti. Non alza errori."""
    from .vecchia_installazione import togli_albero

    try:
        togli_albero(lavoro)
    except Exception:  # noqa: BLE001
        pass


def togli_cartelle_di_lavoro(api=None) -> None:
    """
    Alla pulizia finale e dopo l'installazione: via pacchetto e copia di ffmpeg. Prima si rileggono tutti i livelli (nessun collegamento, proprietario e
    DACL giusti): se uno non torna non si cancella niente. Non alza errori.
    """
    if not sys.platform.startswith("win") and api is None:
        return
    try:
        from .vecchia_installazione import togli_albero

        api = api or ApiWindows()
        radice = radice_ac(api)
        for nome in ("pacchetto", "ffmpeg"):
            cartella = radice / nome
            if not cartella.exists():
                continue
            if sddl_sicuro(api.leggi_sddl(cartella)):
                togli_albero(cartella)
    except Exception:  # noqa: BLE001 - non deve mai fermare la pulizia
        pass


def percorso_powershell(api=None) -> str:
    """`<System32 vero>\\WindowsPowerShell\\v1.0\\powershell.exe`: lo dà Windows (GetSystemDirectoryW), non il PATH né una variabile d'ambiente."""
    api = api or ApiWindows()
    return str(api.system32() / "WindowsPowerShell" / "v1.0" / "powershell.exe")


def percorso_shutdown(api=None) -> str:
    """`<System32 vero>\\shutdown.exe`, chiesto a Windows (GetSystemDirectoryW): il programma elevato non lancia mai un nome nudo."""
    api = api or ApiWindows()
    return str(api.system32() / "shutdown.exe")


def percorso_tasklist(api=None) -> str:
    """`<System32 vero>\\tasklist.exe`: chiesto a Windows, mai il nome nudo."""
    api = api or ApiWindows()
    return str(api.system32() / "tasklist.exe")


def cartella_dati(nome: str, api=None) -> Path:
    """`<radice AC>\\<nome>`: una cartella fissa per dati del programma elevato (solo SYSTEM e Administrators), controllata a ogni uso."""
    if not re.fullmatch(r"[a-z]{3,20}", nome):
        raise _errore()
    api = api or ApiWindows()
    cartella = radice_ac(api) / nome
    _assicura(api, cartella)
    return cartella


def powershell_sicuro() -> str:
    """Per ogni uso di PowerShell: su Windows il percorso assoluto di System32 (mai il nome nudo: Windows cercherebbe prima nella cartella del programma). Altrove il nome."""
    if not sys.platform.startswith("win"):
        return "powershell"
    try:
        return percorso_powershell()
    except Exception:  # noqa: BLE001 - non deve mai fermare la pulizia
        return "powershell"


# ---------------------------------------------------------------- l'installazione del programma (D198)
TRUSTED_INSTALLER = "S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464"
_FIDATI_INSTALLAZIONE = {"SY", "BA", "S-1-5-18", "S-1-5-32-544", TRUSTED_INSTALLER}
_SCRITTURA = 0x2 | 0x4 | 0x10 | 0x40 | 0x100 | 0x10000 | 0x40000 | 0x80000 | 0x40000000 | 0x10000000  # scrivi dati/crea file (0x2), append/crea cartelle (0x4), scrivi attributi estesi (0x10), cancella figli (0x40), scrivi attributi (0x100), cancella, DAC, proprietario, scrittura e tutto generici
_DIRITTI = {"GA": 0x10000000, "GR": 0x80000000, "GW": 0x40000000, "GX": 0x20000000, "RC": 0x20000, "SD": 0x10000, "WD": 0x40000, "WO": 0x80000,
            "CC": 0x1, "DC": 0x2, "LC": 0x4, "SW": 0x8, "RP": 0x10, "WP": 0x20, "DT": 0x40, "LO": 0x80, "CR": 0x100,
            "FA": 0x1F01FF, "FR": 0x120089, "FW": 0x120116, "FX": 0x1200A0, "KA": 0xF003F, "KR": 0x20019, "KW": 0x20006, "KX": 0x20019}


def _maschera(diritti: str) -> int | None:
    """I diritti di un ACE come numero: `0x...` oppure sigle di due lettere. None se non si capiscono (allora non è sicuro)."""
    if diritti.lower().startswith("0x"):
        try:
            return int(diritti, 16)
        except ValueError:
            return None
    if len(diritti) % 2 or not all(diritti[i:i + 2] in _DIRITTI for i in range(0, len(diritti), 2)):
        return None
    totale = 0
    for i in range(0, len(diritti), 2):
        totale |= _DIRITTI[diritti[i:i + 2]]
    return totale


def sddl_non_scrivibile_dagli_utenti(sddl: str) -> bool:
    """
    Per la cartella del programma e il suo eseguibile (D198): il proprietario è SYSTEM, Administrators o TrustedInstaller, e nessun altro SID ha
    un permesso di scrittura (gli utenti normali possono avere solo lettura/esecuzione). Gli ACE di rifiuto non si contano; quelli «solo
    ereditati dai figli» (IO) non toccano questa cartella. Un ACE che non si capisce = non sicuro.
    """
    if not isinstance(sddl, str) or len(sddl) > 6000:
        return False
    m = re.fullmatch(r"O:([^:()]+)(?:G:[^:()]*)?D:([A-Z]*)((?:\([^()]*\))*)(?:S:.*)?", sddl)
    if not m or m.group(1) not in _FIDATI_INSTALLAZIONE:
        return False
    if "NO_ACCESS_CONTROL" in sddl:
        return False
    for voce in _ACE.findall(m.group(3)):
        parti = voce.split(";")
        if len(parti) < 6 or parti[0] not in ("A", "D", "OA", "OD", "AU", "AL", "ML"):
            return False
        if parti[0] != "A":
            if parti[0] in ("OA",):
                return False  # permesso di oggetto: non si valuta, per sicurezza no
            continue
        flag, sid = parti[1], parti[5]
        if "IO" in flag or sid in _FIDATI_INSTALLAZIONE:
            continue
        maschera = _maschera(parti[2])
        if maschera is None or maschera & _SCRITTURA:
            return False
    return True


def installazione_sicura(api=None, cartella: Path | None = None, compilato: bool | None = None) -> None:
    """
    Prima di `runas` e di nuovo all'avvio da elevati (D198): la cartella del programma deve stare sotto Programmi (lo dice Windows) e la cartella,
    le sue sottocartelle e l'eseguibile non devono essere scrivibili da utenti normali. Se no: `installazione_non_sicura` (niente modalità torneo).
    Fuori dal programma costruito (sviluppo) non controlla.
    """
    from . import integrita

    compilato = integrita.e_compilato() if compilato is None else compilato
    if not compilato:
        return
    from .ac_avvio import ErroreAc

    def no():
        return ErroreAc("installazione_non_sicura")

    try:
        api = api or ApiWindows()
        cartella = Path(cartella or Path(sys.executable).parent).resolve()
        programmi = [p.resolve() for p in api.programmi()]
        if not programmi or not any(p == cartella or p in cartella.parents for p in programmi) or cartella in programmi:
            raise no()
        da_vedere = [cartella, *sorted(d for d in cartella.rglob("*") if d.is_dir())[:200]]
        exe = cartella / Path(sys.executable).name
        if exe.is_file():
            da_vedere.append(exe)
        if not all(sddl_non_scrivibile_dagli_utenti(api.leggi_sddl(p)) for p in da_vedere):
            raise no()
    except Exception as e:  # noqa: BLE001 - qualunque dubbio, anche un errore di lettura dei permessi, vale come «non sicuro»
        if isinstance(e, ErroreAc) and e.codice == "installazione_non_sicura":
            raise
        raise no() from None


# ---------------------------------------------------------------- i rapporti firmati di pulizia (D199)
_SID_UTENTE = re.compile(r"S-1-5-21(?:-\d{1,10}){3,4}")
DIRITTI_RAPPORTI_UTENTE = "0x130089"  # lettura (elenco, dati, attributi, sicurezza) e cancellazione: niente scrittura
_SCRITTURA_RAPPORTI = _SCRITTURA & ~0x10000  # come `_SCRITTURA`, ma la cancellazione (DELETE) all'utente si lascia


def sddl_rapporti(sid_utente: str) -> str:
    """SYSTEM e Administrators controllo completo, l'utente interattivo solo lettura e cancellazione (ereditati dai file), niente ereditarietà dall'alto."""
    if not isinstance(sid_utente, str) or not _SID_UTENTE.fullmatch(sid_utente):
        raise _errore()
    return f"O:BAD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;{DIRITTI_RAPPORTI_UTENTE};;;{sid_utente})"


def sddl_rapporti_sicuro(sddl: str, sid_utente: str) -> bool:
    """Proprietario SYSTEM/Administrators, DACL protetta; SY e BA controllo completo; l'unico altro SID è `sid_utente`, senza diritti di scrittura (solo lettura e cancellazione)."""
    if not isinstance(sddl, str) or len(sddl) > 2000 or not _SID_UTENTE.fullmatch(sid_utente or ""):
        return False
    m = re.fullmatch(r"O:([^:()]+)(?:G:[^:()]*)?D:([A-Z]*)((?:\([^()]*\))+)(?:S:.*)?", sddl)
    if not m or m.group(1) not in _SID_AMMESSI or "P" not in m.group(2):
        return False
    for voce in _ACE.findall(m.group(3)):
        parti = voce.split(";")
        if len(parti) != 6 or parti[0] != "A":
            return False
        if parti[5] in _SID_AMMESSI:
            if parti[2] not in ("FA", "0x1f01ff"):
                return False
        elif parti[5] == sid_utente:
            maschera = _maschera(parti[2])
            if maschera is None or maschera & _SCRITTURA_RAPPORTI:
                return False
        else:
            return False
    return True


def _cartella_per_utente(nome: str, api=None, sid_utente: str | None = None, crea: bool = False) -> Path:
    """
    `%ProgramData%\\iYokai\\AC\\<nome>\\<SID dell'utente>`: ci scrive il programma elevato (`crea=True`: tutti i livelli controllati, l'ultimo creato con la
    DACL già dentro), ci legge e cancella il programma normale (`crea=False`: la cartella dell'utente si controlla da un handle, senza collegamenti; i
    livelli sopra sono di SYSTEM/Administrators e non si possono leggere da utente normale).
    """
    api = api or ApiWindows()
    sid = sid_utente or (api.sid_interattivo() if crea else api.sid_processo())
    if not _SID_UTENTE.fullmatch(sid):
        raise _errore()
    if crea:
        contenitore = radice_ac(api) / nome
        _assicura(api, contenitore)
        cartella = contenitore / sid
        try:
            api.crea(cartella, sddl_rapporti(sid))
        except FileExistsError:
            pass
    else:
        cartella = api.programdata() / "iYokai" / "AC" / nome / sid
    if not sddl_rapporti_sicuro(api.leggi_sddl(cartella), sid):
        raise _errore()
    return cartella


def cartella_rapporti(api=None, sid_utente: str | None = None, crea: bool = False) -> Path:
    """I rapporti firmati della pulizia (D199): `...\\AC\\rapporti\\<SID>`."""
    return _cartella_per_utente("rapporti", api, sid_utente, crea)


def cartella_clip(api=None, sid_utente: str | None = None, crea: bool = False) -> Path:
    """Buffer, sessioni e clip salvate del programma elevato (D200): `...\\AC\\clip\\<SID>`; l'utente le vede, le condivide, le cancella e le sposta, ma non ci scrive."""
    return _cartella_per_utente("clip", api, sid_utente, crea)


def apri_file_sicuro(percorso: Path, api=None):
    """
    Un file aperto in lettura, a pezzi, SENZA seguire i collegamenti (per spostare una clip grande): su Windows un handle con `OPEN_REPARSE_POINT` i cui
    attributi si controllano (niente reparse point né cartelle), altrove (prove) un controllo equivalente. Chi chiama chiude il file.
    """
    if sys.platform.startswith("win") or api is not None:
        return (api or ApiWindows()).apri_file(percorso)
    if percorso.is_symlink() or not percorso.is_file():
        raise OSError("file non ammesso")
    return open(percorso, "rb")


def leggi_file_sicuro(percorso: Path, tetto: int, api=None) -> bytes:
    """Su Windows il file si legge da un handle senza seguire i collegamenti e con un tetto di dimensione; altrove (prove) una lettura normale con gli stessi limiti."""
    if sys.platform.startswith("win") or api is not None:
        return (api or ApiWindows()).leggi_file(percorso, tetto)
    if percorso.is_symlink() or not percorso.is_file() or percorso.stat().st_size > tetto:
        raise OSError("file non ammesso")
    return percorso.read_bytes()


nativo.usa(globals(), "sddl_sicuro", "sddl_non_scrivibile_dagli_utenti", "sddl_rapporti_sicuro")
nativo.usa(globals(), "sddl_rapporti", errore=_errore)
