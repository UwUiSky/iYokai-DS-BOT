/*
 * ac_driver/servizio/dma_analisi.c
 * ================================
 * Analisi pura per i DMA che mancano (vedi dma_analisi.h). Tetti fissi, nessuna allocazione.
 * Funzioni coperte: SPEC D.18, D190 (DMA_COERENZA.md 7.4, 7.5).
 */
#include <stddef.h>
#include "dma_analisi.h"

void IyacDmaFotoAggiungi(IYAC_DMA_FOTO *f, unsigned unita, unsigned indice, unsigned sid, unsigned motivo)
{
    if (f->n >= IYAC_DMA_ERRORI_MAX) return;
    f->e[f->n].unita = unita;
    f->e[f->n].indice = indice;
    f->e[f->n].sid = sid;
    f->e[f->n].motivo = motivo;
    f->n++;
}

static int IyacDmaC_e(const IYAC_DMA_FOTO *f, const IYAC_DMA_ERRORE *x)
{
    unsigned i;
    for (i = 0; i < f->n && i < IYAC_DMA_ERRORI_MAX; i++) {
        const IYAC_DMA_ERRORE *y = &f->e[i];
        if (y->unita == x->unita && y->indice == x->indice && y->sid == x->sid && y->motivo == x->motivo) return 1;
    }
    return 0;
}

unsigned IyacDmaSpariti(const IYAC_DMA_FOTO *prima, const IYAC_DMA_FOTO *dopo)
{
    unsigned i, n = 0;
    if (prima == NULL || dopo == NULL) return 0;
    for (i = 0; i < prima->n && i < IYAC_DMA_ERRORI_MAX; i++) if (!IyacDmaC_e(dopo, &prima->e[i])) n++;
    return n;
}

unsigned IyacDmaNuovi(const IYAC_DMA_FOTO *prima, const IYAC_DMA_FOTO *dopo)
{
    return IyacDmaSpariti(dopo, prima);
}

unsigned IyacDmaCancellatiSenzaWhea(const IYAC_DMA_FOTO *prima, const IYAC_DMA_FOTO *dopo,
                                    unsigned long long wheaPrima, unsigned long long wheaDopo)
{
    if (wheaDopo != wheaPrima) return 0;      /* Windows ha scritto qualcosa: gli errori li ha gestiti lui */
    return IyacDmaSpariti(prima, dopo);
}

unsigned IyacDmaAttesaSecondi(unsigned casuale)
{
    return 20u + casuale % 100u;
}

unsigned IyacDsnOui(unsigned alto)
{
    return alto >> 8;
}

int IyacDsnVuoto(unsigned basso, unsigned alto)
{
    return (basso == 0 && alto == 0) || (basso == 0xFFFFFFFFu && alto == 0xFFFFFFFFu);
}

unsigned IyacMacOui(const unsigned char mac[6])
{
    return ((unsigned)mac[0] << 16) | ((unsigned)mac[1] << 8) | mac[2];
}

int IyacMacLocale(const unsigned char mac[6])
{
    return (mac[0] & 0x02u) != 0;
}

int IyacMacValido(const unsigned char mac[6])
{
    unsigned i, zero = 1, uno = 1;
    for (i = 0; i < 6; i++) {
        if (mac[i] != 0) zero = 0;
        if (mac[i] != 0xFF) uno = 0;
    }
    return !zero && !uno && (mac[0] & 0x01u) == 0;   /* né vuoto, né broadcast, né multicast */
}

int IyacDsnDaMac(unsigned basso, unsigned alto, const unsigned char mac[6])
{
    /* EUI-64 dal MAC: m0 m1 m2 FF FE|FF m3 m4 m5, con m0 nel byte più alto. */
    unsigned atteso_alto = ((unsigned)mac[0] << 24) | ((unsigned)mac[1] << 16) | ((unsigned)mac[2] << 8) | 0xFFu;
    unsigned atteso_basso_fe = 0xFE000000u | ((unsigned)mac[3] << 16) | ((unsigned)mac[4] << 8) | mac[5];
    unsigned atteso_basso_ff = 0xFF000000u | ((unsigned)mac[3] << 16) | ((unsigned)mac[4] << 8) | mac[5];
    return alto == atteso_alto && (basso == atteso_basso_fe || basso == atteso_basso_ff);
}
