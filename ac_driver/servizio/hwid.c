/*
 * ac_driver/servizio/hwid.c
 * =========================
 * Identificativi del PC per vedere HWID cambiati o falsificati (D205): seriale e UUID del sistema, seriale della scheda e
 * telaio da SMBIOS, MachineGuid e data di installazione di Windows dal registro (sola lettura). Nel rapporto solo SHA-256
 * (il server li rifà in HMAC con la sua chiave) e i bit dei valori di fabbrica. Sezione `hwid` del rapporto.
 * Tracce dei cambi DOPO l'installazione di Windows (D205-bis), solo conteggi e ore, mai nomi: età di Windows, MachineGuid
 * riscritto dopo, Discord installato quanto dopo, dischi fissi, schede di rete PCI e TPM installati o tolti dopo (data della
 * prima installazione di ogni dispositivo e setupapi.dev.log), MAC sovrascritti nel registro, driver con il file tolto,
 * servizi installati dopo (evento 7045 del registro System). Il server conta quante cose coincidono.
 * Funzioni coperte: SPEC D.18, D205, D205-bis.
 */
#include "iyac_servizio.h"
#include <setupapi.h>
#include <cfgmgr32.h>
#include <winevt.h>
#include "tpm_analisi.h"

#define IYAC_HWID_SMBIOS_MAX   (8u * 1024u * 1024u)
#define IYAC_HWID_MARGINE_S    600u                  /* ciò che succede nei primi 10 minuti è ancora l'installazione */
#define IYAC_HWID_ORE_MAX      87600u                /* 10 anni: oltre, il numero non dice di più */
#define IYAC_HWID_LOG_MAX      (4u * 1024u * 1024u)  /* di setupapi.dev.log si legge la coda */
#define IYAC_HWID_SERVIZI_MAX  4096u
#define IYAC_HWID_EVENTI_MAX   1000u
#define IYAC_HWID_FT_SECONDO   10000000ull
#define IYAC_HWID_FT_UNIX      11644473600ull

typedef struct _IYAC_HWID_CLASSE {
    const char *nome;
    GUID guid;
    unsigned presenti, tolti, nuovi;
    ULONGLONG primo;          /* FILETIME del primo installato dopo la soglia, 0 se nessuno */
} IYAC_HWID_CLASSE;

/* DEVPKEY_Device_FirstInstallDate (devpkey.h): definita qui per non dipendere da INITGUID. */
static const DEVPROPKEY IYAC_DEVPKEY_PRIMA_INSTALLAZIONE =
    { { 0x83da6326, 0x97a6, 0x4088, { 0x94, 0x53, 0xa1, 0x92, 0x3f, 0x57, 0x3b, 0x29 } }, 101 };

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

/* Ore da `prima` a `dopo` (FILETIME), 0 se `dopo` viene prima, con tetto. */
static unsigned IyacHwidOre(ULONGLONG prima, ULONGLONG dopo)
{
    ULONGLONG ore = dopo > prima ? (dopo - prima) / (3600ull * IYAC_HWID_FT_SECONDO) : 0;
    return ore > IYAC_HWID_ORE_MAX ? IYAC_HWID_ORE_MAX : (unsigned)ore;
}

static void IyacHwidOreJson(IYAC_JSON *j, const char *chiave, BOOL ok, unsigned ore)
{
    IyacJsonKey(j, chiave);
    if (ok) IyacJsonUInt(j, ore); else IyacJsonNull(j);
}

/* Dispositivi della classe, presenti e tolti; per dischi e rete solo i pezzi fissi (niente chiavette, niente schede virtuali). */
static void IyacHwidClasse(IYAC_HWID_CLASSE *c, ULONGLONG soglia)
{
    HDEVINFO set = SetupDiGetClassDevsW(&c->guid, NULL, NULL, 0);
    SP_DEVINFO_DATA info;
    DWORD i;

    if (set == INVALID_HANDLE_VALUE) return;
    info.cbSize = sizeof(info);
    for (i = 0; i < 512u && SetupDiEnumDeviceInfo(set, i, &info); i++) {
        WCHAR ids[256];
        DWORD capacita = 0;
        ULONG stato = 0, problema = 0;
        DEVPROPTYPE tipo = 0;
        FILETIME prima;
        ZeroMemory(ids, sizeof(ids));
        SetupDiGetDeviceRegistryPropertyW(set, &info, SPDRP_HARDWAREID, NULL, (PBYTE)ids, sizeof(ids) - 2 * sizeof(WCHAR), NULL);
        if (strcmp(c->nome, "disco") == 0 &&
            SetupDiGetDeviceRegistryPropertyW(set, &info, SPDRP_CAPABILITIES, NULL, (PBYTE)&capacita, sizeof(capacita), NULL) &&
            (capacita & CM_DEVCAP_REMOVABLE)) continue;
        if (strcmp(c->nome, "rete") == 0 && _wcsnicmp(ids, L"PCI\\", 4) != 0) continue;
        if (CM_Get_DevNode_Status(&stato, &problema, info.DevInst, 0) == CR_SUCCESS) c->presenti++; else c->tolti++;
        if (SetupDiGetDevicePropertyW(set, &info, &IYAC_DEVPKEY_PRIMA_INSTALLAZIONE, &tipo, (PBYTE)&prima, sizeof(prima), NULL, 0) &&
            tipo == DEVPROP_TYPE_FILETIME && IyacHwidFt(&prima) > soglia) {
            c->nuovi++;
            if (c->primo == 0 || IyacHwidFt(&prima) < c->primo) c->primo = IyacHwidFt(&prima);
        }
    }
    SetupDiDestroyDeviceInfoList(set);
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

/* Quando è stata scritta l'ultima volta la chiave del MachineGuid (FILETIME), 0 se non si legge. */
static ULONGLONG IyacHwidGuidScritto(void)
{
    HKEY k;
    FILETIME ft;
    ULONGLONG v = 0;

    if (RegOpenKeyExW(HKEY_LOCAL_MACHINE, L"SOFTWARE\\Microsoft\\Cryptography", 0, KEY_READ | KEY_WOW64_64KEY, &k) != ERROR_SUCCESS) return 0;
    if (RegQueryInfoKeyW(k, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, NULL, &ft) == ERROR_SUCCESS) v = IyacHwidFt(&ft);
    RegCloseKey(k);
    return v;
}

/* Prima creazione della cartella di Discord tra gli utenti del PC (FILETIME), 0 se non c'è. */
static ULONGLONG IyacHwidDiscord(void)
{
    WCHAR base[MAX_PATH], cerca[MAX_PATH];
    WIN32_FIND_DATAW d;
    HANDLE h;
    ULONGLONG primo = 0;
    DWORD n = ExpandEnvironmentStringsW(L"%SystemDrive%\\Users", base, MAX_PATH);

    if (n == 0 || n > MAX_PATH - 64 || swprintf_s(cerca, MAX_PATH, L"%ls\\*", base) < 0) return 0;
    h = FindFirstFileW(cerca, &d);
    if (h == INVALID_HANDLE_VALUE) return 0;
    do {
        WCHAR cartella[MAX_PATH];
        WIN32_FILE_ATTRIBUTE_DATA a;
        if (!(d.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) || d.cFileName[0] == L'.') continue;
        if (swprintf_s(cartella, MAX_PATH, L"%ls\\%ls\\AppData\\Local\\Discord", base, d.cFileName) < 0) continue;
        if (GetFileAttributesExW(cartella, GetFileExInfoStandard, &a) && (primo == 0 || IyacHwidFt(&a.ftCreationTime) < primo)) {
            primo = IyacHwidFt(&a.ftCreationTime);
        }
    } while (FindNextFileW(h, &d));
    FindClose(h);
    return primo;
}

/* Schede di rete con un MAC scelto nel registro (valore NetworkAddress). */
static unsigned IyacHwidMacSovrascritti(void)
{
    unsigned i, trovati = 0;

    for (i = 0; i < 100u; i++) {
        WCHAR chiave[160], valore[64];
        DWORD size = sizeof(valore);
        swprintf_s(chiave, 160, L"SYSTEM\\CurrentControlSet\\Control\\Class\\{4d36e972-e325-11ce-bfc1-08002be10318}\\%04u", i);
        if (RegGetValueW(HKEY_LOCAL_MACHINE, chiave, L"NetworkAddress", RRF_RT_REG_SZ, NULL, valore, &size) == ERROR_SUCCESS &&
            valore[0] != 0) trovati++;
    }
    return trovati;
}

/* Driver del kernel registrati come servizio il cui file non c'è più (installato, caricato e poi tolto). */
static unsigned IyacHwidDriverSenzaFile(void)
{
    HKEY servizi;
    DWORD i;
    unsigned trovati = 0;
    WCHAR windows[MAX_PATH];
    UINT nw = GetWindowsDirectoryW(windows, MAX_PATH);

    if (nw == 0 || nw >= MAX_PATH ||
        RegOpenKeyExW(HKEY_LOCAL_MACHINE, L"SYSTEM\\CurrentControlSet\\Services", 0, KEY_READ, &servizi) != ERROR_SUCCESS) return 0;
    for (i = 0; i < IYAC_HWID_SERVIZI_MAX; i++) {
        WCHAR nome[256], immagine[MAX_PATH], percorso[MAX_PATH + 64];
        DWORD n = 256, tipo = 0, size = sizeof(tipo), sizeImm = sizeof(immagine);
        const WCHAR *p = immagine;
        if (RegEnumKeyExW(servizi, i, nome, &n, NULL, NULL, NULL, NULL) != ERROR_SUCCESS) break;
        if (RegGetValueW(servizi, nome, L"Type", RRF_RT_REG_DWORD, NULL, &tipo, &size) != ERROR_SUCCESS || (tipo != 1u && tipo != 2u)) continue;
        if (RegGetValueW(servizi, nome, L"ImagePath", RRF_RT_REG_SZ | RRF_RT_REG_EXPAND_SZ | RRF_NOEXPAND, NULL, immagine, &sizeImm) != ERROR_SUCCESS) continue;
        if (_wcsnicmp(p, L"\\??\\", 4) == 0) {
            p += 4;
            if (wcscpy_s(percorso, ARRAYSIZE(percorso), p) != 0) continue;
        } else if (_wcsnicmp(p, L"\\SystemRoot\\", 12) == 0) {
            if (swprintf_s(percorso, ARRAYSIZE(percorso), L"%ls\\%ls", windows, p + 12) < 0) continue;
        } else if (_wcsnicmp(p, L"%SystemRoot%\\", 13) == 0) {
            if (swprintf_s(percorso, ARRAYSIZE(percorso), L"%ls\\%ls", windows, p + 13) < 0) continue;
        } else if (p[0] != 0 && p[1] != L':') {
            if (swprintf_s(percorso, ARRAYSIZE(percorso), L"%ls\\%ls", windows, p) < 0) continue;   /* System32\drivers\x.sys */
        } else if (wcscpy_s(percorso, ARRAYSIZE(percorso), p) != 0) {
            continue;
        }
        if (GetFileAttributesW(percorso) == INVALID_FILE_ATTRIBUTES && GetLastError() == ERROR_FILE_NOT_FOUND) trovati++;
    }
    RegCloseKey(servizi);
    return trovati;
}

/* Servizi installati dopo la soglia (evento 7045 del registro System), con tetto. */
static BOOL IyacHwidServiziDopo(ULONGLONG soglia, unsigned *quanti)
{
    WCHAR query[200];
    SYSTEMTIME s;
    FILETIME ft;
    EVT_HANDLE h, eventi[64];
    DWORD avuti = 0, i;

    *quanti = 0;
    ft.dwLowDateTime = (DWORD)soglia;
    ft.dwHighDateTime = (DWORD)(soglia >> 32);
    if (!FileTimeToSystemTime(&ft, &s)) return FALSE;
    swprintf_s(query, 200, L"*[System[(EventID=7045) and TimeCreated[@SystemTime>='%04u-%02u-%02uT%02u:%02u:%02u.000Z']]]",
               s.wYear, s.wMonth, s.wDay, s.wHour, s.wMinute, s.wSecond);
    h = EvtQuery(NULL, L"System", query, EvtQueryChannelPath | EvtQueryForwardDirection);
    if (h == NULL) return FALSE;
    while (*quanti < IYAC_HWID_EVENTI_MAX && EvtNext(h, 64, eventi, 1000, 0, &avuti)) {
        for (i = 0; i < avuti; i++) EvtClose(eventi[i]);
        *quanti += avuti;
    }
    EvtClose(h);
    return TRUE;
}

/* Tracce dei cambi dopo l'installazione di Windows (D205-bis). `installata`: InstallDate (secondi Unix UTC). */
static void IyacHwidTracce(IYAC_JSON *j, BOOL dataOk, DWORD installata)
{
    IYAC_HWID_CLASSE classi[3] = {
        { "disco", { 0x4d36e967, 0xe325, 0x11ce, { 0xbf, 0xc1, 0x08, 0x00, 0x2b, 0xe1, 0x03, 0x18 } }, 0, 0, 0, 0 },
        { "rete", { 0x4d36e972, 0xe325, 0x11ce, { 0xbf, 0xc1, 0x08, 0x00, 0x2b, 0xe1, 0x03, 0x18 } }, 0, 0, 0, 0 },
        { "tpm", { 0xd94ee5d8, 0xd189, 0x4994, { 0x83, 0xd2, 0xf6, 0x8d, 0x7d, 0x41, 0xb0, 0xe6 } }, 0, 0, 0, 0 },
    };
    FILETIME adesso;
    ULONGLONG ora, inizio = 0, soglia = 0, guid, discord;
    IYAC_SETUPAPI log;
    BOOL logOk = FALSE, serviziOk = FALSE;
    unsigned servizi = 0, i;

    GetSystemTimeAsFileTime(&adesso);
    ora = IyacHwidFt(&adesso);
    if (dataOk) {
        inizio = ((ULONGLONG)installata + IYAC_HWID_FT_UNIX) * IYAC_HWID_FT_SECONDO;
        soglia = inizio + IYAC_HWID_MARGINE_S * IYAC_HWID_FT_SECONDO;
        for (i = 0; i < 3u; i++) IyacHwidClasse(&classi[i], soglia);
        logOk = IyacHwidSetupapi(soglia, &log);
        serviziOk = IyacHwidServiziDopo(soglia, &servizi);
    }
    guid = IyacHwidGuidScritto();
    discord = IyacHwidDiscord();

    IyacHwidOreJson(j, "installazione_ore", dataOk, IyacHwidOre(inizio, ora));
    IyacHwidOreJson(j, "guid_scritto_dopo_ore", dataOk && guid > soglia, IyacHwidOre(inizio, guid));
    IyacHwidOreJson(j, "discord_dopo_ore", dataOk && discord != 0, IyacHwidOre(inizio, discord));
    IyacJsonKey(j, "mac_sovrascritti"); IyacJsonUInt(j, IyacHwidMacSovrascritti());
    IyacJsonKey(j, "driver_senza_file"); IyacJsonUInt(j, IyacHwidDriverSenzaFile());
    IyacJsonKey(j, "servizi_dopo"); if (serviziOk) IyacJsonUInt(j, servizi); else IyacJsonNull(j);
    IyacJsonKey(j, "setupapi");
    if (logOk) {
        ULONGLONG primo = log.primo ? IyacHwidDaLocale(log.primo) : 0;
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "sezioni_dopo"); IyacJsonUInt(j, log.sezioni);
        IyacJsonKey(j, "tpm_dopo"); IyacJsonUInt(j, log.tpm);
        IyacJsonKey(j, "disco_dopo"); IyacJsonUInt(j, log.disco);
        IyacHwidOreJson(j, "primo_dopo_ore", primo != 0, IyacHwidOre(inizio, primo));
        IyacJsonRaw(j, "}");
    } else {
        IyacJsonNull(j);
    }
    IyacJsonKey(j, "dispositivi");
    IyacJsonRaw(j, "[");
    for (i = 0; dataOk && i < 3u; i++) {
        IyacJsonItem(j);
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "classe"); IyacJsonStr(j, classi[i].nome, 8);
        IyacJsonKey(j, "presenti"); IyacJsonUInt(j, classi[i].presenti);
        IyacJsonKey(j, "tolti"); IyacJsonUInt(j, classi[i].tolti);
        IyacJsonKey(j, "nuovi_dopo"); IyacJsonUInt(j, classi[i].nuovi);
        IyacHwidOreJson(j, "primo_dopo_ore", classi[i].primo != 0, IyacHwidOre(inizio, classi[i].primo));
        IyacJsonRaw(j, "}");
    }
    IyacJsonRaw(j, "]");
}

void IyacHwidScrivi(IYAC_JSON *j)
{
    IYAC_SMBIOS_ID id;
    BOOL smbios = FALSE, guidOk, dataOk;
    UINT size = GetSystemFirmwareTable('RSMB', 0, NULL, 0);
    char guid[64];
    size_t guidLen = 0;
    DWORD data = 0, dataSize = sizeof(data);

    ZeroMemory(&id, sizeof(id));
    if (size > 8 && size <= IYAC_HWID_SMBIOS_MAX) {
        BYTE *buffer = (BYTE *)HeapAlloc(GetProcessHeap(), 0, size);
        if (buffer != NULL) {
            smbios = GetSystemFirmwareTable('RSMB', 0, buffer, size) == size && IyacSmbiosIdentita(buffer + 8, size - 8, &id);
            HeapFree(GetProcessHeap(), 0, buffer);
        }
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
    IyacJsonRaw(j, "}");
}
