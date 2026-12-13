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
#define IYAC_OV_CARTELLE_MAX 4u

typedef enum { IYAC_OV_SEZIONE = 1, IYAC_OV_EVENTO, IYAC_OV_MUTEX, IYAC_OV_PIPE } IYAC_OV_TIPO;

typedef struct _IYAC_OV_PROGRAMMA {
    char nome[IYAC_OV_CAMPO];
    unsigned nExe;
    char exe[IYAC_OV_EXE_MAX][IYAC_OV_CAMPO];
    unsigned nCartelle;                  /* cartelle di AppData\\Roaming con settings.json (riga «impostazioni») */
    char cartelle[IYAC_OV_CARTELLE_MAX][IYAC_OV_CAMPO];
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

/* Impostazioni locali del client Discord (solo lettura del file): le voci la cui chiave contiene «overlay». */
#define IYAC_OV_IMPOSTAZIONI_MAX 8u
#define IYAC_OV_IMPOSTAZIONE_TESTO 48u
#define IYAC_OV_FILE_IMPOSTAZIONI_MAX (256u * 1024u)

typedef struct _IYAC_OV_VOCE {
    char chiave[IYAC_OV_IMPOSTAZIONE_TESTO];
    char valore[IYAC_OV_IMPOSTAZIONE_TESTO];   /* true, false, un numero o un testo breve e semplice (tasti); altro = «?» */
    int tipo;                                  /* 1 booleano, 2 numero, 3 testo, 0 altro */
} IYAC_OV_VOCE;

typedef struct _IYAC_OV_IMPOSTAZIONI {
    unsigned n, scartate;
    IYAC_OV_VOCE voci[IYAC_OV_IMPOSTAZIONI_MAX];
} IYAC_OV_IMPOSTAZIONI;

void IyacOverlayImpostazioni(const char *testo, unsigned len, IYAC_OV_IMPOSTAZIONI *out);
/* 1 = tutte le voci booleane con «overlay» nella chiave dicono false (overlay spento), 0 = almeno una dice true,
 * -1 = nessuna voce booleana (non si sa). */
int IyacOverlaySpentoNelleImpostazioni(const IYAC_OV_IMPOSTAZIONI *i);

/* Esito di una cattura di prova di una finestra esclusa: `campioni` pixel guardati, `nonNeri` quelli con colore. */
#define IYAC_OV_CATTURA_FALLITA 0
#define IYAC_OV_CATTURA_CONTENUTO 1
#define IYAC_OV_CATTURA_NERA 2
int IyacOverlayCatturaEsito(int riuscita, unsigned campioni, unsigned nonNeri);

/* ---- Risultato dell'aiutante nella sessione dell'utente (sessione 0 non vede il desktop) ----
 * L'aiutante (servizio/aiutante/aiutante_overlay.c) gira come l'utente attivo, guarda finestre e impostazioni e scrive questa
 * struttura fissa sull'uscita standard. Il servizio ne controlla la forma prima di usarla. Mai immagini: solo flag e conteggi. */
#define IYAC_AIU_MAGIC          0x31554941u   /* "AIU1" */
#define IYAC_AIU_FINESTRE_MAX   64u
#define IYAC_AIU_FLAG_VALIDI    0x1Fu         /* i cinque IYAC_OV_F_* */

typedef struct _IYAC_AIU_FINESTRA {
    unsigned long long hwnd;
    unsigned pid, flags, affinita, copre;
    int cattura;                              /* IYAC_OV_CATTURA_*, -1 = non provata in questo giro */
    char exe[IYAC_OV_CAMPO];
    char classe[IYAC_OV_CAMPO];
} IYAC_AIU_FINESTRA;

typedef struct _IYAC_AIU_RISULTATO {
    unsigned magic, dimensione;
    unsigned giocoVisto, nFinestre, scartate;
    unsigned impLetto;                        /* il file delle impostazioni dell'utente c'era */
    int impProgramma;                         /* indice nel file dei dati, -1 se nessuno */
    IYAC_OV_IMPOSTAZIONI imp;
    IYAC_AIU_FINESTRA finestre[IYAC_AIU_FINESTRE_MAX];
} IYAC_AIU_RISULTATO;

/* 1 se `r` (di `bytes` byte) ha la forma giusta: dimensione, magic, conteggi nei tetti, testi chiusi e stampabili,
 * copertura 0-100, esito di cattura -1..2, solo flag noti, indice del programma nel tetto. */
int IyacAiutanteConvalida(const IYAC_AIU_RISULTATO *r, unsigned bytes, unsigned nProgrammi);

#endif
