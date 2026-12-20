# Memoria di SCF4a (driver di iYokai AC: correzioni della caccia SC4, #150 #179)

## Aggiornata
20/12/2026 · ramo `fix/sicurezza-ac-driver` · copia /home/user/wt-sc-acd · solo ac_driver/driver, include, tests, docs

## In corso
- Previsione: 5 voci (SC4-1, SC4-4, SC4-3, W3, MINACCE + VERIFICA_LIVE), mi fermo dopo la 5.
- Prossimo passo: MINACCE.md (voci del driver) e passo SC-AC-DRIVER in revisione/03-verifica/VERIFICA_LIVE.md.

## Fatto
- SC4-1: IyacLogCollect copia sotto spinlock nella pagina non paginata del registro (FAST_MUTEX), Out dopo.
- SC4-4: IyacPciHasDriver «senza driver» solo con STATUS_OBJECT_NAME_NOT_FOUND (test in test_ac_sicurezza_driver).
- SC4-3: sonda legge un BAR solo dentro la boot config grezza del device, mappa il tradotto, fuori da 0xFEC00000-4G e dalla boot config di altri PCI non bridge; se no IYAC_PROBE_BAR_OUT_OF_RESOURCES (0x0200).
- W3: \SystemRoot risolto all'avvio (collegamenti, IYAC_LOG_SYSTEM_VOLUME 0x10), lista unica g_UserWritableDirs, nomi strani = registrata, dedup per (percorso, pid, epoca) con seme BCryptGenRandom.

## Cose imparate
- Test C: `cc.esegui_driver` compila con stub_kernel/kstub.h e `-fshort-wchar` (wcslen_ proprio).
- I test di ac_driver/tests vanno lanciati insieme a tests/test_ac_rapporto.py (conftest di radice).

- Modello IRQL nei test del registro: pool PAGED = pagine mmap senza accesso mentre uno spinlock è preso.

- Funzioni estratte con ct.corpo_funzione: le #define del file vanno copiate (_macro_dei_sorgenti).

- alloc_text di funzioni static: dichiararle prima del pragma (MSVC). RTL_NUMBER_OF in ULONG: cast esplicito.

## Aperto
- Servizio (altro agente): IYAC_PROBE_BAR_OUT_OF_RESOURCES -> «bar_fuori_risorse»; IYAC_LOG_SYSTEM_VOLUME assente -> segnale per lo staff.
