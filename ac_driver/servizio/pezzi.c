/*
 * ac_driver/servizio/pezzi.c
 * ==========================
 * Legge da Windows i pezzi che uno spoofer deve cambiare per sembrare un PC nuovo (D231): RAM e processore (SMBIOS e CPUID),
 * monitor presenti (EDID nel registro) e contaore dei dischi NVMe (registro di salute). Solo lettura; nel rapporto i modelli,
 * i numeri e lo SHA-256 dei seriali, mai i seriali. Sezione `hwid.pezzi` e campi `ore`, `cicli`, `scritti` di `identita.dischi`.
 * Le risposte DDC degli schermi le legge il Desktop (comando SCHERMI): segnale debole (D164).
 * Funzioni coperte: SPEC D.18, D231, D235.
 * Dipende da: pezzi_analisi.c, json.c, cripto.c, avvio.c
 */
#include "iyac_servizio.h"
#include <setupapi.h>
#include <winioctl.h>
#include <intrin.h>
#include <stdio.h>
#include "pezzi_analisi.h"

/* GUID_DEVCLASS_MONITOR (devguid.h): definito qui per non dipendere da INITGUID. */
static const GUID IYAC_CLASSE_MONITOR = { 0x4d36e96e, 0xe325, 0x11ce, { 0xbf, 0xc1, 0x08, 0x00, 0x2b, 0xe1, 0x03, 0x18 } };

static SRWLOCK g_schermiLock = SRWLOCK_INIT;
static IYAC_SCHERMI g_schermi;                /* l'ultima lettura accettata, a zero se non è arrivata */

static void IyacPezziSeriale(IYAC_JSON *j, const char *pezzo, const char *modello, char *seriale)
{
    char testo[160];
    BYTE sha[32];

    IyacJsonKey(j, "seriale_sha256");
    if (seriale[0] != 0 && sprintf_s(testo, sizeof(testo), "%s:%s:%s", pezzo, modello, seriale) > 0 && IyacSha256(testo, strlen(testo), sha)) IyacJsonHex(j, sha, 32);
    else IyacJsonNull(j);
    SecureZeroMemory(testo, sizeof(testo));
    SecureZeroMemory(seriale, strlen(seriale));
}

static void IyacPezziMonitor(IYAC_JSON *j)
{
    HDEVINFO set = SetupDiGetClassDevsW(&IYAC_CLASSE_MONITOR, NULL, NULL, DIGCF_PRESENT);
    SP_DEVINFO_DATA dev;
    DWORD i, n = 0;

    IyacJsonKey(j, "monitor");
    IyacJsonRaw(j, "[");
    dev.cbSize = sizeof(dev);
    for (i = 0; set != INVALID_HANDLE_VALUE && n < IYAC_PEZZI_MONITOR_MAX && SetupDiEnumDeviceInfo(set, i, &dev); i++) {
        BYTE dati[IYAC_EDID_MAX], struttura[IYAC_EDID_MAX], sha[32];
        DWORD dim = sizeof(dati), tipo = 0;
        IYAC_EDID edid;
        HKEY altra = NULL, chiave = SetupDiOpenDevRegKey(set, &dev, DICS_FLAG_GLOBAL, 0, DIREG_DEV, KEY_READ);
        BOOL letto, sostituito;

        if (chiave == INVALID_HANDLE_VALUE) continue;
        letto = RegQueryValueExW(chiave, L"EDID", NULL, &tipo, dati, &dim) == ERROR_SUCCESS && tipo == REG_BINARY;
        sostituito = RegOpenKeyExW(chiave, L"EDID_OVERRIDE", 0, KEY_READ, &altra) == ERROR_SUCCESS;
        if (altra != NULL) RegCloseKey(altra);
        RegCloseKey(chiave);
        if (!letto) continue;                                         /* schermo generico o remoto: niente EDID da confrontare */
        IyacEdidLeggi(dati, dim, &edid);
        dim = IyacEdidStruttura(dati, dim, struttura);
        n++;
        IyacJsonItem(j);
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "modello"); IyacJsonStr(j, edid.modello, 8);
        IyacPezziSeriale(j, "monitor", edid.modello, edid.seriale);
        IyacJsonKey(j, "nome"); IyacJsonStr(j, edid.nome, 13);
        IyacJsonKey(j, "struttura"); if (dim != 0 && IyacSha256(struttura, dim, sha)) IyacJsonHex(j, sha, 32); else IyacJsonNull(j);
        IyacJsonKey(j, "valido"); IyacJsonBool(j, edid.valido);
        IyacJsonKey(j, "sostituito"); IyacJsonBool(j, sostituito);
        IyacJsonRaw(j, "}");
    }
    if (set != INVALID_HANDLE_VALUE) SetupDiDestroyDeviceInfoList(set);
    IyacJsonRaw(j, "]");
}

BOOL IyacSchermiDalDesktop(const BYTE *dati, unsigned len)
{
    IYAC_SCHERMI ris;

    if (!IyacAvvioTorneoAperto() || dati == NULL || len != sizeof(ris)) return FALSE;
    CopyMemory(&ris, dati, sizeof(ris));                              /* copia allineata: il buffer della pipe non lo è per forza */
    if (!IyacSchermiConvalida(&ris, len)) return FALSE;
    AcquireSRWLockExclusive(&g_schermiLock);
    g_schermi = ris;
    ReleaseSRWLockExclusive(&g_schermiLock);
    return TRUE;
}

static void IyacPezziDdc(IYAC_JSON *j)
{
    IYAC_SCHERMI ris;
    unsigned i;

    AcquireSRWLockShared(&g_schermiLock);
    ris = g_schermi;
    ReleaseSRWLockShared(&g_schermiLock);
    IyacJsonKey(j, "ddc");
    IyacJsonRaw(j, "[");
    for (i = 0; i < ris.n; i++) {
        IyacJsonItem(j);
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "modello"); IyacJsonStr(j, ris.s[i].modello, 7);
        IyacJsonKey(j, "modello_ddc"); IyacJsonUInt(j, ris.s[i].modelloDdc);
        IyacJsonKey(j, "controllore"); IyacJsonUInt(j, ris.s[i].controllore);
        IyacJsonRaw(j, "}");
    }
    IyacJsonRaw(j, "]");
}

void IyacPezziScrivi(IYAC_JSON *j, const BYTE *smbios, UINT len)
{
    IYAC_RAM ram[IYAC_PEZZI_RAM_MAX];
    int cpu[4] = { 0 }, uguale;
    unsigned i, n = smbios != NULL ? IyacSmbiosRam(smbios, len, ram, IYAC_PEZZI_RAM_MAX) : 0u;

    __cpuid(cpu, 1);
    uguale = smbios != NULL ? IyacSmbiosCpuUguale(smbios, len, (unsigned)cpu[0]) : -1;
    IyacJsonKey(j, "pezzi");
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "cpu_coerente"); if (uguale >= 0) IyacJsonBool(j, uguale == 1); else IyacJsonNull(j);
    IyacJsonKey(j, "ram");
    IyacJsonRaw(j, "[");
    for (i = 0; i < n; i++) {
        IyacJsonItem(j);
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "modello"); IyacJsonStr(j, ram[i].modello, IYAC_PEZZI_MODELLO_MAX - 1u);
        IyacJsonKey(j, "mb"); IyacJsonUInt(j, ram[i].mb);
        IyacPezziSeriale(j, "ram", ram[i].modello, ram[i].seriale);
        IyacJsonRaw(j, "}");
    }
    IyacJsonRaw(j, "]");
    IyacPezziMonitor(j);
    IyacPezziDdc(j);
    IyacJsonRaw(j, "}");
}

void IyacPezziContaore(IYAC_JSON *j, HANDLE disco)
{
    /* Richiesta: STORAGE_PROPERTY_QUERY con in coda STORAGE_PROTOCOL_SPECIFIC_DATA; la risposta porta il registro dopo i dati. */
    BYTE buf[FIELD_OFFSET(STORAGE_PROPERTY_QUERY, AdditionalParameters) + sizeof(STORAGE_PROTOCOL_SPECIFIC_DATA) + IYAC_NVME_SALUTE_BYTE + 64];
    STORAGE_PROPERTY_QUERY *q = (STORAGE_PROPERTY_QUERY *)buf;
    STORAGE_PROTOCOL_SPECIFIC_DATA *p = (STORAGE_PROTOCOL_SPECIFIC_DATA *)q->AdditionalParameters;
    const STORAGE_PROTOCOL_DATA_DESCRIPTOR *r = (const STORAGE_PROTOCOL_DATA_DESCRIPTOR *)buf;
    const size_t inizio = FIELD_OFFSET(STORAGE_PROTOCOL_DATA_DESCRIPTOR, ProtocolSpecificData);
    unsigned long long ore = 0, cicli = 0, scritti = 0;
    DWORD letti = 0;
    BOOL ok;

    ZeroMemory(buf, sizeof(buf));
    q->PropertyId = StorageDeviceProtocolSpecificProperty;
    q->QueryType = PropertyStandardQuery;
    p->ProtocolType = ProtocolTypeNvme;
    p->DataType = NVMeDataTypeLogPage;
    p->ProtocolDataRequestValue = 2;                                  /* SMART / Health Information */
    p->ProtocolDataRequestSubValue = 0;
    p->ProtocolDataOffset = sizeof(STORAGE_PROTOCOL_SPECIFIC_DATA);
    p->ProtocolDataLength = IYAC_NVME_SALUTE_BYTE;
    ok = DeviceIoControl(disco, IOCTL_STORAGE_QUERY_PROPERTY, buf, sizeof(buf), buf, sizeof(buf), &letti, NULL) &&
         letti >= sizeof(STORAGE_PROTOCOL_DATA_DESCRIPTOR) && r->ProtocolSpecificData.ProtocolDataLength >= IYAC_NVME_SALUTE_BYTE &&
         r->ProtocolSpecificData.ProtocolDataOffset <= sizeof(buf) - inizio - IYAC_NVME_SALUTE_BYTE &&
         inizio + r->ProtocolSpecificData.ProtocolDataOffset + IYAC_NVME_SALUTE_BYTE <= letti &&
         IyacNvmeSalute(buf + inizio + r->ProtocolSpecificData.ProtocolDataOffset, IYAC_NVME_SALUTE_BYTE, &ore, &cicli, &scritti);
    IyacJsonKey(j, "ore"); if (ok) IyacJsonUInt(j, ore); else IyacJsonNull(j);
    IyacJsonKey(j, "cicli"); if (ok) IyacJsonUInt(j, cicli); else IyacJsonNull(j);
    IyacJsonKey(j, "scritti"); if (ok) IyacJsonUInt(j, scritti); else IyacJsonNull(j);
}
