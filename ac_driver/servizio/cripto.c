/*
 * ac_driver/servizio/cripto.c
 * ===========================
 * Impronte SHA-256 (CNG) e firma ECDSA P-256 dei rapporti con una chiave della macchina non
 * esportabile: nel TPM se c'è (Microsoft Platform Crypto Provider), altrimenti nel provider software.
 * Funzioni coperte: SPEC D.18, D165.
 *
 * La chiave non esce mai dal provider; nel rapporto va solo la parte pubblica.
 */
#include "iyac_servizio.h"

#define IYAC_KEY_NAME L"iYokaiAC-firma-rapporti"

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

BOOL IyacFirmaApri(IYAC_FIRMA *f)
{
    static const LPCWSTR providers[2] = { MS_PLATFORM_CRYPTO_PROVIDER, MS_KEY_STORAGE_PROVIDER };
    int i;

    ZeroMemory(f, sizeof(*f));
    for (i = 0; i < 2; i++) {
        SECURITY_STATUS st;
        if (NCryptOpenStorageProvider(&f->provider, providers[i], 0) != ERROR_SUCCESS) {
            f->provider = 0;
            continue;
        }
        st = NCryptOpenKey(f->provider, &f->key, IYAC_KEY_NAME, 0, NCRYPT_MACHINE_KEY_FLAG | NCRYPT_SILENT_FLAG);
        if (st == NTE_BAD_KEYSET) {
            /* Prima volta: chiave nuova, persistente, non esportabile (nessuna export policy impostata). */
            st = NCryptCreatePersistedKey(f->provider, &f->key, NCRYPT_ECDSA_P256_ALGORITHM, IYAC_KEY_NAME, 0,
                                          NCRYPT_MACHINE_KEY_FLAG);
            if (st == ERROR_SUCCESS) {
                st = NCryptFinalizeKey(f->key, NCRYPT_SILENT_FLAG);
            }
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
