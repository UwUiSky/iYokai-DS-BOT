/*
 * ac_driver/servizio/tpm.c
 * ========================
 * Avvio misurato (FIRMWARE_SMM.md 2.4): il log TCG che Windows tiene dall'avvio, letto con TBS (sola lettura).
 * Nel rapporto vanno solo lunghezza e SHA-256 del log: il server li confronta con quelli attesi per la scheda.
 * La quote firmata del TPM non si chiede (serve una chiave del TPM e un nonce: resta da fare, vedi VERIFICA_SICUREZZA 10.5).
 * Funzioni coperte: SPEC D.18, D187.
 */
#include "iyac_servizio.h"
#include <tbs.h>

#define IYAC_TPM_LOG_MAX (4u * 1024u * 1024u)

/* TBS_CONTEXT_PARAMS2: versione 2 con includeTpm20 (bit 2) e includeTpm12 (bit 1). */
typedef struct _IYAC_TBS_PARAMS2 {
    UINT32 version;
    UINT32 flags;
} IYAC_TBS_PARAMS2;

void IyacTpmLeggi(BOOL *presente, BOOL *letto, UINT32 *lunghezza, BYTE digest[32])
{
    IYAC_TBS_PARAMS2 params;
    TBS_HCONTEXT ctx = NULL;
    UINT32 size = 0;
    BYTE *log = NULL;

    *presente = FALSE;
    *letto = FALSE;
    *lunghezza = 0;
    ZeroMemory(digest, 32);
    params.version = 2;
    params.flags = 0x2u | 0x4u;
    *presente = Tbsi_Context_Create((const TBS_CONTEXT_PARAMS *)&params, &ctx) == TBS_SUCCESS;
    if (!*presente) return;
    if (Tbsi_Get_TCG_Log(ctx, NULL, &size) == TBS_SUCCESS && size > 0 && size <= IYAC_TPM_LOG_MAX) {
        log = (BYTE *)HeapAlloc(GetProcessHeap(), 0, size);
        if (log != NULL) {
            UINT32 dato = size;
            if (Tbsi_Get_TCG_Log(ctx, log, &dato) == TBS_SUCCESS && dato <= size && IyacSha256(log, dato, digest)) {
                *letto = TRUE;
                *lunghezza = dato;
            }
            HeapFree(GetProcessHeap(), 0, log);
        }
    }
    Tbsip_Context_Close(ctx);
}
