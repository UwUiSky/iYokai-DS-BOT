/*
 * ac_driver/servizio/dma.c
 * ========================
 * I DMA che mancano (D190, AC6 voce 3), lato servizio.
 * 1. Errori dell'IOMMU: a torneo aperto un filo legge i registri dal driver (GET_IOMMU) a intervalli casuali e conta le voci
 *    del registro WHEA. Un errore che sparisce dai registri senza nessuna voce WHEA nuova è stato cancellato da qualcuno.
 * 2. Identità per il confronto dei cloni sul server: DSN delle funzioni PCI Express, MAC delle schede di rete fisiche,
 *    seriale dei dischi. Escono solo come SHA-256 (con il modello davanti), più OUI e formato, mai in chiaro.
 * Si riferiscono fatti: decide lo staff (D164, D190 §8).
 * Funzioni coperte: SPEC D.18, D190 (DMA_COERENZA.md 7.4, 7.5).
 */
#include <winsock2.h>
#include <ws2tcpip.h>
#include <iphlpapi.h>
#include "iyac_servizio.h"
#include "pcie_analisi.h"
#include "dma_analisi.h"
#include "input_analisi.h"
#include <setupapi.h>
#include <winevt.h>
#include <ntddstor.h>

#define IYAC_DMA_SID_MAX        16u
#define IYAC_DMA_DSN_MAX        32u
#define IYAC_DMA_MAC_MAX        16u
#define IYAC_DMA_DISCHI_MAX     16u
#define IYAC_DMA_WHEA_MAX       100000u
#define IYAC_DMA_MODELLO_CHARS  40u

static const GUID IYAC_GUID_CLASSE_RETE = { 0x4d36e972, 0xe325, 0x11ce, { 0xbf, 0xc1, 0x08, 0x00, 0x2b, 0xe1, 0x03, 0x18 } };

typedef struct _IYAC_DMA_STATO {
    CRITICAL_SECTION lock;
    BOOL lockPronto;
    IYAC_DRIVER *driver;
    HANDLE thread, ferma;
    ULONG letture, lettureFallite, wheaFallite;
    ULONG cancellatiSenzaWhea, nuovi, amdMossi;
    BOOL haFoto, hypervisor;
    IYAC_DMA_FOTO foto;
    ULONGLONG whea;
    ULONG amdCoda[IYAC_IOMMU_UNITS_MAX];
    IYAC_IOMMU_OUT ultimo;
    BOOL haUltimo;
    ULONG nSid;
    ULONG sid[IYAC_DMA_SID_MAX], sidVolte[IYAC_DMA_SID_MAX];
} IYAC_DMA_STATO;

static IYAC_DMA_STATO g_dma;

static ULONG IyacDmaCasuale(void)
{
    ULONG v = 0;
    if (!BCRYPT_SUCCESS(BCryptGenRandom(NULL, (PUCHAR)&v, sizeof(v), BCRYPT_USE_SYSTEM_PREFERRED_RNG))) {
        v = (ULONG)GetTickCount64() * 2654435761u;
    }
    return v;
}

/* Voci del registro WHEA (System, Microsoft-Windows-WHEA-Logger), con tetto. FALSE se il registro non si legge. */
static BOOL IyacDmaContaWhea(ULONGLONG *quante)
{
    EVT_HANDLE q = EvtQuery(NULL, L"System", L"*[System[Provider[@Name='Microsoft-Windows-WHEA-Logger']]]", EvtQueryChannelPath);
    EVT_HANDLE ev[64];
    DWORD n = 0, i;
    ULONGLONG c = 0;

    if (q == NULL) return FALSE;
    while (c < IYAC_DMA_WHEA_MAX && EvtNext(q, ARRAYSIZE(ev), ev, 1000, 0, &n) && n > 0) {
        for (i = 0; i < n; i++) EvtClose(ev[i]);
        c += n;
    }
    EvtClose(q);
    *quante = c;
    return TRUE;
}

static void IyacDmaFotoDa(const IYAC_IOMMU_OUT *o, IYAC_DMA_FOTO *f)
{
    ULONG u, k;
    ZeroMemory(f, sizeof(*f));
    for (u = 0; u < o->UnitCount && u < IYAC_IOMMU_UNITS_MAX; u++) {
        const IYAC_IOMMU_UNIT *x = &o->Units[u];
        if ((x->Flags & IYAC_IOMMU_U_LETTO) == 0) continue;
        for (k = 0; k < x->FaultCount && k < IYAC_IOMMU_FAULTS_MAX; k++) {
            IyacDmaFotoAggiungi(f, u, x->Faults[k].Index, x->Faults[k].SourceId, x->Faults[k].Reason);
        }
    }
}

static void IyacDmaContaSid(const IYAC_DMA_FOTO *prima, const IYAC_DMA_FOTO *dopo)
{
    unsigned i;
    for (i = 0; i < dopo->n; i++) {
        IYAC_DMA_FOTO uno;
        ULONG k;
        ZeroMemory(&uno, sizeof(uno));
        IyacDmaFotoAggiungi(&uno, dopo->e[i].unita, dopo->e[i].indice, dopo->e[i].sid, dopo->e[i].motivo);
        if (prima != NULL && IyacDmaSpariti(&uno, prima) == 0) continue;   /* c'era già */
        for (k = 0; k < g_dma.nSid && g_dma.sid[k] != dopo->e[i].sid; k++) {}
        if (k == g_dma.nSid) {
            if (g_dma.nSid >= IYAC_DMA_SID_MAX) continue;
            g_dma.sid[g_dma.nSid++] = dopo->e[i].sid;
        }
        g_dma.sidVolte[k]++;
    }
}

/* Una lettura: registri dal driver, voci WHEA, confronto con la lettura di prima. */
static void IyacDmaLeggi(void)
{
    IYAC_IOMMU_OUT *o = (IYAC_IOMMU_OUT *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(IYAC_IOMMU_OUT));
    IYAC_DMA_FOTO *f = (IYAC_DMA_FOTO *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(IYAC_DMA_FOTO));
    ULONGLONG whea = 0;
    BOOL wheaOk;
    ULONG u;

    if (o == NULL || f == NULL || !IyacDriverQuery(g_dma.driver, IOCTL_IYAC_GET_IOMMU, NULL, 0, o, sizeof(*o))) {
        g_dma.lettureFallite++;
        goto fine;
    }
    wheaOk = IyacDmaContaWhea(&whea);   /* subito dopo i registri: una voce scritta in mezzo fa solo perdere un segnale */
    g_dma.letture++;
    g_dma.hypervisor = (o->Flags & IYAC_IOMMU_HYPERVISOR) != 0;
    IyacDmaFotoDa(o, f);
    IyacDmaContaSid(g_dma.haFoto ? &g_dma.foto : NULL, f);
    if (g_dma.haFoto) {
        g_dma.nuovi += IyacDmaNuovi(&g_dma.foto, f);
        if (wheaOk) g_dma.cancellatiSenzaWhea += IyacDmaCancellatiSenzaWhea(&g_dma.foto, f, g_dma.whea, whea);
    }
    if (!wheaOk) g_dma.wheaFallite++;
    for (u = 0; u < o->UnitCount && u < IYAC_IOMMU_UNITS_MAX; u++) {
        if ((o->Units[u].Flags & (IYAC_IOMMU_U_AMD | IYAC_IOMMU_U_LETTO)) != (IYAC_IOMMU_U_AMD | IYAC_IOMMU_U_LETTO)) continue;
        if (g_dma.haUltimo && o->Units[u].EventTail != g_dma.amdCoda[u]) g_dma.amdMossi++;
        g_dma.amdCoda[u] = o->Units[u].EventTail;
    }
    CopyMemory(&g_dma.foto, f, sizeof(*f));
    g_dma.haFoto = wheaOk;               /* senza WHEA la lettura dopo non si può confrontare */
    g_dma.whea = whea;
    CopyMemory(&g_dma.ultimo, o, sizeof(*o));
    g_dma.haUltimo = TRUE;
fine:
    if (o != NULL) HeapFree(GetProcessHeap(), 0, o);
    if (f != NULL) HeapFree(GetProcessHeap(), 0, f);
}

static DWORD WINAPI IyacDmaFilo(LPVOID parametro)
{
    UNREFERENCED_PARAMETER(parametro);
    for (;;) {
        DWORD attesa = 1000u * IyacDmaAttesaSecondi(IyacDmaCasuale());   /* momenti scelti a caso (D190 7.4) */
        if (WaitForSingleObject(g_dma.ferma, attesa) != WAIT_TIMEOUT) break;
        if (!IyacAvvioTorneoAperto()) continue;
        EnterCriticalSection(&g_dma.lock);
        IyacDmaLeggi();
        LeaveCriticalSection(&g_dma.lock);
    }
    return 0;
}

BOOL IyacDmaAvvia(IYAC_DRIVER *d)
{
    if (g_dma.thread != NULL) return TRUE;
    ZeroMemory(&g_dma, sizeof(g_dma));
    InitializeCriticalSection(&g_dma.lock);
    g_dma.lockPronto = TRUE;
    g_dma.driver = d;
    g_dma.ferma = CreateEventW(NULL, TRUE, FALSE, NULL);
    if (g_dma.ferma == NULL) return FALSE;
    g_dma.thread = CreateThread(NULL, 0, IyacDmaFilo, NULL, 0, NULL);
    if (g_dma.thread == NULL) {
        CloseHandle(g_dma.ferma);
        g_dma.ferma = NULL;
        return FALSE;
    }
    return TRUE;
}

void IyacDmaFerma(void)
{
    if (g_dma.thread == NULL) return;
    SetEvent(g_dma.ferma);
    WaitForSingleObject(g_dma.thread, INFINITE);
    CloseHandle(g_dma.thread);
    CloseHandle(g_dma.ferma);
    g_dma.thread = NULL;
    g_dma.ferma = NULL;
    g_dma.driver = NULL;
}

/* ---------------------------------------------------------------- identità */

typedef struct _IYAC_DMA_PCI {
    ULONG bdf;          /* bus << 8 | dispositivo << 3 | funzione */
    USHORT ven, dev;
    ULONG classe;
    BOOL dsn;
    ULONG dsnBasso, dsnAlto;
} IYAC_DMA_PCI;

typedef struct _IYAC_DMA_MAC {
    USHORT ven, dev;
    BOOL usb;
    BYTE mac[6];
} IYAC_DMA_MAC;

static void IyacDmaSegnale(const char **segnali, int *n, int max, const char *nome)
{
    int i;
    for (i = 0; i < *n; i++) if (strcmp(segnali[i], nome) == 0) return;
    if (*n < max) segnali[(*n)++] = nome;
}

static BOOL IyacDmaHex4(const WCHAR *s, USHORT *v)
{
    int i;
    *v = 0;
    for (i = 0; i < 4; i++) {
        WCHAR c = s[i];
        *v <<= 4;
        if (c >= L'0' && c <= L'9') *v |= (USHORT)(c - L'0');
        else if (c >= L'A' && c <= L'F') *v |= (USHORT)(c - L'A' + 10);
        else if (c >= L'a' && c <= L'f') *v |= (USHORT)(c - L'a' + 10);
        else return FALSE;
    }
    return TRUE;
}

/* Tutte le funzioni PCI (per i SID dell'IOMMU) e il DSN di quelle che ce l'hanno. Restituisce quante. */
static ULONG IyacDmaElencaPci(IYAC_DRIVER *d, IYAC_DMA_PCI *pci, ULONG max, BOOL *letto)
{
    IYAC_PCI_OUT *page = (IYAC_PCI_OUT *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(IYAC_PCI_OUT));
    IYAC_PCIEXT_OUT *ext = (IYAC_PCIEXT_OUT *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(IYAC_PCIEXT_OUT));
    IYAC_PCIE_INFO *info = (IYAC_PCIE_INFO *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(IYAC_PCIE_INFO));
    ULONG start = 0, n = 0, i, k;

    *letto = FALSE;
    if (page == NULL || ext == NULL || info == NULL) goto fine;
    for (;;) {
        IYAC_PAGE_IN in;
        ZeroMemory(&in, sizeof(in));
        in.Header.Size = sizeof(in);
        in.Header.Version = IYAC_ABI_VERSION;
        in.StartIndex = start;
        if (!IyacDriverQuery(d, IOCTL_IYAC_ENUM_PCI, &in, sizeof(in), page, sizeof(*page)) || page->Count > IYAC_PCI_PER_PAGE) break;
        *letto = TRUE;
        for (i = 0; i < page->Count && n < max; i++) {
            const IYAC_PCI_RECORD *r = &page->Records[i];
            IYAC_DMA_PCI *p = &pci[n];
            IYAC_PCIEXT_IN ein;
            if ((r->Flags & (IYAC_PCI_BUS_VALID | IYAC_PCI_ADDRESS_VALID)) != (IYAC_PCI_BUS_VALID | IYAC_PCI_ADDRESS_VALID)) continue;
            ZeroMemory(p, sizeof(*p));
            p->bdf = ((r->BusNumber & 0xFFu) << 8) | ((((r->Address >> 16) & 0x1Fu)) << 3) | (r->Address & 0x7u);
            if (r->ConfigLength >= 12) {
                p->ven = (USHORT)(r->Config[0] | (r->Config[1] << 8));
                p->dev = (USHORT)(r->Config[2] | (r->Config[3] << 8));
                p->classe = ((ULONG)r->Config[11] << 16) | ((ULONG)r->Config[10] << 8) | r->Config[9];
            }
            ZeroMemory(&ein, sizeof(ein));
            ein.Header.Size = sizeof(ein);
            ein.Header.Version = IYAC_ABI_VERSION;
            ein.BusNumber = r->BusNumber;
            ein.Address = r->Address;
            if (IyacDriverQuery(d, IOCTL_IYAC_PCI_EXT, &ein, sizeof(ein), ext, sizeof(*ext)) && ext->Length >= 256 &&
                ext->Length <= IYAC_PCI_EXT_BYTES) {
                IyacPcieAnalizza(ext->Config, ext->Length, info);
                for (k = 0; k < info->nCap && k < IYAC_PCIE_CAPS_MAX; k++) {
                    ULONG off = info->capOffset[k];
                    if (info->capId[k] != IYAC_PCIE_CAP_DSN || off + 12 > ext->Length) continue;
                    p->dsnBasso = (ULONG)ext->Config[off + 4] | ((ULONG)ext->Config[off + 5] << 8) |
                                  ((ULONG)ext->Config[off + 6] << 16) | ((ULONG)ext->Config[off + 7] << 24);
                    p->dsnAlto = (ULONG)ext->Config[off + 8] | ((ULONG)ext->Config[off + 9] << 8) |
                                 ((ULONG)ext->Config[off + 10] << 16) | ((ULONG)ext->Config[off + 11] << 24);
                    p->dsn = TRUE;
                    break;
                }
            }
            n++;
        }
        start += page->Count;
        if (page->Count == 0 || start >= page->Total || start >= IYAC_PCI_MAX || n >= max) break;
    }
fine:
    if (page != NULL) HeapFree(GetProcessHeap(), 0, page);
    if (ext != NULL) HeapFree(GetProcessHeap(), 0, ext);
    if (info != NULL) HeapFree(GetProcessHeap(), 0, info);
    return n;
}

/* MAC delle schede di rete fisiche (PCI o USB), con il VID/DID del dispositivo che le porta. */
static ULONG IyacDmaElencaMac(IYAC_DMA_MAC *macs, ULONG max)
{
    ULONG dim = 64u * 1024u, n = 0;
    IP_ADAPTER_ADDRESSES *aa = (IP_ADAPTER_ADDRESSES *)HeapAlloc(GetProcessHeap(), 0, dim), *a;
    HDEVINFO set;

    if (aa == NULL) return 0;
    if (GetAdaptersAddresses(AF_UNSPEC, GAA_FLAG_SKIP_ANYCAST | GAA_FLAG_SKIP_MULTICAST | GAA_FLAG_SKIP_DNS_SERVER |
                             GAA_FLAG_INCLUDE_ALL_INTERFACES, NULL, aa, &dim) != NO_ERROR) {
        HeapFree(GetProcessHeap(), 0, aa);
        return 0;
    }
    set = SetupDiGetClassDevsW(&IYAC_GUID_CLASSE_RETE, NULL, NULL, DIGCF_PRESENT);
    for (a = aa; a != NULL && n < max; a = a->Next) {
        SP_DEVINFO_DATA info;
        DWORD i;
        WCHAR nome[64];
        if ((a->IfType != IF_TYPE_ETHERNET_CSMACD && a->IfType != IF_TYPE_IEEE80211) || a->PhysicalAddressLength != 6) continue;
        if (MultiByteToWideChar(CP_ACP, 0, a->AdapterName, -1, nome, ARRAYSIZE(nome)) == 0) continue;
        for (i = 0; set != INVALID_HANDLE_VALUE && i < 128; i++) {
            WCHAR id[80], hw[256];
            DWORD tipo = 0, lung = sizeof(id);
            HKEY k;
            BOOL uguale = FALSE;
            info.cbSize = sizeof(info);
            if (!SetupDiEnumDeviceInfo(set, i, &info)) break;
            k = SetupDiOpenDevRegKey(set, &info, DICS_FLAG_GLOBAL, 0, DIREG_DRV, KEY_READ);
            if (k == INVALID_HANDLE_VALUE) continue;
            if (RegQueryValueExW(k, L"NetCfgInstanceId", NULL, &tipo, (BYTE *)id, &lung) == ERROR_SUCCESS && tipo == REG_SZ &&
                lung >= sizeof(WCHAR) && lung <= sizeof(id)) {
                id[ARRAYSIZE(id) - 1] = 0;
                id[lung / sizeof(WCHAR) - 1] = 0;
                uguale = _wcsicmp(id, nome) == 0;
            }
            RegCloseKey(k);
            if (!uguale) continue;
            ZeroMemory(hw, sizeof(hw));
            if (!SetupDiGetDeviceRegistryPropertyW(set, &info, SPDRP_HARDWAREID, NULL, (BYTE *)hw, sizeof(hw) - sizeof(WCHAR), NULL)) break;
            if (_wcsnicmp(hw, L"PCI\\VEN_", 8) == 0 && _wcsnicmp(hw + 12, L"&DEV_", 5) == 0 &&
                IyacDmaHex4(hw + 8, &macs[n].ven) && IyacDmaHex4(hw + 17, &macs[n].dev)) {
                macs[n].usb = FALSE;
            } else if (_wcsnicmp(hw, L"USB\\VID_", 8) == 0 && _wcsnicmp(hw + 12, L"&PID_", 5) == 0 &&
                       IyacDmaHex4(hw + 8, &macs[n].ven) && IyacDmaHex4(hw + 17, &macs[n].dev)) {
                macs[n].usb = TRUE;
            } else {
                break;                                  /* scheda virtuale: non ha un MAC suo */
            }
            CopyMemory(macs[n].mac, a->PhysicalAddress, 6);
            if (IyacMacValido(macs[n].mac)) n++;
            break;
        }
    }
    if (set != INVALID_HANDLE_VALUE) SetupDiDestroyDeviceInfoList(set);
    HeapFree(GetProcessHeap(), 0, aa);
    return n;
}

static void IyacDmaImpronta(const char *prefisso, const void *dati, size_t n, BYTE sha[32])
{
    BYTE buf[160];
    size_t p = strlen(prefisso);
    if (p + n > sizeof(buf)) n = sizeof(buf) - p;
    CopyMemory(buf, prefisso, p);
    CopyMemory(buf + p, dati, n);
    IyacSha256(buf, p + n, sha);
    SecureZeroMemory(buf, sizeof(buf));
}

/* Testo ASCII di un descrittore di archiviazione, ripulito (stampabile, spazi tolti ai lati). */
static void IyacDmaTesto(const BYTE *base, DWORD dim, DWORD offset, char *out, size_t cap)
{
    size_t n = 0;
    out[0] = 0;
    if (offset == 0 || offset >= dim) return;
    while (offset < dim && base[offset] == ' ') offset++;
    while (offset < dim && base[offset] != 0 && n + 1 < cap) {
        char c = (char)base[offset++];
        out[n++] = (c >= 0x20 && c <= 0x7E) ? c : '?';
    }
    while (n > 0 && out[n - 1] == ' ') n--;
    out[n] = 0;
}

static void IyacDmaScriviDischi(IYAC_JSON *j)
{
    ULONG i;
    IyacJsonKey(j, "dischi");
    IyacJsonRaw(j, "[");
    for (i = 0; i < IYAC_DMA_DISCHI_MAX; i++) {
        WCHAR nome[40];
        HANDLE h;
        STORAGE_PROPERTY_QUERY q;
        BYTE buf[1024];
        DWORD letti = 0;
        const STORAGE_DEVICE_DESCRIPTOR *sd = (const STORAGE_DEVICE_DESCRIPTOR *)buf;
        char modello[IYAC_DMA_MODELLO_CHARS + 1], seriale[64];
        BYTE sha[32];
        unsigned short largo[64];
        size_t k;

        swprintf_s(nome, ARRAYSIZE(nome), L"\\\\.\\PhysicalDrive%lu", (unsigned long)i);
        h = CreateFileW(nome, 0, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL);   /* nessun diritto di lettura dei dati */
        if (h == INVALID_HANDLE_VALUE) continue;
        ZeroMemory(&q, sizeof(q));
        q.PropertyId = StorageDeviceProperty;
        q.QueryType = PropertyStandardQuery;
        ZeroMemory(buf, sizeof(buf));
        if (!DeviceIoControl(h, IOCTL_STORAGE_QUERY_PROPERTY, &q, sizeof(q), buf, sizeof(buf), &letti, NULL) ||
            letti < sizeof(STORAGE_DEVICE_DESCRIPTOR)) {
            CloseHandle(h);
            continue;
        }
        IyacDmaTesto(buf, letti, sd->ProductIdOffset, modello, sizeof(modello));
        IyacDmaTesto(buf, letti, sd->SerialNumberOffset, seriale, sizeof(seriale));
        for (k = 0; seriale[k] != 0 && k < ARRAYSIZE(largo); k++) largo[k] = (unsigned char)seriale[k];
        IyacJsonItem(j);
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "bus"); IyacJsonUInt(j, (ULONG)sd->BusType);
        IyacJsonKey(j, "modello"); IyacJsonStr(j, modello, IYAC_DMA_MODELLO_CHARS);
        IyacJsonKey(j, "seriale_sha256");
        if (seriale[0] != 0) {
            char prefisso[IYAC_DMA_MODELLO_CHARS + 8];
            sprintf_s(prefisso, sizeof(prefisso), "disco:%s:", modello);
            IyacDmaImpronta(prefisso, seriale, strlen(seriale), sha);
            IyacJsonHex(j, sha, 32);
        } else {
            IyacJsonNull(j);
        }
        IyacJsonKey(j, "seriale_formato"); IyacJsonUInt(j, IyacInFormatoSeriale(largo, (unsigned)k));
        IyacPezziContaore(j, h);
        CloseHandle(h);
        IyacJsonRaw(j, "}");
        SecureZeroMemory(seriale, sizeof(seriale));
        SecureZeroMemory(largo, sizeof(largo));
    }
    IyacJsonRaw(j, "]");
}

/* ---------------------------------------------------------------- rapporto */

void IyacDmaScrivi(IYAC_JSON *j, IYAC_DRIVER *d, const char **segnali, int *n, int max)
{
    IYAC_DMA_PCI *pci = (IYAC_DMA_PCI *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(IYAC_DMA_PCI) * IYAC_PCI_MAX);
    IYAC_DMA_MAC macs[IYAC_DMA_MAC_MAX];
    ULONG nPci = 0, nMac = 0, i, k, dsnScritti = 0;
    BOOL pciLetto = FALSE;

    if (pci != NULL) nPci = IyacDmaElencaPci(d, pci, IYAC_PCI_MAX, &pciLetto);
    nMac = IyacDmaElencaMac(macs, IYAC_DMA_MAC_MAX);

    /* ---- iommu ---- */
    IyacJsonKey(j, "iommu");
    if (!g_dma.lockPronto) {
        IyacJsonNull(j);
    } else {
        EnterCriticalSection(&g_dma.lock);
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "fuori_torneo"); IyacJsonBool(j, !IyacAvvioTorneoAperto());
        IyacJsonKey(j, "letture"); IyacJsonUInt(j, g_dma.letture);
        IyacJsonKey(j, "letture_fallite"); IyacJsonUInt(j, g_dma.lettureFallite);
        IyacJsonKey(j, "whea_non_letto"); IyacJsonUInt(j, g_dma.wheaFallite);
        IyacJsonKey(j, "hypervisor"); IyacJsonBool(j, g_dma.hypervisor);
        IyacJsonKey(j, "unita"); IyacJsonUInt(j, g_dma.haUltimo ? g_dma.ultimo.UnitCount : 0);
        IyacJsonKey(j, "unita_lette");
        {
            ULONG lette = 0;
            for (i = 0; g_dma.haUltimo && i < g_dma.ultimo.UnitCount && i < IYAC_IOMMU_UNITS_MAX; i++) {
                if ((g_dma.ultimo.Units[i].Flags & (IYAC_IOMMU_U_LETTO | IYAC_IOMMU_U_TUTTI_UNO)) == IYAC_IOMMU_U_LETTO) lette++;
            }
            IyacJsonUInt(j, lette);
        }
        IyacJsonKey(j, "errori_nuovi"); IyacJsonUInt(j, g_dma.nuovi);
        IyacJsonKey(j, "cancellati_senza_whea"); IyacJsonUInt(j, g_dma.cancellatiSenzaWhea);
        IyacJsonKey(j, "eventi_amd_mossi"); IyacJsonUInt(j, g_dma.amdMossi);
        IyacJsonKey(j, "sorgenti");
        IyacJsonRaw(j, "[");
        for (i = 0; i < g_dma.nSid; i++) {
            BOOL esiste = FALSE;
            for (k = 0; k < nPci; k++) if (pci[k].bdf == g_dma.sid[i]) esiste = TRUE;
            IyacJsonItem(j);
            IyacJsonRaw(j, "{");
            IyacJsonKey(j, "sid"); IyacJsonUInt(j, g_dma.sid[i]);
            IyacJsonKey(j, "volte"); IyacJsonUInt(j, g_dma.sidVolte[i]);
            IyacJsonKey(j, "dispositivo_presente"); IyacJsonBool(j, esiste);
            IyacJsonRaw(j, "}");
            if (pciLetto && !esiste) IyacDmaSegnale(segnali, n, max, "iommu_errore_da_id_inesistente");
        }
        IyacJsonRaw(j, "]");
        IyacJsonRaw(j, "}");
        if (g_dma.cancellatiSenzaWhea > 0) IyacDmaSegnale(segnali, n, max, "iommu_errore_cancellato_senza_whea");
        if (g_dma.nuovi > 0) IyacDmaSegnale(segnali, n, max, "iommu_errori_nella_sessione");
        LeaveCriticalSection(&g_dma.lock);
    }

    /* ---- identita ---- */
    IyacJsonKey(j, "identita");
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "pci_letto"); IyacJsonBool(j, pciLetto);
    IyacJsonKey(j, "dsn");
    IyacJsonRaw(j, "[");
    for (i = 0; i < nPci && dsnScritti < IYAC_DMA_DSN_MAX; i++) {
        BYTE dati[8], sha[32];
        char prefisso[24];
        BOOL daMac = FALSE;
        if (!pci[i].dsn || IyacDsnVuoto(pci[i].dsnBasso, pci[i].dsnAlto)) continue;
        for (k = 0; k < nMac; k++) if (IyacDsnDaMac(pci[i].dsnBasso, pci[i].dsnAlto, macs[k].mac)) daMac = TRUE;
        CopyMemory(dati, &pci[i].dsnBasso, 4);
        CopyMemory(dati + 4, &pci[i].dsnAlto, 4);
        sprintf_s(prefisso, sizeof(prefisso), "dsn:%04X:%04X:", pci[i].ven, pci[i].dev);
        IyacDmaImpronta(prefisso, dati, sizeof(dati), sha);
        IyacJsonItem(j);
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "ven"); IyacJsonUInt(j, pci[i].ven);
        IyacJsonKey(j, "dev"); IyacJsonUInt(j, pci[i].dev);
        IyacJsonKey(j, "classe"); IyacJsonUInt(j, pci[i].classe);
        IyacJsonKey(j, "sha256"); IyacJsonHex(j, sha, 32);
        IyacJsonKey(j, "oui"); IyacJsonUInt(j, IyacDsnOui(pci[i].dsnAlto));
        IyacJsonKey(j, "da_mac"); IyacJsonBool(j, daMac);
        IyacJsonRaw(j, "}");
        dsnScritti++;
    }
    IyacJsonRaw(j, "]");
    IyacJsonKey(j, "mac");
    IyacJsonRaw(j, "[");
    for (k = 0; k < nMac; k++) {
        BYTE sha[32];
        char prefisso[24];
        sprintf_s(prefisso, sizeof(prefisso), "mac:%04X:%04X:", macs[k].ven, macs[k].dev);
        IyacDmaImpronta(prefisso, macs[k].mac, 6, sha);
        IyacJsonItem(j);
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "ven"); IyacJsonUInt(j, macs[k].ven);
        IyacJsonKey(j, "dev"); IyacJsonUInt(j, macs[k].dev);
        IyacJsonKey(j, "usb"); IyacJsonBool(j, macs[k].usb);
        IyacJsonKey(j, "sha256"); IyacJsonHex(j, sha, 32);
        IyacJsonKey(j, "oui"); IyacJsonUInt(j, IyacMacOui(macs[k].mac));
        IyacJsonKey(j, "locale"); IyacJsonBool(j, IyacMacLocale(macs[k].mac));
        IyacJsonRaw(j, "}");
        if (IyacMacLocale(macs[k].mac)) IyacDmaSegnale(segnali, n, max, "identita_mac_locale");
    }
    IyacJsonRaw(j, "]");
    IyacDmaScriviDischi(j);
    IyacJsonRaw(j, "}");
    SecureZeroMemory(macs, sizeof(macs));
    if (pci != NULL) {
        SecureZeroMemory(pci, sizeof(IYAC_DMA_PCI) * IYAC_PCI_MAX);
        HeapFree(GetProcessHeap(), 0, pci);
    }
}
