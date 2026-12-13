# Memoria di AC6 (input, DMA, K2Mobo)

## Aggiornata
13/12/2026 · ramo `feat/ac-input` · scheda `.claude/schede/AC6_input_dma_k2mobo.md`

## In corso
- Previsione: 5 voci (1 input, 2 movimento, 3 DMA IOMMU+cloni, 4 K2Mobo, 5 testi), mi fermo dopo la 5.
- Prossimo: voce 3. Driver `driver/iommu.c` (nuovo IOCTL GET_IOMMU: registri d'errore VT-d in sola lettura), servizio
  `servizio/iommu.c` + confronto con WHEA; lato bot `core/ac_confronti_logic.py` + repo + migrazione 1080 (cloni DSN/MAC/
  seriali USB, maggioranze impronta input), aggancio in `iyokai_ac_servizio._valuta_rischio`.

## Fatto
- Voce 1 (parte): `input_analisi.c/.h`, elenco `inp`/`inc` in C e Python (`6a72a44f`).
- Voci 1-2: `input.c` (USB/HID), aiutante `--input` (Raw Input mouse/controller), sezione `input` ABI 2, pesi, movimento
  debole (MOVIMENTO_MASSIMO), testi 10 lingue, `docs/INPUT.md`.

## Cose imparate
- `cc.esegui_nativo` non linka libm: niente sqrt nei .c puri (c'è IyacInRadice).
- Segnali del servizio: nomi fissi in stringhe; ogni nome deve avere peso in ac_rischio_logic.SEGNALI e testo `ac_segnale_*` in 10 lingue.

## Aperto
- `_abi2()` di tests/test_ac_rapporto.py ora ha la sezione `input` (sezione obbligatoria ABI 2).
