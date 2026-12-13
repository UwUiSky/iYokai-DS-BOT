/*
 * ac_driver/servizio/aiutante/aiutante_input.c
 * ============================================
 * Modalità `--input <ms>` dell'aiutante (AC6 voce 2). Gira nella sessione dell'utente attivo perché la sessione 0 non
 * riceve l'input. Registra con Raw Input SOLO mouse e controller (mai la tastiera), ascolta per qualche secondo e calcola
 * per ogni dispositivo tempi tra i rapporti e statistiche del movimento (input_analisi.c). Dei mouse usa solo lo spostamento
 * relativo, mai i pulsanti; dei controller solo l'istante dei rapporti, mai il contenuto. Scrive una struttura fissa
 * (IYAC_AIN_RISULTATO) sull'uscita standard: nessuna sequenza di movimenti esce dal processo.
 * L'input iniettato da un programma (SendInput) arriva senza dispositivo: si conta a parte con id 0.
 * Funzioni coperte: SPEC D.18, AC6 voci 1-2.
 */
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include "../input_analisi.h"

#define IYAC_AIN_DURATA_MAX_MS 60000u

typedef struct _IYAC_AIN_DISP {
    HANDLE h;
    BOOL iniettato;
    IYAC_IN_MOVIMENTO m;
    IYAC_AIN_STAT s;
} IYAC_AIN_DISP;

static IYAC_AIN_DISP g_disp[IYAC_AIN_DISP_MAX];
static unsigned g_nDisp, g_scartati;
static LARGE_INTEGER g_freq, g_inizio;

static unsigned long long IyacAinOraUs(void)
{
    LARGE_INTEGER t;
    QueryPerformanceCounter(&t);
    return (unsigned long long)((t.QuadPart - g_inizio.QuadPart) * 1000000.0 / (double)g_freq.QuadPart);
}

/* VID e PID dal nome del dispositivo ("...VID_046D&PID_C08B..."); 0 se non ci sono (PS/2, desktop remoto). */
static unsigned IyacAinCampo(const WCHAR *nome, const WCHAR *tag)
{
    const WCHAR *p = wcsstr(nome, tag);
    unsigned v = 0, i;
    if (p == NULL) return 0;
    p += wcslen(tag);
    for (i = 0; i < 4; i++) {
        WCHAR c = p[i];
        v <<= 4;
        if (c >= L'0' && c <= L'9') v |= (unsigned)(c - L'0');
        else if (c >= L'A' && c <= L'F') v |= (unsigned)(c - L'A' + 10);
        else if (c >= L'a' && c <= L'f') v |= (unsigned)(c - L'a' + 10);
        else return 0;
    }
    return v;
}

static IYAC_AIN_DISP *IyacAinTrova(HANDLE h, unsigned tipo)
{
    unsigned i;
    WCHAR nome[512];
    UINT n = ARRAYSIZE(nome);
    IYAC_AIN_DISP *d;

    for (i = 0; i < g_nDisp; i++) if (g_disp[i].h == h && g_disp[i].s.tipo == tipo) return &g_disp[i];
    if (g_nDisp >= IYAC_AIN_DISP_MAX) {
        g_scartati++;
        return NULL;
    }
    d = &g_disp[g_nDisp++];
    ZeroMemory(d, sizeof(*d));
    d->h = h;
    d->s.tipo = tipo;
    IyacInMovimentoInizia(&d->m);
    if (h == NULL) {
        d->iniettato = TRUE;          /* nessun dispositivo: input mandato da un programma */
        return d;
    }
    nome[0] = 0;
    if (GetRawInputDeviceInfoW(h, RIDI_DEVICENAME, nome, &n) != (UINT)-1) {
        WCHAR *c;
        nome[ARRAYSIZE(nome) - 1] = 0;
        for (c = nome; *c; c++) if (*c >= L'a' && *c <= L'z') *c = (WCHAR)(*c - 32);
        d->s.vid = IyacAinCampo(nome, L"VID_");
        d->s.pid = IyacAinCampo(nome, L"PID_");
        d->s.id = IyacInFnv(IYAC_IN_FNV_BASE, nome, (unsigned)(wcslen(nome) * sizeof(WCHAR)));
        if (d->s.id == 0) d->s.id = 1;   /* 0 è riservato all'input iniettato */
    }
    return d;
}

static void IyacAinRapporto(HRAWINPUT hri)
{
    BYTE buf[1024];
    UINT n = sizeof(buf);
    RAWINPUT *ri = (RAWINPUT *)buf;
    unsigned long long ora = IyacAinOraUs();
    IYAC_AIN_DISP *d;

    if (GetRawInputData(hri, RID_INPUT, buf, &n, sizeof(RAWINPUTHEADER)) == (UINT)-1 || n < sizeof(RAWINPUTHEADER)) return;
    if (ri->header.dwType == RIM_TYPEMOUSE) {
        int dx = 0, dy = 0;
        d = IyacAinTrova(ri->header.hDevice, IYAC_AIN_T_MOUSE);
        if (d == NULL) return;
        if ((ri->data.mouse.usFlags & MOUSE_MOVE_ABSOLUTE) == 0) {   /* solo lo spostamento relativo; i pulsanti non si guardano */
            dx = (int)ri->data.mouse.lLastX;
            dy = (int)ri->data.mouse.lLastY;
        }
        IyacInMovimentoAggiungi(&d->m, ora, dx, dy);
    } else if (ri->header.dwType == RIM_TYPEHID) {
        DWORD k, quanti = ri->data.hid.dwCount;
        d = IyacAinTrova(ri->header.hDevice, IYAC_AIN_T_GAMEPAD);
        if (d == NULL) return;
        if (quanti > 64) quanti = 64;
        for (k = 0; k < quanti; k++) IyacInMovimentoAggiungi(&d->m, ora, 0, 0);   /* solo l'istante, mai il contenuto */
    }
}

static LRESULT CALLBACK IyacAinFinestra(HWND w, UINT msg, WPARAM wp, LPARAM lp)
{
    if (msg == WM_INPUT) {
        IyacAinRapporto((HRAWINPUT)lp);
    }
    return DefWindowProcW(w, msg, wp, lp);
}

int IyacAiInputMain(int argc, LPWSTR *argv)
{
    static IYAC_AIN_RISULTATO ris;
    WNDCLASSW wc;
    HWND w;
    RAWINPUTDEVICE rid[3];
    DWORD durata = 10000, scritti = 0;
    ULONGLONG fine;
    HANDLE out = GetStdHandle(STD_OUTPUT_HANDLE);
    unsigned i, k;

    if (argc >= 3) durata = (DWORD)_wtoi(argv[2]);
    if (durata == 0 || durata > IYAC_AIN_DURATA_MAX_MS) durata = 10000;
    QueryPerformanceFrequency(&g_freq);
    QueryPerformanceCounter(&g_inizio);

    ZeroMemory(&wc, sizeof(wc));
    wc.lpfnWndProc = IyacAinFinestra;
    wc.hInstance = GetModuleHandleW(NULL);
    wc.lpszClassName = L"iYokaiAcInput";
    if (!RegisterClassW(&wc)) return 4;
    w = CreateWindowExW(0, wc.lpszClassName, L"", 0, 0, 0, 0, 0, HWND_MESSAGE, NULL, wc.hInstance, NULL);
    if (w == NULL) return 4;
    /* Solo mouse (1/2), joystick (1/4) e gamepad (1/5). La tastiera (1/6) NON si registra. */
    for (i = 0; i < 3; i++) {
        rid[i].usUsagePage = 0x01;
        rid[i].dwFlags = RIDEV_INPUTSINK;
        rid[i].hwndTarget = w;
    }
    rid[0].usUsage = 0x02;
    rid[1].usUsage = 0x04;
    rid[2].usUsage = 0x05;
    if (!RegisterRawInputDevices(rid, 3, sizeof(RAWINPUTDEVICE))) return 5;

    fine = GetTickCount64() + durata;
    for (;;) {
        MSG msg;
        ULONGLONG ora = GetTickCount64();
        if (ora >= fine) break;
        MsgWaitForMultipleObjects(0, NULL, FALSE, (DWORD)(fine - ora), QS_ALLINPUT);
        while (PeekMessageW(&msg, NULL, 0, 0, PM_REMOVE)) DispatchMessageW(&msg);
    }
    for (i = 0; i < 3; i++) {
        rid[i].dwFlags = RIDEV_REMOVE;
        rid[i].hwndTarget = NULL;
    }
    RegisterRawInputDevices(rid, 3, sizeof(RAWINPUTDEVICE));
    DestroyWindow(w);

    ZeroMemory(&ris, sizeof(ris));
    ris.magic = IYAC_AIN_MAGIC;
    ris.dimensione = sizeof(ris);
    ris.durataMs = durata;
    ris.scartati = g_scartati;
    for (i = 0, k = 0; i < g_nDisp && k < IYAC_AIN_DISP_MAX; i++) {
        IyacInMovimentoChiudi(&g_disp[i].m);
        ris.d[k] = g_disp[i].s;
        IyacInStatDa(&g_disp[i].m, &ris.d[k]);
        k++;
    }
    ris.nDispositivi = k;
    SecureZeroMemory(g_disp, sizeof(g_disp));
    if (out == NULL || out == INVALID_HANDLE_VALUE) return 2;
    return WriteFile(out, &ris, sizeof(ris), &scritti, NULL) && scritti == sizeof(ris) ? 0 : 3;
}
