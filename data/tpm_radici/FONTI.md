# Radici e intermedi dei certificati EK (D205)

Servono a `core/anticheat/ac_tpm_certificati.py` per dire se il certificato EK di un TPM viene davvero dal suo costruttore.
Un file `.crt` per costruttore, in PEM (radici e intermedi insieme: la radice si riconosce perché è autofirmata).

- **Fonte:** archivio TrustedTpm.cab di Microsoft, lo stesso che Windows usa per l'attestazione
  (https://go.microsoft.com/fwlink/?linkid=2097925). Versione del 17 novembre 2026 (file `version.txt` dell'archivio).
- **Preparati con:** `cabextract -d <cartella> TrustedTpm.cab`, poi `python scripts/tpm_radici.py <cartella>`.
- **Esclusi:** i 2193 intermedi della cartella Microsoft (TPM virtuali di Azure, 5 MB). Si aggiungono con `--con-microsoft`.
  Un certificato EK di un TPM virtuale Microsoft dà quindi `radice_sconosciuta`; il TPM virtuale ha già il suo segnale.
- **Radici AMD «AMDTPM» (`AMD_ftpm.crt`):** 36 intermedi AMD vecchi del cab (emittente «AMDTPM») non hanno la radice
  nell'archivio. Le due radici vengono dal server PKI ufficiale di AMD per gli fTPM, agli indirizzi scritti nell'estensione
  AIA di quegli stessi intermedi (firmati da AMD, presi dal cab di Microsoft), scaricate il 19/12/2026:
  - http://ftpm.amd.com/pki/aia/23452201D41C5AB064032BD23F158FEF (SHA-256 del DER 14aac9fd58471a612afd75d8c0955daf99f091b1863702f9e0d4113faf234f9d)
  - http://ftpm.amd.com/pki/aia/264D39A23CEB5D5B49D610044EEBD121 (SHA-256 del DER 67bd2472a546751caca5f358a78f80727531671338960a9bcfdfbe6a34d0c6a1)
  Controllo fatto: sono autofirmate («Advanced Micro Devices / AMDTPM») e tutti i 36 intermedi si verificano con la loro
  chiave (348 intermedi validi su 348). `scripts/tpm_radici.py` non tocca questo file: si aggiorna a mano allo stesso modo.
- **Aggiornare:** ogni qualche mese (Microsoft aggiunge costruttori e intermedi). Rifare i due passi sopra e committare.

Nessun segreto qui: sono certificati pubblici.
