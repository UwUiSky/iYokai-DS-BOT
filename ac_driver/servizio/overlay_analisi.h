/*
 * ac_driver/servizio/overlay_analisi.h
 * ====================================
 * Parte pura dell'inventario degli overlay (nessuna chiamata a Windows): lettura del file dei dati degli
 * overlay noti, confronto dei nomi con jolly e giudizio su una finestra. Funzioni coperte: SPEC D.18, D188.
 */
#ifndef IYAC_OVERLAY_ANALISI_H
#define IYAC_OVERLAY_ANALISI_H

#define IYAC_OV_NOMI_MAX     16u
#define IYAC_OV_EXE_MAX      8u
#define IYAC_OV_OGGETTI_MAX  64u
#define IYAC_OV_CAMPO        64u

typedef enum { IYAC_OV_SEZIONE = 1, IYAC_OV_EVENTO, IYAC_OV_MUTEX, IYAC_OV_PIPE } IYAC_OV_TIPO;

typedef struct _IYAC_OV_PROGRAMMA {
    char nome[IYAC_OV_CAMPO];
    unsigned nExe;
    char exe[IYAC_OV_EXE_MAX][IYAC_OV_CAMPO];
} IYAC_OV_PROGRAMMA;

typedef struct _IYAC_OV_OGGETTO {
    char nome[IYAC_OV_CAMPO];            /* overlay a cui appartiene */
    IYAC_OV_TIPO tipo;
    char modello[IYAC_OV_CAMPO];
} IYAC_OV_OGGETTO;

typedef struct _IYAC_OV_DATI {
    unsigned nProgrammi, nOggetti, righeScartate;
    IYAC_OV_PROGRAMMA programmi[IYAC_OV_NOMI_MAX];
    IYAC_OV_OGGETTO oggetti[IYAC_OV_OGGETTI_MAX];
} IYAC_OV_DATI;

/* Legge il testo del file. Righe non valide o oltre i tetti si scartano e si contano. */
void IyacOverlayCarica(const char *testo, unsigned len, IYAC_OV_DATI *d);
/* Confronto del nome con il modello (* e ?), senza badare alle maiuscole. */
int IyacOverlayCorrisponde(const char *modello, const char *nome);
/* Indice del programma che ha quel file eseguibile, o -1. */
int IyacOverlayProgrammaNoto(const IYAC_OV_DATI *d, const char *exe);
/* Indice del programma di nome `nome` (l'overlay), o -1. */
int IyacOverlayCercaNome(const IYAC_OV_DATI *d, const char *nome);

/* Giudizio su una finestra altrui sopra il gioco. */
#define IYAC_OV_F_ESCLUSA_CATTURA   0x01u   /* GetWindowDisplayAffinity diverso da 0 */
#define IYAC_OV_F_COPRE_GIOCO       0x02u   /* copre almeno metà dell'area del gioco */
#define IYAC_OV_F_TRASPARENTE       0x04u   /* a strati e che non prende il clic */
#define IYAC_OV_F_IN_PRIMO_PIANO    0x08u
#define IYAC_OV_F_PROGRAMMA_NOTO    0x10u

#define IYAC_OV_S_ESCLUSA_SUL_GIOCO   0x01u  /* segnale forte */
#define IYAC_OV_S_ESCLUSA             0x02u
#define IYAC_OV_S_SOPRA_NON_NOTA      0x04u  /* trasparente e sul gioco, di un programma che non è un overlay noto */

unsigned IyacOverlayGiudicaFinestra(unsigned flags);
/* Quanta parte dell'area `b` è coperta da `a` (0-100). Rettangoli come sinistra, alto, destra, basso. */
unsigned IyacOverlayCopertura(const long a[4], const long b[4]);
const char *IyacOverlayNomeSegnale(unsigned bit);

#endif
