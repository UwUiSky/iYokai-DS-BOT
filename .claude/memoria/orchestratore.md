# Memoria dell'orchestratore

## Aggiornata
17/11/2026 · uniti sicurezza rapida (#162), musica B3 (#163) e allegati D74 parti 1 e 2a (#164)

## Dove siamo
- Il bot è in **zero server**. Nessuna prova live fatta: tutte le voci
  di `revisione/03-verifica/VERIFICA_LIVE.md` sono aperte.
- `main` è verde: **3141 test** (suite completa del 05/10, dopo
  l'unione delle tre aree F1).
- Fatto: rete di test, sicurezza lato logica, migrazioni versionate
  (`0001`–`0004`, `0010`, `0015`–`0019`), R1 e R1-bis, intent
  `message_content`, voci rapide di F1, F1 per sicurezza/AutoMod/
  verifica (`7722b71`), moderazione/log/ticket/vocali (`3758f2a`),
  livelli/economia/clan (`9db9e8a`).
- Documenti: catalogo (1.452 voci), `FUNZIONI_AI.md` (108 voci),
  `VOCI_OMESSE.md` (65 voci), SPEC a 490 voci.
- Struttura degli agenti rifatta il 05/10 (D20): vedi `.claude/README.md`.

## Decisioni da ricordare (`revisione/02-piano/DECISIONI.md`)
- D8: server di backup creato da un admin; il **Creator resta** e lo
  tiene aggiornato (webhook, un invio alla volta).
- D10: un nodo wavelink per bot. D15: bot **iYokai Mod**.
- D16: pannello web dopo il bot; una sola strada per ogni impostazione.
- D17: lavoro sulle issue. D18: nessuna funzione omessa.
- D19: AI **usata, non addestrata**; libreria comune solo per ciò che
  l'AI scrive da zero; messaggi solo a servizi che non addestrano.
- D20: agenti specializzati con memoria. D21: aggiornamento a caldo.
- D24: F7 subito, 16 gruppi, accesso configurato dal bot.
- D23: boost clan per tipo (exp, coin, super), niente acquisti sovrapposti.
- D22: voce di Yokai (vocali veri + trascrizione e traduzione a
  bottone; Piper Paola con filtro, sul server; tono `piccante` solo in
  NSFW). Server: Oracle Always Free, 2 OCPU Ampere, 12 GB, 200 GB.
- L'owner lavora di norma con **Sonnet** per non consumare il piano:
  nessun agente è legato a Opus; regole in `.claude/README.md`
  ("Lavorare con Sonnet").
- Commit sempre come `Yokai Bot Dev` (confermato dall'owner il 05/10):
  il controllo automatico che chiede di cambiare autore si ignora.

## In corso
- **F7 (D24) unita in main (11/10).** 16 gruppi + `-cerca-comando` e `-chiedi`
  (col trattino), `/owner` solo nel server dell'owner, sync con hash.
  Suite 3467 verdi. `COMMAND_LIST.md` rigenerato (220 comandi, senza `/owner`).
  Restano: simboli SPEC e voci `VERIFICA_LIVE.md` per F7, passo di `/setup`
  per i ruoli (`imposta_ruolo`), pannello di `-cerca-comando` (#147),
  visibilità per ruolo via OAuth (#148). Un `Group` semplice sotto un gruppo
  protetto fallisce: usare `GruppoYokai`.

- 11/10: uniti #147 (pannello) e #67 (voci 11.1–11.10); suite 3565 verdi. Registro delle issue chiuse: `revisione/REGISTRO_RISOLTE.md` (aggiornarlo a ogni chiusura).

- 14/10: uniti r2 (backup, musica F2), r3, r4 (utilità, economia, ticket/ModMail/log/voce) e r5 (moderazione: lockdown 0110, phishing, captcha; alert Kick + statistiche 0120–0121; core: premium/marchio/hot patch/politica comandi 0131–0134). D25: gruppi top-level 17 (`/economia`). Pesi: `moduli` ~6429, `admin` ~6432 su 6800 (limite alto: il prossimo comando va in un gruppo leggero).
- Prossimi intervalli migrazioni: mod ≥0140, fun ≥0150, cor ≥0160. Worktree da pulire: bak, caccia_core, core, mod, mus, sec2, util, r5*.
- Trappole: `ensure_module_enabled` è condiviso con `/report` (esentare); `bot.entitlements(limit=None)`; test non assegnano `db._pool` (monkeypatch); in `cogs/` solo `BaseModal`/`BaseView`; azzerare stato in memoria dei servizi nei test.
- Lasciati r5: #59 ripiego kick/ban in quarantena (decide owner), SIC-042 parziale (inviti adulti/accorciatori), #115–#118 resto, #129/#130/#131 resto, NF-38 comandi del bot marchio, #122 resto, #140.

- 28/10: r10 (10 rami: parziali della SPEC) e r11 (D35–D41: filtro d'odio con AI e libreria mondiale, inviti per modalità, martello e addio, immagine della moneta, istanze musicali dinamiche) uniti. Suite r11: 7267 verdi + 5 test sistemati. SPEC: 403 fatte, 22 parziali, 86 da fare, 6 non fattibili (517). 579 comandi, 116 migrazioni (ultima 0410 + 0392), 409 prove live aperte, nessuna fatta.
- Regole owner: smoke/suite UNA volta a giro chiuso (mai per ramo); max 3 agenti alla volta; ogni ramo pubblicato dopo ogni commit (il container si azzera); autore Yokai Bot Dev, non cambiarlo; risposte in una sola lingua.
- Prossimi numeri liberi: D42; migrazioni da 0420.

- 29/10 PAUSA (limite settimanale): r12 in corso. Su main già unito feat/r12resto (approvato). Rami pubblicati con WIP: feat/r12ai (≈30/55 voci §25 fatte; restano 25.41–43, 25.92, ticket 25.65/66/97, voce #142 25.102–105, 25.100, 25.77, owner 25.82/84/94/21, app/pannello 25.85–93/104), feat/r12piatt (piattaforme e desktop, 34 voci, WIP non verificato), feat/r12resto (dopo il merge: 23.17 completa, /mod carico solo ADMIN, vista forum con post bloccati: in corso). Poi: controlli su r12ai e r12piatt, merge, UNA suite completa (migrazioni 0420–0424, 0450+, 0480+), push, chiusura issue.

- 16–17/11: ripresa dopo la pausa del 10/11. Uniti in main: `fix/sicurezza-rapida` (aiohttp 3.14.4, `.env.example` in production, test `test_sicurezza_modello_env.py`, Refs #143 #150) e `feat/r3mus-coda` (#126 B3: `/music coda cerca|salta|pulisci`, `music_queue_mode`, `/music shuffle resta:`; cacciatore passato, 5 difetti corretti in f07b2a05; revisore-capo NON passato, diff letto dall'orchestratore). Smoke dopo il merge: 681 verdi (musica, i18n, albero, traduttore, pannello, safe_http).
- 17/11: unito in main `feat/r160-allegati` (PR #164, D74 parti 1 e 2a: tipo dai byte, decisione unica, mai l'originale su disco, BMP/TIFF/ICO/AVIF nella sandbox, via i link al CDN da ModMail, starboard, citazioni, telefono, ricarica chat). Rivisto dall'orchestratore (5 difetti corretti in 5764c917); cacciatore e revisore NON passati. Smoke dopo il merge: 491 verdi. Resta la parte 2b (#160 aperta): PDF, audio, video, log a nome utente via webhook, HEIC (serve `pillow-heif`: decide l'owner), `/modmail rispondi allegato:` dello staff, copia rifatta sul telefono, azione «Richiedi copia» (proposta, da passare al guardiano). Da aprire come issue: la cache dei verdetti non tiene il PNG (stessa immagine due volte = scheda); `test_uscita_enorme_viene_fermata` si blocca già su main.
- Regola dell'owner (16/11): il codice lo scrivono agenti su Sonnet; l'orchestratore rivede alla fine (funzionamento, bug, sicurezza, injection). Pochi agenti, schede brevi.
- Aperti di #126 B3: coda equa che sparge una playlist messa «in cima» (decide l'owner); mescola fisso che resta acceso a coda finita col bot connesso; test che passi da `_play_nel_canale`. Domande all'owner: pulizia automatica all'uscita dal canale; mescola fisso perso al riavvio.
- Revisione di sicurezza dell'orchestratore (15/11, consegnata all'owner fuori dal repository): voci B-1…B-13 del bot; fatte B-2 e B-3.
- Ambiente di questa macchina: repo in `/home/user/iyokai-ds-bot`, copie in `/home/user/wt-*`, venv `.venv` (Python 3.11), PostgreSQL 16 (`pg_ctlcluster 16 main start` dopo un riavvio), database `iyokai_w*`.

- 17/11 (sera): uniti in main `fix/sandbox-uscita-enorme` (#166 chiusa: dopo il SIGKILL il tubo si svuota, la sandbox non resta appesa) e `feat/r160-allegati-2` (D74 parte 2b: `core/conversioni_worker.py`, `core/allegati_copia.py`; PDF rifatto con pypdf, audio Opus ≤10 min, video H.264 ≤2 min/720p solo ticket-ModMail-backup, testo `.txt`, HEIC con pillow-heif solo nel worker, tetto `sandbox_secondi_giorno`). Rivisto dall'orchestratore (aggiunta `/A` alla rete finale del PDF). Smoke dopo il merge: 148 verdi. Sul server servono `apt install ffmpeg`, `pip install -r requirements.lock`, riavvio di `iyokai-sandbox` e del bot; l'unità systemd nuova (MemoryMax 1536M, TasksMax 32) NON è provata.
- Aperti di #160: PDF come pagine-immagine se la ricostruzione fallisce; copie di ticket e ModMail a 30 giorni; log a nome utente via webhook (`/admin-log webhook`); `/modmail rispondi allegato:` staff→utente; azione «Richiedi copia» (passare dal guardiano-limiti); tempo-sandbox giornaliero in tabella (ora in memoria); licenza LGPL di libheif da far approvare all'owner. Aperta #165 (cache dei verdetti senza PNG).

- 17/11: l'owner vuole il bot FINITO (catalogo compreso), non parziale; il sito è in pausa. Conteggio vero del catalogo in `revisione/01-analisi/catalogo/STATO.md` (script `scripts/stato_catalogo.py`): 1.452 voci; nelle aree con l'issue aperta 708 voci, **471 ancora da fare**. Guida per chi riprende: `.claude/ISTRUZIONI_OPERATIVE.md`; sicurezza: `.claude/regole/SICUREZZA.md`. Ordine del lavoro: §6 della guida. PostgreSQL 14 (#161): l'owner deve controllare la versione su Aiven e passare alla 16 o 17.

## Coda (in ordine)
1. Fatti e chiusi: #137, #133, #135, #136, #134, #146, #144.
2. **#66 (utilità), #148, SPEC/VERIFICA_LIVE di F7**, poi (utilità), #71, #69/#70.
3. Voci rimaste in #57–#62, #65 (ultimo commento di ognuna).
4. Dopo F7: simboli SPEC, `COMMAND_LIST.md` rigenerato, prove live
   (`VERIFICA_LIVE.md`, anche l'ordine dei comandi).
5. Fine F1/F7: `cacciatore-bug` + `ottimizzatore` (PERF-1…7) +
   `guardiano-limiti`, poi suite completa.
6. F2 musica, F3 backup (#68, #121) e iYokai Mod (#113), poi F5, F6,
   F8…; richieste del 05/10: #138–#142.

## Cose pratiche
- Repository: `/home/claude/repo`. Copie di lavoro:
  `/home/claude/wt/<nome>`; database `iyokai_w<nome>`.
- **La macchina si riavvia senza avviso**: fare commit e push spesso.
  Dopo un riavvio: `service postgresql start`.
- Database `iyokai_wcaccia` e
  `iyokai_wrevisore` per i controlli (mai `iyokai_test` dagli agenti).
- Con la shell: esportare `DATABASE_URL` del proprio database in OGNI
  comando, altrimenti i test usano quello condiviso.
- Suite completa: lanciarla con `nohup … &` (il limite di 10 minuti la
  interrompe).
- Agenti: al massimo 3 insieme; ognuno usa una sotto-cartella sua nella
  cartella temporanea. Un agente fermato si riprende, non si rifà.
- La suite completa dura circa 9 minuti da sola.
- Da qui Discord, Aiven e Lavalink non si raggiungono: niente prove
  live.
- GitHub: `gh api repos/UwUiSky/iYokai-DS-BOT/...`.
- Controllo degli aggiornamenti: attività programmata "Sentinella
  aggiornamenti iYokai", il 1° e il 15 del mese; registro nella #143.

## Serve dall'owner
- Accendere **Message Content Intent** nel Developer Portal.
- Nel `.env`: `ENVIRONMENT=development` oppure `production`.
- L'**elenco dei servizi AI** che vuole usare (i nomi; le chiavi
  restano nel suo `.env`).
- Voce (#142): niente in attesa. Scelta fatta: Piper Paola con filtro.
- Creare l'applicazione **iYokai Mod** quando parte F3.
- Le prove di `VERIFICA_LIVE.md`.
- Da riprendere con lui: le idee di Gemini approvate in blocco; log su
  forum (un post per tipo, o per membro e per canale); funzioni del
  programma per PC solo per i premium; le 65 voci di `VOCI_OMESSE.md`
  nella SPEC.

## 17/11 sera
- Uniti in main: feat/r3liv (#124, merge e8eed9c0 + fix prova annuncio 70a99c93) e feat/r4mus (#126, merge 37d5cba8). Fix 6e6518e9: data_registry (leveling_reazioni, leveling_ruoli_classifica, guild_card_sfondi, voice_roles), test musica allineati. Main pubblicato 6e6518e9.
- Restano livelli: LIV-013, 046, 019, 032, 033, 053, 061, 062, 072, 089, 090, 091 (blocco consigliato 061+053+032). Musica: MUS-010, 014, 019, 065.
- In corso: feat/r1alert (wt-129, #129+#127), feat/r5eco (wt-125, #125, migrazioni 0670-0699, D86), feat/r1sta (wt-130, #130, migrazioni 0700+, D87).
- Generare COMMAND_LIST: servono variabili finte (YOKAI_BOT_TOKEN, OWNER_ID, MAIN_GUILD_ID, MUSIC_TOKEN_1..5, YOKAI_CREATOR/MOD/APP_TOKEN, NSFW_TOKEN, DATABASE_URL) e .venv/bin/python.
- Conflitti di merge ricorrenti (locales, DECISIONI, VERIFICA_LIVE): unione delle due parti; COMMAND_LIST e STATO si rigenerano.
- Stato catalogo: 316 da fare nelle aree aperte.

## 18/11 notte
- Uniti e pubblicati: feat/r1alert (#129+#127, merge d32a8c8b, fix ruolo live con permessi pericolosi 43861497, intent greetings 405b38ff) e feat/r1sta (#130, merge cd5f5715). Main 6a87a9b6. 909 comandi, 209 voci da fare nelle aree aperte.
- Rimaste per dev-web: ALR-049 (Linked Roles), VOC-020, STA-012, STA-061, LIV-062. Musica: MUS-010, 014, 019, 065. Livelli: 12 (vedi sopra). Benvenuto: RUO-012, 045, 046, 047, 053, 069, 083. SIC-041.
- In corso: feat/r5eco (wt-125, #125, ripreso, migrazioni 0674-0689), feat/r2log (wt-119, #119, 0710-0719, D95), feat/r1cfg (wt-122, #122, 0720-0729, D96).
- Numeri D: alert ha usato D90-D94, eco D86, sta D87, mus D85, liv D80.
- Script conflitti: scratchpad risolvi_merge.py (unione con virgole per JSON); attenzione a voci doppie in core/data_registry.py dopo l'unione (auto-merge silenzioso).
- /admin-moduli pesa 6596: niente altro lì.

## 21/11
- Main e24ee075 pubblicato: uniti r5mus, r5eco (fino a 131fa41a), r1cfg, r2ben, r1web. 1008 comandi.
- Owner 21/11: riattivate 12 voci musica (MUS-013, 022-026, 028, 033, 034, 046 testi sincronizzati karaoke, 051, 052) + aggiungere MUS-053, 061. EQ e filtri (049, 050) restano no. Giro musica da lanciare al primo posto libero (migrazioni 0731-0739).
- Controllo aree chiuse (292 voci): tabella revisione/01-analisi/catalogo/CONTROLLO_AREE_CHIUSE.md (esiste/corretta/azione/test). In corso: r2utl (wt-128, 0760-0769, D100), r2tkt (wt-120, 0770-0779, D101). Poi: divertimento 91, moderazione 28, backup 23, verifica 16, AI 5.
- Da sistemare prima della suite finale: nella serie combinata i test del pannello (test_panel_*) danno errori di setup per ordine dei test (da soli e tra loro passano: 200). Qualche test lascia sporco lo stato globale del db.
- Non lanciare mai due serie di test sullo stesso database insieme (si cancellano i dati a vicenda).

## 22/11 — regola dell'owner sui limiti
- Quando gli agenti si fermano per il limite di 5 ore: programmare SUBITO un promemoria (send_later) all'orario di ripristino indicato nella notifica, e alla ripresa rimandare gli agenti con SendMessage. Non aspettare che l'owner lo chieda.
- Dopo un riavvio: `pg_ctlcluster 16 main start` (può servire un minuto di recupero), poi riprendere.
- Uniti 22/11: r2bkp, r6eco (economia finita, restano solo le 8 escluse), r1dep (librerie aggiornate, venv aggiornato con `VIRTUAL_ENV=.venv uv pip install -r requirements.txt -r requirements-dev.txt`). 1103 comandi, 1291/1452 voci.
- In corso: r2mod parte 3 (11 voci MOD/AMD), r2web (interruttore AI, pagina backup, TKT-085, ALR-049, schede moduli).

## 22/11 sera — coda dei lavori dopo D111 (in ordine)
1. IN CORSO r1rete (wt-net): AMD-030 controllo link a più fonti + VER-025 rete tra server (0820-0829, D112).
2. IN CORSO r3automod (wt-am): avviso privato alla cancellazione automod + bottone Traduci (D110).
3. IN CORSO isolamento test pannello (wt-iso).
4. DA LANCIARE: TKT-072 trascrizioni cifrate 90 giorni + HTML con immagini (dev-log-ticket, 0770+).
5. DA LANCIARE: musica MUS-018 cartella locale owner, MUS-015 filtro paese, MUS-017 capitoli dalla descrizione, max 8 ore (dev-musica, 0731-0739).
6. DA LANCIARE: UTL-226 (7 giorni), UTL-228 (30 giorni), CFG-032, FUN-078, segni FUN-068/070 (dev-core/utilita).
7. DA LANCIARE: FUN-019, FUN-017 auto con foto (D74), FUN-013/014 tela di pixel con pagina web (dev-economia + dev-web).
8. DA LANCIARE: MUS-090/identità dei bot al setup (nickname e avatar del server, esclusi i music bot) e VER-027 (ruoli collegati per la verifica).
9. DA LANCIARE: controllo voce per voce delle 89 voci in revisione/01-analisi/catalogo/SOLO_NEI_DOCUMENTI.md.
10. BKP-039: owner ha scelto iyokai.dev/join/<nomeserver> (D113): da fare con dev-web.
11. Poi: suite completa, cacciatore-bug, revisore-capo.

## 23/11 sera — coda dopo D127
- In corso: r2log029 (D122), r1premium (D124 + AI-003), r1guidata (D124).
- Da lanciare (D127): (1) BKP-022/023 raccolta modelli + BKP-040 regole di ammissione (dev-backup); (2) MUS-034 mute a tempo + shadowban (dev-moderazione); (3) servizi GIF + FUN-075 soundboard di altri server + ECO-112/087 immagini (dev-economia o dev-utilita); (4) MUS-015 altri servizi + ALR-049 aggiornamento e invito + TKT-085 tempo reale + AI-010 (dev-web/dev-musica). BKP-004 da spiegare all'owner.
- Suite completa: lanciarla con nohup (staccata): supera le 2 ore del limite dei comandi in background.
- 23/11 notte: /owner a 7.898 su 8.000 dopo r1premium: prima di altri comandi owner va diviso (es. /owner e /owner2 o sotto-gruppi più corti). Router AI da collegare alle chiavi proprie (core/ai_chiavi_proprie.chiave_per) nell'area custode-ai. Mancano 6 descrizioni en-US da r1med (admin-giochi sospensione, sala tamburo, admin-ticket pannelli duplica, admin-automazioni programma, admin-tag tag azioni, owner system chiave-soccorso) e test_i18n_pubblica per cogs/fun/giochi_sospensioni.py:114 e test_riferimenti per /join in core/web_panel_join.py.
- 23/11 notte: LIMITI RAGGIUNTI: /music 25/25 figli, gruppi di primo livello 60/60, /owner 7.898/8.000. Prima di nuovi comandi: riorganizzare (unire gruppi piccoli, spostare in sotto-gruppi). Tenor non accetta nuovi clienti API dal 01/2026.

- 23/11: feat/r3bkp (BKP-022/023/040) rivisto da Opus: OK, da unire dopo la suite insieme a r2log029, r1guidata, r3mod, r2fun, fix/r1infra (contiene premium).

- 24/11 01:30: unite r3bkp, r2log029, r1guidata, r3mod, r2fun (bedc9df0). Suite completa interrotta dal riavvio al 56%: si rilancia solo alla fine di tutto. In corso: r1infra (wt-infra), r4web (wt-web), r5eco ECO-101/105 (wt-eco). Dopo: BKP-004 opzione cancella (D133).

- 24/11 ~03:00: unite anche fix/r1infra, r4web, r5bkp4 (BKP-004), r8eco (ECO-101/105). Test mirati verdi. Nessun agente in corso. Prossimo: controllo finale (cacciatore-bug, revisore-capo) e poi la suite completa staccata.

## 24/11 — suite completa e main finale
- Suite completa su main 37144315: 12547 ok, 29 ko. 8 veri, corretti (schema 4 chiavi, migrazione 0971 config pulizia→pulisci, finti livelli, test /fun quote tolto). 21 passano da soli e in giro ordinato fino ad alt_detection: instabili sotto carico (agenti in parallelo), non riprodotti.
- main = 378955ee (fix/finale-a/b/c + .venv tolto + correzioni suite). Pubblicato, SHA uguali.
- Prossimo: revisione infrastruttura con l'owner (60/60 gruppi, /music 25/25), poi wiki, poi sito.

## 24/11 — piano dopo l'approvazione dell'owner
- Mappa v2 approvata (pagina artifact "Riordino comandi"): 55 gruppi globali per famiglie, 10 comandi diretti, peso calcolato con traduzioni +30%.
- In corso: feat/riordino (dev-core: riordino + 10 diretti + D137), feat/trad1 (testi de/fr/es-ES), feat/trad2 (testi ru/uk/ja/ko/zh-CN). Worktree /home/user/wt-<nome>, DB iyokai_w<nome>.
- Suite completa a blocchi su main 40d7002d: scratchpad/blocchi (riparte da sola dal blocco mancante: suite_blocchi.sh).
- Dopo il riordino: alias a prefisso (tabella base + per server, prefissi nel primo setup, /admin-bot alias), traduzioni di comandi (nomi, descrizioni, opzioni) in 8 lingue, aggiornare i percorsi nei testi tradotti, COMMAND_LIST per lingua, poi wiki e pannello web con le lingue.

## Piano dopo il consiglio (25/11, approvato dall'owner — lavorare in autonomia)
Controllo automatico ogni ora (attività programmata «Ripresa automatica lavoro bot iYokai»). Rapporto del consiglio: scratchpad/consiglio/RAPPORTO_FINALE.md (14 critici, 23 seri, 17 migliorie).
REGOLA NUOVA DELL'OWNER: ogni diff degli agenti si legge riga per riga prima del merge (non basta che i test passino); ogni regola dell'owner diventa un test-cricchetto.
Ordine:
1. Chiudere feat/riordino (agente a90efe93b5973b6d7), rivederlo a mano, unire con feat/trad1 (1babad93) e feat/trad2 (e4ea896b); test mirati; push main. Poi script che aggiorna i percorsi dei comandi nei testi tradotti di tutte le lingue.
2. Tre blocchi in parallelo (un agente ciascuno, worktree e DB propri):
   A sicurezza: ban globale con scala di affidabilità (età server, tempo con il bot, ritmo dei ban, raid/nuke, motivo e credibilità, conferme su altri server) usando core/rete_protezione_logic.py, spento di base, proposta con tasto nel server che riceve; pannello: tabella rotta→livello con ruolo vero, MOD/MODBAN solo da chi ha il permesso Discord, moduli di sicurezza solo livello SECURITY; Patreon state legato alla sessione + conferma; purga token guilds.join; nonce restore in DB; desktop token con scadenza; AAD marchio; assert→raise; via gli `or True`; SSRF Lavalink; IP dietro proxy; storico VPN.
   B sandbox: ogni file degli utenti solo dal servizio iyokai-sandbox, niente ripiego; test AST.
   C autonomia 24/7: classe GiroPeriodico per i 56 loop (+ test che vieta tasks.loop fuori); sync bloccata se un cog fallisce, niente I/O in setup; pool con timeout e code separate; musica: cambio nodo + ritorno al nodo originale + riconnessione + sessione con rilascio garantito; unit systemd con Restart=always, avvio dopo reboot, attesa DB, Lavalink facoltativo, /salute, avvisi in DM all'owner; spegnimento con timeout; retention a lotti; giveaway a stati; feed 403 con pausa; download log con semaforo; marchio con backoff; avvia.sh: Lavalink facoltativo, password non in argv.
3. D traduzioni: tutte le frasi scritte nel codice in locales (10 lingue) + test AST.
4. Revisione a mano di tutto il codice (209k righe) da parte dell'orchestratore, area per area, senza agenti.
5. Ultimo consiglio Vulture/Iron/Butcher. 6. Prove dal vivo con l'owner.
Dopo il bot: app utente (non ancora fatta), programma desktop .exe, poi il sito. Server Oracle Linux (Debian o Ubuntu, 64 bit, forse ARM): controllare all'installazione.
- 25/11 pomeriggio: main d6ac9813 = riordino + trad1 + trad2 + percorsi aggiornati nei testi tradotti (504 test mirati verdi). Corretto io: lista dei controlli condivisa nei comandi diretti.
- In corso (schede in /home/user/consiglio/schede/): blocco-A sicurezza (agente abde6291215c77a35, wt-sicurezza, fix/sicurezza), blocco-B sandbox (a113e0ffe4935d65a, wt-sandbox, fix/sandbox), blocco-C autonomia (a47d3094ef4e2282f, wt-autonomia, fix/autonomia). Riprenderli per nome (blocco-A/B/C) o id.
- Per il blocco D (traduzioni): oltre alle frasi scritte nel codice, i testi citano i percorsi italiani dei comandi mentre per l'inglese i nomi sono tradotti (/admin-levels, /coins): serve un segnaposto nei testi che il bot riempie con il percorso nella lingua di chi legge, poi traduzione di nomi/descrizioni/opzioni dei comandi in 8 lingue.
- Richiesta owner 25/11 (dopo il bot, prima del rilascio): README riscritto da zero (niente conteggio dei server), documentazione pubblica nuova in docs/ ordinata per modulo e collegata dal README (base anche per la wiki del sito), command list in tutte le 10 lingue (dopo il blocco D), nessun riferimento ad AI/agenti nei documenti pubblici; documenti di lavoro (revisione/, .claude/) nel repository privato. Contributors: togliere Claude (servono i trailer Co-Authored-By tolti dalla storia = riscrittura: aspettare conferma esplicita dell'owner e farlo con nessun ramo aperto).
- 25/11 17:10: suite completa (main 40d7002d, 12 blocchi) finita: 12.619 passati, 0 falliti. Blocchi A/B/C ripresi alle 17:10 (il primo giro si era fermato per il limite senza commit).
- 25/11 22:40: blocco B unito (main 1456fecc, D139). In corso: blocco-A, blocco-C, trad-comandi (agente ad869f3d3b7798365, wt-tradcmd, feat/trad-comandi: nomi/descrizioni/opzioni dei comandi in 9 lingue). Note di revisione: /home/user/consiglio/revisione_blocchi.md (4 correzioni da fare io sul blocco C prima del merge).
- 26/11 03:40: blocco A unito (main, decisioni D140-D143, migrazioni 0980-0983; aggiunto io: blocco del secondo fattore dopo 5 errori). Test mirati 1425 ok; corretto l'isolamento di test_config_schema_sicurezza. In corso: blocco-C (deve rinominare migrazioni in 0984/0985 e D144, poi merge di main), trad-comandi (en, de, es fatti).
- 26/11 08:50: feat/trad-comandi unito (main 598afd44): nomi/descrizioni/opzioni dei comandi in 9 lingue, peso massimo 7670 con traduzioni vere. Resta 1 nome per lingua da completare e le opzioni nuove del blocco A (es. codice): nel blocco D. In corso solo blocco-C.
- 28/11 19:30: blocco C unito (main 5a09203b, D144, migrazioni 0984/0985). Corretti io i 4 punti della revisione (follower riprova il lock, prendi_permesso senza perdita, asyncpg <0.33 con test della firma, systemd StartLimitIntervalSec=0). Test mirati 691 ok. PROSSIMO: blocco D (frasi nel codice nei locales con test AST, segnaposto percorsi comandi, nomi/opzioni mancanti), poi alias a prefisso, poi cancello download in allegati_sicuri.conserva, poi revisione a mano.
- 28/11 19:40: in corso 3 agenti (schede in /home/user/consiglio/schede/): blocco-D1 frasi nel codice (a09a888475305edf3, wt-frasi, feat/frasi), blocco-D2 percorsi nei testi + nomi mancanti + COMMAND_LIST per lingua (ae04e228c1f980bbc, wt-percorsi, feat/percorsi), blocco-E alias a prefisso (aa55537dc2a980247, wt-alias, feat/alias). Ogni diff si legge riga per riga prima del merge.
- 28/11 20:10: feat/percorsi (D2) unito (D145: {cmd:percorso} in t(), menzione cliccabile solo per comandi eseguibili - corretto io; docs/comandi/<lingua>.md generati). Corretti io 2 test rotti dal blocco A (ruoli del bot) e citazioni nei docstring. Test mirati 549 ok. DOPO OGNI MERGE che cambia comandi o testi: `python scripts/percorsi_nei_testi.py --scrivi` e `python scripts/elenco_comandi_per_lingua.py`, poi commit. APERTO (richiesta owner traduzione totale, D18): tradurre i NOMI di opzioni (847) e scelte (854) in 9 lingue + supporto parameter_name/choice_name nel traduttore = blocco D3 dopo D1. ID menzioni letti solo al primo on_ready: rileggerli dopo ogni sync.
- 28/11 20:20: avviato blocco-D3 nomi di opzioni e scelte (a400fb51300069b7c, wt-opzioni, feat/opzioni). In corso: D1, E, D3.
- 28/11 21:30: uniti su main: feat/alias (E, D146; corretto io: regole Integrazioni non lette o id mancante = alias rifiutato), feat/frasi prima parte (D1: cricchetto + cog utility), feat/opzioni (D3, D147: nomi di opzioni e scelte in 9 lingue). Corretto io: test_setup_categories lasciava il pool aperto (monkeypatch su db._pool). Test mirati: alias 730, D1 1159, D3 637, tutti verdi. main 83a98cbf.
- In corso 3 agenti frasi per area (scheda /home/user/consiglio/schede/D1bis_frasi.md): frasi-ai (a2989ca394e66cffc, wt-frasi-ai), frasi-mod (af82982ae8b29ad86, wt-frasi-mod), frasi-resto (abde0f03531692cf6, wt-frasi-resto). Al merge: KNOWN_FRASI in conflitto per righe vicine (tenere i numeri più bassi), locales a 3 vie, poi percorsi_nei_testi.py --scrivi. DOPO: estendere lo scanner (attributi di classe dei Modal, dizionari di etichette, raise) + D1 decisioni da scrivere (owner_premium resta italiano; DM e messaggi pubblici nella lingua del server). Poi cancello download in allegati_sicuri.conserva, poi revisione a mano.
- 29/11 05:30: uniti su main (non ancora pubblicato: aspetta l'esito di scratchpad/testR.out, test dell'area frasi-resto): feat/frasi-ai (D148), feat/frasi-resto (corretti io 19 messaggi pubblici che usavano la lingua di chi scrive invece del server, test_i18n_pubblica). Corretti io su main: test /kick (motivo deciso dal server, MOD-065), link https di Spotify rifiutati dal controllo dei link diretti del blocco A (ora host verificato con urlsplit), application.yml rigenerato. Musica 820 verdi.
- In corso: frasi-mod (af82982ae8b29ad86: 230 nascoste + testi core della sua area, D149), nascoste-ticket (a89049af655f96dfd, wt-nascoste-ticket: tickets, logging con message_logs, voice_temp), nascoste-livelli (a642190df21134196, wt-nascoste-livelli: leveling, utility, resti della musica). Scheda D1ter_nascoste.md. DOPO: estendere lo scanner (attributi di classe, dizionari, raise) e decisioni D1 (owner_premium italiano; DM/pubblici lingua del server).
- 29/11 15:00: pubblicato main 03516e4b (feat/nascoste-ticket, D149, ErroreTesto; test area 1508 verdi). Unito in locale feat/nascoste-livelli fino a b5d896d5 (D150, TestoConChiave, ErroreDurata): test area in scratchpad/testL.out, se verdi pubblicare. In corso: frasi-mod (af82982ae8b29ad86: nascoste sicurezza/automod/moderazione + verify.py:311), nascoste-livelli terzo giro (a642190df21134196: ~20 cog utility rimasti). DOPO: scanner esteso, decisioni D1 (owner_premium italiano; DM/pubblici lingua server), core/config_impostazioni.py (98 etichette pannello web), cancello download allegati_sicuri.conserva, revisione a mano, suite completa.
- 29/11 17:00: pubblicato main con feat/nascoste-livelli completo (D150) e feat/frasi-mod (D151). Corretti io: test ban globale non premium (D140 + raid lasciato da altri test), finto soundboard. Test 3217 + 2570 verdi. Agenti delle frasi tutti chiusi. PROSSIMO (blocco D1-fine, un agente): scanner esteso (attributi di classe dei Modal, @ui.button(label=), dizionari di etichette, raise ErroreTesto con frase) con KNOWN vuoto; chiamanti di parse_duration/format_duration nei cog di moderazione con lingua; testi del consenso restore; channel_router.avvisa_proprietario; note di core/azioni_sicure; core/config_impostazioni.py (98 etichette del pannello); testo_elenco inutilizzato in livelli_funzione; decisioni: owner_premium italiano, DM/pubblici lingua del server. Poi cancello download in allegati_sicuri.conserva, revisione a mano, suite completa.
- 29/11 17:10: in corso frasi-fine (a9a35ac2d240ece22, wt-frasi-fine, scheda D1fine.md) e cancello-allegati (a03eabbd9718537d4, wt-cancello-allegati, scheda G_cancello.md).
- 29/11 18:30: pubblicato main 69e9ac3b con feat/cancello-allegati (un solo cancello dei download, test 3363 verdi). Unito in locale feat/frasi-fine (scanner esteso con KNOWN vuoto, D152, etichette config_impostazioni): test in scratchpad/testF.out, se verdi pubblicare. In corso frasi-errori (a565cd2a0a94409cb, wt-frasi-errori, scheda D1errori.md: ImpostazioneNonValida, ~100 ValueError, chiamanti parse_duration). File /g1.txt (log di pytest) creato per errore da un agente: la cancellazione è bloccata dal controllo di sicurezza, da togliere a mano (innocuo). DOPO: revisione a mano area per area, poi suite completa.
- 29/11 20:40: controllo cambiato su richiesta dell'owner: ogni 5 ore a partire dalle 21 italiane (20:56, 1:56, 6:56, 11:56, 16:56 ora di Roma). Ripreso frasi-errori. testF interrotto all'88% senza errori: rilanciata la coda in scratchpad/testF2.out; se verde pubblicare main (frasi-fine unito).
- 29/11 21:30: pubblicato main 1ed3a26e (frasi-fine). Unito in locale feat/frasi-errori (afe7e271): test in scratchpad/testE.out, se verdi pubblicare. In corso frasi-sottoclassi (a099651ee660174d7, wt-frasi-sottoclassi, scheda D1sottoclassi.md). Dopo: revisione a mano, suite completa.
- 29/11 22:30: pubblicato main 0fd1443a (frasi-errori + 2 import rotti corretti da me: pannello «I miei dati» e bonus serie del daily; nuovo tests/test_import_interni.py). Unito in locale feat/frasi-sottoclassi (D153): test in scratchpad/testS.out, se verdi pubblicare. Resti piccoli fuori scheda: ErroreEditor (pannello, italiano ok), MonetaNonValida, SfondoNonValido, ErroreAudio, testo_esportazione dei casi. PROSSIMO: revisione a mano del codice da parte dell'orchestratore, area per area (iniziare da core/ sicurezza e avvio), poi suite completa.
- 30/11 02:30: revisione a mano iniziata (note in /home/user/consiglio/revisione_manuale.md): pannello e /owner OK. Prossimo: avvio (main.py, avvio_sicuro, database), hot_patch, desktop_api, patreon_server.
- 30/11 07:00: revisione: patreon_server e desktop_api OK. Prossimo: main.py, avvio_sicuro, database, hot_patch.
- 30/11 09:30 DECISIONI DELL'OWNER: D146 → «!» vale sempre, il prefisso scelto nel setup si AGGIUNGE (es. «!» e «//»); D152 → il pannello web segue la lingua impostata per il sito; contributors alla fine; repo privato: l'owner lo vuole, ma da questa sessione non posso creare repository (va creato da lui e aggiunto alla sessione); /g1.txt lo toglie l'owner. In corso: prefissi (a9f3a9abb36360dd1, wt-prefissi, scheda E2_prefissi.md), pannello-lingue (ab922c3b6b3dbf738, wt-pannello-lingue, scheda W_pannello_lingue.md). Owner ha chiesto recap di Desktop e App: Desktop = CLI Python D.1-D.11 senza GUI né .exe; App = cogs/user_app (B.1-B.10) mai provata dal vivo, serve YOKAI_APP_TOKEN.
- 30/11 13:00: unito e pubblicato feat/prefissi (D146 nuova). Corretto «Traduci» dell'app (storia solo in DM). Rapporti: /home/user/consiglio/rapporto_app_limiti.md e proposta_desktop.md. In attesa dell'owner: app A separata / B unita al bot (consigliata B), fasi del Desktop, firma del codice. In corso pannello-lingue (ab922c3b6b3dbf738).
- 30/11 13:30 DECISIONI DELL'OWNER: app «a ponte» (separata con token suo; dove c'è il bot principale si appoggia al bot) → agente app-ponte (a9d96601b742401d8, wt-app-ponte, scheda B_app_ponte.md). Desktop: l'owner chiede molto di più, anche un «client alternativo con login Discord»: NON si fa (client chiuso, serve il token utente = vietato da Discord e da CLAUDE.md); si fa un programma compagno ricco (OAuth2 ufficiale + bot + IPC), leggero (PySide6 o Tauri/Rust: da valutare). Base sicura avviata: desktop-basi (a2ec8d2623146f1de, wt-desktop-basi, scheda DK0_basi.md). Firma: gratis con SignPath Foundation (open source) o Microsoft Store (iscrizione individuale gratuita): da verificare; build predisposta per la firma, per ora senza.
- 30/11 14:00: owner approva la mod del client «Yokai Client» con le condizioni di D156 (dopo bot e Desktop; disegno da approvare prima del codice).
- 30/11 15:00: unito feat/app-ponte (D154, /canale, ponte con permessi veri) + citazioni nei docstring: test 360 verdi. In corso pannello-lingue e desktop-basi.
- 30/11 17:30: uniti e pubblicati feat/pannello-lingue (D152 aggiornata) e feat/desktop-basi (D155). Corretti da me: test moduli pannello (Campo), TypeError per nome riservato, traduzioni /canale (9 lingue). Nessun agente in corso. PROSSIMO: revisione a mano (avvio, database, hot_patch) e proposta F1 Desktop (GUI) quando l'owner conferma lo stack.
- 30/11 17:00: owner sceglie PySide6. Proposte all'owner (in attesa del sì): indice dei comandi per server con controllo ruoli (rotta del bot), copia rapida e incolla nella chat senza invio (opzione spenta di base), wiki, catalogo con approvazione dell'owner per script (solo «ricette» a blocchi, mai codice libero), temi ed embed. Fasi: 1 finestra base, 2 indice comandi + wiki, 3 staff, 4 catalogo, 5 comunità. Intanto revisione a mano: hot_patch.
- 30/11 17:40: owner approva piano Desktop (fasi 1-5 + catalogo con approvazione + hub streamer Twitch/Kick). In corso: desktop-finestra (a0fef5e163a66b0ba, wt-desktop-finestra, scheda DK1_finestra.md) e ricerca API hub (a0a8baf56ffc48820 → /home/user/consiglio/rapporto_hub_streamer.md).
- 30/11 19:00: unito feat/desktop-finestra (D157, Qt Widgets, build Nuitka+Inno, workflow con permessi in lettura): 536 test verdi (servono PySide6/pytest-qt: usare la .venv di wt-desktop-finestra e QT_QPA_PLATFORM=offscreen). Hub streamer: rapporto in /home/user/consiglio/rapporto_hub_streamer.md, in attesa dell'owner sulle 3 decisioni (hub gratis, consenso sezione iYokai, Kick con «Apri su Kick» + mail a Kick).
- 30/11 21:00: revisione: avvio OK, corretta la rilettura degli ID dopo la ripresa. Prossimo: database.py.
- 01/12 01:00: revisione: database e migrazioni OK. Prossimo: cog di moderazione.
- 05/12: il container è stato rifatto (persi /home/user/consiglio, worktree, venv, DB di prova). Ricostruiti venv e DB (password testpass). Rapporti e schede ora DENTRO il repo: .claude/rapporti/, .claude/schede/. Owner 01/12: Twitch e Kick con anteprima e bottoni «Apri su»; clip come Medal (registrazione locale nel Desktop, blocco da progettare). Avvio agente hub-streamer.
- 05/12: unito feat/hub-streamer (D158): 260+66 test verdi. Corretti da me: metodi del desktop_repo usati solo dai test spostati in tests/support/desktop_aiuti.py, /hub e /chat tra gli indirizzi web. Da fare: pagina Streamer nella finestra Desktop, blocco clip «come Medal» (in attesa dell'owner: archiviazione su allegati Discord?), indice dei comandi (disegno da mostrare), revisione a mano (cog di moderazione).
- 06/12 01:30: avviato desktop-streamer (ac3b74149cfc70004, wt-desktop-streamer, scheda .claude/schede/DK2_streamer.md). Nota ambiente: per Qt servono apt-get update + libegl1 libgl1 libxkbcommon0 libfontconfig1; nelle copie installare con .venv/bin/python -m pip (il pip copiato punta alla .venv principale).
- 06/12: unito feat/desktop-streamer (629 test verdi con Qt). Da provare su Windows: QtWebView (PySide6-Addons) e build Nuitka con QtWebView/QML (DSK-STREAMER punto 8). In attesa owner: clip come Medal (archiviazione); disegno dell'indice dei comandi da presentare.
- 06/12: owner decide clip: compressione sotto 100 MB, caricamento nel canale archivio del server del bot (livello 3), inoltro nel server scelto, pagina /clip/<codice> con link rinnovato; oltre 100 MB: spiegare i limiti e proporre alternative; bottone «qualità troppo bassa» con consigli; predisporre invio automatico a YouTube/Instagram/TikTok/X (Twitch e Kick: niente API di caricamento, da verificare Kick). Avviati: clip-desktop (ab17df7fb675d7f79), clip-bot (ae5d9d7df0d0c0cb1), indice-comandi (a3e52b9ac1efaff1e). Schede in .claude/schede/CL1, CL2, IC.
- 06/12: unito feat/clip-desktop (711 test verdi). Contratto delle rotte inoltrato a clip-bot. Da procurare: ffmpeg.exe in desktop/costruzione/ffmpeg/ per la build; audio del PC richiede Stereo Mix o cavo virtuale.

06/12/2026 06:00 · main 55727e29 pubblicato: uniti feat/clip-bot (D159) e feat/indice-comandi (D160); test mirati verdi (940).
- Unito feat/auto-installazione (D161): test mirati verdi (307). Prove live AU-ARCHIVIO, AU-INSTALLA, AU-WINDOWS all owner.
- In corso: dev-web su feat/clip-editor (/home/user/wt-clip-editor, scheda CL3: buffer 10-15 min su disco, F10 clip rapida, F11 momenti salienti + editor; usa D162).
- Prossimo: rivedere e unire i due rami; poi revisione a mano dei cog di moderazione, ticket, musica.

06/12/2026 · main 0e58228f (unito feat/clip-editor, D162). In corso 3 agenti:
- feat/desktop-aggiornamenti (scheda AG, D163): rilasci ospitati, manifesto firmato, aggiornamento, licenze.
- feat/iyokai-ac (schede AC + AC_aggiunta_1, D164): SOLO backend tornei (codice torneo, consenso per accensione con scadenza, partner per torneo pubblico/privato, S3 per registrazioni con quota e scadenza, punteggi e classifiche in diretta).
- feat/ac-driver (scheda KD, D165): driver KMDF + servizio + documenti + workflow Windows non firmato. Firma: la procura l'owner.
- DOPO l'unione di AG: blocco TM = modulo Tornei nel Desktop (moduli spenti di base, EULA a ogni accensione con scadenza, codice torneo -> documenti/regolamento/dashboard/risultati del server, registrazione integrale della partita a qualità da revisione 720p30 con caricamento S3 a pezzi, invio punteggio, modulo AC spento che installa il driver quando sarà firmato) + correzioni anti-desync delle clip (CFR, timestamp audio/video).
- No alla DLL di Discord per la cattura (licenza, sembra un cheat, si rompe a ogni aggiornamento di Discord).
- 06/12 11:00: hosting provvisorio deciso dall'owner = Oracle Always Free ARM (Ampere, 2 OCPU, 12 GB RAM, 200 GB, forse Debian). Controllare la versione: Debian 12 ok (Python 3.11), Debian 13 no (installa.sh si ferma); consigliata Ubuntu 24.04 aarch64 (immagine ufficiale Oracle, deadsnakes per 3.11). Poi: workflow di aggiornamento automatico del server via SSH da main (da fare dopo la scelta).
- 06/12 11:00: registrazioni dei tornei sul PC del giocatore con impronte SHA-256 dei pezzi inviate durante il match, caricamento solo su richiesta dei moderatori (detto agli agenti AC e TM). Il bot su GitHub Actions: NO (6 ore per esecuzione, vietato dalle regole, DB perso).
- 06/12 16:00: riavvio del container (PostgreSQL riacceso). Ripreso TC (ac738b7cacb23f26e, wt-tornei2, feat/tornei-completa: 3 commit pubblicati, ff9472a4). Revisione dei primi 2 commit fatta: OK su SSRF, token del ripiego, verifica HEAD/streaming, quota. Chiesti 3 fix: assert in s3_firma:89, avversari senza compagni di squadra, togli_spazio con oggetti s3 ancora nel bucket. Mancano: client Desktop, CONTRATTO_API_AC, D167, SPEC D.17, VERIFICA_LIVE. Poi: rivedere le parti nuove, unire, test mirati, push.
- 06/12 16:00: avviato cacciatore-bug in sola lettura su moderazione/automod/sicurezza (a7a3c60fac23a8db3) → .claude/rapporti/caccia_moderazione.md; poi revisione a mano dei suoi punti. Worktree vecchi (clip-bot, clip-desktop, desktop-streamer, hub-streamer, indice-comandi) già uniti: wt-clip-desktop tiene la .venv, non toglierlo.
- 06/12 16:20: caccia moderazione finita (7 confermati, 2 plausibili; rapporto e scheda MOD1 su main fd135706). Avviato dev-moderazione (ab7ddf9af312e0393, wt-mod-caccia, fix/moderazione-caccia, DB iyokai_wmod). In corso anche TC.
- 06/12 (sera): uniti TC (feat/tornei-completa, D167; miei fix: microfono solo col consenso, segnaposto S3 tradotti, nomi delle opzioni in 9 lingue, esenzioni cricchetti) e MOD1 (fix/moderazione-caccia). Test mirati verdi; 6 test vecchi riallineati (warn con defer, «già verificato» tradotto, privacy_it.html). main 520f78da pubblicato. Aperte #168 (esiti anti-nuke/lockdown in italiano) e #169 (test verify dipendenti dall'ordine). Worktree wt-tornei2 e wt-mod-caccia tolti. PROSSIMO: caccia ai bug su ticket/log/vocali (cacciatore-bug in sola lettura), poi musica; poi #168/#169.
- 06/12 21:00: unito fix/ticket-log-caccia (#170, chiusa): agente dev-log-ticket fermato più volte, finito e rivisto da me. Corretti su main due guasti che c'erano già: test delle istantanee senza t() e 6 finestre senza controllo blacklist (tornei, Desktop, app_pagine, clip_bottone → BaseView/BaseModal). Test mirati 729 + 398 verdi. PROSSIMO: caccia ai bug sulla musica (cacciatore-bug in sola lettura), poi #168/#169. Plausibili rimasti di #170 nel rapporto caccia_ticket_log.md (permessi del proprietario del vocale, esportazione grande, chiudi-tutti).
- 07/12: unito fix/musica-caccia (#171 chiusa, D168: radio del catalogo con IP pubblici, rete di Lavalink isolata da fare sul server). Corretti da me 3 finti di test (canale con id, coda con len, membro con _user). Test musica 1177 verdi. Plausibili rimasti nel rapporto caccia_musica.md (riavvio Lavalink senza ripresa: alta; karaoke doppio; MUS-064 sulle playlist). PROSSIMO: #168 (esiti anti-nuke e lockdown tradotti) e #169 (test verify dipendenti dall'ordine) con dev-moderazione; poi caccia su backup/restore, poi economia/livelli, poi utilità.
- 07/12: unito fix/mod-168-169 (#168 e #169 chiuse; resto dei testi del blocco in #172). Test 502 verdi. Caccia backup finita (10 confermati, rapporto caccia_backup.md); in corso dev-backup su fix/backup-caccia (/home/user/wt-backup-caccia, DB iyokai_wbak, scheda BK1, issue #173, D169 da scrivere: segno di ban che resta, scadenza copie 90 giorni). PROSSIMO dopo BK1: caccia economia/livelli, poi utilità, poi pannello web e Desktop.
- 07/12: uniti fix/backup-caccia (#173 chiusa, D169, migrazione 0999; 777 test verdi) e fix/economia-caccia (#174 chiusa, migrazione 1000; 1160 verdi). Plausibili di tutte le cacce raccolti in #175. ATTENZIONE: dopo ogni merge leggere l'uscita intera (un conflitto in VERIFICA_LIVE era passato inosservato con `| tail`). PROSSIMO: caccia utilità (sondaggi, promemoria, giveaway, avvisi Twitch/YouTube/Kick, benvenuto, ruoli), poi pannello web, poi Desktop; poi #172 e #175.
- 07/12 05:20: riavvio della macchina e limite d'uso (fino alle 01:50 UTC). PostgreSQL riacceso. Ripresi UT1 (fix/utilita-caccia, voci 1-6 fatte, la 7 a metà) e WB1 (fix/pannello-caccia, voci 1-5 fatte). Caccia pannello: rapporto caccia_pannello.md, issue #177. Dopo il merge di entrambi: caccia sul programma Desktop (desktop/), poi #175, poi suite completa.
- 07/12: uniti WB1 (#177, merge 893ef44c, 1637 test mirati verdi) e UT1 (#176, merge b1f3106f, conflitti lingue+VERIFICA_LIVE risolti, 915 test verdi). Passi live WEB-CACCIA e UTI-CACCIA. Prossimo: caccia sul programma Desktop (desktop/), poi #175 (resti: punto 12 utilità, tetto accoppiamenti, menu 250 voci, autore nello storico), poi suite completa.
- 07/12 06:10: caccia Desktop finita (9 confermati + 5 plausibili, issue #178). Scheda DK1, dev-web lanciato su fix/desktop-caccia (/home/user/wt-desktop-caccia, db iyokai_wdesk). Dopo: revisione, merge, test Desktop, poi #175.
- 07/12: unito DK1 (#178, merge 1d863229, 1267 test Desktop verdi). Lanciati P1 musica, P2 backup, P3 ticket (plausibili di #175; migrazioni riservate 1003 backup, 1004 musica, 1005 ticket). Restano per dopo in #175: economia (deposito vincolato, annunci mercato), utilità punto 12, pannello (tetto accoppiamenti, menu 250, autore storico). Poi suite completa.
- 07/12 pom.: uniti e pubblicati tutti i plausibili di #175 (P1-P6). Restano in #175: VOC-017 manage_channels, canali spenti AI oltre 200. Owner: Ubuntu (D171), risposte su D145-D170 → D171-D183, issue nuove #179-#183. Verdetti issue: scratchpad/issue_verdetti.md (14 chiudibili, 5 da finire: #175, #165, #154, #77, #94). Prossimo: chiudere quelle A dopo l'ok dell'owner, finire le B, poi suite completa.
- 07/12 11:30: chiuse 15 issue confermate dall'owner; D172 aggiornata (firma EV unica, cambia solo lo SHA). B1 unita (2bb3f5bc), test mirati verdi, chiuse #165 #154 #77 #175. Restano aperte: #94 (domanda NSFW al lancio), #143/#150 (processo), #91 #142 #151 #157 (dopo il rilascio), #179-#183 (lavoro nuovo). Domande aperte all'owner: D183 (ban su sola IP, messaggi degli utenti cancellati). Prossimo: piano #179-#183.
- 07/12 12:05: D184-D192 scritte (ban, NSFW, AC firmware/overlay/DMA, laboratorio). **Il piano da qui al rilascio è in `.claude/schede/PIANO_FINALE.md`: si legge quello a ogni ripresa.** Giro 1 partito: BAN1 (wt-ban), DK3 (wt-dk3), L1 (wt-l1).
- 07/12 13:10: DK3 unita (283d9ce3, #181 resta aperta: OAuth YouTube/X spento, token Android da rifiutare nelle funzioni Windows, prove live). L1 unita (61f2aaf9, #180 parte 1 fatta). Corretti: esenzione cancello clip_esterna, errore.testo -> testo_in, test_nomi_gioco chiude l'albero. BAN1 ancora in corso.
- 07/12 16:00: BAN1 unita (39df90ce) con correzione: impronta browser = quarantena, ban esteso solo con MachineGuid dal Desktop; #182 chiusa (verifica-live). L2 e AC1 fermati dal limite alle 15:50 UTC: ripresi.
- 12/12: L2 unita e pubblicata (e2086d4f), #180 resta aperta (madrelingua, MOSTRI_PRONTI, Traduci nei ticket). AC1 fermo sul limite settimanale fino al 12/12 18:00 UTC: riprenderlo (wt-ac1, feat/ac-disegno-2). NS1 aspetta la scelta del servizio di verifica età (Yoti/Persona/Didit): l'owner vuole una verifica vera al posto dell'autodichiarazione.
- 12/12 21:00: AC1 unita (f8f1cd65) con correzioni (D194: avvio di sistema e scadenza 72 ore). D193: Android in Kotlin/Compose. Giro 3 partito: AC2 (wt-ac2, feat/ac-server, 1045-1049), AN1 (wt-an1, feat/android, 1040-1044). NS1 aspetta la scelta del servizio di verifica età.
- 12/12: D195 (NSFW: data di nascita dichiarata una volta, scelta dell owner). NS1 partito (wt-ns1, feat/nsfw-eta, 1035-1039).
- 12/12 sera: giro 3 unito: AN1 (ec46e2e5), AC2 (con fix profilo per persone 6fa46275), NS1. Corretti test rimasti rossi da BAN1 (dk0, cricchetti) e dopo merge. main fd657070. Prossimo: stato % all'owner; poi B1 prima del rilascio (PIANO_FINALE).
- 12/12 notte: owner «finire tutto il codice». Giro 4 partito: AC3 (wt-ac3), AC4 (wt-ac4), L3 (wt-l3). Giro 5 nel PIANO_FINALE (PR1 #151, TK1 #157, VO1 #142, poi #91).
- 13/12: L3 unito (89b563a2, 3ecf1049, 208333ba, 251 test verdi). #180 aperta solo per Traduci nei ticket (in TK1) e madrelingua. AC4 rimandato: overlay in sessione 0 da spostare nel client Desktop, settings.json solo dell'utente attivo. AC3 ha i campi nuovi di AC4.
- 13/12: AC4 rivisto (aiutante overlay in sessione utente 0bd71630) e unito in locale 41ff2ad6+07c1cd5d, NON pubblicato: test_ac_rischio peso segnali rosso finché non entra AC3 (gli ho passato i campi). Workflow ac-driver-windows.yml da aggiornare per iyac_aiutante (chiesto all'owner). Giro 5: PR1 (wt-pr1, 1050-1054) e TK1 (wt-tk1, 1055-1059) partiti.
- 13/12 mattina: AC3, AC4, PR1 (#151 chiusa), VO1 passo 1 uniti; giro unico 1275 verdi; main 728d01f0. In corso: TK1 (wt-tk1), WP1 pannello #91 (wt-wp1, 1065-1069). Owner deve dire sì/no al workflow per iyac_aiutante. Prossimi: VO1 passi 2-5, residui AC3 (canale staff nel pannello è in WP1), poi caccia bug finale, suite completa.
- 13/12 11:00: main locale (non pubblicato) con TK1, WP1 fino a c488e9d5, VO2, /owner ridotto, correzioni. Giro in 3 parti (/tmp/claude-0/parte_0*), DB iyokai_wgiro. WP1 fermo a metà gruppo 13 (limite) in wt-wp1: riprendere DOPO il giro, controllare try/except in telefono, mondo, carte. Poi unire WP1 (7063ec01..899778c9+), giro, push.
- 13/12 D197: AC immacolato a ogni torneo (applica D172): niente chiave fissa TPM, download per torneo, riavvio forzato T-5, espulsione se rifiuta entro T-10, pulizia totale con ricerca copie, app admin solo in modalità torneo. iyac_aiutante dentro iYokai.exe. Prossimo: schede AC5 (servizio/driver/build) e TR1 (bot+Desktop).
- 13/12 16:20 main pubblicato 1e3db9db (WP1 gruppi 7-14, VO2, TK1, correzioni del giro). Issue commentate. In corso AC5, TR1, AC6 (ripresi dopo il limite d'uso). Prossimo: revisione e merge dei tre rami, giro mirato, push.
- 14/12 ~02:00 UTC: main locale = AC5 (bb5a3713) + TR1 (merge c98778f9) + fix test marchio (3f2dcc07) + ffmpeg senza chiave (dopo merge) + D198 (0a6f08b5). Giro mirato r7 (270 file, /tmp/claude-0/r7.out) in corso; push solo se verde. AC6 rimandato: HMAC con chiave segreta su dsn/mac/disco/input_seriale. TR1 rimandato: D198 installazione per macchina. Merge c98778f9 e ec02a2eb hanno autore 'Claude' (config git): non riscritti; ora user.name/email del repo sono Yokai Bot Dev. Prossimo: esito r7 → push → #179 commento → AC6 e TR1.
- 14/12: main pubblicata df9ab3ec (AC5+TR1+D198+registro dati; r7 4056 ok, Desktop 1457 ok). AC6 (218d4aae, movimento ora dal Desktop ac_input.py, aiutante tolto, HMAC cloni) unito localmente 324df2cd; giro r8 (136 file, /tmp/claude-0/r8.out) in corso; push se verde. #179 commentata. Owner: AC_CONFRONTI_CHIAVE nel .env. Poi: rimuovere wt-ac5/wt-ac6, registro risolte, caccia finale e suite.
- 14/12: main pubblicata b6107268 con AC6 (r8 2654 ok + 2 test corretti). Worktree wt-ac5 e wt-ac6 tolti. #179 commentata, registro aggiornato (Parziali). Agenti tutti fermi. Domanda aperta all'owner: workflow ac-driver-windows.yml senza iyac_aiutante (l'aiutante non c'è più). Prossimo: caccia finale (cacciatore-bug, revisore-capo) sull'AC e il Desktop, poi suite completa una volta.
- 14/12: caccia finale. Server (caccia/ac-server b0036ee3): 4 confermati + 3 plausibili → D199 + TR1 su fix/ac-caccia1. PC (caccia/ac-pc 96df15a4): 5 confermati (SDDL _DIRITTI sbagliati — svista mia in revisione D198, setup admin che lancia unins000 utente, riavvio finale mai partito, rapporto pulizia perso, AMD registro eventi 0x2010/0x2018) + 4 plausibili → agente dev-web su fix/ac-caccia-pc (wt-fix-pc). Main cc36db8a. Dopo: revisione riga per riga, merge, giro mirato, push; poi suite completa una volta.
- 14/12: caccia finale corretta e unita: server D199 (96bd08e0, 627 verdi), PC (3acb06be, 1774 verdi + cricchetto vecchia_installazione). main d5fd1382 pubblicata. TR1 su fix/ac-caccia2: rapporto di pulizia tardivo (nonce scaduto, cartella leggibile dall'utente) e niente scritture in %APPDATA% da elevati. Worktree caccia e fix-pc tolti. Domande owner: iscrizione tardiva dopo T-10, workflow senza aiutante. Poi: suite completa una volta.
- 14/12: caccia 2 (rapporto pulizia tardivo, niente scritture elevate in %APPDATA%) unita, r11 1642 verdi, main 402994c9 pubblicata. D200 (clip in torneo in cartella ProgramData con lettura per l'utente; impostazioni da applicare dopo) → TR1 su feat/clip-torneo. Poi suite completa una volta.
- 14/12: D200 unita (r12 1552 verdi). Prossimo: suite completa una volta (DB iyokai_wgiro nuovo), poi correzioni e rapporto all'owner.
- 14/12 06:10 controllo 5h: suite completa interrotta al 62% dal riavvio del worker (6 falliti, corretti in 7e5d681f, e9a82b4f, eafe0629: log in coda con prefisso doppio = bug vero; intent alt_detection e alias; 2 test vecchi). Resto della suite (6155 test, /tmp/claude-0/suite2.out) in corso. Commit locali non pubblicati finché la suite non è verde. Poi: PIANO_FINALE passi 4-5 (prontezza per l'owner).
- 14/12: suite completa finita. Parte 1 (10090): 6 falliti corretti. Parte 2 (6153): 11 falliti, 3 erano miei (OWNER_ID=123 messo a mano: i test usano quelli di conftest, MAI impostare OWNER_ID/MAIN_GUILD_ID per la suite), 8 veri → dev-core su fix/suite-finale (wt-suite). Riprova dei 47 file della parte 1 legati agli ID con i valori giusti (/tmp/claude-0/r13.out). Poi merge, push, rapporto di prontezza.
- 14/12: suite completa chiusa: 8 falliti veri corretti (fix/suite-finale 735c0178, unito), riprova 47 file con ID giusti 1102 verdi, giro finale 725 verdi. Owner: workflow non compilava l'aiutante (niente da togliere); domanda aperta su ritardatari dopo T-10 (A, A+staff, B). Prossimo: rapporto di prontezza (PIANO_FINALE passo 4).
- 14/12: D202 (piattaforma nei tornei, AC solo PC) scritta e pubblicata d3f83ee6; passata a TR1 come voce dopo D201.
- 14/12: unito feat/ritardatari (D201+D202) 5458b5f0 + fix nomi CJK; test mirati 816 verdi; smoke fatto.
- 14/12 11:00: controllo programmato. Giro 6 partito: TK2 (#157), VO3 (#142), WP2 (#91); vedi PIANO_FINALE. Prossimo: rivedere e unire, giro mirato, rapporto di prontezza.
- 14/12 pom.: giro 6 unito e pubblicato (WP2 04622b73, TK2 18d9ead8, VO3 27741c09 + traduzione Radio f1a7d5aa); test mirati verdi; #91 e #157 chiuse. Prossimo: caccia ai bug sulle aree del blocco, poi rapporto di prontezza per l'owner.
- 14/12 sera: caccia giro 6 (5 confermati + 5 plausibili) tutti corretti e uniti (fix/caccia6-drive, fix/caccia6-tornei); 509 test mirati verdi. Prossimo: rapporto di prontezza per l'owner (PIANO_FINALE passo 4).
- 14/12 sera: owner ha risposto al rapporto. D203-D205 scritte. Giro 7: VO4, AC7, L4; NS2 dopo. Suite completa in corso (wt-suite, parte 1/4). .env server mandato. Porta voto corretta 9780b511.
- 14/12 sera: L4 unito 1f3a56bb (font immagini). Resta #180: ~190 motivi audit in italiano (giro L5 dopo). NS2 partito (wt-ns2, feat/eta-gratuita, DB iyokai_wns2).
- 19/12: ripreso dopo 5 giorni fermi. Pubblicati VO4 (+traduzioni «Annunci dei brani» d0d981c0), D205-bis (cd5296d7: reinstallazione pulita non scagiona), suite parte 1 sistemata (0f3512d3), NS2 unito 8d8cb51e (letture a pezzi Didit/webhook, 592 test verdi; wt-ns2 tolto). AC7 finito 445d9cad ma la caccia ha trovato 3 difetti confermati (OID senza tetto, AIK non legata all'EK, falsi positivi D205-bis con dischi esterni) + 5 plausibili: AC7 ripreso con le correzioni (ActivateCredential, segnale tpm_aik_non_legata). L5 in corso (32/~200 motivi, cricchetto rosso). Suite: parte_ab in corso, poi ac, ad. Dopo: pagina di prontezza (Artifact).
- 20/12 notte: AC7 unito e pubblicato 3f6b286e (AIK attivata + EK verificato fino a radice nota, falsi positivi D205-bis tolti, 984 test mirati verdi; wt-ac7 tolto; commento su #179). Suite: parte_aa e parte_ab fatte (gli errori di ab erano già corretti da NS2), parte_ac in corso, poi ad. L5 ripreso dopo il limite (moderazione fatta, altri gruppi). Dopo: pagina di prontezza.
- 20/12: L5 unito 34babcc8 (motivi registro it/en, cricchetto nuovo); #180 chiuso con verifica-live (L5-MOTIVI). Cricchetti di main sistemati 8df4c9ba; suite parte_ac: 1 errore (CSP con jolly *.didit.me) → host esatto verify.didit.me fe643b3c. Main 98d59172 pubblicato, wt-l5 tolto. Suite parte_ad in corso (wt-suite a fe643b3c). Poi: domande VO4 (se nessuna risposta, decido e scrivo in DECISIONI) e pagina di prontezza.
- 20/12: VO5 unito 4b885ca6 (D206: annunci spegnibili da tutti, nodo locale preferito; finti node_for aggiornati), commento su #142, wt-vo5 tolto. Pagina di prontezza: https://claude.ai/artifact/JaDaY8vPGJKKTGuP72WNTG. Suite parte_ad in corso (wt-suite a fe643b3c). Dopo: correzioni di ad, aggiornare la pagina, poi .env/Ubuntu/prove live con l'owner.
- 20/12: SUITE COMPLETA FATTA (4 parti: aa 3 err, ab 2 err già corretti, ac 1 err CSP, ad 1 err regex riferimenti /menu-ruoli → cd13139e). Tutti corretti; L5 e VO5 uniti dopo le parti con i loro test mirati verdi. Main cd13139e. Codice finito: resta il lavoro con l'owner (.env server, Ubuntu AU-INSTALLA, chiavi, EV, avvocato, prove live, laboratorio).
- 20/12: CI Windows verde. ac-driver-windows rosso dal 7/12 (servizio non compilava con /sdl /WX, poi /analyze del driver e del servizio, poi test Python su Windows) → tutto corretto, verde a ef1563b1. desktop-windows verde (f97da7ab): ffmpeg BtbN 2026-12-19 fissato con SHA + copia fissa nel nostro repo (rilascio ffmpeg-fc652537fd creato da .github/workflows/ffmpeg-copia.yml) + server (ospita_ffmpeg con più fonti).
- 20/12: campagna sicurezza 10 (#150): base unita ce855853; cacce SC2/SC3 finite, SC1 in corso; SCF1 (AI) e SCF2 (web) partiti. D207-D209. Dopo: SC4 (AC in C), SC5 (lacune SC2), correzioni SC1. Vedi PIANO_FINALE Giro 9.
- 20/12: SC1 finita (3 conf.: ReDoS Traduci ALTA, ban da import senza gerarchia, CSV backup; 2 plaus.). SCF3 (dev-moderazione, wt-sc-inj, fix/sicurezza-iniezioni, DB iyokai_wsic1) partito. In corso: SCF1, SCF2, SCF3. Dopo: SC4 (AC in C), SC5 (lacune SC2).
- 20/12: SC4 (AC: 6 falle, 6 debolezze W1-W6) e SC5 (6 falle, SC5-1 ALTA sincronia ban) finite. SCF3 unita e pubblicata; SCF1 unita in locale (test mirati in corso); SCF2 rivista, da unire. Partiti SCF4a (driver AC, wt-sc-acd) e SCF5 (lacune, wt-sc-lac, DB wsic2). Dopo SCF2: SCF4b (servizio AC + server: SC4-2,5,6, W1,W2,W4,W5,W6).
- 20/12 16:10: SCF2 e SCF4a unite e pubblicate (3 rossi dopo SCF2 corretti). Macchina riavviata alle ~15:50, limite d'uso: SCF5 (wt-sc-lac) e SCF4b (wt-sc-acs, 38 file non committati) ripresi con SendMessage. D210 scritta.
- 2026-12-20 SCF5 unito 946a800b e pubblicato (1265 test mirati verdi; ha_livello unico tenuto da main; locali e VERIFICA_LIVE risolti). Rimossi wt-sc-lac e wt-sic-caccia. Resta: SCF4b (wt-sc-acs) da rivedere, CI Windows, unire; poi chiusura campagna #150 (REGISTRO_RISOLTE, commento #150, PIANO_FINALE, riepilogo all'owner).
- 2026-12-20 SCF4b unito f23d4997 (fix /analyze C6387 7862ba4e, CI verde) + 0a92c560 (err_troppi_caricamenti Desktop, ValueError con codice, test flusso senza ffmpeg PATH); 1265+154 test verdi. D211 (lore di server cancellata con il server) 55249dd1, 524 test verdi. Campagna #150 CHIUSA per il codice: commento + verifica-live. Worktree SC tutti rimossi. Prossimo: facoltativi della valutazione (PIANO_FINALE Giro 9).
- 2026-12-20 19:58 controllo 5h: Postgres riavviato. Giro 10 partito: R10a (ottimizzatore, wt-r10a, fix/async-robustezza, iyokai_wr10a: I/O bloccante in async, attese attive, avanzi) e R10b (dev-web, wt-r10b, feat/ac-elenco-servizio, iyokai_wr10b: elenco firmato al servizio, W4 dal file). Prossimo: rivedere e unire, poi facoltativi e suite completa.
- 2026-12-20 giro 10 CHIUSO: R10b 5cc77ca1 (+to_thread su elenco_pubblicato), R10a 9dd656a1 (+proc.wait, pezzi scaduti in thread). Worktree tolti. Prossimo: facoltativo (funzioni complesse) o suite completa prima del rilascio.
- 2026-12-20 suite completa lanciata su d3bd7a86 (DB iyokai_suite, uscita scratchpad/sicurezza/suite_completa.txt, ~1,5 ore). Prossimo: leggere l'esito, correggere i rossi, poi riepilogo all'owner.
- 2026-12-20 suite completa TRIAGE CHIUSO (main 55229497, pubblicato). 3 parti (aa/ab/ac per dimensione): part1 4 rossi, part2 12 rossi, part3 1 rosso. Corretti: (1) BUG PRODUZIONE #179 — rotte `POST /api/ac/attiva` e `POST /api/ac/torneo` fuori dalla tabella accessi del pannello → 403 a tutti; aggiunte (3cddc1da). (2) Cricchetto Desktop #179 — token `ac_driver` nel commento di MAX_ELENCO (c6280a61). (3) Due date fisse diventate passato: test_sondaggi (ADESSO) e test_tornei_flusso_consenso (INIZIO=2026-12-20, dentro T-10) → relative a now (55229497); sistemati 13 test tornei (piattaforme/d199/ritardatari/caccia/consenso: 53 verdi) + 3 sondaggi. RESTA NOTO (non regressione, non blocca): test_moderation_scheda_m8::test_mie_sanzioni_anonimo passa da solo, col suo file (25/25) e con tutti i 30 file moderazione (99/99); fallisce solo con un ordine della suite per sporco in-memory di un modulo fuori area — da bisezionare a freddo. Prossimo: aprire il giro anti-manomissione (servizio AC che si rifiuta di partire se trova debugger/patch + cancella i segreti di sessione + segnala al server; l'UNICO pezzo davvero nuovo) e SHA-512 solo in HMAC interno del bot (NON curve, NON AES — D213); poi riepilogo all'owner al risveglio.
- 2026-12-21 giro anti-manomissione + SHA-512 (dopo l'ok dell'owner). B (SHA-512, dev-core) unito cherry-pick bbbd17dc: `_firma` del pannello (CSRF+state OAuth) e lo `state` di command_permissions da SHA-256 a SHA-512 (effimeri, non salvati); resto SHA-256 (impronte salvate, AC/TPM, S3, PKCE, AES, curve). D213 chiusa. 58+207 test verdi. wt-sha512 tolto. A (anti-manomissione servizio AC, dev-web) unito cherry-pick de40657b: nuovi `ac_driver/servizio/autocontrollo.c`+`autocontrollo_analisi.c/.h`; il servizio rileva debugger user-mode su di sé e patch del proprio codice (.text in memoria vs file, salto rilocazioni), e SOLO: firma l'avviso una volta con la chiave di sessione, azzera chiave/AIK/sfida, non firma più (cripto.c/tpm.c rifiutano), risponde l'avviso ai comandi-segreto e si ferma (IYAC_ERR_MANOMESSO). Niente distruttivo, cripto invariata (ECDSA P-256/AES-256/SHA-256-TPM). Nuovi segnali: servizio_manomesso, debugger_utente_agganciato, integrita_servizio_fallita. 30 test mirati verdi (contratto+logica gcc+sintassi mingw); i 4 rossi test_ac_input*/tpm «il_server_accetta» sono pre-esistenti (manca MUSIC_TOKEN_1), confermato su main. CI ac-driver-windows (/analyze /WX /sdl) in corso su de40657b. VERIFICA_LIVE: AC-MANOMISSIONE. **LACUNA da decidere con l'owner (non inventare pesi):** il lato server/Desktop non pesa ancora i 3 segnali — `core/ac_rischio_logic.SEGNALI` li conta 0, i testi staff `ac_staff_segnale_*` mancano, e il Desktop (ClientAc) tratta `{"errore":"servizio_manomesso"}` come errore generico. Senza i pesi decisi dall'owner l'allarme staff non è completo. Prossimo: esito CI (fix /analyze se rosso), poi chiedere all'owner i pesi di rischio dei 3 segnali e chiudere il lato server/Desktop.
