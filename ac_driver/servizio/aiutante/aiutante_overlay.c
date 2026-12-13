/*
 * ac_driver/servizio/aiutante/aiutante_overlay.c
 * ==============================================
 * Aiutante dell'inventario degli overlay (D188). Il servizio sta nella sessione 0 e non vede il desktop dell'utente:
 * EnumWindows, GetDC e PrintWindow là restano vuoti. Perciò il servizio lancia questo piccolo programma nella sessione
 * dell'utente attivo (WTSQueryUserToken + CreateProcessAsUser, con i diritti dell'utente, non di SYSTEM). L'aiutante
 * guarda le finestre di altri processi sopra il gioco (affinità, trasparenza, copertura), prova una cattura con PrintWindow
 * delle finestre escluse e legge le voci «overlay» del settings.json DELL'UTENTE CHE LO ESEGUE, poi scrive su stdout una
 * struttura fissa (IYAC_AIU_RISULTATO): flag e conteggi, mai immagini, mai titoli di finestra, mai memoria di altri processi.
 * Uso: iyac_aiutante.exe --gioco <pid> [--cattura]  |  iyac_aiutante.exe --input <ms> (aiutante_input.c, AC6)
 * Funzioni coperte: SPEC D.18, D188 (COPERTURA_E_OVERLAY.md 2.2 punti 1, 3 e 4).
 */
#include <winsock2.h>
#include <windows.h>
#include <dwmapi.h>
#include <shlobj.h>
#include <wingdi.h>
#include <shellapi.h>
#include <stdio.h>
#include <string.h>
#include "../overlay_analisi.h"

#define IYAC_AIU_DATI_MAX_BYTES     (64u * 1024u)
#define IYAC_AIU_SOGLIA_COPERTURA   50u
#define IYAC_AIU_CATTURE_MAX        4u
#define IYAC_AIU_PIXEL_MAX          (4096ll * 2304ll)
#define IYAC_AIU_PW_RENDERFULLCONTENT 0x2u

static IYAC_AIU_RISULTATO g_ris;
static IYAC_OV_DATI g_dati;
static DWORD g_giocoPid;
static BOOL g_cattura;
static unsigned g_catturate;

/* Il file dei dati sta accanto all'aiutante: dati\overlay_noti.txt. */
static void IyacAiCaricaDati(void)
{
    WCHAR percorso[MAX_PATH];
    DWORD n = GetModuleFileNameW(NULL, percorso, MAX_PATH), letti = 0;
    WCHAR *barra;
    HANDLE f;
    char *testo;

    if (n == 0 || n >= MAX_PATH) return;
    barra = wcsrchr(percorso, L'\\');
    if (barra == NULL || (size_t)(barra - percorso) + 28 >= MAX_PATH) return;
    wcscpy_s(barra + 1, MAX_PATH - (size_t)(barra + 1 - percorso), L"dati\\overlay_noti.txt");
    f = CreateFileW(percorso, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (f == INVALID_HANDLE_VALUE) return;
    testo = (char *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, IYAC_AIU_DATI_MAX_BYTES + 1);
    if (testo != NULL && ReadFile(f, testo, IYAC_AIU_DATI_MAX_BYTES, &letti, NULL) && letti > 0) {
        IyacOverlayCarica(testo, letti, &g_dati);
    }
    if (testo != NULL) HeapFree(GetProcessHeap(), 0, testo);
    CloseHandle(f);
}

static BOOL IyacAiExe(DWORD pid, WCHAR *percorso, DWORD cap, char *nome, size_t nomeCap)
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

static BOOL IyacAiDiWindows(const WCHAR *percorso)
{
    WCHAR w[MAX_PATH];
    UINT n = GetSystemWindowsDirectoryW(w, MAX_PATH);
    return n != 0 && n < MAX_PATH && _wcsnicmp(percorso, w, n) == 0 && percorso[n] == L'\\';
}

typedef struct _IYAC_AI_CERCA { DWORD pid; RECT rect; long area; } IYAC_AI_CERCA;

static BOOL CALLBACK IyacAiTrovaGioco(HWND h, LPARAM lp)
{
    IYAC_AI_CERCA *c = (IYAC_AI_CERCA *)lp;
    DWORD pid = 0;
    RECT r;
    long area;
    GetWindowThreadProcessId(h, &pid);
    if (pid != c->pid || !IsWindowVisible(h) || !GetWindowRect(h, &r)) return TRUE;
    area = (r.right - r.left) * (r.bottom - r.top);
    if (area > c->area) { c->area = area; c->rect = r; }
    return TRUE;
}

/* Cattura di prova con PrintWindow: la finestra disegna nel NOSTRO bitmap. Si contano solo i pixel con colore su una
 * griglia; l'immagine si butta. */
static int IyacAiProvaCattura(HWND h)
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
    if (w < 8 || ht < 8 || (long long)w * ht > IYAC_AIU_PIXEL_MAX) return IYAC_OV_CATTURA_FALLITA;
    schermo = GetDC(NULL);
    if (schermo == NULL) return IYAC_OV_CATTURA_FALLITA;
    mem = CreateCompatibleDC(schermo);
    bmp = (mem != NULL) ? CreateCompatibleBitmap(schermo, w, ht) : NULL;
    if (bmp != NULL) {
        vecchio = (HBITMAP)SelectObject(mem, bmp);
        ok = PrintWindow(h, mem, IYAC_AIU_PW_RENDERFULLCONTENT);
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

typedef struct _IYAC_AI_GIRO { DWORD gioco; long rect[4]; } IYAC_AI_GIRO;

static BOOL CALLBACK IyacAiFinestra(HWND h, LPARAM lp)
{
    IYAC_AI_GIRO *g = (IYAC_AI_GIRO *)lp;
    DWORD pid = 0, affinita = 0, flags = 0, cloaked = 0;
    LONG_PTR ex;
    RECT r;
    long rr[4];
    unsigned copre;
    WCHAR percorso[MAX_PATH], classeW[IYAC_OV_CAMPO];
    char exe[IYAC_OV_CAMPO], classe[IYAC_OV_CAMPO];
    IYAC_AIU_FINESTRA *f;

    GetWindowThreadProcessId(h, &pid);
    if (pid == g->gioco || pid == GetCurrentProcessId() || !IsWindowVisible(h) || !GetWindowRect(h, &r)) return TRUE;
    if (SUCCEEDED(DwmGetWindowAttribute(h, DWMWA_CLOAKED, &cloaked, sizeof(cloaked))) && cloaked != 0) return TRUE;
    if (IsIconic(h)) return TRUE;
    if (!GetWindowDisplayAffinity(h, &affinita)) affinita = 0;
    ex = GetWindowLongPtrW(h, GWL_EXSTYLE);
    rr[0] = r.left; rr[1] = r.top; rr[2] = r.right; rr[3] = r.bottom;
    copre = IyacOverlayCopertura(rr, g->rect);
    if (copre > 100) copre = 100;

    if (affinita != 0) flags |= IYAC_OV_F_ESCLUSA_CATTURA;
    if (copre >= IYAC_AIU_SOGLIA_COPERTURA) flags |= IYAC_OV_F_COPRE_GIOCO;
    if ((ex & WS_EX_LAYERED) && (ex & WS_EX_TRANSPARENT)) flags |= IYAC_OV_F_TRASPARENTE;
    if (ex & WS_EX_TOPMOST) flags |= IYAC_OV_F_IN_PRIMO_PIANO;
    /* Si tiene solo ciò che interessa: esclusa dalla cattura, oppure trasparente e sul gioco. */
    if ((flags & IYAC_OV_F_ESCLUSA_CATTURA) == 0 && (flags & (IYAC_OV_F_TRASPARENTE | IYAC_OV_F_COPRE_GIOCO)) != (IYAC_OV_F_TRASPARENTE | IYAC_OV_F_COPRE_GIOCO)) {
        return TRUE;
    }
    if (g_ris.nFinestre >= IYAC_AIU_FINESTRE_MAX) { g_ris.scartate++; return TRUE; }

    percorso[0] = L'\0';
    if (!IyacAiExe(pid, percorso, MAX_PATH, exe, sizeof(exe))) strcpy_s(exe, sizeof(exe), "?");
    if (IyacOverlayProgrammaNoto(&g_dati, exe) >= 0 || (percorso[0] != L'\0' && IyacAiDiWindows(percorso))) flags |= IYAC_OV_F_PROGRAMMA_NOTO;
    classeW[0] = L'\0';
    GetClassNameW(h, classeW, IYAC_OV_CAMPO);
    if (WideCharToMultiByte(CP_UTF8, 0, classeW, -1, classe, sizeof(classe), NULL, NULL) <= 0) classe[0] = '\0';

    f = &g_ris.finestre[g_ris.nFinestre++];
    f->hwnd = (unsigned long long)(ULONG_PTR)h;
    f->pid = pid;
    f->flags = flags;
    f->affinita = affinita;
    f->copre = copre;
    f->cattura = -1;
    strcpy_s(f->exe, sizeof(f->exe), exe);
    strcpy_s(f->classe, sizeof(f->classe), classe);
    if (g_cattura && (flags & IYAC_OV_F_ESCLUSA_CATTURA) && g_catturate < IYAC_AIU_CATTURE_MAX) {
        g_catturate++;
        f->cattura = IyacAiProvaCattura(h);
    }
    return TRUE;
}

static void IyacAiInventario(void)
{
    IYAC_AI_GIRO g;
    IYAC_AI_CERCA c;

    ZeroMemory(&g, sizeof(g));
    g.gioco = g_giocoPid;
    if (g.gioco != 0) {
        ZeroMemory(&c, sizeof(c));
        c.pid = g.gioco;
        EnumWindows(IyacAiTrovaGioco, (LPARAM)&c);
        if (c.area > 0) {
            g.rect[0] = c.rect.left; g.rect[1] = c.rect.top; g.rect[2] = c.rect.right; g.rect[3] = c.rect.bottom;
            g_ris.giocoVisto = 1;
        }
    }
    if (g.rect[2] <= g.rect[0]) {              /* gioco non indicato o senza finestra: tutto lo schermo principale */
        g.rect[0] = 0; g.rect[1] = 0;
        g.rect[2] = GetSystemMetrics(SM_CXSCREEN);
        g.rect[3] = GetSystemMetrics(SM_CYSCREEN);
        g_ris.giocoVisto = 0;
    }
    EnumWindows(IyacAiFinestra, (LPARAM)&g);
}

/* Voci «overlay» del settings.json del solo utente che esegue l'aiutante (%APPDATA% del suo profilo). */
static void IyacAiImpostazioni(void)
{
    PWSTR roaming = NULL;
    char *buf;
    unsigned ip, v;

    g_ris.impProgramma = -1;
    if (FAILED(SHGetKnownFolderPath(&FOLDERID_RoamingAppData, 0, NULL, &roaming)) || roaming == NULL) return;
    buf = (char *)HeapAlloc(GetProcessHeap(), 0, IYAC_OV_FILE_IMPOSTAZIONI_MAX);
    if (buf != NULL) {
        for (ip = 0; ip < g_dati.nProgrammi && g_ris.imp.n == 0; ip++) {
            for (v = 0; v < g_dati.programmi[ip].nCartelle && g_ris.imp.n == 0; v++) {
                WCHAR cartellaW[IYAC_OV_CAMPO], percorso[MAX_PATH + 96];
                HANDLE f;
                DWORD letti = 0;
                if (MultiByteToWideChar(CP_UTF8, 0, g_dati.programmi[ip].cartelle[v], -1, cartellaW, IYAC_OV_CAMPO) <= 0) continue;
                if (swprintf_s(percorso, ARRAYSIZE(percorso), L"%s\\%s\\settings.json", roaming, cartellaW) < 0) continue;
                f = CreateFileW(percorso, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, OPEN_EXISTING,
                                FILE_ATTRIBUTE_NORMAL, NULL);
                if (f == INVALID_HANDLE_VALUE) continue;
                if (ReadFile(f, buf, IYAC_OV_FILE_IMPOSTAZIONI_MAX, &letti, NULL) && letti > 0) {
                    IyacOverlayImpostazioni(buf, letti, &g_ris.imp);
                    g_ris.impLetto = 1;
                    g_ris.impProgramma = (int)ip;
                }
                CloseHandle(f);
            }
        }
        HeapFree(GetProcessHeap(), 0, buf);
    }
    CoTaskMemFree(roaming);
}

int IyacAiInputMain(int argc, LPWSTR *argv);   /* aiutante_input.c */

int wmain(void)
{
    int argc = 0, i;
    LPWSTR *argv = CommandLineToArgvW(GetCommandLineW(), &argc);
    HANDLE out = GetStdHandle(STD_OUTPUT_HANDLE);
    DWORD scritti = 0;

    if (argv != NULL && argc >= 2 && wcscmp(argv[1], L"--input") == 0) return IyacAiInputMain(argc, argv);
    for (i = 1; argv != NULL && i < argc; i++) {
        if (wcscmp(argv[i], L"--gioco") == 0 && i + 1 < argc) g_giocoPid = (DWORD)_wtoi(argv[++i]);
        else if (wcscmp(argv[i], L"--cattura") == 0) g_cattura = TRUE;
    }
    ZeroMemory(&g_ris, sizeof(g_ris));
    g_ris.magic = IYAC_AIU_MAGIC;
    g_ris.dimensione = sizeof(g_ris);
    g_ris.impProgramma = -1;
    IyacAiCaricaDati();
    IyacAiInventario();
    IyacAiImpostazioni();
    if (out == NULL || out == INVALID_HANDLE_VALUE) return 2;
    return WriteFile(out, &g_ris, sizeof(g_ris), &scritti, NULL) && scritti == sizeof(g_ris) ? 0 : 3;
}
