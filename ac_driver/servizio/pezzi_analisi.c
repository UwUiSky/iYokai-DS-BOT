/*
 * ac_driver/servizio/pezzi_analisi.c
 * ==================================
 * Analisi pura di RAM, processore, monitor e contaore dei dischi (D231). I dati vengono dal firmware o dal registro, cioè anche
 * da chi bara: ogni lettura resta dentro `len`.
 * Funzioni coperte: SPEC D.18, D231.
 */
#include <stdio.h>
#include <string.h>
#include "pezzi_analisi.h"

typedef struct _STRUTTURA {
    const unsigned char *p;        /* parte fissa */
    const unsigned char *testi;    /* stringhe */
    const unsigned char *fine;     /* fine dei testi */
    unsigned tipo, dim;
} STRUTTURA;

/* La struttura SMBIOS a `*pos`; sposta `*pos` alla prossima. 0 alla fine o se la tabella è rotta. */
static int Prossima(const unsigned char *tab, unsigned len, unsigned *pos, STRUTTURA *s)
{
    unsigned q;

    if (*pos >= len || len - *pos < 4u) return 0;
    s->tipo = tab[*pos];
    s->dim = tab[*pos + 1];
    if (s->tipo == 127u || s->dim < 4u || s->dim > len - *pos) return 0;
    s->p = tab + *pos;
    s->testi = s->p + s->dim;
    for (q = *pos + s->dim; q + 1u < len && (tab[q] != 0 || tab[q + 1u] != 0); q++) { }
    s->fine = tab + (q + 1u < len ? q + 1u : len);                   /* un numero di testo inventato non esce dalla struttura */
    *pos = q + 2u;
    return 1;
}

static unsigned Le16(const unsigned char *p) { return (unsigned)p[0] | (unsigned)p[1] << 8; }
static unsigned Le32(const unsigned char *p) { return Le16(p) | Le16(p + 2) << 16; }

static unsigned long long Le64(const unsigned char *p)
{
    return (unsigned long long)Le32(p) | (unsigned long long)Le32(p + 4) << 32;
}

/* Alcune schede scrivono «SerNum00» o «No DIMM» nei banchi. */
static int SerialeDiRam(const char *s)
{
    return !IyacSegnaposto(s) && strncmp(s, "SerNum", 6) != 0 && strncmp(s, "No DIMM", 7) != 0 && strncmp(s, "Empty", 5) != 0;
}

unsigned IyacSmbiosRam(const unsigned char *tab, unsigned len, IYAC_RAM *out, unsigned max)
{
    unsigned pos = 0, n = 0, mb;
    STRUTTURA s;
    char testo[IYAC_HWID_TESTO_MAX];

    while (n < max && Prossima(tab, len, &pos, &s)) {
        if (s.tipo != 17u || s.dim < 0x1Bu) continue;
        mb = Le16(s.p + 0x0C);
        if (mb == 0) continue;                                        /* banco vuoto */
        if (mb == 0x7FFFu && s.dim >= 0x20u) mb = Le32(s.p + 0x1C) & 0x7FFFFFFFu;
        else if (mb == 0xFFFFu) mb = 0;                               /* non dichiarata */
        else if (mb & 0x8000u) mb = (mb & 0x7FFFu) / 1024u;           /* in KB */
        out[n].mb = mb;
        IyacSmbiosTesto(s.testi, s.fine, s.p[0x1A], testo);
        snprintf(out[n].modello, sizeof(out[n].modello), "%.40s", testo);
        IyacSmbiosTesto(s.testi, s.fine, s.p[0x18], out[n].seriale);
        if (!SerialeDiRam(out[n].seriale)) out[n].seriale[0] = 0;
        n++;
    }
    return n;
}

int IyacSmbiosCpuUguale(const unsigned char *tab, unsigned len, unsigned firma)
{
    unsigned pos = 0, dichiarata;
    int esito = -1;
    STRUTTURA s;

    while (Prossima(tab, len, &pos, &s)) {
        if (s.tipo != 4u || s.dim < 0x10u || s.p[5] != 3u) continue;  /* solo processori centrali */
        dichiarata = Le32(s.p + 8);
        if (dichiarata == 0 || dichiarata == 0xFFFFFFFFu) continue;   /* zoccolo vuoto o BIOS che non lo scrive */
        if (dichiarata == firma) return 1;
        esito = 0;
    }
    return esito;
}

/* I blocchi da 128 byte che ci sono davvero: quelli dichiarati, se il registro li ha tutti. */
static unsigned EdidBlocchi(const unsigned char *e, unsigned len)
{
    unsigned presenti = len / 128u, dichiarati;
    if (presenti > IYAC_EDID_MAX / 128u) presenti = IYAC_EDID_MAX / 128u;
    if (presenti == 0) return 0;
    dichiarati = 1u + e[126];
    return presenti < dichiarati ? presenti : dichiarati;
}

static int EdidSommaGiusta(const unsigned char *blocco)
{
    unsigned i, somma = 0;
    for (i = 0; i < 128u; i++) somma += blocco[i];
    return (somma & 0xFFu) == 0;
}

/* Descrittore di testo (0xFF seriale, 0xFC nome): il primo del tipo chiesto, senza spazi in fondo. */
static void EdidTesto(const unsigned char *e, unsigned tipo, char testo[14])
{
    unsigned i, k;
    testo[0] = 0;
    for (i = 54; i <= 108u; i += 18u) {
        if (e[i] != 0 || e[i + 1] != 0 || e[i + 2] != 0 || e[i + 3] != tipo) continue;
        for (k = 0; k < 13u && e[i + 5 + k] != 0x0Au && e[i + 5 + k] != 0; k++)
            testo[k] = e[i + 5 + k] >= 0x20u && e[i + 5 + k] < 0x7Fu ? (char)e[i + 5 + k] : '?';
        while (k > 0 && testo[k - 1] == ' ') k--;
        testo[k] = 0;
        return;
    }
}

void IyacEdidLeggi(const unsigned char *e, unsigned len, IYAC_EDID *out)
{
    static const unsigned char INTESTAZIONE[8] = { 0, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0 };
    unsigned i, codice, numero, blocchi = EdidBlocchi(e, len);
    char testo[14];

    memset(out, 0, sizeof(*out));
    if (blocchi == 0) return;
    out->valido = memcmp(e, INTESTAZIONE, 8) == 0;
    for (i = 0; i < blocchi; i++) out->valido = out->valido && EdidSommaGiusta(e + 128u * i);
    codice = (unsigned)e[8] << 8 | e[9];
    for (i = 0; i < 3u; i++) {
        unsigned lettera = codice >> (10u - 5u * i) & 0x1Fu;
        out->modello[i] = lettera >= 1u && lettera <= 26u ? (char)('A' + lettera - 1u) : '?';
    }
    snprintf(out->modello + 3, sizeof(out->modello) - 3, "%04X", Le16(e + 10));
    EdidTesto(e, 0xFCu, out->nome);
    EdidTesto(e, 0xFFu, testo);
    if (IyacSegnaposto(testo)) testo[0] = 0;
    numero = Le32(e + 12);
    if (numero == 0x01010101u || numero == 0xFFFFFFFFu) numero = 0;   /* valori di fabbrica */
    if (numero != 0 || testo[0] != 0) snprintf(out->seriale, sizeof(out->seriale), "%08X:%s", numero, testo);
}

unsigned IyacEdidStruttura(const unsigned char *e, unsigned len, unsigned char *out)
{
    unsigned i, p, n, blocchi = EdidBlocchi(e, len);

    if (blocchi == 0) return 0;
    memcpy(out, e, 128u * blocchi);
    memset(out + 8, 0, 10);                                           /* costruttore, prodotto, seriale, settimana, anno */
    for (i = 54; i <= 108u; i += 18u)
        if (out[i] == 0 && out[i + 1] == 0 && out[i + 2] == 0 && (out[i + 3] == 0xFFu || out[i + 3] == 0xFCu)) memset(out + i + 5, 0, 13);
    out[127] = 0;
    for (i = 1; i < blocchi; i++) {
        unsigned char *b = out + 128u * i;
        unsigned fine = b[2] < 127u ? b[2] : 127u;
        b[127] = 0;
        if (b[0] != 0x02u) continue;                                  /* solo CTA-861 ha la presa HDMI */
        for (p = 4; p < fine; p += 1u + n) {
            n = b[p] & 0x1Fu;
            if (p + 1u + n > 127u) break;
            if (b[p] >> 5 == 3u && n >= 5u && b[p + 1] == 0x03u && b[p + 2] == 0x0Cu && b[p + 3] == 0) b[p + 4] = b[p + 5] = 0;
        }
    }
    return 128u * blocchi;
}

int IyacSchermiConvalida(const IYAC_SCHERMI *r, unsigned bytes)
{
    unsigned i, k;
    if (r == NULL || bytes != sizeof(*r) || r->magic != IYAC_SCHERMI_MAGIC || r->dimensione != sizeof(*r) || r->n > IYAC_PEZZI_MONITOR_MAX) return 0;
    for (i = 0; i < IYAC_PEZZI_MONITOR_MAX; i++) {
        const IYAC_SCHERMO_DDC *s = &r->s[i];
        if (i >= r->n) {                                              /* le voci non usate restano a zero */
            const unsigned char *p = (const unsigned char *)s;
            for (k = 0; k < sizeof(*s); k++) if (p[k] != 0) return 0;
            continue;
        }
        for (k = 0; k < 7u; k++) {
            char c = s->modello[k];
            if (!(k < 3u ? c >= 'A' && c <= 'Z' : (c >= '0' && c <= '9') || (c >= 'A' && c <= 'F'))) return 0;
        }
        if (s->modello[7] != 0 || s->controllore > 0xFFu || (s->modelloDdc == 0 && s->controllore == 0)) return 0;
    }
    return 1;
}

int IyacNvmeSalute(const unsigned char *log, unsigned len, unsigned long long *ore, unsigned long long *cicli, unsigned long long *scritti)
{
    unsigned i, zeri = 0, pieni = 0;

    if (len < IYAC_NVME_SALUTE_BYTE) return 0;
    for (i = 0; i < IYAC_NVME_SALUTE_BYTE; i++) {
        zeri += log[i] == 0x00;
        pieni += log[i] == 0xFF;
    }
    if (zeri == IYAC_NVME_SALUTE_BYTE || pieni == IYAC_NVME_SALUTE_BYTE) return 0;
    /* Numeri da 128 bit: la metà alta, se non è zero, vuol dire un registro inventato. */
    if (Le64(log + 56) != 0 || Le64(log + 120) != 0 || Le64(log + 136) != 0) return 0;
    *scritti = Le64(log + 48);
    *cicli = Le64(log + 112);
    *ore = Le64(log + 128);
    return 1;
}
