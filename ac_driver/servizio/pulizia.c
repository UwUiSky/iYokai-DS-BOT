/*
 * ac_driver/servizio/pulizia.c
 * ============================
 * Comando PULIZIA (D197): a fine torneo toglie tutto. Ferma e cancella driver e servizio (SCM), cancella i file, la chiave
 * HKLM\SOFTWARE\iYokai\AC e la chiave del torneo; cerca sui dischi fissi copie dei file dell'AC (per impronta delle build e per il
 * segno dell'avviso nel file PE), le cancella e le mette nel rapporto finale firmato (`copie_trovate`). Un file in uso si cancella
 * al prossimo riavvio (MoveFileEx con MOVEFILE_DELAY_UNTIL_REBOOT). La ricerca ha un tetto di tempo e non segue giunzioni né link.
 * Funzioni coperte: SPEC D.18 (#179, D197)
 */
#include "iyac_servizio.h"

#define IYAC_PUL_PERCORSO_MAX   1024u     /* percorsi più lunghi: la cartella si salta */
#define IYAC_PUL_TESTA          4096u     /* byte letti per riconoscere un PE */
#define IYAC_PUL_PERCORSO_RAPP  259u      /* come core/ac_build_logic (X:\ + 256) */
#define IYAC_PUL_COPIE_CAP      (420u * 1024u)
#define IYAC_PUL_SEZIONE        ".iyavv"  /* sezione dell'avviso (include/iyac_avviso.h) */

typedef struct _IYAC_PUL {
    BYTE sha[IYAC_PULIZIA_SHA_MAX + 2][32];
    unsigned nSha;
    WCHAR proprioExe[MAX_PATH];
    WCHAR proprioDriver[MAX_PATH + 32];
    ULONGLONG scadenza;
    BOOL tempoScaduto;
    IYAC_JSON copie;
    unsigned nCopie;
    unsigned omesse;
    unsigned fileRimossi;
    unsigned alRiavvio;
} IYAC_PUL;

static int IyacPulHex(char c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    return -1;
}

/* <nonce>[\n<sha256 64 hex minuscoli>]...: al massimo IYAC_PULIZIA_SHA_MAX impronte, niente altro. */
static BOOL IyacPulLeggi(const char *arg, size_t len, char nonce[IYAC_NONCE_HEX_CHARS + 1], IYAC_PUL *p)
{
    size_t pos = IYAC_NONCE_HEX_CHARS;
    unsigned i;

    if (len < IYAC_NONCE_HEX_CHARS || !IyacNonceValido(arg, IYAC_NONCE_HEX_CHARS)) return FALSE;
    CopyMemory(nonce, arg, IYAC_NONCE_HEX_CHARS);
    nonce[IYAC_NONCE_HEX_CHARS] = '\0';
    while (pos < len) {
        if (len - pos < 65 || arg[pos] != '\n' || p->nSha >= IYAC_PULIZIA_SHA_MAX) return FALSE;
        for (i = 0; i < 32; i++) {
            int a = IyacPulHex(arg[pos + 1 + 2 * i]);
            int b = IyacPulHex(arg[pos + 2 + 2 * i]);
            if (a < 0 || b < 0) return FALSE;
            p->sha[p->nSha][i] = (BYTE)((a << 4) | b);
        }
        p->nSha++;
        pos += 65;
    }
    return TRUE;
}

static BOOL IyacPulSha(const WCHAR *path, BYTE out[32])
{
    HANDLE f = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, OPEN_EXISTING,
                           FILE_FLAG_SEQUENTIAL_SCAN | FILE_FLAG_OPEN_REPARSE_POINT, NULL);
    BCRYPT_HASH_HANDLE h = NULL;
    BYTE *buf;
    DWORD got = 0;
    BOOL ok = FALSE;

    if (f == INVALID_HANDLE_VALUE) return FALSE;
    buf = (BYTE *)HeapAlloc(GetProcessHeap(), 0, 1024u * 1024u);
    if (buf != NULL && BCRYPT_SUCCESS(BCryptCreateHash(BCRYPT_SHA256_ALG_HANDLE, &h, NULL, 0, NULL, 0, 0))) {
        ok = TRUE;
        while (ReadFile(f, buf, 1024u * 1024u, &got, NULL) && got > 0) {
            if (!BCRYPT_SUCCESS(BCryptHashData(h, buf, got, 0))) { ok = FALSE; break; }
        }
        ok = ok && BCRYPT_SUCCESS(BCryptFinishHash(h, out, 32, 0));
        BCryptDestroyHash(h);
    }
    if (buf != NULL) HeapFree(GetProcessHeap(), 0, buf);
    CloseHandle(f);
    return ok;
}

/* 0 = non è un PE, 1 = PE senza avviso, 2 = PE con la sezione dell'avviso. Si leggono solo i primi 4 KB. */
static int IyacPulPe(const WCHAR *path)
{
    BYTE testa[IYAC_PUL_TESTA];
    DWORD got = 0, pe, tabella;
    WORD sezioni, opz, i;
    HANDLE f = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, OPEN_EXISTING,
                           FILE_FLAG_OPEN_REPARSE_POINT, NULL);

    if (f == INVALID_HANDLE_VALUE) return 0;
    if (!ReadFile(f, testa, sizeof(testa), &got, NULL)) got = 0;
    CloseHandle(f);
    if (got < 0x40 || testa[0] != 'M' || testa[1] != 'Z') return 0;
    pe = *(const DWORD *)(testa + 0x3C);
    if (pe > got - 24 || memcmp(testa + pe, "PE\0\0", 4) != 0) return 0;
    sezioni = *(const WORD *)(testa + pe + 6);
    opz = *(const WORD *)(testa + pe + 20);
    tabella = pe + 24u + opz;
    for (i = 0; i < sezioni && tabella + 40u * (i + 1u) <= got; i++) {
        if (memcmp(testa + tabella + 40u * i, IYAC_PUL_SEZIONE "\0\0", 8) == 0) return 2;
    }
    return 1;
}

/* Percorso per il rapporto: senza \\?\, UTF-8, il nome utente dopo \Users\ diventa «*». FALSE se troppo lungo. */
static BOOL IyacPulPercorso(const WCHAR *path, char *out, size_t outCap)
{
    WCHAR m[IYAC_PUL_PERCORSO_MAX];
    size_t i = 0, j = 0;
    size_t n = wcslen(path);

    while (i < n && j + 2 < ARRAYSIZE(m)) {
        if (i > 0 && _wcsnicmp(path + i, L"\\Users\\", 7) == 0) {
            CopyMemory(m + j, path + i, 7 * sizeof(WCHAR));
            j += 7; i += 7;
            while (i < n && path[i] != L'\\') i++;
            m[j++] = L'*';
            continue;
        }
        m[j++] = path[i++];
    }
    m[j] = L'\0';
    if (j > IYAC_PUL_PERCORSO_RAPP) return FALSE;
    return WideCharToMultiByte(CP_UTF8, 0, m, -1, out, (int)outCap, NULL, NULL) > 0;
}

/* Cancella ora, o al prossimo riavvio se il file è in uso. */
static void IyacPulCancella(IYAC_PUL *p, const WCHAR *path)
{
    SetFileAttributesW(path, FILE_ATTRIBUTE_NORMAL);
    if (DeleteFileW(path)) {
        p->fileRimossi++;
    } else if (GetLastError() != ERROR_FILE_NOT_FOUND && MoveFileExW(path, NULL, MOVEFILE_DELAY_UNTIL_REBOOT)) {
        p->alRiavvio++;
    }
}

static void IyacPulFile(IYAC_PUL *p, const WCHAR *path, const WIN32_FIND_DATAW *fd)
{
    ULONGLONG size = ((ULONGLONG)fd->nFileSizeHigh << 32) | fd->nFileSizeLow;
    BYTE sha[32];
    BOOL nostro = FALSE;
    unsigned i;
    int pe;
    char percorso[IYAC_PUL_PERCORSO_RAPP * 4 + 8];

    if (size < 0x40 || size > IYAC_PULIZIA_FILE_MAX_BYTES) return;
    if (_wcsicmp(path, p->proprioExe) == 0 || _wcsicmp(path, p->proprioDriver) == 0) return;
    pe = IyacPulPe(path);
    /* Impronta solo dove serve: PE con l'avviso, o PE col nome dei nostri file (le build vecchie senza avviso). */
    if (pe == 0 || (pe == 1 && _wcsnicmp(fd->cFileName, L"iyac", 4) != 0)) return;
    if (!IyacPulSha(path, sha)) return;
    nostro = (pe == 2);
    for (i = 0; i < p->nSha && !nostro; i++) nostro = memcmp(sha, p->sha[i], 32) == 0;
    if (!nostro) return;

    if (p->nCopie < IYAC_PULIZIA_COPIE_MAX && p->copie.len + 2048u < p->copie.cap && IyacPulPercorso(path, percorso, sizeof(percorso))) {
        IyacJsonItem(&p->copie);
        IyacJsonRaw(&p->copie, "{");
        IyacJsonKey(&p->copie, "percorso"); IyacJsonStr(&p->copie, percorso, sizeof(percorso));
        IyacJsonKey(&p->copie, "sha256"); IyacJsonHex(&p->copie, sha, 32);
        IyacJsonRaw(&p->copie, "}");
        p->nCopie++;
    } else {
        p->omesse++;
    }
    IyacPulCancella(p, path);
}

/* Visita di un disco con una pila esplicita: niente ricorsione, niente giunzioni né link simbolici. */
static void IyacPulDisco(IYAC_PUL *p, const WCHAR *radice)
{
    WCHAR **pila;
    unsigned nPila = 0, capPila = 4096;
    WCHAR cerca[IYAC_PUL_PERCORSO_MAX + 4], pieno[IYAC_PUL_PERCORSO_MAX];
    WIN32_FIND_DATAW fd;

    pila = (WCHAR **)HeapAlloc(GetProcessHeap(), 0, capPila * sizeof(WCHAR *));
    if (pila == NULL) return;
    pila[nPila] = (WCHAR *)HeapAlloc(GetProcessHeap(), 0, (wcslen(radice) + 1) * sizeof(WCHAR));
    if (pila[nPila] == NULL) { HeapFree(GetProcessHeap(), 0, pila); return; }
    wcscpy_s(pila[nPila], wcslen(radice) + 1, radice);
    nPila++;

    while (nPila > 0) {
        WCHAR *cartella = pila[--nPila];
        HANDLE h;
        size_t lc = wcslen(cartella);

        if (GetTickCount64() > p->scadenza) {
            p->tempoScaduto = TRUE;
            HeapFree(GetProcessHeap(), 0, cartella);
            continue;               /* si svuota la pila senza guardare altro */
        }
        if (swprintf_s(cerca, ARRAYSIZE(cerca), L"%s%s*", cartella, (lc > 0 && cartella[lc - 1] == L'\\') ? L"" : L"\\") < 0) {
            HeapFree(GetProcessHeap(), 0, cartella);
            continue;
        }
        h = FindFirstFileExW(cerca, FindExInfoBasic, &fd, FindExSearchNameMatch, NULL, FIND_FIRST_EX_LARGE_FETCH);
        if (h != INVALID_HANDLE_VALUE) {
            do {
                if (wcscmp(fd.cFileName, L".") == 0 || wcscmp(fd.cFileName, L"..") == 0) continue;
                if (fd.dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT) continue;
                if (swprintf_s(pieno, ARRAYSIZE(pieno), L"%s%s%s", cartella,
                               (lc > 0 && cartella[lc - 1] == L'\\') ? L"" : L"\\", fd.cFileName) < 0) continue;
                if (fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) {
                    size_t lp = wcslen(pieno) + 1;
                    if (nPila >= capPila) {
                        WCHAR **piu = (WCHAR **)HeapReAlloc(GetProcessHeap(), 0, pila, capPila * 2u * sizeof(WCHAR *));
                        if (piu == NULL) continue;
                        pila = piu;
                        capPila *= 2u;
                    }
                    pila[nPila] = (WCHAR *)HeapAlloc(GetProcessHeap(), 0, lp * sizeof(WCHAR));
                    if (pila[nPila] != NULL) { wcscpy_s(pila[nPila], lp, pieno); nPila++; }
                } else {
                    IyacPulFile(p, pieno, &fd);
                }
            } while (GetTickCount64() <= p->scadenza && FindNextFileW(h, &fd));
            if (GetTickCount64() > p->scadenza) p->tempoScaduto = TRUE;
            FindClose(h);
        }
        HeapFree(GetProcessHeap(), 0, cartella);
    }
    HeapFree(GetProcessHeap(), 0, pila);
}

static void IyacPulDischi(IYAC_PUL *p)
{
    WCHAR unita[256];
    DWORD n = GetLogicalDriveStringsW(ARRAYSIZE(unita) - 1, unita);
    WCHAR *u;

    if (n == 0 || n >= ARRAYSIZE(unita)) return;
    for (u = unita; *u != L'\0'; u += wcslen(u) + 1) {
        if (GetDriveTypeW(u) == DRIVE_FIXED) IyacPulDisco(p, u);
    }
}

/* Ferma e cancella un servizio (driver o il nostro). Il nostro resta «da cancellare» finché non si ferma. */
static void IyacPulServizio(const WCHAR *nome, BOOL ferma)
{
    SC_HANDLE scm = OpenSCManagerW(NULL, NULL, SC_MANAGER_CONNECT);
    SC_HANDLE svc;
    SERVICE_STATUS st;

    if (scm == NULL) return;
    svc = OpenServiceW(scm, nome, SERVICE_STOP | SERVICE_QUERY_STATUS | DELETE);
    if (svc != NULL) {
        if (ferma) ControlService(svc, SERVICE_CONTROL_STOP, &st);
        DeleteService(svc);
        CloseServiceHandle(svc);
    }
    CloseServiceHandle(scm);
}

/* I file installati: il driver, il servizio e la sua cartella (dati compresi). */
static void IyacPulInstallati(IYAC_PUL *p)
{
    WCHAR cartella[MAX_PATH], cerca[MAX_PATH + 16], pieno[MAX_PATH + MAX_PATH], dati[MAX_PATH + 8];
    WCHAR *taglio;
    WIN32_FIND_DATAW fd;
    HANDLE h;
    unsigned giro;

    IyacPulCancella(p, p->proprioDriver);
    wcscpy_s(cartella, ARRAYSIZE(cartella), p->proprioExe);
    taglio = wcsrchr(cartella, L'\\');
    if (taglio == NULL) return;
    *taglio = L'\0';
    if (swprintf_s(dati, ARRAYSIZE(dati), L"%s\\dati", cartella) < 0) return;
    /* Prima i file di dati, poi la cartella principale: una cartella si toglie solo vuota. */
    for (giro = 0; giro < 2; giro++) {
        const WCHAR *qui = giro == 0 ? dati : cartella;
        if (swprintf_s(cerca, ARRAYSIZE(cerca), L"%s\\*", qui) < 0) continue;
        h = FindFirstFileExW(cerca, FindExInfoBasic, &fd, FindExSearchNameMatch, NULL, 0);
        if (h != INVALID_HANDLE_VALUE) {
            do {
                if (fd.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) continue;
                if (swprintf_s(pieno, ARRAYSIZE(pieno), L"%s\\%s", qui, fd.cFileName) >= 0) IyacPulCancella(p, pieno);
            } while (FindNextFileW(h, &fd));
            FindClose(h);
        }
        if (!RemoveDirectoryW(qui) && GetLastError() != ERROR_FILE_NOT_FOUND && GetLastError() != ERROR_PATH_NOT_FOUND) {
            MoveFileExW(qui, NULL, MOVEFILE_DELAY_UNTIL_REBOOT);
        }
    }
}

static void IyacPulSezione(IYAC_JSON *out, IYAC_PUL *p)
{
    IyacJsonRaw(out, "{");
    IyacJsonKey(out, "copie_trovate");
    IyacJsonRaw(out, "[");
    if (p->copie.len > 0) IyacJsonRaw(out, p->copie.data);
    IyacJsonRaw(out, "]");
    IyacJsonKey(out, "copie_omesse"); IyacJsonUInt(out, p->omesse);
    IyacJsonKey(out, "file_rimossi"); IyacJsonUInt(out, p->fileRimossi);
    IyacJsonKey(out, "al_riavvio"); IyacJsonUInt(out, p->alRiavvio);
    IyacJsonKey(out, "riavvio_necessario"); IyacJsonBool(out, TRUE);
    IyacJsonKey(out, "tempo_scaduto"); IyacJsonBool(out, p->tempoScaduto);
    IyacJsonRaw(out, "}");
}

BOOL IyacPuliziaComando(IYAC_CONTESTO *c, const char *arg, size_t len, IYAC_JSON *out)
{
    IYAC_PUL *p;
    char nonce[IYAC_NONCE_HEX_CHARS + 1];
    IYAC_JSON report;
    BOOL firmato = FALSE;
    BYTE firma[64];
    char hex[129];
    UINT n;

    p = (IYAC_PUL *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(*p));
    if (p == NULL) return FALSE;
    if (!IyacPulLeggi(arg, len, nonce, p)) { HeapFree(GetProcessHeap(), 0, p); return FALSE; }
    n = GetSystemDirectoryW(p->proprioDriver, MAX_PATH);
    if (n == 0 || n >= MAX_PATH || wcscat_s(p->proprioDriver, ARRAYSIZE(p->proprioDriver), L"\\drivers\\iyac.sys") != 0) {
        p->proprioDriver[0] = L'\0';
    }
    n = GetModuleFileNameW(NULL, p->proprioExe, MAX_PATH);
    if (n == 0 || n >= MAX_PATH) p->proprioExe[0] = L'\0';
    /* Le impronte dei file di adesso contano come quelle mandate dal Desktop. */
    if (p->proprioDriver[0] != L'\0' && IyacPulSha(p->proprioDriver, p->sha[p->nSha])) p->nSha++;
    if (p->proprioExe[0] != L'\0' && IyacPulSha(p->proprioExe, p->sha[p->nSha])) p->nSha++;

    /* 1. Il rapporto si scrive prima di togliere i file: la variante si calcola sui file installati. */
    ZeroMemory(&report, sizeof(report));
    if (c->firma.ready && IyacJsonInit(&report, IYAC_REPORT_MAX_BYTES - IYAC_PUL_COPIE_CAP - 4096u)) {
        IyacRapportoCostruisci(&c->driver, &c->elenco, nonce, &report);
        firmato = report.len > 1 && report.data[report.len - 1] == '}';
    }

    /* 2. Via il driver: niente più avvio con Windows, scaricato, servizio cancellato. */
    IyacSmmFerma();
    IyacCampionatoreFerma();
    IyacAvvioImposta(FALSE);
    IyacDriverFerma(&c->driver);
    IyacPulServizio(IYAC_DRIVER_SERVICE_NAME, TRUE);

    /* 3. File installati, poi le copie sui dischi. */
    IyacPulInstallati(p);
    if (IyacJsonInit(&p->copie, IYAC_PUL_COPIE_CAP)) {
        p->scadenza = GetTickCount64() + IYAC_PULIZIA_TEMPO_MS;
        IyacPulDischi(p);
    }

    /* 4. Registro, chiave fissa vecchia, il nostro servizio (si cancella quando si ferma, subito dopo questa risposta). */
    IyacAvvioPulisciRegistro();
    IyacFirmaCancellaVecchia();
    IyacPulServizio(IYAC_SERVICE_NAME, FALSE);

    /* 5. Rapporto finale firmato con la chiave del torneo, poi la chiave muore. */
    if (firmato) {
        report.len--;                       /* via la graffa finale: si aggiunge la sezione */
        report.data[report.len] = '\0';
        IyacJsonKey(&report, "pulizia");
        IyacPulSezione(&report, p);
        IyacJsonRaw(&report, "}");
        firmato = !report.overflow && IyacFirmaFirma(&c->firma, (const BYTE *)report.data, report.len, firma);
    }
    if (firmato) {
        IyacJsonRaw(out, report.data);
        IyacJsonRaw(out, "\nFIRMA ");
        IyacHexEncode(firma, 64, hex);
        IyacJsonRaw(out, hex);
        IyacJsonRaw(out, "\nCHIAVE ");
        IyacHexEncode(c->firma.publicKey, 64, hex);
        IyacJsonRaw(out, hex);
        IyacJsonRaw(out, c->firma.tpm ? "\nFORNITORE tpm\n" : "\nFORNITORE software\n");
    } else {
        IyacJsonRaw(out, "{\"pulizia\":");
        IyacPulSezione(out, p);
        IyacJsonRaw(out, "}");
    }
    if (report.data != NULL) IyacJsonFree(&report);
    IyacJsonFree(&p->copie);
    SecureZeroMemory(p, sizeof(*p));
    HeapFree(GetProcessHeap(), 0, p);
    IyacFirmaChiudi(&c->firma);
    c->endRequested = TRUE;
    return TRUE;
}
