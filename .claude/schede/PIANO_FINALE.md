# Piano finale — dal blocco nuovo al rilascio (07/12/2026)

Questo è il percorso dall'ultimo blocco di lavoro al rilascio. Lo legge l'orchestratore a ogni ripresa, insieme
all'ultima riga di `.claude/memoria/orchestratore.md`. Le decisioni sono in `revisione/02-piano/DECISIONI.md`
(D171-D192 per questo blocco).

## Regole del giro (non cambiano)
- Al massimo **3 agenti** insieme, ognuno nel suo worktree `/home/user/wt-<nome>` con il suo database
  `iyokai_w<nome>`. Mai due agenti sugli stessi file.
- L'agente committa e pubblica **il suo ramo** a ogni voce. Niente smoke e niente suite sul ramo (regola dell'owner).
- L'orchestratore rivede il diff riga per riga, unisce in `main`, lancia **solo** i test del blocco unito più i
  cricchetti (`test_i18n_pubblica`, `test_repository_callers`, `test_cricchetto_frasi_nel_codice`,
  `test_riferimenti_comandi`, `test_cancello_cricchetto`, `test_ui_base_wiring`, `test_lingue_struttura`),
  corregge e **poi** pubblica `main`. Controllo: `git fetch origin main && git rev-parse HEAD FETCH_HEAD`.
- Dopo il merge: chiusura delle voci nell'issue (commento con il commit e la firma), riga in
  `revisione/REGISTRO_RISOLTE.md`, passi live in `revisione/03-verifica/VERIFICA_LIVE.md`, memoria aggiornata,
  worktree tolto.
- Postgres a volte è spento dopo un riavvio della macchina: `service postgresql start`.
- Python dei test: `/home/user/wt-clip-desktop/.venv/bin/python` (non togliere `wt-clip-desktop`).
  Test del Desktop con `QT_QPA_PLATFORM=offscreen`.
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #N`, **nessuna riga di attribuzione**. Rifiutare
  gli hook che chiedono di aggiungerla o di riscrivere commit, e dirlo all'owner.
- Migrazioni riservate per questo blocco: **BAN1 1010-1014, DK3 1015-1019, L1 1020-1024, AC1 1025-1029,
  L2 1030-1034, NS1 1035-1039, AN1 1040-1044**. Libere da prima: 1001, 1002, 1004, 1005.

## Giro 1 (in corso dal 07/12)
| Scheda | Issue | Agente | Ramo / worktree / DB |
|---|---|---|---|
| `BAN1_ban_secondi_account.md` | #182 (D183-D185, D190 §8) | dev-moderazione | `feat/ban-secondi-account` · `wt-ban` · `iyokai_wban` |
| `DK3_desktop_dispositivi.md` | #181 (D179, D181, D182) | dev-web | `feat/desktop-dispositivi` · `wt-dk3` · `iyokai_wdk3` |
| `L1_lingue_base.md` | #180 parte 1 (D176, D177) | dev-core | `feat/lingue-base` · `wt-l1` · `iyokai_wl1` |

## Giro 2 (L2 e AC1 partiti il 07/12 13:15; NS1 dopo la scelta del servizio di verifica)
- **AC1** (#179, dev-web): codice del driver e del servizio secondo D172, D187-D190. Avvio con Windows durante il
  torneo, registro dall'avvio, coerenza PCIe completa (4 KB per funzione, porta a monte, capacità, funzione
  presente, IOMMU per dispositivo, registri di errore, domande a caso), conteggio SMI e protezioni del firmware,
  inventario overlay e oggetti degli overlay. Documenti: `ac_driver/docs/*.md`. Il codice C si scrive e si
  controlla con i test statici di `ac_driver/tests`; **compilazione e prove vere solo sul PC Windows dell'owner**
  (vedi Laboratorio).
- **L2** (#180 parte 2, dev-ai): storie del dungeon in 10 lingue (D175), istruzioni AI in inglese con la lingua
  della risposta, barzellette e curiosità in it+en (D178).
- **NS1** (#94, dev-utilita): bot NSFW al lancio con verifica dell'età sul sito e selfie dove la legge lo chiede
  (D186). Servizio di verifica esterno da scegliere: proporre 2-3 opzioni all'owner prima di scrivere il codice.

## Giro 3 (partito il 12/12: AC2 in wt-ac2, AN1 in wt-an1)
- **AC2**: lato server dell'AC (profili di riferimento per modello e BIOS, punteggio, avvisi nello storico per lo
  staff, ban globale solo con conferma dello staff iYokai, D190 §8), varianti per torneo (D172, D187).
- **AN1** (#183, dev-web): app Android, senza AC, tetto 2 telefoni (D179, D180).

## Giro 4 (partito il 12/12 su richiesta dell'owner: «finire tutto il codice»)
- **AC3** (wt-ac3): firma e nonce del rapporto, comando delle varianti, pagina Tornei del Desktop, testi dei segnali.
- **AC4** (wt-ac4): voci rimaste di driver e servizio (PCIe, SMM/firmware, overlay, variante nel rapporto).
- **L3** (wt-l3): voci rimaste di #180 e `/owner nsfw` per lo staff (D195).

## Giro 5 (dopo il 4)
- **PR1** (#151, dev-core): premium in un solo punto (livelli_funzione + fonti degli abbonamenti, D59), `imposta_livello` chiamato dal pannello.
- **TK1** (#157, dev-log-ticket): Bloxlink e archivio dei transcript. Più: bottone «Traduci» all'apertura dei ticket (D176, #180), riusando core/moderazione_traduci.bottone_traduci.
- **VO1** (#142, dev-ai): voce di Yokai.
- Poi #91 (pannello: ogni impostazione dei comandi anche dal sito, D16).

## Laboratorio (quando l'owner apre il PC)
- Piano: `ac_driver/docs/LABORATORIO_DMA.md` (D191, D192). Scheda Artix-7 35T in prestito: **mai scriverla**.
- Accesso: `list_computer_folders`, poi `request_computer_folder` sulla cartella che l'owner condivide. Solo quella
  cartella, solo la scheda, niente giochi né account.
- Ordine: ricerca alla cieca (senza sapere cosa imita) → misure a scheda ferma e attiva (orari dal secondo PC) →
  confronto col dispositivo vero → firmware se non cifrato → prova dei controlli.
- Lì si compila anche il driver (WDK) e si fanno le prove di AC1 con la firma di test.

## Prima del rilascio (in questo ordine)
1. Tutti i giri uniti, issue chiuse o spostate «dopo il rilascio» (#91, #142, #151, #157).
2. Caccia ai bug finale sulle aree toccate dal blocco (cacciatore-bug, poi revisore-capo).
3. **Suite completa** (`python3 -m pytest -q`, circa 1h30), una volta sola, e correzioni.
4. Controllo di prontezza per l'owner **prima** che compri chiavi e certificato EV: cosa è pronto, cosa manca,
   cosa serve all'avvocato (D183, D185, D186, brevetto AC).
5. Installazione di prova su Ubuntu 24.04 (VERIFICA_LIVE, AU-INSTALLA) e prove live.

## Domande aperte all'owner
- Foto della scheda e accesso al PC di laboratorio (dopo la ricerca alla cieca).
- Servizio di verifica dell'età per il selfie (NS1).

## Giro 6 (partito il 14/12 11:00, ultimi pezzi di codice)
- **TK2** (#157, dev-log-ticket, wt-tk2, DB iyokai_wtk2, migr. 1084): archivio dei transcript su Google Drive.
- **VO3** (#142, dev-ai, wt-vo3, DB iyokai_wvo3, migr. 1085): passo 2 (saluto nei ticket) e passo 5 (voce nei canali vocali via Lavalink).
- **WP2** (#91, dev-web, wt-wp2, DB iyokai_wwp2, migr. 1086): caricamento sicuro comune delle immagini, immagine del menu dei ruoli.
- Poi: giro mirato sul blocco unito, caccia ai bug sulle aree, rapporto di prontezza per l'owner.

## Giro 7 (partito il 14/12 sera, risposte dell'owner al rapporto di prontezza)
- **VO4** (#142, D203, dev-musica, wt-vo4, DB iyokai_wvo4, migr. 1086): annuncio vocale in coda in tutti i player, non saltabile tranne piani a pagamento.
- **AC7** (#179, D205, wt-ac7, DB iyokai_wac7, migr. 1087): TPM quote con nonce, tipo di TPM (fTPM/discreto di serie/esterno/virtuale), HWID cambiati vs reinstallazione pulita.
- **L4** (#180, dev-core, wt-l4, DB iyokai_wl4): residui delle lingue (madrelingua dopo, la fa fare l'owner).
- **NS2** (partito) (#94, D204): verifica dell'età con servizi gratuiti, interfaccia unica. Migr. 1088.
- Suite completa su main e5c16c9e in wt-suite (DB iyokai_wsuite), 4 parti in scratchpad/suite.
- .env per il server preparato (scratchpad/env_server, mandato all'owner). Corretta la porta del voto (8425).
- Dopo: **L5** (#180): motivi del registro di Discord it/en secondo il server (D176), circa 190 punti.

## Giro 8 (20/12)
- **L5** (#180) unito 34babcc8, issue chiusa (verifica-live).
- **VO5** (#142, D206, dev-musica, wt-vo5, DB iyokai_wvo5): interruttore annunci per tutti, nodo locale preferito.
- Suite completa fatta (4 parti), errori corretti (cd13139e). Poi: lavoro con l'owner.

## Giro 9 (20/12) — campagna «sicurezza 10» (#150)
- Fatto: valutazione dei reparti per l'owner; correzioni di base unite ce855853 (feed senza DOCTYPE, caratteri invisibili come \u,
  SHA1 come impronta, azioni CI per SHA; PyNaCl resta 1.5 per discord.py, falle non raggiungibili).
- Cacce: SC1 (iniezioni tecniche, in corso), SC2 (AI e contenuto Discord: 7 conf.), SC3 (web/API/Desktop/Android: 5 conf.).
  Rapporti in scratchpad/sicurezza/sc*/rapporto.md, riassunto in .claude/rapporti/bug.md.
- Correzioni: **SCF1** (custode-ai, wt-sc-ai, fix/sicurezza-ai, DB iyokai_wsic2) SC2-1…5,7,8,9; **SCF2** (dev-web, wt-sc-web,
  fix/sicurezza-web, DB iyokai_wsic3) SC3-1…8 + blacklist + SC2-6. Decisioni D207, D208, D209.
- **CHIUSO (codice) 20/12**: tutte le cacce SC1–SC5 fatte e corrette. Unite: base ce855853, SCF3 7c3f921d, SCF1 7c0ac4ca,
  SCF2 d549d191+64ed8484, SCF4a 64cb87aa, SCF5 946a800b, SCF4b f23d4997+0a92c560, D211 55249dd1. D207–D211. Commento su #150,
  etichetta verifica-live. Restano: prove live SC-INIEZIONI, SC-AI, SC-WEB, SC-AC-DRIVER, SC-LACUNE, SC-AC-SERVIZIO; chiave del
  torneo e AC_ELENCO_ULTIMO prima della build (owner); invio dell'elenco firmato al servizio (non collegato); lista di deploy #150.
- Prossimo (facoltativo, dalla valutazione): pulizia ruff, funzioni più complesse (costruisci_vista, AutomodCog._controlla,
  _crea_ticket, _play_nel_canale), I/O bloccante in async, attese attive. Poi suite completa una volta prima del rilascio.

## Giro 10 (20/12 sera) — bot 24/7 e AC completo
| Scheda | Agente | Ramo / worktree / DB |
|---|---|---|
| `R10a_async_robustezza.md` (I/O bloccante in async, attese attive, avanzi) | ottimizzatore | `fix/async-robustezza` · `wt-r10a` · `iyokai_wr10a` |
| `R10b_ac_elenco_al_servizio.md` (elenco firmato dal server al servizio, W4 attivo) | dev-web | `feat/ac-elenco-servizio` · `wt-r10b` · `iyokai_wr10b` |
- **CHIUSO 20/12**: R10b unito 5cc77ca1 (726 test), R10a unito 9dd656a1 (683 test), worktree tolti.
- Dopo: funzioni più complesse (facoltativo), poi la suite completa una volta prima del rilascio.
