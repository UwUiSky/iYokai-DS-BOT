/*
 * ac_driver/servizio/rapporto.c
 * =============================
 * Raccoglie i dati dal driver, li confronta con l'elenco firmato e scrive il rapporto JSON con i
 * segnali trovati. Il rapporto RIFERISCE: non blocca nulla, non decide nulla. Decidono i moderatori.
 * TPM (quote, EK) e HWID con le tracce dei cambi dopo l'installazione di Windows: tpm.c e hwid.c (D205, D205-bis).
 * Funzioni coperte: SPEC D.18, D165, D205.
 */
#include "iyac_servizio.h"
#include "smbios_analisi.h"
#include "autocontrollo_analisi.h"

/* Opzioni CODEINTEGRITY_OPTION_* (valori pubblici di Windows). */
#define IYAC_CI_TESTSIGN        0x00000002u
#define IYAC_CI_DEBUGMODE       0x00000080u
#define IYAC_CI_HVCI_KMCI       0x00000400u

#define IYAC_SIGNALS_MAX 128

typedef struct _IYAC_SEGNALI {
    const char *name[IYAC_SIGNALS_MAX];
    int count;
} IYAC_SEGNALI;

static void IyacSegnale(IYAC_SEGNALI *s, const char *name)
{
    int i;
    for (i = 0; i < s->count; i++) {
        if (strcmp(s->name[i], name) == 0) return;
    }
    if (s->count < IYAC_SIGNALS_MAX) {
        s->name[s->count++] = name;
    }
}

static void IyacJsonSegnali(IYAC_JSON *j, const IYAC_SEGNALI *s)
{
    int i;
    IyacJsonRaw(j, "[");
    for (i = 0; i < s->count; i++) {
        IyacJsonItem(j);
        IyacJsonStr(j, s->name[i], 64);
    }
    IyacJsonRaw(j, "]");
}

static USHORT IyacLe16(const BYTE *p) { return (USHORT)(p[0] | (p[1] << 8)); }
static ULONG IyacLe32(const BYTE *p) { return (ULONG)p[0] | ((ULONG)p[1] << 8) | ((ULONG)p[2] << 16) | ((ULONG)p[3] << 24); }

/* Cerca "VEN_xxxx" o "DEV_xxxx" nell'ID hardware. */
static BOOL IyacHwidField(const WCHAR *hwid, const WCHAR *tag, USHORT *value)
{
    const WCHAR *p = wcsstr(hwid, tag);
    int i;
    USHORT v = 0;
    if (p == NULL) return FALSE;
    p += 4;
    for (i = 0; i < 4; i++) {
        WCHAR c = p[i];
        int d;
        if (c >= L'0' && c <= L'9') d = c - L'0';
        else if (c >= L'A' && c <= L'F') d = c - L'A' + 10;
        else if (c >= L'a' && c <= L'f') d = c - L'a' + 10;
        else return FALSE;
        v = (USHORT)((v << 4) | d);
    }
    *value = v;
    return TRUE;
}

static void IyacScriviPci(IYAC_JSON *j, const IYAC_PCI_RECORD *r, const IYAC_ELENCO *e, IYAC_SEGNALI *global)
{
    IYAC_SEGNALI s;
    BOOL cfg = (r->Flags & IYAC_PCI_CONFIG_VALID) != 0 && r->ConfigLength >= 64;
    USHORT ven = 0, dev = 0, cmd = 0, subVen = 0, subDev = 0;
    BYTE base = 0, sub = 0, progIf = 0, rev = 0, headerType = 0;
    ULONG k;
    WCHAR hwid[IYAC_HWID_CHARS];

    ZeroMemory(&s, sizeof(s));
    CopyMemory(hwid, r->HardwareId, sizeof(hwid));
    hwid[IYAC_HWID_CHARS - 1] = L'\0';

    if (cfg) {
        ven = IyacLe16(&r->Config[0x00]);
        dev = IyacLe16(&r->Config[0x02]);
        cmd = IyacLe16(&r->Config[0x04]);
        rev = r->Config[0x08];
        progIf = r->Config[0x09];
        sub = r->Config[0x0A];
        base = r->Config[0x0B];
        headerType = (BYTE)(r->Config[0x0E] & 0x7F);
        if (headerType == 0) {
            subVen = IyacLe16(&r->Config[0x2C]);
            subDev = IyacLe16(&r->Config[0x2E]);
        }
    } else {
        IyacSegnale(&s, "config_non_leggibile");
        IyacHwidField(hwid, L"VEN_", &ven);
        IyacHwidField(hwid, L"DEV_", &dev);
    }

    /* Confronto con l'elenco firmato. */
    if (e->stato == IYAC_ELENCO_OK) {
        for (k = 0; k < e->nDev; k++) {
            if (e->dev[k].ven == ven && e->dev[k].dev == dev) {
                IyacSegnale(&s, "id_in_elenco_dma");
                IyacSegnale(global, "dispositivo_dma_noto");
                break;
            }
        }
        for (k = 0; k < e->nVen; k++) {
            if (e->ven[k].ven == ven) {
                IyacSegnale(&s, "produttore_fpga");
                break;
            }
        }
    }

    /* Controlli di coerenza. Sono indizi: ogni scheda vera può averne uno. */
    if ((r->Flags & IYAC_PCI_HAS_DRIVER) == 0 && !(cfg && base == 0x06)) {
        IyacSegnale(&s, "senza_driver");
    }
    if ((r->Flags & IYAC_PCI_PROBLEM_VALID) != 0 && r->ProblemCode != 0) {
        IyacSegnale(&s, "dispositivo_con_problema");
    }
    if (cfg && (r->Flags & IYAC_PCI_HWID_VALID) != 0) {
        USHORT hv = 0, hd = 0;
        if (IyacHwidField(hwid, L"VEN_", &hv) && IyacHwidField(hwid, L"DEV_", &hd) && (hv != ven || hd != dev)) {
            IyacSegnale(&s, "hwid_incoerente");
            IyacSegnale(global, "pci_incoerente");
        }
    }
    if (cfg && headerType == 0) {
        BOOL anyBar = FALSE;
        for (k = 0; k < 6; k++) {
            if (IyacLe32(&r->Config[0x10 + 4 * k]) != 0) anyBar = TRUE;
        }
        if (subVen == 0x0000 || subVen == 0xFFFF) {
            IyacSegnale(&s, "sottosistema_vuoto");
        }
        if ((cmd & 0x0004) != 0 && !anyBar) {
            IyacSegnale(&s, "bus_master_senza_bar");
        }
    }
    if (cfg && base == 0xFF) {
        IyacSegnale(&s, "classe_non_assegnata");
    }

    IyacJsonItem(j);
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "bus");
    if (r->Flags & IYAC_PCI_BUS_VALID) IyacJsonUInt(j, r->BusNumber); else IyacJsonNull(j);
    IyacJsonKey(j, "dispositivo");
    if (r->Flags & IYAC_PCI_ADDRESS_VALID) IyacJsonUInt(j, (r->Address >> 16) & 0xFFFF); else IyacJsonNull(j);
    IyacJsonKey(j, "funzione");
    if (r->Flags & IYAC_PCI_ADDRESS_VALID) IyacJsonUInt(j, r->Address & 0xFFFF); else IyacJsonNull(j);
    IyacJsonKey(j, "ven"); IyacJsonUInt(j, ven);
    IyacJsonKey(j, "dev"); IyacJsonUInt(j, dev);
    IyacJsonKey(j, "sub_ven"); IyacJsonUInt(j, subVen);
    IyacJsonKey(j, "sub_dev"); IyacJsonUInt(j, subDev);
    IyacJsonKey(j, "classe"); IyacJsonUInt(j, ((ULONG)base << 16) | ((ULONG)sub << 8) | progIf);
    IyacJsonKey(j, "rev"); IyacJsonUInt(j, rev);
    IyacJsonKey(j, "driver"); IyacJsonBool(j, (r->Flags & IYAC_PCI_HAS_DRIVER) != 0);
    IyacJsonKey(j, "problema");
    if (r->Flags & IYAC_PCI_PROBLEM_VALID) IyacJsonUInt(j, r->ProblemCode); else IyacJsonNull(j);
    IyacJsonKey(j, "hwid"); IyacJsonStrW(j, hwid, IYAC_HWID_CHARS);
    IyacJsonKey(j, "segnali"); IyacJsonSegnali(j, &s);
    IyacJsonRaw(j, "}");
}

static void IyacScriviPciTutti(IYAC_JSON *j, IYAC_DRIVER *d, const IYAC_ELENCO *e, IYAC_SEGNALI *global)
{
    IYAC_PCI_OUT *page = (IYAC_PCI_OUT *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(IYAC_PCI_OUT));
    IYAC_PAGE_IN in;
    ULONG start = 0;
    ULONG total = 0;
    ULONG i;
    BOOL ok = TRUE;

    IyacJsonKey(j, "pci");
    IyacJsonRaw(j, "[");
    while (page != NULL) {
        ZeroMemory(&in, sizeof(in));
        in.Header.Size = sizeof(in);
        in.Header.Version = IYAC_ABI_VERSION;
        in.StartIndex = start;
        if (!IyacDriverQuery(d, IOCTL_IYAC_ENUM_PCI, &in, sizeof(in), page, sizeof(*page)) ||
            page->Count > IYAC_PCI_PER_PAGE || page->StartIndex != start) {
            ok = FALSE;
            break;
        }
        total = page->Total;
        for (i = 0; i < page->Count; i++) {
            IyacScriviPci(j, &page->Records[i], e, global);
        }
        if (page->Count == 0 || start + page->Count >= page->Total || start + page->Count > IYAC_MAX_START_INDEX) {
            break;
        }
        start += page->Count;
    }
    IyacJsonRaw(j, "]");
    IyacJsonKey(j, "pci_totale"); IyacJsonUInt(j, total);
    IyacJsonKey(j, "pci_letto"); IyacJsonBool(j, ok && page != NULL);
    if (!ok || page == NULL) IyacSegnale(global, "pci_non_letto");
    if (page != NULL) HeapFree(GetProcessHeap(), 0, page);
}

/* Percorso di un modulo del kernel convertito in un percorso apribile dallo spazio utente. */
static BOOL IyacPercorsoModulo(const char *kernelPath, WCHAR *out, size_t outChars)
{
    WCHAR wide[IYAC_MODULE_PATH_CHARS];
    WCHAR drive[8];
    int n = MultiByteToWideChar(CP_ACP, 0, kernelPath, -1, wide, IYAC_MODULE_PATH_CHARS);
    if (n <= 1) return FALSE;
    wide[IYAC_MODULE_PATH_CHARS - 1] = L'\0';
    if (_wcsnicmp(wide, L"\\SystemRoot\\", 12) == 0 || _wcsnicmp(wide, L"\\??\\", 4) == 0 ||
        _wcsnicmp(wide, L"\\Device\\", 8) == 0) {
        return swprintf_s(out, outChars, L"\\\\?\\GLOBALROOT%s", wide) > 0;
    }
    if (wide[0] == L'\\') {
        if (GetEnvironmentVariableW(L"SystemDrive", drive, ARRAYSIZE(drive)) == 0) return FALSE;
        return swprintf_s(out, outChars, L"%s%s", drive, wide) > 0;
    }
    return FALSE;
}

static BOOL IyacSha256File(const WCHAR *path, BYTE digest[32])
{
    HANDLE file;
    BCRYPT_HASH_HANDLE hash = NULL;
    BYTE *buffer;
    DWORD got = 0;
    ULONGLONG total = 0;
    BOOL ok = FALSE;
    const DWORD chunk = 1024 * 1024;

    file = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL,
                       OPEN_EXISTING, FILE_FLAG_SEQUENTIAL_SCAN, NULL);
    if (file == INVALID_HANDLE_VALUE) return FALSE;
    buffer = (BYTE *)HeapAlloc(GetProcessHeap(), 0, chunk);
    if (buffer != NULL && BCRYPT_SUCCESS(BCryptCreateHash(BCRYPT_SHA256_ALG_HANDLE, &hash, NULL, 0, NULL, 0, 0))) {
        ok = TRUE;
        for (;;) {
            if (!ReadFile(file, buffer, chunk, &got, NULL)) { ok = FALSE; break; }
            if (got == 0) break;
            total += got;
            if (total > IYAC_MODULE_FILE_MAX || !BCRYPT_SUCCESS(BCryptHashData(hash, buffer, got, 0))) { ok = FALSE; break; }
        }
        if (ok) ok = BCRYPT_SUCCESS(BCryptFinishHash(hash, digest, 32, 0));
        BCryptDestroyHash(hash);
    }
    if (buffer != NULL) HeapFree(GetProcessHeap(), 0, buffer);
    CloseHandle(file);
    return ok;
}

static void IyacScriviModuli(IYAC_JSON *j, IYAC_DRIVER *d, const IYAC_ELENCO *e, IYAC_SEGNALI *global)
{
    IYAC_MODULE_OUT *page = (IYAC_MODULE_OUT *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(IYAC_MODULE_OUT));
    IYAC_PAGE_IN in;
    ULONG start = 0, total = 0, i, k;
    BOOL ok = TRUE;

    IyacJsonKey(j, "moduli");
    IyacJsonRaw(j, "[");
    while (page != NULL) {
        ZeroMemory(&in, sizeof(in));
        in.Header.Size = sizeof(in);
        in.Header.Version = IYAC_ABI_VERSION;
        in.StartIndex = start;
        if (!IyacDriverQuery(d, IOCTL_IYAC_ENUM_MODULES, &in, sizeof(in), page, sizeof(*page)) ||
            page->Count > IYAC_MODULE_PER_PAGE || page->StartIndex != start) {
            ok = FALSE;
            break;
        }
        total = page->Total;
        for (i = 0; i < page->Count; i++) {
            IYAC_MODULE_RECORD *m = &page->Records[i];
            WCHAR path[MAX_PATH + 64];
            BYTE digest[32];
            BOOL hashed;
            BOOL vulnerable = FALSE;

            m->FullPath[IYAC_MODULE_PATH_CHARS - 1] = '\0';
            hashed = IyacPercorsoModulo(m->FullPath, path, ARRAYSIZE(path)) && IyacSha256File(path, digest);
            if (hashed && e->stato == IYAC_ELENCO_OK) {
                for (k = 0; k < e->nDrv; k++) {
                    if (memcmp(e->drv[k].sha256, digest, 32) == 0) { vulnerable = TRUE; break; }
                }
            }
            if (vulnerable) IyacSegnale(global, "driver_vulnerabile_caricato");

            IyacJsonItem(j);
            IyacJsonRaw(j, "{");
            IyacJsonKey(j, "percorso"); IyacJsonStr(j, m->FullPath, IYAC_MODULE_PATH_CHARS);
            IyacJsonKey(j, "dimensione"); IyacJsonUInt(j, m->ImageSize);
            IyacJsonKey(j, "sha256"); if (hashed) IyacJsonHex(j, digest, 32); else IyacJsonNull(j);
            IyacJsonKey(j, "vulnerabile_noto"); IyacJsonBool(j, vulnerable);
            IyacJsonRaw(j, "}");
        }
        if (page->Count == 0 || start + page->Count >= page->Total || start + page->Count > IYAC_MAX_START_INDEX) {
            break;
        }
        start += page->Count;
    }
    IyacJsonRaw(j, "]");
    IyacJsonKey(j, "moduli_totale"); IyacJsonUInt(j, total);
    if (!ok || page == NULL) IyacSegnale(global, "moduli_non_letti");
    if (page != NULL) HeapFree(GetProcessHeap(), 0, page);
}

static void IyacFirmaAcpi(ULONG signature, char out[5])
{
    int i;
    for (i = 0; i < 4; i++) {
        char c = (char)((signature >> (8 * i)) & 0xFF);
        out[i] = (c >= 0x21 && c <= 0x7E && c != '"' && c != '\\') ? c : '?';
    }
    out[4] = '\0';
}

/* Impronta di SMBIOS vista dallo spazio utente, per confrontarla con quella del kernel. */
static BOOL IyacSmbiosUtente(BYTE digest[32])
{
    UINT size = GetSystemFirmwareTable('RSMB', 0, NULL, 0);
    BYTE *buffer;
    BOOL ok;
    if (size == 0 || size > 8u * 1024u * 1024u) return FALSE;
    buffer = (BYTE *)HeapAlloc(GetProcessHeap(), 0, size);
    if (buffer == NULL) return FALSE;
    ok = GetSystemFirmwareTable('RSMB', 0, buffer, size) == size && IyacSha256(buffer, size, digest);
    HeapFree(GetProcessHeap(), 0, buffer);
    return ok;
}

/* BIOS dalla struttura SMBIOS tipo 0 (testi ripuliti): serve a confrontarlo con l'elenco dei BIOS noti per scheda. */
static void IyacScriviBios(IYAC_JSON *j)
{
    UINT size = GetSystemFirmwareTable('RSMB', 0, NULL, 0);
    BYTE *buffer;
    IYAC_SMBIOS_BIOS bios;
    BOOL ok = FALSE;

    IyacJsonKey(j, "bios");
    if (size > 8 && size <= 8u * 1024u * 1024u && (buffer = (BYTE *)HeapAlloc(GetProcessHeap(), 0, size)) != NULL) {
        ok = GetSystemFirmwareTable('RSMB', 0, buffer, size) == size && IyacSmbiosTipo0(buffer + 8, size - 8, &bios);
        HeapFree(GetProcessHeap(), 0, buffer);
    }
    if (!ok) {
        IyacJsonNull(j);
        return;
    }
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "produttore"); IyacJsonStr(j, bios.produttore, IYAC_SMBIOS_TESTO_MAX);
    IyacJsonKey(j, "versione"); IyacJsonStr(j, bios.versione, IYAC_SMBIOS_TESTO_MAX);
    IyacJsonKey(j, "data"); IyacJsonStr(j, bios.data, IYAC_SMBIOS_TESTO_MAX);
    IyacJsonRaw(j, "}");
}

static void IyacScriviFirmware(IYAC_JSON *j, IYAC_DRIVER *d, IYAC_SEGNALI *global)
{
    IYAC_FIRMWARE_OUT *fw = (IYAC_FIRMWARE_OUT *)HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, sizeof(IYAC_FIRMWARE_OUT));
    BYTE userDigest[32];
    BOOL userOk;
    ULONG i, count;

    IyacJsonKey(j, "firmware");
    if (fw == NULL || !IyacDriverQuery(d, IOCTL_IYAC_GET_FIRMWARE, NULL, 0, fw, sizeof(*fw))) {
        IyacJsonNull(j);
        IyacSegnale(global, "firmware_non_letto");
        if (fw != NULL) HeapFree(GetProcessHeap(), 0, fw);
        return;
    }
    userOk = IyacSmbiosUtente(userDigest);

    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "smbios_sha256");
    if (fw->Flags & IYAC_FW_SMBIOS_VALID) IyacJsonHex(j, fw->SmbiosSha256, 32); else IyacJsonNull(j);
    IyacJsonKey(j, "smbios_lunghezza"); IyacJsonUInt(j, fw->SmbiosLength);
    IyacJsonKey(j, "smbios_utente_sha256");
    if (userOk) IyacJsonHex(j, userDigest, 32); else IyacJsonNull(j);
    IyacJsonKey(j, "smbios_coerente");
    if (userOk && (fw->Flags & IYAC_FW_SMBIOS_VALID)) {
        BOOL same = memcmp(userDigest, fw->SmbiosSha256, 32) == 0;
        IyacJsonBool(j, same);
        if (!same) IyacSegnale(global, "smbios_diverso_tra_kernel_e_utente");
    } else {
        IyacJsonNull(j);
    }
    IyacScriviBios(j);
    {
        BOOL tpmPresente, tpmLetto;
        UINT32 logLunghezza;
        BYTE logSha[32];
        IyacTpmLeggi(&tpmPresente, &tpmLetto, &logLunghezza, logSha);
        IyacJsonKey(j, "tpm_presente"); IyacJsonBool(j, tpmPresente);
        IyacJsonKey(j, "log_tcg_lunghezza"); if (tpmLetto) IyacJsonUInt(j, logLunghezza); else IyacJsonNull(j);
        IyacJsonKey(j, "log_tcg_sha256"); if (tpmLetto) IyacJsonHex(j, logSha, 32); else IyacJsonNull(j);
        if (!tpmPresente) IyacSegnale(global, "tpm_assente");
        else if (!tpmLetto) IyacSegnale(global, "log_tcg_non_letto");
    }
    IyacJsonKey(j, "dmar"); IyacJsonBool(j, (fw->Flags & IYAC_FW_DMAR_PRESENT) != 0);
    IyacJsonKey(j, "dmar_flag"); IyacJsonUInt(j, fw->DmarFlags);
    IyacJsonKey(j, "ivrs"); IyacJsonBool(j, (fw->Flags & IYAC_FW_IVRS_PRESENT) != 0);
    IyacJsonKey(j, "ivrs_info"); IyacJsonUInt(j, fw->IvrsInfo);
    IyacJsonKey(j, "acpi_totale"); IyacJsonUInt(j, fw->AcpiTotal);
    IyacJsonKey(j, "acpi");
    IyacJsonRaw(j, "[");
    count = (fw->AcpiCount <= IYAC_ACPI_MAX) ? fw->AcpiCount : IYAC_ACPI_MAX;
    for (i = 0; i < count; i++) {
        const IYAC_ACPI_RECORD *t = &fw->Tables[i];
        char sig[5];
        IyacFirmaAcpi(t->Signature, sig);
        IyacJsonItem(j);
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "firma"); IyacJsonStr(j, sig, 4);
        IyacJsonKey(j, "lunghezza"); IyacJsonUInt(j, t->Length);
        IyacJsonKey(j, "sha256"); if (t->Flags & IYAC_ACPI_HASHED) IyacJsonHex(j, t->Sha256, 32); else IyacJsonNull(j);
        IyacJsonKey(j, "doppia"); IyacJsonBool(j, (t->Flags & IYAC_ACPI_DUPLICATE) != 0);
        IyacJsonRaw(j, "}");
    }
    IyacJsonRaw(j, "]");
    IyacJsonRaw(j, "}");

    if ((fw->Flags & (IYAC_FW_DMAR_PRESENT | IYAC_FW_IVRS_PRESENT)) == 0 && (fw->Flags & IYAC_FW_ACPI_LIST_VALID)) {
        IyacSegnale(global, "iommu_non_dichiarato_dal_firmware");
    }
    HeapFree(GetProcessHeap(), 0, fw);
}

static void IyacScriviSistema(IYAC_JSON *j, IYAC_DRIVER *d, IYAC_SEGNALI *global)
{
    IYAC_SYSTEM_STATE_OUT st;
    DWORD startType = IyacDriverTipoAvvio();

    IyacJsonKey(j, "sistema");
    if (!IyacDriverQuery(d, IOCTL_IYAC_GET_SYSTEM_STATE, NULL, 0, &st, sizeof(st))) {
        IyacJsonNull(j);
        IyacSegnale(global, "sistema_non_letto");
        return;
    }
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "ci_opzioni");
    if (st.Valid & IYAC_STATE_CI_VALID) IyacJsonUInt(j, st.CodeIntegrityOptions); else IyacJsonNull(j);
    IyacJsonKey(j, "dma_kernel");
    if (st.Valid & IYAC_STATE_DMAGUARD_VALID) IyacJsonBool(j, st.DmaGuardPolicyEnabled != 0); else IyacJsonNull(j);
    IyacJsonKey(j, "secure_boot");
    if (st.Valid & IYAC_STATE_SECUREBOOT_VALID) IyacJsonBool(j, st.SecureBoot != 0); else IyacJsonNull(j);
    IyacJsonKey(j, "setup_mode");
    if (st.Valid & IYAC_STATE_SETUPMODE_VALID) IyacJsonBool(j, st.SetupMode != 0); else IyacJsonNull(j);
    IyacJsonKey(j, "debugger_kernel"); IyacJsonBool(j, st.KernelDebuggerEnabled != 0 || st.KernelDebuggerNotPresent == 0);
    IyacJsonKey(j, "driver_avvio"); IyacJsonUInt(j, startType);
    IyacJsonRaw(j, "}");

    if (st.Valid & IYAC_STATE_CI_VALID) {
        if (st.CodeIntegrityOptions & IYAC_CI_TESTSIGN) IyacSegnale(global, "test_signing_attivo");
        if (st.CodeIntegrityOptions & IYAC_CI_DEBUGMODE) IyacSegnale(global, "debug_di_avvio_attivo");
        if ((st.CodeIntegrityOptions & IYAC_CI_HVCI_KMCI) == 0) IyacSegnale(global, "hvci_spento");
    }
    if ((st.Valid & IYAC_STATE_DMAGUARD_VALID) && st.DmaGuardPolicyEnabled == 0) IyacSegnale(global, "protezione_dma_kernel_spenta");
    if ((st.Valid & IYAC_STATE_SECUREBOOT_VALID) && st.SecureBoot == 0) IyacSegnale(global, "secure_boot_spento");
    if ((st.Valid & IYAC_STATE_SECUREBOOT_VALID) == 0) IyacSegnale(global, "secure_boot_non_leggibile");
    if ((st.Valid & IYAC_STATE_SETUPMODE_VALID) && st.SetupMode != 0) IyacSegnale(global, "uefi_in_setup_mode");
    if (st.KernelDebuggerEnabled != 0 || st.KernelDebuggerNotPresent == 0) IyacSegnale(global, "debugger_kernel_attivo");
    /* Con un torneo aperto l'avvio con Windows è voluto (D188): il segnale vale solo fuori dal torneo. */
    if (startType != SERVICE_DEMAND_START && !IyacAvvioTorneoAperto()) IyacSegnale(global, "driver_non_a_richiesta");
}

/* Copertura dall'accensione (D188): il driver è partito con Windows? Il server accetta la sessione solo se sì. */
static void IyacScriviCopertura(IYAC_JSON *j, IYAC_DRIVER *d, IYAC_SEGNALI *global)
{
    IYAC_COPERTURA cop;

    IyacAvvioCopertura(d, &cop);
    IyacJsonKey(j, "copertura");
    IyacCoperturaJson(j, &cop);
    if (cop.torneoAperto && !cop.partitoConWindows) IyacSegnale(global, "copertura_avvio_assente");
}

/* Registro dall'avvio (D188): processi, immagini e moduli letti dal driver. */
static void IyacScriviRegistro(IYAC_JSON *j, IYAC_DRIVER *d, IYAC_SEGNALI *global)
{
    IYAC_EVENTI_STATO s;

    IyacEventiAggiorna(d);
    IyacJsonKey(j, "registro");
    IyacEventiScrivi(j, &s);
    if (!s.letto) {
        IyacSegnale(global, "registro_non_letto");
        return;
    }
    if (!s.attivo || !s.processi || !s.immagini) IyacSegnale(global, "registro_non_attivo");
    else if (!s.volumeSistema) IyacSegnale(global, "registro_senza_volume_sistema");   /* \SystemRoot non risolto dal driver */
    if (s.sovrascritti != 0 || s.mancanti != 0) IyacSegnale(global, "registro_eventi_persi");
    /* Con il driver partito con Windows il primo evento è dei primi secondi dall'accensione: lo conferma il registro. */
    if (IyacAvvioTorneoAperto() && (!s.primoEventoNoto || s.primoEventoMs > (ULONGLONG)IYAC_BOOT_ENTRO_SECONDI * 1000ull)) {
        IyacSegnale(global, "registro_non_dall_avvio");
    }
}

/* Coerenza PCI Express (D189) e sonde (D190). */
static void IyacScriviPcie(IYAC_JSON *j, IYAC_DRIVER *d, IYAC_SEGNALI *global)
{
    const char *nomi[IYAC_PCIE_SEGNALI_MAX];
    int n = 0, i;

    IyacPcieScrivi(j, d, nomi, &n, IYAC_PCIE_SEGNALI_MAX);
    for (i = 0; i < n; i++) IyacSegnale(global, nomi[i]);
}

/* Firmware e SMM (D187). */
static void IyacScriviSmm(IYAC_JSON *j, IYAC_SEGNALI *global)
{
    const char *nomi[IYAC_SMM_SEGNALI_MAX];
    int n = 0, i;

    IyacSmmScrivi(j, nomi, &n, IYAC_SMM_SEGNALI_MAX);
    for (i = 0; i < n; i++) IyacSegnale(global, nomi[i]);
}

/* Overlay nascosti (D188). */
static void IyacScriviOverlay(IYAC_JSON *j, IYAC_SEGNALI *global)
{
    const char *nomi[IYAC_OVERLAY_SEGNALI_MAX];
    int n = 0, i;

    IyacOverlayScrivi(j, nomi, &n, IYAC_OVERLAY_SEGNALI_MAX);
    for (i = 0; i < n; i++) IyacSegnale(global, nomi[i]);
}

/* Dispositivi di input e movimento (AC6). */
static void IyacScriviInput(IYAC_JSON *j, const IYAC_ELENCO *e, IYAC_SEGNALI *global)
{
    const char *nomi[IYAC_INPUT_SEGNALI_MAX];
    int n = 0, i;

    IyacInputScrivi(j, e, nomi, &n, IYAC_INPUT_SEGNALI_MAX);
    for (i = 0; i < n; i++) IyacSegnale(global, nomi[i]);
}

/* Errori dell'IOMMU e identità per i cloni (D190, AC6). */
static void IyacScriviDma(IYAC_JSON *j, IYAC_DRIVER *d, IYAC_SEGNALI *global)
{
    const char *nomi[IYAC_DMA_SEGNALI_MAX];
    int n = 0, i;

    IyacDmaScrivi(j, d, nomi, &n, IYAC_DMA_SEGNALI_MAX);
    for (i = 0; i < n; i++) IyacSegnale(global, nomi[i]);
}

/* Impronta del firmware e scheda madre (K2Mobo, AC6). */
static void IyacScriviBiosImpronta(IYAC_JSON *j, IYAC_SEGNALI *global)
{
    const char *nomi[IYAC_BIOS_SEGNALI_MAX];
    int n = 0, i;

    IyacBiosScrivi(j, nomi, &n, IYAC_BIOS_SEGNALI_MAX);
    for (i = 0; i < n; i++) IyacSegnale(global, nomi[i]);
}

static void IyacScriviIntegrita(IYAC_JSON *j, IYAC_DRIVER *d, IYAC_SEGNALI *global)
{
    IYAC_INTEGRITY_OUT in;

    IyacJsonKey(j, "integrita");
    if (!IyacDriverQuery(d, IOCTL_IYAC_GET_INTEGRITY, NULL, 0, &in, sizeof(in))) {
        IyacJsonNull(j);
        IyacSegnale(global, "integrita_non_letta");
        return;
    }
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "protezione_attiva"); IyacJsonBool(j, (in.Flags & IYAC_INT_PROTECTION_ACTIVE) != 0);
    IyacJsonKey(j, "ob_stato"); IyacJsonInt(j, in.ObStatus);
    IyacJsonKey(j, "aperture_processo_ridotte"); IyacJsonUInt(j, in.StrippedProcessOpens);
    IyacJsonKey(j, "aperture_thread_ridotte"); IyacJsonUInt(j, in.StrippedThreadOpens);
    IyacJsonKey(j, "ultimo_pid"); IyacJsonUInt(j, in.LastDeniedPid);
    IyacJsonRaw(j, "}");

    if ((in.Flags & IYAC_INT_PROTECTION_ACTIVE) == 0) IyacSegnale(global, "protezione_processo_non_attiva");
    if (in.StrippedProcessOpens != 0 || in.StrippedThreadOpens != 0) IyacSegnale(global, "tentativi_sul_processo_ac");
}

/* Variante del programma (D172): SHA-256 di iyac.sys (System32\\drivers) e del file del servizio, uno dopo l'altro.
 * Se uno dei due non si legge la variante manca (null) e il server la rifiuta nei tornei che le controllano. */
BOOL IyacVarianteCalcola(BYTE out[32])
{
    WCHAR path[MAX_PATH + 32];
    BYTE both[64];
    UINT n = GetSystemDirectoryW(path, MAX_PATH);

    if (n == 0 || n >= MAX_PATH || wcscat_s(path, ARRAYSIZE(path), L"\\drivers\\iyac.sys") != 0) return FALSE;
    if (!IyacSha256File(path, both)) return FALSE;
    n = GetModuleFileNameW(NULL, path, MAX_PATH);
    if (n == 0 || n >= MAX_PATH || !IyacSha256File(path, both + 32)) return FALSE;
    return IyacSha256(both, sizeof(both), out);
}

BOOL IyacRapportoCostruisci(IYAC_DRIVER *d, const IYAC_ELENCO *e, const char *nonceHex, const IYAC_FIRMA *firma, IYAC_JSON *out)
{
    IYAC_SEGNALI global;
    FILETIME ft;
    ULARGE_INTEGER t;

    ZeroMemory(&global, sizeof(global));
    GetSystemTimeAsFileTime(&ft);
    t.LowPart = ft.dwLowDateTime;
    t.HighPart = ft.dwHighDateTime;

    IyacJsonRaw(out, "{");
    IyacJsonKey(out, "versione"); IyacJsonUInt(out, 1);
    IyacJsonKey(out, "nonce"); IyacJsonStr(out, nonceHex, IYAC_NONCE_HEX_CHARS);
    IyacJsonKey(out, "ora_unix"); IyacJsonUInt(out, (t.QuadPart - 116444736000000000ull) / 10000000ull);
    IyacJsonKey(out, "driver");
    IyacJsonRaw(out, "{");
    IyacJsonKey(out, "versione");
    {
        char v[40];
        sprintf_s(v, sizeof(v), "%lu.%lu.%lu", d->version.Major, d->version.Minor, d->version.Patch);
        IyacJsonStr(out, v, sizeof(v));
    }
    IyacJsonKey(out, "abi"); IyacJsonUInt(out, d->version.AbiVersion);
    IyacJsonKey(out, "variante");
    {
        BYTE variante[32];
        if (IyacVarianteCalcola(variante)) IyacJsonHex(out, variante, 32); else IyacJsonNull(out);
    }
    IyacJsonRaw(out, "}");

    IyacScriviSistema(out, d, &global);
    IyacScriviCopertura(out, d, &global);
    IyacScriviRegistro(out, d, &global);
    IyacScriviIntegrita(out, d, &global);
    IyacScriviFirmware(out, d, &global);
    IyacScriviPciTutti(out, d, e, &global);
    IyacScriviPcie(out, d, &global);
    IyacScriviSmm(out, &global);
    IyacScriviOverlay(out, &global);
    IyacScriviInput(out, e, &global);
    IyacScriviDma(out, d, &global);
    IyacScriviBiosImpronta(out, &global);
    {
        /* W1: la quote copre il testo scritto fin qui (il server lo rifà fino a `,"tpm":{"presente":`). */
        BYTE corpo[32];
        BOOL haCorpo = !out->overflow && IyacSha256(out->data, out->len, corpo);
        IyacTpmScrivi(out, nonceHex, haCorpo ? corpo : NULL, firma);
    }
    IyacHwidScrivi(out);
    IyacScriviModuli(out, d, e, &global);

    IyacJsonKey(out, "elenco");
    IyacJsonRaw(out, "{");
    IyacJsonKey(out, "stato"); IyacJsonStr(out, IyacElencoStatoTesto(e->stato), 32);
    IyacJsonKey(out, "data"); if (e->stato == IYAC_ELENCO_OK) IyacJsonStr(out, e->data, 10); else IyacJsonNull(out);
    IyacJsonKey(out, "sha256"); if (e->stato != IYAC_ELENCO_ASSENTE) IyacJsonHex(out, e->sha256, 32); else IyacJsonNull(out);
    IyacJsonRaw(out, "}");
    if (e->stato != IYAC_ELENCO_OK) IyacSegnale(&global, "elenco_non_valido");

    {
        /* Anti-manomissione: se il servizio ha trovato una manomissione di sé stesso il rapporto lo dice come gli altri segnali. */
        const char *mano[IYAC_MANO_SEGNALI_MAX];
        int nm = IyacManomissioneSegnali(mano, IYAC_MANO_SEGNALI_MAX), im;
        for (im = 0; im < nm; im++) IyacSegnale(&global, mano[im]);
    }

    IyacJsonKey(out, "segnali");
    IyacJsonSegnali(out, &global);
    IyacJsonRaw(out, "}");

    if (out->overflow) {
        /* Rapporto troppo grande: si manda un rapporto minimo e valido che lo dice. */
        out->len = 0;
        out->overflow = FALSE;
        out->data[0] = '\0';
        IyacJsonRaw(out, "{");
        IyacJsonKey(out, "versione"); IyacJsonUInt(out, 1);
        IyacJsonKey(out, "nonce"); IyacJsonStr(out, nonceHex, IYAC_NONCE_HEX_CHARS);
        IyacJsonKey(out, "errore"); IyacJsonStr(out, "rapporto_troppo_grande", 32);
        IyacJsonRaw(out, "}");
    }
    return !out->overflow;
}
