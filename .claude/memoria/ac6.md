# Memoria di AC6 (input, DMA, K2Mobo)

## Aggiornata
13/12/2026 · ramo `feat/ac-input` · scheda `.claude/schede/AC6_input_dma_k2mobo.md`

## In corso
- Previsione: 5 voci (1 input, 2 movimento, 3 DMA IOMMU+cloni, 4 K2Mobo, 5 testi), mi fermo dopo la 5.
- Voce 1: fatto analisi pura + elenco `inp`/`inc`. Prossimo: `servizio/input.c` (SetupAPI USB+HID, filo, aiutante `--input`),
  aggancio in main.c (IyacInputAvvia/Ferma) e rapporto.c (IyacInputScrivi), sezione `input` in core/ac_rapporto_logic.py, pesi in ac_rischio_logic.

## Fatto
- Voce 1 (parte): `input_analisi.c/.h`, elenco `inp`/`inc` in C e Python, test `ac_driver/tests/test_ac_input.py`.

## Cose imparate
- `cc.esegui_nativo` non linka libm: niente sqrt nei .c puri (c'è IyacInRadice).
- Segnali del servizio: nomi fissi in stringhe; ogni nome deve avere peso in ac_rischio_logic.SEGNALI e testo `ac_segnale_*` in 10 lingue.

## Aperto
- Nessuno.
