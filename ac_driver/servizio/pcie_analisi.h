/*
 * ac_driver/servizio/pcie_analisi.h
 * =================================
 * Analisi pura dei 4 KB di configurazione di una funzione PCI Express (nessuna chiamata a Windows,
 * per poterla provare con compilatori normali). Funzioni coperte: SPEC D.18, D189.
 */
#ifndef IYAC_PCIE_ANALISI_H
#define IYAC_PCIE_ANALISI_H

#define IYAC_PCIE_CAPS_MAX     32u
#define IYAC_PCIE_CATENA_PASSI 96u    /* più passi di così in 3 KB non ci stanno: è un anello */
#define IYAC_PCIE_BYTES        4096u

/* Tipo di porta (PCI Express Capabilities, bit 7:4). */
#define IYAC_PCIE_TIPO_ENDPOINT      0u
#define IYAC_PCIE_TIPO_LEGACY        1u
#define IYAC_PCIE_TIPO_ROOT_PORT     4u
#define IYAC_PCIE_TIPO_SWITCH_UP     5u
#define IYAC_PCIE_TIPO_SWITCH_DOWN   6u
#define IYAC_PCIE_TIPO_PCIE_PCI      7u
#define IYAC_PCIE_TIPO_RC_ENDPOINT   9u

/* Capacità estese che interessano. */
#define IYAC_PCIE_CAP_AER   0x0001u
#define IYAC_PCIE_CAP_DSN   0x0003u
#define IYAC_PCIE_CAP_ATS   0x000Fu

typedef struct _IYAC_PCIE_INFO {
    int letto;                    /* c'erano almeno 256 byte */
    unsigned lunghezza;
    int haPcie;                   /* capacità PCI Express nei primi 256 byte */
    unsigned tipoPorta;
    unsigned velMax, larMax;      /* Link Capabilities */
    unsigned velCorr, larCorr;    /* Link Status */
    int spazioEsteso;             /* letti tutti i 4096 byte */
    int catenaVuota;              /* nessuna capacità estesa (intestazione a 0 o a tutti uno) */
    int catenaRotta;              /* puntatore fuori dai 4 KB, non allineato o anello */
    unsigned nCap;
    unsigned capId[IYAC_PCIE_CAPS_MAX];
    unsigned capOffset[IYAC_PCIE_CAPS_MAX];
    int ats, atsAbilitato;
    int dsn, dsnZero;
    int aer;
} IYAC_PCIE_INFO;

/* Segnali per funzione (maschera di bit). */
#define IYAC_PCIE_S_LINK_DIVERSO       0x0001u  /* il dispositivo e la porta sopra non vedono lo stesso collegamento */
#define IYAC_PCIE_S_PORTA_ASSENTE      0x0002u  /* nessuna porta sopra nell'elenco */
#define IYAC_PCIE_S_TIPO_PORTA_STRANO  0x0004u  /* tipo del dispositivo o della porta che non torna */
#define IYAC_PCIE_S_CATENA_ROTTA       0x0008u
#define IYAC_PCIE_S_ATS_ABILITATO      0x0010u
#define IYAC_PCIE_S_DSN_ZERO           0x0020u
#define IYAC_PCIE_S_SPAZIO_TRONCATO    0x0040u  /* ha la capacità PCIe ma i 4 KB non si leggono tutti */
#define IYAC_PCIE_S_LINK_OLTRE_MASSIMO 0x0080u  /* il collegamento corrente supera quello massimo dichiarato */
#define IYAC_PCIE_S_SENZA_CATENA       0x0100u  /* PCIe senza nessuna capacità estesa (anche l'AER manca) */

void IyacPcieAnalizza(const unsigned char *cfg, unsigned lunghezza, IYAC_PCIE_INFO *r);
/* porta = NULL se non si è trovata la porta sopra. Restituisce una maschera IYAC_PCIE_S_*. */
unsigned IyacPcieConfronta(const IYAC_PCIE_INFO *dispositivo, const IYAC_PCIE_INFO *porta);
const char *IyacPcieNomeSegnale(unsigned bit);

#endif
