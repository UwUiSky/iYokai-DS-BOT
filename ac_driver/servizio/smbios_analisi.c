/*
 * ac_driver/servizio/smbios_analisi.c
 * ===================================
 * Cerca la struttura SMBIOS tipo 0 e ne copia produttore, versione e data (testi ripuliti e tagliati).
 * Funzione pura, provata con un compilatore normale. Funzioni coperte: SPEC D.18, D187.
 */
#include <string.h>
#include "smbios_analisi.h"

#define IYAC_SMBIOS_MAX_STRUTTURE 512u
#define IYAC_SMBIOS_TIPO_FINE     127u

/* Il testo numero `n` (da 1) dell'area dei testi che comincia a `p` e finisce a `fine`. Solo ASCII stampabile. */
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
    while (p < fine && *p != 0 && k + 1 < IYAC_SMBIOS_TESTO_MAX) {
        out[k++] = (*p >= 0x20 && *p < 0x7F) ? (char)*p : '?';
        p++;
    }
    out[k] = 0;
}

int IyacSmbiosTipo0(const unsigned char *tab, unsigned len, IYAC_SMBIOS_BIOS *out)
{
    unsigned pos = 0, n;

    memset(out, 0, sizeof(*out));
    out->maggiore = 0xFFu;
    out->minore = 0xFFu;
    for (n = 0; n < IYAC_SMBIOS_MAX_STRUTTURE; n++) {
        unsigned tipo, dim, testi;

        if (pos + 4 > len) return 0;
        tipo = tab[pos];
        dim = tab[pos + 1];
        if (dim < 4 || pos + dim > len) return 0;
        /* L'area dei testi finisce con due zeri di seguito. */
        testi = pos + dim;
        while (testi + 1 < len && !(tab[testi] == 0 && tab[testi + 1] == 0)) testi++;
        if (testi + 1 >= len) return 0;
        if (tipo == 0) {
            const unsigned char *fine = tab + testi + 1;
            if (dim < 0x12) return 0;
            Testo(tab + pos + dim, fine, tab[pos + 4], out->produttore);
            Testo(tab + pos + dim, fine, tab[pos + 5], out->versione);
            Testo(tab + pos + dim, fine, tab[pos + 8], out->data);
            if (dim >= 0x18) {
                out->maggiore = tab[pos + 0x14];
                out->minore = tab[pos + 0x15];
            }
            out->trovato = 1;
            return 1;
        }
        if (tipo == IYAC_SMBIOS_TIPO_FINE) return 0;
        pos = testi + 2;
    }
    return 0;
}
