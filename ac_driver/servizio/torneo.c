/*
 * ac_driver/servizio/torneo.c
 * ===========================
 * «Torneo aperto» e le azioni pericolose durante il torneo le decide il server, non la pipe (D210). Il servizio dà una sfida
 * monouso (TORNEO sfida); il server firma con la sua chiave (ECDSA P-256) un messaggio con azione, torneo, build, sessione,
 * scadenza e quella sfida; il servizio lo accetta una volta sola. La chiave del server qui sotto è pubblica, non un segreto.
 * Formato e controlli puri in torneo_analisi.c.
 * Funzioni coperte: SPEC D.18, D210.
 */
#include "iyac_servizio.h"
#include "iyac_build.h"
#include "torneo_analisi.h"

/*
 * Chiave pubblica del server per i messaggi del torneo (X || Y, P-256). Tutta a zero = non configurata: nessun torneo si apre
 * e nessuna autorizzazione vale (IYAC_ERR_CHIAVE_TORNEO). L'owner la genera con `python strumenti/torneo_chiavi.py` e la
 * incolla qui; la parte privata va solo nel .env del server (AC_TORNEO_CHIAVE).
 */
static const BYTE IyacTorneoChiave[64] = { 0 };

static SRWLOCK g_variante = SRWLOCK_INIT;
static BOOL g_varianteNota;
static BYTE g_varianteBuild[32];

static unsigned long long IyacTorneoOraUnix(void)
{
    FILETIME ft;
    ULARGE_INTEGER u;
    GetSystemTimeAsFileTime(&ft);
    u.LowPart = ft.dwLowDateTime;
    u.HighPart = ft.dwHighDateTime;
    return (u.QuadPart - 116444736000000000ull) / 10000000ull;
}

static BOOL IyacTorneoChiaveConfigurata(void)
{
    BYTE tutto = 0;
    size_t i;
    for (i = 0; i < sizeof(IyacTorneoChiave); i++) tutto |= IyacTorneoChiave[i];
    return tutto != 0;
}

BOOL IyacTorneoVariante(BYTE out[32])
{
    BOOL ok;
    AcquireSRWLockExclusive(&g_variante);
    if (!g_varianteNota) {
        g_varianteNota = IyacVarianteCalcola(g_varianteBuild);
    }
    ok = g_varianteNota;
    if (ok) CopyMemory(out, g_varianteBuild, 32);
    ReleaseSRWLockExclusive(&g_variante);
    if (!ok) ZeroMemory(out, 32);
    return ok;
}

/* SHA-256 della chiave del torneo del servizio, 32 zeri se non c'è. */
static void IyacTorneoSessione(const IYAC_CONTESTO *c, BYTE out[32])
{
    ZeroMemory(out, 32);
    if (c->firma.ready && !IyacSha256(c->firma.publicKey, 64, out)) {
        ZeroMemory(out, 32);
    }
}

static BOOL IyacTorneoFirmaValida(const char *testo, const IYAC_TORNEO_MSG *m)
{
    BCRYPT_ALG_HANDLE alg = NULL;
    BCRYPT_KEY_HANDLE key = NULL;
    BYTE blob[sizeof(BCRYPT_ECCKEY_BLOB) + 64];
    BCRYPT_ECCKEY_BLOB *header = (BCRYPT_ECCKEY_BLOB *)blob;
    BYTE digest[32];
    BYTE firma[64];
    BOOL ok = FALSE;

    if (!IyacTorneoChiaveConfigurata() || !IyacSha256(testo, m->lunghezzaFirmata, digest)) {
        return FALSE;
    }
    header->dwMagic = BCRYPT_ECDSA_PUBLIC_P256_MAGIC;
    header->cbKey = 32;
    CopyMemory(blob + sizeof(BCRYPT_ECCKEY_BLOB), IyacTorneoChiave, 64);
    CopyMemory(firma, m->firma, 64);
    if (BCRYPT_SUCCESS(BCryptOpenAlgorithmProvider(&alg, BCRYPT_ECDSA_P256_ALGORITHM, NULL, 0)) &&
        BCRYPT_SUCCESS(BCryptImportKeyPair(alg, NULL, BCRYPT_ECCPUBLIC_BLOB, &key, blob, sizeof(blob), 0))) {
        ok = BCRYPT_SUCCESS(BCryptVerifySignature(key, NULL, digest, sizeof(digest), firma, sizeof(firma), 0));
    }
    if (key != NULL) BCryptDestroyKey(key);
    if (alg != NULL) BCryptCloseAlgorithmProvider(alg, 0);
    return ok;
}

BOOL IyacTorneoSfida(IYAC_CONTESTO *c, IYAC_JSON *out)
{
    BYTE build[32];
    BYTE sessione[32];
    BOOL buildNota;

    if (!BCRYPT_SUCCESS(BCryptGenRandom(NULL, c->sfidaTorneo, sizeof(c->sfidaTorneo), BCRYPT_USE_SYSTEM_PREFERRED_RNG))) {
        c->sfidaValida = FALSE;
        IyacJsonRaw(out, "{\"errore\":\"sfida_non_disponibile\"}");
        return TRUE;
    }
    c->sfidaValida = TRUE;
    c->sfidaTick = GetTickCount64();
    buildNota = IyacTorneoVariante(build);
    IyacTorneoSessione(c, sessione);
    IyacJsonRaw(out, "{");
    IyacJsonKey(out, "torneo"); IyacJsonStr(out, "sfida", 8);
    IyacJsonKey(out, "sfida"); IyacJsonHex(out, c->sfidaTorneo, 32);
    IyacJsonKey(out, "build");
    if (buildNota) IyacJsonHex(out, build, 32); else IyacJsonNull(out);
    IyacJsonKey(out, "sessione"); IyacJsonHex(out, sessione, 32);
    IyacJsonKey(out, "chiave_server"); IyacJsonBool(out, IyacTorneoChiaveConfigurata());
    IyacJsonRaw(out, "}");
    return TRUE;
}

DWORD IyacTorneoAutorizza(IYAC_CONTESTO *c, const char *testo, size_t len, int azione, unsigned long long *scadenza)
{
    IYAC_TORNEO_MSG m;
    BYTE sfida[32];
    BYTE build[32];
    BYTE sessione[32];
    BOOL sfidaViva;

    /* La sfida si consuma a ogni tentativo, riuscito o no: un messaggio vale una volta sola e non si prova a ripetizione. */
    sfidaViva = c->sfidaValida && GetTickCount64() - c->sfidaTick <= IYAC_SFIDA_TORNEO_MS;
    CopyMemory(sfida, c->sfidaTorneo, sizeof(sfida));
    c->sfidaValida = FALSE;
    SecureZeroMemory(c->sfidaTorneo, sizeof(c->sfidaTorneo));
    if (scadenza != NULL) *scadenza = 0;

    if (!IyacTorneoChiaveConfigurata()) return IYAC_ERR_CHIAVE_TORNEO;
    if (testo == NULL || !sfidaViva || !IyacTorneoLeggi(testo, len, &m)) return IYAC_ERR_NON_AUTORIZZATO;
    if (!IyacTorneoVariante(build)) return IYAC_ERR_NON_AUTORIZZATO;
    IyacTorneoSessione(c, sessione);
    if (IyacTorneoControlla(&m, azione, IYAC_BUILD_TORNEO, build, sessione, sfida, IyacTorneoOraUnix()) != IYAC_TORNEO_OK) {
        return IYAC_ERR_NON_AUTORIZZATO;
    }
    if (!IyacTorneoFirmaValida(testo, &m)) return IYAC_ERR_NON_AUTORIZZATO;
    if (scadenza != NULL) *scadenza = m.scadenza;
    return 0;
}

BOOL IyacTorneoAperturaValida(const BYTE *testo, size_t len, unsigned long long scadenza)
{
    IYAC_TORNEO_MSG m;
    BYTE build[32];

    if (testo == NULL || !IyacTorneoLeggi((const char *)testo, len, &m) || m.scadenza != scadenza) return FALSE;
    if (!IyacTorneoVariante(build)) return FALSE;
    /* Dopo un riavvio la sfida e la chiave della sessione di allora non ci sono più: contano firma, torneo, build e scadenza. */
    if (IyacTorneoControlla(&m, IYAC_AZ_APRI, IYAC_BUILD_TORNEO, build, m.sessione, NULL, IyacTorneoOraUnix()) != IYAC_TORNEO_OK) {
        return FALSE;
    }
    return IyacTorneoFirmaValida((const char *)testo, &m);
}
