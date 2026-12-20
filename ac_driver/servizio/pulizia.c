/*
 * ac_driver/servizio/pulizia.c
 * ============================
 * Comando PULIZIA (D197): a fine torneo toglie tutto. Ferma e cancella driver e servizio (SCM), cancella i file, la chiave
 * HKLM\SOFTWARE\iYokai\AC e la chiave del torneo; cerca sui dischi fissi copie dei file dell'AC (per impronta delle build e per il
 * segno dell'avviso nel file PE), le cancella e le mette nel rapporto finale firmato (`copie_trovate`). Il servizio è SYSTEM: ogni file
 * si controlla e si cancella con UN SOLO handle aperto senza seguire reparse point e col percorso finale uguale a quello visitato
 * (niente corse con una giunzione messa dopo il controllo). Una copia in uso fuori dalle nostre cartelle va in `copie_non_tolte`
 * (la vede lo staff), mai al riavvio; MOVEFILE_DELAY_UNTIL_REBOOT solo per i file installati, in cartelle solo per amministratori.
 * La ricerca ha un tetto di tempo e non segue giunzioni né link.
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
    IYAC_JSON copie;           /* copie cancellate */
    unsigned nCopie;
    IYAC_JSON nonTolte;        /* copie in uso o non cancellabili: solo nel rapporto, mai programmate al riavvio */
    unsigned nNonTolte;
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

/* ---- un solo handle per file (niente corse tra il controllo e la cancellazione: il servizio è SYSTEM) ---- */

#ifndef FILE_DISPOSITION_FLAG_DELETE
#define FILE_DISPOSITION_FLAG_DELETE 0x00000001
#define FILE_DISPOSITION_FLAG_POSIX_SEMANTICS 0x00000002
#endif
#ifndef FILE_DISPOSITION_FLAG_IGNORE_READONLY_ATTRIBUTE
#define FILE_DISPOSITION_FLAG_IGNORE_READONLY_ATTRIBUTE 0x00000010
#endif
typedef struct _IYAC_PUL_DISPOSIZIONE_EX { ULONG Flags; } IYAC_PUL_DISPOSIZIONE_EX;
#define IYAC_PUL_FILE_DISPOSITION_INFO_EX ((FILE_INFO_BY_HANDLE_CLASS)21)   /* FileDispositionInfoEx (Windows 10 1607+) */

/* Il percorso finale dell'handle (senza \\?\) deve essere quello visitato: una cartella del percorso cambiata in giunzione o link
 * dopo la visita porta altrove e il file non si tocca. */
static BOOL IyacPulStessoPercorso(HANDLE h, const WCHAR *path)
{
    WCHAR finale[IYAC_PUL_PERCORSO_MAX + 8];
    const WCHAR *f = finale;
    DWORD n = GetFinalPathNameByHandleW(h, finale, ARRAYSIZE(finale), FILE_NAME_NORMALIZED | VOLUME_NAME_DOS);

    if (n == 0 || n >= ARRAYSIZE(finale)) return FALSE;
    if (wcsncmp(f, L"\\\\?\\UNC\\", 8) == 0) return FALSE;   /* mai condivisioni di rete */
    if (wcsncmp(f, L"\\\\?\\", 4) == 0) f += 4;
    if (wcsncmp(path, L"\\\\?\\", 4) == 0) path += 4;
    return _wcsicmp(f, path) == 0;
}

/* Apre il file per leggerlo e cancellarlo con lo stesso handle. `inUso`: un altro lo tiene aperto (si riapre solo per leggere). */
static HANDLE IyacPulApri(const WCHAR *path, BOOL soloLettura)
{
    FILE_ATTRIBUTE_TAG_INFO tag;
    HANDLE h = CreateFileW(path, soloLettura ? GENERIC_READ : (GENERIC_READ | DELETE),
                           soloLettura ? (FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE) : FILE_SHARE_READ, NULL, OPEN_EXISTING,
                           FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_SEQUENTIAL_SCAN, NULL);

    if (h == INVALID_HANDLE_VALUE) return INVALID_HANDLE_VALUE;
    if (!GetFileInformationByHandleEx(h, FileAttributeTagInfo, &tag, sizeof(tag)) ||
        (tag.FileAttributes & (FILE_ATTRIBUTE_REPARSE_POINT | FILE_ATTRIBUTE_DIRECTORY)) != 0 || !IyacPulStessoPercorso(h, path)) {
        CloseHandle(h);
        SetLastError(ERROR_ACCESS_DENIED);
        return INVALID_HANDLE_VALUE;
    }
    return h;
}

static BOOL IyacPulShaH(HANDLE h, BYTE out[32])
{
    BCRYPT_HASH_HANDLE hash = NULL;
    BYTE *buf;
    DWORD got = 0;
    BOOL ok = FALSE;
    LARGE_INTEGER zero;

    zero.QuadPart = 0;
    if (!SetFilePointerEx(h, zero, NULL, FILE_BEGIN)) return FALSE;
    buf = (BYTE *)HeapAlloc(GetProcessHeap(), 0, 1024u * 1024u);
    if (buf != NULL && BCRYPT_SUCCESS(BCryptCreateHash(BCRYPT_SHA256_ALG_HANDLE, &hash, NULL, 0, NULL, 0, 0))) {
        ok = TRUE;
        while (ReadFile(h, buf, 1024u * 1024u, &got, NULL) && got > 0) {
            if (!BCRYPT_SUCCESS(BCryptHashData(hash, buf, got, 0))) { ok = FALSE; break; }
        }
        ok = ok && BCRYPT_SUCCESS(BCryptFinishHash(hash, out, 32, 0));
        BCryptDestroyHash(hash);
    }
    if (buf != NULL) HeapFree(GetProcessHeap(), 0, buf);
    return ok;
}

static BOOL IyacPulSha(const WCHAR *path, BYTE out[32])
{
    HANDLE h = IyacPulApri(path, TRUE);
    BOOL ok;
    if (h == INVALID_HANDLE_VALUE) return FALSE;
    ok = IyacPulShaH(h, out);
    CloseHandle(h);
    return ok;
}

/* 0 = non è un PE, 1 = PE senza avviso, 2 = PE con la sezione dell'avviso. Si leggono solo i primi 4 KB, dall'handle. */
static int IyacPulPeH(HANDLE h)
{
    BYTE testa[IYAC_PUL_TESTA];
    DWORD got = 0, pe, tabella;
    WORD sezioni, opz, i;
    LARGE_INTEGER zero;

    zero.QuadPart = 0;
    if (!SetFilePointerEx(h, zero, NULL, FILE_BEGIN) || !ReadFile(h, testa, sizeof(testa), &got, NULL)) got = 0;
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

/* Cancella il file aperto dall'handle (non dal percorso): POSIX, il nome sparisce subito anche se altri lo leggono. */
static BOOL IyacPulCancellaH(HANDLE h)
{
    IYAC_PUL_DISPOSIZIONE_EX ex;
    FILE_DISPOSITION_INFO vecchia;

    ex.Flags = FILE_DISPOSITION_FLAG_DELETE | FILE_DISPOSITION_FLAG_POSIX_SEMANTICS | FILE_DISPOSITION_FLAG_IGNORE_READONLY_ATTRIBUTE;
    if (SetFileInformationByHandle(h, IYAC_PUL_FILE_DISPOSITION_INFO_EX, &ex, sizeof(ex))) return TRUE;
    vecchia.DeleteFile = TRUE;   /* Windows più vecchi: cancellazione alla chiusura dell'handle */
    return SetFileInformationByHandle(h, FileDispositionInfo, &vecchia, sizeof(vecchia));
}

/* Un file nostro installato (cartelle solo per amministratori): con l'handle, o al riavvio se è in uso (il servizio stesso). */
static void IyacPulCancellaNostro(IYAC_PUL *p, const WCHAR *path)
{
    HANDLE h = IyacPulApri(path, FALSE);
    if (h != INVALID_HANDLE_VALUE) {
        BOOL ok = IyacPulCancellaH(h);
        CloseHandle(h);
        if (ok) { p->fileRimossi++; return; }
    } else if (GetLastError() == ERROR_FILE_NOT_FOUND || GetLastError() == ERROR_PATH_NOT_FOUND) {
        return;
    }
    if (MoveFileExW(path, NULL, MOVEFILE_DELAY_UNTIL_REBOOT)) p->alRiavvio++;   /* solo qui: System32\drivers e Programmi */
}

static void IyacPulAggiungi(IYAC_JSON *j, unsigned *n, const WCHAR *path, const BYTE sha[32], unsigned *omesse)
{
    char percorso[IYAC_PUL_PERCORSO_RAPP * 4 + 8];
    if (*n < IYAC_PULIZIA_COPIE_MAX && j->len + 2048u < j->cap && IyacPulPercorso(path, percorso, sizeof(percorso))) {
        IyacJsonItem(j);
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "percorso"); IyacJsonStr(j, percorso, sizeof(percorso));
        IyacJsonKey(j, "sha256"); IyacJsonHex(j, sha, 32);
        IyacJsonRaw(j, "}");
        (*n)++;
    } else {
        (*omesse)++;
    }
}

/* Una copia trovata sul disco: tutto sullo stesso handle. In uso altrove: solo nel rapporto (copie_non_tolte), mai al riavvio. */
static void IyacPulFile(IYAC_PUL *p, const WCHAR *path, const WIN32_FIND_DATAW *fd)
{
    ULONGLONG size = ((ULONGLONG)fd->nFileSizeHigh << 32) | fd->nFileSizeLow;
    BYTE sha[32];
    BOOL nostro, inUso = FALSE;
    unsigned i;
    int pe;
    HANDLE h;
    LARGE_INTEGER dim;

    if (size < 0x40 || size > IYAC_PULIZIA_FILE_MAX_BYTES) return;
    if (_wcsicmp(path, p->proprioExe) == 0 || _wcsicmp(path, p->proprioDriver) == 0) return;
    h = IyacPulApri(path, FALSE);
    if (h == INVALID_HANDLE_VALUE && GetLastError() == ERROR_SHARING_VIOLATION) {
        inUso = TRUE;
        h = IyacPulApri(path, TRUE);
    }
    if (h == INVALID_HANDLE_VALUE || h == NULL) return;
    if (!GetFileSizeEx(h, &dim) || dim.QuadPart < 0x40 || (ULONGLONG)dim.QuadPart > IYAC_PULIZIA_FILE_MAX_BYTES) { CloseHandle(h); return; }
    pe = IyacPulPeH(h);
    /* Impronta solo dove serve: PE con l'avviso, o PE col nome dei nostri file (le build vecchie senza avviso). */
    if (pe == 0 || (pe == 1 && _wcsnicmp(fd->cFileName, L"iyac", 4) != 0) || !IyacPulShaH(h, sha)) { CloseHandle(h); return; }
    nostro = (pe == 2);
    for (i = 0; i < p->nSha && !nostro; i++) nostro = memcmp(sha, p->sha[i], 32) == 0;
    if (!nostro) { CloseHandle(h); return; }

    if (!inUso && IyacPulCancellaH(h)) {
        IyacPulAggiungi(&p->copie, &p->nCopie, path, sha, &p->omesse);
        p->fileRimossi++;
    } else {
        IyacPulAggiungi(&p->nonTolte, &p->nNonTolte, path, sha, &p->omesse);   /* lo staff lo vede; niente al riavvio */
    }
    CloseHandle(h);
}

/* Un elemento della pila delle cartelle da visitare: scritto per intero prima di entrare (anche per /analyze). */
typedef struct _IYAC_PUL_NODO {
    struct _IYAC_PUL_NODO *sotto;
    WCHAR *percorso;
} IYAC_PUL_NODO;

static BOOL IyacPulSpingi(IYAC_PUL_NODO **cima, const WCHAR *percorso)
{
    size_t l = wcslen(percorso) + 1;
    IYAC_PUL_NODO *nodo = (IYAC_PUL_NODO *)HeapAlloc(GetProcessHeap(), 0, sizeof(IYAC_PUL_NODO));

    if (nodo == NULL) return FALSE;
    nodo->percorso = (WCHAR *)HeapAlloc(GetProcessHeap(), 0, l * sizeof(WCHAR));
    if (nodo->percorso == NULL) { HeapFree(GetProcessHeap(), 0, nodo); return FALSE; }
    wcscpy_s(nodo->percorso, l, percorso);
    nodo->sotto = *cima;
    *cima = nodo;
    return TRUE;
}

/* Visita di un disco con una pila esplicita: niente ricorsione, niente giunzioni né link simbolici. */
static void IyacPulDisco(IYAC_PUL *p, const WCHAR *radice)
{
    IYAC_PUL_NODO *cima = NULL;
    WCHAR cerca[IYAC_PUL_PERCORSO_MAX + 4], pieno[IYAC_PUL_PERCORSO_MAX];
    WIN32_FIND_DATAW fd;

    if (!IyacPulSpingi(&cima, radice)) return;

    while (cima != NULL) {
        IYAC_PUL_NODO *nodo = cima;
        WCHAR *cartella = nodo->percorso;
        HANDLE h;
        size_t lc;

        /* C6001 qui è un falso allarme: IyacPulSpingi scrive il percorso con wcscpy_s prima di metterlo nella pila. */
#ifdef _MSC_VER
#pragma warning(suppress: 6001)
#endif
        lc = wcslen(cartella);
        cima = nodo->sotto;
        HeapFree(GetProcessHeap(), 0, nodo);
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
                    (void)IyacPulSpingi(&cima, pieno);      /* senza memoria la cartella si salta, come prima */
                } else {
                    IyacPulFile(p, pieno, &fd);
                }
            } while (GetTickCount64() <= p->scadenza && FindNextFileW(h, &fd));
            if (GetTickCount64() > p->scadenza) p->tempoScaduto = TRUE;
            FindClose(h);
        }
        HeapFree(GetProcessHeap(), 0, cartella);
    }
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

/* I file installati: il driver, il servizio e la sua cartella (dati compresi). Cartelle solo per amministratori (installa.ps1). */
static void IyacPulInstallati(IYAC_PUL *p)
{
    WCHAR cartella[MAX_PATH], cerca[MAX_PATH + 16], pieno[MAX_PATH + MAX_PATH], dati[MAX_PATH + 8];
    WCHAR *taglio;
    WIN32_FIND_DATAW fd;
    HANDLE h;
    unsigned giro;

    if (p->proprioDriver[0] != L'\0') IyacPulCancellaNostro(p, p->proprioDriver);
    wcscpy_s(cartella, ARRAYSIZE(cartella), p->proprioExe);
    taglio = wcsrchr(cartella, L'\\');
    if (taglio == NULL) return;
    *taglio = L'\0';
    if (swprintf_s(dati, ARRAYSIZE(dati), L"%s\\dati", cartella) < 0) return;
    /* Prima i file di dati, poi la cartella principale: una cartella si toglie solo vuota. */
    for (giro = 0; giro < 2; giro++) {
        const WCHAR *qui = giro == 0 ? dati : cartella;
        DWORD attributi = GetFileAttributesW(qui);
        if (attributi == INVALID_FILE_ATTRIBUTES || (attributi & FILE_ATTRIBUTE_REPARSE_POINT) != 0) continue;   /* mai attraverso una giunzione */
        if (swprintf_s(cerca, ARRAYSIZE(cerca), L"%s\\*", qui) < 0) continue;
        h = FindFirstFileExW(cerca, FindExInfoBasic, &fd, FindExSearchNameMatch, NULL, 0);
        if (h != INVALID_HANDLE_VALUE) {
            do {
                if (fd.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) continue;
                if (swprintf_s(pieno, ARRAYSIZE(pieno), L"%s\\%s", qui, fd.cFileName) >= 0) IyacPulCancellaNostro(p, pieno);
            } while (FindNextFileW(h, &fd));
            FindClose(h);
        }
        if (!RemoveDirectoryW(qui) && GetLastError() != ERROR_FILE_NOT_FOUND && GetLastError() != ERROR_PATH_NOT_FOUND) {
            MoveFileExW(qui, NULL, MOVEFILE_DELAY_UNTIL_REBOOT);   /* la nostra cartella in Programmi, vuota al riavvio */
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
    IyacJsonKey(out, "copie_non_tolte");
    IyacJsonRaw(out, "[");
    if (p->nonTolte.len > 0) IyacJsonRaw(out, p->nonTolte.data);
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
        IyacRapportoCostruisci(&c->driver, &c->elenco, nonce, &c->firma, &report);
        firmato = report.len > 1 && report.data[report.len - 1] == '}';
    }

    /* 2. Via il driver: niente più avvio con Windows, scaricato, servizio cancellato. */
    IyacSmmFerma();
    IyacInputFerma();
    IyacDmaFerma();       /* i fili che usano il driver si fermano prima di toccarlo */
    IyacCampionatoreFerma();
    IyacAvvioImposta(FALSE, NULL, 0, 0);
    IyacDriverFerma(&c->driver);
    IyacPulServizio(IYAC_DRIVER_SERVICE_NAME, TRUE);

    /* 3. File installati, poi le copie sui dischi. */
    IyacPulInstallati(p);
    if (IyacJsonInit(&p->copie, IYAC_PUL_COPIE_CAP / 2u) && IyacJsonInit(&p->nonTolte, IYAC_PUL_COPIE_CAP / 2u)) {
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
    IyacJsonFree(&p->nonTolte);
    SecureZeroMemory(p, sizeof(*p));
    HeapFree(GetProcessHeap(), 0, p);
    IyacFirmaChiudi(&c->firma);
    IyacTpmChiudi();
    c->endRequested = TRUE;
    return TRUE;
}
