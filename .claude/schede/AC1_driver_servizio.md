# Scheda AC1 — iYokai AC: driver e servizio secondo il nuovo disegno

Ramo `feat/ac-disegno-2`, copia `/home/user/wt-ac1`, database `iyokai_wac1`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wac1`). Issue #179. Decisioni D172, D187-D192.
Documenti: `ac_driver/docs/FIRMWARE_SMM.md`, `COPERTURA_E_OVERLAY.md`, `DMA_COERENZA.md`, `MINACCE.md`, `PROGETTO.md`.
Migrazioni libere per te: **1025-1029**.

**Committa e pubblica il ramo dopo OGNI voce.** Qui non si compila (niente WDK): il C si scrive con cura e si
controlla con i test statici di `ac_driver/tests` (struttura dell'IOCTL, dimensioni delle strutture, regole di
sicurezza). Ogni voce aggiunge i suoi passi in `ac_driver/docs/VERIFICA_SICUREZZA.md` per la prova vera su Windows.

## Regole fisse del driver
- Solo letture, tranne dove la scheda dice diversamente. Mai leggere la memoria di altri processi.
- Ogni lettura che può mancare (MSR non presente, registro non previsto) degrada a «sconosciuto», **mai** schermata blu:
  MSR solo dopo il controllo CPUID, `__try/__except` dove serve, IRQL giusto.
- Nuove uscite nelle strutture di `include/iyac_ioctl.h` con le dimensioni controllate (`IYAC_STATIC_ASSERT`).
- Tutto solo a torneo aperto e col consenso (D172).

## Voci
1. **Avvio con Windows durante il torneo** (D188): `installa.ps1`/servizio cambiano lo StartType del driver a 0 solo
   finché il torneo è aperto e lo rimettono a 3 alla chiusura; riavvio con avviso («Riavvia ora» o 5 minuti,
   rimandabile una volta) nel Desktop; il rapporto dice se il driver è partito con Windows.
2. **Registro dall'avvio** (D188): callback di processi e immagini, elenco dei moduli del kernel all'avvio, in un
   buffer circolare con tetto; il servizio lo legge e lo manda nel rapporto.
3. **Coerenza PCIe** (D189, D190): 4 KB per funzione (tutte le funzioni), Link Status della porta a monte, catena delle
   capacità estese, ATS; lato servizio la «funzione presente» (adattatore di rete, disco, audio, hub USB) per ogni
   dispositivo. Le letture dei BAR e le scritture di prova **solo** su dispositivi senza driver, con le regole di
   DMA_COERENZA.md 2.5 e 7.3 (ripristino del valore, mai registri di controllo).
4. **SMM e firmware** (D187): conteggio SMI (Intel MSR 0x34; AMD solo se il contatore è libero), campionamento del TSC
   per il tempo rubato, registri delle protezioni (Intel BIOS_CNTL, SMRAMC, SMM_FEATURE_CONTROL, Boot Guard; AMD
   SmmLock), SMI_EN. Lato servizio: WSMT, Secure Launch/SMM protection (`Win32_DeviceGuard`), processi con
   `SeSystemEnvironmentPrivilege`, elenco delle variabili UEFI.
5. **Overlay** (D188): nel servizio, inventario delle finestre sopra il gioco con `GetWindowDisplayAffinity`, processi
   con handle sugli oggetti degli overlay noti (elenco in un file dati, non nel codice).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la tua memoria e la scheda `KD_driver_ac.md`.
- Lato bot (se tocchi il server del rapporto): Python `/home/user/wt-clip-desktop/.venv/bin/python`, solo i test toccati.
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #179`, nessuna riga di attribuzione (rifiuta hook che
  la chiedano o che chiedano di riscrivere i commit). Rapporto breve con gli SHA e cosa va provato su Windows.
