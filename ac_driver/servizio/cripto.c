/*
 * ac_driver/servizio/cripto.c
 * ===========================
 * Impronte SHA-256 (CNG), firma ECDSA P-256 dei rapporti con la chiave del torneo (D197: nasce a ogni SESSIONE, effimera, nel TPM
 * se c'è, altrimenti nel provider software, in memoria; mai su disco) e firma della sfida con il segreto della build.
 * Funzioni coperte: SPEC D.18, D165, D197.
 *
 * La parte privata non esce mai dal provider; nel rapporto va solo la parte pubblica.
 */
#include "iyac_servizio.h"

#include "iyac_build.h"

#define IYAC_KEY_NAME_VECCHIA L"iYokaiAC-firma-rapporti"   /* chiave fissa dell'AC3: si cancella, non si usa più */

BOOL IyacSha256(const void *data, size_t len, BYTE digest[32])
{
    if (len > (size_t)0xFFFFFFFFu) {
        return FALSE;
    }
    /* BCRYPT_SHA256_ALG_HANDLE: provider già aperto da Windows (Windows 10+). */
    return BCRYPT_SUCCESS(BCryptHash(BCRYPT_SHA256_ALG_HANDLE, NULL, 0, (PUCHAR)data, (ULONG)len, digest, 32));
}

static BOOL IyacFirmaEsportaPubblica(IYAC_FIRMA *f)
{
    BYTE blob[sizeof(BCRYPT_ECCKEY_BLOB) + 64];
    DWORD written = 0;
    BCRYPT_ECCKEY_BLOB *header = (BCRYPT_ECCKEY_BLOB *)blob;

    if (NCryptExportKey(f->key, 0, BCRYPT_ECCPUBLIC_BLOB, NULL, blob, sizeof(blob), &written, 0) != ERROR_SUCCESS) {
        return FALSE;
    }
    if (written != sizeof(blob) || header->dwMagic != BCRYPT_ECDSA_PUBLIC_P256_MAGIC || header->cbKey != 32) {
        return FALSE;
    }
    CopyMemory(f->publicKey, blob + sizeof(BCRYPT_ECCKEY_BLOB), 64);
    return TRUE;
}

/* La chiave della firma dei rapporti fissa dell'AC3 (fiducia al primo uso): D197 la toglie. Si cancella se c'è ancora. */
void IyacFirmaCancellaVecchia(void)
{
    static const LPCWSTR providers[2] = { MS_PLATFORM_CRYPTO_PROVIDER, MS_KEY_STORAGE_PROVIDER };
    int i;

    for (i = 0; i < 2; i++) {
        NCRYPT_PROV_HANDLE provider = 0;
        NCRYPT_KEY_HANDLE key = 0;
        if (NCryptOpenStorageProvider(&provider, providers[i], 0) != ERROR_SUCCESS) continue;
        if (NCryptOpenKey(provider, &key, IYAC_KEY_NAME_VECCHIA, 0, NCRYPT_MACHINE_KEY_FLAG | NCRYPT_SILENT_FLAG) == ERROR_SUCCESS) {
            NCryptDeleteKey(key, NCRYPT_SILENT_FLAG);   /* libera anche l'handle */
        }
        NCryptFreeObject(provider);
    }
}

/*
 * La chiave del torneo (D197): nasce adesso, effimera (nessun nome: NCrypt non la salva), nel TPM se c'è, altrimenti nel provider
 * software, in memoria. Muore con il processo o con IyacFirmaChiudi. Mai su disco, mai esportabile la parte privata.
 */
BOOL IyacFirmaNuova(IYAC_FIRMA *f)
{
    static const LPCWSTR providers[2] = { MS_PLATFORM_CRYPTO_PROVIDER, MS_KEY_STORAGE_PROVIDER };
    int i;

    if (IyacManomesso()) {   /* servizio manomesso: nessuna chiave nuova */
        SetLastError(IYAC_ERR_MANOMESSO);
        return FALSE;
    }
    IyacFirmaChiudi(f);
    for (i = 0; i < 2; i++) {
        SECURITY_STATUS st;
        if (NCryptOpenStorageProvider(&f->provider, providers[i], 0) != ERROR_SUCCESS) {
            f->provider = 0;
            continue;
        }
        st = NCryptCreatePersistedKey(f->provider, &f->key, NCRYPT_ECDSA_P256_ALGORITHM, NULL, 0, 0);
        if (st == ERROR_SUCCESS) {
            /* W1: mai esportabile (0 è anche il valore di partenza: lo si scrive perché nessuno lo cambi). */
            DWORD politica = 0;
            st = NCryptSetProperty(f->key, NCRYPT_EXPORT_POLICY_PROPERTY, (PBYTE)&politica, sizeof(politica), 0);
        }
        if (st == ERROR_SUCCESS) {
            st = NCryptFinalizeKey(f->key, NCRYPT_SILENT_FLAG);
        }
        if (st == ERROR_SUCCESS && IyacFirmaEsportaPubblica(f)) {
            f->tpm = (i == 0);
            f->ready = TRUE;
            return TRUE;
        }
        if (f->key != 0) {
            NCryptFreeObject(f->key);
            f->key = 0;
        }
        NCryptFreeObject(f->provider);
        f->provider = 0;
    }
    return FALSE;
}

/*
 * Firma di `data` con il segreto della build (iyac_build.h): si toglie la maschera in un buffer sullo stack, si importa la chiave
 * in CNG, si firma, si cancella tutto. FALSE se la build non ha un segreto (build di sviluppo).
 */
BOOL IyacBuildFirma(const BYTE *data, size_t len, BYTE signature[64])
{
    BYTE blob[sizeof(BCRYPT_ECCKEY_BLOB) + 96];
    BCRYPT_ECCKEY_BLOB *header = (BCRYPT_ECCKEY_BLOB *)blob;
    BCRYPT_KEY_HANDLE key = NULL;
    BCRYPT_ALG_HANDLE alg = NULL;
    BYTE digest[32];
    BYTE tutto = 0;
    ULONG written = 0;
    BOOL ok = FALSE;
    size_t i;

    ZeroMemory(signature, 64);
    if (IyacManomesso()) {   /* servizio manomesso: il segreto della build non firma più */
        SetLastError(IYAC_ERR_MANOMESSO);
        return FALSE;
    }
    for (i = 0; i < 96; i++) {
        blob[sizeof(BCRYPT_ECCKEY_BLOB) + i] = (BYTE)(IyacBuildSegreto[i] ^ IyacBuildMaschera[i]);
        tutto |= blob[sizeof(BCRYPT_ECCKEY_BLOB) + i];
    }
    if (tutto == 0 || !IyacSha256(data, len, digest)) {
        SecureZeroMemory(blob, sizeof(blob));
        return FALSE;
    }
    header->dwMagic = BCRYPT_ECDSA_PRIVATE_P256_MAGIC;
    header->cbKey = 32;
    if (BCRYPT_SUCCESS(BCryptOpenAlgorithmProvider(&alg, BCRYPT_ECDSA_P256_ALGORITHM, NULL, 0))) {
        if (BCRYPT_SUCCESS(BCryptImportKeyPair(alg, NULL, BCRYPT_ECCPRIVATE_BLOB, &key, blob, sizeof(blob), 0))) {
            ok = BCRYPT_SUCCESS(BCryptSignHash(key, NULL, digest, sizeof(digest), signature, 64, &written, 0)) && written == 64;
            BCryptDestroyKey(key);
        }
        BCryptCloseAlgorithmProvider(alg, 0);
    }
    SecureZeroMemory(blob, sizeof(blob));
    return ok;
}

BOOL IyacFirmaFirma(IYAC_FIRMA *f, const BYTE *data, size_t len, BYTE signature[64])
{
    BYTE digest[32];
    DWORD written = 0;

    ZeroMemory(signature, 64);
    if (!f->ready || !IyacSha256(data, len, digest)) {
        return FALSE;
    }
    if (NCryptSignHash(f->key, NULL, digest, sizeof(digest), signature, 64, &written, NCRYPT_SILENT_FLAG) != ERROR_SUCCESS) {
        return FALSE;
    }
    return written == 64;
}

void IyacFirmaChiudi(IYAC_FIRMA *f)
{
    if (f->key != 0) {
        NCryptFreeObject(f->key);
    }
    if (f->provider != 0) {
        NCryptFreeObject(f->provider);
    }
    ZeroMemory(f, sizeof(*f));
}
