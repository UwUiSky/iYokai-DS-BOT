/*
 * ac_driver/servizio/bios_analisi.h
 * =================================
 * Analisi pura per le schede madri modificate (K2Mobo, D187 §7.1, AC6 voce 4): eventi del PCR0 dal log TCG (il codice
 * del firmware misurato all'avvio), modello della scheda da SMBIOS tipo 2, mouse PS/2 dagli ID hardware. Nessuna chiamata
 * a Windows: il servizio fa lo SHA-256 dei byte preparati qui.
 * Funzioni coperte: SPEC D.18, D187 (FIRMWARE_SMM.md 7.1).
 */
#ifndef IYAC_BIOS_ANALISI_H
#define IYAC_BIOS_ANALISI_H

#define IYAC_TCG_ALG_SHA1    0x0004u
#define IYAC_TCG_ALG_SHA256  0x000Bu
#define IYAC_TCG_EV_NO_ACTION 0x00000003u
#define IYAC_TCG_EVENTI_MAX  4096u
#define IYAC_BIOS_TESTO_MAX  64u    /* byte per testo, terminatore compreso */

typedef struct _IYAC_TCG_PCR0 {
    int letto;          /* log riconosciuto e letto fino in fondo (o fino al tetto degli eventi) */
    unsigned algoritmo; /* IYAC_TCG_ALG_SHA256 se c'è, altrimenti IYAC_TCG_ALG_SHA1 */
    unsigned eventi;    /* eventi del PCR0 presi (senza EV_NO_ACTION) */
    unsigned byte;      /* byte scritti in `out` */
    int troncato;       /* `out` pieno o troppi eventi */
} IYAC_TCG_PCR0;

/*
 * Legge il log TCG (formato «crypto agile» con Spec ID Event03 o vecchio formato solo SHA-1) e scrive in `out`, per ogni
 * evento del PCR0 tranne EV_NO_ACTION, il tipo (4 byte) e l'impronta scelta. Il contenuto degli eventi non si copia mai.
 * Mai oltre `len` o `outMax`. Ritorna `r->letto`.
 */
int IyacTcgPcr0(const unsigned char *log, unsigned len, unsigned char *out, unsigned outMax, IYAC_TCG_PCR0 *r);

/* SMBIOS tipo 2 (scheda madre): produttore e prodotto, ripuliti. `tab`: dati dopo le 8 byte di intestazione di 'RSMB'. */
int IyacSmbiosScheda(const unsigned char *tab, unsigned len, char produttore[IYAC_BIOS_TESTO_MAX], char prodotto[IYAC_BIOS_TESTO_MAX]);

/* 1 se un ID hardware (UTF-16, terminato) è di un mouse PS/2: PNP0Fxx (ACPI\PNP0F13, *PNP0F03) o ACPI\VEN_PNP&DEV_0Fxx. */
int IyacHwidMousePs2(const unsigned short *hwid);

#endif
