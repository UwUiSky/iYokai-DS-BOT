/*
 * ac_driver/servizio/pcie_analisi.c
 * =================================
 * Legge la catena delle capacità (standard ed estese) e il collegamento di una funzione PCI Express
 * e lo confronta con quello della porta sopra: il collegamento sta nel chipset e una scheda non lo falsa.
 * Funzioni coperte: SPEC D.18, D189 (DMA_COERENZA.md 2.1, 2.2, 7.4).
 */
#include <string.h>
#include "pcie_analisi.h"

static unsigned Le16(const unsigned char *p) { return (unsigned)p[0] | ((unsigned)p[1] << 8); }
static unsigned Le32(const unsigned char *p) { return (unsigned)p[0] | ((unsigned)p[1] << 8) | ((unsigned)p[2] << 16) | ((unsigned)p[3] << 24); }

static unsigned Fnv(unsigned h, unsigned v) { unsigned i; for (i = 0; i < 2; i++) { h ^= (v >> (8 * i)) & 0xFFu; h *= 16777619u; } return h; }

/* Cerca la capacità PCI Express nella catena standard (al più 48 passi, indirizzi allineati). */
static int TrovaPcie(const unsigned char *cfg, unsigned lunghezza, unsigned *offset)
{
    unsigned ptr, passi;
    if (lunghezza < 0x40 || (cfg[0x06] & 0x10) == 0) return 0;
    ptr = cfg[0x34] & 0xFCu;
    for (passi = 0; passi < 48 && ptr >= 0x40 && ptr + 2 <= lunghezza; passi++) {
        if (cfg[ptr] == 0x10) { *offset = ptr; return 1; }
        ptr = cfg[ptr + 1] & 0xFCu;
    }
    return 0;
}

void IyacPcieAnalizza(const unsigned char *cfg, unsigned lunghezza, IYAC_PCIE_INFO *r)
{
    unsigned cap = 0, ptr, passi;
    unsigned char visto[IYAC_PCIE_BYTES / 4 / 8];

    memset(r, 0, sizeof(*r));
    if (cfg == NULL || lunghezza < 256) return;
    if (lunghezza > IYAC_PCIE_BYTES) lunghezza = IYAC_PCIE_BYTES;
    r->letto = 1;
    r->lunghezza = lunghezza;

    r->firma = 2166136261u;
    /* Capacità standard: VPD e firma del profilo. */
    if ((cfg[0x06] & 0x10) != 0) {
        unsigned q = cfg[0x34] & 0xFCu, k;
        for (k = 0; k < 48 && q >= 0x40 && q + 2 <= 256; k++) {
            r->firma = Fnv(r->firma, cfg[q]);
            r->firma = Fnv(r->firma, q);
            if (cfg[q] == 0x03) r->vpd = 1;
            q = cfg[q + 1] & 0xFCu;
        }
    }
    if ((cfg[0x0E] & 0x7Fu) == 0) {
        r->romValore = Le32(cfg + 0x30);
        r->romBar = (r->romValore != 0 && r->romValore != 0xFFFFFFFFu);
        r->romAbilitata = r->romBar && (r->romValore & 1u) != 0;
    }

    if (!TrovaPcie(cfg, lunghezza, &cap) || cap + 0x14 > 256) return;
    r->haPcie = 1;
    r->tipoPorta = (Le16(cfg + cap + 2) >> 4) & 0xFu;
    r->velMax = Le32(cfg + cap + 0x0C) & 0xFu;
    r->larMax = (Le32(cfg + cap + 0x0C) >> 4) & 0x3Fu;
    r->velCorr = Le16(cfg + cap + 0x12) & 0xFu;
    r->larCorr = (Le16(cfg + cap + 0x12) >> 4) & 0x3Fu;
    r->xilinx7 = (r->velMax >= 1 && r->velMax <= 2 && r->larMax >= 1 && r->larMax <= 8);

    if (lunghezza < IYAC_PCIE_BYTES) return;         /* senza lo spazio esteso non c'è catena da guardare */
    r->spazioEsteso = 1;

    {
        unsigned testa = Le32(cfg + 0x100);
        if (testa == 0 || testa == 0xFFFFFFFFu) { r->catenaVuota = 1; return; }
    }
    memset(visto, 0, sizeof(visto));
    ptr = 0x100;
    for (passi = 0; passi < IYAC_PCIE_CATENA_PASSI; passi++) {
        unsigned testa, id, prossimo;
        if (ptr < 0x100 || (ptr & 3u) != 0 || ptr + 4 > IYAC_PCIE_BYTES) { r->catenaRotta = 1; return; }
        if (visto[ptr / 4 / 8] & (1u << ((ptr / 4) % 8))) { r->catenaRotta = 1; return; }
        visto[ptr / 4 / 8] |= (unsigned char)(1u << ((ptr / 4) % 8));

        testa = Le32(cfg + ptr);
        id = testa & 0xFFFFu;
        prossimo = (testa >> 20) & 0xFFCu;
        if (r->nCap < IYAC_PCIE_CAPS_MAX) {
            r->capId[r->nCap] = id;
            r->capOffset[r->nCap] = ptr;
            r->nCap++;
        }
        r->firma = Fnv(r->firma, id);
        r->firma = Fnv(r->firma, ptr);
        if (id == IYAC_PCIE_CAP_AER) {
            r->aer = 1;
            if (ptr + 0x18 <= IYAC_PCIE_BYTES) {
                r->aerUncor = Le32(cfg + ptr + 4);
                r->aerCor = Le32(cfg + ptr + 0x10);
            }
        }
        if (id == IYAC_PCIE_CAP_SRIOV && ptr + 0x1C <= IYAC_PCIE_BYTES) {
            r->sriov = 1;
            r->sriovAbilitato = (Le16(cfg + ptr + 8) & 1u) != 0;
            r->sriovTotali = Le16(cfg + ptr + 0x0E);
            r->sriovAttivi = Le16(cfg + ptr + 0x10);
            r->sriovOffset = Le16(cfg + ptr + 0x14);
            r->sriovPasso = Le16(cfg + ptr + 0x16);
            r->sriovIdVf = Le16(cfg + ptr + 0x1A);
        }
        if (id == IYAC_PCIE_CAP_DSN && ptr + 12 <= IYAC_PCIE_BYTES) {
            r->dsn = 1;
            r->dsnZero = (Le32(cfg + ptr + 4) == 0 && Le32(cfg + ptr + 8) == 0);
        }
        if (id == IYAC_PCIE_CAP_ATS && ptr + 8 <= IYAC_PCIE_BYTES) {
            r->ats = 1;
            r->atsAbilitato = (Le16(cfg + ptr + 6) & 0x8000u) != 0;   /* ATS Control: bit Enable */
        }
        if (prossimo == 0) return;
        ptr = prossimo;
    }
    r->catenaRotta = 1;
}

unsigned IyacPcieConfronta(const IYAC_PCIE_INFO *d, const IYAC_PCIE_INFO *porta)
{
    unsigned s = 0;
    if (d == NULL || !d->haPcie) return 0;

    if (d->tipoPorta != IYAC_PCIE_TIPO_ENDPOINT && d->tipoPorta != IYAC_PCIE_TIPO_LEGACY &&
        d->tipoPorta != IYAC_PCIE_TIPO_RC_ENDPOINT && d->tipoPorta != IYAC_PCIE_TIPO_PCIE_PCI) {
        s |= IYAC_PCIE_S_TIPO_PORTA_STRANO;       /* un'endpoint che dice di essere una porta */
    }
    if (d->velCorr > d->velMax || d->larCorr > d->larMax) s |= IYAC_PCIE_S_LINK_OLTRE_MASSIMO;
    if (d->spazioEsteso == 0) s |= IYAC_PCIE_S_SPAZIO_TRONCATO;
    if (d->catenaRotta) s |= IYAC_PCIE_S_CATENA_ROTTA;
    if (d->spazioEsteso && d->catenaVuota) s |= IYAC_PCIE_S_SENZA_CATENA;
    if (d->atsAbilitato) s |= IYAC_PCIE_S_ATS_ABILITATO;
    if (d->dsn && d->dsnZero) s |= IYAC_PCIE_S_DSN_ZERO;
    if (d->sriov && (d->sriovAttivi > d->sriovTotali || (d->sriovAbilitato && d->sriovAttivi != 0 && (d->sriovOffset == 0 || d->sriovPasso == 0)))) {
        s |= IYAC_PCIE_S_SRIOV_INCOERENTE;
    }
    if (d->romAbilitata) s |= IYAC_PCIE_S_ROM_ACCESA;

    /* Un endpoint integrato nel chipset non ha un collegamento verso una porta. */
    if (d->tipoPorta == IYAC_PCIE_TIPO_RC_ENDPOINT) return s;

    if (porta == NULL || !porta->haPcie) {
        s |= IYAC_PCIE_S_PORTA_ASSENTE;
        return s;
    }
    if (porta->tipoPorta != IYAC_PCIE_TIPO_ROOT_PORT && porta->tipoPorta != IYAC_PCIE_TIPO_SWITCH_DOWN) {
        s |= IYAC_PCIE_S_TIPO_PORTA_STRANO;
    }
    if (porta->velCorr != d->velCorr || porta->larCorr != d->larCorr) s |= IYAC_PCIE_S_LINK_DIVERSO;
    return s;
}

const char *IyacPcieNomeSegnale(unsigned bit)
{
    switch (bit) {
    case IYAC_PCIE_S_LINK_DIVERSO:       return "link_diverso_dalla_porta";
    case IYAC_PCIE_S_PORTA_ASSENTE:      return "porta_sopra_non_trovata";
    case IYAC_PCIE_S_TIPO_PORTA_STRANO:  return "tipo_porta_incoerente";
    case IYAC_PCIE_S_CATENA_ROTTA:       return "catena_estesa_rotta";
    case IYAC_PCIE_S_ATS_ABILITATO:      return "ats_abilitato";
    case IYAC_PCIE_S_DSN_ZERO:           return "dsn_tutto_zero";
    case IYAC_PCIE_S_SPAZIO_TRONCATO:    return "spazio_esteso_non_letto";
    case IYAC_PCIE_S_LINK_OLTRE_MASSIMO: return "link_oltre_il_massimo";
    case IYAC_PCIE_S_SENZA_CATENA:       return "pcie_senza_capacita_estese";
    case IYAC_PCIE_S_SRIOV_INCOERENTE:   return "sriov_incoerente";
    case IYAC_PCIE_S_ROM_ACCESA:         return "rom_gia_abilitata";
    default:                             return "sconosciuto";
    }
}

unsigned IyacPcieAerPorta(const IYAC_PCIE_INFO *p)
{
    unsigned m = 0;
    if (p == NULL || !p->aer) return 0;
    if (p->aerUncor != 0 && p->aerUncor != 0xFFFFFFFFu) m |= IYAC_PCIE_A_NON_CORREGGIBILE;
    if (p->aerCor != 0 && p->aerCor != 0xFFFFFFFFu) m |= IYAC_PCIE_A_CORREGGIBILE;
    return m;
}

unsigned IyacSondaAttesaSecondi(unsigned casuale) { return 20u + (casuale % 160u); }
unsigned IyacSondaTipo(unsigned casuale) { return ((casuale >> 16) & 1u) ? IYAC_SONDA_FALSA : IYAC_SONDA_VERA; }

unsigned IyacPcieImprontaStabile(const unsigned char *cfg, unsigned lunghezza)
{
    /* ID (00-03), revisione e classe (08-0B), sottosistema (2C-2F): non cambiano mentre il PC è acceso. */
    static const unsigned char da[4] = { 0x00, 0x08, 0x2C, 0 }, n[4] = { 4, 4, 4, 0 };
    unsigned h = 2166136261u, k, i;
    if (cfg == NULL || lunghezza < 0x40) return 0;
    for (k = 0; k < 3; k++) {
        for (i = 0; i < n[k]; i++) { h ^= cfg[da[k] + i]; h *= 16777619u; }
    }
    return h;
}

unsigned IyacPcieDomandaFalsa(const unsigned char *cfg, unsigned lunghezza, const IYAC_PCIE_INFO *info,
                              unsigned casuale, unsigned *offset)
{
    unsigned ultima = 0x100, i, da, quanti;
    if (offset != NULL) *offset = 0;
    if (cfg == NULL || info == NULL || !info->spazioEsteso || info->catenaRotta || lunghezza < IYAC_PCIE_BYTES) return 0;
    for (i = 0; i < info->nCap; i++) {
        if (info->capOffset[i] > ultima) ultima = info->capOffset[i];
    }
    da = (ultima + 0x200u + 3u) & ~3u;
    if (da >= IYAC_PCIE_BYTES) return 0;
    quanti = (IYAC_PCIE_BYTES - da) / 4u;
    da += 4u * (casuale % quanti);
    if (offset != NULL) *offset = da;
    return Le32(cfg + da) == 0 ? 1u : 2u;
}
