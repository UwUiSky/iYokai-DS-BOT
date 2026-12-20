/*
 * ac_driver/servizio/elenco.c
 * ===========================
 * Elenco firmato dei dispositivi da DMA, dei produttori di FPGA e dei driver vulnerabili noti.
 * Prima si controlla la firma (ECDSA P-256 su SHA-256), poi si legge il testo con regole strette:
 * un solo errore e l'elenco intero è scartato. Formato in docs/PROGETTO.md, costruttore in strumenti/elenco.py.
 * W4: un elenco firmato più vecchio di quello in uso o del più nuovo mai visto (data in HKLM) si rifiuta e resta quello di prima,
 * così nessuno rimanda un elenco vecchio senza la propria scheda DMA o il proprio driver vulnerabile.
 * Funzioni coperte: SPEC D.18, D165.
 */
#include "iyac_servizio.h"

/*
 * Chiave pubblica dell'elenco (X || Y, P-256). È pubblica, non è un segreto.
 * Tutta a zero = non configurata: l'elenco viene ignorato e il rapporto lo dice.
 * L'owner la genera con `python strumenti/elenco.py chiavi` e la incolla qui prima di firmare il driver.
 */
static const BYTE IyacElencoChiave[64] = { 0 };

#define IYAC_ELENCO_LINE_MAX 200u
#define IYAC_ELENCO_HEADER   "IYAC-ELENCO 1"
#define IYAC_FIRMA_PREFIX    "firma "

const char *IyacElencoStatoTesto(IYAC_ELENCO_STATO stato)
{
    switch (stato) {
    case IYAC_ELENCO_OK: return "ok";
    case IYAC_ELENCO_CHIAVE_NON_CONFIGURATA: return "chiave_non_configurata";
    case IYAC_ELENCO_FIRMA_NON_VALIDA: return "firma_non_valida";
    case IYAC_ELENCO_FORMATO_NON_VALIDO: return "formato_non_valido";
    case IYAC_ELENCO_VECCHIO: return "vecchio";
    default: return "assente";
    }
}

static int IyacHexValue(char c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

/* Esattamente `count` byte in esadecimale (2*count caratteri), niente di più. */
static BOOL IyacHexDecode(const char *text, size_t textLen, BYTE *out, size_t count)
{
    size_t i;
    if (textLen != 2 * count) {
        return FALSE;
    }
    for (i = 0; i < count; i++) {
        int hi = IyacHexValue(text[2 * i]);
        int lo = IyacHexValue(text[2 * i + 1]);
        if (hi < 0 || lo < 0) {
            return FALSE;
        }
        out[i] = (BYTE)((hi << 4) | lo);
    }
    return TRUE;
}

static BOOL IyacHex16(const char *text, size_t textLen, USHORT *value)
{
    BYTE b[2];
    if (!IyacHexDecode(text, textLen, b, 2)) {
        return FALSE;
    }
    *value = (USHORT)((b[0] << 8) | b[1]);
    return TRUE;
}

static BOOL IyacLabel(const char *text, size_t textLen, char out[IYAC_LABEL_MAX + 1])
{
    size_t i;
    if (textLen == 0 || textLen > IYAC_LABEL_MAX) {
        return FALSE;
    }
    for (i = 0; i < textLen; i++) {
        char c = text[i];
        if (!((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_' || c == '-')) {
            return FALSE;
        }
        out[i] = c;
    }
    out[textLen] = '\0';
    return TRUE;
}

static BOOL IyacVerificaFirma(const BYTE *data, size_t len, const BYTE signature[64])
{
    BCRYPT_ALG_HANDLE alg = NULL;
    BCRYPT_KEY_HANDLE key = NULL;
    BYTE blob[sizeof(BCRYPT_ECCKEY_BLOB) + 64];
    BCRYPT_ECCKEY_BLOB *header = (BCRYPT_ECCKEY_BLOB *)blob;
    BYTE digest[32];
    BOOL ok = FALSE;

    if (!IyacSha256(data, len, digest)) {
        return FALSE;
    }
    header->dwMagic = BCRYPT_ECDSA_PUBLIC_P256_MAGIC;
    header->cbKey = 32;
    CopyMemory(blob + sizeof(BCRYPT_ECCKEY_BLOB), IyacElencoChiave, 64);

    if (BCRYPT_SUCCESS(BCryptOpenAlgorithmProvider(&alg, BCRYPT_ECDSA_P256_ALGORITHM, NULL, 0)) &&
        BCRYPT_SUCCESS(BCryptImportKeyPair(alg, NULL, BCRYPT_ECCPUBLIC_BLOB, &key, blob, sizeof(blob), 0))) {
        ok = BCRYPT_SUCCESS(BCryptVerifySignature(key, NULL, digest, sizeof(digest), (PUCHAR)signature, 64, 0));
    }
    if (key != NULL) BCryptDestroyKey(key);
    if (alg != NULL) BCryptCloseAlgorithmProvider(alg, 0);
    return ok;
}

static BOOL IyacChiaveConfigurata(void)
{
    size_t i;
    for (i = 0; i < sizeof(IyacElencoChiave); i++) {
        if (IyacElencoChiave[i] != 0) return TRUE;
    }
    return FALSE;
}

void IyacElencoLibera(IYAC_ELENCO *e)
{
    HANDLE heap = GetProcessHeap();
    if (e->dev != NULL) HeapFree(heap, 0, e->dev);
    if (e->ven != NULL) HeapFree(heap, 0, e->ven);
    if (e->drv != NULL) HeapFree(heap, 0, e->drv);
    if (e->inp != NULL) HeapFree(heap, 0, e->inp);
    if (e->inc != NULL) HeapFree(heap, 0, e->inc);
    ZeroMemory(e, sizeof(*e));
}

/* Una riga del corpo (dopo l'intestazione, prima della firma). */
static BOOL IyacElencoRiga(IYAC_ELENCO *e, const char *line, size_t len, BOOL *haveDate)
{
    /* Divisione in al massimo 4 campi separati da UN spazio; spazi doppi o in coda = errore. */
    const char *field[4] = { NULL, NULL, NULL, NULL };
    size_t fieldLen[4] = { 0, 0, 0, 0 };
    size_t n = 0;
    size_t start = 0;
    size_t i;

    for (i = 0; i <= len; i++) {
        if (i == len || line[i] == ' ') {
            if (i == start || n >= 4) {
                return FALSE;
            }
            field[n] = line + start;
            fieldLen[n] = i - start;
            n++;
            start = i + 1;
        }
    }

    if (fieldLen[0] == 4 && memcmp(field[0], "data", 4) == 0) {
        size_t k;
        if (n != 2 || *haveDate || fieldLen[1] != 10) return FALSE;
        for (k = 0; k < 10; k++) {
            char c = field[1][k];
            BOOL dash = (k == 4 || k == 7);
            if (dash ? (c != '-') : (c < '0' || c > '9')) return FALSE;
        }
        CopyMemory(e->data, field[1], 10);
        e->data[10] = '\0';
        *haveDate = TRUE;
        return TRUE;
    }
    if (fieldLen[0] == 3 && memcmp(field[0], "dev", 3) == 0) {
        IYAC_DEV_ENTRY *d;
        if (n != 4 || e->nDev >= IYAC_ELENCO_MAX_DEV) return FALSE;
        d = &e->dev[e->nDev];
        if (!IyacHex16(field[1], fieldLen[1], &d->ven) || !IyacHex16(field[2], fieldLen[2], &d->dev) ||
            !IyacLabel(field[3], fieldLen[3], d->label)) return FALSE;
        e->nDev++;
        return TRUE;
    }
    if (fieldLen[0] == 3 && memcmp(field[0], "ven", 3) == 0) {
        IYAC_VEN_ENTRY *v;
        if (n != 3 || e->nVen >= IYAC_ELENCO_MAX_VEN) return FALSE;
        v = &e->ven[e->nVen];
        if (!IyacHex16(field[1], fieldLen[1], &v->ven) || !IyacLabel(field[2], fieldLen[2], v->label)) return FALSE;
        e->nVen++;
        return TRUE;
    }
    if (fieldLen[0] == 3 && memcmp(field[0], "drv", 3) == 0) {
        IYAC_DRV_ENTRY *d;
        if (n != 3 || e->nDrv >= IYAC_ELENCO_MAX_DRV) return FALSE;
        d = &e->drv[e->nDrv];
        if (!IyacHexDecode(field[1], fieldLen[1], d->sha256, 32) || !IyacLabel(field[2], fieldLen[2], d->label)) return FALSE;
        e->nDrv++;
        return TRUE;
    }
    if (fieldLen[0] == 3 && memcmp(field[0], "inp", 3) == 0) {
        IYAC_DEV_ENTRY *d;
        if (n != 4 || e->nInp >= IYAC_ELENCO_MAX_INP) return FALSE;
        d = &e->inp[e->nInp];
        if (!IyacHex16(field[1], fieldLen[1], &d->ven) || !IyacHex16(field[2], fieldLen[2], &d->dev) ||
            !IyacLabel(field[3], fieldLen[3], d->label)) return FALSE;
        e->nInp++;
        return TRUE;
    }
    if (fieldLen[0] == 3 && memcmp(field[0], "inc", 3) == 0) {
        IYAC_VEN_ENTRY *v;
        if (n != 3 || e->nInc >= IYAC_ELENCO_MAX_INC) return FALSE;
        v = &e->inc[e->nInc];
        if (!IyacHex16(field[1], fieldLen[1], &v->ven) || !IyacLabel(field[2], fieldLen[2], v->label)) return FALSE;
        e->nInc++;
        return TRUE;
    }
    return FALSE;
}

static IYAC_ELENCO_STATO IyacElencoCaricaIn(IYAC_ELENCO *e, const BYTE *data, size_t len)
{
    HANDLE heap = GetProcessHeap();
    const char *text = (const char *)data;
    size_t i;
    size_t signedLen;
    size_t lineStart;
    size_t lastLineStart = 0;
    BYTE signature[64];
    BOOL haveDate = FALSE;
    BOOL first = TRUE;

    IyacElencoLibera(e);
    e->stato = IYAC_ELENCO_FORMATO_NON_VALIDO;

    if (len == 0 || len > IYAC_ELENCO_MAX_BYTES || text[len - 1] != '\n') {
        return e->stato;
    }
    /* Solo ASCII stampabile e '\n': niente '\r', tab, byte nulli o caratteri invisibili. */
    for (i = 0; i < len; i++) {
        unsigned char c = (unsigned char)text[i];
        if (c != '\n' && (c < 0x20 || c > 0x7E)) {
            return e->stato;
        }
    }
    /* Inizio dell'ultima riga (quella della firma). */
    for (i = len - 1; i > 0; i--) {
        if (text[i - 1] == '\n') {
            lastLineStart = i;
            break;
        }
    }
    if (lastLineStart == 0) {
        return e->stato;
    }
    signedLen = lastLineStart;
    if (len - lastLineStart - 1 != strlen(IYAC_FIRMA_PREFIX) + 128 ||
        memcmp(text + lastLineStart, IYAC_FIRMA_PREFIX, strlen(IYAC_FIRMA_PREFIX)) != 0 ||
        !IyacHexDecode(text + lastLineStart + strlen(IYAC_FIRMA_PREFIX), 128, signature, 64)) {
        return e->stato;
    }

    IyacSha256(data, len, e->sha256);

    if (!IyacChiaveConfigurata()) {
        e->stato = IYAC_ELENCO_CHIAVE_NON_CONFIGURATA;
        return e->stato;
    }
    if (!IyacVerificaFirma(data, signedLen, signature)) {
        e->stato = IYAC_ELENCO_FIRMA_NON_VALIDA;
        return e->stato;
    }

    /* Firma valida: ora si legge il corpo. */
    e->dev = (IYAC_DEV_ENTRY *)HeapAlloc(heap, HEAP_ZERO_MEMORY, sizeof(IYAC_DEV_ENTRY) * IYAC_ELENCO_MAX_DEV);
    e->ven = (IYAC_VEN_ENTRY *)HeapAlloc(heap, HEAP_ZERO_MEMORY, sizeof(IYAC_VEN_ENTRY) * IYAC_ELENCO_MAX_VEN);
    e->drv = (IYAC_DRV_ENTRY *)HeapAlloc(heap, HEAP_ZERO_MEMORY, sizeof(IYAC_DRV_ENTRY) * IYAC_ELENCO_MAX_DRV);
    e->inp = (IYAC_DEV_ENTRY *)HeapAlloc(heap, HEAP_ZERO_MEMORY, sizeof(IYAC_DEV_ENTRY) * IYAC_ELENCO_MAX_INP);
    e->inc = (IYAC_VEN_ENTRY *)HeapAlloc(heap, HEAP_ZERO_MEMORY, sizeof(IYAC_VEN_ENTRY) * IYAC_ELENCO_MAX_INC);
    if (e->dev == NULL || e->ven == NULL || e->drv == NULL || e->inp == NULL || e->inc == NULL) {
        BYTE keep[32];
        CopyMemory(keep, e->sha256, 32);
        IyacElencoLibera(e);
        CopyMemory(e->sha256, keep, 32);
        e->stato = IYAC_ELENCO_FORMATO_NON_VALIDO;
        return e->stato;
    }

    lineStart = 0;
    for (i = 0; i < signedLen; i++) {
        if (text[i] == '\n') {
            size_t lineLen = i - lineStart;
            const char *line = text + lineStart;
            BOOL ok;
            if (lineLen == 0 || lineLen > IYAC_ELENCO_LINE_MAX) {
                ok = FALSE;
            } else if (first) {
                ok = (lineLen == strlen(IYAC_ELENCO_HEADER) && memcmp(line, IYAC_ELENCO_HEADER, lineLen) == 0);
                first = FALSE;
            } else {
                ok = IyacElencoRiga(e, line, lineLen, &haveDate);
            }
            if (!ok) {
                BYTE keep[32];
                CopyMemory(keep, e->sha256, 32);
                IyacElencoLibera(e);
                CopyMemory(e->sha256, keep, 32);
                e->stato = IYAC_ELENCO_FORMATO_NON_VALIDO;
                return e->stato;
            }
            lineStart = i + 1;
        }
    }
    if (first || !haveDate) {
        BYTE keep[32];
        CopyMemory(keep, e->sha256, 32);
        IyacElencoLibera(e);
        CopyMemory(e->sha256, keep, 32);
        e->stato = IYAC_ELENCO_FORMATO_NON_VALIDO;
        return e->stato;
    }

    e->stato = IYAC_ELENCO_OK;
    return e->stato;
}

/* La data del più nuovo elenco firmato visto su questo PC (vuota se nessuno). */
static void IyacElencoDataVista(char out[11])
{
    WCHAR testo[16];
    DWORD byte = sizeof(testo);
    DWORD type = 0;
    int i;

    ZeroMemory(out, 11);
    ZeroMemory(testo, sizeof(testo));
    if (RegGetValueW(HKEY_LOCAL_MACHINE, IYAC_REG_KEY, IYAC_REG_ELENCO_DATA, RRF_RT_REG_SZ, &type, testo, &byte) != ERROR_SUCCESS) {
        return;
    }
    for (i = 0; i < 10; i++) {
        if (testo[i] < L'-' || testo[i] > L'9') {
            ZeroMemory(out, 11);
            return;
        }
        out[i] = (char)testo[i];
    }
}

static void IyacElencoSalvaData(const char data[11])
{
    WCHAR testo[11];
    HKEY key = NULL;
    int i;

    for (i = 0; i < 10; i++) testo[i] = (WCHAR)(unsigned char)data[i];
    testo[10] = L'\0';
    if (RegCreateKeyExW(HKEY_LOCAL_MACHINE, IYAC_REG_KEY, 0, NULL, 0, KEY_SET_VALUE, NULL, &key, NULL) == ERROR_SUCCESS) {
        RegSetValueExW(key, IYAC_REG_ELENCO_DATA, 0, REG_SZ, (const BYTE *)testo, (DWORD)sizeof(testo));
        RegCloseKey(key);
    }
}

/*
 * Carica l'elenco in una copia; se è valido ma più vecchio (data AAAA-MM-GG: l'ordine del testo è quello del tempo) di quello in
 * uso o del più nuovo visto, si scarta e resta quello di prima (W4). Gli altri esiti sostituiscono l'elenco come sempre.
 */
IYAC_ELENCO_STATO IyacElencoCarica(IYAC_ELENCO *e, const BYTE *data, size_t len)
{
    IYAC_ELENCO nuovo;
    IYAC_ELENCO_STATO stato;
    char vista[11];

    ZeroMemory(&nuovo, sizeof(nuovo));
    stato = IyacElencoCaricaIn(&nuovo, data, len);
    if (stato == IYAC_ELENCO_OK) {
        IyacElencoDataVista(vista);
        if ((e->stato == IYAC_ELENCO_OK && strcmp(nuovo.data, e->data) < 0) || (vista[0] != '\0' && strcmp(nuovo.data, vista) < 0)) {
            IyacElencoLibera(&nuovo);
            return IYAC_ELENCO_VECCHIO;
        }
        if (vista[0] == '\0' || strcmp(nuovo.data, vista) > 0) {
            IyacElencoSalvaData(nuovo.data);
        }
    }
    IyacElencoLibera(e);
    *e = nuovo;
    return stato;
}
