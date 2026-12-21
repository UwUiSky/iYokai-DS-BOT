/*
 * ac_driver/servizio/autocontrollo_analisi.h
 * ==========================================
 * Parte pura dell'auto-controllo del servizio (anti-manomissione, #179): bit degli indizi, nomi dei segnali, lettura delle
 * risposte di Windows sul debugger e confronto del codice in memoria con quello del file. Nessuna chiamata a Windows.
 * Il servizio guarda SOLO se stesso: un debugger del kernel o lo stato del sistema non sono qui (restano segnali del rapporto).
 * Funzioni coperte: SPEC D.18 (anti-manomissione del servizio).
 */
#ifndef IYAC_AUTOCONTROLLO_ANALISI_H
#define IYAC_AUTOCONTROLLO_ANALISI_H

#include <stddef.h>

/* Indizi di manomissione del PROCESSO del servizio. */
#define IYAC_MANO_DEBUGGER      0x01u   /* IsDebuggerPresent */
#define IYAC_MANO_DEBUG_REMOTO  0x02u   /* CheckRemoteDebuggerPresent su di noi */
#define IYAC_MANO_DEBUG_PORTA   0x04u   /* NtQueryInformationProcess: ProcessDebugPort diversa da zero */
#define IYAC_MANO_DEBUG_OGGETTO 0x08u   /* ... ProcessDebugObjectHandle: esiste un oggetto di debug */
#define IYAC_MANO_DEBUG_FLAGS   0x10u   /* ... ProcessDebugFlags uguale a zero */
#define IYAC_MANO_INTEGRITA     0x20u   /* il codice in memoria non è quello del file (patch, hook inline nel nostro codice) */
#define IYAC_MANO_DEBUG_TUTTI   (IYAC_MANO_DEBUGGER | IYAC_MANO_DEBUG_REMOTO | IYAC_MANO_DEBUG_PORTA | IYAC_MANO_DEBUG_OGGETTO | IYAC_MANO_DEBUG_FLAGS)

#define IYAC_MANO_SEGNALI_MAX   3

/* Scrive in `nomi` (almeno IYAC_MANO_SEGNALI_MAX posti) i nomi dei segnali per `maschera`; restituisce quanti. Stringhe fisse. */
int IyacManoSegnali(unsigned maschera, const char **nomi);

/* NtQueryInformationProcess: una risposta che manca o è un errore qualunque NON è un indizio (niente falsi positivi). */
int IyacManoPortaAgganciata(int riuscita, unsigned long long porta);   /* ProcessDebugPort */
int IyacManoOggettoAgganciato(long stato);                              /* ProcessDebugObjectHandle: solo STATUS_SUCCESS */
int IyacManoFlagsAgganciati(int riuscita, unsigned long flags);         /* ProcessDebugFlags: zero = sotto debug */

/* Un tratto di byte che il caricatore può cambiare (rilocazione dell'immagine): non si confronta. */
typedef struct _IYAC_MANO_INTERVALLO {
    unsigned long da;           /* offset dall'inizio della sezione */
    unsigned long lunghezza;
} IYAC_MANO_INTERVALLO;

typedef enum _IYAC_MANO_ESITO {
    IYAC_MANO_INTEGRA = 0,
    IYAC_MANO_DIVERSA = 1,
    IYAC_MANO_NON_VERIFICABILE = 2   /* dati mancanti o intervalli storti: non si accusa nessuno */
} IYAC_MANO_ESITO;

/* Confronta `len` byte di codice in memoria con quelli del file, saltando gli intervalli (in ordine, senza sovrapposizioni, dentro `len`). */
IYAC_MANO_ESITO IyacManoConfronta(const unsigned char *memoria, const unsigned char *file, size_t len,
                                  const IYAC_MANO_INTERVALLO *saltare, size_t quanti);

#endif
