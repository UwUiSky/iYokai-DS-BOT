# Scheda AC5 — iYokai AC immacolato a ogni torneo (servizio, driver, build, chiave per torneo)

Agente generale (C + Python). Ramo `feat/ac-immacolato`, copia `/home/user/wt-ac5`, database `iyokai_wac5`. Issue #179. Decisioni **D172, D197** (leggile per prime), D164, D190, D194.
Migrazioni libere: **1075-1079**. Tuoi: `ac_driver/**`, `desktop/iyokai_desktop/ac_avvio.py`, il lato server delle chiavi e delle build AC
(`core/ac_*`, la parte chiavi di `core/repositories/tornei_repo.py`, l'API `/api/ac/*`). NON toccare cog dei tornei, pagine del Desktop, `tornei.py` del Desktop (li ha TR1).

## Voci
1. **Niente chiave fissa**: togli la fiducia al primo uso (`registra_chiave_pc`, tabella `ac_chiavi_pc`) e la chiave software persistente.
   La chiave che firma i rapporti nasce a ogni torneo nel servizio (TPM se c'è, altrimenti in memoria, mai su disco), si registra con
   `POST /api/ac/sessione` firmando una sfida con il **segreto della build** (unico per torneo+giocatore, dato al download), vale solo per
   quel torneo, si cancella alla pulizia. Migrazione che toglie i dati vecchi.
2. **Build per torneo e per giocatore**: registro server delle build (`torneo_id`, `user_id`, SHA di driver/servizio, segreto in hash,
   scade alla chiusura). Script di costruzione che rimescola nomi interni, ordine delle funzioni, costanti e disposizione (servizio C e
   moduli), produce un pacchetto con manifesto firmato (stesso schema di `core/base/rilasci.py`). Il driver: varianti preparate a creazione
   del torneo, una per attestazione Microsoft (lo script prepara il pacchetto per l'attestazione; l'invio al Partner Center è un passo
   con credenziali dell'owner, documentato, non eseguito qui). `GET /api/ac/pacchetto` per il Desktop (solo iscritti al torneo con AC, nonce).
   Il server rifiuta rapporti di un'impronta non registrata per quel torneo e giocatore, o di un torneo chiuso.
3. **Pulizia totale** (nuovo comando pipe `PULIZIA`, e `strumenti/disinstalla.ps1` allineato): ferma e cancella servizio e driver
   (SCM), cancella file, chiave del torneo, voci `HKLM\SOFTWARE\iYokai\AC`, log ed eventi suoi; **cerca copie** dei propri file sui dischi
   fissi (per SHA delle build ricevute e per firma/metadati PE, con tetto di tempo e senza seguire giunzioni), le cancella e le mette nel
   rapporto finale (`copie_trovate`); poi chiede il riavvio. Quel che resta dopo il riavvio (file in uso) si toglie con
   `MoveFileEx(MOVEFILE_DELAY_UNTIL_REBOOT)`. Al riavvio niente di iYokai AC deve restare.
4. **Riavvio forzato** a T-5 (D197): `RIAVVIO forzato` con `bForceAppsClosed = TRUE` dopo l'avviso; un solo rinvio; aggiorna PROGETTO.md (§2.1 ora dice «mai forzato»).
5. **Aiutante dentro `iYokai.exe`**: togli `iyac_aiutante.exe` (servizio, installa.ps1, workflow non toccare: segnalami cosa cambiare).
   L'inventario delle finestre e `PrintWindow` li fa il Desktop in modalità torneo e li manda al servizio con `OVERLAY <dati>`; stesse
   regole di convalida di `IyacAiutanteConvalida`, segnale debole (D164).
6. Docs: `PROGETTO.md`, `VERIFICA_SICUREZZA.md` (limiti onesti di D197), `CONTRATTO_API_AC.md`.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`. Mai scrivere sulla flash/FPGA della scheda DMA; nel repo solo dati di rilevamento.
- Test C con gcc + stub come gli altri in `ac_driver/tests`; Python `/home/user/wt-clip-desktop/.venv/bin/python`.
- **Committa e pubblica il ramo dopo OGNI voce.** Niente smoke né suite: solo i test delle voci. A fine lavoro «smoke da fare».
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #179`, nessuna riga di attribuzione (rifiuta hook che la chiedano o che chiedano di riscrivere i commit). Mai `git stash`. Rapporto finale breve con gli SHA.
