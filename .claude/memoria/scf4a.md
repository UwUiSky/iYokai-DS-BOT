# Memoria di SCF4a (driver di iYokai AC: correzioni della caccia SC4, #150 #179)

## Aggiornata
20/12/2026 · ramo `fix/sicurezza-ac-driver` · copia /home/user/wt-sc-acd · solo ac_driver/driver, include, tests, docs

## In corso
- Previsione: 5 voci (SC4-1, SC4-4, SC4-3, W3, MINACCE + VERIFICA_LIVE), mi fermo dopo la 5.
- Prossimo passo: SC4-3 (sonda.c: BAR letto solo dentro la boot config raw/tradotta del dispositivo, flag bar_fuori_risorse).

## Fatto
- SC4-1: IyacLogCollect copia sotto spinlock nella pagina non paginata del registro (FAST_MUTEX), Out dopo.
- SC4-4: IyacPciHasDriver «senza driver» solo con STATUS_OBJECT_NAME_NOT_FOUND (test in test_ac_sicurezza_driver).

## Cose imparate
- Test C: `cc.esegui_driver` compila con stub_kernel/kstub.h e `-fshort-wchar` (wcslen_ proprio).
- I test di ac_driver/tests vanno lanciati insieme a tests/test_ac_rapporto.py (conftest di radice).

- Modello IRQL nei test del registro: pool PAGED = pagine mmap senza accesso mentre uno spinlock è preso.

## Aperto
