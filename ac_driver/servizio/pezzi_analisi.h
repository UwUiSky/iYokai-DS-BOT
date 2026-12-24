/*
 * ac_driver/servizio/pezzi_analisi.h
 * ==================================
 * Analisi pura dei pezzi del PC che uno spoofer deve cambiare per sembrare un PC nuovo (D231): banchi di RAM e processore da
 * SMBIOS, EDID dei monitor, contaore dei dischi NVMe, risposte DDC degli schermi. Nessuna chiamata a Windows: provata con gcc e
 * col fuzzer. Funzioni coperte: SPEC D.18, D231, D235.
 */
#ifndef IYAC_PEZZI_ANALISI_H
#define IYAC_PEZZI_ANALISI_H

#include "tpm_analisi.h"

#define IYAC_PEZZI_RAM_MAX      16u
#define IYAC_PEZZI_MONITOR_MAX  8u
#define IYAC_PEZZI_MODELLO_MAX  41u    /* byte, terminatore compreso */
#define IYAC_EDID_MAX           1024u  /* 8 blocchi da 128 */
#define IYAC_NVME_SALUTE_BYTE   512u   /* NVMe Base Specification, log page 02h */

typedef struct _IYAC_RAM {
    char modello[IYAC_PEZZI_MODELLO_MAX];     /* codice del pezzo, senza spazi ai lati */
    char seriale[IYAC_HWID_TESTO_MAX];        /* vuoto se manca o è di fabbrica */
    unsigned mb;
} IYAC_RAM;

typedef struct _IYAC_EDID {
    int valido;                               /* intestazione e somme di controllo giuste, estensioni comprese */
    char modello[8];                          /* produttore PNP e prodotto, es. «GSM5B7F» */
    char seriale[32];                         /* numero e testo del seriale, vuoto se mancano */
    char nome[14];                            /* nome scritto dal costruttore, vuoto se manca (portatili) */
} IYAC_EDID;

/* ---- Risposte DDC/CI lette dal Desktop (comando SCHERMI, D235): la sessione 0 non vede gli schermi. Solo chi ha risposto. ---- */
#define IYAC_SCHERMI_MAGIC 0x31484353u        /* "SCH1" */
typedef struct _IYAC_SCHERMO_DDC {
    char modello[8];                          /* dall'ID del dispositivo di Windows, come IYAC_EDID.modello */
    unsigned modelloDdc;                      /* FNV-1a del campo model(...) delle capacità, 0 se manca */
    unsigned controllore;                     /* codice VCP C8h, 0 se manca */
} IYAC_SCHERMO_DDC;

typedef struct _IYAC_SCHERMI {
    unsigned magic, dimensione, n;
    IYAC_SCHERMO_DDC s[IYAC_PEZZI_MONITOR_MAX];
} IYAC_SCHERMI;

/* Banchi occupati (SMBIOS tipo 17). Ritorna quanti ne ha scritti in `out`. */
unsigned IyacSmbiosRam(const unsigned char *tab, unsigned len, IYAC_RAM *out, unsigned max);

/* La firma CPUID (EAX della foglia 1) contro il «Processor ID» di SMBIOS (tipo 4): 1 uguale, 0 diversa, -1 non dichiarata. */
int IyacSmbiosCpuUguale(const unsigned char *tab, unsigned len, unsigned firma);

void IyacEdidLeggi(const unsigned char *e, unsigned len, IYAC_EDID *out);

/* L'EDID senza identità (costruttore, prodotto, seriale, data, nome, presa HDMI, somme): resta la struttura del monitor. Scrive in
 * `out` (IYAC_EDID_MAX byte) e ritorna i byte, 0 se manca il primo blocco. */
unsigned IyacEdidStruttura(const unsigned char *e, unsigned len, unsigned char *out);

/* 1 se la struttura del Desktop ha la forma giusta: tutto il resto si rifiuta. */
int IyacSchermiConvalida(const IYAC_SCHERMI *r, unsigned bytes);

/* Ore accese, accensioni e blocchi scritti dal registro di salute NVMe. 0 se il registro è vuoto o troppo corto. */
int IyacNvmeSalute(const unsigned char *log, unsigned len, unsigned long long *ore, unsigned long long *cicli, unsigned long long *scritti);

#endif
