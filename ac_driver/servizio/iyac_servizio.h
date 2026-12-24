/*
 * ac_driver/servizio/iyac_servizio.h
 * ==================================
 * Dichiarazioni del servizio iYokaiAC: parla col driver, verifica l'elenco firmato dei dispositivi,
 * costruisce e firma il rapporto, lo consegna al modulo AC del Desktop su una pipe con ACL ristretta.
 * Funzioni coperte: SPEC D.18, D165.
 */
#pragma once

#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <winioctl.h>
#include <bcrypt.h>
#include <ncrypt.h>
#include <stdio.h>
#include <string.h>
#include <wchar.h>

#include "..\include\iyac_ioctl.h"

#define IYAC_SERVICE_NAME        L"iYokaiAC"
#define IYAC_DRIVER_SERVICE_NAME L"iYokaiAcDrv"
#define IYAC_PIPE_NAME           L"\\\\.\\pipe\\iyokai-ac"
#define IYAC_REG_KEY             L"SOFTWARE\\iYokai\\AC"
#define IYAC_REG_DESKTOP_EXE     L"DesktopExe"
#define IYAC_REG_TORNEO_APERTO   L"TorneoAperto"    /* 1 finché il torneo con l'AC è aperto (lo scrive il servizio) */
#define IYAC_REG_RIAVVIO_RINVII  L"RiavvioRinvii"   /* quante volte il giocatore ha rimandato il riavvio */
#define IYAC_REG_TORNEO_SCADENZA L"TorneoScadenza"  /* secondi Unix: oltre questo momento il torneo si chiude da solo */
#define IYAC_REG_ELENCO_DATA     L"ElencoData"      /* la data dell'elenco firmato più nuovo visto (W4): uno più vecchio si rifiuta */
#define IYAC_REG_TORNEO_FIRMATO  L"TorneoFirmato"   /* il messaggio «apri» firmato dal server (D210): si riverifica a ogni lettura */
#define IYAC_TORNEO_ORE_MAX      72u                /* tetto: se nessuno chiude il torneo, il driver torna su richiesta */

/* Tetti del servizio. */
#define IYAC_SESSION_MAX_MS      (8u * 60u * 60u * 1000u)  /* una sessione dura al massimo 8 ore */
#define IYAC_IDLE_MAX_MS         (15u * 60u * 1000u)       /* senza richieste per 15 minuti si chiude */
#define IYAC_REQUEST_MAX_BYTES   (70u * 1024u)             /* il comando più grande è ELENCO */
#define IYAC_REPORT_MAX_BYTES    (1024u * 1024u)
#define IYAC_ELENCO_MAX_BYTES    (64u * 1024u)
#define IYAC_NONCE_HEX_CHARS     64u
#define IYAC_MODULE_FILE_MAX     (256ull * 1024ull * 1024ull)

/* Avvio con Windows durante il torneo (D188). */
#define IYAC_BOOT_ENTRO_SECONDI  90u    /* un driver di avvio si carica entro questi secondi dall'accensione del kernel */
#define IYAC_RIAVVIO_ORA_S       10u    /* «Riavvia ora»: avviso di 10 secondi, annullabile dal giocatore */
#define IYAC_RIAVVIO_ATTESA_S    300u   /* conto alla rovescia di 5 minuti */
#define IYAC_RIAVVIO_RINVII_MAX  1u     /* il riavvio si può rimandare una volta sola */
#define IYAC_RIAVVIO_MARGINE_S   20u    /* dopo la scadenza del conto il servizio controlla se il riavvio è stato annullato */
#define IYAC_RIAVVIO_RIPROGRAMMA_MAX 3u /* quante volte riprogramma un riavvio forzato annullato (mai senza fine) */
#define IYAC_ERR_TORNEO_CHIUSO   0x20000001u
#define IYAC_ERR_RINVIO_USATO    0x20000002u
#define IYAC_ERR_RIAVVIO_INUTILE 0x20000003u   /* il driver è già partito con Windows: niente riavvio forzato */
#define IYAC_ERR_BUILD_SENZA_SEGRETO 0x20000004u
#define IYAC_ERR_TORNEO_DIVERSO  0x20000005u   /* SESSIONE per un torneo che non è quello della build */
#define IYAC_ERR_NON_AUTORIZZATO 0x20000006u   /* D210: manca il messaggio firmato dal server, o non vale */
#define IYAC_ERR_NON_CONSOLE     0x20000007u   /* D210: RIAVVIO da un utente che non è nella sessione console attiva */
#define IYAC_ERR_CHIAVE_TORNEO   0x20000008u   /* D210: chiave pubblica del server non configurata in questa build */
#define IYAC_ERR_MANOMESSO       0x20000009u   /* il servizio ha trovato un debugger agganciato o il proprio codice cambiato: si ferma */
#define IYAC_NOTIZIA_MAX         1536u         /* avviso di manomissione (testo + firma) tenuto nel contesto */
#define IYAC_RIAVVIO_FORZATO_S   60u    /* T-5 (D197): un minuto di avviso, poi il riavvio chiude i programmi */
#define IYAC_RINVIO_MIN_S        30u
#define IYAC_RINVIO_MAX_S        300u
#define IYAC_REG_RIAVVIO_FORZATO L"RiavvioForzato"  /* 1 dopo RIAVVIO forzato: anche il rinvio resta forzato */

/* ---- json.c: costruttore di testo JSON con tetto e caratteri sempre resi sicuri ---- */
typedef struct _IYAC_JSON {
    char *data;
    size_t len;
    size_t cap;
    BOOL overflow;
} IYAC_JSON;

BOOL IyacJsonInit(IYAC_JSON *j, size_t cap);
void IyacJsonFree(IYAC_JSON *j);
void IyacJsonRaw(IYAC_JSON *j, const char *text);
void IyacJsonKey(IYAC_JSON *j, const char *key);   /* aggiunge la virgola se serve, poi "chiave": */
void IyacJsonItem(IYAC_JSON *j);                   /* virgola tra gli elementi di un array */
void IyacJsonStr(IYAC_JSON *j, const char *bytes, size_t maxBytes);
void IyacJsonStrW(IYAC_JSON *j, const WCHAR *text, size_t maxChars);
void IyacJsonUInt(IYAC_JSON *j, unsigned long long value);
void IyacJsonInt(IYAC_JSON *j, long long value);
void IyacJsonBool(IYAC_JSON *j, BOOL value);
void IyacJsonNull(IYAC_JSON *j);
void IyacJsonHex(IYAC_JSON *j, const BYTE *bytes, size_t count);
void IyacHexEncode(const BYTE *bytes, size_t count, char *out); /* out: 2*count+1 */

/* ---- cripto.c: impronte e firma del rapporto ---- */
BOOL IyacSha256(const void *data, size_t len, BYTE digest[32]);
/* tpm.c: TPM presente e log TCG dall'avvio (lunghezza e SHA-256) via TBS, sola lettura. */
void IyacTpmLeggi(BOOL *presente, BOOL *letto, UINT32 *lunghezza, BYTE digest[32]);
/* tpm.c (D205): sezione `tpm` con quote dei PCR 0-7 sul nonce del rapporto, EK, certificato EK, eventi del log. */
struct _IYAC_FIRMA;
/* Sezione `tpm`. `corpo`: SHA-256 del rapporto fin qui (NULL se non c'è); `firma`: la chiave del torneo da certificare (W1). */
void IyacTpmScrivi(IYAC_JSON *j, const char *nonceHex, const BYTE *corpo, const struct _IYAC_FIRMA *firma);
void IyacTpmChiudi(void);   /* libera la chiave di attestazione effimera (nuova SESSIONE, PULIZIA) */
void IyacTpmSessione(IYAC_JSON *j);   /* nella risposta SESSIONE: "aik" e "ek_pub" della AIK nuova (D205) */
BOOL IyacTpmAttivaComando(const char *arg, size_t len, IYAC_JSON *out);   /* ATTIVA: ActivateCredential (D205) */
/* hwid.c (D205): sezione `hwid` con SHA-256 di seriali e UUID SMBIOS, MachineGuid e data di installazione di Windows. */
void IyacHwidScrivi(IYAC_JSON *j);
/* pezzi.c (D231): `hwid.pezzi` (RAM, processore, monitor) e il contaore di un disco NVMe; `smbios` NULL se non letto. */
void IyacPezziScrivi(IYAC_JSON *j, const BYTE *smbios, UINT len);
void IyacPezziContaore(IYAC_JSON *j, HANDLE disco);
BOOL IyacSchermiDalDesktop(const BYTE *dati, unsigned len);   /* SCHERMI: risposte DDC lette dal Desktop (D235) */

typedef struct _IYAC_FIRMA {
    NCRYPT_PROV_HANDLE provider;
    NCRYPT_KEY_HANDLE key;
    BYTE publicKey[64];     /* X || Y della curva P-256 */
    BOOL tpm;               /* chiave nel TPM (TRUE) o nel provider software (FALSE) */
    BOOL ready;
} IYAC_FIRMA;

BOOL IyacFirmaNuova(IYAC_FIRMA *f);           /* chiave del torneo nuova, effimera (D197) */
void IyacFirmaCancellaVecchia(void);           /* toglie la chiave fissa dell'AC3 se c'è ancora */
BOOL IyacBuildFirma(const BYTE *data, size_t len, BYTE signature[64]);   /* firma col segreto della build */
BOOL IyacManomesso(void);   /* autocontrollo.c: il servizio ha trovato una manomissione di sé stesso (per sempre, fino alla fine del processo) */
BOOL IyacFirmaFirma(IYAC_FIRMA *f, const BYTE *data, size_t len, BYTE signature[64]);
void IyacFirmaChiudi(IYAC_FIRMA *f);

/* ---- elenco.c: elenco firmato dei dispositivi e dei driver noti ---- */
typedef enum _IYAC_ELENCO_STATO {
    IYAC_ELENCO_ASSENTE = 0,
    IYAC_ELENCO_OK,
    IYAC_ELENCO_CHIAVE_NON_CONFIGURATA,
    IYAC_ELENCO_FIRMA_NON_VALIDA,
    IYAC_ELENCO_FORMATO_NON_VALIDO,
    IYAC_ELENCO_VECCHIO            /* W4: firmato ma più vecchio di quello già visto: rifiutato, resta quello di prima */
} IYAC_ELENCO_STATO;

#define IYAC_LABEL_MAX 32u

typedef struct _IYAC_DEV_ENTRY { USHORT ven; USHORT dev; char label[IYAC_LABEL_MAX + 1]; } IYAC_DEV_ENTRY;
typedef struct _IYAC_VEN_ENTRY { USHORT ven; char label[IYAC_LABEL_MAX + 1]; } IYAC_VEN_ENTRY;
typedef struct _IYAC_DRV_ENTRY { BYTE sha256[32]; char label[IYAC_LABEL_MAX + 1]; } IYAC_DRV_ENTRY;

#define IYAC_ELENCO_MAX_DEV 2048u
#define IYAC_ELENCO_MAX_VEN 256u
#define IYAC_ELENCO_MAX_DRV 4096u
#define IYAC_ELENCO_MAX_INP 1024u   /* dispositivi di input noti (KMBox, Titan, Cronus, ...): VID:PID USB */
#define IYAC_ELENCO_MAX_INC 128u    /* chip programmabili che possono fingere un mouse (Arduino, Teensy, WCH, ...) */

typedef struct _IYAC_ELENCO {
    IYAC_ELENCO_STATO stato;
    char data[11];
    BYTE sha256[32];          /* impronta del file intero, per il controllo lato server */
    IYAC_DEV_ENTRY *dev; ULONG nDev;
    IYAC_VEN_ENTRY *ven; ULONG nVen;
    IYAC_DRV_ENTRY *drv; ULONG nDrv;
    IYAC_DEV_ENTRY *inp; ULONG nInp;   /* righe `inp VVVV PPPP etichetta` (AC6) */
    IYAC_VEN_ENTRY *inc; ULONG nInc;   /* righe `inc VVVV etichetta` (AC6) */
} IYAC_ELENCO;

IYAC_ELENCO_STATO IyacElencoCarica(IYAC_ELENCO *e, const BYTE *data, size_t len);
void IyacElencoLibera(IYAC_ELENCO *e);
const char *IyacElencoStatoTesto(IYAC_ELENCO_STATO stato);

/* ---- driver_io.c: canale con il driver ---- */
typedef struct _IYAC_DRIVER {
    HANDLE handle;
    BOOL serviceStarted;
    IYAC_VERSION_OUT version;
} IYAC_DRIVER;

BOOL IyacDriverAvvia(IYAC_DRIVER *d);  /* avvia il servizio del driver, apre il device, controlla l'ABI */
void IyacDriverFerma(IYAC_DRIVER *d);  /* chiude il device e ferma il driver */
BOOL IyacDriverQuery(IYAC_DRIVER *d, DWORD code, const void *in, DWORD inLen, void *out, DWORD outLen);
BOOL IyacDriverProteggi(IYAC_DRIVER *d);
DWORD IyacDriverTipoAvvio(void);       /* StartType del servizio del driver, o MAXDWORD */

/* ---- avvio.c: driver con Windows finché il torneo è aperto, riavvio con avviso ---- */
typedef struct _IYAC_COPERTURA {
    BOOL torneoAperto;
    DWORD tipoAvvio;              /* StartType del servizio del driver, MAXDWORD se non letto */
    BOOL tempiValidi;
    ULONGLONG caricatoDopoSecondi; /* quando il driver si è caricato, dall'accensione del kernel */
    BOOL partitoConWindows;       /* StartType 1 e caricato nei primi IYAC_BOOT_ENTRO_SECONDI */
    BOOL riavvioNecessario;       /* torneo aperto ma il driver non è partito con Windows */
    DWORD rinvii;
} IYAC_COPERTURA;

typedef enum _IYAC_RIAVVIO_MODO {
    IYAC_RIAVVIO_ORA = 0,
    IYAC_RIAVVIO_ATTESA,
    IYAC_RIAVVIO_RIMANDA,
    IYAC_RIAVVIO_FORZATO          /* T-5 (D197): bForceAppsClosed = TRUE dopo un minuto di avviso */
} IYAC_RIAVVIO_MODO;

/* StartType 1 (apri) o 3 (chiudi) del driver. Con `apri` si salvano il messaggio firmato del server e la sua scadenza (D210). */
BOOL IyacAvvioImposta(BOOL apri, const char *firmato, size_t firmatoLen, unsigned long long scadenza);
BOOL IyacAvvioTorneoAperto(void);
void IyacAvvioCopertura(IYAC_DRIVER *d, IYAC_COPERTURA *c);
void IyacCoperturaJson(IYAC_JSON *j, const IYAC_COPERTURA *c);
/* 0 = avviato, altrimenti codice d'errore. `secondiRinvio`: durata del nuovo conto con IYAC_RIAVVIO_RIMANDA (30-300). */
DWORD IyacAvvioRiavvia(IYAC_DRIVER *d, IYAC_RIAVVIO_MODO modo, DWORD secondiRinvio);
void IyacAvvioVigila(IYAC_DRIVER *d);                   /* dal campionatore: riprogramma un riavvio forzato annullato con «shutdown /a» */
BOOL IyacAvvioPulisciRegistro(void);                    /* PULIZIA: toglie HKLM\SOFTWARE\iYokai\AC (D197) */

/* ---- eventi.c: registro dall'avvio letto dal driver (D188) ---- */
#define IYAC_EVENTI_HEAD            1024u   /* primi eventi dall'avvio: mai scartati */
#define IYAC_EVENTI_RING            4096u   /* poi gli ultimi: il più vecchio lascia posto */
#define IYAC_EVENTI_RAPPORTO_HEAD   500u    /* quanti dei primi vanno nel rapporto */
#define IYAC_EVENTI_RAPPORTO_RING   1000u   /* e quanti degli ultimi */
#define IYAC_EVENTI_PAGINE_MAX      64u     /* pagine lette dal driver a ogni giro (8 eventi l'una) */

typedef struct _IYAC_EVENTI_STATO {
    BOOL letto;                 /* almeno una lettura del driver è riuscita */
    BOOL attivo;                /* il registro del driver esiste */
    BOOL processi;              /* il driver registra i processi */
    BOOL immagini;              /* il driver registra le immagini */
    BOOL moduliAllAvvio;
    BOOL volumeSistema;         /* il driver ha risolto il volume di sistema (senza, registra ogni immagine di utente) */
    ULONG sovrascritti;         /* eventi persi nell'anello del driver */
    ULONGLONG mancanti;         /* salti nei numeri d'ordine visti dal servizio */
    BOOL primoEventoNoto;
    ULONGLONG primoEventoMs;    /* tempo del primo evento, dall'accensione del kernel */
} IYAC_EVENTI_STATO;

BOOL IyacEventiAggiorna(IYAC_DRIVER *d);                      /* legge dal driver gli eventi nuovi */
void IyacEventiStato(IYAC_EVENTI_STATO *s);
void IyacEventiScrivi(IYAC_JSON *j, IYAC_EVENTI_STATO *s);    /* oggetto JSON del registro; riempie lo stato */
void IyacEventiLibera(void);
void IyacRedigiPercorso(const WCHAR *src, WCHAR *dst, size_t dstChars);  /* \Users\nome\ -> \Users\*\ */

/* ---- pcie.c: 4 KB di ogni funzione, collegamento visto dalla porta, funzione presente, sonde (D189, D190) ---- */
#define IYAC_PCIE_DISPOSITIVI_MAX 256u
#define IYAC_PCIE_SEGNALI_MAX     16u

/* Le sonde sui dispositivi senza driver sono spente finché il servizio non le accende, e solo a torneo aperto. */
BOOL IyacSondeImposta(BOOL accese);
BOOL IyacSondeAccese(void);

/* Scrive "pcie" e "sonde" nel rapporto; i nomi dei segnali globali vanno in segnali[] (stringhe fisse). */
void IyacPcieScrivi(IYAC_JSON *j, IYAC_DRIVER *d, const char **segnali, int *nSegnali, int maxSegnali);
/* Un giro del campionatore: una domanda a caso a tempi casuali (solo con le sonde accese, a torneo aperto). */
void IyacPcieCampiona(IYAC_DRIVER *d);

/* ---- smm.c: tracce della SMM e del firmware (D187) ---- */
#define IYAC_SMM_SEGNALI_MAX 40

BOOL IyacSmmAvvia(IYAC_DRIVER *d);     /* filo che campiona solo a torneo aperto */
void IyacSmmFerma(void);
void IyacSmmSegnale(const char **segnali, int *n, int max, const char *nome);
void IyacSmmScrivi(IYAC_JSON *j, const char **segnali, int *nSegnali, int maxSegnali);

/* ---- overlay.c: finestre sopra il gioco e handle sugli oggetti degli overlay (D188) ---- */
#define IYAC_OVERLAY_SEGNALI_MAX 16

void IyacOverlayImpostaGioco(DWORD pid);               /* comando GIOCO <pid> dal Desktop (0 = nessun gioco) */
void IyacOverlayCampiona(void);                        /* un giro del campionatore, solo a torneo aperto */
void IyacOverlayScrivi(IYAC_JSON *j, const char **segnali, int *n, int max);
void IyacOverlayLibera(void);

/* ---- input.c: dispositivi USB/HID che fingono mouse, tastiera o controller; tempi e movimento (AC6) ---- */
#define IYAC_INPUT_SEGNALI_MAX 24

BOOL IyacInputAvvia(void);            /* filo che guarda i dispositivi, solo a torneo aperto */
BOOL IyacInputDalDesktop(const BYTE *dati, unsigned len);   /* INPUT: tempi e movimento misurati dal Desktop (D197) */
void IyacInputFerma(void);
void IyacInputScrivi(IYAC_JSON *j, const IYAC_ELENCO *e, const char **segnali, int *n, int max);

/* ---- dma.c: errori dell'IOMMU confrontati con WHEA, identità per i cloni (D190, AC6) ---- */
#define IYAC_DMA_SEGNALI_MAX 8

BOOL IyacDmaAvvia(IYAC_DRIVER *d);    /* filo che legge l'IOMMU a tempi casuali, solo a torneo aperto */
void IyacDmaFerma(void);
void IyacDmaScrivi(IYAC_JSON *j, IYAC_DRIVER *d, const char **segnali, int *n, int max);

/* bios.c: impronta del firmware (PCR0 dal log TCG), modello della scheda e mouse PS/2 (K2Mobo, AC6). */
#define IYAC_BIOS_SEGNALI_MAX 2
void IyacBiosScrivi(IYAC_JSON *j, const char **segnali, int *n, int max);

/* ---- campionatore.c: un filo che ogni pochi secondi aggiorna ciò che si deve seguire nel tempo ---- */
#define IYAC_CAMPIONE_MS 5000u

BOOL IyacCampionatoreAvvia(IYAC_DRIVER *d);
void IyacCampionatoreFerma(void);

/* ---- rapporto.c ---- */
BOOL IyacVarianteCalcola(BYTE out[32]);   /* SHA-256 di SHA(iyac.sys) || SHA(servizio): l'impronta della build (D172) */
BOOL IyacRapportoCostruisci(IYAC_DRIVER *d, const IYAC_ELENCO *e, const char *nonceHex, const IYAC_FIRMA *firma, IYAC_JSON *out);

/* ---- pipe.c ---- */
typedef struct _IYAC_CONTESTO {
    IYAC_DRIVER driver;
    IYAC_ELENCO elenco;
    IYAC_FIRMA firma;
    HANDLE stopEvent;
    ULONGLONG startTick;
    ULONGLONG lastActivityTick;
    BOOL endRequested;
    DWORD clientSessione;        /* sessione di Windows del client della pipe in questa richiesta */
    BYTE sfidaTorneo[32];        /* D210: sfida monouso per il prossimo messaggio firmato dal server */
    ULONGLONG sfidaTick;
    BOOL sfidaValida;
    DWORD manomissione;          /* indizi di manomissione del servizio (IYAC_MANO_*), 0 = nessuno */
    size_t notiziaLen;           /* l'avviso di manomissione già pronto (firmato se la chiave c'era), tenuto dopo l'azzeramento */
    char notizia[IYAC_NOTIZIA_MAX];
} IYAC_CONTESTO;

DWORD IyacPipeServi(IYAC_CONTESTO *c);
BOOL IyacNonceValido(const char *text, size_t len);   /* 64 esadecimali minuscoli */

/* ---- autocontrollo.c: il servizio guarda se stesso (debugger agganciato, codice cambiato in memoria) ---- */
/*
 * Misura (la sola integrità se `conIntegrita`). Alla PRIMA manomissione: l'avviso si firma una volta con la chiave di sessione (se c'è),
 * poi chiave di firma, AIK e sfida si azzerano. Niente altro: nessun file toccato, nessun ban, nessun arresto del PC. Restituisce gli
 * indizi (IYAC_MANO_*) trovati finora. `nonceHex`: il nonce del RAPPORTO in corso, o NULL.
 */
DWORD IyacManomissioneControlla(IYAC_CONTESTO *c, BOOL conIntegrita, const char *nonceHex);
void IyacManomissioneRisposta(IYAC_CONTESTO *c, IYAC_JSON *out);   /* l'avviso al posto della risposta; poi il servizio si ferma */
int IyacManomissioneSegnali(const char **nomi, int max);            /* i segnali per il rapporto (nessuno se il servizio è integro) */

/* ---- torneo.c: stato del torneo e autorizzazioni firmate dal server (D210) ---- */
#define IYAC_SFIDA_TORNEO_MS (10u * 60u * 1000u)   /* la sfida per il server vale 10 minuti, una volta sola */
BOOL IyacTorneoSfida(IYAC_CONTESTO *c, IYAC_JSON *out);   /* TORNEO sfida */
/* 0 se `testo` è un messaggio del server valido per `azione` (sfida consumata in ogni caso), altrimenti IYAC_ERR_*. */
DWORD IyacTorneoAutorizza(IYAC_CONTESTO *c, const char *testo, size_t len, int azione, unsigned long long *scadenza);
/* L'apertura salvata vale ancora? Firma, torneo e build controllati di nuovo (dopo un riavvio la sfida non c'è più). */
BOOL IyacTorneoAperturaValida(const BYTE *testo, size_t len, unsigned long long scadenza);
BOOL IyacTorneoVariante(BYTE out[32]);   /* impronta della build, calcolata una volta */

/* ---- sessione.c: chiave del torneo e firma col segreto della build (D197) ---- */
BOOL IyacSessioneComando(IYAC_CONTESTO *c, const char *arg, size_t len, IYAC_JSON *out);
BOOL IyacDomandaComando(const char *arg, size_t len, IYAC_JSON *out);   /* domanda a sorpresa del server (D187) */

/* ---- pulizia.c: pulizia totale a fine torneo (D197) ---- */
#define IYAC_PULIZIA_SHA_MAX       64u        /* impronte delle build ricevute che il Desktop chiede di cercare */
#define IYAC_PULIZIA_COPIE_MAX     200u       /* copie tenute nel rapporto: oltre si contano */
#define IYAC_PULIZIA_TEMPO_MS      (120u * 1000u)   /* tetto di tempo della ricerca su tutti i dischi fissi */
#define IYAC_PULIZIA_FILE_MAX_BYTES (64ull * 1024ull * 1024ull)   /* i nostri file sono piccoli: oltre non si legge */
BOOL IyacPuliziaComando(IYAC_CONTESTO *c, const char *arg, size_t len, IYAC_JSON *out);

/* ---- overlay.c: inventario mandato dal Desktop (D197: niente aiutante) ---- */
BOOL IyacOverlayDalDesktop(const BYTE *dati, unsigned len);
