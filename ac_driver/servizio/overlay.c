/*
 * ac_driver/servizio/overlay.c
 * ============================
 * Overlay nascosti (D188), solo a torneo aperto: inventario delle finestre di altri processi sopra il gioco
 * (affinità di visualizzazione, trasparenza, copertura) e processi che tengono un handle sugli oggetti di
 * comunicazione degli overlay noti. L'elenco degli overlay sta in dati/overlay_noti.txt, non nel codice.
 * Si guardano finestre e handle, mai la memoria di altri processi; i titoli delle finestre non si leggono.
 * Aggiunte AC4 (punti 3 e 4): voci «overlay» del file settings.json di Discord (solo lettura, solo quelle voci) e una
 * cattura di prova (PrintWindow) delle finestre escluse dalla cattura: si contano pixel con colore, l'immagine non si tiene.
 * Funzioni coperte: SPEC D.18, D188 (COPERTURA_E_OVERLAY.md 2.2 punti 1-4).
 */
#include <winsock2.h>
#include <winternl.h>
#include <dwmapi.h>
#include <wtsapi32.h>
#include <wingdi.h>
#include "iyac_servizio.h"
#include "overlay_analisi.h"

#define IYAC_OV_FINESTRE_MAX     64u
#define IYAC_OV_TROVATI_MAX      64u
#define IYAC_OV_PROPRIETARI_MAX  8u
#define IYAC_OV_DATI_MAX_BYTES   (64u * 1024u)
#define IYAC_OV_HANDLE_OGNI_MS   30000u
#define IYAC_OV_TABELLA_MAX      (96u * 1024u * 1024u)
#define IYAC_OV_DIR_BUFFER       (256u * 1024u)
#define IYAC_OV_SOGLIA_COPERTURA 50u

#define IYAC_SYSTEM_EXTENDED_HANDLE_INFORMATION 64
#define IYAC_ST_INFO_LENGTH_MISMATCH 0xC0000004ul
#define IYAC_ST_BUFFER_TOO_SMALL     0xC0000023ul
#define IYAC_ST_MORE_ENTRIES         0x00000105ul
#define IYAC_ACC_SECTION_QUERY       0x0001ul
#define IYAC_ACC_SYNCHRONIZE         0x00100000ul
#define IYAC_ACC_DIRECTORY_QUERY     0x0001ul

typedef struct _IYAC_HANDLE_EX {
    PVOID Object;
    ULONG_PTR UniqueProcessId;
    ULONG_PTR HandleValue;
    ULONG GrantedAccess;
    USHORT CreatorBackTraceIndex;
    USHORT ObjectTypeIndex;
    ULONG HandleAttributes;
    ULONG Reserved;
} IYAC_HANDLE_EX;

typedef struct _IYAC_HANDLE_TABLE_EX {
    ULONG_PTR NumberOfHandles;
    ULONG_PTR Reserved;
    IYAC_HANDLE_EX Handles[1];
} IYAC_HANDLE_TABLE_EX;

typedef struct _IYAC_DIR_INFO {
    UNICODE_STRING Name;
    UNICODE_STRING TypeName;
} IYAC_DIR_INFO;

typedef LONG (NTAPI *IYAC_NT_QUERY_SYSINFO)(ULONG, PVOID, ULONG, PULONG);
typedef LONG (NTAPI *IYAC_NT_OPEN_DIR)(PHANDLE, ACCESS_MASK, POBJECT_ATTRIBUTES);
typedef LONG (NTAPI *IYAC_NT_QUERY_DIR)(HANDLE, PVOID, ULONG, BOOLEAN, BOOLEAN, PULONG, PULONG);
typedef LONG (NTAPI *IYAC_NT_OPEN_OBJ)(PHANDLE, ACCESS_MASK, POBJECT_ATTRIBUTES);

typedef struct _IYAC_OV_FINESTRA {
    ULONGLONG hwnd;
    DWORD pid;
    char exe[IYAC_OV_CAMPO];
    char classe[IYAC_OV_CAMPO];
    DWORD affinita, flags, giudizio, copre, viste;
    ULONGLONG primoMs, ultimoMs;
    int cattura;                 /* IYAC_OV_CATTURA_*, -1 se non provata */
    ULONGLONG catturaMs;         /* quando si è provato l'ultima volta */
} IYAC_OV_FINESTRA;

typedef struct _IYAC_OV_TROVATO {
    char overlay[IYAC_OV_CAMPO];
    char oggetto[IYAC_OV_CAMPO];
    IYAC_OV_TIPO tipo;
    BOOL apribile;
    DWORD nProprietari;
    DWORD pid[IYAC_OV_PROPRIETARI_MAX];
    char exe[IYAC_OV_PROPRIETARI_MAX][IYAC_OV_CAMPO];
    BOOL estraneo[IYAC_OV_PROPRIETARI_MAX];
} IYAC_OV_TROVATO;

static struct {
    CRITICAL_SECTION lock;
    BOOL pronto;
    DWORD giocoPid;
    BOOL datiLetti;
    BYTE datiSha[32];
    IYAC_OV_DATI dati;
    IYAC_OV_FINESTRA finestre[IYAC_OV_FINESTRE_MAX];
    DWORD nFinestre, finestreScartate, giri, giriFalliti;
    BOOL giocoVisto;
    IYAC_OV_TROVATO trovati[IYAC_OV_TROVATI_MAX];
    DWORD nTrovati, nonApribili, scansioni, scansioniFallite, pipePresenti;
    BOOL scansioneOk;
    ULONGLONG ultimaScansione;
    IYAC_OV_IMPOSTAZIONI cliente;
    int clienteProgramma;        /* indice del programma le cui impostazioni si sono lette, -1 se nessuno */
    BOOL clienteLetto;
    int clienteSpento;           /* IyacOverlaySpentoNelleImpostazioni */
    DWORD catturePerGiro;
} g_ov;

static void IyacOvInizializza(void)
{
    if (g_ov.pronto) return;
    InitializeCriticalSection(&g_ov.lock);
    g_ov.pronto = TRUE;
}

void IyacOverlayImpostaGioco(DWORD pid)
{
    IyacOvInizializza();
    EnterCriticalSection(&g_ov.lock);
    g_ov.giocoPid = pid;
    LeaveCriticalSection(&g_ov.lock);
}

void IyacOverlayLibera(void)
{
    if (!g_ov.pronto) return;
    DeleteCriticalSection(&g_ov.lock);
    ZeroMemory(&g_ov, sizeof(g_ov));
}

/* Il file dei dati sta accanto al servizio: dati\overlay_noti.txt. Si legge una volta, con tetto. */
static void IyacOvCaricaDati(void)
{
    WCHAR percorso[MAX_PATH];
    DWORD n = GetModuleFileNameW(NULL, percorso, MAX_PATH);
    WCHAR *barra;
    HANDLE f;
    char *testo;
    DWORD letti = 0;

    if (g_ov.datiLetti) return;
    if (n == 0 || n >= MAX_PATH) return;
    barra = wcsrchr(percorso, L'\\');
    if (barra == NULL || (size_t)(barra - percorso) + 28 >= MAX_PATH) return;
    wcscpy_s(barra + 1, MAX_PATH - (size_t)(barra + 1 - percorso), L"dati\\overlay_noti.txt");
    f = CreateFileW(percorso, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (f == INVALID_HANDLE_VALUE) return;
    testo = (char *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, IYAC_OV_DATI_MAX_BYTES + 1);
    if (testo != NULL && ReadFile(f, testo, IYAC_OV_DATI_MAX_BYTES, &letti, NULL) && letti > 0) {
        IyacOverlayCarica(testo, letti, &g_ov.dati);
        IyacSha256(testo, letti, g_ov.datiSha);
        g_ov.datiLetti = TRUE;
    }
    if (testo != NULL) HeapFree(GetProcessHeap(), 0, testo);
    CloseHandle(f);
}

/* ---------------------------------------------------------------- processo -> nome del file */

static BOOL IyacOvExe(DWORD pid, WCHAR *percorso, DWORD cap, char *nome, size_t nomeCap)
{
    HANDLE p = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, pid);   /* mai la memoria */
    DWORD len = cap;
    const WCHAR *base;
    BOOL ok = FALSE;

    nome[0] = '\0';
    if (p == NULL) return FALSE;
    if (QueryFullProcessImageNameW(p, 0, percorso, &len)) {
        base = wcsrchr(percorso, L'\\');
        base = (base != NULL) ? base + 1 : percorso;
        ok = WideCharToMultiByte(CP_UTF8, 0, base, -1, nome, (int)nomeCap, NULL, NULL) > 0;
    }
    CloseHandle(p);
    return ok;
}

static BOOL IyacOvDiWindows(const WCHAR *percorso)
{
    WCHAR w[MAX_PATH];
    UINT n = GetSystemWindowsDirectoryW(w, MAX_PATH);
    return n != 0 && n < MAX_PATH && _wcsnicmp(percorso, w, n) == 0 && percorso[n] == L'\\';
}

/* ---------------------------------------------------------------- finestre sopra il gioco */

typedef struct _IYAC_OV_CERCA { DWORD pid; RECT rect; long area; } IYAC_OV_CERCA;

static BOOL CALLBACK IyacOvTrovaGioco(HWND h, LPARAM lp)
{
    IYAC_OV_CERCA *c = (IYAC_OV_CERCA *)lp;
    DWORD pid = 0;
    RECT r;
    long area;
    GetWindowThreadProcessId(h, &pid);
    if (pid != c->pid || !IsWindowVisible(h) || !GetWindowRect(h, &r)) return TRUE;
    area = (r.right - r.left) * (r.bottom - r.top);
    if (area > c->area) { c->area = area; c->rect = r; }
    return TRUE;
}

/* ---------------------------------------------------------------- impostazioni di Discord (solo lettura) */

/* Legge, per ogni profilo utente, <Users>\\<utente>\\AppData\\Roaming\\<discord|discordptb|discordcanary>\\settings.json e tiene
 * le voci con «overlay» nella chiave. Si ferma al primo file che ne ha. Il nome dell'utente non va nel rapporto. */
static BOOL IyacOvLeggiFile(const WCHAR *percorso, char *buf, DWORD cap, DWORD *letti)
{
    HANDLE f = CreateFileW(percorso, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, OPEN_EXISTING,
                           FILE_ATTRIBUTE_NORMAL, NULL);
    BOOL ok;
    *letti = 0;
    if (f == INVALID_HANDLE_VALUE) return FALSE;
    ok = ReadFile(f, buf, cap, letti, NULL);
    CloseHandle(f);
    return ok;
}

static void IyacOvImpostazioniCliente(void)
{
    WCHAR drive[MAX_PATH], radice[MAX_PATH + 16], ricerca[MAX_PATH + 16], percorso[MAX_PATH + 96];
    WIN32_FIND_DATAW fd;
    HANDLE h;
    char *buf;
    DWORD letti;
    unsigned ip, v;
    WCHAR cartellaW[IYAC_OV_CAMPO];

    g_ov.clienteLetto = FALSE;
    g_ov.clienteSpento = -1;
    g_ov.clienteProgramma = -1;
    ZeroMemory(&g_ov.cliente, sizeof(g_ov.cliente));
    if (GetEnvironmentVariableW(L"SystemDrive", drive, ARRAYSIZE(drive)) == 0) return;
    if (swprintf_s(radice, ARRAYSIZE(radice), L"%s\\Users", drive) < 0 || swprintf_s(ricerca, ARRAYSIZE(ricerca), L"%s\\*", radice) < 0) return;
    buf = (char *)HeapAlloc(GetProcessHeap(), 0, IYAC_OV_FILE_IMPOSTAZIONI_MAX);
    if (buf == NULL) return;
    h = FindFirstFileW(ricerca, &fd);
    if (h != INVALID_HANDLE_VALUE) {
        do {
            if (!(fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) || (fd.dwFileAttributes & FILE_ATTRIBUTE_REPARSE_POINT)) continue;
            if (fd.cFileName[0] == L'.' || _wcsicmp(fd.cFileName, L"Public") == 0 || _wcsnicmp(fd.cFileName, L"Default", 7) == 0 ||
                _wcsicmp(fd.cFileName, L"All Users") == 0) continue;
            for (ip = 0; ip < g_ov.dati.nProgrammi; ip++) {
                for (v = 0; v < g_ov.dati.programmi[ip].nCartelle; v++) {
                    if (MultiByteToWideChar(CP_UTF8, 0, g_ov.dati.programmi[ip].cartelle[v], -1, cartellaW, IYAC_OV_CAMPO) <= 0) continue;
                    if (swprintf_s(percorso, ARRAYSIZE(percorso), L"%s\\%s\\AppData\\Roaming\\%s\\settings.json", radice, fd.cFileName, cartellaW) < 0) continue;
                    if (!IyacOvLeggiFile(percorso, buf, IYAC_OV_FILE_IMPOSTAZIONI_MAX, &letti) || letti == 0) continue;
                    IyacOverlayImpostazioni(buf, letti, &g_ov.cliente);
                    g_ov.clienteLetto = TRUE;
                    g_ov.clienteProgramma = (int)ip;
                    if (g_ov.cliente.n != 0) break;
                }
                if (g_ov.cliente.n != 0) break;
            }
            if (g_ov.cliente.n != 0) break;
        } while (FindNextFileW(h, &fd));
        FindClose(h);
    }
    HeapFree(GetProcessHeap(), 0, buf);
    g_ov.clienteSpento = IyacOverlaySpentoNelleImpostazioni(&g_ov.cliente);
}

#define IYAC_OV_CATTURA_RIPROVA_MS  60000ull
#define IYAC_OV_CATTURA_PER_GIRO    4u
#define IYAC_OV_CATTURA_PIXEL_MAX   (4096ll * 2304ll)
#define IYAC_OV_PW_RENDERFULLCONTENT 0x2u

/* Cattura di prova con PrintWindow: la finestra disegna nel NOSTRO bitmap (nessuna lettura della memoria altrui).
 * Si contano solo i pixel con colore su una griglia; l'immagine si butta. */
static int IyacOvProvaCattura(HWND h)
{
    RECT r;
    long w, ht, x, y;
    unsigned campioni = 0, nonNeri = 0;
    HDC schermo, mem = NULL;
    HBITMAP bmp = NULL, vecchio = NULL;
    BOOL ok = FALSE;

    if (IsHungAppWindow(h) || !GetWindowRect(h, &r)) return IYAC_OV_CATTURA_FALLITA;
    w = r.right - r.left;
    ht = r.bottom - r.top;
    if (w < 8 || ht < 8 || (long long)w * ht > IYAC_OV_CATTURA_PIXEL_MAX) return IYAC_OV_CATTURA_FALLITA;
    schermo = GetDC(NULL);
    if (schermo == NULL) return IYAC_OV_CATTURA_FALLITA;
    mem = CreateCompatibleDC(schermo);
    bmp = (mem != NULL) ? CreateCompatibleBitmap(schermo, w, ht) : NULL;
    if (bmp != NULL) {
        vecchio = (HBITMAP)SelectObject(mem, bmp);
        ok = PrintWindow(h, mem, IYAC_OV_PW_RENDERFULLCONTENT);
        if (ok) {
            for (y = 0; y < 16; y++) {
                for (x = 0; x < 24; x++) {
                    COLORREF c = GetPixel(mem, (long)(x * (w - 1) / 23), (long)(y * (ht - 1) / 15));
                    if (c == CLR_INVALID) continue;
                    campioni++;
                    if ((c & 0x00FFFFFFu) != 0) nonNeri++;
                }
            }
        }
        SelectObject(mem, vecchio);
        DeleteObject(bmp);
    }
    if (mem != NULL) DeleteDC(mem);
    ReleaseDC(NULL, schermo);
    return IyacOverlayCatturaEsito(ok, campioni, nonNeri);
}

typedef struct _IYAC_OV_GIRO { DWORD gioco; long rect[4]; ULONGLONG ora; } IYAC_OV_GIRO;

static BOOL CALLBACK IyacOvFinestra(HWND h, LPARAM lp)
{
    IYAC_OV_GIRO *g = (IYAC_OV_GIRO *)lp;
    DWORD pid = 0, affinita = 0, flags = 0, cloaked = 0;
    LONG_PTR ex;
    RECT r;
    long rr[4];
    unsigned copre;
    WCHAR percorso[MAX_PATH];
    char exe[IYAC_OV_CAMPO], classe[IYAC_OV_CAMPO];
    WCHAR classeW[IYAC_OV_CAMPO];
    DWORD i;
    BOOL diWindows = FALSE;

    GetWindowThreadProcessId(h, &pid);
    if (pid == g->gioco || pid == GetCurrentProcessId() || !IsWindowVisible(h) || !GetWindowRect(h, &r)) return TRUE;
    if (SUCCEEDED(DwmGetWindowAttribute(h, DWMWA_CLOAKED, &cloaked, sizeof(cloaked))) && cloaked != 0) return TRUE;
    if (IsIconic(h)) return TRUE;
    if (!GetWindowDisplayAffinity(h, &affinita)) affinita = 0;
    ex = GetWindowLongPtrW(h, GWL_EXSTYLE);
    rr[0] = r.left; rr[1] = r.top; rr[2] = r.right; rr[3] = r.bottom;
    copre = IyacOverlayCopertura(rr, g->rect);

    if (affinita != 0) flags |= IYAC_OV_F_ESCLUSA_CATTURA;
    if (copre >= IYAC_OV_SOGLIA_COPERTURA) flags |= IYAC_OV_F_COPRE_GIOCO;
    if ((ex & WS_EX_LAYERED) && (ex & WS_EX_TRANSPARENT)) flags |= IYAC_OV_F_TRASPARENTE;
    if (ex & WS_EX_TOPMOST) flags |= IYAC_OV_F_IN_PRIMO_PIANO;
    /* Si tiene solo ciò che interessa: esclusa dalla cattura, oppure trasparente e sul gioco. */
    if ((flags & IYAC_OV_F_ESCLUSA_CATTURA) == 0 && (flags & (IYAC_OV_F_TRASPARENTE | IYAC_OV_F_COPRE_GIOCO)) != (IYAC_OV_F_TRASPARENTE | IYAC_OV_F_COPRE_GIOCO)) {
        return TRUE;
    }

    percorso[0] = L'\0';
    if (!IyacOvExe(pid, percorso, MAX_PATH, exe, sizeof(exe))) strcpy_s(exe, sizeof(exe), "?");
    diWindows = percorso[0] != L'\0' && IyacOvDiWindows(percorso);
    if (IyacOverlayProgrammaNoto(&g_ov.dati, exe) >= 0 || diWindows) flags |= IYAC_OV_F_PROGRAMMA_NOTO;   /* vale solo per la regola «trasparente» */
    classeW[0] = L'\0';
    GetClassNameW(h, classeW, IYAC_OV_CAMPO);
    if (WideCharToMultiByte(CP_UTF8, 0, classeW, -1, classe, sizeof(classe), NULL, NULL) <= 0) classe[0] = '\0';

    for (i = 0; i < g_ov.nFinestre; i++) {
        if (g_ov.finestre[i].hwnd == (ULONGLONG)(ULONG_PTR)h && g_ov.finestre[i].pid == pid) break;
    }
    if (i == g_ov.nFinestre) {
        if (g_ov.nFinestre >= IYAC_OV_FINESTRE_MAX) { g_ov.finestreScartate++; return TRUE; }
        ZeroMemory(&g_ov.finestre[i], sizeof(g_ov.finestre[i]));
        g_ov.finestre[i].cattura = -1;
        g_ov.finestre[i].hwnd = (ULONGLONG)(ULONG_PTR)h;
        g_ov.finestre[i].pid = pid;
        g_ov.finestre[i].primoMs = g->ora;
        strcpy_s(g_ov.finestre[i].exe, sizeof(g_ov.finestre[i].exe), exe);
        strcpy_s(g_ov.finestre[i].classe, sizeof(g_ov.finestre[i].classe), classe);
        g_ov.nFinestre++;
    }
    g_ov.finestre[i].affinita |= affinita;
    g_ov.finestre[i].flags |= flags;
    if (copre > g_ov.finestre[i].copre) g_ov.finestre[i].copre = copre;
    g_ov.finestre[i].giudizio |= IyacOverlayGiudicaFinestra(flags);
    if ((flags & IYAC_OV_F_ESCLUSA_CATTURA) && g_ov.catturePerGiro < IYAC_OV_CATTURA_PER_GIRO &&
        (g_ov.finestre[i].catturaMs == 0 || g->ora - g_ov.finestre[i].catturaMs >= IYAC_OV_CATTURA_RIPROVA_MS)) {
        g_ov.catturePerGiro++;
        g_ov.finestre[i].cattura = IyacOvProvaCattura(h);
        g_ov.finestre[i].catturaMs = g->ora;
    }
    g_ov.finestre[i].viste++;
    g_ov.finestre[i].ultimoMs = g->ora;
    return TRUE;
}

static void IyacOvInventarioFinestre(void)
{
    IYAC_OV_GIRO g;
    IYAC_OV_CERCA c;

    ZeroMemory(&g, sizeof(g));
    g.gioco = g_ov.giocoPid;
    g.ora = GetTickCount64();
    if (g.gioco != 0) {
        ZeroMemory(&c, sizeof(c));
        c.pid = g.gioco;
        EnumWindows(IyacOvTrovaGioco, (LPARAM)&c);
        if (c.area > 0) {
            g.rect[0] = c.rect.left; g.rect[1] = c.rect.top; g.rect[2] = c.rect.right; g.rect[3] = c.rect.bottom;
            g_ov.giocoVisto = TRUE;
        }
    }
    if (g.rect[2] <= g.rect[0]) {              /* gioco non indicato o senza finestra: tutto lo schermo principale */
        g.rect[0] = 0; g.rect[1] = 0;
        g.rect[2] = GetSystemMetrics(SM_CXSCREEN);
        g.rect[3] = GetSystemMetrics(SM_CYSCREEN);
        g_ov.giocoVisto = FALSE;
    }
    g_ov.catturePerGiro = 0;
    EnumWindows(IyacOvFinestra, (LPARAM)&g);
    g_ov.giri++;
}

/* ---------------------------------------------------------------- handle sugli oggetti degli overlay */

static void IyacOvInitNome(UNICODE_STRING *u, const WCHAR *s)
{
    u->Buffer = (PWSTR)s;
    u->Length = (USHORT)(wcslen(s) * sizeof(WCHAR));
    u->MaximumLength = (USHORT)(u->Length + sizeof(WCHAR));
}

static BOOL IyacOvTabellaHandle(IYAC_NT_QUERY_SYSINFO q, IYAC_HANDLE_TABLE_EX **tab)
{
    ULONG len = 4u * 1024u * 1024u, richiesto = 0;
    int t;
    *tab = NULL;
    for (t = 0; t < 6; t++) {
        LONG st;
        IYAC_HANDLE_TABLE_EX *b = (IYAC_HANDLE_TABLE_EX *)HeapAlloc(GetProcessHeap(), 0, len);
        if (b == NULL) return FALSE;
        st = q(IYAC_SYSTEM_EXTENDED_HANDLE_INFORMATION, b, len, &richiesto);
        if (st >= 0) { *tab = b; return TRUE; }
        HeapFree(GetProcessHeap(), 0, b);
        if ((ULONG)st != IYAC_ST_INFO_LENGTH_MISMATCH) return FALSE;
        len = (richiesto > len ? richiesto : len) + 1024u * 1024u;
        if (len > IYAC_OV_TABELLA_MAX) return FALSE;
    }
    return FALSE;
}

/* Apre l'oggetto per nome con il minimo dei permessi (solo per riconoscerlo nella tabella degli handle). */
static BOOL IyacOvApri(IYAC_NT_OPEN_OBJ apri, const WCHAR *percorso, HANDLE *h)
{
    UNICODE_STRING nome;
    OBJECT_ATTRIBUTES oa;
    IyacOvInitNome(&nome, percorso);
    InitializeObjectAttributes(&oa, &nome, OBJ_CASE_INSENSITIVE, NULL, NULL);
    return apri(h, 0, &oa) >= 0;
}

static void IyacOvProprietari(const IYAC_HANDLE_TABLE_EX *tab, PVOID oggetto, IYAC_OV_TROVATO *t, int idxOverlay)
{
    ULONG_PTR i;
    DWORD mio = GetCurrentProcessId();
    for (i = 0; i < tab->NumberOfHandles; i++) {
        const IYAC_HANDLE_EX *e = &tab->Handles[i];
        DWORD pid = (DWORD)e->UniqueProcessId, k;
        WCHAR percorso[MAX_PATH];
        BOOL gia = FALSE;
        if (e->Object != oggetto || pid == mio || pid == 4 || pid == 0) continue;
        for (k = 0; k < t->nProprietari; k++) if (t->pid[k] == pid) gia = TRUE;
        if (gia || t->nProprietari >= IYAC_OV_PROPRIETARI_MAX) continue;
        k = t->nProprietari++;
        t->pid[k] = pid;
        percorso[0] = L'\0';
        if (!IyacOvExe(pid, percorso, MAX_PATH, t->exe[k], sizeof(t->exe[k]))) {
            strcpy_s(t->exe[k], sizeof(t->exe[k]), "?");       /* processo protetto: si dice, non è un'accusa */
            t->estraneo[k] = FALSE;
            continue;
        }
        t->estraneo[k] = !(pid == g_ov.giocoPid ||
                           (idxOverlay >= 0 && IyacOverlayProgrammaNoto(&g_ov.dati, t->exe[k]) == idxOverlay));
    }
}

static void IyacOvScansioneOggetti(void)
{
    HMODULE nt = GetModuleHandleW(L"ntdll.dll");
    IYAC_NT_QUERY_SYSINFO qsi;
    IYAC_NT_OPEN_DIR opd;
    IYAC_NT_QUERY_DIR qdir;
    IYAC_NT_OPEN_OBJ open_sez, open_ev, open_mu;
    IYAC_HANDLE_TABLE_EX *tab = NULL;
    BYTE *buf;
    HANDLE dir[2] = { NULL, NULL };
    WCHAR dirNome[2][64], base[2][96];
    DWORD sessione = WTSGetActiveConsoleSessionId(), d;

    g_ov.nTrovati = 0;
    g_ov.nonApribili = 0;
    g_ov.scansioneOk = FALSE;
    if (nt == NULL || g_ov.dati.nOggetti == 0) return;
    qsi = (IYAC_NT_QUERY_SYSINFO)(void *)GetProcAddress(nt, "NtQuerySystemInformation");
    opd = (IYAC_NT_OPEN_DIR)(void *)GetProcAddress(nt, "NtOpenDirectoryObject");
    qdir = (IYAC_NT_QUERY_DIR)(void *)GetProcAddress(nt, "NtQueryDirectoryObject");
    open_sez = (IYAC_NT_OPEN_OBJ)(void *)GetProcAddress(nt, "NtOpenSection");
    open_ev = (IYAC_NT_OPEN_OBJ)(void *)GetProcAddress(nt, "NtOpenEvent");
    open_mu = (IYAC_NT_OPEN_OBJ)(void *)GetProcAddress(nt, "NtOpenMutant");
    if (!qsi || !opd || !qdir || !open_sez || !open_ev || !open_mu || sessione == 0xFFFFFFFFul) { g_ov.scansioniFallite++; return; }

    if (!IyacOvTabellaHandle(qsi, &tab)) { g_ov.scansioniFallite++; return; }
    buf = (BYTE *)HeapAlloc(GetProcessHeap(), 0, IYAC_OV_DIR_BUFFER);
    if (buf == NULL) { HeapFree(GetProcessHeap(), 0, tab); g_ov.scansioniFallite++; return; }

    wcscpy_s(dirNome[0], 64, L"\\BaseNamedObjects");
    swprintf_s(dirNome[1], 64, L"\\Sessions\\%lu\\BaseNamedObjects", sessione);
    for (d = 0; d < 2; d++) {
        UNICODE_STRING un;
        OBJECT_ATTRIBUTES oa;
        ULONG contesto = 0, ritorno = 0;
        BOOLEAN riparti = TRUE;
        swprintf_s(base[d], 96, L"%ls\\", dirNome[d]);
        IyacOvInitNome(&un, dirNome[d]);
        InitializeObjectAttributes(&oa, &un, OBJ_CASE_INSENSITIVE, NULL, NULL);
        if (opd(&dir[d], IYAC_ACC_DIRECTORY_QUERY, &oa) < 0) { dir[d] = NULL; continue; }
        for (;;) {
            LONG st = qdir(dir[d], buf, IYAC_OV_DIR_BUFFER, FALSE, riparti, &contesto, &ritorno);
            IYAC_DIR_INFO *e = (IYAC_DIR_INFO *)buf;
            riparti = FALSE;
            if (st < 0) break;
            for (; e->Name.Buffer != NULL && g_ov.nTrovati < IYAC_OV_TROVATI_MAX; e++) {
                char nomeUtf8[IYAC_OV_CAMPO], tipoUtf8[16];
                WCHAR nomeW[IYAC_OV_CAMPO], pieno[256];
                USHORT l = e->Name.Length / sizeof(WCHAR);
                IYAC_OV_TIPO tipo = 0;
                unsigned k;
                if (l == 0 || l >= IYAC_OV_CAMPO || e->TypeName.Length / sizeof(WCHAR) >= 16) continue;
                CopyMemory(nomeW, e->Name.Buffer, l * sizeof(WCHAR)); nomeW[l] = L'\0';
                if (WideCharToMultiByte(CP_UTF8, 0, nomeW, -1, nomeUtf8, sizeof(nomeUtf8), NULL, NULL) <= 0) continue;
                { WCHAR tw[16]; USHORT tl = e->TypeName.Length / sizeof(WCHAR);
                  CopyMemory(tw, e->TypeName.Buffer, tl * sizeof(WCHAR)); tw[tl] = L'\0';
                  if (WideCharToMultiByte(CP_UTF8, 0, tw, -1, tipoUtf8, sizeof(tipoUtf8), NULL, NULL) <= 0) continue; }
                tipo = strcmp(tipoUtf8, "Section") == 0 ? IYAC_OV_SEZIONE : strcmp(tipoUtf8, "Event") == 0 ? IYAC_OV_EVENTO
                     : strcmp(tipoUtf8, "Mutant") == 0 ? IYAC_OV_MUTEX : 0;
                if (tipo == 0) continue;
                for (k = 0; k < g_ov.dati.nOggetti; k++) {
                    const IYAC_OV_OGGETTO *o = &g_ov.dati.oggetti[k];
                    HANDLE h = NULL;
                    IYAC_OV_TROVATO *t;
                    ULONG_PTR j;
                    BOOL aperto;
                    if (o->tipo != tipo || !IyacOverlayCorrisponde(o->modello, nomeUtf8)) continue;
                    t = &g_ov.trovati[g_ov.nTrovati];
                    ZeroMemory(t, sizeof(*t));
                    strcpy_s(t->overlay, sizeof(t->overlay), o->nome);
                    strcpy_s(t->oggetto, sizeof(t->oggetto), nomeUtf8);
                    t->tipo = tipo;
                    swprintf_s(pieno, 256, L"%ls%ls", base[d], nomeW);
                    aperto = IyacOvApri(tipo == IYAC_OV_SEZIONE ? open_sez : tipo == IYAC_OV_EVENTO ? open_ev : open_mu, pieno, &h);
                    if (aperto) {
                        /* Il nostro handle porta l'indirizzo dell'oggetto: lo stesso dei processi che lo tengono. */
                        for (j = 0; j < tab->NumberOfHandles; j++) {
                            if (tab->Handles[j].UniqueProcessId == GetCurrentProcessId() && tab->Handles[j].HandleValue == (ULONG_PTR)h) {
                                t->apribile = TRUE;
                                IyacOvProprietari(tab, tab->Handles[j].Object, t, IyacOverlayCercaNome(&g_ov.dati, o->nome));
                                break;
                            }
                        }
                        CloseHandle(h);
                    } else {
                        g_ov.nonApribili++;
                    }
                    g_ov.nTrovati++;
                    break;
                }
            }
            if (st != (LONG)IYAC_ST_MORE_ENTRIES) break;
        }
        CloseHandle(dir[d]);
    }
    HeapFree(GetProcessHeap(), 0, buf);
    HeapFree(GetProcessHeap(), 0, tab);
    g_ov.scansioni++;
    g_ov.scansioneOk = TRUE;
}

/* Pipe degli overlay: si vede solo se esistono, non chi le tiene. */
static void IyacOvPipe(void)
{
    WIN32_FIND_DATAW fd;
    HANDLE h = FindFirstFileW(L"\\\\.\\pipe\\*", &fd);
    DWORD n = 0;
    if (h == INVALID_HANDLE_VALUE) return;
    do {
        char nome[IYAC_OV_CAMPO];
        unsigned k;
        if (WideCharToMultiByte(CP_UTF8, 0, fd.cFileName, -1, nome, sizeof(nome), NULL, NULL) <= 0) continue;
        for (k = 0; k < g_ov.dati.nOggetti; k++) {
            if (g_ov.dati.oggetti[k].tipo == IYAC_OV_PIPE && IyacOverlayCorrisponde(g_ov.dati.oggetti[k].modello, nome)) { n++; break; }
        }
    } while (FindNextFileW(h, &fd));
    FindClose(h);
    g_ov.pipePresenti = n;
}

/* Un giro del campionatore: finestre ogni volta, handle ogni 30 secondi. Solo a torneo aperto. */
void IyacOverlayCampiona(void)
{
    ULONGLONG ora;
    if (!IyacAvvioTorneoAperto()) return;
    IyacOvInizializza();
    EnterCriticalSection(&g_ov.lock);
    IyacOvCaricaDati();
    IyacOvInventarioFinestre();
    ora = GetTickCount64();
    if (g_ov.ultimaScansione == 0 || ora - g_ov.ultimaScansione >= IYAC_OV_HANDLE_OGNI_MS) {
        g_ov.ultimaScansione = ora;
        IyacOvScansioneOggetti();
        IyacOvPipe();
        IyacOvImpostazioniCliente();
    }
    LeaveCriticalSection(&g_ov.lock);
}

/* ---------------------------------------------------------------- rapporto */

static void IyacOvSegnale(const char **s, int *n, int max, const char *nome)
{
    int i;
    for (i = 0; i < *n; i++) if (strcmp(s[i], nome) == 0) return;
    if (*n < max) s[(*n)++] = nome;
}

void IyacOverlayScrivi(IYAC_JSON *j, const char **segnali, int *n, int max)
{
    DWORD i, k;
    unsigned bit;

    if (!IyacAvvioTorneoAperto()) {
        IyacJsonKey(j, "overlay");
        IyacJsonRaw(j, "{\"letto\":false,\"fuori_torneo\":true}");
        return;
    }
    IyacOvInizializza();
    EnterCriticalSection(&g_ov.lock);
    IyacJsonKey(j, "overlay");
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "letto"); IyacJsonBool(j, g_ov.giri > 0);
    IyacJsonKey(j, "dati_letti"); IyacJsonBool(j, g_ov.datiLetti);
    IyacJsonKey(j, "dati_sha256"); if (g_ov.datiLetti) IyacJsonHex(j, g_ov.datiSha, 32); else IyacJsonNull(j);
    IyacJsonKey(j, "righe_scartate"); IyacJsonUInt(j, g_ov.dati.righeScartate);
    IyacJsonKey(j, "gioco_pid"); IyacJsonUInt(j, g_ov.giocoPid);
    IyacJsonKey(j, "gioco_con_finestra"); IyacJsonBool(j, g_ov.giocoVisto);
    IyacJsonKey(j, "giri"); IyacJsonUInt(j, g_ov.giri);
    IyacJsonKey(j, "scansioni"); IyacJsonUInt(j, g_ov.scansioni);
    IyacJsonKey(j, "scansioni_fallite"); IyacJsonUInt(j, g_ov.scansioniFallite);
    IyacJsonKey(j, "oggetti_non_apribili"); IyacJsonUInt(j, g_ov.nonApribili);
    IyacJsonKey(j, "pipe_presenti"); IyacJsonUInt(j, g_ov.pipePresenti);
    IyacJsonKey(j, "finestre_scartate"); IyacJsonUInt(j, g_ov.finestreScartate);
    IyacJsonKey(j, "cliente");
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "letto"); IyacJsonBool(j, g_ov.clienteLetto);
    IyacJsonKey(j, "overlay_spento"); if (g_ov.clienteSpento >= 0) IyacJsonBool(j, g_ov.clienteSpento == 1); else IyacJsonNull(j);
    IyacJsonKey(j, "voci");
    IyacJsonRaw(j, "[");
    for (i = 0; i < g_ov.cliente.n; i++) {
        IyacJsonItem(j);
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "chiave"); IyacJsonStr(j, g_ov.cliente.voci[i].chiave, IYAC_OV_IMPOSTAZIONE_TESTO);
        IyacJsonKey(j, "valore"); IyacJsonStr(j, g_ov.cliente.voci[i].valore, IYAC_OV_IMPOSTAZIONE_TESTO);
        IyacJsonRaw(j, "}");
    }
    IyacJsonRaw(j, "]");
    IyacJsonRaw(j, "}");

    IyacJsonKey(j, "finestre");
    IyacJsonRaw(j, "[");
    for (i = 0; i < g_ov.nFinestre; i++) {
        const IYAC_OV_FINESTRA *f = &g_ov.finestre[i];
        IyacJsonItem(j);
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "pid"); IyacJsonUInt(j, f->pid);
        IyacJsonKey(j, "exe"); IyacJsonStr(j, f->exe, IYAC_OV_CAMPO);
        IyacJsonKey(j, "classe"); IyacJsonStr(j, f->classe, IYAC_OV_CAMPO);
        IyacJsonKey(j, "affinita"); IyacJsonUInt(j, f->affinita);
        IyacJsonKey(j, "copertura_percento"); IyacJsonUInt(j, f->copre);
        IyacJsonKey(j, "esclusa_dalla_cattura"); IyacJsonBool(j, (f->flags & IYAC_OV_F_ESCLUSA_CATTURA) != 0);
        IyacJsonKey(j, "trasparente"); IyacJsonBool(j, (f->flags & IYAC_OV_F_TRASPARENTE) != 0);
        IyacJsonKey(j, "in_primo_piano"); IyacJsonBool(j, (f->flags & IYAC_OV_F_IN_PRIMO_PIANO) != 0);
        IyacJsonKey(j, "programma_noto"); IyacJsonBool(j, (f->flags & IYAC_OV_F_PROGRAMMA_NOTO) != 0);
        IyacJsonKey(j, "cattura"); if (f->cattura >= 0) IyacJsonUInt(j, (DWORD)f->cattura); else IyacJsonNull(j);
        IyacJsonKey(j, "viste"); IyacJsonUInt(j, f->viste);
        IyacJsonKey(j, "primo_ms"); IyacJsonUInt(j, f->primoMs);
        IyacJsonKey(j, "ultimo_ms"); IyacJsonUInt(j, f->ultimoMs);
        IyacJsonRaw(j, "}");
        for (bit = 1; bit <= IYAC_OV_S_SOPRA_NON_NOTA; bit <<= 1) {
            if (f->giudizio & bit) IyacOvSegnale(segnali, n, max, IyacOverlayNomeSegnale(bit));
        }
        if ((f->giudizio & IYAC_OV_S_ESCLUSA_SUL_GIOCO) && f->cattura == IYAC_OV_CATTURA_NERA) {
            IyacOvSegnale(segnali, n, max, "overlay_escluso_non_catturabile");   /* la prova è l'esclusione stessa */
        }
        if (f->giudizio != 0 && g_ov.clienteSpento == 1 && g_ov.clienteProgramma >= 0 && IyacOverlayProgrammaNoto(&g_ov.dati, f->exe) == g_ov.clienteProgramma) {
            IyacOvSegnale(segnali, n, max, "overlay_cliente_spento_ma_finestra_sul_gioco");
        }
    }
    IyacJsonRaw(j, "]");

    IyacJsonKey(j, "oggetti");
    IyacJsonRaw(j, "[");
    for (i = 0; i < g_ov.nTrovati; i++) {
        const IYAC_OV_TROVATO *t = &g_ov.trovati[i];
        IyacJsonItem(j);
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "overlay"); IyacJsonStr(j, t->overlay, IYAC_OV_CAMPO);
        IyacJsonKey(j, "oggetto"); IyacJsonStr(j, t->oggetto, IYAC_OV_CAMPO);
        IyacJsonKey(j, "tipo"); IyacJsonUInt(j, t->tipo);
        IyacJsonKey(j, "apribile"); IyacJsonBool(j, t->apribile);
        IyacJsonKey(j, "proprietari");
        IyacJsonRaw(j, "[");
        for (k = 0; k < t->nProprietari; k++) {
            IyacJsonItem(j);
            IyacJsonRaw(j, "{");
            IyacJsonKey(j, "pid"); IyacJsonUInt(j, t->pid[k]);
            IyacJsonKey(j, "exe"); IyacJsonStr(j, t->exe[k], IYAC_OV_CAMPO);
            IyacJsonKey(j, "estraneo"); IyacJsonBool(j, t->estraneo[k]);
            IyacJsonRaw(j, "}");
            if (t->estraneo[k]) IyacOvSegnale(segnali, n, max, "overlay_toccato_da_estraneo");
        }
        IyacJsonRaw(j, "]");
        IyacJsonRaw(j, "}");
    }
    IyacJsonRaw(j, "]");
    IyacJsonRaw(j, "}");
    if (g_ov.giri == 0) IyacOvSegnale(segnali, n, max, "overlay_non_letto");
    if (!g_ov.datiLetti) IyacOvSegnale(segnali, n, max, "overlay_dati_assenti");
    if (g_ov.scansioniFallite != 0 && g_ov.scansioni == 0) IyacOvSegnale(segnali, n, max, "overlay_handle_non_letti");
    if (g_ov.giocoPid == 0) IyacOvSegnale(segnali, n, max, "gioco_non_indicato");
    LeaveCriticalSection(&g_ov.lock);
}
