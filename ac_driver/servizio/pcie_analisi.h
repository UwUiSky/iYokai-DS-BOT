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
#define IYAC_PCIE_CAP_SRIOV 0x0010u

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
    unsigned aerUncor, aerCor;    /* AER: stato errori non correggibili (+4) e correggibili (+0x10) */
    int vpd;                      /* capacità standard Vital Product Data (0x03) */
    int romBar;                   /* registro ROM (0x30, solo header 0): valore, 0 se non c'è */
    unsigned romValore;
    int romAbilitata;             /* bit 0 del registro ROM: già accesa dal firmware (noi non la accendiamo mai) */
    int sriov, sriovAbilitato;    /* capacità estesa SR-IOV (0x0010) e VF Enable */
    unsigned sriovTotali, sriovAttivi, sriovOffset, sriovPasso, sriovIdVf;
    unsigned firma;               /* FNV-1a delle coppie (id, offset) di tutte le capacità: per il profilo di laboratorio */
    int xilinx7;                  /* il collegamento massimo sta dentro ciò che il blocco serie 7 sa fare (Gen2, al più x8) */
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
#define IYAC_PCIE_S_SRIOV_INCOERENTE   0x0200u  /* SR-IOV con più funzioni virtuali del massimo, o accese senza offset/passo */
#define IYAC_PCIE_S_ROM_ACCESA         0x0400u  /* registro ROM con il bit di abilitazione già a 1 */

void IyacPcieAnalizza(const unsigned char *cfg, unsigned lunghezza, IYAC_PCIE_INFO *r);
/* porta = NULL se non si è trovata la porta sopra. Restituisce una maschera IYAC_PCIE_S_*. */
unsigned IyacPcieConfronta(const IYAC_PCIE_INFO *dispositivo, const IYAC_PCIE_INFO *porta);
const char *IyacPcieNomeSegnale(unsigned bit);

/* Errori AER della porta a monte (D190, 7.4): maschera IYAC_PCIE_A_*. Restano segnati finché Windows non li gestisce. */
#define IYAC_PCIE_A_NON_CORREGGIBILE 0x01u
#define IYAC_PCIE_A_CORREGGIBILE     0x02u
unsigned IyacPcieAerPorta(const IYAC_PCIE_INFO *porta);

/* Sonde a tempi casuali (D190, 7.3). `casuale` = 32 bit presi dal generatore di sistema.
 * Attesa tra 20 e 179 secondi; tipo: IYAC_SONDA_VERA (rilettura e confronto con la volta prima) o
 * IYAC_SONDA_FALSA (registro riservato: in PCI Express si legge 0). */
#define IYAC_SONDA_VERA   0u
#define IYAC_SONDA_FALSA  1u
unsigned IyacSondaAttesaSecondi(unsigned casuale);
unsigned IyacSondaTipo(unsigned casuale);

/* Parti di una funzione che non cambiano da sole (identità, classe, revisione, sottosistema): impronta FNV-1a. */
unsigned IyacPcieImprontaStabile(const unsigned char *cfg, unsigned lunghezza);

/* Domanda falsa: sceglie un dword riservato (dopo l'ultima capacità estesa + 0x200, entro 4 KB) e lo guarda.
 * Restituisce 0 se non c'è nessun dword adatto, 1 se la risposta è 0 (come da norma), 2 se è diversa. */
unsigned IyacPcieDomandaFalsa(const unsigned char *cfg, unsigned lunghezza, const IYAC_PCIE_INFO *info,
                              unsigned casuale, unsigned *offset);

#endif
