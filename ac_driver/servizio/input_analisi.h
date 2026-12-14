/*
 * ac_driver/servizio/input_analisi.h
 * ==================================
 * Analisi pura dei dispositivi di input (USB e HID) e dei tempi e movimenti dei loro rapporti: nessuna chiamata a Windows,
 * per provarla con compilatori normali. Solo forma dei descrittori, ID e statistiche: mai i tasti premuti, mai testo.
 * Funzioni coperte: SPEC D.18, AC6 voci 1-2 (KMBox, Makcu, Titan, Cronus, XIM, Arduino, Teensy, CH9329/CH340).
 */
#ifndef IYAC_INPUT_ANALISI_H
#define IYAC_INPUT_ANALISI_H

#define IYAC_IN_INTERFACCE_MAX 16u
#define IYAC_IN_HID_MAX        8u
#define IYAC_IN_CONFIG_MAX     4096u   /* descrittore di configurazione letto al massimo */

/* Tipo del dispositivo (maschera). */
#define IYAC_IN_T_MOUSE     0x01u
#define IYAC_IN_T_TASTIERA  0x02u
#define IYAC_IN_T_GAMEPAD   0x04u
#define IYAC_IN_T_SERIALE   0x08u   /* CDC ACM o dati CDC */
#define IYAC_IN_T_RETE      0x10u   /* CDC ECM/NCM/MBIM, RNDIS */
#define IYAC_IN_T_ARCHIVIO  0x20u   /* mass storage */
#define IYAC_IN_T_PRODUTTORE 0x40u  /* interfaccia di classe del produttore (0xFF) */

typedef struct _IYAC_IN_INTERFACCIA {
    unsigned classe, sottoclasse, protocollo;
    unsigned nEndpoint;
    unsigned intervallo;      /* bInterval dell'endpoint interrupt IN più veloce, 0 se non c'è */
    unsigned pacchetto;       /* wMaxPacketSize di quell'endpoint */
} IYAC_IN_INTERFACCIA;

typedef struct _IYAC_IN_HID {
    unsigned pagina, uso;     /* collezione principale (HidP_GetCaps) */
    unsigned lunghezza;       /* InputReportByteLength */
    unsigned pulsanti, valori, nodi;
} IYAC_IN_HID;

typedef struct _IYAC_IN_DISPOSITIVO {
    unsigned vid, pid, bcd;
    unsigned classe, sottoclasse, protocollo;
    unsigned velocita;        /* 0 bassa, 1 piena, 2 alta, 3 super (come USB_DEVICE_SPEED) */
    int descrittoreLetto;     /* descrittore di configurazione letto e valido */
    unsigned nInterfacce;
    IYAC_IN_INTERFACCIA interfacce[IYAC_IN_INTERFACCE_MAX];
    unsigned nHid;
    IYAC_IN_HID hid[IYAC_IN_HID_MAX];
    int haProduttore, haProdotto, haSeriale;   /* stringa dichiarata e non vuota */
} IYAC_IN_DISPOSITIVO;

/* Legge il descrittore di configurazione (interfacce con impostazione alternativa 0 ed endpoint). 0 se non è valido. */
int IyacInLeggiConfigurazione(const unsigned char *cfg, unsigned lunghezza, IYAC_IN_DISPOSITIVO *d);
unsigned IyacInTipo(const IYAC_IN_DISPOSITIVO *d);

/* Segnali per dispositivo (maschera). `idNoto`: VID:PID nella lista `inp` dell'elenco firmato; `chipNoto`: VID nella lista `inc`. */
#define IYAC_IN_S_ID_NOTO            0x0001u
#define IYAC_IN_S_CHIP_PROGRAMMABILE 0x0002u  /* mouse o tastiera fatti con un chip programmabile noto */
#define IYAC_IN_S_COMPOSTO_SERIALE   0x0004u  /* mouse/tastiera + porta seriale nello stesso dispositivo */
#define IYAC_IN_S_COMPOSTO_RETE      0x0008u  /* mouse/tastiera + scheda di rete */
#define IYAC_IN_S_COMPOSTO_ARCHIVIO  0x0010u  /* mouse/tastiera + archivio */
#define IYAC_IN_S_STRINGHE_VUOTE     0x0020u  /* mouse/tastiera senza produttore e senza nome */
#define IYAC_IN_S_HID_DOPPIO         0x0040u  /* due collezioni mouse (o tastiera) nello stesso dispositivo */
unsigned IyacInAnalizza(const IYAC_IN_DISPOSITIVO *d, int idNoto, int chipNoto);
const char *IyacInNomeSegnale(unsigned bit);

/* Impronta FNV-1a della forma (classi, interfacce, endpoint, collezioni HID): il server la confronta con la maggioranza dello
 * stesso VID:PID. La versione del firmware (bcdDevice) non entra: cambia da un lotto all'altro. */
unsigned IyacInImpronta(const IYAC_IN_DISPOSITIVO *d);
unsigned IyacInFnv(unsigned h, const void *dati, unsigned n);
#define IYAC_IN_FNV_BASE 2166136261u

/* Periodo minimo tra due rapporti permesso dall'endpoint, in microsecondi (0 se non si sa). */
unsigned IyacInPeriodoEndpointUs(const IYAC_IN_DISPOSITIVO *d);

/* Formato di un numero di serie: 0 assente, 1 solo cifre, 2 esadecimale, 3 lettere e cifre, 4 altro. */
unsigned IyacInFormatoSeriale(const unsigned short *testo, unsigned caratteri);

/* ---------------------------------------------------------------- tempi e movimento (AC6 voce 2)
 * Ogni rapporto: istante in microsecondi e spostamento (0, 0 per i dispositivi di cui si guardano solo i tempi).
 * Si tengono solo conteggi: niente sequenze di movimenti, niente pulsanti. */
#define IYAC_IN_PAUSA_US        100000ull  /* oltre questa pausa l'intervallo non conta */
#define IYAC_IN_TRATTO_PAUSA_US 30000ull   /* oltre questa pausa il tratto finisce */
#define IYAC_IN_TRATTO_MIN      20u        /* rapporti minimi perché un tratto si giudichi */
#define IYAC_IN_TRATTO_PERCORSO 50.0       /* conteggi minimi di percorso */
#define IYAC_IN_LINEARE_MIN     0.998      /* corda / percorso */
#define IYAC_IN_ACC_RELATIVA    0.05       /* deviazione dell'accelerazione / velocità media */
#define IYAC_IN_SCATTO_MIN      40         /* conteggi di un rapporto isolato */
#define IYAC_IN_SCATTO_VOLTE    8          /* volte più grande dei vicini */
#define IYAC_IN_INVERSIONE_MIN  20         /* conteggi per rapporto prima e dopo un'inversione in un millisecondo */
#define IYAC_IN_UGUALI_MIN      12u        /* rapporti identici di fila */
#define IYAC_IN_UGUALI_PASSO    3          /* passo minimo perché una fila di uguali conti */

typedef struct _IYAC_IN_MOVIMENTO {
    /* tempi */
    unsigned long long ultimoUs;
    int haUltimo;
    unsigned rapporti, intervalli;
    double sommaInt, sommaInt2;
    unsigned minIntUs;
    /* finestra di tre rapporti per scatti e inversioni */
    int dx1, dy1, dx2, dy2;          /* 1 = precedente, 2 = quello prima */
    unsigned long long t1, t2;
    int n1, n2;                      /* quanti rapporti di movimento validi nella finestra */
    /* tratto in corso */
    unsigned trattoN;
    long long sx, sy;
    double percorso, vPrec, sommaV, sommaA, sommaA2;
    unsigned nA;
    unsigned long long ultimoMovUs;
    int dxUg, dyUg;
    unsigned uguali;
    /* risultati */
    unsigned tratti, lineari, accCostante, scatti, inversioni, sequenzeUguali, movimenti;
} IYAC_IN_MOVIMENTO;

void IyacInMovimentoInizia(IYAC_IN_MOVIMENTO *m);
void IyacInMovimentoAggiungi(IYAC_IN_MOVIMENTO *m, unsigned long long us, int dx, int dy);
void IyacInMovimentoChiudi(IYAC_IN_MOVIMENTO *m);
unsigned IyacInMediaUs(const IYAC_IN_MOVIMENTO *m);
unsigned IyacInCvX1000(const IYAC_IN_MOVIMENTO *m);

/* ---------------------------------------------------------------- risultato del Desktop (comando INPUT, D197)
 * Il Desktop gira nella sessione dell'utente (la sessione 0 non riceve l'input), registra con Raw Input solo mouse e
 * controller (mai la tastiera) per qualche secondo e manda questa struttura fissa (`desktop/iyokai_desktop/ac_input.py`). */
#define IYAC_AIN_MAGIC     0x314E4941u   /* "AIN1" */
#define IYAC_AIN_DISP_MAX  8u
#define IYAC_AIN_T_MOUSE   1u
#define IYAC_AIN_T_GAMEPAD 2u

typedef struct _IYAC_AIN_STAT {
    unsigned vid, pid, id;           /* id: FNV-1a dell'ID d'istanza HID in maiuscolo */
    unsigned tipo;                   /* IYAC_AIN_T_* */
    unsigned rapporti, intervalli, mediaUs, cvX1000, minUs;
    unsigned tratti, lineari, accCostante, scatti, inversioni, uguali, movimenti;
} IYAC_AIN_STAT;

typedef struct _IYAC_AIN_RISULTATO {
    unsigned magic, dimensione, durataMs, nDispositivi, scartati;
    IYAC_AIN_STAT d[IYAC_AIN_DISP_MAX];
} IYAC_AIN_RISULTATO;

void IyacInStatDa(const IYAC_IN_MOVIMENTO *m, IYAC_AIN_STAT *s);
/* 1 se la struttura ha la forma giusta (dimensione, magic, conteggi nei tetti, tipi noti, valori coerenti). */
int IyacAinConvalida(const IYAC_AIN_RISULTATO *r, unsigned bytes);

/* Segnali del movimento accumulato (maschera). Sono deboli: il server non li conta mai da soli. */
#define IYAC_IN_M_LINEARE         0x01u
#define IYAC_IN_M_ACC_COSTANTE    0x02u
#define IYAC_IN_M_IMPOSSIBILE     0x04u
#define IYAC_IN_M_UGUALI          0x08u
#define IYAC_IN_M_OLTRE_ENDPOINT  0x10u
#define IYAC_IN_M_TEMPI_FISSI     0x20u
/* periodoUs: periodo minimo dell'endpoint del dispositivo USB corrispondente (0 se non trovato). */
unsigned IyacInMovimentoSegnali(const IYAC_AIN_STAT *s, unsigned periodoUs);
const char *IyacInNomeMovimento(unsigned bit);

#endif
