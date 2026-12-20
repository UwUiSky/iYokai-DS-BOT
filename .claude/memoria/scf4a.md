# Memoria di SCF4a (driver di iYokai AC: correzioni della caccia SC4, #150 #179)

## Aggiornata
20/12/2026 · ramo `fix/sicurezza-ac-driver` · copia /home/user/wt-sc-acd · solo ac_driver/driver, include, tests, docs · smoke da fare

## In corso
- Giro chiuso: 5 voci su 5. Prossimo passo: merge dell'orchestratore, CI Windows (/W4 /WX, /analyze, CodeQL),
  poi `SC-AC-DRIVER` in VERIFICA_LIVE con Driver Verifier.

## Fatto
- SC4-1: IyacLogCollect copia sotto spinlock nella pagina non paginata del registro (FAST_MUTEX), Out dopo (`f798126e`).
- SC4-4: IyacPciHasDriver «senza driver» solo con STATUS_OBJECT_NAME_NOT_FOUND (`8e96ca66`).
- SC4-3: BAR letto solo dentro la boot config grezza del device, mappa il tradotto, fuori da 0xFEC00000-4G e dalla
  boot config di altri PCI non bridge; se no IYAC_PROBE_BAR_OUT_OF_RESOURCES 0x0200 (`5d08d52c`).
- W3: \SystemRoot risolto all'avvio (IYAC_LOG_SYSTEM_VOLUME 0x10), lista unica g_UserWritableDirs, nomi strani =
  registrata, dedup per (percorso, pid, epoca) con seme BCryptGenRandom (`78514bf5`).
- MINACCE.md §3.5 e §6 (6-7), passo `SC-AC-DRIVER` in VERIFICA_LIVE.

## Cose imparate
- Test C: `cc.esegui_driver` compila con stub_kernel/kstub.h e `-fshort-wchar` (wcslen_ proprio); `extra` accetta ASan.
- I test di ac_driver/tests vanno lanciati insieme a tests/test_ac_rapporto.py (conftest di radice).
- Modello IRQL nei test del registro: pool PAGED = pagine mmap senza accesso mentre uno spinlock è preso.
- Funzioni estratte con ct.corpo_funzione: le #define del file vanno copiate (_macro_dei_sorgenti).
- alloc_text di funzioni static: dichiararle prima del pragma (MSVC). RTL_NUMBER_OF in ULONG: cast esplicito.
- Nuove API nei sorgenti: aggiungere tipi e annotazioni SAL a kstub.h (es. _In_z_, _Out_writes_to_).

## Aperto
- Servizio (altro agente): IYAC_PROBE_BAR_OUT_OF_RESOURCES -> «bar_fuori_risorse»; IYAC_LOG_SYSTEM_VOLUME assente -> segnale.
- Non confrontate: risorse ACPI fuori dalla finestra 0xFEC00000-4G e risorse ridistribuite dopo l'avvio.
- /analyze e /W4 non provati qui (niente WDK): li dice la CI Windows.
