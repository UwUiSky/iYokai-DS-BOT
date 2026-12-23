/*
 * ac_driver/servizio/tpm_analisi.h
 * ================================
 * Analisi pura per il TPM e gli identificativi del PC (D205): comando e risposta di TPM2_GetCapability (costruttore,
 * stringhe e versione del firmware), impronte SHA-256 degli eventi dei PCR 0-7 dal log TCG (per rifare i PCR sul server),
 * seriali, UUID e telaio da SMBIOS, dispositivi installati dopo Windows da setupapi.dev.log (D205-bis). Nessuna chiamata a Windows.
 * Funzioni coperte: SPEC D.18, D205.
 */
#ifndef IYAC_TPM_ANALISI_H
#define IYAC_TPM_ANALISI_H

#include <wchar.h>

#define IYAC_TPM_CMD_PROPRIETA_BYTE 22u
#define IYAC_TPM_PCR_EVENTI_MAX     1024u
#define IYAC_HWID_TESTO_MAX         65u    /* byte per testo, terminatore compreso */

/* Bit di `segnaposto`: valore vuoto o di fabbrica («To be filled by O.E.M.»), che non identifica il PC. */
#define IYAC_HWID_SEGNAPOSTO_SISTEMA 1u
#define IYAC_HWID_SEGNAPOSTO_SCHEDA  2u
#define IYAC_HWID_SEGNAPOSTO_UUID    4u

typedef struct _IYAC_TPM_PROP {
    int letto;
    unsigned produttore;          /* TPM_PT_MANUFACTURER: 4 caratteri ASCII in big-endian */
    char vendor[17];              /* TPM_PT_VENDOR_STRING_1..4, solo ASCII stampabile */
    unsigned long long firmware;  /* TPM_PT_FIRMWARE_VERSION_1 << 32 | _2 */
    int haFirmware;
} IYAC_TPM_PROP;

typedef struct _IYAC_TCG_EVENTO {
    unsigned char pcr;
    unsigned char digest[32];
} IYAC_TCG_EVENTO;

typedef struct _IYAC_TCG_PCR {
    int letto;          /* log «crypto agile» con SHA-256 letto fino in fondo */
    unsigned localita;  /* località di avvio (evento StartupLocality), 0 se non c'è */
    unsigned eventi;
    int troncato;
} IYAC_TCG_PCR;

typedef struct _IYAC_SMBIOS_ID {
    int sistema, scheda, uuid;    /* 1 se il campo c'è */
    char sistemaSeriale[IYAC_HWID_TESTO_MAX];
    char schedaSeriale[IYAC_HWID_TESTO_MAX];
    unsigned char uuidByte[16];
    unsigned telaio;              /* SMBIOS tipo 3, byte 5 (senza il bit del lucchetto), 0 se non c'è */
    unsigned segnaposto;
} IYAC_SMBIOS_ID;

typedef struct _IYAC_SETUPAPI {
    int letto;
    unsigned sezioni;             /* installazioni di dispositivi dopo la soglia */
    unsigned tpm;                 /* ... di un TPM (ACPI\MSFT0101) */
    unsigned disco;               /* ... di un disco (SCSI\Disk, NVMe) */
    unsigned long long primo;     /* ora locale AAAAMMGGhhmmss del primo TPM dopo la soglia, 0 se nessuno */
} IYAC_SETUPAPI;

/* La stringa numero `n` di una struttura SMBIOS (testi da `p`, mai oltre `fine`), ripulita; `out` ha IYAC_HWID_TESTO_MAX byte. */
void IyacSmbiosTesto(const unsigned char *p, const unsigned char *fine, unsigned n, char *out);
/* 1 se il seriale è vuoto o di fabbrica e non identifica il pezzo. */
int IyacSegnaposto(const char *s);

/* TPM2_GetCapability(TPM_CAP_TPM_PROPERTIES, TPM_PT_MANUFACTURER, 8): sola lettura. */
void IyacTpmComandoProprieta(unsigned char cmd[IYAC_TPM_CMD_PROPRIETA_BYTE]);
int IyacTpmProprieta(const unsigned char *r, unsigned len, IYAC_TPM_PROP *p);

/* Eventi dei PCR 0-7 con la loro impronta SHA-256 (tranne EV_NO_ACTION). Mai oltre `len` o `outMax`. Ritorna `r->letto`. */
int IyacTcgPcrSha256(const unsigned char *log, unsigned len, IYAC_TCG_EVENTO *out, unsigned outMax, IYAC_TCG_PCR *r);

/*
 * W1: dati della quote del rapporto, nonce (64 cifre esadecimali minuscole o maiuscole) seguito da SHA-256 del corpo (il testo
 * del rapporto prima della sezione `tpm`). Il servizio ne fa lo SHA-256: la quote copre H(nonce || H(corpo)). 1 se il nonce va.
 */
#define IYAC_TPM_QUALIFICA_BYTE 64u
int IyacTpmQualificaDati(const char *nonceHex, const unsigned char corpo[32], unsigned char dati[IYAC_TPM_QUALIFICA_BYTE]);

/*
 * W1: la dichiarazione della chiave del torneo fatta dalla AIK (NCryptCreateClaim, PCP_KEY_ATTESTATION_BLOB): sei UINT32
 * little-endian (magia, piattaforma, intestazione, byte di attestazione, firma e chiave) e le tre parti. 1 se le misure tornano.
 */
#define IYAC_TPM_CHIAVE_MAGIA 0x5344414Bu   /* 'SDAK' */
int IyacTpmChiaveAttestataValida(const unsigned char *blob, unsigned len);

/* SMBIOS tipo 1 (seriale e UUID), 2 (seriale della scheda) e 3 (telaio). `tab`: dati dopo le 8 byte di 'RSMB'. */
int IyacSmbiosIdentita(const unsigned char *tab, unsigned len, IYAC_SMBIOS_ID *s);

/* setupapi.dev.log: sezioni «Device Install» con «Section start» dopo `soglia` (ora locale AAAAMMGGhhmmss). Solo conteggi. */
int IyacSetupapiConta(const char *testo, unsigned len, unsigned long long soglia, IYAC_SETUPAPI *r);

/* D205-bis: quali dispositivi sono identificativi della macchina e quando contano. ID d'istanza in ASCII; tempi in FILETIME. */
#define IYAC_HWID_MODELLO_MAX 64u
#define IYAC_FT_ORA           36000000000ull   /* un'ora in unità da 100 ns */
#define IYAC_HWID_ORE_MAX     87600u           /* 10 anni: oltre, il numero non dice di più */
/* 1 se l'istanza non è un pezzo fisso della macchina: USBSTOR\, USB\, SD\, SDBUS\, disco virtuale (VHD, Msft Virtual Disk). */
int IyacIstanzaEsterna(const char *istanza);
/* 1 se un nodo della catena dei padri rende il dispositivo esterno: rimovibile, sotto USB o SD, o creato dal software (ROOT\). */
int IyacAntenatoEsterno(const char *istanza, int rimovibile);
/* Il modello del disco («PROD_...» in maiuscolo) dall'ID d'istanza; 1 se c'è. Stesso modello = stesso disco rienumerato. */
int IyacDiscoModello(const char *istanza, char *out, unsigned n);
/* 1 se `quando` è dopo `soglia` e non oltre `fine`. */
int IyacNellaFinestra(unsigned long long quando, unsigned long long soglia, unsigned long long fine);
/* Ore da `inizio` a `dopo`, con tetto; 0 (= «assente») se `dopo` manca o viene prima di `inizio`. */
int IyacOreDopo(unsigned long long inizio, unsigned long long dopo, unsigned *ore);
/* 1 se InstallDate è di un aggiornamento di funzionalità: chiave Setup\Source OS, o profilo utente più vecchio di un giorno. */
int IyacAggiornamentoFunzionalita(int sourceOs, unsigned long long profilo, unsigned long long installata);
/* 1 per una scheda di rete fisica (NCF_PHYSICAL, non NCF_VIRTUAL) sul bus PCI. */
int IyacMacFisico(unsigned long caratteristiche, const char *istanza);
/* ImagePath di un servizio come percorso di file: toglie virgolette e argomenti, \??\, \SystemRoot\, %SystemRoot%, %windir%,
 * percorsi relativi (System32\...) e \Windows\... senza unità. `windows`: la cartella di Windows («C:\Windows»). 1 se va. */
int IyacPercorsoDriver(const wchar_t *immagine, const wchar_t *windows, wchar_t *out, unsigned n);

#endif
