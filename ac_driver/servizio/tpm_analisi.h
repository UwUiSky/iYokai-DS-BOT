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
    unsigned long long primo;     /* ora locale AAAAMMGGhhmmss del primo TPM o disco dopo la soglia, 0 se nessuno */
} IYAC_SETUPAPI;

/* TPM2_GetCapability(TPM_CAP_TPM_PROPERTIES, TPM_PT_MANUFACTURER, 8): sola lettura. */
void IyacTpmComandoProprieta(unsigned char cmd[IYAC_TPM_CMD_PROPRIETA_BYTE]);
int IyacTpmProprieta(const unsigned char *r, unsigned len, IYAC_TPM_PROP *p);

/* Eventi dei PCR 0-7 con la loro impronta SHA-256 (tranne EV_NO_ACTION). Mai oltre `len` o `outMax`. Ritorna `r->letto`. */
int IyacTcgPcrSha256(const unsigned char *log, unsigned len, IYAC_TCG_EVENTO *out, unsigned outMax, IYAC_TCG_PCR *r);

/* SMBIOS tipo 1 (seriale e UUID), 2 (seriale della scheda) e 3 (telaio). `tab`: dati dopo le 8 byte di 'RSMB'. */
int IyacSmbiosIdentita(const unsigned char *tab, unsigned len, IYAC_SMBIOS_ID *s);

/* setupapi.dev.log: sezioni «Device Install» con «Section start» dopo `soglia` (ora locale AAAAMMGGhhmmss). Solo conteggi. */
int IyacSetupapiConta(const char *testo, unsigned len, unsigned long long soglia, IYAC_SETUPAPI *r);

#endif
