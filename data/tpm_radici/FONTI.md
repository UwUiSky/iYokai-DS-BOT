# Radici e intermedi dei certificati EK (D205)

Servono a `core/ac_tpm_certificati.py` per dire se il certificato EK di un TPM viene davvero dal suo costruttore.
Un file `.crt` per costruttore, in PEM (radici e intermedi insieme: la radice si riconosce perché è autofirmata).

- **Fonte:** archivio TrustedTpm.cab di Microsoft, lo stesso che Windows usa per l'attestazione
  (https://go.microsoft.com/fwlink/?linkid=2097925). Versione del 17 novembre 2026 (file `version.txt` dell'archivio).
- **Preparati con:** `cabextract -d <cartella> TrustedTpm.cab`, poi `python scripts/tpm_radici.py <cartella>`.
- **Esclusi:** i 2193 intermedi della cartella Microsoft (TPM virtuali di Azure, 5 MB). Si aggiungono con `--con-microsoft`.
  Un certificato EK di un TPM virtuale Microsoft dà quindi `radice_sconosciuta`; il TPM virtuale ha già il suo segnale.
- **Buco noto:** 36 intermedi AMD vecchi (emittente «AMDTPM») non hanno la radice nell'archivio. Un fTPM AMD con quella
  catena dà `radice_sconosciuta`: per questo quel segnale pesa poco (5).
- **Aggiornare:** ogni qualche mese (Microsoft aggiunge costruttori e intermedi). Rifare i due passi sopra e committare.

Nessun segreto qui: sono certificati pubblici.
