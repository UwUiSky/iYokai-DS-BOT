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

/* Copia con tetto (al posto di strcpy, vietato da /sdl): tronca e chiude sempre la stringa. */
static void CopiaTesto(char *dest, size_t cap, const char *src)
{
    size_t l = strlen(src);
    if (l >= cap) l = cap - 1;
    memcpy(dest, src, l);
    dest[l] = '\0';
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
        } else if (strcmp(c[0], "impostazioni") == 0 && n == 3) {
            int ip = IyacOverlayCercaNome(d, c[1]);
            char *q = c[2];
            if (ip < 0) { d->righeScartate++; continue; }
            while (q != NULL && d->programmi[ip].nCartelle < IYAC_OV_CARTELLE_MAX) {
                char *prossima = strchr(q, ',');
                if (prossima != NULL) *prossima++ = '\0';
                /* Solo un nome di cartella semplice: niente separatori, niente «..». */
                if (Copia(d->programmi[ip].cartelle[d->programmi[ip].nCartelle], q) && strpbrk(q, "\\/:") == NULL && strstr(q, "..") == NULL) {
                    d->programmi[ip].nCartelle++;
                } else {
                    d->righeScartate++;
                }
                q = prossima;
            }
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

/* ---------------------------------------------------------------- impostazioni locali di Discord */

static int ContieneOverlay(const char *k)
{
    unsigned i;
    for (i = 0; k[i] != 0; i++) {
        if (Minuscola(k[i]) == 'o' && Minuscola(k[i + 1]) == 'v' && Minuscola(k[i + 2]) == 'e' && Minuscola(k[i + 3]) == 'r' &&
            Minuscola(k[i + 4]) == 'l' && Minuscola(k[i + 5]) == 'a' && Minuscola(k[i + 6]) == 'y') return 1;
        if (k[i + 1] == 0) break;
    }
    return 0;
}

/* Legge una stringa JSON da testo[*p] (che è '"'): copia fino a cap-1 byte stampabili, salta le sequenze con «\». */
static int LeggiStringa(const char *t, unsigned len, unsigned *p, char *out, unsigned cap)
{
    unsigned k = 0;
    int pulita = 1;
    (*p)++;
    while (*p < len && t[*p] != '"') {
        unsigned char c = (unsigned char)t[*p];
        if (c == '\\') { pulita = 0; (*p) += 2; continue; }
        if (c < 0x20 || c >= 0x7F) pulita = 0;
        if (k + 1 < cap) out[k++] = (c >= 0x20 && c < 0x7F) ? (char)c : '?';
        else pulita = 0;
        (*p)++;
    }
    out[k] = 0;
    if (*p >= len) return -1;
    (*p)++;
    return pulita;
}

void IyacOverlayImpostazioni(const char *testo, unsigned len, IYAC_OV_IMPOSTAZIONI *out)
{
    unsigned p = 0;
    memset(out, 0, sizeof(*out));
    if (testo == NULL) return;
    if (len > IYAC_OV_FILE_IMPOSTAZIONI_MAX) len = IYAC_OV_FILE_IMPOSTAZIONI_MAX;
    while (p < len) {
        char chiave[IYAC_OV_IMPOSTAZIONE_TESTO];
        int pulita;
        unsigned q;
        if (testo[p] != '"') { p++; continue; }
        pulita = LeggiStringa(testo, len, &p, chiave, sizeof(chiave));
        if (pulita < 0) return;
        q = p;
        while (q < len && (testo[q] == ' ' || testo[q] == '\t' || testo[q] == '\r' || testo[q] == '\n')) q++;
        if (q >= len || testo[q] != ':') continue;           /* era un valore, non una chiave */
        p = q + 1;
        while (p < len && (testo[p] == ' ' || testo[p] == '\t' || testo[p] == '\r' || testo[p] == '\n')) p++;
        if (!ContieneOverlay(chiave)) continue;
        if (out->n >= IYAC_OV_IMPOSTAZIONI_MAX) { out->scartate++; continue; }
        {
            IYAC_OV_VOCE *v = &out->voci[out->n];
            CopiaTesto(v->chiave, sizeof(v->chiave), chiave);
            CopiaTesto(v->valore, sizeof(v->valore), "?");
            if (p + 4 <= len && memcmp(testo + p, "true", 4) == 0) { CopiaTesto(v->valore, sizeof(v->valore), "true"); v->tipo = 1; }
            else if (p + 5 <= len && memcmp(testo + p, "false", 5) == 0) { CopiaTesto(v->valore, sizeof(v->valore), "false"); v->tipo = 1; }
            else if (p < len && testo[p] == '"') {
                char val[IYAC_OV_IMPOSTAZIONE_TESTO];
                unsigned r = p;
                if (LeggiStringa(testo, len, &r, val, sizeof(val)) == 1) { CopiaTesto(v->valore, sizeof(v->valore), val); v->tipo = 3; }
            } else if (p < len && ((testo[p] >= '0' && testo[p] <= '9') || testo[p] == '-')) {
                unsigned k = 0;
                while (p + k < len && k + 1 < sizeof(v->valore) && ((testo[p + k] >= '0' && testo[p + k] <= '9') || testo[p + k] == '-' || testo[p + k] == '.')) {
                    v->valore[k] = testo[p + k];
                    k++;
                }
                v->valore[k] = 0;
                v->tipo = 2;
            }
            out->n++;
        }
    }
}

int IyacOverlaySpentoNelleImpostazioni(const IYAC_OV_IMPOSTAZIONI *i)
{
    unsigned k;
    int visto = 0;
    for (k = 0; k < i->n; k++) {
        if (i->voci[k].tipo != 1) continue;
        if (strcmp(i->voci[k].valore, "true") == 0) return 0;
        visto = 1;
    }
    return visto ? 1 : -1;
}

int IyacOverlayCatturaEsito(int riuscita, unsigned campioni, unsigned nonNeri)
{
    if (!riuscita || campioni == 0) return IYAC_OV_CATTURA_FALLITA;
    /* Meno di 1 pixel su 1000 con colore = nera. */
    return (nonNeri * 1000u / campioni) == 0 ? IYAC_OV_CATTURA_NERA : IYAC_OV_CATTURA_CONTENUTO;
}

/* ---------------------------------------------------------------- forma del risultato dell'aiutante */

static int TestoChiuso(const char *t, unsigned cap)
{
    unsigned i;
    for (i = 0; i < cap; i++) {
        if (t[i] == 0) return 1;
        if ((unsigned char)t[i] < 0x20 || (unsigned char)t[i] >= 0x7F) return 0;
    }
    return 0;      /* manca il terminatore */
}

int IyacAiutanteConvalida(const IYAC_AIU_RISULTATO *r, unsigned bytes, unsigned nProgrammi)
{
    unsigned i;
    if (r == NULL || bytes != sizeof(*r) || r->magic != IYAC_AIU_MAGIC || r->dimensione != sizeof(*r)) return 0;
    if (r->nFinestre > IYAC_AIU_FINESTRE_MAX || r->imp.n > IYAC_OV_IMPOSTAZIONI_MAX) return 0;
    if (r->giocoVisto > 1 || r->impLetto > 1) return 0;
    if (r->impProgramma < -1 || (r->impProgramma >= 0 && (unsigned)r->impProgramma >= nProgrammi)) return 0;
    for (i = 0; i < r->nFinestre; i++) {
        const IYAC_AIU_FINESTRA *f = &r->finestre[i];
        if (f->copre > 100 || f->cattura < -1 || f->cattura > IYAC_OV_CATTURA_NERA) return 0;
        if ((f->flags & ~IYAC_AIU_FLAG_VALIDI) != 0) return 0;
        if (!TestoChiuso(f->exe, sizeof(f->exe)) || !TestoChiuso(f->classe, sizeof(f->classe))) return 0;
    }
    for (i = 0; i < r->imp.n; i++) {
        const IYAC_OV_VOCE *v = &r->imp.voci[i];
        if (v->tipo < 0 || v->tipo > 3) return 0;
        if (!TestoChiuso(v->chiave, sizeof(v->chiave)) || !TestoChiuso(v->valore, sizeof(v->valore))) return 0;
    }
    return 1;
}
