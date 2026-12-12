/*
 * ac_driver/servizio/overlay_analisi.c
 * ====================================
 * Lettura dei dati degli overlay noti, confronto dei nomi e giudizio sulle finestre sopra il gioco.
 * Funzioni pure, provate con un compilatore normale. Funzioni coperte: SPEC D.18, D188.
 */
#include <string.h>
#include "overlay_analisi.h"

static char Minuscola(char c) { return (c >= 'A' && c <= 'Z') ? (char)(c + 32) : c; }

int IyacOverlayCorrisponde(const char *m, const char *n)
{
    const char *stella = NULL, *ripresa = NULL;
    while (*n) {
        if (*m == '*') { stella = m++; ripresa = n; }
        else if (*m == '?' || Minuscola(*m) == Minuscola(*n)) { if (*m) m++; n++; }
        else if (stella) { m = stella + 1; n = ++ripresa; }
        else return 0;
    }
    while (*m == '*') m++;
    return *m == '\0';
}

/* Spezza `riga` in campi separati da | (al massimo `max`); restituisce quanti. */
static unsigned Campi(char *riga, char **campo, unsigned max)
{
    unsigned n = 0;
    char *p = riga;
    while (n < max) {
        campo[n++] = p;
        p = strchr(p, '|');
        if (p == NULL) break;
        *p++ = '\0';
    }
    return n;
}

static int Copia(char *dest, const char *src)
{
    size_t l = strlen(src);
    if (l == 0 || l >= IYAC_OV_CAMPO) return 0;
    memcpy(dest, src, l + 1);
    return 1;
}

void IyacOverlayCarica(const char *testo, unsigned len, IYAC_OV_DATI *d)
{
    unsigned i = 0;
    memset(d, 0, sizeof(*d));
    while (i < len) {
        char riga[256], *c[4];
        unsigned l = 0, n;
        while (i < len && testo[i] != '\n') { if (l + 1 < sizeof(riga)) riga[l++] = testo[i]; i++; }
        i++;
        while (l > 0 && (riga[l - 1] == '\r' || riga[l - 1] == ' ')) l--;
        riga[l] = '\0';
        if (l == 0 || riga[0] == '#') continue;
        n = Campi(riga, c, 4);
        if (strcmp(c[0], "programma") == 0 && n == 3 && d->nProgrammi < IYAC_OV_NOMI_MAX) {
            IYAC_OV_PROGRAMMA *p = &d->programmi[d->nProgrammi];
            char *exe[IYAC_OV_EXE_MAX + 1], *q = c[2];
            unsigned k, ne = 0;
            if (!Copia(p->nome, c[1])) { d->righeScartate++; continue; }
            while (ne < IYAC_OV_EXE_MAX + 1) { exe[ne++] = q; q = strchr(q, ','); if (!q) break; *q++ = '\0'; }
            for (k = 0; k < ne && k < IYAC_OV_EXE_MAX; k++) {
                if (Copia(p->exe[p->nExe], exe[k])) p->nExe++;
            }
            if (p->nExe == 0 || ne > IYAC_OV_EXE_MAX) { if (p->nExe == 0) { d->righeScartate++; memset(p, 0, sizeof(*p)); continue; } d->righeScartate++; }
            d->nProgrammi++;
        } else if (strcmp(c[0], "oggetto") == 0 && n == 4 && d->nOggetti < IYAC_OV_OGGETTI_MAX) {
            IYAC_OV_OGGETTO *o = &d->oggetti[d->nOggetti];
            IYAC_OV_TIPO t = strcmp(c[2], "sezione") == 0 ? IYAC_OV_SEZIONE : strcmp(c[2], "evento") == 0 ? IYAC_OV_EVENTO
                           : strcmp(c[2], "mutex") == 0 ? IYAC_OV_MUTEX : strcmp(c[2], "pipe") == 0 ? IYAC_OV_PIPE : 0;
            if (t == 0 || !Copia(o->nome, c[1]) || !Copia(o->modello, c[3])) { d->righeScartate++; memset(o, 0, sizeof(*o)); continue; }
            o->tipo = t;
            d->nOggetti++;
        } else {
            d->righeScartate++;
        }
    }
}

int IyacOverlayProgrammaNoto(const IYAC_OV_DATI *d, const char *exe)
{
    unsigned i, k;
    for (i = 0; i < d->nProgrammi; i++)
        for (k = 0; k < d->programmi[i].nExe; k++)
            if (IyacOverlayCorrisponde(d->programmi[i].exe[k], exe)) return (int)i;
    return -1;
}

int IyacOverlayCercaNome(const IYAC_OV_DATI *d, const char *nome)
{
    unsigned i;
    for (i = 0; i < d->nProgrammi; i++) if (strcmp(d->programmi[i].nome, nome) == 0) return (int)i;
    return -1;
}

unsigned IyacOverlayGiudicaFinestra(unsigned f)
{
    unsigned s = 0;
    if (f & IYAC_OV_F_ESCLUSA_CATTURA) s |= (f & IYAC_OV_F_COPRE_GIOCO) ? IYAC_OV_S_ESCLUSA_SUL_GIOCO : IYAC_OV_S_ESCLUSA;
    if ((f & IYAC_OV_F_TRASPARENTE) && (f & IYAC_OV_F_COPRE_GIOCO) && (f & IYAC_OV_F_IN_PRIMO_PIANO) && !(f & IYAC_OV_F_PROGRAMMA_NOTO)) {
        s |= IYAC_OV_S_SOPRA_NON_NOTA;
    }
    return s;
}

unsigned IyacOverlayCopertura(const long a[4], const long b[4])
{
    long l = a[0] > b[0] ? a[0] : b[0], t = a[1] > b[1] ? a[1] : b[1];
    long r = a[2] < b[2] ? a[2] : b[2], bo = a[3] < b[3] ? a[3] : b[3];
    long double area = (long double)(b[2] - b[0]) * (long double)(b[3] - b[1]);
    if (r <= l || bo <= t || area <= 0) return 0;
    return (unsigned)(((long double)(r - l) * (long double)(bo - t)) * 100.0L / area);
}

const char *IyacOverlayNomeSegnale(unsigned bit)
{
    switch (bit) {
    case IYAC_OV_S_ESCLUSA_SUL_GIOCO: return "finestra_esclusa_dalla_cattura_sul_gioco";
    case IYAC_OV_S_ESCLUSA:           return "finestra_esclusa_dalla_cattura";
    case IYAC_OV_S_SOPRA_NON_NOTA:    return "finestra_trasparente_sul_gioco_non_nota";
    default:                          return "sconosciuto";
    }
}
