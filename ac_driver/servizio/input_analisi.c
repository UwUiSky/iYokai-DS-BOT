/*
 * ac_driver/servizio/input_analisi.c
 * ==================================
 * Analisi pura dei dispositivi di input e dei tempi e movimenti dei loro rapporti (vedi input_analisi.h).
 * Ogni lettura di dati esterni ha i suoi limiti: lunghezze controllate, tetti fissi, nessun puntatore fuori dal buffer.
 * Funzioni coperte: SPEC D.18, AC6 voci 1-2.
 */
#include <string.h>
#include "input_analisi.h"

/* Radice quadrata senza la libreria matematica (Newton): il servizio e l'aiutante non devono dipendere da libm. */
static double IyacInRadice(double x)
{
    double r;
    int i;
    if (x <= 0) return 0;
    r = x >= 1 ? x : 1;
    for (i = 0; i < 64; i++) {
        double n = 0.5 * (r + x / r);
        if (n >= r) break;
        r = n;
    }
    return r;
}

unsigned IyacInFnv(unsigned h, const void *dati, unsigned n)
{
    const unsigned char *p = (const unsigned char *)dati;
    unsigned i;
    for (i = 0; i < n; i++) {
        h ^= p[i];
        h *= 16777619u;
    }
    return h;
}

/* ---------------------------------------------------------------- descrittore di configurazione */
int IyacInLeggiConfigurazione(const unsigned char *cfg, unsigned lunghezza, IYAC_IN_DISPOSITIVO *d)
{
    unsigned off, totale;
    int corrente = -1;      /* interfaccia a cui vanno gli endpoint (-1 = un'impostazione alternativa: si ignora) */

    d->descrittoreLetto = 0;
    d->nInterfacce = 0;
    if (cfg == NULL || lunghezza < 9 || lunghezza > IYAC_IN_CONFIG_MAX || cfg[0] < 9 || cfg[1] != 0x02) return 0;
    totale = (unsigned)cfg[2] | ((unsigned)cfg[3] << 8);
    if (totale < 9 || totale > lunghezza) return 0;
    off = cfg[0];
    while (off + 2 <= totale) {
        unsigned bl = cfg[off], tipo = cfg[off + 1];
        if (bl < 2 || off + bl > totale) return 0;           /* descrittore rotto: niente risultato a metà */
        if (tipo == 0x04 && bl >= 9) {
            if (cfg[off + 3] != 0) {
                corrente = -1;                              /* impostazione alternativa: non è una funzione in più */
            } else if (d->nInterfacce < IYAC_IN_INTERFACCE_MAX) {
                IYAC_IN_INTERFACCIA *i = &d->interfacce[d->nInterfacce];
                memset(i, 0, sizeof(*i));
                i->classe = cfg[off + 5];
                i->sottoclasse = cfg[off + 6];
                i->protocollo = cfg[off + 7];
                corrente = (int)d->nInterfacce++;
            } else {
                corrente = -1;
            }
        } else if (tipo == 0x05 && bl >= 7 && corrente >= 0) {
            IYAC_IN_INTERFACCIA *i = &d->interfacce[corrente];
            unsigned indirizzo = cfg[off + 2], attributi = cfg[off + 3];
            unsigned pacchetto = ((unsigned)cfg[off + 4] | ((unsigned)cfg[off + 5] << 8)) & 0x7FFu;
            unsigned intervallo = cfg[off + 6];
            i->nEndpoint++;
            if ((attributi & 3u) == 3u && (indirizzo & 0x80u) && intervallo != 0 &&
                (i->intervallo == 0 || intervallo < i->intervallo)) {
                i->intervallo = intervallo;
                i->pacchetto = pacchetto;
            }
        }
        off += bl;
    }
    d->descrittoreLetto = 1;
    return 1;
}

unsigned IyacInTipo(const IYAC_IN_DISPOSITIVO *d)
{
    unsigned t = 0, i;
    if (d->classe == 0x02) t |= IYAC_IN_T_SERIALE;
    for (i = 0; i < d->nHid && i < IYAC_IN_HID_MAX; i++) {
        const IYAC_IN_HID *h = &d->hid[i];
        if (h->pagina != 0x01) continue;
        if (h->uso == 0x02 || h->uso == 0x01) t |= IYAC_IN_T_MOUSE;
        else if (h->uso == 0x06 || h->uso == 0x07) t |= IYAC_IN_T_TASTIERA;
        else if (h->uso == 0x04 || h->uso == 0x05) t |= IYAC_IN_T_GAMEPAD;
    }
    for (i = 0; i < d->nInterfacce && i < IYAC_IN_INTERFACCE_MAX; i++) {
        const IYAC_IN_INTERFACCIA *f = &d->interfacce[i];
        if (f->classe == 0x03 && f->sottoclasse == 1 && f->protocollo == 2) t |= IYAC_IN_T_MOUSE;      /* boot mouse */
        if (f->classe == 0x03 && f->sottoclasse == 1 && f->protocollo == 1) t |= IYAC_IN_T_TASTIERA;   /* boot tastiera */
        if (f->classe == 0x02 && (f->sottoclasse == 0x06 || f->sottoclasse == 0x0D || f->sottoclasse == 0x0E)) t |= IYAC_IN_T_RETE;
        else if (f->classe == 0x02 || f->classe == 0x0A) t |= IYAC_IN_T_SERIALE;
        if ((f->classe == 0xE0 && f->sottoclasse == 0x01 && f->protocollo == 0x03) ||
            (f->classe == 0xEF && f->sottoclasse == 0x04 && f->protocollo == 0x01)) t |= IYAC_IN_T_RETE;  /* RNDIS */
        if (f->classe == 0x08) t |= IYAC_IN_T_ARCHIVIO;
        if (f->classe == 0xFF) t |= IYAC_IN_T_PRODUTTORE;
    }
    if (t & IYAC_IN_T_RETE) t &= ~IYAC_IN_T_SERIALE;   /* la parte dati di ECM/NCM non è una porta seriale */
    return t;
}

unsigned IyacInAnalizza(const IYAC_IN_DISPOSITIVO *d, int idNoto, int chipNoto)
{
    unsigned t = IyacInTipo(d), s = 0, i, mouse = 0, tastiere = 0;
    int puntatore = (t & (IYAC_IN_T_MOUSE | IYAC_IN_T_TASTIERA)) != 0;

    if (idNoto) s |= IYAC_IN_S_ID_NOTO;
    if (!puntatore) return s;
    if (chipNoto) s |= IYAC_IN_S_CHIP_PROGRAMMABILE;
    if (t & IYAC_IN_T_SERIALE) s |= IYAC_IN_S_COMPOSTO_SERIALE;
    if (t & IYAC_IN_T_RETE) s |= IYAC_IN_S_COMPOSTO_RETE;
    if (t & IYAC_IN_T_ARCHIVIO) s |= IYAC_IN_S_COMPOSTO_ARCHIVIO;
    if (!d->haProduttore && !d->haProdotto) s |= IYAC_IN_S_STRINGHE_VUOTE;
    for (i = 0; i < d->nHid && i < IYAC_IN_HID_MAX; i++) {
        if (d->hid[i].pagina != 0x01) continue;
        if (d->hid[i].uso == 0x02) mouse++;
        if (d->hid[i].uso == 0x06) tastiere++;
    }
    /* Un mouse vero ha una collezione mouse (a volte una tastiera per i tasti macro). Due mouse nello stesso
     * dispositivo sono tipici di chi passa il mouse vero e ne aggiunge uno comandato. */
    if (mouse >= 2) s |= IYAC_IN_S_HID_DOPPIO;
    return s;
}

const char *IyacInNomeSegnale(unsigned bit)
{
    switch (bit) {
    case IYAC_IN_S_ID_NOTO: return "input_id_noto";
    case IYAC_IN_S_CHIP_PROGRAMMABILE: return "input_chip_programmabile";
    case IYAC_IN_S_COMPOSTO_SERIALE: return "input_composto_seriale";
    case IYAC_IN_S_COMPOSTO_RETE: return "input_composto_rete";
    case IYAC_IN_S_COMPOSTO_ARCHIVIO: return "input_composto_archivio";
    case IYAC_IN_S_STRINGHE_VUOTE: return "input_stringhe_vuote";
    case IYAC_IN_S_HID_DOPPIO: return "input_mouse_doppio";
    default: return "sconosciuto";
    }
}

unsigned IyacInImpronta(const IYAC_IN_DISPOSITIVO *d)
{
    unsigned h = IYAC_IN_FNV_BASE, i, v[6];
    v[0] = d->classe; v[1] = d->sottoclasse; v[2] = d->protocollo; v[3] = d->nInterfacce; v[4] = d->nHid; v[5] = d->velocita;
    h = IyacInFnv(h, v, sizeof(v));
    for (i = 0; i < d->nInterfacce && i < IYAC_IN_INTERFACCE_MAX; i++) {
        const IYAC_IN_INTERFACCIA *f = &d->interfacce[i];
        v[0] = f->classe; v[1] = f->sottoclasse; v[2] = f->protocollo; v[3] = f->nEndpoint; v[4] = f->intervallo; v[5] = f->pacchetto;
        h = IyacInFnv(h, v, sizeof(v));
    }
    for (i = 0; i < d->nHid && i < IYAC_IN_HID_MAX; i++) {
        const IYAC_IN_HID *x = &d->hid[i];
        v[0] = x->pagina; v[1] = x->uso; v[2] = x->lunghezza; v[3] = x->pulsanti; v[4] = x->valori; v[5] = x->nodi;
        h = IyacInFnv(h, v, sizeof(v));
    }
    return h;
}

unsigned IyacInPeriodoEndpointUs(const IYAC_IN_DISPOSITIVO *d)
{
    unsigned i, migliore = 0;
    for (i = 0; i < d->nInterfacce && i < IYAC_IN_INTERFACCE_MAX; i++) {
        unsigned b = d->interfacce[i].intervallo, p;
        if (d->interfacce[i].classe != 0x03 || b == 0) continue;
        if (d->velocita >= 2) {
            if (b > 16) b = 16;
            p = 125u << (b - 1);           /* alta velocità: 2^(b-1) microframe da 125 µs */
        } else {
            p = b * 1000u;                 /* bassa e piena velocità: millisecondi */
        }
        if (migliore == 0 || p < migliore) migliore = p;
    }
    return migliore;
}

unsigned IyacInFormatoSeriale(const unsigned short *testo, unsigned caratteri)
{
    unsigned i, cifre = 0, esa = 0, alnum = 0;
    if (testo == NULL || caratteri == 0) return 0;
    for (i = 0; i < caratteri; i++) {
        unsigned short c = testo[i];
        if (c >= '0' && c <= '9') cifre++;
        else if ((c >= 'A' && c <= 'F') || (c >= 'a' && c <= 'f')) esa++;
        else if ((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z')) alnum++;
        else return 4;
    }
    if (cifre == caratteri) return 1;
    if (alnum == 0) return 2;
    return 3;
}

/* ---------------------------------------------------------------- tempi e movimento */
void IyacInMovimentoInizia(IYAC_IN_MOVIMENTO *m)
{
    memset(m, 0, sizeof(*m));
}

static int IyacInModulo(int dx, int dy)
{
    double v = IyacInRadice((double)dx * dx + (double)dy * dy);
    return v > 1e9 ? 1000000000 : (int)(v + 0.5);
}

static void IyacInChiudiTratto(IYAC_IN_MOVIMENTO *m)
{
    if (m->trattoN >= IYAC_IN_TRATTO_MIN && m->percorso >= IYAC_IN_TRATTO_PERCORSO) {
        double corda = IyacInRadice((double)m->sx * m->sx + (double)m->sy * m->sy);
        double media = m->sommaV / m->trattoN;
        m->tratti++;
        if (corda / m->percorso >= IYAC_IN_LINEARE_MIN) m->lineari++;
        if (m->nA >= 2 && media >= 2.0) {
            double ma = m->sommaA / m->nA;
            double var = m->sommaA2 / m->nA - ma * ma;
            if (var < 0) var = 0;
            if (IyacInRadice(var) <= IYAC_IN_ACC_RELATIVA * media) m->accCostante++;
        }
    }
    if (m->uguali >= IYAC_IN_UGUALI_MIN) m->sequenzeUguali++;
    m->trattoN = 0;
    m->sx = m->sy = 0;
    m->percorso = m->vPrec = m->sommaV = m->sommaA = m->sommaA2 = 0;
    m->nA = 0;
    m->uguali = 0;
    m->dxUg = m->dyUg = 0;
}

/* Giudica il rapporto di mezzo della finestra (1), ora che si conosce quello dopo (dx, dy al tempo us). */
static void IyacInGiudicaMezzo(IYAC_IN_MOVIMENTO *m, unsigned long long us, int dx, int dy, int dopoValido)
{
    int a = IyacInModulo(m->dx1, m->dy1);
    int prima = (m->n2 && m->t1 - m->t2 <= IYAC_IN_TRATTO_PAUSA_US) ? IyacInModulo(m->dx2, m->dy2) : 0;
    int dopo = (dopoValido && us - m->t1 <= IYAC_IN_TRATTO_PAUSA_US) ? IyacInModulo(dx, dy) : 0;
    int vicino = prima > dopo ? prima : dopo;
    if (vicino < 1) vicino = 1;
    if (a >= IYAC_IN_SCATTO_MIN && a >= IYAC_IN_SCATTO_VOLTE * vicino) m->scatti++;
    /* Inversione: dal rapporto di mezzo a quello dopo, verso opposto, entrambi veloci, entro 1,5 ms. */
    if (dopoValido && us - m->t1 <= 1500u && a >= IYAC_IN_INVERSIONE_MIN && IyacInModulo(dx, dy) >= IYAC_IN_INVERSIONE_MIN &&
        (long long)m->dx1 * dx + (long long)m->dy1 * dy < 0) {
        m->inversioni++;
    }
}

void IyacInMovimentoAggiungi(IYAC_IN_MOVIMENTO *m, unsigned long long us, int dx, int dy)
{
    if (m->haUltimo && us >= m->ultimoUs) {
        unsigned long long dt = us - m->ultimoUs;
        if (dt <= IYAC_IN_PAUSA_US) {
            m->intervalli++;
            m->sommaInt += (double)dt;
            m->sommaInt2 += (double)dt * (double)dt;
            if (m->minIntUs == 0 || (dt > 0 && dt < m->minIntUs)) m->minIntUs = (unsigned)(dt == 0 ? 1 : dt);
        }
    }
    if (m->haUltimo && us < m->ultimoUs) us = m->ultimoUs;   /* orologio che torna indietro: si tiene l'ultimo */
    m->ultimoUs = us;
    m->haUltimo = 1;
    m->rapporti++;
    if (dx == 0 && dy == 0) return;
    if (dx > 100000 || dx < -100000 || dy > 100000 || dy < -100000) return;   /* valori assurdi: non sono movimento */

    m->movimenti++;
    if (m->n1) IyacInGiudicaMezzo(m, us, dx, dy, 1);
    if (m->trattoN > 0 && us - m->ultimoMovUs > IYAC_IN_TRATTO_PAUSA_US) IyacInChiudiTratto(m);
    {
        int v = IyacInModulo(dx, dy);
        if (m->trattoN > 0) {
            double a = (double)v - m->vPrec;
            m->sommaA += a;
            m->sommaA2 += a * a;
            m->nA++;
        }
        m->vPrec = v;
        m->sommaV += v;
        m->percorso += v;
        m->sx += dx;
        m->sy += dy;
        m->trattoN++;
        if (dx == m->dxUg && dy == m->dyUg && (v >= IYAC_IN_UGUALI_PASSO)) {
            m->uguali++;
        } else {
            if (m->uguali >= IYAC_IN_UGUALI_MIN) m->sequenzeUguali++;
            m->uguali = 1;
            m->dxUg = dx;
            m->dyUg = dy;
        }
    }
    m->ultimoMovUs = us;
    m->dx2 = m->dx1; m->dy2 = m->dy1; m->t2 = m->t1; m->n2 = m->n1;
    m->dx1 = dx; m->dy1 = dy; m->t1 = us; m->n1 = 1;
}

void IyacInMovimentoChiudi(IYAC_IN_MOVIMENTO *m)
{
    if (m->n1) IyacInGiudicaMezzo(m, 0, 0, 0, 0);
    m->n1 = m->n2 = 0;
    IyacInChiudiTratto(m);
}

unsigned IyacInMediaUs(const IYAC_IN_MOVIMENTO *m)
{
    return m->intervalli ? (unsigned)(m->sommaInt / m->intervalli + 0.5) : 0;
}

unsigned IyacInCvX1000(const IYAC_IN_MOVIMENTO *m)
{
    double media, var;
    if (m->intervalli < 2) return 0;
    media = m->sommaInt / m->intervalli;
    if (media <= 0) return 0;
    var = m->sommaInt2 / m->intervalli - media * media;
    if (var < 0) var = 0;
    var = IyacInRadice(var) / media * 1000.0;
    return var > 1000000.0 ? 1000000u : (unsigned)(var + 0.5);
}

void IyacInStatDa(const IYAC_IN_MOVIMENTO *m, IYAC_AIN_STAT *s)
{
    s->rapporti = m->rapporti;
    s->intervalli = m->intervalli;
    s->mediaUs = IyacInMediaUs(m);
    s->cvX1000 = IyacInCvX1000(m);
    s->minUs = m->minIntUs;
    s->tratti = m->tratti;
    s->lineari = m->lineari;
    s->accCostante = m->accCostante;
    s->scatti = m->scatti;
    s->inversioni = m->inversioni;
    s->uguali = m->sequenzeUguali;
    s->movimenti = m->movimenti;
}

int IyacAinConvalida(const IYAC_AIN_RISULTATO *r, unsigned bytes)
{
    unsigned i;
    if (r == NULL || bytes != sizeof(*r) || r->magic != IYAC_AIN_MAGIC || r->dimensione != sizeof(*r)) return 0;
    if (r->nDispositivi > IYAC_AIN_DISP_MAX || r->durataMs > 120000u) return 0;
    for (i = 0; i < r->nDispositivi; i++) {
        const IYAC_AIN_STAT *s = &r->d[i];
        if (s->tipo != IYAC_AIN_T_MOUSE && s->tipo != IYAC_AIN_T_GAMEPAD) return 0;
        if (s->vid > 0xFFFFu || s->pid > 0xFFFFu) return 0;
        if (s->intervalli > s->rapporti || s->movimenti > s->rapporti || s->tratti > s->movimenti) return 0;
        if (s->lineari > s->tratti || s->accCostante > s->tratti) return 0;
        if (s->rapporti > 2000000u) return 0;   /* più di 16 kHz per due minuti: non è un dispositivo */
    }
    for (; i < IYAC_AIN_DISP_MAX; i++) {
        const unsigned char *p = (const unsigned char *)&r->d[i];
        unsigned k;
        for (k = 0; k < sizeof(r->d[i]); k++) if (p[k] != 0) return 0;   /* le voci non usate restano a zero */
    }
    return 1;
}

/* Soglie PROVVISORIE (da fissare con prove su mouse veri e su KMBox/Arduino in laboratorio). */
#define IYAC_IN_MIN_TRATTI      30u
#define IYAC_IN_LINEARI_PCT     40u
#define IYAC_IN_ACC_PCT         30u
#define IYAC_IN_IMPOSSIBILI_MIN 5u
#define IYAC_IN_UGUALI_SOGLIA   5u
#define IYAC_IN_INTERVALLI_MIN  500u
#define IYAC_IN_FISSI_MIN       2000u
#define IYAC_IN_FISSI_CV        10u      /* coefficiente di variazione sotto l'1%: più regolare dell'orologio di Windows */

unsigned IyacInMovimentoSegnali(const IYAC_AIN_STAT *s, unsigned periodoUs)
{
    unsigned r = 0;
    if (s->tratti >= IYAC_IN_MIN_TRATTI) {
        if (s->lineari * 100u >= s->tratti * IYAC_IN_LINEARI_PCT) r |= IYAC_IN_M_LINEARE;
        if (s->accCostante * 100u >= s->tratti * IYAC_IN_ACC_PCT) r |= IYAC_IN_M_ACC_COSTANTE;
    }
    if (s->scatti + s->inversioni >= IYAC_IN_IMPOSSIBILI_MIN) r |= IYAC_IN_M_IMPOSSIBILE;
    if (s->uguali >= IYAC_IN_UGUALI_SOGLIA) r |= IYAC_IN_M_UGUALI;
    /* La media include le raffiche (messaggi accodati), ma su tanti intervalli non può scendere sotto il periodo dell'endpoint. */
    if (periodoUs != 0 && s->intervalli >= IYAC_IN_INTERVALLI_MIN && s->mediaUs != 0 && (unsigned long long)s->mediaUs * 10u < (unsigned long long)periodoUs * 8u) {
        r |= IYAC_IN_M_OLTRE_ENDPOINT;
    }
    if (s->intervalli >= IYAC_IN_FISSI_MIN && s->cvX1000 <= IYAC_IN_FISSI_CV) r |= IYAC_IN_M_TEMPI_FISSI;
    return r;
}

const char *IyacInNomeMovimento(unsigned bit)
{
    switch (bit) {
    case IYAC_IN_M_LINEARE: return "input_movimento_troppo_lineare";
    case IYAC_IN_M_ACC_COSTANTE: return "input_accelerazione_costante";
    case IYAC_IN_M_IMPOSSIBILE: return "input_correzioni_impossibili";
    case IYAC_IN_M_UGUALI: return "input_rapporti_identici_di_fila";
    case IYAC_IN_M_OLTRE_ENDPOINT: return "input_frequenza_oltre_endpoint";
    case IYAC_IN_M_TEMPI_FISSI: return "input_tempi_fissi";
    default: return "sconosciuto";
    }
}
