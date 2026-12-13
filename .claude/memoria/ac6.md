# Memoria di AC6 (input, DMA, K2Mobo)

## Aggiornata
13/12/2026 · ramo `feat/ac-input` · scheda `.claude/schede/AC6_input_dma_k2mobo.md`

## In corso
- Previsione: 5 voci (1 input, 2 movimento, 3 DMA IOMMU+cloni, 4 K2Mobo, 5 testi), mi fermo dopo la 5.
- Prossimo: voce 4 K2Mobo. Sezione `bios_impronta` (servizio: log TCG via Tbsi_Get_TCG_Log -> hash eventi PCR0, modulo
  puro testato; SMBIOS 2 `scheda{produttore,prodotto}`; `mouse_ps2` via SetupAPI classe Mouse hwid PNP0F*) + spec in
  ac_rapporto_logic (SEZIONI_ABI2 + `_abi2`) + pesi + testi; confronti `bios`/`ps2` già pronti in ac_confronti_logic.

## Fatto
- Voce 1 (parte): `input_analisi.c/.h`, elenco `inp`/`inc` in C e Python (`6a72a44f`).
- Voci 1-2: `input.c` (USB/HID), aiutante `--input` (Raw Input mouse/controller), sezione `input` ABI 2, pesi, movimento
  debole (MOVIMENTO_MASSIMO), testi 10 lingue, `docs/INPUT.md`.
- Voce 3: driver `iommu.c` (GET_IOMMU), servizio `dma.c`/`dma_analisi.c` (WHEA, sezioni `iommu` e `identita`), server
  `ac_confronti*` + migrazione 1080 + data_registry, hook in `_valuta_rischio`, test `test_ac_input_dma.py` e
  `tests/test_ac_confronti.py`, DMA_COERENZA §7.6.

## Cose imparate
- `cc.esegui_nativo` non linka libm: niente sqrt nei .c puri (c'è IyacInRadice).
- Segnali del servizio: nomi fissi in stringhe; ogni nome deve avere peso in ac_rischio_logic.SEGNALI e testo `ac_segnale_*` in 10 lingue.

## Aperto
- `_abi2()` di tests/test_ac_rapporto.py ora ha le sezioni `input`, `iommu`, `identita` (obbligatorie ABI 2).
- I test in ac_driver/tests che importano core vanno lanciati insieme a un file di tests/ (conftest con le variabili).
