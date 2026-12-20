/*
 * ac_driver/servizio/bios.c
 * =========================
 * Schede madri modificate (K2Mobo, D187 §7.1, AC6 voce 4): sezione `bios_impronta` del rapporto. Impronta SHA-256 degli
 * eventi del PCR0 nel log TCG (il codice del firmware misurato all'avvio, letto con TBS in sola lettura), modello della
 * scheda da SMBIOS tipo 2 e presenza di un mouse PS/2. Il server confronta l'impronta con gli altri PC che dichiarano la
 * stessa scheda e la stessa versione del BIOS, e il mouse PS/2 con quello che la scheda di solito espone.
 * Funzioni coperte: SPEC D.18, D187 (FIRMWARE_SMM.md 7.1).
 */
#include "iyac_servizio.h"
#include <setupapi.h>
#include <devguid.h>
#include <tbs.h>
#include "bios_analisi.h"

#define IYAC_BIOS_LOG_MAX      (4u * 1024u * 1024u)
#define IYAC_BIOS_PCR0_MAX     (IYAC_TCG_EVENTI_MAX * 68u)
#define IYAC_BIOS_MOUSE_MAX    64u
#define IYAC_BIOS_HWID_CHARS   1024u

typedef struct _IYAC_BIOS_TBS {
    UINT32 version;
    UINT32 flags;
} IYAC_BIOS_TBS;

/* Log TCG con TBS: stesse regole di tpm.c (solo lettura, tetto 4 MB). Il chiamante libera con HeapFree. */
static BYTE *IyacBiosLog(UINT32 *lunghezza)
{
    IYAC_BIOS_TBS params;
    TBS_HCONTEXT ctx = NULL;
    UINT32 size = 0;
    BYTE *log = NULL;

    *lunghezza = 0;
    params.version = 2;
    params.flags = 0x2u | 0x4u;
    if (Tbsi_Context_Create((const TBS_CONTEXT_PARAMS *)&params, &ctx) != TBS_SUCCESS) return NULL;
    if (Tbsi_Get_TCG_Log(ctx, NULL, &size) == TBS_SUCCESS && size > 0 && size <= IYAC_BIOS_LOG_MAX) {
        log = (BYTE *)HeapAlloc(GetProcessHeap(), 0, size);
        if (log != NULL) {
            UINT32 dato = size;
            if (Tbsi_Get_TCG_Log(ctx, log, &dato) == TBS_SUCCESS && dato <= size) {
                *lunghezza = dato;
            } else {
                HeapFree(GetProcessHeap(), 0, log);
                log = NULL;
            }
        }
    }
    Tbsip_Context_Close(ctx);
    return log;
}

/* Mouse PS/2 presenti (classe Mouse, ID hardware PNP0Fxx). -1 se SetupAPI non risponde. */
static int IyacBiosMousePs2(void)
{
    HDEVINFO set = SetupDiGetClassDevsW(&GUID_DEVCLASS_MOUSE, NULL, NULL, DIGCF_PRESENT);
    SP_DEVINFO_DATA info;
    DWORD i;
    int trovati = 0;

    if (set == INVALID_HANDLE_VALUE) return -1;
    info.cbSize = sizeof(info);
    for (i = 0; i < IYAC_BIOS_MOUSE_MAX && SetupDiEnumDeviceInfo(set, i, &info); i++) {
        WCHAR ids[IYAC_BIOS_HWID_CHARS];
        const WCHAR *p;
        ZeroMemory(ids, sizeof(ids));
        if (!SetupDiGetDeviceRegistryPropertyW(set, &info, SPDRP_HARDWAREID, NULL, (PBYTE)ids, sizeof(ids) - 2 * sizeof(WCHAR), NULL)) {
            continue;
        }
        for (p = ids; *p != 0 && p < ids + IYAC_BIOS_HWID_CHARS - 1; p += lstrlenW(p) + 1) {
            if (IyacHwidMousePs2((const unsigned short *)p)) {
                trovati++;
                break;
            }
        }
    }
    SetupDiDestroyDeviceInfoList(set);
    return trovati;
}

void IyacBiosScrivi(IYAC_JSON *j, const char **segnali, int *n, int max)
{
    UINT32 lunghezza = 0;
    BYTE *log = IyacBiosLog(&lunghezza);
    const BOOL logLetto = (log != NULL);   /* il puntatore si libera prima di scrivere il rapporto */
    BYTE *eventi = NULL;
    BYTE digest[32];
    IYAC_TCG_PCR0 pcr0;
    char produttore[IYAC_BIOS_TESTO_MAX], prodotto[IYAC_BIOS_TESTO_MAX];
    BOOL schedaOk = FALSE, impronta = FALSE;
    UINT size = GetSystemFirmwareTable('RSMB', 0, NULL, 0);
    int ps2 = IyacBiosMousePs2();

    ZeroMemory(&pcr0, sizeof(pcr0));
    if (log != NULL) {
        eventi = (BYTE *)HeapAlloc(GetProcessHeap(), 0, IYAC_BIOS_PCR0_MAX);
        if (eventi != NULL && IyacTcgPcr0(log, lunghezza, eventi, IYAC_BIOS_PCR0_MAX, &pcr0) && pcr0.eventi > 0 && !pcr0.troncato) {
            impronta = IyacSha256(eventi, pcr0.byte, digest);
        }
        if (eventi != NULL) HeapFree(GetProcessHeap(), 0, eventi);
        HeapFree(GetProcessHeap(), 0, log);
        log = NULL;
        if (!pcr0.letto && *n < max) segnali[(*n)++] = "bios_log_tcg_non_valido";
    }
    if (size > 8 && size <= 8u * 1024u * 1024u) {
        BYTE *buffer = (BYTE *)HeapAlloc(GetProcessHeap(), 0, size);
        if (buffer != NULL) {
            schedaOk = GetSystemFirmwareTable('RSMB', 0, buffer, size) == size &&
                       IyacSmbiosScheda(buffer + 8, size - 8, produttore, prodotto);
            HeapFree(GetProcessHeap(), 0, buffer);
        }
    }

    IyacJsonKey(j, "bios_impronta");
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "log_tcg_letto"); IyacJsonBool(j, logLetto);
    IyacJsonKey(j, "log_tcg_valido"); IyacJsonBool(j, pcr0.letto);
    IyacJsonKey(j, "algoritmo"); if (pcr0.letto) IyacJsonUInt(j, pcr0.algoritmo); else IyacJsonNull(j);
    IyacJsonKey(j, "eventi_pcr0"); IyacJsonUInt(j, pcr0.eventi);
    IyacJsonKey(j, "pcr0_sha256"); if (impronta) IyacJsonHex(j, digest, 32); else IyacJsonNull(j);
    IyacJsonKey(j, "scheda");
    if (schedaOk) {
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "produttore"); IyacJsonStr(j, produttore, IYAC_BIOS_TESTO_MAX);
        IyacJsonKey(j, "prodotto"); IyacJsonStr(j, prodotto, IYAC_BIOS_TESTO_MAX);
        IyacJsonRaw(j, "}");
    } else {
        IyacJsonNull(j);
    }
    IyacJsonKey(j, "mouse_ps2"); if (ps2 >= 0) IyacJsonBool(j, ps2 > 0); else IyacJsonNull(j);
    IyacJsonKey(j, "mouse_ps2_presenti"); IyacJsonUInt(j, ps2 > 0 ? (unsigned)ps2 : 0u);
    IyacJsonRaw(j, "}");
}
