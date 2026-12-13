/*
 * ac_driver/servizio/smbios_analisi.h
 * ===================================
 * Lettura pura della struttura SMBIOS tipo 0 (BIOS) da una copia della tabella: nessuna chiamata a Windows.
 * Funzioni coperte: SPEC D.18, D187 (FIRMWARE_SMM.md 2.4).
 */
#ifndef IYAC_SMBIOS_ANALISI_H
#define IYAC_SMBIOS_ANALISI_H

#define IYAC_SMBIOS_TESTO_MAX 64u   /* byte per testo, terminatore compreso */

typedef struct _IYAC_SMBIOS_BIOS {
    int trovato;
    char produttore[IYAC_SMBIOS_TESTO_MAX];
    char versione[IYAC_SMBIOS_TESTO_MAX];
    char data[IYAC_SMBIOS_TESTO_MAX];
    unsigned maggiore;             /* versione del BIOS (byte 0x14), 0xFF se non indicata */
    unsigned minore;
} IYAC_SMBIOS_BIOS;

/* `tab`: dati dopo l'intestazione di 8 byte di GetSystemFirmwareTable('RSMB'). Mai oltre `len`. */
int IyacSmbiosTipo0(const unsigned char *tab, unsigned len, IYAC_SMBIOS_BIOS *out);

#endif
