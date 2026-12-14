/*
 * ac_driver/servizio/dma_analisi.h
 * ================================
 * Analisi pura per i DMA che mancano (D190, AC6 voce 3): errori dell'IOMMU letti a caso e confrontati con il registro WHEA,
 * identità dei dispositivi (DSN, MAC) per il confronto dei cloni sul server. Nessuna chiamata a Windows.
 * Funzioni coperte: SPEC D.18, D190 (DMA_COERENZA.md 7.4, 7.5).
 */
#ifndef IYAC_DMA_ANALISI_H
#define IYAC_DMA_ANALISI_H

#define IYAC_DMA_ERRORI_MAX 128u   /* 8 unità x 16 registri */

typedef struct _IYAC_DMA_ERRORE {
    unsigned unita, indice, sid, motivo;
} IYAC_DMA_ERRORE;

typedef struct _IYAC_DMA_FOTO {
    unsigned n;
    IYAC_DMA_ERRORE e[IYAC_DMA_ERRORI_MAX];
} IYAC_DMA_FOTO;

void IyacDmaFotoAggiungi(IYAC_DMA_FOTO *f, unsigned unita, unsigned indice, unsigned sid, unsigned motivo);
/* Errori presenti in `prima` (stessa unità, registro, sorgente e motivo) che in `dopo` non ci sono più. */
unsigned IyacDmaSpariti(const IYAC_DMA_FOTO *prima, const IYAC_DMA_FOTO *dopo);
/* Errori in `dopo` che in `prima` non c'erano. */
unsigned IyacDmaNuovi(const IYAC_DMA_FOTO *prima, const IYAC_DMA_FOTO *dopo);
/* Errori spariti senza nessuna voce WHEA nuova nel frattempo: qualcuno li ha cancellati (segnale forte, D190 7.4). */
unsigned IyacDmaCancellatiSenzaWhea(const IYAC_DMA_FOTO *prima, const IYAC_DMA_FOTO *dopo,
                                    unsigned long long wheaPrima, unsigned long long wheaDopo);
/* Attesa tra due letture, da 20 a 119 secondi, da 32 bit casuali. */
unsigned IyacDmaAttesaSecondi(unsigned casuale);

/* Identità (D190 7.5). OUI di un DSN (EUI-64: i 24 bit alti) e di un MAC; MAC amministrato localmente (bit 1 del primo byte). */
unsigned IyacDsnOui(unsigned alto);
int IyacDsnVuoto(unsigned basso, unsigned alto);
unsigned IyacMacOui(const unsigned char mac[6]);
int IyacMacLocale(const unsigned char mac[6]);
int IyacMacValido(const unsigned char mac[6]);
/* Il DSN di una scheda di rete di solito è il MAC con FF FF (o FF FE) in mezzo: 1 se è così, 0 se no. */
int IyacDsnDaMac(unsigned basso, unsigned alto, const unsigned char mac[6]);

#endif
