# Memoria di AC6 (input, DMA, K2Mobo)

## Aggiornata
13/12/2026 · ramo `feat/ac-input` · scheda `.claude/schede/AC6_input_dma_k2mobo.md`

## In corso
- Previsione: 5 voci (1 input, 2 movimento, 3 DMA IOMMU+cloni, 4 K2Mobo, 5 testi), mi fermo dopo la 5.
- Tutte le voci fatte (5: testi in 10 lingue controllati da test_ac_avvisi). Ramo **smoke da fare**.
- Unito con main (AC5, TR1): agganci in main.c, rapporto.c, pipe.c (INPUT), elenco.c, iyac_servizio.h, iyokai_ac_servizio.py, tornei.py, ac_avvio.py.
- Workflow Windows (non toccato): deve compilare input.c, input_analisi.c, dma.c, dma_analisi.c, bios.c, bios_analisi.c,
  driver/iommu.c; librerie hid.lib e wevtapi.lib (già nei vcxproj).

## Fatto
- Voce 1 (parte): `input_analisi.c/.h`, elenco `inp`/`inc` in C e Python (`6a72a44f`).
- Voci 1-2: `input.c` (USB/HID), aiutante `--input` (Raw Input mouse/controller), sezione `input` ABI 2, pesi, movimento
  debole (MOVIMENTO_MASSIMO), testi 10 lingue, `docs/INPUT.md`.
- Voce 3: driver `iommu.c` (GET_IOMMU), servizio `dma.c`/`dma_analisi.c` (WHEA, sezioni `iommu` e `identita`), server
  `ac_confronti*` + migrazione 1080 + data_registry, hook in `_valuta_rischio`, test `test_ac_input_dma.py` e
  `tests/test_ac_confronti.py`, DMA_COERENZA §7.6.
- Voce 4: `bios.c`/`bios_analisi.c` (PCR0 dal log TCG, SMBIOS 2, mouse PS/2), sezione `bios_impronta` ABI 2, confronto
  `usb_legacy` (migrazione 1081), testi, `test_ac_input_bios.py`, FIRMWARE_SMM §7.2. `ac_confronti` usa il pool del
  servizio AC (`repo._pool`) per i test con TorneiRepository.

- D197 (unione con AC5): niente aiutante. Il movimento lo misura il Desktop (`desktop/iyokai_desktop/ac_input.py`, Raw Input
  solo mouse e controller) e lo manda con `INPUT <IYAC_AIN_RISULTATO>`; il servizio lo convalida in `IyacInputDalDesktop`.
  `tornei.invia_input` lo lancia ogni minuto in un filo a parte. Segnale rinominato `input_dati_desktop_non_validi`,
  campo del rapporto `rifiutati` al posto di `aiutante_errore`.

- FX6-T (14/12/2026, ramo `fix/caccia6-tornei`): 5 difetti tornei D201/D202 chiusi (codice dal Desktop e piattaforme, storico ammissioni, ritiro, compagni degli ammessi, ammetti solo membri). Smoke da fare.

## Per l'owner
- Mettere nel `.env` del server `AC_CONFRONTI_CHIAVE` (almeno 32 caratteri casuali, mai nel repository). Senza, i
  confronti dei cloni (DSN, MAC, seriali) sono spenti; le maggioranze (forma, BIOS, PS/2) funzionano lo stesso.

## Cose imparate
- Uno SHA-256 di MAC o seriale si inverte: sul server solo HMAC con chiave segreta (`ac_confronti_logic.proteggi`).
- `cc.esegui_nativo` non linka libm: niente sqrt nei .c puri (c'è IyacInRadice).
- Segnali del servizio: nomi fissi in stringhe; ogni nome deve avere peso in ac_rischio_logic.SEGNALI e testo `ac_segnale_*` in 10 lingue.

- Tornei: `ammetti`/`ritira` toccano tornei_ammissioni nella stessa transazione; `corretti_a_pc` confronta lo storico con `tornei_iscritti.created_at`.

## Aperto
- `_abi2()` di tests/test_ac_rapporto.py ora ha le sezioni `input`, `iommu`, `identita` (obbligatorie ABI 2).
- I test in ac_driver/tests che importano core vanno lanciati insieme a un file di tests/ (conftest con le variabili).
