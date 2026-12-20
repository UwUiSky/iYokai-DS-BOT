/*
 * ac_driver/servizio/torneo_analisi.h
 * ===================================
 * Lettura e controllo puri del messaggio del torneo firmato dal server (D210): apertura e chiusura del torneo e autorizzazioni
 * per riavvio, sonde spente, pulizia, fine e gioco 0. Nessuna chiamata a Windows: la firma la verifica torneo.c con CNG.
 * Funzioni coperte: SPEC D.18, D210.
 *
 * Formato (ASCII, righe separate da \n, nessuno spazio in più):
 *   IYAC-TORNEO 1
 *   <azione>      apri | chiudi | riavvio | sonde_spegni | pulizia | fine | gioco_0
 *   <torneo>      decimale, senza zeri davanti
 *   <build>       64 esadecimali minuscoli: variante della build (driver + servizio)
 *   <sessione>    64 esadecimali: SHA-256 della chiave del torneo nel servizio, 64 zeri se non c'è
 *   <scadenza>    secondi Unix
 *   <nonce>       64 esadecimali: la sfida monouso data dal servizio (comando TORNEO sfida)
 *   FIRMA <128 esadecimali>   ECDSA P-256 (r||s) sul SHA-256 delle sette righe sopra, senza l'ultimo a capo
 */
#ifndef IYAC_TORNEO_ANALISI_H
#define IYAC_TORNEO_ANALISI_H

#include <stddef.h>

#define IYAC_TORNEO_TESTO_MAX     420u
#define IYAC_TORNEO_INTESTAZIONE  "IYAC-TORNEO 1"
#define IYAC_TORNEO_APRI_MAX_S    (72ull * 3600ull)   /* un torneo aperto si chiude da solo entro 72 ore */
#define IYAC_TORNEO_AUT_MAX_S     600ull              /* un'autorizzazione vale al massimo 10 minuti */
#define IYAC_TORNEO_ANTICIPO_S    300ull              /* orologio del PC indietro: tolleranza sulle scadenze */

typedef enum _IYAC_AZIONE {
    IYAC_AZ_NESSUNA = 0,
    IYAC_AZ_APRI,
    IYAC_AZ_CHIUDI,
    IYAC_AZ_RIAVVIO,
    IYAC_AZ_SONDE_SPEGNI,
    IYAC_AZ_PULIZIA,
    IYAC_AZ_FINE,
    IYAC_AZ_GIOCO_0
} IYAC_AZIONE;

/* Esiti del controllo (0 = valido). */
#define IYAC_TORNEO_OK             0
#define IYAC_TORNEO_FORMATO        1
#define IYAC_TORNEO_AZIONE         2
#define IYAC_TORNEO_ALTRO_TORNEO   3
#define IYAC_TORNEO_ALTRA_BUILD    4
#define IYAC_TORNEO_ALTRA_SESSIONE 5
#define IYAC_TORNEO_NONCE          6
#define IYAC_TORNEO_SCADUTO        7
#define IYAC_TORNEO_TROPPO_LUNGO   8
#define IYAC_TORNEO_FIRMA          9

typedef struct _IYAC_TORNEO_MSG {
    int azione;
    unsigned long long torneo;
    unsigned char build[32];
    unsigned char sessione[32];
    unsigned long long scadenza;
    unsigned char nonce[32];
    unsigned char firma[64];
    size_t lunghezzaFirmata;   /* byte firmati, dall'inizio del testo fino a prima di "\nFIRMA " */
} IYAC_TORNEO_MSG;

/* 1 se `testo` (lungo `len`, senza terminatore obbligatorio) ha esattamente il formato sopra. */
int IyacTorneoLeggi(const char *testo, size_t len, IYAC_TORNEO_MSG *m);

/*
 * Controlli dopo la firma: azione attesa, torneo della build, variante, sessione, nonce (solo se `nonceAtteso` non è NULL:
 * dopo un riavvio l'apertura salvata non ha più la sfida), scadenza futura e non troppo lontana dall'ora del PC.
 */
int IyacTorneoControlla(const IYAC_TORNEO_MSG *m, int azioneAttesa, unsigned long long torneoBuild,
                        const unsigned char build[32], const unsigned char sessione[32],
                        const unsigned char *nonceAtteso, unsigned long long oraUnix);

const char *IyacTorneoAzioneTesto(int azione);

#endif
