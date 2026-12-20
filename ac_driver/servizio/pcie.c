/*
 * ac_driver/servizio/pcie.c
 * =========================
 * Coerenza PCI Express nello spazio utente (D189, D190): per ogni funzione legge i 4 KB dal driver,
 * confronta il collegamento con quello della porta sopra, controlla che Windows abbia creato la
 * funzione vera (scheda di rete, disco, audio, hub USB) e, solo se richiesto e a torneo aperto, fa
 * le sonde sui dispositivi senza driver. L'analisi pura sta in pcie_analisi.c.
 * Funzioni coperte: SPEC D.18, D189, D190.
 */
#include <winsock2.h>
#include <ws2tcpip.h>
#include <iphlpapi.h>
#include "iyac_servizio.h"
#include "pcie_analisi.h"
#include <setupapi.h>
#include <cfgmgr32.h>

typedef struct _IYAC_FUNZIONE {
    ULONG bus;
    ULONG address;              /* dispositivo << 16 | funzione */
    BOOL hasDriver;
    BOOL configValida;
    UCHAR classe, sottoclasse, tipoHeader;
    UCHAR config[IYAC_PCI_CONFIG_BYTES];
} IYAC_FUNZIONE;

/* D210: a torneo aperto (firmato dal server) le sonde sono accese da sole, come il server le aspetta; spegnerle vuole
 * l'autorizzazione del server (pipe.c). Fuori dal torneo restano sempre spente. */
static volatile LONG g_sondeSpente = 0;

BOOL IyacSondeImposta(BOOL accese)
{
    /* Si accendono solo a torneo aperto (D172). */
    if (accese && !IyacAvvioTorneoAperto()) return FALSE;
    InterlockedExchange(&g_sondeSpente, accese ? 0 : 1);
    return TRUE;
}

BOOL IyacSondeAccese(void)
{
    return g_sondeSpente == 0 && IyacAvvioTorneoAperto();
}

/* Elenco delle funzioni PCI dal driver (config di 256 byte inclusa). */
static ULONG IyacLeggiFunzioni(IYAC_DRIVER *d, IYAC_FUNZIONE *out, ULONG max)
{
    IYAC_PCI_OUT *page = (IYAC_PCI_OUT *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(IYAC_PCI_OUT));
    IYAC_PAGE_IN in;
    ULONG start = 0, n = 0, i;

    while (page != NULL && n < max) {
        ZeroMemory(&in, sizeof(in));
        in.Header.Size = sizeof(in);
        in.Header.Version = IYAC_ABI_VERSION;
        in.StartIndex = start;
        if (!IyacDriverQuery(d, IOCTL_IYAC_ENUM_PCI, &in, sizeof(in), page, sizeof(*page)) ||
            page->Count > IYAC_PCI_PER_PAGE || page->StartIndex != start) {
            break;
        }
        for (i = 0; i < page->Count && n < max; i++) {
            const IYAC_PCI_RECORD *r = &page->Records[i];
            IYAC_FUNZIONE *f = &out[n];
            if ((r->Flags & (IYAC_PCI_BUS_VALID | IYAC_PCI_ADDRESS_VALID)) != (IYAC_PCI_BUS_VALID | IYAC_PCI_ADDRESS_VALID)) {
                continue;
            }
            ZeroMemory(f, sizeof(*f));
            f->bus = r->BusNumber;
            f->address = r->Address;
            f->hasDriver = (r->Flags & IYAC_PCI_HAS_DRIVER) != 0;
            if ((r->Flags & IYAC_PCI_CONFIG_VALID) != 0 && r->ConfigLength >= 64) {
                f->configValida = TRUE;
                CopyMemory(f->config, r->Config, IYAC_PCI_CONFIG_BYTES);
                f->classe = r->Config[0x0B];
                f->sottoclasse = r->Config[0x0A];
                f->tipoHeader = r->Config[0x0E] & 0x7Fu;
            }
            n++;
        }
        if (page->Count == 0 || start + page->Count >= page->Total || start + page->Count > IYAC_MAX_START_INDEX) break;
        start += page->Count;
    }
    if (page != NULL) HeapFree(GetProcessHeap(), 0, page);
    return n;
}

/* ---- la funzione esiste davvero? (DMA_COERENZA.md 2.3) ---- */
typedef enum { IYAC_FN_NA = 0, IYAC_FN_PRESENTE, IYAC_FN_ASSENTE } IYAC_FN_STATO;

static BOOL IyacTrovaDevInst(DWORD bus, DWORD address, HDEVINFO *hs, SP_DEVINFO_DATA *dd)
{
    DWORD i;
    *hs = SetupDiGetClassDevsW(NULL, L"PCI", NULL, DIGCF_PRESENT | DIGCF_ALLCLASSES);
    if (*hs == INVALID_HANDLE_VALUE) return FALSE;
    for (i = 0; ; i++) {
        DWORD b = 0, a = 0, got = 0;
        ZeroMemory(dd, sizeof(*dd));
        dd->cbSize = sizeof(*dd);
        if (!SetupDiEnumDeviceInfo(*hs, i, dd)) break;
        if (SetupDiGetDeviceRegistryPropertyW(*hs, dd, SPDRP_BUSNUMBER, NULL, (PBYTE)&b, sizeof(b), &got) &&
            SetupDiGetDeviceRegistryPropertyW(*hs, dd, SPDRP_ADDRESS, NULL, (PBYTE)&a, sizeof(a), &got) &&
            b == bus && a == address) {
            return TRUE;
        }
    }
    SetupDiDestroyDeviceInfoList(*hs);
    *hs = INVALID_HANDLE_VALUE;
    return FALSE;
}

/* L'adattatore di rete con quell'identificatore esiste per Windows? */
static IYAC_FN_STATO IyacAdattatoreRete(HDEVINFO hs, SP_DEVINFO_DATA *dd)
{
    HKEY key;
    WCHAR guidW[80];
    char guid[80];
    DWORD size = sizeof(guidW), type = 0;
    ULONG len = 0;
    IP_ADAPTER_ADDRESSES *list = NULL, *a;
    IYAC_FN_STATO stato = IYAC_FN_ASSENTE;

    key = SetupDiOpenDevRegKey(hs, dd, DICS_FLAG_GLOBAL, 0, DIREG_DRV, KEY_READ);
    if (key == INVALID_HANDLE_VALUE) return IYAC_FN_NA;
    ZeroMemory(guidW, sizeof(guidW));
    if (RegQueryValueExW(key, L"NetCfgInstanceId", NULL, &type, (LPBYTE)guidW, &size) != ERROR_SUCCESS || type != REG_SZ) {
        RegCloseKey(key);
        return IYAC_FN_NA;
    }
    RegCloseKey(key);
    guidW[79] = L'\0';
    if (WideCharToMultiByte(CP_ACP, 0, guidW, -1, guid, sizeof(guid), NULL, NULL) == 0) return IYAC_FN_NA;

    if (GetAdaptersAddresses(AF_UNSPEC, GAA_FLAG_INCLUDE_ALL_INTERFACES, NULL, NULL, &len) != ERROR_BUFFER_OVERFLOW || len == 0) {
        return IYAC_FN_NA;
    }
    list = (IP_ADAPTER_ADDRESSES *)HeapAlloc(GetProcessHeap(), 0, len);
    if (list == NULL) return IYAC_FN_NA;
    if (GetAdaptersAddresses(AF_UNSPEC, GAA_FLAG_INCLUDE_ALL_INTERFACES, NULL, list, &len) != NO_ERROR) {
        HeapFree(GetProcessHeap(), 0, list);
        return IYAC_FN_NA;
    }
    for (a = list; a != NULL; a = a->Next) {
        if (a->AdapterName != NULL && _stricmp(a->AdapterName, guid) == 0 && a->PhysicalAddressLength > 0) {
            stato = IYAC_FN_PRESENTE;
            break;
        }
    }
    HeapFree(GetProcessHeap(), 0, list);
    return stato;
}

/* Un controller con driver deve avere almeno un figlio (disco, hub radice, dispositivi audio). */
static IYAC_FN_STATO IyacHaFigli(SP_DEVINFO_DATA *dd)
{
    DEVINST figlio;
    return (CM_Get_Child(&figlio, dd->DevInst, 0) == CR_SUCCESS) ? IYAC_FN_PRESENTE : IYAC_FN_ASSENTE;
}

static IYAC_FN_STATO IyacFunzionePresente(const IYAC_FUNZIONE *f)
{
    HDEVINFO hs;
    SP_DEVINFO_DATA dd;
    IYAC_FN_STATO stato = IYAC_FN_NA;

    if (!f->hasDriver || !f->configValida || f->tipoHeader != 0) return IYAC_FN_NA;
    if (!((f->classe == 0x02) || (f->classe == 0x01 && f->sottoclasse == 0x08) ||
          (f->classe == 0x04 && f->sottoclasse == 0x03) || (f->classe == 0x0C && f->sottoclasse == 0x03))) {
        return IYAC_FN_NA;
    }
    if (!IyacTrovaDevInst(f->bus, f->address, &hs, &dd)) return IYAC_FN_NA;
    stato = (f->classe == 0x02) ? IyacAdattatoreRete(hs, &dd) : IyacHaFigli(&dd);
    SetupDiDestroyDeviceInfoList(hs);
    return stato;
}

/* ---- scrittura nel rapporto ---- */
static void IyacAggiungiSegnale(const char **segnali, int *n, int max, const char *nome)
{
    int i;
    for (i = 0; i < *n; i++) if (strcmp(segnali[i], nome) == 0) return;
    if (*n < max) segnali[(*n)++] = nome;
}

static void IyacJsonBitSegnali(IYAC_JSON *j, unsigned maschera)
{
    unsigned bit;
    IyacJsonRaw(j, "[");
    for (bit = 1; bit != 0 && bit <= IYAC_PCIE_S_SENZA_CATENA; bit <<= 1) {
        if (maschera & bit) {
            IyacJsonItem(j);
            IyacJsonStr(j, IyacPcieNomeSegnale(bit), 48);
        }
    }
    IyacJsonRaw(j, "]");
}

/* La porta sopra: il bridge (header 1) la cui rete secondaria è il bus del dispositivo. */
static const IYAC_FUNZIONE *IyacPortaSopra(const IYAC_FUNZIONE *tutte, ULONG n, const IYAC_FUNZIONE *f)
{
    ULONG i;
    if (f->bus == 0) return NULL;
    for (i = 0; i < n; i++) {
        if (tutte[i].configValida && tutte[i].tipoHeader == 1 && tutte[i].config[0x19] == (UCHAR)f->bus) {
            return &tutte[i];
        }
    }
    return NULL;
}

static void IyacScriviFunzione(IYAC_JSON *j, const IYAC_FUNZIONE *f, const IYAC_PCIE_INFO *info,
                               unsigned segnali, IYAC_FN_STATO fn, unsigned aerPorta)
{
    unsigned i;
    IyacJsonItem(j);
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "bus"); IyacJsonUInt(j, f->bus);
    IyacJsonKey(j, "dispositivo"); IyacJsonUInt(j, (f->address >> 16) & 0xFFFFu);
    IyacJsonKey(j, "funzione"); IyacJsonUInt(j, f->address & 0xFFFFu);
    IyacJsonKey(j, "tipo_porta"); IyacJsonUInt(j, info->tipoPorta);
    IyacJsonKey(j, "velocita"); IyacJsonUInt(j, info->velCorr);
    IyacJsonKey(j, "velocita_max"); IyacJsonUInt(j, info->velMax);
    IyacJsonKey(j, "larghezza"); IyacJsonUInt(j, info->larCorr);
    IyacJsonKey(j, "larghezza_max"); IyacJsonUInt(j, info->larMax);
    IyacJsonKey(j, "spazio_esteso"); IyacJsonBool(j, info->spazioEsteso);
    IyacJsonKey(j, "capacita_estese");
    IyacJsonRaw(j, "[");
    for (i = 0; i < info->nCap; i++) {
        IyacJsonItem(j);
        IyacJsonUInt(j, info->capId[i]);
    }
    IyacJsonRaw(j, "]");
    IyacJsonKey(j, "vpd"); IyacJsonBool(j, info->vpd);
    IyacJsonKey(j, "rom_registro"); IyacJsonUInt(j, info->romBar ? info->romValore : 0);
    IyacJsonKey(j, "rom_abilitata"); IyacJsonBool(j, info->romAbilitata);
    IyacJsonKey(j, "sriov"); IyacJsonBool(j, info->sriov);
    if (info->sriov) {
        IyacJsonKey(j, "sriov_acceso"); IyacJsonBool(j, info->sriovAbilitato);
        IyacJsonKey(j, "sriov_totali"); IyacJsonUInt(j, info->sriovTotali);
        IyacJsonKey(j, "sriov_attivi"); IyacJsonUInt(j, info->sriovAttivi);
        IyacJsonKey(j, "sriov_id_vf"); IyacJsonUInt(j, info->sriovIdVf);
    }
    IyacJsonKey(j, "firma_capacita"); IyacJsonUInt(j, info->firma);
    IyacJsonKey(j, "compatibile_xilinx7"); IyacJsonBool(j, info->xilinx7);
    IyacJsonKey(j, "aer_porta"); IyacJsonUInt(j, aerPorta);
    IyacJsonKey(j, "funzione_windows");
    IyacJsonStr(j, fn == IYAC_FN_PRESENTE ? "presente" : fn == IYAC_FN_ASSENTE ? "assente" : "non_applicabile", 20);
    IyacJsonKey(j, "segnali"); IyacJsonBitSegnali(j, segnali);
    IyacJsonRaw(j, "}");
}

/* Sonda su un dispositivo senza driver; scrive la riga e i segnali globali. */
static void IyacSondaFunzione(IYAC_JSON *j, IYAC_DRIVER *d, const IYAC_FUNZIONE *f, const char **segnali, int *n, int max)
{
    IYAC_PROBE_IN in;
    IYAC_PROBE_OUT out;
    BOOL ok;

    ZeroMemory(&in, sizeof(in));
    in.Header.Size = sizeof(in);
    in.Header.Version = IYAC_ABI_VERSION;
    in.BusNumber = f->bus;
    in.Address = f->address;
    in.Flags = IYAC_PROBE_ALLOW_BAR | IYAC_PROBE_ALLOW_WRITE;
    ok = IyacDriverQuery(d, IOCTL_IYAC_PCI_PROBE, &in, sizeof(in), &out, sizeof(out));

    IyacJsonItem(j);
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "bus"); IyacJsonUInt(j, f->bus);
    IyacJsonKey(j, "dispositivo"); IyacJsonUInt(j, (f->address >> 16) & 0xFFFFu);
    IyacJsonKey(j, "funzione"); IyacJsonUInt(j, f->address & 0xFFFFu);
    IyacJsonKey(j, "eseguita"); IyacJsonBool(j, ok);
    if (ok) {
        ULONG bar, w;
        IyacJsonKey(j, "flag"); IyacJsonUInt(j, out.Flags);
        IyacJsonKey(j, "bar_letti"); IyacJsonUInt(j, out.BarValid);
        IyacJsonKey(j, "latenza");
        IyacJsonRaw(j, "[");
        IyacJsonItem(j); IyacJsonUInt(j, out.LatencyBefore);
        IyacJsonItem(j); IyacJsonUInt(j, out.LatencyAfterWrite);
        IyacJsonItem(j); IyacJsonUInt(j, out.LatencyAfterRestore);
        IyacJsonRaw(j, "]");
        IyacJsonKey(j, "bar_parole");
        IyacJsonRaw(j, "[");
        for (bar = 0; bar < IYAC_PCI_BAR_COUNT; bar++) {
            if ((out.BarValid & (1ul << bar)) == 0) continue;
            IyacJsonItem(j);
            IyacJsonRaw(j, "[");
            for (w = 0; w < IYAC_PROBE_WORDS; w++) {
                IyacJsonItem(j);
                IyacJsonUInt(j, out.BarWords[bar * IYAC_PROBE_WORDS + w]);
            }
            IyacJsonRaw(j, "]");
        }
        IyacJsonRaw(j, "]");

        /* Un campo che in PCI Express resta 0 e invece tiene il valore scritto: dispositivo emulato. */
        if (out.Flags & IYAC_PROBE_WRITE_ACCEPTED) IyacAggiungiSegnale(segnali, n, max, "sonda_scrittura_accettata");
        if ((out.Flags & IYAC_PROBE_WRITE_DONE) && !(out.Flags & IYAC_PROBE_RESTORED)) {
            IyacAggiungiSegnale(segnali, n, max, "sonda_ripristino_fallito");
        }
        /* Il driver non ha letto un BAR fuori dalle risorse che Windows ha dato a questo dispositivo: indirizzo falso o rubato. */
        if (out.Flags & IYAC_PROBE_BAR_OUT_OF_RESOURCES) IyacAggiungiSegnale(segnali, n, max, "bar_fuori_risorse");
        if (out.Flags & IYAC_PROBE_BAR_DONE) {
            for (bar = 0; bar < IYAC_PCI_BAR_COUNT; bar++) {
                const ULONG *p = &out.BarWords[bar * IYAC_PROBE_WORDS];
                BOOL tuttiZero = TRUE, tuttiUno = TRUE;
                if ((out.BarValid & (1ul << bar)) == 0) continue;
                for (w = 0; w < IYAC_PROBE_WORDS; w++) {
                    if (p[w] != 0) tuttiZero = FALSE;
                    if (p[w] != 0xFFFFFFFFul) tuttiUno = FALSE;
                }
                if (tuttiZero || tuttiUno) IyacAggiungiSegnale(segnali, n, max, "bar_identita_vuoto");
            }
        }
    } else {
        IyacAggiungiSegnale(segnali, n, max, "sonda_non_eseguita");
    }
    IyacJsonRaw(j, "}");
}

/* ---- sonde a tempi casuali (D190, 7.3): domande vere e false, a torneo aperto e con le sonde accese ---- */
#define IYAC_CASUALI_FUNZIONI 64u

typedef struct _IYAC_CASUALI {
    ULONGLONG prossima;                       /* GetTickCount64 della prossima domanda */
    ULONG domande, vere, false_, diverse, falseSbagliate;
    ULONG bus[IYAC_CASUALI_FUNZIONI], address[IYAC_CASUALI_FUNZIONI], impronta[IYAC_CASUALI_FUNZIONI];
    ULONG nota;                               /* funzioni con impronta ricordata */
} IYAC_CASUALI;

static IYAC_CASUALI g_cas;
static SRWLOCK g_casLock = SRWLOCK_INIT;

static ULONG IyacCasuale32(void)
{
    ULONG v = 0;
    if (!BCRYPT_SUCCESS(BCryptGenRandom(NULL, (PUCHAR)&v, sizeof(v), BCRYPT_USE_SYSTEM_PREFERRED_RNG))) {
        v = (ULONG)GetTickCount64() * 2654435761u;   /* ripiego: meno casuale, ma mai fermo */
    }
    return v;
}

/* Una domanda a caso su una funzione a caso: letture soltanto (4 KB dal driver). */
void IyacPcieCampiona(IYAC_DRIVER *d)
{
    IYAC_FUNZIONE *tutte;
    IYAC_PCIEXT_OUT *ext;
    ULONGLONG ora = GetTickCount64();
    ULONG n, scelta, r, k;
    IYAC_PCIEXT_IN in;
    IYAC_PCIE_INFO info;

    if (!IyacSondeAccese()) {
        AcquireSRWLockExclusive(&g_casLock);
        g_cas.prossima = 0;
        ReleaseSRWLockExclusive(&g_casLock);
        return;
    }
    AcquireSRWLockExclusive(&g_casLock);
    if (g_cas.prossima == 0) g_cas.prossima = ora + 1000ull * IyacSondaAttesaSecondi(IyacCasuale32());
    k = (ora >= g_cas.prossima) ? 1 : 0;
    ReleaseSRWLockExclusive(&g_casLock);
    if (!k) return;

    tutte = (IYAC_FUNZIONE *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(IYAC_FUNZIONE) * IYAC_PCIE_DISPOSITIVI_MAX);
    ext = (IYAC_PCIEXT_OUT *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(IYAC_PCIEXT_OUT));
    if (tutte != NULL && ext != NULL && (n = IyacLeggiFunzioni(d, tutte, IYAC_PCIE_DISPOSITIVI_MAX)) != 0) {
        const IYAC_FUNZIONE *f;
        r = IyacCasuale32();
        scelta = r % n;
        f = &tutte[scelta];
        ZeroMemory(&in, sizeof(in));
        in.Header.Size = sizeof(in);
        in.Header.Version = IYAC_ABI_VERSION;
        in.BusNumber = f->bus;
        in.Address = f->address;
        if (f->configValida && IyacDriverQuery(d, IOCTL_IYAC_PCI_EXT, &in, sizeof(in), ext, sizeof(*ext)) && ext->Length >= 256 &&
            ext->Length <= IYAC_PCI_EXT_BYTES) {
            IyacPcieAnalizza(ext->Config, ext->Length, &info);
            AcquireSRWLockExclusive(&g_casLock);
            g_cas.domande++;
            if (IyacSondaTipo(r) == IYAC_SONDA_FALSA) {
                unsigned off = 0;
                g_cas.false_++;
                if (IyacPcieDomandaFalsa(ext->Config, ext->Length, &info, IyacCasuale32(), &off) == 2) g_cas.falseSbagliate++;
            } else {
                ULONG h = IyacPcieImprontaStabile(ext->Config, ext->Length);
                g_cas.vere++;
                for (k = 0; k < g_cas.nota; k++) {
                    if (g_cas.bus[k] == f->bus && g_cas.address[k] == f->address) break;
                }
                if (k < g_cas.nota) {
                    if (g_cas.impronta[k] != h) g_cas.diverse++;   /* identità cambiata mentre il PC è acceso */
                    g_cas.impronta[k] = h;
                } else if (g_cas.nota < IYAC_CASUALI_FUNZIONI) {
                    g_cas.bus[k] = f->bus; g_cas.address[k] = f->address; g_cas.impronta[k] = h; g_cas.nota++;
                }
            }
            ReleaseSRWLockExclusive(&g_casLock);
        }
    }
    if (tutte != NULL) HeapFree(GetProcessHeap(), 0, tutte);
    if (ext != NULL) HeapFree(GetProcessHeap(), 0, ext);
    AcquireSRWLockExclusive(&g_casLock);
    g_cas.prossima = GetTickCount64() + 1000ull * IyacSondaAttesaSecondi(IyacCasuale32());
    ReleaseSRWLockExclusive(&g_casLock);
}

void IyacPcieScrivi(IYAC_JSON *j, IYAC_DRIVER *d, const char **segnali, int *nSegnali, int maxSegnali)
{
    IYAC_FUNZIONE *tutte = (IYAC_FUNZIONE *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(IYAC_FUNZIONE) * IYAC_PCIE_DISPOSITIVI_MAX);
    IYAC_PCIEXT_OUT *ext = (IYAC_PCIEXT_OUT *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(IYAC_PCIEXT_OUT));
    ULONG n = 0, i;
    BOOL sonde = IyacSondeAccese();

    IyacJsonKey(j, "pcie");
    IyacJsonRaw(j, "[");
    if (tutte != NULL && ext != NULL) {
        n = IyacLeggiFunzioni(d, tutte, IYAC_PCIE_DISPOSITIVI_MAX);
        for (i = 0; i < n; i++) {
            const IYAC_FUNZIONE *f = &tutte[i];
            IYAC_PCIE_INFO info, infoPorta;
            IYAC_PCIEXT_IN in;
            unsigned s;
            IYAC_FN_STATO fn;
            const IYAC_FUNZIONE *porta;
            unsigned aerPorta;

            if (!f->configValida) continue;
            ZeroMemory(&in, sizeof(in));
            in.Header.Size = sizeof(in);
            in.Header.Version = IYAC_ABI_VERSION;
            in.BusNumber = f->bus;
            in.Address = f->address;
            if (IyacDriverQuery(d, IOCTL_IYAC_PCI_EXT, &in, sizeof(in), ext, sizeof(*ext)) && ext->Length <= IYAC_PCI_EXT_BYTES) {
                IyacPcieAnalizza(ext->Config, ext->Length, &info);
            } else {
                IyacPcieAnalizza(f->config, IYAC_PCI_CONFIG_BYTES, &info);   /* si ripiega sui 256 byte già letti */
            }
            if (!info.haPcie) continue;

            porta = IyacPortaSopra(tutte, n, f);
            ZeroMemory(&infoPorta, sizeof(infoPorta));
            if (porta != NULL) {
                IYAC_PCIEXT_IN inP;
                ZeroMemory(&inP, sizeof(inP));
                inP.Header.Size = sizeof(inP);
                inP.Header.Version = IYAC_ABI_VERSION;
                inP.BusNumber = porta->bus;
                inP.Address = porta->address;
                if (IyacDriverQuery(d, IOCTL_IYAC_PCI_EXT, &inP, sizeof(inP), ext, sizeof(*ext)) && ext->Length <= IYAC_PCI_EXT_BYTES) {
                    IyacPcieAnalizza(ext->Config, ext->Length, &infoPorta);   /* i 4 KB per leggere l'AER della porta */
                } else {
                    IyacPcieAnalizza(porta->config, IYAC_PCI_CONFIG_BYTES, &infoPorta);
                }
            }
            aerPorta = IyacPcieAerPorta(&infoPorta);
            s = IyacPcieConfronta(&info, porta != NULL ? &infoPorta : NULL);
            if (f->bus == 0) s &= ~IYAC_PCIE_S_PORTA_ASSENTE;   /* sul bus 0 non c'è porta sopra */

            fn = IyacFunzionePresente(f);
            if (fn == IYAC_FN_ASSENTE) IyacAggiungiSegnale(segnali, nSegnali, maxSegnali, "funzione_windows_assente");
            if (s & IYAC_PCIE_S_LINK_DIVERSO) IyacAggiungiSegnale(segnali, nSegnali, maxSegnali, "pcie_link_incoerente");
            if (s & IYAC_PCIE_S_ATS_ABILITATO) IyacAggiungiSegnale(segnali, nSegnali, maxSegnali, "pcie_ats_abilitato");
            if (s & (IYAC_PCIE_S_CATENA_ROTTA | IYAC_PCIE_S_DSN_ZERO | IYAC_PCIE_S_LINK_OLTRE_MASSIMO | IYAC_PCIE_S_TIPO_PORTA_STRANO)) {
                IyacAggiungiSegnale(segnali, nSegnali, maxSegnali, "pcie_configurazione_incoerente");
            }
            if (aerPorta & IYAC_PCIE_A_NON_CORREGGIBILE) IyacAggiungiSegnale(segnali, nSegnali, maxSegnali, "porta_aer_non_correggibile");
            if (s & IYAC_PCIE_S_SRIOV_INCOERENTE) IyacAggiungiSegnale(segnali, nSegnali, maxSegnali, "pcie_sriov_incoerente");
            if (s & IYAC_PCIE_S_ROM_ACCESA) IyacAggiungiSegnale(segnali, nSegnali, maxSegnali, "pcie_rom_abilitata");
            IyacScriviFunzione(j, f, &info, s, fn, aerPorta);
        }
    } else {
        IyacAggiungiSegnale(segnali, nSegnali, maxSegnali, "pcie_non_letto");
    }
    IyacJsonRaw(j, "]");

    IyacJsonKey(j, "sonde_accese"); IyacJsonBool(j, sonde);
    {
        IYAC_CASUALI c;
        AcquireSRWLockShared(&g_casLock);
        c = g_cas;
        ReleaseSRWLockShared(&g_casLock);
        IyacJsonKey(j, "sonde_casuali");
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "domande"); IyacJsonUInt(j, c.domande);
        IyacJsonKey(j, "vere"); IyacJsonUInt(j, c.vere);
        IyacJsonKey(j, "false"); IyacJsonUInt(j, c.false_);
        IyacJsonKey(j, "diverse_da_prima"); IyacJsonUInt(j, c.diverse);
        IyacJsonKey(j, "false_con_risposta"); IyacJsonUInt(j, c.falseSbagliate);
        IyacJsonRaw(j, "}");
        if (c.diverse != 0) IyacAggiungiSegnale(segnali, nSegnali, maxSegnali, "pcie_identita_cambiata_nel_tempo");
        if (c.falseSbagliate != 0) IyacAggiungiSegnale(segnali, nSegnali, maxSegnali, "pcie_domanda_falsa_con_risposta");
    }
    if (sonde && tutte != NULL) {
        IyacJsonKey(j, "sonde");
        IyacJsonRaw(j, "[");
        for (i = 0; i < n; i++) {
            if (tutte[i].configValida && !tutte[i].hasDriver && tutte[i].tipoHeader == 0) {
                IyacSondaFunzione(j, d, &tutte[i], segnali, nSegnali, maxSegnali);
            }
        }
        IyacJsonRaw(j, "]");
    }
    if (tutte != NULL) HeapFree(GetProcessHeap(), 0, tutte);
    if (ext != NULL) HeapFree(GetProcessHeap(), 0, ext);
}
