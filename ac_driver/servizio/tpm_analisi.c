/*
 * ac_driver/servizio/tpm_analisi.c
 * ================================
 * Comando e risposta di TPM2_GetCapability, eventi dei PCR 0-7 (SHA-256) dal log TCG, seriali e UUID SMBIOS.
 * Funzioni pure, provate con un compilatore normale. Mai una lettura oltre la lunghezza data.
 * Strutture: TCG «TPM 2.0 Library» Part 2/3 (big-endian), «PC Client Platform Firmware Profile» (log, little-endian),
 * DMTF DSP0134 (SMBIOS); setupapi.dev.log come lo scrive Windows («>>>  [Device Install ...]», «>>>  Section start AAAA/MM/GG hh:mm:ss»).
 * D205-bis: quali dispositivi identificano la macchina (niente USB, SD, VHD, rimovibili sui padri, disco rienumerato dal
 * driver RST/VMD), finestre di tempo, aggiornamento di funzionalità, schede di rete fisiche, percorsi dei driver.
 * Funzioni coperte: SPEC D.18, D205, D205-bis.
 */
#include <string.h>
#include "tpm_analisi.h"

#define TPM_ST_NO_SESSIONS     0x8001u
#define TPM_CC_GET_CAPABILITY  0x0000017Au
#define TPM_CAP_TPM_PROPERTIES 0x00000006u
#define TPM_PT_MANUFACTURER    0x00000105u
#define TPM_PT_VENDOR_STRING_1 0x00000106u
#define TPM_PT_FIRMWARE_1      0x0000010Bu
#define TPM_PT_FIRMWARE_2      0x0000010Cu
#define TCG_ALG_SHA256         0x000Bu
#define TCG_EV_NO_ACTION       0x00000003u
#define TCG_ALG_MAX            8u
#define TCG_DIGEST_MAX         64u
#define SMBIOS_MAX_STRUTTURE   512u

static unsigned Be32(const unsigned char *p)
{
    return ((unsigned)p[0] << 24) | ((unsigned)p[1] << 16) | ((unsigned)p[2] << 8) | (unsigned)p[3];
}

static unsigned Le32(const unsigned char *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8) | ((unsigned)p[2] << 16) | ((unsigned)p[3] << 24);
}

static unsigned Le16(const unsigned char *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}

static void PutBe32(unsigned char *p, unsigned v)
{
    p[0] = (unsigned char)(v >> 24); p[1] = (unsigned char)(v >> 16); p[2] = (unsigned char)(v >> 8); p[3] = (unsigned char)v;
}

void IyacTpmComandoProprieta(unsigned char cmd[IYAC_TPM_CMD_PROPRIETA_BYTE])
{
    cmd[0] = (unsigned char)(TPM_ST_NO_SESSIONS >> 8);
    cmd[1] = (unsigned char)(TPM_ST_NO_SESSIONS & 0xFFu);
    PutBe32(cmd + 2, IYAC_TPM_CMD_PROPRIETA_BYTE);
    PutBe32(cmd + 6, TPM_CC_GET_CAPABILITY);
    PutBe32(cmd + 10, TPM_CAP_TPM_PROPERTIES);
    PutBe32(cmd + 14, TPM_PT_MANUFACTURER);
    PutBe32(cmd + 18, 8u);
}

/* Risposta: tag(2) size(4) rc(4) moreData(1) capability(4) count(4) poi {proprietà(4), valore(4)}. */
int IyacTpmProprieta(const unsigned char *r, unsigned len, IYAC_TPM_PROP *p)
{
    unsigned n, i, k = 0;

    memset(p, 0, sizeof(*p));
    if (r == NULL || len < 19u || Be32(r + 2) != len || Be32(r + 6) != 0u || Be32(r + 11) != TPM_CAP_TPM_PROPERTIES) return 0;
    n = Be32(r + 15);
    if (n > 64u || 19u + n * 8u > len) return 0;
    for (i = 0; i < n; i++) {
        unsigned prop = Be32(r + 19 + i * 8u), val = Be32(r + 23 + i * 8u);
        if (prop == TPM_PT_MANUFACTURER) {
            p->produttore = val;
            p->letto = 1;
        } else if (prop >= TPM_PT_VENDOR_STRING_1 && prop < TPM_PT_VENDOR_STRING_1 + 4u) {
            unsigned b;
            for (b = 0; b < 4u; b++) {
                unsigned char c = (unsigned char)(val >> (24 - 8 * b));
                if (c == 0) continue;
                if (k < sizeof(p->vendor) - 1u) p->vendor[k++] = (c >= 0x20 && c < 0x7F) ? (char)c : '?';
            }
        } else if (prop == TPM_PT_FIRMWARE_1) {
            p->firmware |= (unsigned long long)val << 32;
            p->haFirmware = 1;
        } else if (prop == TPM_PT_FIRMWARE_2) {
            p->firmware |= val;
            p->haFirmware = 1;
        }
    }
    while (k > 0 && p->vendor[k - 1] == ' ') k--;
    p->vendor[k] = 0;
    return p->letto;
}

int IyacTcgPcrSha256(const unsigned char *log, unsigned len, IYAC_TCG_EVENTO *out, unsigned outMax, IYAC_TCG_PCR *r)
{
    unsigned primo, pos, nAlg, i, n, haSha256 = 0;
    unsigned alg[TCG_ALG_MAX], dim[TCG_ALG_MAX];
    const unsigned char *spec;

    memset(r, 0, sizeof(*r));
    if (log == NULL || out == NULL || len < 32u) return 0;
    primo = Le32(log + 28);
    if (primo > len - 32u) return 0;
    spec = log + 32;
    if (Le32(log + 4) != TCG_EV_NO_ACTION || primo < 29u || memcmp(spec, "Spec ID Event03", 16) != 0) return 0;
    nAlg = Le32(spec + 24);
    if (nAlg == 0 || nAlg > TCG_ALG_MAX || 28u + nAlg * 4u > primo) return 0;
    for (i = 0; i < nAlg; i++) {
        alg[i] = Le16(spec + 28 + i * 4u);
        dim[i] = Le16(spec + 30 + i * 4u);
        if (dim[i] == 0 || dim[i] > TCG_DIGEST_MAX) return 0;
        if (alg[i] == TCG_ALG_SHA256 && dim[i] == 32u) haSha256 = 1;
    }
    if (!haSha256) return 0;
    pos = 32u + primo;
    for (n = 0; pos < len; n++) {
        unsigned pcr, tipo, quanti, k, dimEvento;
        const unsigned char *trovato = NULL;
        if (n >= 16u * IYAC_TPM_PCR_EVENTI_MAX) {
            r->troncato = 1;
            break;
        }
        if (len - pos < 12u) {
            unsigned z;
            for (z = pos; z < len && log[z] == 0; z++) { }
            if (z == len) break;                                                     /* coda di zeri */
            goto rotto;
        }
        pcr = Le32(log + pos);
        tipo = Le32(log + pos + 4);
        quanti = Le32(log + pos + 8);
        if (pcr == 0 && tipo == 0 && quanti == 0) break;
        if (quanti == 0 || quanti > nAlg) goto rotto;
        pos += 12u;
        for (k = 0; k < quanti; k++) {
            unsigned a, j, d = 0;
            if (len - pos < 2u) goto rotto;
            a = Le16(log + pos);
            for (j = 0; j < nAlg; j++) if (alg[j] == a) d = dim[j];
            if (d == 0 || len - pos - 2u < d) goto rotto;
            if (a == TCG_ALG_SHA256 && d == 32u) trovato = log + pos + 2;   /* dichiarato due volte con misure diverse: vale solo da 32 */
            pos += 2u + d;
        }
        if (len - pos < 4u) goto rotto;
        dimEvento = Le32(log + pos);
        if (dimEvento > len - pos - 4u) goto rotto;
        if (pcr == 0 && tipo == TCG_EV_NO_ACTION && dimEvento >= 17u && memcmp(log + pos + 4, "StartupLocality", 16) == 0) {
            r->localita = log[pos + 4 + 16];
        }
        pos += 4u + dimEvento;
        if (pcr > 7u || tipo == TCG_EV_NO_ACTION) continue;
        if (trovato == NULL) goto rotto;                     /* un evento dei PCR di avvio senza SHA-256: non si rifà */
        if (r->eventi >= outMax) {
            r->troncato = 1;
            continue;
        }
        out[r->eventi].pcr = (unsigned char)pcr;
        memcpy(out[r->eventi].digest, trovato, 32);
        r->eventi++;
    }
    r->letto = 1;
    return 1;
rotto:
    memset(r, 0, sizeof(*r));
    return 0;
}

/* Il testo numero `n` (da 1) dell'area dei testi tra `p` e `fine`. Solo ASCII stampabile, spazi tolti ai lati. */
void IyacSmbiosTesto(const unsigned char *p, const unsigned char *fine, unsigned n, char *out)
{
    unsigned i, k = 0;

    out[0] = 0;
    if (n == 0) return;
    for (i = 1; i < n; i++) {
        while (p < fine && *p != 0) p++;
        if (p >= fine) return;
        p++;
    }
    while (p < fine && *p == ' ') p++;
    while (p < fine && *p != 0 && k + 1 < IYAC_HWID_TESTO_MAX) {
        out[k++] = (*p >= 0x20 && *p < 0x7F) ? (char)*p : '?';
        p++;
    }
    while (k > 0 && out[k - 1] == ' ') k--;
    out[k] = 0;
}

static int UgualeSenzaMaiuscole(const char *a, const char *b)
{
    while (*a && *b) {
        char x = *a, y = *b;
        if (x >= 'A' && x <= 'Z') x = (char)(x + 32);
        if (y >= 'A' && y <= 'Z') y = (char)(y + 32);
        if (x != y) return 0;
        a++;
        b++;
    }
    return *a == 0 && *b == 0;
}

/* Valori di fabbrica che non identificano nessun PC. */
int IyacSegnaposto(const char *s)
{
    static const char *noti[] = { "to be filled by o.e.m.", "default string", "system serial number", "not specified",
                                  "not applicable", "none", "n/a", "na", "oem", "o.e.m.", "invalid", "0123456789",
                                  "123456789", "1234567890", "base board serial number", "chassis serial number",
                                  "serial number", "unknown" };
    unsigned i;
    const char *c;

    if (s[0] == 0) return 1;
    for (i = 0; i < sizeof(noti) / sizeof(noti[0]); i++) if (UgualeSenzaMaiuscole(s, noti[i])) return 1;
    for (c = s; *c == s[0]; c++) { }
    return *c == 0;                         /* tutti uguali: «00000000», «xxxxxxxx», «........» */
}

static int CifraEsadecimale(char c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

int IyacTpmQualificaDati(const char *nonceHex, const unsigned char corpo[32], unsigned char dati[IYAC_TPM_QUALIFICA_BYTE])
{
    unsigned i;

    memset(dati, 0, IYAC_TPM_QUALIFICA_BYTE);
    if (nonceHex == NULL || corpo == NULL) return 0;
    for (i = 0; i < 32u; i++) {
        int alto = CifraEsadecimale(nonceHex[2 * i]);
        int basso = alto < 0 ? -1 : CifraEsadecimale(nonceHex[2 * i + 1]);
        if (alto < 0 || basso < 0) {
            memset(dati, 0, IYAC_TPM_QUALIFICA_BYTE);
            return 0;
        }
        dati[i] = (unsigned char)(alto * 16 + basso);
    }
    if (nonceHex[64] != '\0') {
        memset(dati, 0, IYAC_TPM_QUALIFICA_BYTE);
        return 0;
    }
    memcpy(dati + 32, corpo, 32);
    return 1;
}

static unsigned long LeggiU32Le(const unsigned char *p)
{
    return (unsigned long)p[0] | ((unsigned long)p[1] << 8) | ((unsigned long)p[2] << 16) | ((unsigned long)p[3] << 24);
}

int IyacTpmChiaveAttestataValida(const unsigned char *blob, unsigned len)
{
    unsigned long long testa, attest, firma, chiave;

    if (blob == NULL || len < 24u || LeggiU32Le(blob) != IYAC_TPM_CHIAVE_MAGIA) return 0;
    testa = LeggiU32Le(blob + 8);
    attest = LeggiU32Le(blob + 12);
    firma = LeggiU32Le(blob + 16);
    chiave = LeggiU32Le(blob + 20);
    if (testa < 24u || attest == 0 || firma == 0 || chiave == 0) return 0;
    return testa + attest + firma + chiave == (unsigned long long)len;   /* somme a 64 bit: nessun giro */
}

/* UUID che alcuni produttori lasciano uguali su ogni scheda (AMI «03000200-0400-...» e «78563412-3412-...»), come byte di SMBIOS. */
static int UuidDiFabbrica(const unsigned char u[16])
{
    static const unsigned char noti[2][16] = {
        { 0x00, 0x02, 0x00, 0x03, 0x00, 0x04, 0x00, 0x05, 0x00, 0x06, 0x00, 0x07, 0x00, 0x08, 0x00, 0x09 },
        { 0x12, 0x34, 0x56, 0x78, 0x12, 0x34, 0x56, 0x78, 0x90, 0xAB, 0xCD, 0xDE, 0xEF, 0xAA, 0xBB, 0xCC } };

    return memcmp(u, noti[0], 16) == 0 || memcmp(u, noti[1], 16) == 0;
}

int IyacSmbiosIdentita(const unsigned char *tab, unsigned len, IYAC_SMBIOS_ID *s)
{
    unsigned pos = 0, n;

    memset(s, 0, sizeof(*s));
    if (tab == NULL) return 0;
    for (n = 0; n < SMBIOS_MAX_STRUTTURE && len - pos >= 4u; n++) {
        unsigned tipo = tab[pos], dim = tab[pos + 1], fine;
        const unsigned char *testi;
        if (dim < 4u || dim > len - pos) break;
        fine = pos + dim;
        while (fine + 1u < len && !(tab[fine] == 0 && tab[fine + 1] == 0)) fine++;
        if (fine + 1u >= len) break;
        testi = tab + pos + dim;
        if (tipo == 1u && !s->sistema && dim >= 8u) {
            s->sistema = 1;
            IyacSmbiosTesto(testi, tab + fine + 1, tab[pos + 7], s->sistemaSeriale);
            if (IyacSegnaposto(s->sistemaSeriale)) s->segnaposto |= IYAC_HWID_SEGNAPOSTO_SISTEMA;
            if (dim >= 0x18u) {
                unsigned k, zeri = 0, pieni = 0;
                s->uuid = 1;
                memcpy(s->uuidByte, tab + pos + 8, 16);
                for (k = 0; k < 16u; k++) {
                    zeri += s->uuidByte[k] == 0x00;
                    pieni += s->uuidByte[k] == 0xFF;
                }
                if (zeri == 16u || pieni == 16u || UuidDiFabbrica(s->uuidByte)) s->segnaposto |= IYAC_HWID_SEGNAPOSTO_UUID;
            }
        } else if (tipo == 2u && !s->scheda && dim >= 8u) {
            s->scheda = 1;
            IyacSmbiosTesto(testi, tab + fine + 1, tab[pos + 7], s->schedaSeriale);
            if (IyacSegnaposto(s->schedaSeriale)) s->segnaposto |= IYAC_HWID_SEGNAPOSTO_SCHEDA;
        } else if (tipo == 3u && s->telaio == 0 && dim >= 6u) {
            s->telaio = tab[pos + 5] & 0x7Fu;
        } else if (tipo == 127u) {
            break;
        }
        pos = fine + 2u;
        if (pos >= len) break;
    }
    return s->sistema || s->scheda;
}

/* Cerca `ago` (maiuscolo) in `p..p+n` senza badare alle maiuscole. */
static int Contiene(const char *p, unsigned n, const char *ago)
{
    unsigned i, k, m = (unsigned)strlen(ago);

    for (i = 0; i + m <= n; i++) {
        for (k = 0; k < m; k++) {
            char c = p[i + k];
            if (c >= 'a' && c <= 'z') c = (char)(c - 32);
            if (c != ago[k]) break;
        }
        if (k == m) return 1;
    }
    return 0;
}

/* «AAAA/MM/GG hh:mm:ss» -> AAAAMMGGhhmmss, 0 se la forma non torna. */
static unsigned long long Ora(const char *p, unsigned n)
{
    static const unsigned pos[14] = { 0, 1, 2, 3, 5, 6, 8, 9, 11, 12, 14, 15, 17, 18 };
    unsigned long long v = 0;
    unsigned i;

    if (n < 19u || p[4] != '/' || p[7] != '/' || p[10] != ' ' || p[13] != ':' || p[16] != ':') return 0;
    for (i = 0; i < 14u; i++) {
        char c = p[pos[i]];
        if (c < '0' || c > '9') return 0;
        v = v * 10u + (unsigned)(c - '0');
    }
    return v;
}

int IyacSetupapiConta(const char *testo, unsigned len, unsigned long long soglia, IYAC_SETUPAPI *r)
{
    static const char inizio[] = ">>>  Section start ";
    unsigned pos = 0, intestazione = 0, lunghezzaIntestazione = 0, inst = 0;

    memset(r, 0, sizeof(*r));
    if (testo == NULL) return 0;
    while (pos < len) {
        unsigned fine = pos, n;
        while (fine < len && testo[fine] != '\n') fine++;
        n = fine - pos;
        if (n > 6u && memcmp(testo + pos, ">>>  [", 6) == 0) {
            intestazione = pos;
            lunghezzaIntestazione = n;
            inst = Contiene(testo + pos, n, "[DEVICE INSTALL");
        } else if (inst && n > sizeof(inizio) - 1u && memcmp(testo + pos, inizio, sizeof(inizio) - 1u) == 0) {
            unsigned long long quando = Ora(testo + pos + sizeof(inizio) - 1u, n - (unsigned)(sizeof(inizio) - 1u));
            inst = 0;
            if (quando > soglia) {
                int tpm = Contiene(testo + intestazione, lunghezzaIntestazione, "MSFT0101");
                int disco = Contiene(testo + intestazione, lunghezzaIntestazione, "SCSI\\DISK") ||
                            Contiene(testo + intestazione, lunghezzaIntestazione, "NVME");
                r->sezioni++;
                r->tpm += (unsigned)tpm;
                r->disco += (unsigned)disco;
                if (tpm && (r->primo == 0 || quando < r->primo)) r->primo = quando;   /* un disco nuovo può essere esterno */
            }
        }
        pos = fine + 1u;
    }
    r->letto = 1;
    return 1;
}

/* ---------------------------------------------------------------- D205-bis: dispositivi, tempi, percorsi */
static char Maiuscola(char c)
{
    return (c >= 'a' && c <= 'z') ? (char)(c - 32) : c;
}

static int IniziaCon(const char *s, const char *prefisso)
{
    while (*prefisso) {
        if (Maiuscola(*s) != *prefisso) return 0;
        s++;
        prefisso++;
    }
    return 1;
}

static int ContieneTesto(const char *s, const char *ago)
{
    unsigned i;
    for (i = 0; s[i] != 0 && i < 512u; i++) {
        if (IniziaCon(s + i, ago)) return 1;
    }
    return 0;
}

int IyacIstanzaEsterna(const char *istanza)
{
    if (istanza == NULL || istanza[0] == 0) return 1;
    return IniziaCon(istanza, "USBSTOR\\") || IniziaCon(istanza, "USB\\") || IniziaCon(istanza, "SD\\") ||
           IniziaCon(istanza, "SDBUS\\") || ContieneTesto(istanza, "PROD_VIRTUAL_DISK") || ContieneTesto(istanza, "VHD");
}

int IyacAntenatoEsterno(const char *istanza, int rimovibile)
{
    if (rimovibile) return 1;
    if (istanza == NULL) return 0;
    return IniziaCon(istanza, "USB\\") || IniziaCon(istanza, "USBSTOR\\") || IniziaCon(istanza, "SD\\") ||
           IniziaCon(istanza, "SDBUS\\") || IniziaCon(istanza, "ROOT\\");
}

int IyacDiscoModello(const char *istanza, char *out, unsigned n)
{
    unsigned i, k = 0;

    if (out == NULL || n == 0) return 0;
    out[0] = 0;
    if (istanza == NULL) return 0;
    for (i = 0; istanza[i] != 0 && istanza[i] != '\\' && i < 256u; i++) ;   /* salta l'enumeratore («SCSI\») */
    for (; istanza[i] != 0 && i < 256u; i++) {
        if (IniziaCon(istanza + i, "PROD_")) break;
    }
    if (istanza[i] == 0 || i >= 256u) return 0;
    for (; istanza[i] != 0 && istanza[i] != '&' && istanza[i] != '\\' && k + 1u < n; i++) out[k++] = Maiuscola(istanza[i]);
    out[k] = 0;
    return k > 5u;
}

int IyacNellaFinestra(unsigned long long quando, unsigned long long soglia, unsigned long long fine)
{
    return quando > soglia && quando <= fine;
}

int IyacOreDopo(unsigned long long inizio, unsigned long long dopo, unsigned *ore)
{
    unsigned long long h;

    *ore = 0;
    if (dopo == 0 || inizio == 0 || dopo < inizio) return 0;
    h = (dopo - inizio) / IYAC_FT_ORA;
    *ore = h > IYAC_HWID_ORE_MAX ? IYAC_HWID_ORE_MAX : (unsigned)h;
    return 1;
}

int IyacAggiornamentoFunzionalita(int sourceOs, unsigned long long profilo, unsigned long long installata)
{
    return sourceOs || (profilo != 0 && installata != 0 && profilo + 24ull * IYAC_FT_ORA < installata);
}

int IyacMacFisico(unsigned long caratteristiche, const char *istanza)
{
    return (caratteristiche & 0x4ul) && !(caratteristiche & 0x1ul) && istanza != NULL && IniziaCon(istanza, "PCI\\");
}

static wchar_t MaiuscolaW(wchar_t c)
{
    return (c >= L'a' && c <= L'z') ? (wchar_t)(c - 32) : c;
}

static int IniziaConW(const wchar_t *s, const wchar_t *prefisso)
{
    while (*prefisso) {
        if (MaiuscolaW(*s) != MaiuscolaW(*prefisso)) return 0;
        s++;
        prefisso++;
    }
    return 1;
}

static unsigned LunghezzaW(const wchar_t *s)
{
    unsigned n = 0;
    while (s[n] != 0 && n < 1024u) n++;
    return n;
}

static int Accoda(wchar_t *out, unsigned n, unsigned *k, const wchar_t *pezzo, unsigned quanti)
{
    unsigned i;
    for (i = 0; i < quanti && pezzo[i] != 0; i++) {
        if (*k + 1u >= n) return 0;
        out[(*k)++] = pezzo[i];
    }
    out[*k] = 0;
    return 1;
}

int IyacPercorsoDriver(const wchar_t *immagine, const wchar_t *windows, wchar_t *out, unsigned n)
{
    const wchar_t *p = immagine;
    unsigned lun = 0, k = 0;
    static const wchar_t *const radici[] = { L"\\SystemRoot\\", L"%SystemRoot%\\", L"%windir%\\" };
    unsigned i;

    if (immagine == NULL || windows == NULL || out == NULL || n < 4u || windows[0] == 0 || windows[1] != L':') return 0;
    out[0] = 0;
    while (*p == L' ') p++;
    if (*p == L'"') {
        p++;
        while (p[lun] != 0 && p[lun] != L'"' && lun < 1024u) lun++;
    } else {
        while (p[lun] != 0 && lun < 1024u) lun++;
        /* senza virgolette: gli argomenti dopo «.sys » si tolgono */
        for (i = 0; i + 4u < lun; i++) {
            if (IniziaConW(p + i, L".sys ") || IniziaConW(p + i, L".exe ")) { lun = i + 4u; break; }
        }
    }
    if (lun == 0) return 0;
    if (IniziaConW(p, L"\\??\\")) { p += 4; lun -= 4u; }
    for (i = 0; i < 3u; i++) {
        unsigned r = LunghezzaW(radici[i]);
        if (lun > r && IniziaConW(p, radici[i])) {
            return Accoda(out, n, &k, windows, 1024u) && Accoda(out, n, &k, L"\\", 1u) && Accoda(out, n, &k, p + r, lun - r);
        }
    }
    if (lun > 2u && p[1] == L':') return Accoda(out, n, &k, p, lun);                       /* C:\... */
    if (p[0] == L'\\') return Accoda(out, n, &k, windows, 2u) && Accoda(out, n, &k, p, lun);  /* \Windows\... sull'unità di Windows */
    return Accoda(out, n, &k, windows, 1024u) && Accoda(out, n, &k, L"\\", 1u) && Accoda(out, n, &k, p, lun);   /* System32\... */
}
