/*
 * ac_driver/servizio/bios_analisi.c
 * =================================
 * Eventi del PCR0 dal log TCG, modello della scheda (SMBIOS tipo 2) e riconoscimento del mouse PS/2 dagli ID hardware.
 * Funzioni pure, provate con un compilatore normale. Mai una lettura oltre la lunghezza data.
 * Funzioni coperte: SPEC D.18, D187 (FIRMWARE_SMM.md 7.1).
 */
#include <string.h>
#include "bios_analisi.h"

#define IYAC_TCG_ALG_MAX          8u
#define IYAC_TCG_DIGEST_MAX       64u
#define IYAC_SMBIOS2_MAX_STRUTTURE 512u

static unsigned Le32(const unsigned char *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8) | ((unsigned)p[2] << 16) | ((unsigned)p[3] << 24);
}

static unsigned Le16(const unsigned char *p)
{
    return (unsigned)p[0] | ((unsigned)p[1] << 8);
}

/* Aggiunge tipo e impronta di un evento del PCR0. */
static void Prendi(unsigned tipo, const unsigned char *digest, unsigned dim, unsigned char *out, unsigned outMax, IYAC_TCG_PCR0 *r)
{
    if (r->eventi >= IYAC_TCG_EVENTI_MAX || r->byte + 4u + dim > outMax) {
        r->troncato = 1;
        return;
    }
    out[r->byte] = (unsigned char)tipo;
    out[r->byte + 1] = (unsigned char)(tipo >> 8);
    out[r->byte + 2] = (unsigned char)(tipo >> 16);
    out[r->byte + 3] = (unsigned char)(tipo >> 24);
    memcpy(out + r->byte + 4, digest, dim);
    r->byte += 4u + dim;
    r->eventi++;
}

static int TuttiZero(const unsigned char *p, unsigned n)
{
    while (n-- > 0) if (*p++ != 0) return 0;
    return 1;
}

/* Vecchio formato: solo eventi TCG_PCR_EVENT con SHA-1. */
static int Vecchio(const unsigned char *log, unsigned len, unsigned char *out, unsigned outMax, IYAC_TCG_PCR0 *r)
{
    unsigned pos = 0, n;

    r->algoritmo = IYAC_TCG_ALG_SHA1;
    for (n = 0; pos < len && n < 4u * IYAC_TCG_EVENTI_MAX; n++) {
        unsigned pcr, tipo, dim;
        if (len - pos < 32u) return 0;
        pcr = Le32(log + pos);
        tipo = Le32(log + pos + 4);
        dim = Le32(log + pos + 28);
        if (dim > len - pos - 32u) return 0;
        if (pcr == 0 && tipo != IYAC_TCG_EV_NO_ACTION) Prendi(tipo, log + pos + 8, 20u, out, outMax, r);
        pos += 32u + dim;
    }
    if (pos < len) r->troncato = 1;
    return 1;
}

int IyacTcgPcr0(const unsigned char *log, unsigned len, unsigned char *out, unsigned outMax, IYAC_TCG_PCR0 *r)
{
    unsigned primo, pos, nAlg, i, n, scelto = 0, sceltoDim = 0;
    unsigned alg[IYAC_TCG_ALG_MAX], dim[IYAC_TCG_ALG_MAX];
    const unsigned char *spec;

    memset(r, 0, sizeof(*r));
    if (log == NULL || out == NULL || len < 32u) return 0;
    primo = Le32(log + 28);
    if (primo > len - 32u) return 0;
    spec = log + 32;
    if (Le32(log + 4) != IYAC_TCG_EV_NO_ACTION || primo < 29u || memcmp(spec, "Spec ID Event03", 16) != 0) {
        r->letto = Vecchio(log, len, out, outMax, r);
        if (!r->letto) r->eventi = r->byte = 0;
        return r->letto;
    }
    /* Spec ID Event03: firma (16), classe (4), versioni e uintn (4), numero di algoritmi (4), poi {id, dimensione}. */
    nAlg = Le32(spec + 24);
    if (nAlg == 0 || nAlg > IYAC_TCG_ALG_MAX || 28u + nAlg * 4u > primo) return 0;
    for (i = 0; i < nAlg; i++) {
        alg[i] = Le16(spec + 28 + i * 4u);
        dim[i] = Le16(spec + 30 + i * 4u);
        if (dim[i] == 0 || dim[i] > IYAC_TCG_DIGEST_MAX) return 0;
        if (alg[i] == IYAC_TCG_ALG_SHA256 || (alg[i] == IYAC_TCG_ALG_SHA1 && scelto != IYAC_TCG_ALG_SHA256)) {
            scelto = alg[i];
            sceltoDim = dim[i];
        }
    }
    if (scelto == 0) return 0;
    r->algoritmo = scelto;
    pos = 32u + primo;
    for (n = 0; pos < len; n++) {
        unsigned pcr, tipo, quanti, k, dimEvento;
        const unsigned char *trovato = NULL;
        if (n >= 4u * IYAC_TCG_EVENTI_MAX) {
            r->troncato = 1;
            break;
        }
        if (len - pos < 12u) {
            if (TuttiZero(log + pos, len - pos)) break;                              /* coda di zeri */
            goto rotto;
        }
        pcr = Le32(log + pos);
        tipo = Le32(log + pos + 4);
        quanti = Le32(log + pos + 8);
        if (pcr == 0 && tipo == 0 && quanti == 0) break;                            /* coda di zeri */
        if (quanti == 0 || quanti > nAlg) goto rotto;
        pos += 12u;
        for (k = 0; k < quanti; k++) {
            unsigned a, j, d = 0;
            if (len - pos < 2u) goto rotto;
            a = Le16(log + pos);
            for (j = 0; j < nAlg; j++) if (alg[j] == a) d = dim[j];
            if (d == 0 || len - pos - 2u < d) goto rotto;
            if (a == scelto) trovato = log + pos + 2;
            pos += 2u + d;
        }
        if (len - pos < 4u) goto rotto;
        dimEvento = Le32(log + pos);
        if (dimEvento > len - pos - 4u) goto rotto;
        pos += 4u + dimEvento;
        if (pcr == 0 && tipo != IYAC_TCG_EV_NO_ACTION && trovato != NULL) Prendi(tipo, trovato, sceltoDim, out, outMax, r);
    }
    r->letto = 1;
    return 1;
rotto:
    memset(r, 0, sizeof(*r));      /* un log rotto non dà un'impronta: mai metà */
    return 0;
}

/* Il testo numero `n` (da 1) dell'area dei testi tra `p` e `fine`. Solo ASCII stampabile, tagliato. */
static void Testo(const unsigned char *p, const unsigned char *fine, unsigned n, char *out)
{
    unsigned i, k = 0;

    out[0] = 0;
    if (n == 0) return;
    for (i = 1; i < n; i++) {
        while (p < fine && *p != 0) p++;
        if (p >= fine) return;
        p++;
    }
    while (p < fine && *p != 0 && k + 1 < IYAC_BIOS_TESTO_MAX) {
        out[k++] = (*p >= 0x20 && *p < 0x7F) ? (char)*p : '?';
        p++;
    }
    while (k > 0 && out[k - 1] == ' ') k--;
    out[k] = 0;
}

int IyacSmbiosScheda(const unsigned char *tab, unsigned len, char produttore[IYAC_BIOS_TESTO_MAX], char prodotto[IYAC_BIOS_TESTO_MAX])
{
    unsigned pos = 0, n;

    produttore[0] = prodotto[0] = 0;
    if (tab == NULL) return 0;
    for (n = 0; n < IYAC_SMBIOS2_MAX_STRUTTURE && len - pos >= 4u; n++) {
        unsigned tipo = tab[pos], dim = tab[pos + 1], fine;
        if (dim < 4u || dim > len - pos) return 0;
        fine = pos + dim;
        while (fine + 1u < len && !(tab[fine] == 0 && tab[fine + 1] == 0)) fine++;
        if (fine + 1u >= len) return 0;
        if (tipo == 2u && dim >= 6u) {
            Testo(tab + pos + dim, tab + fine + 1, tab[pos + 4], produttore);
            Testo(tab + pos + dim, tab + fine + 1, tab[pos + 5], prodotto);
            return produttore[0] != 0 && prodotto[0] != 0;
        }
        if (tipo == 127u) return 0;
        pos = fine + 2u;
        if (pos >= len) return 0;
    }
    return 0;
}

static int Uguale(const unsigned short *p, const char *cerca)
{
    while (*cerca) {
        unsigned short c = *p;
        if (c >= 'a' && c <= 'z') c = (unsigned short)(c - 32);
        if (c != (unsigned char)*cerca) return 0;
        p++;
        cerca++;
    }
    return 1;
}

int IyacHwidMousePs2(const unsigned short *hwid)
{
    unsigned i;

    if (hwid == NULL) return 0;
    for (i = 0; i < 256u && hwid[i] != 0; i++) {
        if (Uguale(hwid + i, "PNP0F") || Uguale(hwid + i, "VEN_PNP&DEV_0F")) return 1;
    }
    return 0;
}
