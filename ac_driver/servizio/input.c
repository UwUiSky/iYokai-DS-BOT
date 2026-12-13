/*
 * ac_driver/servizio/input.c
 * ==========================
 * Dispositivi USB e HID che possono fingere mouse, tastiera o controller (AC6): elenco con SetupAPI, descrittori USB letti
 * dall'hub (richieste GET_DESCRIPTOR standard, sola lettura) e capacità HID; confronto con le righe `inp`/`inc` dell'elenco
 * firmato. A torneo aperto un filo lancia l'aiutante nella sessione dell'utente (`--input`): Raw Input su mouse e controller
 * per pochi secondi, solo tempi e statistiche del movimento. Mai i tasti, mai la tastiera, mai testo.
 * Il numero di serie esce solo come SHA-256 (con VID e PID) per il confronto dei cloni sul server.
 * Funzioni coperte: SPEC D.18, AC6 voci 1-2.
 */
#include "iyac_servizio.h"
#include <setupapi.h>
#include <cfgmgr32.h>
#include <initguid.h>
#include <usbiodef.h>
#include <usbioctl.h>
#include <hidsdi.h>
#include <hidpi.h>
#include <wtsapi32.h>
#include "input_analisi.h"

#define IYAC_IN_DISP_MAX       32u        /* dispositivi USB tenuti (unione dei giri) */
#define IYAC_IN_ATTIVI_MAX     16u        /* dispositivi visti dall'aiutante */
#define IYAC_IN_ID_CHARS       200u
#define IYAC_IN_STRINGA_CHARS  127u
#define IYAC_IN_GIRO_MS        60000u     /* un giro al minuto */
#define IYAC_IN_RACCOLTA_MS    10000u     /* l'aiutante ascolta 10 secondi */
#define IYAC_IN_ATTESA_MS      (IYAC_IN_RACCOLTA_MS + 5000u)
#define IYAC_IN_INIETTATO_MIN  50u        /* movimenti senza dispositivo (programma che usa SendInput) */
#define IYAC_IN_ATTIVO_MIN     200u       /* rapporti in un giro perché un dispositivo conti come «attivo» */
#define IYAC_IN_AIU_SENZA_UTENTE 1u
#define IYAC_IN_AIU_FILE_ASSENTE 2u
#define IYAC_IN_AIU_LANCIO       3u
#define IYAC_IN_AIU_TEMPO        4u
#define IYAC_IN_AIU_FORMA        5u

typedef struct _IYAC_IN_VOCE {
    IYAC_IN_DISPOSITIVO d;
    unsigned idIstanza;           /* FNV-1a dell'ID d'istanza USB in maiuscolo */
    unsigned impronteStringhe;    /* FNV-1a di produttore e prodotto */
    BOOL seriale;
    BYTE serialeSha[32];          /* SHA-256 di "VVVV:PPPP:" + seriale (UTF-16) */
    unsigned serialeFormato;
    ULONG volte;                  /* in quanti giri è stato visto */
} IYAC_IN_VOCE;

typedef struct _IYAC_IN_ATTIVO {
    IYAC_AIN_STAT s;              /* somme dei giri */
    ULONGLONG sommaMedia;         /* media pesata sugli intervalli */
    ULONG giri;
} IYAC_IN_ATTIVO;

typedef struct _IYAC_IN_STATO {
    CRITICAL_SECTION lock;
    BOOL lockPronto;
    HANDLE thread, ferma;
    BOOL letto;
    ULONG giri, giriFalliti, elenchiFalliti;
    DWORD aiutanteErrore;
    ULONG nVoci;
    IYAC_IN_VOCE voci[IYAC_IN_DISP_MAX];
    ULONG nAttivi;
    IYAC_IN_ATTIVO attivi[IYAC_IN_ATTIVI_MAX];
    ULONG mouseAttiviMax, controllerAttiviMax, giriMouseEController;
} IYAC_IN_STATO;

static IYAC_IN_STATO g_in;

static unsigned IyacInFnvMaiuscolo(const WCHAR *s)
{
    unsigned h = IYAC_IN_FNV_BASE;
    for (; s != NULL && *s; s++) {
        WCHAR c = (*s >= L'a' && *s <= L'z') ? (WCHAR)(*s - 32) : *s;
        h = IyacInFnv(h, &c, sizeof(c));
    }
    return h;
}

/* ---------------------------------------------------------------- descrittori dall'hub */

/* Una richiesta GET_DESCRIPTOR standard al dispositivo sulla porta `porta` dell'hub. Restituisce i byte letti (0 se fallisce). */
static DWORD IyacInDescrittore(HANDLE hub, ULONG porta, USHORT valore, USHORT indice, BYTE *uscita, DWORD massimo)
{
    BYTE buffer[sizeof(USB_DESCRIPTOR_REQUEST) + IYAC_IN_CONFIG_MAX];
    USB_DESCRIPTOR_REQUEST *r = (USB_DESCRIPTOR_REQUEST *)buffer;
    DWORD letti = 0;

    if (massimo > IYAC_IN_CONFIG_MAX) massimo = IYAC_IN_CONFIG_MAX;
    ZeroMemory(buffer, sizeof(USB_DESCRIPTOR_REQUEST) + massimo);
    r->ConnectionIndex = porta;
    r->SetupPacket.bmRequest = 0x80;
    r->SetupPacket.bRequest = USB_REQUEST_GET_DESCRIPTOR;
    r->SetupPacket.wValue = valore;
    r->SetupPacket.wIndex = indice;
    r->SetupPacket.wLength = (USHORT)massimo;
    if (!DeviceIoControl(hub, IOCTL_USB_GET_DESCRIPTOR_FROM_NODE_CONNECTION, buffer, (DWORD)(sizeof(USB_DESCRIPTOR_REQUEST) + massimo),
                         buffer, (DWORD)(sizeof(USB_DESCRIPTOR_REQUEST) + massimo), &letti, NULL) ||
        letti <= sizeof(USB_DESCRIPTOR_REQUEST)) {
        return 0;
    }
    letti -= sizeof(USB_DESCRIPTOR_REQUEST);
    if (letti > massimo) letti = massimo;
    CopyMemory(uscita, r->Data, letti);
    return letti;
}

/* Stringa USB (lingua 0x0409) in testo, al massimo IYAC_IN_STRINGA_CHARS caratteri. 0 = assente o vuota. */
static unsigned IyacInStringa(HANDLE hub, ULONG porta, UCHAR indice, WCHAR *testo)
{
    BYTE b[256];
    DWORD n;
    unsigned c, i;

    testo[0] = 0;
    if (indice == 0) return 0;
    n = IyacInDescrittore(hub, porta, (USHORT)((USB_STRING_DESCRIPTOR_TYPE << 8) | indice), 0x0409, b, sizeof(b));
    if (n < 2 || b[1] != USB_STRING_DESCRIPTOR_TYPE || b[0] < 2 || b[0] > n) return 0;
    c = (b[0] - 2u) / 2u;
    if (c > IYAC_IN_STRINGA_CHARS) c = IYAC_IN_STRINGA_CHARS;
    for (i = 0; i < c; i++) testo[i] = (WCHAR)(b[2 + 2 * i] | (b[3 + 2 * i] << 8));
    testo[c] = 0;
    while (c > 0 && (testo[c - 1] == L' ' || testo[c - 1] == 0)) testo[--c] = 0;
    return c;
}

/* Apre l'hub padre del dispositivo `inst`. INVALID_HANDLE_VALUE se non si trova. */
static HANDLE IyacInApriHub(DEVINST inst)
{
    DEVINST padre;
    WCHAR id[MAX_DEVICE_ID_LEN];
    WCHAR *elenco = NULL;
    ULONG lunghezza = 0;
    HANDLE h = INVALID_HANDLE_VALUE;

    if (CM_Get_Parent(&padre, inst, 0) != CR_SUCCESS || CM_Get_Device_IDW(padre, id, MAX_DEVICE_ID_LEN, 0) != CR_SUCCESS) {
        return h;
    }
    if (CM_Get_Device_Interface_List_SizeW(&lunghezza, (LPGUID)&GUID_DEVINTERFACE_USB_HUB, id, CM_GET_DEVICE_INTERFACE_LIST_PRESENT) != CR_SUCCESS ||
        lunghezza < 2 || lunghezza > 4096) {
        return h;
    }
    elenco = (WCHAR *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, lunghezza * sizeof(WCHAR));
    if (elenco == NULL) return h;
    if (CM_Get_Device_Interface_ListW((LPGUID)&GUID_DEVINTERFACE_USB_HUB, id, elenco, lunghezza, CM_GET_DEVICE_INTERFACE_LIST_PRESENT) == CR_SUCCESS &&
        elenco[0] != 0) {
        h = CreateFileW(elenco, GENERIC_WRITE, FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL);
    }
    HeapFree(GetProcessHeap(), 0, elenco);
    return h;
}

static void IyacInLeggiUsb(HDEVINFO set, SP_DEVINFO_DATA *info, IYAC_IN_VOCE *v)
{
    DWORD porta = 0, tipo = 0;
    HANDLE hub;
    BYTE buf[sizeof(USB_NODE_CONNECTION_INFORMATION_EX) + 64];
    USB_NODE_CONNECTION_INFORMATION_EX *ci = (USB_NODE_CONNECTION_INFORMATION_EX *)buf;
    DWORD letti = 0;
    BYTE *cfg;
    WCHAR testo[IYAC_IN_STRINGA_CHARS + 1];
    unsigned n;

    if (!SetupDiGetDeviceRegistryPropertyW(set, info, SPDRP_ADDRESS, &tipo, (BYTE *)&porta, sizeof(porta), NULL) || porta == 0) return;
    hub = IyacInApriHub(info->DevInst);
    if (hub == INVALID_HANDLE_VALUE) return;
    ZeroMemory(buf, sizeof(buf));
    ci->ConnectionIndex = porta;
    if (DeviceIoControl(hub, IOCTL_USB_GET_NODE_CONNECTION_INFORMATION_EX, buf, sizeof(buf), buf, sizeof(buf), &letti, NULL) &&
        letti >= sizeof(USB_NODE_CONNECTION_INFORMATION_EX) - sizeof(USB_PIPE_INFO) && ci->ConnectionStatus == DeviceConnected) {
        const USB_DEVICE_DESCRIPTOR *dd = &ci->DeviceDescriptor;
        v->d.vid = dd->idVendor;
        v->d.pid = dd->idProduct;
        v->d.bcd = dd->bcdDevice;
        v->d.classe = dd->bDeviceClass;
        v->d.sottoclasse = dd->bDeviceSubClass;
        v->d.protocollo = dd->bDeviceProtocol;
        v->d.velocita = ci->Speed;
        cfg = (BYTE *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, IYAC_IN_CONFIG_MAX);
        if (cfg != NULL) {
            DWORD c = IyacInDescrittore(hub, porta, (USHORT)(USB_CONFIGURATION_DESCRIPTOR_TYPE << 8), 0, cfg, 9);
            if (c >= 9) {
                DWORD totale = (DWORD)cfg[2] | ((DWORD)cfg[3] << 8);
                if (totale >= 9 && totale <= IYAC_IN_CONFIG_MAX) {
                    c = IyacInDescrittore(hub, porta, (USHORT)(USB_CONFIGURATION_DESCRIPTOR_TYPE << 8), 0, cfg, totale);
                    IyacInLeggiConfigurazione(cfg, c, &v->d);
                }
            }
            HeapFree(GetProcessHeap(), 0, cfg);
        }
        {
            unsigned h = IYAC_IN_FNV_BASE;
            n = IyacInStringa(hub, porta, dd->iManufacturer, testo);
            v->d.haProduttore = n > 0;
            h = IyacInFnv(h, testo, n * (unsigned)sizeof(WCHAR));
            h = IyacInFnv(h, "|", 1);
            n = IyacInStringa(hub, porta, dd->iProduct, testo);
            v->d.haProdotto = n > 0;
            v->impronteStringhe = IyacInFnv(h, testo, n * (unsigned)sizeof(WCHAR));
        }
        n = IyacInStringa(hub, porta, dd->iSerialNumber, testo);
        v->d.haSeriale = n > 0;
        v->serialeFormato = IyacInFormatoSeriale((const unsigned short *)testo, n);
        if (n > 0) {
            BYTE dati[16 + 2 * (IYAC_IN_STRINGA_CHARS + 1)];
            int k = sprintf_s((char *)dati, 16, "%04X:%04X:", dd->idVendor, dd->idProduct);
            if (k == 10) {
                CopyMemory(dati + 10, testo, n * sizeof(WCHAR));
                v->seriale = IyacSha256(dati, 10 + n * sizeof(WCHAR), v->serialeSha);
            }
            SecureZeroMemory(dati, sizeof(dati));
        }
        SecureZeroMemory(testo, sizeof(testo));
    }
    CloseHandle(hub);
}

/* Le capacità HID di un'interfaccia, attaccate al dispositivo USB che la contiene. Il file si apre senza diritti di lettura. */
static void IyacInLeggiHid(void)
{
    GUID hidGuid;
    HDEVINFO set;
    SP_DEVICE_INTERFACE_DATA ifd;
    DWORD i;

    HidD_GetHidGuid(&hidGuid);
    set = SetupDiGetClassDevsW(&hidGuid, NULL, NULL, DIGCF_PRESENT | DIGCF_DEVICEINTERFACE);

    if (set == INVALID_HANDLE_VALUE) return;
    for (i = 0; i < 256; i++) {
        BYTE dettBuf[sizeof(SP_DEVICE_INTERFACE_DETAIL_DATA_W) + 512 * sizeof(WCHAR)];
        SP_DEVICE_INTERFACE_DETAIL_DATA_W *det = (SP_DEVICE_INTERFACE_DETAIL_DATA_W *)dettBuf;
        SP_DEVINFO_DATA info;
        DEVINST cur;
        WCHAR id[MAX_DEVICE_ID_LEN];
        unsigned livello, h = 0;
        HANDLE f;
        PHIDP_PREPARSED_DATA pp = NULL;
        HIDP_CAPS caps;
        ULONG k;

        ifd.cbSize = sizeof(ifd);
        if (!SetupDiEnumDeviceInterfaces(set, NULL, &hidGuid, i, &ifd)) break;
        det->cbSize = sizeof(SP_DEVICE_INTERFACE_DETAIL_DATA_W);
        info.cbSize = sizeof(info);
        if (!SetupDiGetDeviceInterfaceDetailW(set, &ifd, det, sizeof(dettBuf), NULL, &info)) continue;
        /* Si sale dal nodo HID fino al dispositivo USB (USB\VID_..., senza &MI_). */
        cur = info.DevInst;
        for (livello = 0; livello < 4; livello++) {
            DEVINST padre;
            if (CM_Get_Parent(&padre, cur, 0) != CR_SUCCESS) break;
            cur = padre;
            if (CM_Get_Device_IDW(cur, id, MAX_DEVICE_ID_LEN, 0) != CR_SUCCESS) break;
            if (_wcsnicmp(id, L"USB\\VID_", 8) == 0 && wcsstr(id, L"&MI_") == NULL) {
                h = IyacInFnvMaiuscolo(id);
                break;
            }
        }
        if (h == 0) continue;
        f = CreateFileW(det->DevicePath, 0, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL);
        if (f == INVALID_HANDLE_VALUE) continue;
        if (HidD_GetPreparsedData(f, &pp)) {
            if (HidP_GetCaps(pp, &caps) == HIDP_STATUS_SUCCESS) {
                for (k = 0; k < g_in.nVoci; k++) {
                    IYAC_IN_VOCE *v = &g_in.voci[k];
                    if (v->idIstanza == h && v->d.nHid < IYAC_IN_HID_MAX) {
                        IYAC_IN_HID *x = &v->d.hid[v->d.nHid++];
                        x->pagina = caps.UsagePage;
                        x->uso = caps.Usage;
                        x->lunghezza = caps.InputReportByteLength;
                        x->pulsanti = caps.NumberInputButtonCaps;
                        x->valori = caps.NumberInputValueCaps;
                        x->nodi = caps.NumberLinkCollectionNodes;
                        break;
                    }
                }
            }
            HidD_FreePreparsedData(pp);
        }
        CloseHandle(f);
    }
    SetupDiDestroyDeviceInfoList(set);
}

/* Un giro dell'elenco USB. I dispositivi nuovi si aggiungono (fino al tetto), quelli già visti contano una volta in più. */
static BOOL IyacInElenca(void)
{
    HDEVINFO set = SetupDiGetClassDevsW(&GUID_DEVINTERFACE_USB_DEVICE, NULL, NULL, DIGCF_PRESENT | DIGCF_DEVICEINTERFACE);
    SP_DEVINFO_DATA info;
    DWORD i;
    ULONG primaDi = g_in.nVoci;

    if (set == INVALID_HANDLE_VALUE) return FALSE;
    for (i = 0; i < 512; i++) {
        WCHAR id[MAX_DEVICE_ID_LEN];
        unsigned h;
        ULONG k;
        info.cbSize = sizeof(info);
        if (!SetupDiEnumDeviceInfo(set, i, &info)) break;
        if (!SetupDiGetDeviceInstanceIdW(set, &info, id, MAX_DEVICE_ID_LEN, NULL)) continue;
        h = IyacInFnvMaiuscolo(id);
        for (k = 0; k < g_in.nVoci && g_in.voci[k].idIstanza != h; k++) {}
        if (k < g_in.nVoci) {
            g_in.voci[k].volte++;
            continue;
        }
        if (g_in.nVoci >= IYAC_IN_DISP_MAX) continue;
        ZeroMemory(&g_in.voci[g_in.nVoci], sizeof(IYAC_IN_VOCE));
        g_in.voci[g_in.nVoci].idIstanza = h;
        g_in.voci[g_in.nVoci].volte = 1;
        IyacInLeggiUsb(set, &info, &g_in.voci[g_in.nVoci]);
        if (g_in.voci[g_in.nVoci].d.classe == 0x09) continue;   /* gli hub non sono dispositivi di input */
        g_in.nVoci++;
    }
    SetupDiDestroyDeviceInfoList(set);
    if (g_in.nVoci > primaDi) IyacInLeggiHid();
    return TRUE;
}

/* ---------------------------------------------------------------- aiutante nella sessione dell'utente */

static BOOL IyacInLanciaAiutante(IYAC_AIN_RISULTATO *ris)
{
    WCHAR exe[MAX_PATH + 16], cmd[MAX_PATH + 64];
    HANDLE token = NULL, lettura = NULL, scrittura = NULL;
    SECURITY_ATTRIBUTES sa;
    STARTUPINFOW si;
    PROCESS_INFORMATION pi;
    DWORD sessione = WTSGetActiveConsoleSessionId(), letti = 0, n;
    WCHAR *barra;
    BOOL ok = FALSE;

    if (sessione == 0xFFFFFFFFu || !WTSQueryUserToken(sessione, &token)) {
        g_in.aiutanteErrore = IYAC_IN_AIU_SENZA_UTENTE;
        return FALSE;
    }
    n = GetModuleFileNameW(NULL, exe, MAX_PATH);
    barra = (n != 0 && n < MAX_PATH) ? wcsrchr(exe, L'\\') : NULL;
    if (barra == NULL || wcscpy_s(barra + 1, MAX_PATH + 16 - (size_t)(barra + 1 - exe), L"iyac_aiutante.exe") != 0 ||
        GetFileAttributesW(exe) == INVALID_FILE_ATTRIBUTES) {
        g_in.aiutanteErrore = IYAC_IN_AIU_FILE_ASSENTE;
        CloseHandle(token);
        return FALSE;
    }
    ZeroMemory(&sa, sizeof(sa));
    sa.nLength = sizeof(sa);
    sa.bInheritHandle = TRUE;
    if (!CreatePipe(&lettura, &scrittura, &sa, sizeof(*ris) + 1024)) {
        g_in.aiutanteErrore = IYAC_IN_AIU_LANCIO;
        CloseHandle(token);
        return FALSE;
    }
    SetHandleInformation(lettura, HANDLE_FLAG_INHERIT, 0);
    g_in.aiutanteErrore = IYAC_IN_AIU_LANCIO;
    if (swprintf_s(cmd, ARRAYSIZE(cmd), L"\"%s\" --input %lu", exe, (unsigned long)IYAC_IN_RACCOLTA_MS) >= 0) {
        ZeroMemory(&si, sizeof(si));
        ZeroMemory(&pi, sizeof(pi));
        si.cb = sizeof(si);
        si.dwFlags = STARTF_USESTDHANDLES;
        si.hStdOutput = scrittura;
        si.hStdInput = INVALID_HANDLE_VALUE;
        si.hStdError = INVALID_HANDLE_VALUE;
        si.lpDesktop = L"winsta0\\default";
        if (CreateProcessAsUserW(token, exe, cmd, NULL, NULL, TRUE, CREATE_NO_WINDOW, NULL, NULL, &si, &pi)) {
            CloseHandle(pi.hThread);
            if (WaitForSingleObject(pi.hProcess, IYAC_IN_ATTESA_MS) != WAIT_OBJECT_0) {
                TerminateProcess(pi.hProcess, 1);
                g_in.aiutanteErrore = IYAC_IN_AIU_TEMPO;
            } else {
                DWORD codice = 1;
                GetExitCodeProcess(pi.hProcess, &codice);
                if (codice == 0 && ReadFile(lettura, ris, sizeof(*ris), &letti, NULL) && IyacAinConvalida(ris, letti)) {
                    ok = TRUE;
                    g_in.aiutanteErrore = 0;
                } else {
                    g_in.aiutanteErrore = IYAC_IN_AIU_FORMA;
                }
            }
            CloseHandle(pi.hProcess);
        }
    }
    CloseHandle(scrittura);
    CloseHandle(lettura);
    CloseHandle(token);
    return ok;
}

/* Somma un giro dell'aiutante ai dispositivi già visti (stesso id d'istanza). */
static void IyacInUnisci(const IYAC_AIN_RISULTATO *r)
{
    ULONG i, mouse = 0, controller = 0;
    for (i = 0; i < r->nDispositivi; i++) {
        const IYAC_AIN_STAT *s = &r->d[i];
        IYAC_IN_ATTIVO *a = NULL;
        ULONG k;
        if (s->rapporti >= IYAC_IN_ATTIVO_MIN && s->id != 0) {
            if (s->tipo == IYAC_AIN_T_MOUSE && s->movimenti >= IYAC_IN_ATTIVO_MIN) mouse++;
            if (s->tipo == IYAC_AIN_T_GAMEPAD) controller++;
        }
        for (k = 0; k < g_in.nAttivi; k++) if (g_in.attivi[k].s.id == s->id && g_in.attivi[k].s.tipo == s->tipo) a = &g_in.attivi[k];
        if (a == NULL) {
            if (g_in.nAttivi >= IYAC_IN_ATTIVI_MAX) continue;
            a = &g_in.attivi[g_in.nAttivi++];
            ZeroMemory(a, sizeof(*a));
            a->s.vid = s->vid; a->s.pid = s->pid; a->s.id = s->id; a->s.tipo = s->tipo;
        }
        a->giri++;
        a->s.rapporti += s->rapporti;
        a->s.intervalli += s->intervalli;
        a->sommaMedia += (ULONGLONG)s->mediaUs * s->intervalli;
        a->s.mediaUs = a->s.intervalli ? (unsigned)(a->sommaMedia / a->s.intervalli) : 0;
        if (s->cvX1000 > a->s.cvX1000) a->s.cvX1000 = s->cvX1000;     /* il giro meno regolare: «fisso» deve valere sempre */
        if (a->giri == 1) a->s.cvX1000 = s->cvX1000;
        if (s->minUs != 0 && (a->s.minUs == 0 || s->minUs < a->s.minUs)) a->s.minUs = s->minUs;
        a->s.tratti += s->tratti; a->s.lineari += s->lineari; a->s.accCostante += s->accCostante;
        a->s.scatti += s->scatti; a->s.inversioni += s->inversioni; a->s.uguali += s->uguali; a->s.movimenti += s->movimenti;
    }
    if (mouse > g_in.mouseAttiviMax) g_in.mouseAttiviMax = mouse;
    if (controller > g_in.controllerAttiviMax) g_in.controllerAttiviMax = controller;
    if (mouse > 0 && controller > 0) g_in.giriMouseEController++;
}

static DWORD WINAPI IyacInFilo(LPVOID parametro)
{
    UNREFERENCED_PARAMETER(parametro);
    for (;;) {
        IYAC_AIN_RISULTATO *ris;
        if (WaitForSingleObject(g_in.ferma, IYAC_IN_GIRO_MS) != WAIT_TIMEOUT) break;
        if (!IyacAvvioTorneoAperto()) continue;                 /* fuori dal torneo non si guarda nulla (D172) */
        EnterCriticalSection(&g_in.lock);
        if (IyacInElenca()) g_in.letto = TRUE; else g_in.elenchiFalliti++;
        LeaveCriticalSection(&g_in.lock);
        ris = (IYAC_AIN_RISULTATO *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(*ris));
        if (ris == NULL) continue;
        {
            BOOL ok = IyacInLanciaAiutante(ris);            /* fuori dal lucchetto: dura qualche secondo */
            EnterCriticalSection(&g_in.lock);
            g_in.giri++;
            if (ok) IyacInUnisci(ris); else g_in.giriFalliti++;
            LeaveCriticalSection(&g_in.lock);
        }
        HeapFree(GetProcessHeap(), 0, ris);
    }
    return 0;
}

BOOL IyacInputAvvia(void)
{
    if (g_in.thread != NULL) return TRUE;
    ZeroMemory(&g_in, sizeof(g_in));
    InitializeCriticalSection(&g_in.lock);
    g_in.lockPronto = TRUE;
    g_in.ferma = CreateEventW(NULL, TRUE, FALSE, NULL);
    if (g_in.ferma == NULL) return FALSE;
    g_in.thread = CreateThread(NULL, 0, IyacInFilo, NULL, 0, NULL);
    if (g_in.thread == NULL) {
        CloseHandle(g_in.ferma);
        g_in.ferma = NULL;
        return FALSE;
    }
    return TRUE;
}

void IyacInputFerma(void)
{
    if (g_in.thread == NULL) return;
    SetEvent(g_in.ferma);
    WaitForSingleObject(g_in.thread, INFINITE);
    CloseHandle(g_in.thread);
    CloseHandle(g_in.ferma);
    g_in.thread = NULL;
    g_in.ferma = NULL;
}

/* ---------------------------------------------------------------- rapporto */

static void IyacInSegnale(const char **segnali, int *n, int max, const char *nome)
{
    int i;
    for (i = 0; i < *n; i++) if (strcmp(segnali[i], nome) == 0) return;
    if (*n < max) segnali[(*n)++] = nome;
}

static void IyacInSegnaliJson(IYAC_JSON *j, unsigned maschera, const char *(*nome)(unsigned), const char **segnali, int *n, int max)
{
    unsigned bit;
    IyacJsonRaw(j, "[");
    for (bit = 1; bit != 0 && bit <= 0x8000u; bit <<= 1) {
        if (maschera & bit) {
            IyacJsonItem(j);
            IyacJsonStr(j, nome(bit), 64);
            IyacInSegnale(segnali, n, max, nome(bit));
        }
    }
    IyacJsonRaw(j, "]");
}

static BOOL IyacInInElenco(const IYAC_ELENCO *e, unsigned vid, unsigned pid, BOOL *chip)
{
    ULONG k;
    BOOL id = FALSE;
    *chip = FALSE;
    if (e == NULL || e->stato != IYAC_ELENCO_OK) return FALSE;
    for (k = 0; k < e->nInp; k++) if (e->inp[k].ven == vid && e->inp[k].dev == pid) id = TRUE;
    for (k = 0; k < e->nInc; k++) if (e->inc[k].ven == vid) *chip = TRUE;
    return id;
}

/* Periodo dell'endpoint del dispositivo USB con questo VID:PID (il più corto se ce ne sono più di uno). */
static unsigned IyacInPeriodoDi(unsigned vid, unsigned pid)
{
    ULONG k;
    unsigned p = 0;
    for (k = 0; k < g_in.nVoci; k++) {
        unsigned q;
        if (g_in.voci[k].d.vid != vid || g_in.voci[k].d.pid != pid) continue;
        q = IyacInPeriodoEndpointUs(&g_in.voci[k].d);
        if (q != 0 && (p == 0 || q < p)) p = q;
    }
    return p;
}

void IyacInputScrivi(IYAC_JSON *j, const IYAC_ELENCO *e, const char **segnali, int *n, int max)
{
    ULONG k;
    BOOL letto;

    if (!g_in.lockPronto) {
        IyacJsonKey(j, "input"); IyacJsonNull(j);
        IyacInSegnale(segnali, n, max, "input_non_letto");
        return;
    }
    EnterCriticalSection(&g_in.lock);
    if (IyacInElenca()) g_in.letto = TRUE; else g_in.elenchiFalliti++;   /* anche fuori dal giro: i dispositivi di adesso */
    letto = g_in.letto;
    IyacJsonKey(j, "input");
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "letto"); IyacJsonBool(j, letto);
    IyacJsonKey(j, "fuori_torneo"); IyacJsonBool(j, !IyacAvvioTorneoAperto());
    IyacJsonKey(j, "giri"); IyacJsonUInt(j, g_in.giri);
    IyacJsonKey(j, "giri_falliti"); IyacJsonUInt(j, g_in.giriFalliti);
    IyacJsonKey(j, "aiutante_errore"); IyacJsonUInt(j, g_in.aiutanteErrore);
    IyacJsonKey(j, "mouse_attivi_max"); IyacJsonUInt(j, g_in.mouseAttiviMax);
    IyacJsonKey(j, "controller_attivi_max"); IyacJsonUInt(j, g_in.controllerAttiviMax);
    IyacJsonKey(j, "giri_mouse_e_controller"); IyacJsonUInt(j, g_in.giriMouseEController);
    IyacJsonKey(j, "dispositivi");
    IyacJsonRaw(j, "[");
    for (k = 0; k < g_in.nVoci; k++) {
        const IYAC_IN_VOCE *v = &g_in.voci[k];
        BOOL chip, id = IyacInInElenco(e, v->d.vid, v->d.pid, &chip);
        unsigned s = IyacInAnalizza(&v->d, id, chip);
        IyacJsonItem(j);
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "vid"); IyacJsonUInt(j, v->d.vid);
        IyacJsonKey(j, "pid"); IyacJsonUInt(j, v->d.pid);
        IyacJsonKey(j, "bcd"); IyacJsonUInt(j, v->d.bcd);
        IyacJsonKey(j, "velocita"); IyacJsonUInt(j, v->d.velocita);
        IyacJsonKey(j, "tipo"); IyacJsonUInt(j, IyacInTipo(&v->d));
        IyacJsonKey(j, "interfacce"); IyacJsonUInt(j, v->d.nInterfacce);
        IyacJsonKey(j, "hid"); IyacJsonUInt(j, v->d.nHid);
        IyacJsonKey(j, "descrittore_letto"); IyacJsonBool(j, v->d.descrittoreLetto != 0);
        IyacJsonKey(j, "impronta"); IyacJsonUInt(j, IyacInImpronta(&v->d));
        IyacJsonKey(j, "impronta_stringhe"); IyacJsonUInt(j, v->impronteStringhe);
        IyacJsonKey(j, "seriale_sha256"); if (v->seriale) IyacJsonHex(j, v->serialeSha, 32); else IyacJsonNull(j);
        IyacJsonKey(j, "seriale_formato"); IyacJsonUInt(j, v->serialeFormato);
        IyacJsonKey(j, "periodo_us"); IyacJsonUInt(j, IyacInPeriodoEndpointUs(&v->d));
        IyacJsonKey(j, "volte"); IyacJsonUInt(j, v->volte);
        IyacJsonKey(j, "segnali"); IyacInSegnaliJson(j, s, IyacInNomeSegnale, segnali, n, max);
        IyacJsonRaw(j, "}");
    }
    IyacJsonRaw(j, "]");
    IyacJsonKey(j, "attivi");
    IyacJsonRaw(j, "[");
    for (k = 0; k < g_in.nAttivi; k++) {
        const IYAC_AIN_STAT *s = &g_in.attivi[k].s;
        unsigned m = IyacInMovimentoSegnali(s, IyacInPeriodoDi(s->vid, s->pid));
        if (s->id == 0 && s->tipo == IYAC_AIN_T_MOUSE && s->movimenti >= IYAC_IN_INIETTATO_MIN) {
            IyacInSegnale(segnali, n, max, "input_movimento_iniettato");   /* SendInput: nessun dispositivo dietro */
        }
        IyacJsonItem(j);
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "vid"); IyacJsonUInt(j, s->vid);
        IyacJsonKey(j, "pid"); IyacJsonUInt(j, s->pid);
        IyacJsonKey(j, "tipo"); IyacJsonUInt(j, s->tipo);
        IyacJsonKey(j, "giri"); IyacJsonUInt(j, g_in.attivi[k].giri);
        IyacJsonKey(j, "rapporti"); IyacJsonUInt(j, s->rapporti);
        IyacJsonKey(j, "intervalli"); IyacJsonUInt(j, s->intervalli);
        IyacJsonKey(j, "media_us"); IyacJsonUInt(j, s->mediaUs);
        IyacJsonKey(j, "cv_x1000"); IyacJsonUInt(j, s->cvX1000);
        IyacJsonKey(j, "min_us"); IyacJsonUInt(j, s->minUs);
        IyacJsonKey(j, "tratti"); IyacJsonUInt(j, s->tratti);
        IyacJsonKey(j, "lineari"); IyacJsonUInt(j, s->lineari);
        IyacJsonKey(j, "acc_costante"); IyacJsonUInt(j, s->accCostante);
        IyacJsonKey(j, "scatti"); IyacJsonUInt(j, s->scatti);
        IyacJsonKey(j, "inversioni"); IyacJsonUInt(j, s->inversioni);
        IyacJsonKey(j, "uguali"); IyacJsonUInt(j, s->uguali);
        IyacJsonKey(j, "segnali"); IyacInSegnaliJson(j, m, IyacInNomeMovimento, segnali, n, max);
        IyacJsonRaw(j, "}");
    }
    IyacJsonRaw(j, "]");
    IyacJsonRaw(j, "}");
    if (!letto) IyacInSegnale(segnali, n, max, "input_non_letto");
    if (g_in.mouseAttiviMax >= 2) IyacInSegnale(segnali, n, max, "input_piu_mouse_attivi");
    if (g_in.giriMouseEController > 0) IyacInSegnale(segnali, n, max, "input_mouse_e_controller_attivi");
    if (g_in.aiutanteErrore == IYAC_IN_AIU_FORMA) IyacInSegnale(segnali, n, max, "input_aiutante_risposta_non_valida");
    LeaveCriticalSection(&g_in.lock);
}
