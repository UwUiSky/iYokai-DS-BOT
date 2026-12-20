# Memoria di AC7 (TPM quote, tipo di TPM, HWID, #179)

## Aggiornata
19/12/2026 · ramo `feat/tpm-quote` · main unito (D205-bis c'è) · DB iyokai_wac7 · smoke da fare

## In corso
- Correzioni della caccia (bug.md, sezione AC7) e buco dell'EK del client: fatte. Quote «valida» = AIK attivata + catena EK
  verificata + chiave del certificato = ek_pub; se no `ek_non_verificato`. Fermo dopo il commit.
- Prossimo passo: revisione, poi prova su Windows (`AC-TPM` in VERIFICA_LIVE, punti 1-10).

## Fatto
- C: `tpm_analisi.c/.h` (GetCapability, PCR 0-7, SMBIOS, setupapi; D205-bis: esterno, modello disco, finestra, ore, aggiornamento,
  MAC fisico, percorsi dei driver), `tpm.c` (AIK effimera, quote, `IyacTpmSessione`, `ATTIVA` = ActivateCredential),
  `hwid.c` (ID SHA-256, classi disco_sistema/rete_pci/tpm, DIGCF_PRESENT, padri, tolti in 7 giorni, 7045 in finestra).
- Server: `ac_tpm_certificati.py` (tetto OID, ogni errore = ErroreCertificato), `ac_tpm_logic.py` (MakeCredential, controlla_aik,
  Legame, stato `non_legata`, rete in valuta), `ac_tpm_attivazione.py` + `ac_tpm_repo.py` (tabella ac_tpm_attivazioni in 1087),
  `POST /api/ac/attiva`, `ac_hwid_logic.py` (solo ID della macchina, tempi solo con un cambio, tracce_driver = dettaglio).
- Desktop: `ac_avvio.py` manda aik/ek_pub, fa ATTIVA e manda il segreto.
- Test: test_ac_tpm, test_ac_hwid, test_ac_build (attivazione su DB), test_desktop_ac_avvio_d197, ac_driver/tests/test_ac_tpm.

## Cose imparate
- `*.pem` è in .gitignore: i certificati hanno estensione `.crt`.
- `cryptography` rifiuta certificati EK veri: lettore DER tollerante in ac_tpm_certificati.
- Radici AMD «AMDTPM» prese dagli URL AIA ufficiali (ftpm.amd.com) in `data/tpm_radici/AMD_ftpm.crt`: 348/348 intermedi validi.
- mingw: niente Tbsi_GetDeviceInfo né alcune costanti NCRYPT: GetProcAddress e #ifndef.
- Test C con `-fshort-wchar`: niente wcslen/wcscmp della libc (32 bit); funzioni proprie. Chiamata prima, printf dopo.
- Una migrazione non ancora rilasciata cambiata: ricreare il DB di test (iyokai_wac7), se no la tabella nuova manca.
- I test di ac_driver/tests che importano core: lanciarli con un file di tests/.
- Il fixture `repo` dei test cambia i repository, non db.pool: passare `repo._pool`.

## Aperto
- Da confermare su Windows: attivazione su AIK effimera, formato della credenziale, tempo della SESSIONE, magia della dichiarazione,
  extraData, PCP_EKCERT. EK ECC non gestito (dà tpm_aik_non_legata).
- Driver col file tolto: firmatario non leggibile, quindi niente esclusione di CPU-Z & co.; resta solo dettaglio.
- Gioco (non solo Discord) per i «tempi brevi». Soglie (48 h, 2 h, 10 min, 7 giorni) e pesi da tarare.
- Per l'owner: AC_CONFRONTI_CHIAVE nel .env; aggiornare TrustedTpm.cab ogni qualche mese.
