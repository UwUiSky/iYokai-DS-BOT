/*
 * ac_driver/servizio/smm.c
 * ========================
 * Tracce del cheat nel firmware (D187), lato servizio: conteggio delle SMI nel tempo, misura del tempo
 * rubato, registri di protezione letti dal driver, tabella WSMT, protezioni di Windows (Win32_DeviceGuard),
 * processi con il privilegio sulle variabili UEFI acceso e elenco dei NOMI delle variabili UEFI.
 * Tutto parte solo a torneo aperto (D172). Si riferiscono numeri e fatti: non si decide nulla.
 * Mai lettura della memoria di altri processi (solo il loro token), mai scrittura di variabili UEFI.
 * Funzioni coperte: SPEC D.18, D187 (FIRMWARE_SMM.md 2, 5, 7.1).
 */
#define COBJMACROS
#include <winsock2.h>
#include <wbemidl.h>
#include <oleauto.h>
#include <tlhelp32.h>
#include "iyac_servizio.h"
#include "smm_analisi.h"

#define IYAC_SMM_PASSO_MS          1000u      /* un campione dei contatori ogni secondo */
#define IYAC_SMM_MISURA_OGNI_MS    30000u     /* una misura dei buchi ogni 30 secondi */
#define IYAC_SMM_UEFI_OGNI_MS      120000u    /* elenco delle variabili UEFI ogni 2 minuti */
#define IYAC_SMM_ATTESA_STOP_MS    INFINITE
#define IYAC_UEFI_HASH_MAX         2048u
#define IYAC_UEFI_ELENCO_MAX       300u
#define IYAC_UEFI_NUOVE_MAX        16u
#define IYAC_PRIVILEGIATI_MAX      32u
#define IYAC_UEFI_BUFFER_MAX       (2u * 1024u * 1024u)
#define IYAC_UEFI_NOME_CHARS       48u

typedef struct _IYAC_SMM_STATO {
    CRITICAL_SECTION lock;
    BOOL lockPronto;
    IYAC_DRIVER *driver;
    HANDLE thread;
    HANDLE ferma;

    IYAC_SMI_STATS smi;
    IYAC_SMM_OUT ultimo;
    BOOL haUltimo;
    BOOL contatoreValido;
    ULONG letture, lettureFallite;

    ULONG misure, misureFallite;
    ULONG coreValidi, globaliUltima, globaliTotali, lunghezzaMax, lunghezzaTot, tscKHz;

    BOOL uefiLetto;
    ULONG uefiTotale, uefiCambi;
    ULONGLONG uefiFirma;
    ULONG uefiPrimiN;
    ULONGLONG uefiPrimi[IYAC_UEFI_HASH_MAX];
} IYAC_SMM_STATO;

static IYAC_SMM_STATO g_smm;

/* ---------------------------------------------------------------- variabili UEFI (solo i nomi) */

typedef struct _IYAC_VAR_NAME {
    ULONG NextEntryOffset;
    GUID VendorGuid;
    WCHAR Name[1];
} IYAC_VAR_NAME;

typedef LONG (NTAPI *IYAC_NT_ENUM_ENV)(ULONG, PVOID, PULONG);
#define IYAC_ENV_NAMES 1u

typedef struct _IYAC_UEFI {
    BOOL letto;
    ULONG totale;
    ULONGLONG firma;
    ULONG nHash;
    ULONGLONG hash[IYAC_UEFI_HASH_MAX];
    BYTE *buffer;                         /* l'elenco grezzo, finché serve per scriverlo nel rapporto */
    ULONG bufferLen;
} IYAC_UEFI;

static ULONGLONG IyacFnv(ULONGLONG h, const void *dati, size_t n)
{
    const BYTE *p = (const BYTE *)dati;
    size_t i;
    for (i = 0; i < n; i++) {
        h ^= p[i];
        h *= 0x100000001B3ull;
    }
    return h;
}

/* Accende il privilegio per la durata della lettura e lo rimette com'era. */
static BOOL IyacPrivilegioAccendi(const WCHAR *nome, BOOL *eraAcceso)
{
    HANDLE token;
    TOKEN_PRIVILEGES nuovo, vecchio;
    DWORD len = 0;
    BOOL ok = FALSE;

    *eraAcceso = FALSE;
    if (!OpenProcessToken(GetCurrentProcess(), TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY, &token)) return FALSE;
    nuovo.PrivilegeCount = 1;
    nuovo.Privileges[0].Attributes = SE_PRIVILEGE_ENABLED;
    if (LookupPrivilegeValueW(NULL, nome, &nuovo.Privileges[0].Luid)) {
        ZeroMemory(&vecchio, sizeof(vecchio));
        if (AdjustTokenPrivileges(token, FALSE, &nuovo, sizeof(vecchio), &vecchio, &len) && GetLastError() == ERROR_SUCCESS) {
            ok = TRUE;
            *eraAcceso = (vecchio.PrivilegeCount == 0);   /* nessun cambio = era già acceso */
        }
    }
    CloseHandle(token);
    return ok;
}

static void IyacPrivilegioSpegni(const WCHAR *nome)
{
    HANDLE token;
    TOKEN_PRIVILEGES p;
    if (!OpenProcessToken(GetCurrentProcess(), TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY, &token)) return;
    p.PrivilegeCount = 1;
    p.Privileges[0].Attributes = 0;
    if (LookupPrivilegeValueW(NULL, nome, &p.Privileges[0].Luid)) {
        AdjustTokenPrivileges(token, FALSE, &p, sizeof(p), NULL, NULL);
    }
    CloseHandle(token);
}

static void IyacUefiLibera(IYAC_UEFI *u)
{
    if (u->buffer != NULL) HeapFree(GetProcessHeap(), 0, u->buffer);
    u->buffer = NULL;
    u->bufferLen = 0;
}

/* Elenco dei nomi (e dei GUID) delle variabili UEFI. Nessun valore, nessuna scrittura. */
static void IyacUefiLeggi(IYAC_UEFI *u)
{
    IYAC_NT_ENUM_ENV enumera;
    HMODULE ntdll = GetModuleHandleW(L"ntdll.dll");
    BOOL eraAcceso = FALSE, acceso;
    ULONG len = 64u * 1024u;
    IYAC_VAR_NAME *v;
    int tentativi;
    LONG st = -1;

    ZeroMemory(u, sizeof(*u));
    u->firma = 0xCBF29CE484222325ull;
    if (ntdll == NULL) return;
    enumera = (IYAC_NT_ENUM_ENV)(void *)GetProcAddress(ntdll, "NtEnumerateSystemEnvironmentValuesEx");
    if (enumera == NULL) return;

    acceso = IyacPrivilegioAccendi(L"SeSystemEnvironmentPrivilege", &eraAcceso);
    if (!acceso) return;
    for (tentativi = 0; tentativi < 4; tentativi++) {
        u->buffer = (BYTE *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, len);
        if (u->buffer == NULL) break;
        ULONG usato = len;
        st = enumera(IYAC_ENV_NAMES, u->buffer, &usato);
        if (st >= 0) { u->bufferLen = usato < len ? usato : len; break; }
        IyacUefiLibera(u);
        if ((ULONG)st != 0xC0000023ul /* STATUS_BUFFER_TOO_SMALL */ || usato <= len || usato > IYAC_UEFI_BUFFER_MAX) break;
        len = usato + 4096u;
    }
    if (!eraAcceso) IyacPrivilegioSpegni(L"SeSystemEnvironmentPrivilege");
    if (u->buffer == NULL || st < 0) { IyacUefiLibera(u); return; }

    /* Percorso dell'elenco: ogni voce porta l'offset della successiva (0 = ultima). Si controlla che resti nel buffer. */
    {
        ULONG off = 0;
        for (;;) {
            size_t nomeBytes;
            ULONGLONG h;
            if (off + sizeof(ULONG) + sizeof(GUID) > u->bufferLen) break;
            v = (IYAC_VAR_NAME *)(u->buffer + off);
            nomeBytes = (v->NextEntryOffset != 0 ? v->NextEntryOffset : u->bufferLen - off) - (sizeof(ULONG) + sizeof(GUID));
            if (v->NextEntryOffset != 0 && (v->NextEntryOffset < sizeof(ULONG) + sizeof(GUID) || off + v->NextEntryOffset > u->bufferLen)) break;
            if (nomeBytes > 2048) nomeBytes = 2048;
            h = IyacFnv(0xCBF29CE484222325ull, &v->VendorGuid, sizeof(GUID));
            h = IyacFnv(h, v->Name, wcsnlen_s(v->Name, nomeBytes / sizeof(WCHAR)) * sizeof(WCHAR));
            if (u->nHash < IYAC_UEFI_HASH_MAX) u->hash[u->nHash++] = h;
            u->firma ^= h;                  /* l'ordine non conta: si confronta l'insieme */
            u->totale++;
            if (v->NextEntryOffset == 0) break;
            off += v->NextEntryOffset;
        }
    }
    u->letto = TRUE;
}

/* ---------------------------------------------------------------- filo del campionatore SMM */

static void IyacSmmCampionaContatori(void)
{
    IYAC_SMM_OUT out;
    ULONG i;
    ULONGLONG massimo = 0;

    if (!IyacDriverQuery(g_smm.driver, IOCTL_IYAC_GET_SMM, NULL, 0, &out, sizeof(out))) {
        g_smm.lettureFallite++;
        return;
    }
    g_smm.letture++;
    if (out.CoreCount > IYAC_SMM_CORES_MAX) return;
    g_smm.ultimo = out;
    g_smm.haUltimo = TRUE;
    g_smm.contatoreValido = (out.Flags & IYAC_SMM_SMI_COUNT_VALID) != 0;
    if (!g_smm.contatoreValido) return;
    for (i = 0; i < out.CoreCount; i++) {
        /* Le SMI fermano tutti i core: il contatore è lo stesso su ognuno. Si prende il più alto. */
        ULONGLONG v = ((ULONGLONG)out.SmiCount[i].High << 32) | out.SmiCount[i].Low;
        if (v > massimo) massimo = v;
    }
    IyacSmiAggiungi(&g_smm.smi, massimo, GetTickCount64());
}

static void IyacSmmMisuraBuchi(void)
{
    IYAC_SMM_SAMPLE_IN in;
    IYAC_SMM_SAMPLE_OUT *out = (IYAC_SMM_SAMPLE_OUT *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(IYAC_SMM_SAMPLE_OUT));
    IYAC_BUCHI_CORE core[IYAC_BUCHI_CORE_MAX];
    IYAC_BUCHI_RIASSUNTO r;
    ULONG i, g;

    if (out == NULL) return;
    ZeroMemory(&in, sizeof(in));
    in.Header.Size = sizeof(in);
    in.Header.Version = IYAC_ABI_VERSION;
    if (!IyacDriverQuery(g_smm.driver, IOCTL_IYAC_SMM_SAMPLE, &in, sizeof(in), out, sizeof(*out)) || out->CoreCount > IYAC_SMM_CORES_MAX) {
        g_smm.misureFallite++;
        HeapFree(GetProcessHeap(), 0, out);
        return;
    }
    ZeroMemory(core, sizeof(core));
    for (i = 0; i < out->CoreCount; i++) {
        core[i].valido = (out->Cores[i].Flags & IYAC_SMM_CORE_DONE) != 0 && (out->Cores[i].Flags & IYAC_SMM_CORE_MISSED) == 0;
        core[i].n = out->Cores[i].Count > IYAC_BUCHI_PER_CORE ? IYAC_BUCHI_PER_CORE : out->Cores[i].Count;
        for (g = 0; g < core[i].n; g++) {
            core[i].g[g].offsetUs = out->Cores[i].Gaps[g].OffsetUs;
            core[i].g[g].lengthUs = out->Cores[i].Gaps[g].LengthUs;
        }
    }
    IyacBuchiAnalizza(core, out->CoreCount, &r);
    g_smm.misure++;
    g_smm.coreValidi = r.coreValidi;
    g_smm.globaliUltima = r.globali;
    g_smm.globaliTotali += r.globali;
    g_smm.lunghezzaTot += r.lunghezzaTot;
    if (r.lunghezzaMax > g_smm.lunghezzaMax) g_smm.lunghezzaMax = r.lunghezzaMax;
    g_smm.tscKHz = out->TscKHz;
    HeapFree(GetProcessHeap(), 0, out);
}

static void IyacSmmControllaUefi(void)
{
    IYAC_UEFI *u = (IYAC_UEFI *)HeapAlloc(GetProcessHeap(), 0, sizeof(IYAC_UEFI));   /* 16 KB: sul heap, non sulla pila */

    if (u == NULL) return;
    IyacUefiLeggi(u);
    IyacUefiLibera(u);
    if (u->letto) {
        if (!g_smm.uefiLetto) {
            g_smm.uefiLetto = TRUE;
            g_smm.uefiPrimiN = u->nHash;
            CopyMemory(g_smm.uefiPrimi, u->hash, sizeof(ULONGLONG) * u->nHash);
        } else if (u->firma != g_smm.uefiFirma) {
            g_smm.uefiCambi++;
        }
        g_smm.uefiFirma = u->firma;
        g_smm.uefiTotale = u->totale;
    }
    HeapFree(GetProcessHeap(), 0, u);
}

static DWORD WINAPI IyacSmmFilo(LPVOID parametro)
{
    ULONGLONG ultimaMisura = 0, ultimoUefi = 0;
    UNREFERENCED_PARAMETER(parametro);

    for (;;) {
        ULONGLONG ora;
        if (WaitForSingleObject(g_smm.ferma, IYAC_SMM_PASSO_MS) != WAIT_TIMEOUT) break;
        if (!IyacAvvioTorneoAperto()) {            /* fuori dal torneo non si legge nulla (D172) */
            continue;
        }
        ora = GetTickCount64();
        EnterCriticalSection(&g_smm.lock);
        IyacSmmCampionaContatori();
        if (ora - ultimaMisura >= IYAC_SMM_MISURA_OGNI_MS) {
            ultimaMisura = ora;
            IyacSmmMisuraBuchi();
        }
        if (ultimoUefi == 0 || ora - ultimoUefi >= IYAC_SMM_UEFI_OGNI_MS) {
            ultimoUefi = ora;
            IyacSmmControllaUefi();
        }
        LeaveCriticalSection(&g_smm.lock);
    }
    return 0;
}

BOOL IyacSmmAvvia(IYAC_DRIVER *d)
{
    if (g_smm.thread != NULL) return TRUE;
    ZeroMemory(&g_smm, sizeof(g_smm));
    InitializeCriticalSection(&g_smm.lock);
    g_smm.lockPronto = TRUE;
    IyacSmiInizia(&g_smm.smi);
    g_smm.driver = d;
    g_smm.ferma = CreateEventW(NULL, TRUE, FALSE, NULL);
    if (g_smm.ferma == NULL) return FALSE;
    g_smm.thread = CreateThread(NULL, 0, IyacSmmFilo, NULL, 0, NULL);
    if (g_smm.thread == NULL) {
        CloseHandle(g_smm.ferma);
        g_smm.ferma = NULL;
        return FALSE;
    }
    return TRUE;
}

void IyacSmmFerma(void)
{
    if (g_smm.thread == NULL) return;
    SetEvent(g_smm.ferma);
    WaitForSingleObject(g_smm.thread, IYAC_SMM_ATTESA_STOP_MS);
    CloseHandle(g_smm.thread);
    CloseHandle(g_smm.ferma);
    g_smm.thread = NULL;
    g_smm.ferma = NULL;
    g_smm.driver = NULL;
}

/* ---------------------------------------------------------------- WSMT */

static void IyacScriviWsmt(IYAC_JSON *j, const char **segnali, int *n, int max)
{
    BYTE *tab;
    UINT size = GetSystemFirmwareTable('ACPI', 'TMSW', NULL, 0);     /* l'ID è la firma al contrario */

    IyacJsonKey(j, "wsmt");
    IyacJsonRaw(j, "{");
    if (size < 40 || size > 4096) {
        IyacJsonKey(j, "presente"); IyacJsonBool(j, FALSE);
        IyacJsonRaw(j, "}");
        IyacSmmSegnale(segnali, n, max, "wsmt_assente");
        return;
    }
    tab = (BYTE *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, size);
    if (tab == NULL || GetSystemFirmwareTable('ACPI', 'TMSW', tab, size) != size) {
        IyacJsonKey(j, "presente"); IyacJsonBool(j, FALSE);
        IyacJsonRaw(j, "}");
        if (tab != NULL) HeapFree(GetProcessHeap(), 0, tab);
        IyacSmmSegnale(segnali, n, max, "wsmt_assente");
        return;
    }
    {
        DWORD flag = (DWORD)tab[36] | ((DWORD)tab[37] << 8) | ((DWORD)tab[38] << 16) | ((DWORD)tab[39] << 24);
        IyacJsonKey(j, "presente"); IyacJsonBool(j, TRUE);
        IyacJsonKey(j, "buffer_fissi"); IyacJsonBool(j, (flag & 1u) != 0);
        IyacJsonKey(j, "puntatori_annidati"); IyacJsonBool(j, (flag & 2u) != 0);
        IyacJsonKey(j, "risorse_di_sistema"); IyacJsonBool(j, (flag & 4u) != 0);
        if ((flag & 7u) != 7u) IyacSmmSegnale(segnali, n, max, "wsmt_incompleto");
    }
    IyacJsonRaw(j, "}");
    HeapFree(GetProcessHeap(), 0, tab);
}

/* ---------------------------------------------------------------- Win32_DeviceGuard (WMI) */

typedef struct _IYAC_DG {
    BOOL letto;
    LONG vbs;                  /* 0 spento, 1 abilitato non in corso, 2 in corso */
    BOOL secureLaunch;         /* servizio 3 in corso */
    BOOL smmMisurata;          /* servizio 4 in corso (misura del firmware SMM) */
    BOOL hvci;                 /* servizio 2 in corso */
} IYAC_DG;

static void IyacDeviceGuard(IYAC_DG *dg)
{
    HRESULT hr;
    BOOL coIniziato = FALSE;
    IWbemLocator *loc = NULL;
    IWbemServices *svc = NULL;
    IEnumWbemClassObject *en = NULL;
    IWbemClassObject *obj = NULL;
    ULONG ret = 0;
    BSTR ns = NULL, lingua = NULL, query = NULL;
    VARIANT v;

    ZeroMemory(dg, sizeof(*dg));
    hr = CoInitializeEx(NULL, COINIT_MULTITHREADED);
    if (SUCCEEDED(hr)) coIniziato = TRUE;
    else if (hr != RPC_E_CHANGED_MODE) return;

    if (FAILED(CoCreateInstance(&CLSID_WbemLocator, NULL, CLSCTX_INPROC_SERVER, &IID_IWbemLocator, (LPVOID *)&loc))) goto fine;
    ns = SysAllocString(L"ROOT\\Microsoft\\Windows\\DeviceGuard");
    lingua = SysAllocString(L"WQL");
    query = SysAllocString(L"SELECT * FROM Win32_DeviceGuard");
    if (ns == NULL || lingua == NULL || query == NULL) goto fine;
    if (FAILED(IWbemLocator_ConnectServer(loc, ns, NULL, NULL, NULL, 0, NULL, NULL, &svc))) goto fine;
    if (FAILED(CoSetProxyBlanket((IUnknown *)svc, RPC_C_AUTHN_WINNT, RPC_C_AUTHZ_NONE, NULL, RPC_C_AUTHN_LEVEL_CALL, RPC_C_IMP_LEVEL_IMPERSONATE, NULL, EOAC_NONE))) goto fine;
    if (FAILED(IWbemServices_ExecQuery(svc, lingua, query, WBEM_FLAG_FORWARD_ONLY | WBEM_FLAG_RETURN_IMMEDIATELY, NULL, &en))) goto fine;
    if (FAILED(IEnumWbemClassObject_Next(en, 10000, 1, &obj, &ret)) || ret == 0 || obj == NULL) goto fine;

    VariantInit(&v);
    if (SUCCEEDED(IWbemClassObject_Get(obj, L"VirtualizationBasedSecurityStatus", 0, &v, NULL, NULL)) && (V_VT(&v) == VT_I4)) {
        dg->vbs = V_I4(&v);
    }
    VariantClear(&v);
    if (SUCCEEDED(IWbemClassObject_Get(obj, L"SecurityServicesRunning", 0, &v, NULL, NULL)) && (V_VT(&v) & VT_ARRAY) && V_ARRAY(&v) != NULL) {
        SAFEARRAY *sa = V_ARRAY(&v);
        LONG lo = 0, hi = -1, i;
        if (SUCCEEDED(SafeArrayGetLBound(sa, 1, &lo)) && SUCCEEDED(SafeArrayGetUBound(sa, 1, &hi)) && hi - lo < 32) {
            for (i = lo; i <= hi; i++) {
                LONG servizio = 0;
                if (SUCCEEDED(SafeArrayGetElement(sa, &i, &servizio))) {
                    if (servizio == 2) dg->hvci = TRUE;
                    if (servizio == 3) dg->secureLaunch = TRUE;
                    if (servizio == 4) dg->smmMisurata = TRUE;
                }
            }
        }
        dg->letto = TRUE;
    }
    VariantClear(&v);

fine:
    if (obj != NULL) IWbemClassObject_Release(obj);
    if (en != NULL) IEnumWbemClassObject_Release(en);
    if (svc != NULL) IWbemServices_Release(svc);
    if (loc != NULL) IWbemLocator_Release(loc);
    if (ns != NULL) SysFreeString(ns);
    if (lingua != NULL) SysFreeString(lingua);
    if (query != NULL) SysFreeString(query);
    if (coIniziato) CoUninitialize();
}

static void IyacScriviDeviceGuard(IYAC_JSON *j, const char **segnali, int *n, int max)
{
    IYAC_DG dg;

    IyacDeviceGuard(&dg);
    IyacJsonKey(j, "device_guard");
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "letto"); IyacJsonBool(j, dg.letto);
    if (dg.letto) {
        IyacJsonKey(j, "vbs"); IyacJsonInt(j, dg.vbs);
        IyacJsonKey(j, "hvci"); IyacJsonBool(j, dg.hvci);
        IyacJsonKey(j, "secure_launch"); IyacJsonBool(j, dg.secureLaunch);
        IyacJsonKey(j, "smm_misurata"); IyacJsonBool(j, dg.smmMisurata);
        if (!dg.secureLaunch) IyacSmmSegnale(segnali, n, max, "secure_launch_spento");
        if (!dg.smmMisurata) IyacSmmSegnale(segnali, n, max, "protezione_smm_windows_spenta");
    } else {
        IyacSmmSegnale(segnali, n, max, "device_guard_non_letto");
    }
    IyacJsonRaw(j, "}");
}

/* ---------------------------------------------------------------- processi con il privilegio UEFI acceso */

static BOOL IyacHaPrivilegioAcceso(HANDLE token, const LUID *luid)
{
    DWORD len = 0;
    TOKEN_PRIVILEGES *tp;
    BOOL acceso = FALSE;
    DWORD i;

    GetTokenInformation(token, TokenPrivileges, NULL, 0, &len);
    if (len == 0 || len > 4096) return FALSE;
    tp = (TOKEN_PRIVILEGES *)HeapAlloc(GetProcessHeap(), 0, len);
    if (tp == NULL) return FALSE;
    if (GetTokenInformation(token, TokenPrivileges, tp, len, &len)) {
        for (i = 0; i < tp->PrivilegeCount; i++) {
            if (tp->Privileges[i].Luid.LowPart == luid->LowPart && tp->Privileges[i].Luid.HighPart == luid->HighPart &&
                (tp->Privileges[i].Attributes & SE_PRIVILEGE_ENABLED) != 0) {
                acceso = TRUE;
                break;
            }
        }
    }
    HeapFree(GetProcessHeap(), 0, tp);
    return acceso;
}

static void IyacScriviPrivilegiati(IYAC_JSON *j, const char **segnali, int *n, int max)
{
    HANDLE snap;
    PROCESSENTRY32W pe;
    LUID luid;
    WCHAR windir[MAX_PATH];
    UINT windirLen;
    DWORD mio = GetCurrentProcessId();
    ULONG trovati = 0, esterni = 0;

    IyacJsonKey(j, "privilegio_uefi");
    IyacJsonRaw(j, "[");
    windirLen = GetSystemWindowsDirectoryW(windir, MAX_PATH);
    if (windirLen == 0 || windirLen >= MAX_PATH || !LookupPrivilegeValueW(NULL, L"SeSystemEnvironmentPrivilege", &luid)) {
        IyacJsonRaw(j, "]");
        IyacSmmSegnale(segnali, n, max, "processi_privilegio_uefi_non_letti");
        return;
    }
    snap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (snap == INVALID_HANDLE_VALUE) {
        IyacJsonRaw(j, "]");
        IyacSmmSegnale(segnali, n, max, "processi_privilegio_uefi_non_letti");
        return;
    }
    ZeroMemory(&pe, sizeof(pe));
    pe.dwSize = sizeof(pe);
    if (Process32FirstW(snap, &pe)) {
        do {
            HANDLE proc, token = NULL;
            WCHAR path[MAX_PATH], redatto[MAX_PATH];
            DWORD pathLen = MAX_PATH;
            BOOL acceso, diWindows;

            if (pe.th32ProcessID == mio || pe.th32ProcessID == 0 || pe.th32ProcessID == 4) continue;
            proc = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, pe.th32ProcessID);   /* solo il token: mai la memoria */
            if (proc == NULL) continue;
            acceso = FALSE;
            if (OpenProcessToken(proc, TOKEN_QUERY, &token)) {
                acceso = IyacHaPrivilegioAcceso(token, &luid);
                CloseHandle(token);
            }
            if (acceso) {
                path[0] = L'\0';
                diWindows = FALSE;
                if (QueryFullProcessImageNameW(proc, 0, path, &pathLen)) {
                    diWindows = (_wcsnicmp(path, windir, windirLen) == 0 && path[windirLen] == L'\\');
                }
                trovati++;
                if (!diWindows) esterni++;
                if (trovati <= IYAC_PRIVILEGIATI_MAX) {
                    IyacJsonItem(j);
                    IyacJsonRaw(j, "{");
                    IyacJsonKey(j, "pid"); IyacJsonUInt(j, pe.th32ProcessID);
                    IyacJsonKey(j, "nome"); IyacJsonStrW(j, pe.szExeFile, 64);
                    IyacRedigiPercorso(path, redatto, MAX_PATH);
                    IyacJsonKey(j, "percorso"); IyacJsonStrW(j, redatto, MAX_PATH);
                    IyacJsonKey(j, "di_windows"); IyacJsonBool(j, diWindows);
                    IyacJsonRaw(j, "}");
                }
            }
            CloseHandle(proc);
        } while (Process32NextW(snap, &pe));
    }
    CloseHandle(snap);
    IyacJsonRaw(j, "]");
    IyacJsonKey(j, "privilegio_uefi_totale"); IyacJsonUInt(j, trovati);
    if (esterni != 0) IyacSmmSegnale(segnali, n, max, "privilegio_uefi_in_programma_esterno");
}

/* ---------------------------------------------------------------- variabili UEFI nel rapporto */

static void IyacScriviUefi(IYAC_JSON *j, const char **segnali, int *n, int max)
{
    IYAC_UEFI *pu = (IYAC_UEFI *)HeapAlloc(GetProcessHeap(), 0, sizeof(IYAC_UEFI));   /* 16 KB ciascuno: sul heap */
    ULONGLONG *primi = (ULONGLONG *)HeapAlloc(GetProcessHeap(), 0, sizeof(ULONGLONG) * IYAC_UEFI_HASH_MAX);
    ULONG off = 0, scritte = 0, nuove = 0, k;
    ULONG cambi, primiN;
    BOOL primoLetto;

    if (pu == NULL || primi == NULL) {
        if (pu != NULL) HeapFree(GetProcessHeap(), 0, pu);
        if (primi != NULL) HeapFree(GetProcessHeap(), 0, primi);
        IyacJsonKey(j, "uefi");
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "letto"); IyacJsonBool(j, FALSE);
        IyacJsonRaw(j, "}");
        IyacSmmSegnale(segnali, n, max, "variabili_uefi_non_lette");
        return;
    }

    EnterCriticalSection(&g_smm.lock);
    cambi = g_smm.uefiCambi;
    primoLetto = g_smm.uefiLetto;
    primiN = g_smm.uefiPrimiN;
    CopyMemory(primi, g_smm.uefiPrimi, sizeof(ULONGLONG) * primiN);
    LeaveCriticalSection(&g_smm.lock);

    IyacUefiLeggi(pu);
    IyacJsonKey(j, "uefi");
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "letto"); IyacJsonBool(j, pu->letto);
    if (!pu->letto) {
        IyacJsonRaw(j, "}");
        IyacSmmSegnale(segnali, n, max, "variabili_uefi_non_lette");
        IyacUefiLibera(pu);
        HeapFree(GetProcessHeap(), 0, pu);
        HeapFree(GetProcessHeap(), 0, primi);
        return;
    }
    IyacJsonKey(j, "totale"); IyacJsonUInt(j, pu->totale);
    IyacJsonKey(j, "cambi_nella_sessione"); IyacJsonUInt(j, cambi);
    IyacJsonKey(j, "variabili");
    IyacJsonRaw(j, "[");
    while (off + sizeof(ULONG) + sizeof(GUID) <= pu->bufferLen && scritte < IYAC_UEFI_ELENCO_MAX) {
        IYAC_VAR_NAME *v = (IYAC_VAR_NAME *)(pu->buffer + off);
        size_t maxBytes = (v->NextEntryOffset != 0 ? v->NextEntryOffset : pu->bufferLen - off);
        WCHAR guid[40];
        ULONGLONG h;
        BOOL nuova = TRUE;

        if (maxBytes < sizeof(ULONG) + sizeof(GUID) || off + maxBytes > pu->bufferLen) break;
        maxBytes -= sizeof(ULONG) + sizeof(GUID);
        if (maxBytes > 2048) maxBytes = 2048;
        if (StringFromGUID2(&v->VendorGuid, guid, 40) == 0) guid[0] = L'\0';
        h = IyacFnv(0xCBF29CE484222325ull, &v->VendorGuid, sizeof(GUID));
        h = IyacFnv(h, v->Name, wcsnlen_s(v->Name, maxBytes / sizeof(WCHAR)) * sizeof(WCHAR));
        for (k = 0; primoLetto && k < primiN; k++) if (primi[k] == h) { nuova = FALSE; break; }
        if (!primoLetto) nuova = FALSE;
        IyacJsonItem(j);
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "guid"); IyacJsonStrW(j, guid, 40);
        IyacJsonKey(j, "nome"); IyacJsonStrW(j, v->Name, IYAC_UEFI_NOME_CHARS);
        if (nuova && nuove < IYAC_UEFI_NUOVE_MAX) { IyacJsonKey(j, "nuova"); IyacJsonBool(j, TRUE); }
        if (nuova) nuove++;
        IyacJsonRaw(j, "}");
        scritte++;
        if (v->NextEntryOffset == 0) break;
        off += v->NextEntryOffset;
    }
    IyacJsonRaw(j, "]");
    IyacJsonKey(j, "nuove_dopo_l_avvio"); IyacJsonUInt(j, nuove);
    IyacJsonKey(j, "troncato"); IyacJsonBool(j, pu->totale > scritte);
    IyacJsonRaw(j, "}");
    IyacUefiLibera(pu);
    HeapFree(GetProcessHeap(), 0, pu);
    HeapFree(GetProcessHeap(), 0, primi);
    if (cambi != 0) IyacSmmSegnale(segnali, n, max, "variabili_uefi_cambiate_in_sessione");
}

/* ---------------------------------------------------------------- rapporto */

void IyacSmmSegnale(const char **segnali, int *n, int max, const char *nome)
{
    int i;
    for (i = 0; i < *n; i++) if (strcmp(segnali[i], nome) == 0) return;
    if (*n < max) segnali[(*n)++] = nome;
}

static void IyacScriviContatori(IYAC_JSON *j, const char **segnali, int *n, int max)
{
    IYAC_SMM_OUT ultimo;
    IYAC_SMI_STATS smi;
    IYAC_SMI_RIASSUNTO r;
    IYAC_SMM_REGISTRI reg;
    BOOL haUltimo, valido;
    ULONG misure, misureFallite, globaliTot, globaliUltima, lunghezzaMax, lunghezzaTot, coreValidi, tscKHz, letture, fallite;
    unsigned prot, bit;
    const char *produttore;

    EnterCriticalSection(&g_smm.lock);
    ultimo = g_smm.ultimo; haUltimo = g_smm.haUltimo; valido = g_smm.contatoreValido; smi = g_smm.smi;
    misure = g_smm.misure; misureFallite = g_smm.misureFallite; globaliTot = g_smm.globaliTotali;
    globaliUltima = g_smm.globaliUltima; lunghezzaMax = g_smm.lunghezzaMax; lunghezzaTot = g_smm.lunghezzaTot;
    coreValidi = g_smm.coreValidi; tscKHz = g_smm.tscKHz; letture = g_smm.letture; fallite = g_smm.lettureFallite;
    LeaveCriticalSection(&g_smm.lock);

    IyacJsonKey(j, "smm");
    IyacJsonRaw(j, "{");
    if (!haUltimo) {
        IyacJsonKey(j, "letto"); IyacJsonBool(j, FALSE);
        IyacJsonRaw(j, "}");
        IyacSmmSegnale(segnali, n, max, "firmware_smm_non_letto");
        return;
    }
    IyacJsonKey(j, "letto"); IyacJsonBool(j, TRUE);
    produttore = (ultimo.Flags & IYAC_SMM_INTEL) ? "intel" : (ultimo.Flags & IYAC_SMM_AMD) ? "amd" : "altro";
    IyacJsonKey(j, "cpu");
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "produttore"); IyacJsonStr(j, produttore, 8);
    IyacJsonKey(j, "famiglia"); IyacJsonUInt(j, ultimo.CpuFamily);
    IyacJsonKey(j, "modello"); IyacJsonUInt(j, ultimo.CpuModel);
    IyacJsonKey(j, "hypervisor"); IyacJsonBool(j, (ultimo.Flags & IYAC_SMM_HYPERVISOR) != 0);
    IyacJsonKey(j, "core"); IyacJsonUInt(j, ultimo.CoreCount);
    IyacJsonRaw(j, "}");

    IyacSmiRiassumi(&smi, &r);
    IyacJsonKey(j, "smi");
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "contatore_valido"); IyacJsonBool(j, valido);
    IyacJsonKey(j, "con_contatore_prestazioni"); IyacJsonBool(j, (ultimo.Flags & IYAC_SMM_SMI_BY_PERFCTR) != 0);
    IyacJsonKey(j, "contatore_occupato"); IyacJsonBool(j, (ultimo.Flags & IYAC_SMM_PERFCTR_BUSY) != 0);
    IyacJsonKey(j, "totale_viste"); IyacJsonUInt(j, smi.somma);
    IyacJsonKey(j, "media_al_secondo_x1000"); IyacJsonUInt(j, (unsigned long long)(r.mediaAlSecondo * 1000.0));
    IyacJsonKey(j, "massimo_al_secondo_x1000"); IyacJsonUInt(j, (unsigned long long)(r.massimoAlSecondo * 1000.0));
    IyacJsonKey(j, "deviazione_x1000"); IyacJsonUInt(j, (unsigned long long)(r.deviazione * 1000.0));
    IyacJsonKey(j, "coefficiente_x1000"); IyacJsonUInt(j, (unsigned long long)(r.coefficiente * 1000.0));
    IyacJsonKey(j, "intervalli"); IyacJsonUInt(j, r.intervalli);
    IyacJsonKey(j, "intervalli_con_smi"); IyacJsonUInt(j, r.attivi);
    IyacJsonKey(j, "contatore_azzerato"); IyacJsonUInt(j, r.azzerati);
    IyacJsonKey(j, "regolare"); IyacJsonBool(j, r.regolare);
    IyacJsonKey(j, "letture"); IyacJsonUInt(j, letture);
    IyacJsonKey(j, "letture_fallite"); IyacJsonUInt(j, fallite);
    IyacJsonRaw(j, "}");
    if (!valido) IyacSmmSegnale(segnali, n, max, "smi_non_contate");
    if (r.regolare) IyacSmmSegnale(segnali, n, max, "smi_regolari_e_continue");

    IyacJsonKey(j, "buchi");
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "misure"); IyacJsonUInt(j, misure);
    IyacJsonKey(j, "misure_fallite"); IyacJsonUInt(j, misureFallite);
    IyacJsonKey(j, "core_validi"); IyacJsonUInt(j, coreValidi);
    IyacJsonKey(j, "globali_ultima"); IyacJsonUInt(j, globaliUltima);
    IyacJsonKey(j, "globali_totali"); IyacJsonUInt(j, globaliTot);
    IyacJsonKey(j, "lunghezza_max_us"); IyacJsonUInt(j, lunghezzaMax);
    IyacJsonKey(j, "lunghezza_tot_us"); IyacJsonUInt(j, lunghezzaTot);
    IyacJsonKey(j, "tsc_khz"); IyacJsonUInt(j, tscKHz);
    IyacJsonRaw(j, "}");
    if (misure == 0) IyacSmmSegnale(segnali, n, max, "tempo_rubato_non_misurato");
    else if (globaliTot != 0) IyacSmmSegnale(segnali, n, max, "buchi_su_tutti_i_core");

    /* Registri di protezione: raw nel rapporto, decodifica per i segnali. */
    ZeroMemory(&reg, sizeof(reg));
    reg.intel = (ultimo.Flags & IYAC_SMM_INTEL) != 0;
    reg.amd = (ultimo.Flags & IYAC_SMM_AMD) != 0;
    reg.bootGuardLetto = (ultimo.MsrValid & IYAC_SMM_MSR_BOOTGUARD) != 0;
    reg.bootGuard = ((unsigned long long)ultimo.BootGuard.High << 32) | ultimo.BootGuard.Low;
    reg.featureLetto = (ultimo.MsrValid & IYAC_SMM_MSR_FEATURECTRL) != 0;
    reg.featureControl = ((unsigned long long)ultimo.SmmFeatureControl.High << 32) | ultimo.SmmFeatureControl.Low;
    reg.smrrLetto = (ultimo.MsrValid & IYAC_SMM_MSR_SMRR_MASK) != 0;
    reg.smrrMask = ((unsigned long long)ultimo.SmrrMask.High << 32) | ultimo.SmrrMask.Low;
    reg.hwcrLetto = (ultimo.MsrValid & IYAC_SMM_MSR_HWCR) != 0;
    reg.hwcr = ((unsigned long long)ultimo.Hwcr.High << 32) | ultimo.Hwcr.Low;
    reg.smramcLetto = (ultimo.Flags & IYAC_SMM_PCI_VALID) != 0 && ultimo.HostSmramc != 0xFFFFFFFFul;
    reg.smramc = ultimo.HostSmramc;
    /* BIOS_CNTL: prima il controller SPI (dopo Skylake), poi l'LPC. */
    if (ultimo.BiosCntlSpi != 0xFFFFFFFFul) { reg.biosCntlLetto = 1; reg.biosCntl = ultimo.BiosCntlSpi; }
    else if (ultimo.BiosCntlLpc != 0xFFFFFFFFul) { reg.biosCntlLetto = 1; reg.biosCntl = ultimo.BiosCntlLpc; }
    reg.smiEnLetto = (ultimo.Flags & IYAC_SMM_SMI_EN_VALID) != 0;
    reg.smiEn = ultimo.SmiEn;
    prot = IyacSmmProtezioni(&reg);

    IyacJsonKey(j, "registri");
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "msr_letti"); IyacJsonUInt(j, ultimo.MsrValid);
    IyacJsonKey(j, "boot_guard"); IyacJsonUInt(j, reg.bootGuard);
    IyacJsonKey(j, "smm_feature_control"); IyacJsonUInt(j, reg.featureControl);
    IyacJsonKey(j, "smrr_mask"); IyacJsonUInt(j, reg.smrrMask);
    IyacJsonKey(j, "amd_hwcr"); IyacJsonUInt(j, reg.hwcr);
    IyacJsonKey(j, "host_smramc"); if (reg.smramcLetto) IyacJsonUInt(j, reg.smramc); else IyacJsonNull(j);
    IyacJsonKey(j, "bios_cntl"); if (reg.biosCntlLetto) IyacJsonUInt(j, reg.biosCntl); else IyacJsonNull(j);
    IyacJsonKey(j, "smi_en"); if (reg.smiEnLetto) IyacJsonUInt(j, reg.smiEn); else IyacJsonNull(j);
    IyacJsonKey(j, "pm_base"); IyacJsonUInt(j, ultimo.PmBase);
    IyacJsonKey(j, "tempo_secondario");
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "timer_acpi"); IyacJsonBool(j, (ultimo.Flags & IYAC_SMM_PMT_VALID) != 0);
    IyacJsonKey(j, "pmt_ticks"); if (ultimo.Flags & IYAC_SMM_PMT_VALID) IyacJsonUInt(j, ultimo.PmtTicks); else IyacJsonNull(j);
    IyacJsonKey(j, "tsc_ticks"); if (ultimo.Flags & IYAC_SMM_PMT_VALID) IyacJsonUInt(j, (((unsigned long long)ultimo.WindowTsc.High << 32) | ultimo.WindowTsc.Low)); else IyacJsonNull(j);
    IyacJsonKey(j, "finestra_us"); IyacJsonUInt(j, ultimo.WindowUs);
    IyacJsonKey(j, "aperf"); if (ultimo.Flags & IYAC_SMM_APERF_VALID) IyacJsonUInt(j, (((unsigned long long)ultimo.Aperf.High << 32) | ultimo.Aperf.Low)); else IyacJsonNull(j);
    IyacJsonKey(j, "mperf"); if (ultimo.Flags & IYAC_SMM_APERF_VALID) IyacJsonUInt(j, (((unsigned long long)ultimo.Mperf.High << 32) | ultimo.Mperf.Low)); else IyacJsonNull(j);
    IyacJsonKey(j, "kbc_0x64"); if (ultimo.Flags & IYAC_SMM_KBC_VALID) IyacJsonUInt(j, ultimo.KbcStatus); else IyacJsonNull(j);
    IyacJsonRaw(j, "}");
    IyacJsonKey(j, "base_acpi_confermata"); IyacJsonBool(j, (ultimo.Flags & IYAC_SMM_ACPI_BASE_FADT) != 0);
    IyacJsonKey(j, "protezioni");
    IyacJsonRaw(j, "[");
    for (bit = 1; bit != 0 && bit <= IYAC_SMM_P_SMI_USB_LEGACY; bit <<= 1) {
        if (prot & bit) {
            IyacJsonItem(j);
            IyacJsonStr(j, IyacSmmNomeProtezione(bit), 40);
            IyacSmmSegnale(segnali, n, max, IyacSmmNomeProtezione(bit));
        }
    }
    IyacJsonRaw(j, "]");
    IyacJsonRaw(j, "}");
    IyacJsonRaw(j, "}");
}

void IyacSmmScrivi(IYAC_JSON *j, const char **segnali, int *nSegnali, int maxSegnali)
{
    /* Fuori dal torneo non si legge nulla di tutto questo (D172). */
    if (!IyacAvvioTorneoAperto()) {
        IyacJsonKey(j, "smm");
        IyacJsonRaw(j, "{\"letto\":false,\"fuori_torneo\":true}");
        return;
    }
    if (!g_smm.lockPronto) {
        IyacJsonKey(j, "smm");
        IyacJsonRaw(j, "{\"letto\":false}");
        IyacSmmSegnale(segnali, nSegnali, maxSegnali, "firmware_smm_non_letto");
        return;
    }
    IyacScriviContatori(j, segnali, nSegnali, maxSegnali);
    IyacScriviWsmt(j, segnali, nSegnali, maxSegnali);
    IyacScriviDeviceGuard(j, segnali, nSegnali, maxSegnali);
    IyacScriviPrivilegiati(j, segnali, nSegnali, maxSegnali);
    IyacScriviUefi(j, segnali, nSegnali, maxSegnali);
}
