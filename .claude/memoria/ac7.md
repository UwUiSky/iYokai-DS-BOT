# Memoria di AC7 (TPM quote, tipo di TPM, HWID, #179)

## Aggiornata
19/12/2026 · ramo `feat/tpm-quote` (da main e5c16c9e) · DB iyokai_wac7 · smoke da fare

## In corso
- Previsione: 5 voci (quote C, server quote+EK, tipo di TPM, HWID D205, D205-bis). Tutte fatte. Fermo dopo il commit.
- Prossimo passo: unione con main (D205-bis in DECISIONI c'è solo su main), prova su Windows (`AC-TPM` in VERIFICA_LIVE).

## Fatto
- C: `tpm_analisi.c/.h` (GetCapability, eventi PCR 0-7 SHA-256, SMBIOS 1/2/3, setupapi.dev.log), `tpm.c` (AIK effimera PCP,
  NCryptCreateClaim PLATFORM con nonce, EK e certificato), `hwid.c` (SHA-256 ID + tracce D205-bis); agganci in rapporto.c,
  IyacTpmChiudi in sessione.c e pulizia.c, vcxproj.
- Server: `ac_tpm_certificati.py` (DER tollerante, catena), `ac_tpm_logic.py` (quote, EK, classificazione), `ac_hwid_logic.py`
  (D205 + punti D205-bis), `ac_hwid.py`, repo `ac_hwid_repo.py`, migrazione 1087, data_registry `ac_hwid` 90 giorni,
  confronti `ek` e `tpm_produttore`, pesi, testi in 10 lingue, sezioni `tpm` e `hwid` obbligatorie in ABI 2.
- Radici EK: `data/tpm_radici/*.crt` da TrustedTpm.cab (17/11/2026), `scripts/tpm_radici.py`, fonti in FONTI.md.
- Test: tests/test_ac_tpm.py, tests/test_ac_hwid.py, ac_driver/tests/test_ac_tpm.py (+ ritocchi a _abi2, firmware_residui, iyokai_ac).

## Cose imparate
- `*.pem` è in .gitignore: i certificati hanno estensione `.crt`.
- `cryptography` rifiuta certificati EK veri (seriale negativo, SET non ordinato): si usa il lettore DER di ac_tpm_certificati.
- 36 intermedi AMD «AMDTPM» non hanno radice nel cab: `tpm_ek_radice_sconosciuta` pesa 5.
- mingw non ha Tbsi_GetDeviceInfo né le costanti NCRYPT_CLAIM_PLATFORM: GetProcAddress e #ifndef.
- Nei test C: chiamata prima, printf dopo (ordine di valutazione degli argomenti non definito).
- Un peso 0 rompe test_pesi_e_soglie_sono_coerenti: i dettagli dei punti pesano 1.
- `_abi2()` ha il TPM «non presente», se no ogni rapporto pulito prende tpm_quote_assente.
- I test di ac_driver/tests che importano core: lanciarli con un file di tests/.

## Aperto
- Legame AIK-EK (MakeCredential/ActivateCredential, `PCP_TPM12_IDACTIVATION`): serve un giro in più col Desktop. Da fare.
- Da confermare su Windows: magia della dichiarazione, forma di extraData, formato di PCP_EKCERT, Tbsi_GetDeviceInfo.
- Gioco (non solo Discord) per i «tempi brevi» di D205-bis: oggi solo la cartella di Discord.
- Soglie D205-bis (48 h, 2 h, 10 min) e pesi provvisori: tarare su PC veri.
- Per l'owner: AC_CONFRONTI_CHIAVE nel .env (senza, niente HWID né cloni dell'EK); aggiornare TrustedTpm.cab ogni qualche mese.
