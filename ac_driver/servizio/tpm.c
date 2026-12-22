/*
 * ac_driver/servizio/tpm.c
 * ========================
 * TPM nel rapporto (FIRMWARE_SMM.md 2.4, D205). Tutto in sola lettura, nessuna scrittura distruttiva sul TPM (niente clear,
 * niente cambio di owner, di autorizzazioni o di policy, niente NV scritta, niente chiavi rese persistenti):
 * - log TCG dall'avvio con TBS: lunghezza e SHA-256 (sezione firmware) e le impronte SHA-256 degli eventi dei PCR 0-7,
 *   che il server usa per rifare i PCR e confrontarli con la quote;
 * - costruttore, stringhe e versione del firmware con TPM2_GetCapability (unico comando mandato con Tbsip_Submit_Command);
 * - EK pubblico e certificato EK dal Platform Crypto Provider (NV del TPM o registro di Windows);
 * - una chiave di attestazione (AIK) EFFIMERA del Platform Crypto Provider, nata con la SESSIONE e mai salvata: la sua
 *   area pubblica (IdBinding) e l'EK pubblico vanno al server con la SESSIONE; il server risponde con MakeCredential e il
 *   comando ATTIVA la apre nel TPM (ActivateCredential: NCryptSetProperty della proprietà di attivazione sulla AIK, poi
 *   NCryptGetProperty del segreto). Solo il TPM con quell'EK, e solo per quella AIK, rende il segreto: così il server sa che
 *   la AIK è del TPM. Non tocca owner, autorizzazioni, policy né NV;
 * - la quote firmata dei PCR 0-7 (dichiarazione di piattaforma di NCryptCreateClaim) su H(nonce || H(corpo)): il nonce del
 *   rapporto e lo SHA-256 del testo del rapporto prima della sezione `tpm` (W1), così la quote vale solo per questo rapporto;
 * - la chiave del torneo nel TPM certificata dalla AIK della sessione (NCryptCreateClaim AUTHORITY_AND_SUBJECT, cioè
 *   TPM2_Certify, con il nonce del rapporto): `chiave_attestata`. Il server la dice «attestata» solo con la catena intera
 *   (EK verificato, AIK attivata, quote legata al corpo, chiave certificata); il segreto della build dice solo QUALE build.
 * Il server verifica firma della AIK attivata, nonce, PCR e catena dell'EK (core/anticheat/ac_tpm_logic.py). Sezione `tpm` del rapporto.
 * Funzioni coperte: SPEC D.18, D187, D205, D210 (W1).
 */
#include "iyac_servizio.h"
#include <tbs.h>
#include "tpm_analisi.h"

#define IYAC_TPM_LOG_MAX     (4u * 1024u * 1024u)
#define IYAC_TPM_BLOB_MAX    8192u      /* tetto per EK, certificato, IdBinding e dichiarazione */
#define IYAC_TPM_ATTIVAZIONE_MAX 1024u  /* credenziale di MakeCredential (TPM2B_ID_OBJECT + TPM2B_ENCRYPTED_SECRET) */
#define IYAC_TPM_SEGRETO_MAX 64u
#define IYAC_TPM_PCR_MASCHERA 0x000000FFu  /* PCR 0-7 */

/* Valori di ncrypt.h del Windows SDK (non tutti negli header di mingw). */
#ifndef NCRYPT_CLAIM_PLATFORM
#define NCRYPT_CLAIM_PLATFORM 0x00010000
#endif
#ifndef NCRYPTBUFFER_TPM_PLATFORM_CLAIM_PCR_MASK
#define NCRYPTBUFFER_TPM_PLATFORM_CLAIM_PCR_MASK 80
#endif
#ifndef NCRYPT_PCP_TPM12_IDACTIVATION_PROPERTY
#define NCRYPT_PCP_TPM12_IDACTIVATION_PROPERTY L"PCP_TPM12_IDACTIVATION"
#endif
#ifndef NCRYPTBUFFER_TPM_PLATFORM_CLAIM_NONCE
#define NCRYPTBUFFER_TPM_PLATFORM_CLAIM_NONCE 81
#endif
#ifndef NCRYPT_CLAIM_AUTHORITY_AND_SUBJECT
#define NCRYPT_CLAIM_AUTHORITY_AND_SUBJECT 0x00000003
#endif
#ifndef NCRYPTBUFFER_CLAIM_KEYATTESTATION_NONCE
#define NCRYPTBUFFER_CLAIM_KEYATTESTATION_NONCE 49
#endif

/* Passi che possono fallire (campo `errore`): 0 nessuno. */
#define IYAC_TPM_ERR_PROVIDER  1u
#define IYAC_TPM_ERR_AIK       2u
#define IYAC_TPM_ERR_LEGAME    3u
#define IYAC_TPM_ERR_QUOTE     4u
#define IYAC_TPM_ERR_NONCE     5u
#define IYAC_TPM_ERR_CHIAVE    6u   /* chiave del torneo non certificata dalla AIK (o non nel TPM) */

/* TBS_CONTEXT_PARAMS2: versione 2 con includeTpm20 (bit 2) e includeTpm12 (bit 1). */
typedef struct _IYAC_TBS_PARAMS2 {
    UINT32 version;
    UINT32 flags;
} IYAC_TBS_PARAMS2;

/* TPM_DEVICE_INFO di tbs.h (Windows 8+): si chiede con GetProcAddress per non dipendere dalla versione dell'header. */
typedef struct _IYAC_TPM_INFO {
    UINT32 structVersion;
    UINT32 tpmVersion;        /* 1 = TPM 1.2, 2 = TPM 2.0 */
    UINT32 tpmInterfaceType;  /* TPM_IFTYPE_*: 2 TrustZone, 3 hardware, 4 emulatore, 5 SPB */
    UINT32 tpmImpRevision;
} IYAC_TPM_INFO;
typedef TBS_RESULT (WINAPI *IYAC_TBS_INFO_FN)(UINT32, PVOID);

static SRWLOCK g_tpmLock = SRWLOCK_INIT;
static NCRYPT_PROV_HANDLE g_pcp = 0;
static NCRYPT_KEY_HANDLE g_aik = 0;

static TBS_HCONTEXT IyacTpmContesto(void)
{
    IYAC_TBS_PARAMS2 params;
    TBS_HCONTEXT ctx = NULL;

    params.version = 2;
    params.flags = 0x2u | 0x4u;
    return Tbsi_Context_Create((const TBS_CONTEXT_PARAMS *)&params, &ctx) == TBS_SUCCESS ? ctx : NULL;
}

/* Il log TCG (il chiamante libera con HeapFree), o NULL. */
static BYTE *IyacTpmLog(TBS_HCONTEXT ctx, UINT32 *lunghezza)
{
    UINT32 size = 0;
    BYTE *log;

    *lunghezza = 0;
    if (Tbsi_Get_TCG_Log(ctx, NULL, &size) != TBS_SUCCESS || size == 0 || size > IYAC_TPM_LOG_MAX) return NULL;
    log = (BYTE *)HeapAlloc(GetProcessHeap(), 0, size);
    if (log == NULL) return NULL;
    *lunghezza = size;
    if (Tbsi_Get_TCG_Log(ctx, log, lunghezza) != TBS_SUCCESS || *lunghezza > size) {
        HeapFree(GetProcessHeap(), 0, log);
        *lunghezza = 0;
        return NULL;
    }
    return log;
}

void IyacTpmLeggi(BOOL *presente, BOOL *letto, UINT32 *lunghezza, BYTE digest[32])
{
    TBS_HCONTEXT ctx = IyacTpmContesto();
    BYTE *log;

    *letto = FALSE;
    *lunghezza = 0;
    ZeroMemory(digest, 32);
    *presente = ctx != NULL;
    if (ctx == NULL) return;
    log = IyacTpmLog(ctx, lunghezza);
    if (log != NULL) {
        *letto = IyacSha256(log, *lunghezza, digest);
        HeapFree(GetProcessHeap(), 0, log);
    }
    if (!*letto) *lunghezza = 0;
    Tbsip_Context_Close(ctx);
}

static BOOL IyacTpmInfo(IYAC_TPM_INFO *info)
{
    HMODULE tbs = GetModuleHandleW(L"tbs.dll");
    IYAC_TBS_INFO_FN fn = tbs ? (IYAC_TBS_INFO_FN)(void *)GetProcAddress(tbs, "Tbsi_GetDeviceInfo") : NULL;

    ZeroMemory(info, sizeof(*info));
    return fn != NULL && fn(sizeof(*info), info) == TBS_SUCCESS;
}

/* Solo TPM2_GetCapability: nessun altro comando grezzo passa da qui. */
static BOOL IyacTpmProprietaLeggi(TBS_HCONTEXT ctx, IYAC_TPM_PROP *p)
{
    BYTE cmd[IYAC_TPM_CMD_PROPRIETA_BYTE], risposta[512];
    UINT32 n = sizeof(risposta);

    IyacTpmComandoProprieta(cmd);
    if (Tbsip_Submit_Command(ctx, TBS_COMMAND_LOCALITY_ZERO, TBS_COMMAND_PRIORITY_NORMAL, cmd, sizeof(cmd), risposta, &n) != TBS_SUCCESS) {
        ZeroMemory(p, sizeof(*p));
        return FALSE;
    }
    return IyacTpmProprieta(risposta, n, p);
}

/* Una proprietà del Platform Crypto Provider in un buffer nuovo (HeapFree), o NULL. */
static BYTE *IyacTpmPcp(NCRYPT_HANDLE h, LPCWSTR nome, DWORD *len)
{
    DWORD size = 0;
    BYTE *dati;

    *len = 0;
    if (NCryptGetProperty(h, nome, NULL, 0, &size, NCRYPT_SILENT_FLAG) != ERROR_SUCCESS || size == 0 || size > IYAC_TPM_BLOB_MAX) {
        return NULL;
    }
    dati = (BYTE *)HeapAlloc(GetProcessHeap(), 0, size);
    if (dati == NULL) return NULL;
    if (NCryptGetProperty(h, nome, dati, size, len, NCRYPT_SILENT_FLAG) != ERROR_SUCCESS || *len > size) {
        HeapFree(GetProcessHeap(), 0, dati);
        *len = 0;
        return NULL;
    }
    return dati;
}

/* La AIK effimera della sessione (nessun nome: il provider non la salva). Si tiene il lock. */
static SECURITY_STATUS IyacTpmAik(DWORD *passo)
{
    SECURITY_STATUS st;
    DWORD uso = NCRYPT_PCP_IDENTITY_KEY, bit = 2048;

    if (g_aik != 0) return ERROR_SUCCESS;
    if (IyacManomesso()) {   /* servizio manomesso: nessuna AIK nuova */
        *passo = IYAC_TPM_ERR_AIK;
        return ERROR_ACCESS_DENIED;
    }
    if (g_pcp == 0) {
        st = NCryptOpenStorageProvider(&g_pcp, MS_PLATFORM_CRYPTO_PROVIDER, 0);
        if (st != ERROR_SUCCESS) {
            g_pcp = 0;
            *passo = IYAC_TPM_ERR_PROVIDER;
            return st;
        }
    }
    *passo = IYAC_TPM_ERR_AIK;
    st = NCryptCreatePersistedKey(g_pcp, &g_aik, BCRYPT_RSA_ALGORITHM, NULL, 0, 0);
    if (st == ERROR_SUCCESS) st = NCryptSetProperty(g_aik, NCRYPT_PCP_KEY_USAGE_POLICY_PROPERTY, (PBYTE)&uso, sizeof(uso), 0);
    if (st == ERROR_SUCCESS) st = NCryptSetProperty(g_aik, NCRYPT_LENGTH_PROPERTY, (PBYTE)&bit, sizeof(bit), 0);
    if (st == ERROR_SUCCESS) st = NCryptFinalizeKey(g_aik, NCRYPT_SILENT_FLAG);
    if (st != ERROR_SUCCESS && g_aik != 0) {
        NCryptFreeObject(g_aik);
        g_aik = 0;
    }
    if (st == ERROR_SUCCESS) *passo = 0;
    return st;
}

static int IyacTpmCifra(char c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    return -1;
}

/* Quote dei PCR 0-7 su `qualifica` (32 byte): la dichiarazione di piattaforma (HeapFree), o NULL con `passo`/`stato`. */
static BYTE *IyacTpmQuote(const BYTE qualifica[32], DWORD *len, DWORD *passo, SECURITY_STATUS *stato)
{
    BYTE nonce[32], *dati = NULL;
    DWORD maschera = IYAC_TPM_PCR_MASCHERA, size = 0;
    NCryptBuffer buffer[2];
    NCryptBufferDesc desc;

    *len = 0;
    CopyMemory(nonce, qualifica, sizeof(nonce));
    buffer[0].cbBuffer = sizeof(maschera);
    buffer[0].BufferType = NCRYPTBUFFER_TPM_PLATFORM_CLAIM_PCR_MASK;
    buffer[0].pvBuffer = &maschera;
    buffer[1].cbBuffer = sizeof(nonce);
    buffer[1].BufferType = NCRYPTBUFFER_TPM_PLATFORM_CLAIM_NONCE;
    buffer[1].pvBuffer = nonce;
    desc.ulVersion = NCRYPTBUFFER_VERSION;
    desc.cBuffers = 2;
    desc.pBuffers = buffer;
    *passo = IYAC_TPM_ERR_QUOTE;
    *stato = NCryptCreateClaim(g_aik, 0, NCRYPT_CLAIM_PLATFORM, &desc, NULL, 0, &size, 0);
    if (*stato != ERROR_SUCCESS || size == 0 || size > IYAC_TPM_BLOB_MAX) return NULL;
    dati = (BYTE *)HeapAlloc(GetProcessHeap(), 0, size);
    if (dati == NULL) return NULL;
    *stato = NCryptCreateClaim(g_aik, 0, NCRYPT_CLAIM_PLATFORM, &desc, dati, size, len, 0);
    if (*stato != ERROR_SUCCESS || *len > size) {
        HeapFree(GetProcessHeap(), 0, dati);
        *len = 0;
        return NULL;
    }
    *passo = 0;
    return dati;
}

/*
 * W1: la chiave del torneo (nel TPM, non esportabile) certificata dalla AIK della sessione con il nonce del rapporto
 * (TPM2_Certify). La dichiarazione (HeapFree) o NULL. Si tiene il lock.
 */
static BYTE *IyacTpmChiaveCertifica(NCRYPT_KEY_HANDLE chiave, const BYTE nonceRapporto[32], DWORD *len)
{
    BYTE nonce[32], *dati = NULL;
    DWORD size = 0;
    NCryptBuffer buffer[1];
    NCryptBufferDesc desc;
    SECURITY_STATUS st;

    *len = 0;
    CopyMemory(nonce, nonceRapporto, sizeof(nonce));
    buffer[0].cbBuffer = sizeof(nonce);
    buffer[0].BufferType = NCRYPTBUFFER_CLAIM_KEYATTESTATION_NONCE;
    buffer[0].pvBuffer = nonce;
    desc.ulVersion = NCRYPTBUFFER_VERSION;
    desc.cBuffers = 1;
    desc.pBuffers = buffer;
    st = NCryptCreateClaim(chiave, g_aik, NCRYPT_CLAIM_AUTHORITY_AND_SUBJECT, &desc, NULL, 0, &size, 0);
    if (st != ERROR_SUCCESS || size == 0 || size > IYAC_TPM_BLOB_MAX) return NULL;
    dati = (BYTE *)HeapAlloc(GetProcessHeap(), 0, size);
    if (dati == NULL) return NULL;
    st = NCryptCreateClaim(chiave, g_aik, NCRYPT_CLAIM_AUTHORITY_AND_SUBJECT, &desc, dati, size, len, 0);
    if (st != ERROR_SUCCESS || *len > size || !IyacTpmChiaveAttestataValida(dati, *len)) {
        HeapFree(GetProcessHeap(), 0, dati);
        *len = 0;
        return NULL;
    }
    return dati;
}

static void IyacTpmBlob(IYAC_JSON *j, const char *chiave, const BYTE *dati, DWORD len)
{
    IyacJsonKey(j, chiave);
    if (dati != NULL && len > 0) IyacJsonHex(j, dati, len); else IyacJsonNull(j);
}

static void IyacTpmEventi(IYAC_JSON *j, TBS_HCONTEXT ctx)
{
    UINT32 lunghezza = 0;
    BYTE *log = IyacTpmLog(ctx, &lunghezza);
    IYAC_TCG_EVENTO *eventi = NULL;
    IYAC_TCG_PCR r;
    unsigned i;

    ZeroMemory(&r, sizeof(r));
    if (log != NULL) {
        eventi = (IYAC_TCG_EVENTO *)HeapAlloc(GetProcessHeap(), 0, IYAC_TPM_PCR_EVENTI_MAX * sizeof(IYAC_TCG_EVENTO));
        if (eventi != NULL) IyacTcgPcrSha256(log, lunghezza, eventi, IYAC_TPM_PCR_EVENTI_MAX, &r);
        HeapFree(GetProcessHeap(), 0, log);
    }
    IyacJsonKey(j, "log_algoritmo"); if (r.letto) IyacJsonUInt(j, 0x000Bu); else IyacJsonNull(j);
    IyacJsonKey(j, "log_localita"); if (r.letto) IyacJsonUInt(j, r.localita); else IyacJsonNull(j);
    IyacJsonKey(j, "log_troncato"); IyacJsonBool(j, r.troncato);
    IyacJsonKey(j, "log_eventi");
    IyacJsonRaw(j, "[");
    for (i = 0; eventi != NULL && i < r.eventi; i++) {
        IyacJsonItem(j);
        IyacJsonRaw(j, "{");
        IyacJsonKey(j, "pcr"); IyacJsonUInt(j, eventi[i].pcr);
        IyacJsonKey(j, "d"); IyacJsonHex(j, eventi[i].digest, 32);
        IyacJsonRaw(j, "}");
    }
    IyacJsonRaw(j, "]");
    if (eventi != NULL) HeapFree(GetProcessHeap(), 0, eventi);
}

void IyacTpmScrivi(IYAC_JSON *j, const char *nonceHex, const BYTE *corpo, const IYAC_FIRMA *firma)
{
    TBS_HCONTEXT ctx = IyacTpmContesto();
    IYAC_TPM_INFO info = {0};
    IYAC_TPM_PROP prop;
    BOOL haInfo = FALSE, haProp = FALSE, haQualifica = FALSE;
    BYTE *ek = NULL, *cert = NULL, *legame = NULL, *quote = NULL, *chiave = NULL;
    DWORD nEk = 0, nCert = 0, nLegame = 0, nQuote = 0, nChiave = 0, passo = 0;
    SECURITY_STATUS stato = ERROR_SUCCESS;
    BYTE dati[IYAC_TPM_QUALIFICA_BYTE], qualifica[32], vuoto[32];

    ZeroMemory(&prop, sizeof(prop));
    ZeroMemory(qualifica, sizeof(qualifica));
    ZeroMemory(vuoto, sizeof(vuoto));
    /* W1: H(nonce || H(corpo)); senza corpo (rapporto troppo grande) il nonce da solo, come prima: il server non la lega al corpo. */
    if (IyacTpmQualificaDati(nonceHex, corpo != NULL ? corpo : vuoto, dati)) {
        if (corpo != NULL) haQualifica = IyacSha256(dati, sizeof(dati), qualifica);
        else {
            CopyMemory(qualifica, dati, 32);
            haQualifica = TRUE;
        }
    }
    if (ctx != NULL) {
        haInfo = IyacTpmInfo(&info);
        haProp = IyacTpmProprietaLeggi(ctx, &prop);
        AcquireSRWLockExclusive(&g_tpmLock);
        stato = IyacTpmAik(&passo);
        if (g_pcp != 0) {
            ek = IyacTpmPcp(g_pcp, NCRYPT_PCP_EKPUB_PROPERTY, &nEk);
            cert = IyacTpmPcp(g_pcp, NCRYPT_PCP_EKNVCERT_PROPERTY, &nCert);
            if (cert == NULL) cert = IyacTpmPcp(g_pcp, NCRYPT_PCP_EKCERT_PROPERTY, &nCert);
        }
        if (stato == ERROR_SUCCESS) {
            legame = IyacTpmPcp(g_aik, NCRYPT_PCP_TPM12_IDBINDING_PROPERTY, &nLegame);
            if (legame == NULL) passo = IYAC_TPM_ERR_LEGAME;
            else if (!haQualifica) passo = IYAC_TPM_ERR_NONCE;
            else quote = IyacTpmQuote(qualifica, &nQuote, &passo, &stato);
            if (quote != NULL && firma != NULL && firma->ready && firma->tpm) {
                chiave = IyacTpmChiaveCertifica(firma->key, dati, &nChiave);   /* dati[0..31]: il nonce del rapporto */
                if (chiave == NULL) passo = IYAC_TPM_ERR_CHIAVE;
            }
        }
        ReleaseSRWLockExclusive(&g_tpmLock);
    }

    IyacJsonKey(j, "tpm");
    IyacJsonRaw(j, "{");
    IyacJsonKey(j, "presente"); IyacJsonBool(j, ctx != NULL);
    IyacJsonKey(j, "versione"); if (haInfo) IyacJsonUInt(j, info.tpmVersion); else IyacJsonNull(j);
    IyacJsonKey(j, "interfaccia"); if (haInfo) IyacJsonUInt(j, info.tpmInterfaceType); else IyacJsonNull(j);
    IyacJsonKey(j, "produttore"); if (haProp) IyacJsonUInt(j, prop.produttore); else IyacJsonNull(j);
    IyacJsonKey(j, "vendor"); if (haProp) IyacJsonStr(j, prop.vendor, 16); else IyacJsonNull(j);
    IyacJsonKey(j, "firmware"); if (haProp && prop.haFirmware) IyacJsonUInt(j, prop.firmware); else IyacJsonNull(j);
    IyacTpmBlob(j, "ek_pub", ek, nEk);
    IyacTpmBlob(j, "ek_certificato", cert, nCert);
    IyacTpmBlob(j, "aik", legame, nLegame);
    IyacTpmBlob(j, "dichiarazione", quote, nQuote);
    IyacTpmBlob(j, "chiave_attestata", chiave, nChiave);
    IyacJsonKey(j, "errore"); IyacJsonUInt(j, ctx != NULL ? passo : 0u);
    IyacJsonKey(j, "stato"); IyacJsonUInt(j, (DWORD)stato);
    if (ctx != NULL) {
        IyacTpmEventi(j, ctx);
    } else {
        IyacJsonKey(j, "log_troncato"); IyacJsonBool(j, FALSE);
        IyacJsonKey(j, "log_eventi"); IyacJsonRaw(j, "[]");
    }
    IyacJsonRaw(j, "}");

    if (ek != NULL) HeapFree(GetProcessHeap(), 0, ek);
    if (cert != NULL) HeapFree(GetProcessHeap(), 0, cert);
    if (legame != NULL) HeapFree(GetProcessHeap(), 0, legame);
    if (quote != NULL) HeapFree(GetProcessHeap(), 0, quote);
    if (chiave != NULL) HeapFree(GetProcessHeap(), 0, chiave);
    SecureZeroMemory(dati, sizeof(dati));
    if (ctx != NULL) Tbsip_Context_Close(ctx);
}

/* Nella risposta SESSIONE: la AIK nuova della sessione (IdBinding) e l'EK pubblico, da attivare col server. */
void IyacTpmSessione(IYAC_JSON *j)
{
    TBS_HCONTEXT ctx = IyacTpmContesto();
    BYTE *ek = NULL, *legame = NULL;
    DWORD nEk = 0, nLegame = 0, passo = 0;

    if (ctx != NULL) {
        Tbsip_Context_Close(ctx);
        AcquireSRWLockExclusive(&g_tpmLock);
        if (IyacTpmAik(&passo) == ERROR_SUCCESS) {
            legame = IyacTpmPcp(g_aik, NCRYPT_PCP_TPM12_IDBINDING_PROPERTY, &nLegame);
            ek = IyacTpmPcp(g_pcp, NCRYPT_PCP_EKPUB_PROPERTY, &nEk);
        }
        ReleaseSRWLockExclusive(&g_tpmLock);
    }
    IyacTpmBlob(j, "aik", legame, nLegame);
    IyacTpmBlob(j, "ek_pub", ek, nEk);
    if (ek != NULL) HeapFree(GetProcessHeap(), 0, ek);
    if (legame != NULL) HeapFree(GetProcessHeap(), 0, legame);
}

/* ATTIVA <credenziale esadecimale>: ActivateCredential sulla AIK della sessione; rende il segreto del server. */
BOOL IyacTpmAttivaComando(const char *arg, size_t len, IYAC_JSON *out)
{
    BYTE credenziale[IYAC_TPM_ATTIVAZIONE_MAX], segreto[IYAC_TPM_SEGRETO_MAX];
    char segretoHex[2 * IYAC_TPM_SEGRETO_MAX + 1];
    DWORD n = (DWORD)(len / 2u), avuti = 0, i;
    SECURITY_STATUS st;

    if (len < 8u || len % 2u != 0 || n > IYAC_TPM_ATTIVAZIONE_MAX) return FALSE;
    for (i = 0; i < n; i++) {
        int alto = IyacTpmCifra(arg[2 * i]), basso = IyacTpmCifra(arg[2 * i + 1]);
        if (alto < 0 || basso < 0) return FALSE;
        credenziale[i] = (BYTE)(alto * 16 + basso);
    }
    AcquireSRWLockExclusive(&g_tpmLock);
    if (g_aik == 0) {
        st = NTE_BAD_KEY;                         /* nessuna AIK: serve una SESSIONE prima */
    } else {
        st = NCryptSetProperty(g_aik, NCRYPT_PCP_TPM12_IDACTIVATION_PROPERTY, credenziale, n, 0);
        if (st == ERROR_SUCCESS) {
            st = NCryptGetProperty(g_aik, NCRYPT_PCP_TPM12_IDACTIVATION_PROPERTY, segreto, sizeof(segreto), &avuti, 0);
        }
    }
    ReleaseSRWLockExclusive(&g_tpmLock);
    SecureZeroMemory(credenziale, sizeof(credenziale));
    if (st != ERROR_SUCCESS || avuti == 0 || avuti > sizeof(segreto)) {
        IyacJsonRaw(out, "{\"attiva\":\"errore\",\"codice\":");
        IyacJsonUInt(out, st != ERROR_SUCCESS ? (DWORD)st : (DWORD)ERROR_INVALID_DATA);
        IyacJsonRaw(out, "}");
        return TRUE;
    }
    IyacHexEncode(segreto, avuti, segretoHex);
    IyacJsonRaw(out, "{");
    IyacJsonKey(out, "attiva"); IyacJsonStr(out, "ok", 4);
    IyacJsonKey(out, "segreto"); IyacJsonStr(out, segretoHex, sizeof(segretoHex));
    IyacJsonRaw(out, "}");
    SecureZeroMemory(segreto, sizeof(segreto));
    SecureZeroMemory(segretoHex, sizeof(segretoHex));
    return TRUE;
}

void IyacTpmChiudi(void)
{
    AcquireSRWLockExclusive(&g_tpmLock);
    if (g_aik != 0) NCryptFreeObject(g_aik);   /* effimera: liberarla basta, il TPM la scarica */
    if (g_pcp != 0) NCryptFreeObject(g_pcp);
    g_aik = 0;
    g_pcp = 0;
    ReleaseSRWLockExclusive(&g_tpmLock);
}
