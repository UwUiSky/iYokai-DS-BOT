/*
 * ac_driver/servizio/hwid.c
 * =========================
 * Identificativi del PC per vedere HWID cambiati o falsificati (D205): seriale e UUID del sistema, seriale della scheda e
 * telaio da SMBIOS, MachineGuid e data di installazione di Windows dal registro (sola lettura). Nel rapporto solo SHA-256
 * (il server li rifà in HMAC con la sua chiave) e i bit dei valori di fabbrica. Sezione `hwid` del rapporto (con `pezzi`, da pezzi.c).
 * Tracce dei cambi DOPO l'installazione di Windows (D205-bis), solo conteggi e ore, mai nomi: età di Windows e se è un
 * aggiornamento di funzionalità (Setup\Source OS o profili più vecchi), Discord installato quanto dopo (assente se prima),
 * identificativi della macchina comparsi o tolti dopo: il disco di sistema interno (non rimovibile su tutta la catena dei
 * padri, non USB, SD o VHD, non rienumerato dal driver RST/VMD: stesso modello = stesso disco), le schede di rete PCI fisse
 * e il TPM; i «nuovi» tra i presenti (DIGCF_PRESENT), i «tolti» solo se tolti entro 7 giorni dall'installazione e con tetto;
 * setupapi.dev.log; MAC scelti a mano solo sulle schede fisiche PCI e dopo l'installazione; driver del kernel installati
 * nella finestra (evento 7045 con la sua data) col file tolto; servizi installati dopo. Il server conta quante cose coincidono.
 * Un driver col file tolto non ha più un firmatario da leggere: per questo resta solo un punto di dettaglio (mai nomi liberi).
 * Funzioni coperte: SPEC D.18, D205, D205-bis.
 */
#include "iyac_servizio.h"
#include <setupapi.h>
#include <cfgmgr32.h>
#include <winioctl.h>
#include <winevt.h>
#include "tpm_analisi.h"

#define IYAC_HWID_SMBIOS_MAX   (8u * 1024u * 1024u)
#define IYAC_HWID_MARGINE_S    600u                  /* ciò che succede nei primi 10 minuti è ancora l'installazione */
#define IYAC_HWID_FINESTRA_S   (7u * 24u * 3600u)    /* «dopo l'installazione»: la prima settimana */
#define IYAC_HWID_LOG_MAX      (4u * 1024u * 1024u)  /* di setupapi.dev.log si legge la coda */
#define IYAC_HWID_EVENTI_MAX   1000u
#define IYAC_HWID_DRIVER_MAX   256u
#define IYAC_HWID_TOLTI_MAX    8u
#define IYAC_HWID_DISP_MAX     512u
#define IYAC_HWID_PADRI_MAX    16u
#define IYAC_HWID_ID_MAX       200u
#define IYAC_HWID_FT_SECONDO   10000000ull
#define IYAC_HWID_FT_UNIX      11644473600ull

typedef enum _IYAC_HWID_TIPO { IYAC_HWID_DISCO, IYAC_HWID_RETE, IYAC_HWID_TPM } IYAC_HWID_TIPO;

typedef struct _IYAC_HWID_CLASSE {
    const char *nome;
    IYAC_HWID_TIPO tipo;
    GUID guid;
    unsigned presenti, tolti, nuovi;
    ULONGLONG primo;          /* FILETIME del primo installato dopo la soglia, 0 se nessuno */
} IYAC_HWID_CLASSE;

/* Il periodo «dopo l'installazione»: da InstallDate + margine (soglia) a InstallDate + 7 giorni (fine). */
typedef struct _IYAC_HWID_TEMPI {
    ULONGLONG inizio, soglia, fine;
} IYAC_HWID_TEMPI;

/* DEVPKEY_Device_FirstInstallDate e DEVPKEY_Device_LastRemovalDate (devpkey.h): definite qui per non dipendere da INITGUID. */
static const DEVPROPKEY IYAC_DEVPKEY_PRIMA_INSTALLAZIONE =
    { { 0x83da6326, 0x97a6, 0x4088, { 0x94, 0x53, 0xa1, 0x92, 0x3f, 0x57, 0x3b, 0x29 } }, 101 };
static const DEVPROPKEY IYAC_DEVPKEY_ULTIMA_RIMOZIONE =
    { { 0x83da6326, 0x97a6, 0x4088, { 0x94, 0x53, 0xa1, 0x92, 0x3f, 0x57, 0x3b, 0x29 } }, 103 };
/* GUID_DEVINTERFACE_DISK (ntddstor.h). */
static const GUID IYAC_GUID_INTERFACCIA_DISCO = { 0x53f56307, 0xb6bf, 0x11d0, { 0x94, 0xf2, 0x00, 0xa0, 0xc9, 0x1e, 0xfb, 0x8b } };

static void IyacHwidHash(IYAC_JSON *j, const char *chiave, BOOL ok, const void *dati, size_t len)
{
    BYTE digest[32];

    IyacJsonKey(j, chiave);
    if (ok && IyacSha256(dati, len, digest)) IyacJsonHex(j, digest, 32); else IyacJsonNull(j);
}

/* MachineGuid in minuscolo ASCII; FALSE se manca o è strano. */
static BOOL IyacHwidMachineGuid(char out[64], size_t *len)
{
    WCHAR testo[64];
    DWORD size = sizeof(testo);
    size_t i;

    *len = 0;
    if (RegGetValueW(HKEY_LOCAL_MACHINE, L"SOFTWARE\\Microsoft\\Cryptography", L"MachineGuid", RRF_RT_REG_SZ | RRF_SUBKEY_WOW6464KEY,
                     NULL, testo, &size) != ERROR_SUCCESS) {
        return FALSE;
    }
    for (i = 0; i < 63 && testo[i] != 0; i++) {
        WCHAR c = testo[i];
        if (c >= 'A' && c <= 'Z') c = (WCHAR)(c + 32);
        if (c > 0x7E || c < 0x20) return FALSE;
        out[i] = (char)c;
    }
    *len = i;
    return i > 0;
}

static ULONGLONG IyacHwidFt(const FILETIME *ft)
{
    return ((ULONGLONG)ft->dwHighDateTime << 32) | ft->dwLowDateTime;
}

/* Le ore da `inizio` a `dopo`, o null se `dopo` manca o viene prima (es. Discord installato prima di InstallDate). */
static void IyacHwidOreJson(IYAC_JSON *j, const char *chiave, BOOL ok, ULONGLONG inizio, ULONGLONG dopo)
{
    unsigned ore = 0;

    IyacJsonKey(j, chiave);
    if (ok && IyacOreDopo(inizio, dopo, &ore)) IyacJsonUInt(j, ore); else IyacJsonNull(j);
}

/* L'ID d'istanza del nodo in ASCII (i caratteri non ASCII diventano «?»). */
static BOOL IyacHwidIstanza(DEVINST d, char out[IYAC_HWID_ID_MAX])
{
    WCHAR id[IYAC_HWID_ID_MAX];
    unsigned i;

    out[0] = 0;
    if (CM_Get_Device_IDW(d, id, IYAC_HWID_ID_MAX - 1u, 0) != CR_SUCCESS) return FALSE;
    id[IYAC_HWID_ID_MAX - 1u] = 0;
    for (i = 0; i + 1u < IYAC_HWID_ID_MAX && id[i] != 0; i++) out[i] = id[i] < 0x80 ? (char)id[i] : '?';
    out[i] = 0;
    return i > 0;
}

/* Esterno se lo dice l'istanza o un nodo della catena dei padri (rimovibile, USB, SD, ROOT\), fino alla radice e con tetto. */
static BOOL IyacHwidEsterno(DEVINST d, const char *istanza)
{
    char id[IYAC_HWID_ID_MAX];
    unsigned k;

    if (IyacIstanzaEsterna(istanza)) return TRUE;
    for (k = 0; k < IYAC_HWID_PADRI_MAX; k++) {
        ULONG cap = 0, size = sizeof(cap);
        DEVINST padre;
        int rimovibile = CM_Get_DevNode_Registry_PropertyW(d, CM_DRP_CAPABILITIES, NULL, &cap, &size, 0) == CR_SUCCESS &&
                         (cap & CM_DEVCAP_REMOVABLE);
        if (rimovibile) return TRUE;
        if (CM_Get_Parent(&padre, d, 0) != CR_SUCCESS || !IyacHwidIstanza(padre, id)) break;
        if (_strnicmp(id, "HTREE\\ROOT", 10) == 0) break;
        if (IyacAntenatoEsterno(id, 0)) return TRUE;
        d = padre;
    }
    return FALSE;
}

static BOOL IyacHwidData(HDEVINFO set, SP_DEVINFO_DATA *info, const DEVPROPKEY *chiave, ULONGLONG *ft)
{
    DEVPROPTYPE tipo = 0;
    FILETIME v;

    *ft = 0;
    if (!SetupDiGetDevicePropertyW(set, info, chiave, &tipo, (PBYTE)&v, sizeof(v), NULL, 0) || tipo != DEVPROP_TYPE_FILETIME) return FALSE;
    *ft = IyacHwidFt(&v);
    return TRUE;
}

/* Il nodo del disco che contiene Windows (numero del disco del volume di sistema), o 0. Solo IOCTL di lettura. */
static DEVINST IyacHwidDiscoSistema(void)
{
    WCHAR unita[8], volume[16];
    HANDLE h;
    VOLUME_DISK_EXTENTS ext;
    DWORD ret = 0, numero, i;
    HDEVINFO set;
    SP_DEVICE_INTERFACE_DATA interfaccia;
    DEVINST trovato = 0;

    if (GetEnvironmentVariableW(L"SystemDrive", unita, ARRAYSIZE(unita)) != 2 || unita[1] != L':' ||
        swprintf_s(volume, ARRAYSIZE(volume), L"\\\\.\\%ls", unita) < 0) return 0;
    h = CreateFileW(volume, 0, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL);
    if (h == INVALID_HANDLE_VALUE) return 0;
    if (!DeviceIoControl(h, IOCTL_VOLUME_GET_VOLUME_DISK_EXTENTS, NULL, 0, &ext, sizeof(ext), &ret, NULL) ||
        ext.NumberOfDiskExtents != 1) {
        CloseHandle(h);
        return 0;
    }
    CloseHandle(h);
    numero = ext.Extents[0].DiskNumber;
    set = SetupDiGetClassDevsW(&IYAC_GUID_INTERFACCIA_DISCO, NULL, NULL, DIGCF_PRESENT | DIGCF_DEVICEINTERFACE);
    if (set == INVALID_HANDLE_VALUE) return 0;
    interfaccia.cbSize = sizeof(interfaccia);
    for (i = 0; trovato == 0 && i < 64u && SetupDiEnumDeviceInterfaces(set, NULL, &IYAC_GUID_INTERFACCIA_DISCO, i, &interfaccia); i++) {
        BYTE spazio[sizeof(SP_DEVICE_INTERFACE_DETAIL_DATA_W) + 512u * sizeof(WCHAR)];
        SP_DEVICE_INTERFACE_DETAIL_DATA_W *dett = (SP_DEVICE_INTERFACE_DETAIL_DATA_W *)spazio;
        SP_DEVINFO_DATA info;
        STORAGE_DEVICE_NUMBER n;
        HANDLE disco;
        dett->cbSize = sizeof(SP_DEVICE_INTERFACE_DETAIL_DATA_W);
        info.cbSize = sizeof(info);
        if (!SetupDiGetDeviceInterfaceDetailW(set, &interfaccia, dett, sizeof(spazio), NULL, &info)) continue;
        disco = CreateFileW(dett->DevicePath, 0, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL);
        if (disco == INVALID_HANDLE_VALUE) continue;
        if (DeviceIoControl(disco, IOCTL_STORAGE_GET_DEVICE_NUMBER, NULL, 0, &n, sizeof(n), &ret, NULL) && n.DeviceNumber == numero) {
            trovato = info.DevInst;
        }
        CloseHandle(disco);
    }
    SetupDiDestroyDeviceInfoList(set);
    return trovato;
}

/* Il dispositivo conta per la classe? Rete: solo PCI e fissa; disco: solo interno; TPM: tutti. */
static BOOL IyacHwidTiene(const IYAC_HWID_CLASSE *c, DEVINST d, const char *istanza)
{
    if (c->tipo == IYAC_HWID_RETE && _strnicmp(istanza, "PCI\\", 4) != 0) return FALSE;
    if (c->tipo != IYAC_HWID_TPM && IyacHwidEsterno(d, istanza)) return FALSE;
    return TRUE;
}

/*
 * Presenti e nuovi (DIGCF_PRESENT: solo i dispositivi attaccati ora); tolti tra quelli non presenti, solo se tolti nella
 * finestra e con tetto. Per il disco, «nuovo» è solo il disco di sistema; se un disco tolto ha lo stesso modello è lo stesso
 * disco rienumerato (driver RST/VMD), non un cambio.
 */
static void IyacHwidClasse(IYAC_HWID_CLASSE *c, const IYAC_HWID_TEMPI *t, DEVINST sistema)
{
    HDEVINFO set;
    SP_DEVINFO_DATA info;
    DWORD i;
    char id[IYAC_HWID_ID_MAX], modello[IYAC_HWID_MODELLO_MAX], altro[IYAC_HWID_MODELLO_MAX];
    BOOL rienumerato = FALSE;
    ULONGLONG primoSistema = 0;

    modello[0] = 0;
    set = SetupDiGetClassDevsW(&c->guid, NULL, NULL, DIGCF_PRESENT);
    if (set == INVALID_HANDLE_VALUE) return;
    info.cbSize = sizeof(info);
    for (i = 0; i < IYAC_HWID_DISP_MAX && SetupDiEnumDeviceInfo(set, i, &info); i++) {
        ULONGLONG prima = 0;
        if (!IyacHwidIstanza(info.DevInst, id) || !IyacHwidTiene(c, info.DevInst, id)) continue;
        c->presenti++;
        if (c->tipo == IYAC_HWID_DISCO && info.DevInst != sistema) continue;
        if (c->tipo == IYAC_HWID_DISCO) IyacDiscoModello(id, modello, sizeof(modello));
        if (IyacHwidData(set, &info, &IYAC_DEVPKEY_PRIMA_INSTALLAZIONE, &prima) && prima > t->soglia) {
            if (c->tipo == IYAC_HWID_DISCO) { primoSistema = prima; continue; }
            c->nuovi++;
            if (c->primo == 0 || prima < c->primo) c->primo = prima;
        }
    }
    SetupDiDestroyDeviceInfoList(set);

    set = SetupDiGetClassDevsW(&c->guid, NULL, NULL, 0);
    if (set == INVALID_HANDLE_VALUE) return;
    info.cbSize = sizeof(info);
    for (i = 0; i < IYAC_HWID_DISP_MAX && SetupDiEnumDeviceInfo(set, i, &info); i++) {
        ULONG stato = 0, problema = 0;
        ULONGLONG tolto = 0;
        if (CM_Get_DevNode_Status(&stato, &problema, info.DevInst, 0) == CR_SUCCESS) continue;   /* presente */
        if (!IyacHwidIstanza(info.DevInst, id) || !IyacHwidTiene(c, info.DevInst, id)) continue;
        if (c->tipo == IYAC_HWID_DISCO && modello[0] != 0 && IyacDiscoModello(id, altro, sizeof(altro)) &&
            strcmp(modello, altro) == 0) {
            rienumerato = TRUE;
            continue;
        }
        if (c->tolti < IYAC_HWID_TOLTI_MAX && IyacHwidData(set, &info, &IYAC_DEVPKEY_ULTIMA_RIMOZIONE, &tolto) &&
            IyacNellaFinestra(tolto, t->soglia, t->fine)) c->tolti++;
    }
    SetupDiDestroyDeviceInfoList(set);
    if (c->tipo == IYAC_HWID_DISCO && primoSistema != 0 && !rienumerato) {
        c->nuovi = 1;
        c->primo = primoSistema;
    }
}

/* FILETIME UTC -> ora locale AAAAMMGGhhmmss (come in setupapi.dev.log) e ritorno. */
static unsigned long long IyacHwidLocale(ULONGLONG ft)
{
    FILETIME u, l;
    SYSTEMTIME s;

    u.dwLowDateTime = (DWORD)ft;
    u.dwHighDateTime = (DWORD)(ft >> 32);
    if (!FileTimeToLocalFileTime(&u, &l) || !FileTimeToSystemTime(&l, &s)) return 0;
    return ((((s.wYear * 100ull + s.wMonth) * 100ull + s.wDay) * 100ull + s.wHour) * 100ull + s.wMinute) * 100ull + s.wSecond;
}

static ULONGLONG IyacHwidDaLocale(unsigned long long v)
{
    SYSTEMTIME s;
    FILETIME l, u;

    ZeroMemory(&s, sizeof(s));
    s.wSecond = (WORD)(v % 100u); v /= 100u;
    s.wMinute = (WORD)(v % 100u); v /= 100u;
    s.wHour = (WORD)(v % 100u); v /= 100u;
    s.wDay = (WORD)(v % 100u); v /= 100u;
    s.wMonth = (WORD)(v % 100u); v /= 100u;
    s.wYear = (WORD)v;
    if (!SystemTimeToFileTime(&s, &l) || !LocalFileTimeToFileTime(&l, &u)) return 0;
    return IyacHwidFt(&u);
}

/* La coda di setupapi.dev.log, contata dopo la soglia. */
static BOOL IyacHwidSetupapi(ULONGLONG soglia, IYAC_SETUPAPI *r)
{
    WCHAR percorso[MAX_PATH];
    HANDLE f;
    LARGE_INTEGER dim;
    char *testo;
    DWORD letti = 0, quanti;
    UINT n = GetWindowsDirectoryW(percorso, MAX_PATH);

    ZeroMemory(r, sizeof(*r));
    if (n == 0 || n >= MAX_PATH - 32 || wcscat_s(percorso, MAX_PATH, L"\\INF\\setupapi.dev.log") != 0) return FALSE;
    f = CreateFileW(percorso, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, OPEN_EXISTING, 0, NULL);
    if (f == INVALID_HANDLE_VALUE) return FALSE;
    if (!GetFileSizeEx(f, &dim)) { CloseHandle(f); return FALSE; }
    quanti = dim.QuadPart > IYAC_HWID_LOG_MAX ? IYAC_HWID_LOG_MAX : (DWORD)dim.QuadPart;
    dim.QuadPart -= quanti;
    testo = (char *)HeapAlloc(GetProcessHeap(), 0, quanti + 1u);
    if (testo != NULL && SetFilePointerEx(f, dim, NULL, FILE_BEGIN) && ReadFile(f, testo, quanti, &letti, NULL)) {
        IyacSetupapiConta(testo, letti, IyacHwidLocale(soglia), r);
    }
    if (testo != NULL) HeapFree(GetProcessHeap(), 0, testo);
    CloseHandle(f);
    return r->letto;
}

/* Prima creazione della cartella di Discord tra gli utenti (FILETIME, 0 se non c'è) e del profilo utente più vecchio. */
static void IyacHwidProfili(ULONGLONG *discord, ULONGLONG *profilo)
{
    WCHAR base[MAX_PATH], cerca[MAX_PATH];
    WIN32_FIND_DATAW d;
    HANDLE h;
    DWORD n = ExpandEnvironmentStringsW(L"%SystemDrive%\\Users", base, MAX_PATH);

    *discord = 0;
    *profilo = 0;
    if (n == 0 || n > MAX_PATH - 64 || swprintf_s(cerca, MAX_PATH, L"%ls\\*", base) < 0) return;
    h = FindFirstFileW(cerca, &d);
    if (h == INVALID_HANDLE_VALUE) return;
    do {
        WCHAR cartella[MAX_PATH];
        WIN32_FILE_ATTRIBUTE_DATA a;
        if (!(d.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) || (d.dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT) ||
            d.cFileName[0] == L'.') continue;
        /* i profili veri (non Public né Default, creati dal setup) */
        if (_wcsicmp(d.cFileName, L"Public") != 0 && _wcsicmp(d.cFileName, L"Default") != 0 &&
            (*profilo == 0 || IyacHwidFt(&d.ftCreationTime) < *profilo)) *profilo = IyacHwidFt(&d.ftCreationTime);
        if (swprintf_s(cartella, MAX_PATH, L"%ls\\%ls\\AppData\\Local\\Discord", base, d.cFileName) < 0) continue;
        if (GetFileAttributesExW(cartella, GetFileExInfoStandard, &a) && (*discord == 0 || IyacHwidFt(&a.ftCreationTime) < *discord)) {
            *discord = IyacHwidFt(&a.ftCreationTime);
        }
    } while (FindNextFileW(h, &d));
    FindClose(h);
}

/* Windows aggiornato a una versione nuova (aggiornamento di funzionalità): resta la chiave HKLM\SYSTEM\Setup\Source OS (...). */
static BOOL IyacHwidSourceOs(void)
{
    HKEY k;
    DWORD i;
    BOOL trovato = FALSE;

    if (RegOpenKeyExW(HKEY_LOCAL_MACHINE, L"SYSTEM\\Setup", 0, KEY_READ, &k) != ERROR_SUCCESS) return FALSE;
    for (i = 0; !trovato && i < 256u; i++) {
        WCHAR nome[128];
        DWORD n = ARRAYSIZE(nome);
        if (RegEnumKeyExW(k, i, nome, &n, NULL, NULL, NULL, NULL) != ERROR_SUCCESS) break;
        trovato = _wcsnicmp(nome, L"Source OS", 9) == 0;
    }
    RegCloseKey(k);
    return trovato;
}

/* Schede di rete FISICHE sul bus PCI con un MAC scelto nel registro (NetworkAddress) dopo l'installazione. */
static unsigned IyacHwidMacSovrascritti(ULONGLONG soglia)
{
    unsigned i, trovati = 0;
    HKEY classe;

    if (RegOpenKeyExW(HKEY_LOCAL_MACHINE, L"SYSTEM\\CurrentControlSet\\Control\\Class\\{4d36e972-e325-11ce-bfc1-08002be10318}", 0,
                      KEY_READ, &classe) != ERROR_SUCCESS) return 0;
    for (i = 0; i < 100u; i++) {
        WCHAR nome[8], valore[64], istanzaW[IYAC_HWID_ID_MAX];
        char istanza[IYAC_HWID_ID_MAX];
        DWORD size = sizeof(valore), sizeIst = sizeof(istanzaW), car = 0, sizeCar = sizeof(car), j;
        HKEY k;
        FILETIME scritta;
        if (swprintf_s(nome, ARRAYSIZE(nome), L"%04u", i) < 0 || RegOpenKeyExW(classe, nome, 0, KEY_READ, &k) != ERROR_SUCCESS) continue;
        if (RegGetValueW(k, NULL, L"NetworkAddress", RRF_RT_REG_SZ, NULL, valore, &size) == ERROR_SUCCESS && valore[0] != 0 &&
            RegGetValueW(k, NULL, L"Characteristics", RRF_RT_REG_DWORD, NULL, &car, &sizeCar) == ERROR_SUCCESS &&
            RegGetValueW(k, NULL, L"DeviceInstanceID", RRF_RT_REG_SZ, NULL, istanzaW, &sizeIst) == ERROR_SUCCESS &&
            RegQueryInfoKeyW(k, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, &scritta) == ERROR_SUCCESS) {
            for (j = 0; j + 1u < IYAC_HWID_ID_MAX && istanzaW[j] != 0; j++) istanza[j] = istanzaW[j] < 0x80 ? (char)istanzaW[j] : '?';
            istanza[j] = 0;
            if (IyacMacFisico(car, istanza) && IyacHwidFt(&scritta) > soglia) trovati++;
        }
        RegCloseKey(k);
    }
    RegCloseKey(classe);
    return trovati;
}

/* La query degli eventi 7045 (servizio installato) tra due istanti FILETIME. */
static EVT_HANDLE IyacHwidEventi7045(ULONGLONG da, ULONGLONG a)
{
    WCHAR query[260];
    SYSTEMTIME s1, s2;
    FILETIME f1, f2;

    f1.dwLowDateTime = (DWORD)da; f1.dwHighDateTime = (DWORD)(da >> 32);
    f2.dwLowDateTime = (DWORD)a; f2.dwHighDateTime = (DWORD)(a >> 32);
    if (!FileTimeToSystemTime(&f1, &s1) || !FileTimeToSystemTime(&f2, &s2)) return NULL;
    if (swprintf_s(query, ARRAYSIZE(query),
                   L"*[System[(EventID=7045) and TimeCreated[@SystemTime>='%04u-%02u-%02uT%02u:%02u:%02u.000Z' and "
                   L"@SystemTime<='%04u-%02u-%02uT%02u:%02u:%02u.000Z']]]",
                   s1.wYear, s1.wMonth, s1.wDay, s1.wHour, s1.wMinute, s1.wSecond,
                   s2.wYear, s2.wMonth, s2.wDay, s2.wHour, s2.wMinute, s2.wSecond) < 0) return NULL;
    return EvtQuery(NULL, L"System", query, EvtQueryChannelPath | EvtQueryForwardDirection);
}

/* Servizi installati dopo la soglia (evento 7045 del registro System), con tetto. */
static BOOL IyacHwidServiziDopo(ULONGLONG soglia, ULONGLONG ora, unsigned *quanti)
{
    EVT_HANDLE h = IyacHwidEventi7045(soglia, ora), eventi[64];
    DWORD avuti = 0, i;

    *quanti = 0;
    if (h == NULL) return FALSE;
    while (*quanti < IYAC_HWID_EVENTI_MAX && EvtNext(h, 64, eventi, 1000, 0, &avuti)) {
        for (i = 0; i < avuti; i++) EvtClose(eventi[i]);
        *quanti += avuti;
    }
    EvtClose(h);
    return TRUE;
}

/* Il servizio `nome` è un driver del kernel il cui file non c'è più? (percorso normalizzato, solo lettura). */
static BOOL IyacHwidDriverTolto(HKEY servizi, const WCHAR *nome, const WCHAR *windows)
{
    WCHAR immagine[MAX_PATH], percorso[MAX_PATH + 64];
    DWORD tipo = 0, size = sizeof(tipo), sizeImm = sizeof(immagine);

    if (RegGetValueW(servizi, nome, L"Type", RRF_RT_REG_DWORD, NULL, &tipo, &size) != ERROR_SUCCESS || (tipo != 1u && tipo != 2u)) return FALSE;
    if (RegGetValueW(servizi, nome, L"ImagePath", RRF_RT_REG_SZ | RRF_RT_REG_EXPAND_SZ | RRF_NOEXPAND, NULL, immagine, &sizeImm)
        != ERROR_SUCCESS) return FALSE;
    if (!IyacPercorsoDriver(immagine, windows, percorso, ARRAYSIZE(percorso))) return FALSE;
    return GetFileAttributesW(percorso) == INVALID_FILE_ATTRIBUTES &&
           (GetLastError() == ERROR_FILE_NOT_FOUND || GetLastError() == ERROR_PATH_NOT_FOUND);
}

/* Driver del kernel installati nella finestra dopo l'installazione (evento 7045 con data) il cui file è stato tolto. */
static unsigned IyacHwidDriverSenzaFile(const IYAC_HWID_TEMPI *t)
{
    static LPCWSTR percorsi[1] = { L"Event/EventData/Data[@Name='ServiceName']" };
    EVT_HANDLE h, contesto, eventi[16];
    DWORD avuti = 0, i;
    HKEY servizi;
    unsigned trovati = 0, visti = 0;
    WCHAR windows[MAX_PATH];
    UINT nw = GetWindowsDirectoryW(windows, MAX_PATH);

    if (nw == 0 || nw >= MAX_PATH) return 0;
    if (RegOpenKeyExW(HKEY_LOCAL_MACHINE, L"SYSTEM\\CurrentControlSet\\Services", 0, KEY_READ, &servizi) != ERROR_SUCCESS) return 0;
    h = IyacHwidEventi7045(t->soglia, t->fine);
    contesto = EvtCreateRenderContext(1, percorsi, EvtRenderContextValues);
    while (h != NULL && contesto != NULL && visti < IYAC_HWID_DRIVER_MAX && EvtNext(h, 16, eventi, 1000, 0, &avuti)) {
        for (i = 0; i < avuti; i++) {
            BYTE spazio[1024];
            DWORD usati = 0, quanti = 0;
            EVT_VARIANT *v = (EVT_VARIANT *)spazio;
            if (EvtRender(contesto, eventi[i], EvtRenderEventValues, sizeof(spazio), spazio, &usati, &quanti) && quanti == 1 &&
                v[0].Type == EvtVarTypeString && v[0].StringVal != NULL && wcslen(v[0].StringVal) < 256u &&
                IyacHwidDriverTolto(servizi, v[0].StringVal, windows)) trovati++;
            EvtClose(eventi[i]);
            visti++;
        }
    }
    if (contesto != NULL) EvtClose(contesto);
    if (h != NULL) EvtClose(h);
    RegCloseKey(servizi);
    return trovati;
}

/* Tracce dei cambi dopo l'installazione di Windows (D205-bis). `installata`: InstallDate (secondi Unix UTC). */
static void IyacHwidTracce(IYAC_JSON *j, BOOL dataOk, DWORD installata)
{
    IYAC_HWID_CLASSE classi[3] = {
        { "disco_sistema", IYAC_HWID_DISCO, { 0x4d36e967, 0xe325, 0x11ce, { 0xbf, 0xc1, 0x08, 0x00, 0x2b, 0xe1, 0x03, 0x18 } }, 0, 0, 0, 0 },
        { "rete_pci", IYAC_HWID_RETE, { 0x4d36e972, 0xe325, 0x11ce, { 0xbf, 0xc1, 0x08, 0x00, 0x2b, 0xe1, 0x03, 0x18 } }, 0, 0, 0, 0 },
        { "tpm", IYAC_HWID_TPM, { 0xd94ee5d8, 0xd189, 0x4994, { 0x83, 0xd2, 0xf6, 0x8d, 0x7d, 0x41, 0xb0, 0xe6 } }, 0, 0, 0, 0 },
    };
    FILETIME adesso;
    IYAC_HWID_TEMPI t;
    ULONGLONG ora, discord, profilo;
    IYAC_SETUPAPI log = {0};
    BOOL logOk = FALSE, serviziOk = FALSE, aggiornamento;
    unsigned servizi = 0, i;
    DEVINST sistema = 0;

    ZeroMemory(&t, sizeof(t));
    GetSystemTimeAsFileTime(&adesso);
    ora = IyacHwidFt(&adesso);
    IyacHwidProfili(&discord, &profilo);
    if (dataOk) {
        t.inizio = ((ULONGLONG)installata + IYAC_HWID_FT_UNIX) * IYAC_HWID_FT_SECONDO;
        t.soglia = t.inizio + IYAC_HWID_MARGINE_S * IYAC_HWID_FT_SECONDO;
        t.fine = t.inizio + (ULONGLONG)IYAC_HWID_FINESTRA_S * IYAC_HWID_FT_SECONDO;
        sistema = IyacHwidDiscoSistema();
        for (i = 0; i < 3u; i++) IyacHwidClasse(&classi[i], &t, sistema);
        logOk = IyacHwidSetupapi(t.soglia, &log);
        serviziOk = IyacHwidServiziDopo(t.soglia, ora, &servizi);
    }
    aggiornamento = dataOk && IyacAggiornamentoFunzionalita(IyacHwidSourceOs(), profilo, t.inizio);

    IyacHwidOreJson(j, "installazione_ore", dataOk, t.inizio, ora);
    IyacJsonKey(j, "aggiornamento"); if (dataOk) IyacJsonBool(j, aggiornamento); else IyacJsonNull(j);
    IyacHwidOreJson(j, "discord_dopo_ore", dataOk, t.inizio, discord);
    IyacJsonKey(j, "mac_sovrascritti"); IyacJsonUInt(j, dataOk ? IyacHwidMacSovrascritti(t.soglia) : 0u);
    IyacJsonKey(j, "driver_senza_file"); IyacJsonUInt(j, dataOk ? IyacHwidDriverSenzaFile(&t) : 0u);
    IyacJsonKey(j, "servizi_dopo"); if (serviziOk) IyacJsonUInt(j, servizi); else IyacJsonNull(j);
    IyacJsonKey(j, "setupapi");
    if (logOk) {
        ULONGLONG primo = log.primo ? IyacHwidDaLocale(log.primo) : 0;
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "sezioni_dopo"); IyacJsonUInt(j, log.sezioni);
        IyacJsonKey(j, "tpm_dopo"); IyacJsonUInt(j, log.tpm);
        IyacJsonKey(j, "disco_dopo"); IyacJsonUInt(j, log.disco);
        IyacHwidOreJson(j, "tpm_primo_dopo_ore", primo != 0, t.inizio, primo);
        IyacJsonRaw(j, "}");
    } else {
        IyacJsonNull(j);
    }
    IyacJsonKey(j, "dispositivi");
    IyacJsonRaw(j, "[");
    for (i = 0; dataOk && i < 3u; i++) {
        IyacJsonItem(j);
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "classe"); IyacJsonStr(j, classi[i].nome, 16);
        IyacJsonKey(j, "presenti"); IyacJsonUInt(j, classi[i].presenti);
        IyacJsonKey(j, "tolti"); IyacJsonUInt(j, classi[i].tolti);
        IyacJsonKey(j, "nuovi_dopo"); IyacJsonUInt(j, classi[i].nuovi);
        IyacHwidOreJson(j, "primo_dopo_ore", classi[i].primo != 0, t.inizio, classi[i].primo);
        IyacJsonRaw(j, "}");
    }
    IyacJsonRaw(j, "]");
}

void IyacHwidScrivi(IYAC_JSON *j)
{
    IYAC_SMBIOS_ID id;
    BOOL smbios = FALSE, guidOk, dataOk;
    UINT size = GetSystemFirmwareTable('RSMB', 0, NULL, 0);
    BYTE *buffer = NULL;
    BOOL tabella = FALSE;
    char guid[64];
    size_t guidLen = 0;
    DWORD data = 0, dataSize = sizeof(data);

    ZeroMemory(&id, sizeof(id));
    if (size > 8 && size <= IYAC_HWID_SMBIOS_MAX) {
        buffer = (BYTE *)HeapAlloc(GetProcessHeap(), 0, size);
        tabella = buffer != NULL && GetSystemFirmwareTable('RSMB', 0, buffer, size) == size;
        smbios = tabella && IyacSmbiosIdentita(buffer + 8, size - 8, &id);
    }
    guidOk = IyacHwidMachineGuid(guid, &guidLen);
    dataOk = RegGetValueW(HKEY_LOCAL_MACHINE, L"SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion", L"InstallDate",
                          RRF_RT_REG_DWORD | RRF_SUBKEY_WOW6464KEY, NULL, &data, &dataSize) == ERROR_SUCCESS;

    IyacJsonKey(j, "hwid");
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "letto"); IyacJsonBool(j, smbios);
    IyacHwidHash(j, "sistema_seriale", smbios && id.sistema, id.sistemaSeriale, strlen(id.sistemaSeriale));
    IyacHwidHash(j, "scheda_seriale", smbios && id.scheda, id.schedaSeriale, strlen(id.schedaSeriale));
    IyacHwidHash(j, "uuid", smbios && id.uuid, id.uuidByte, sizeof(id.uuidByte));
    IyacJsonKey(j, "segnaposto"); IyacJsonUInt(j, id.segnaposto);
    IyacJsonKey(j, "telaio"); if (smbios && id.telaio != 0) IyacJsonUInt(j, id.telaio); else IyacJsonNull(j);
    IyacHwidHash(j, "machine_guid", guidOk, guid, guidLen);
    IyacHwidHash(j, "installazione", dataOk, &data, sizeof(data));
    IyacHwidTracce(j, dataOk, data);
    IyacPezziScrivi(j, tabella ? buffer + 8 : NULL, tabella ? size - 8 : 0);
    if (buffer != NULL) HeapFree(GetProcessHeap(), 0, buffer);
    IyacJsonRaw(j, "}");
}
