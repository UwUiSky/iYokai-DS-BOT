# SPEC.md — Specifica canonica iYokai + audit dello stato reale

**Questo file è la FONTE DI VERITÀ del progetto.**

Trascritto dallo schema ultra-dettagliato originale della conversazione
di progettazione, foglia per foglia, con a fianco lo stato verificato
contro il codice reale (non contro una roadmap riassunta).

## Perché questo file esiste

Le prime fasi di sviluppo sono state guidate da una roadmap
*riassunta* che io (Claude) avevo derivato dallo schema originale.
Quella compressione ha fatto sparire intere sezioni senza segnalarle
come rimandate, e ogni successivo "controllo" l'ho fatto ricostruendo
a memoria invece di rileggere lo schema — ripetendo lo stesso errore
tre volte di fila. Da qui in avanti: **ogni sessione parte da questo
file, non da un riassunto.**

## Legenda e stato

<!-- LEGENDA-STATO: generata da grep, non modificare a mano i numeri -->

Aggiornato il **04/10/2026**, dopo la fase R1-bis e la riorganizzazione
dei documenti. Il **05/10/2026** §25 è passato da 9 a 93 voci: sono le
funzioni AI discusse con l'owner e con le altre AI che non erano mai
entrate in una lista (`revisione/01-analisi/FUNZIONI_AI.md`). Lo stesso
giorno l'owner ha chiesto altre 16 voci (5.11, 5.12, 14.19, 17.11,
25.94–25.105).

| Simbolo | Significato |
|---|---|
| `[x]` | Fatto, coperto dai test e non rotto da nessun problema aperto |
| `[~]` | Esiste ma è incompleto o rotto. Accanto c'è il codice del problema (BUG-, SEC-, LC-, LIM-, REVIEW §) |
| `[ ]` | Non fatto. Accanto c'è il codice della funzione (NF-) e la fase |
| `[✗]` | Scartato dall'owner o impossibile, con il motivo e l'alternativa |

- **"→ Stato 04/10:"** sotto una voce spiega perché ha quel simbolo.
- **"(da verificare live)"** = i test passano, ma solo una prova su
  Discord vero può dare la certezza.
- I codici si trovano in `revisione/01-analisi/REVIEW.md`,
  `revisione/01-analisi/LIMITI.md` e
  `revisione/02-piano/NUOVE_FUNZIONI.md`.
- Cosa fare e in che ordine: le **issue di GitHub**, una milestone per
  fase (F1, F2, …).
- **Nessuna voce è stata tolta.** Dove Discord rende impossibile una
  funzione così com'era pensata, c'è scritta l'alternativa pianificata.
- Nessun `[x]` è ancora stato provato su Discord vero: il bot è in zero
  server.

### Conteggio per sezione

Numeri calcolati contando i simboli nel file (non a occhio).

| Sezione | `[x]` | `[~]` | `[ ]` | `[✗]` |
|---|---|---|---|---|
| §1 CORE SYSTEM | 14 | 5 | 0 | 1 |
| §2 SETUP & DASHBOARD | 6 | 1 | 1 | 0 |
| §3 PREMIUM SYSTEM | 10 | 2 | 0 | 0 |
| §4 VERIFY + FINGERPRINT + ANTI-ALT | 14 | 5 | 1 | 0 |
| §5 MODERATION | 3 | 12 | 0 | 0 |
| §6 AUTOMOD | 7 | 10 | 0 | 0 |
| §7 SECURITY SUITE | 6 | 27 | 1 | 0 |
| §8 LOGGING | 14 | 6 | 0 | 0 |
| §9 MUSIC | 7 | 7 | 0 | 3 |
| §10 ALERTS & SOCIAL | 0 | 7 | 3 | 0 |
| §11 BACKUP SYSTEM | 2 | 14 | 1 | 0 |
| §12 TEMPORARY VOICE CHANNELS | 5 | 3 | 0 | 0 |
| §13 TICKET SYSTEM | 18 | 2 | 0 | 0 |
| §14 UTILITY & SERVER MANAGEMENT | 7 | 12 | 2 | 0 |
| §15 LEVELS / ECONOMY / GILDE / CLASSIFICHE | 15 | 20 | 0 | 0 |
| §16 FUN & IMMAGINI | 12 | 3 | 2 | 0 |
| §17 OWNER / GLOBAL ADMIN | 9 | 2 | 0 | 0 |
| §18 ROUTER DEI CANALI E LOG SU FORUM | 4 | 2 | 1 | 0 |
| §19 DATI, PRIVACY E GDPR | 6 | 0 | 3 | 0 |
| §20 NUOVA STRUTTURA DEI COMANDI | 8 | 0 | 0 | 0 |
| §21 LINGUE E RICERCA DEI COMANDI | 4 | 1 | 1 | 0 |
| §22 FUNZIONI NUOVE, PRIMO GRUPPO | 15 | 0 | 2 | 0 |
| §23 FUNZIONI NUOVE, SECONDO GRUPPO | 12 | 2 | 3 | 0 |
| §24 PANNELLO WEB: CONFIGURAZIONE DEI SERVER | 0 | 5 | 2 | 0 |
| §25 MOTORE AI | 46 | 14 | 45 | 0 |
| B iYOKAI APPLICATION (user-installable) | 1 | 2 | 7 | 0 |
| C WEB PANEL (iYokai Panel) | 0 | 0 | 5 | 0 |
| D iYOKAI DESKTOP | 0 | 0 | 11 | 2 |
| E APPLICAZIONI DEL PROGETTO | 0 | 6 | 2 | 0 |
| **Totale** | **245** | **170** | **93** | **6** |

Totale voci: **514**.

---

# A. iYOKAI BOT (guild-installed)

## §1 CORE SYSTEM

- `[x]` 1.1 Multi-Tenant Engine — isolamento config per Guild ID
- `[x]` 1.1 Attivazione/disattivazione feature per server (check runtime)
  → **Stato r10:** la gara nella cache è chiusa (M 14.9, blocco per server).
- `[✗]` 1.1 "Scaricamento moduli non utilizzati dalla memoria" — non
  fattibile: `load_extension` è per-processo, non per-guild. Sostituito
  dal check runtime. Vedi § Decisioni in PROGRESS.md
  → **Stato 04/10:** impossibile per come funziona discord.py; l'alternativa (controllo a runtime) è già fatta.
- `[x]` 1.2 Cog Manager — load / unload / reload
- `[x]` 1.2 Controllo stato attivazione modulo per server
- `[x]` 1.2 Evento `modules_updated` — `SetupView.save()` ora emette
  `interaction.client.dispatch("modules_updated", guild_id,
  module_name, active, changed_by)` per ogni modulo il cui stato è
  DAVVERO cambiato (stesso criterio già usato per lo storico Config
  Diff & Rollback) — infrastruttura pronta, nessun consumatore
  ancora (stesso schema di invite_tracker prima di Spam Trap): un
  futuro listener si registra con `@commands.Cog.listener()` su
  `on_modules_updated`
  → **Stato r10:** lo emettono anche wizard, import, reset, rollback e pannello (`tests/test_modules_updated.py`).
- `[x]` **1.3 Memory Guard**
  → **Stato 04/10:** vedi la voce sui VoiceClient.
  - `[x]` Monitoraggio RAM ogni 60 secondi (psutil) — `core/base/memory_guard.py`, letto per davvero con `psutil.Process().memory_info().rss`, verificato con un test che legge la RAM vera del processo di test (nessun mock)
  - `[x]` Garbage collection forzata su soglia — evoluta a **quattro
    livelli** (NORMAL/WARNING/CRITICAL/EMERGENCY, BACKLOG.md §4):
    GC da WARNING in su, DM solo da CRITICAL (col cooldown di 30 min
    di prima), EMERGENCY bypassa sempre il cooldown
  - `[x]` Limitazione dimensione cache — `core/base/bounded_cache.py`
    (LRU vera, §1.5), collegata come consumatore reale a
    `core/utilita/invite_tracker.py`, che prima cresceva senza limiti con il
    numero di server
  - `[x]` Distruzione VoiceClient inutilizzati (canale rimasto senza
    membri umani)
    → **Stato r10:** la radio 24/7 è esentata (`tests/test_memory_guard.py`).
  - `[x]` Alert DM al proprietario al superamento soglia (con
    cooldown di 30 minuti tra un alert e l'altro, per non spammare
    l'owner ad ogni tick se la RAM resta alta)
- `[x]` 1.4 Database Layer — pool asyncpg, localhost, query asincrone
- `[x]` 1.5 Cache Layer (LRU con dimensione massima) —
  `core/base/bounded_cache.py`, politica LRU vera verificata esplicitamente
  (un GET conta come uso recente quanto un SET)
- `[x]` 1.6 Error Handler Globale — `on_error` in `main.py` ora copre
  anche le eccezioni non catturate nei listener di eventi (non solo
  gli slash command), con alert DM all'owner e cooldown per
  event_method
  → **Stato 11/10:** corretto (M 14.2, 14.3): permessi e controlli falliti → messaggio effimero chiaro e log INFO; errore dopo un `defer()` pubblico → segnaposto cancellato e followup effimero. (da verificare live)
- `[x]` 1.7 Logger Strutturato — JSON con rotazione
  (`core/log/json_log_formatter.py` + `RotatingFileHandler`, 10MB×5),
  nessuna nuova dipendenza. Convive con l'output testuale su stdout,
  non lo sostituisce
- `[x]` 1.8 Auto-Setup Engine
  - `[x]` Trigger `on_guild_join` + creazione record DB
  - `[x]` **Invio del messaggio di benvenuto all'ingresso** con
    fallback a catena (system_channel → primo canale scrivibile → DM
    owner). Bug reale trovato scrivendo il test: se l'invio sul
    system_channel falliva, la ricerca del canale alternativo poteva
    ritrovare lo stesso identico canale (quasi sempre incluso anche
    in `guild.text_channels`) e ritentarlo invece di passarne uno
    diverso — corretto escludendolo esplicitamente dalla ricerca
- `[x]` 1.9 Sharding (AutoShardedBot)
  → **Stato 04/10:** vale per il bot principale; i 5 bot musicali non hanno shard (LIM-33).

## §2 SETUP & DASHBOARD

- `[x]` 2.1 Pannello interattivo — select menu moduli per categoria (10 categorie, `/setup categoria:`), conferma, annulla (da verificare live)
  → **Stato 04/10:** BUG-2 corretto (`c9534fb`).
- `[x]` 2.1 Bottone "Reset configurazione" — `/config reset`, conferma
  a due passaggi (stesso schema di `/config rollback`), disattiva
  tutti i moduli e azzera tutte le settings, annullabile con
  `/config rollback` come qualunque altra voce di storico
  → **Stato 04/10:** reset ed esportazione toccano solo `guild_config`, non le tabelle dei singoli moduli (REVIEW §12). (da verificare live)
- `[x]` 2.2 Wizard di configurazione guidata passo-passo —
  `/admin-bot setup wizard` (r10): passo dei ruoli del bot (`imposta_ruolo`) e un passo per ogni categoria di moduli, con Indietro/Avanti/Salva;
  nel passo dei log offre di creare i canali (M 10.14, #148)
- `[x]` 2.3 Lingua per server — comando (`/config language show|set`)
  e colonna `language` ora collegati, con un piccolo registro di
  traduzioni (`core/base/i18n.py`) per un insieme limitato di stringhe
  generiche condivise. **Non un sistema i18n applicato a tutto il
  bot**: la stragrande maggioranza dei messaggi resta in italiano nei
  singoli cog — tradurre l'intero bot è un lavoro enormemente più
  grande di questa singola voce, onestamente non dichiarato completo
  → **Stato r10:** la leggono le risposte (§21.2); il resto dei testi è §21.1.
- `[x]` 2.4 Prefisso personalizzato — scartato: slash-command-only per
  non richiedere il Message Content Intent. **La colonna `prefix` in
  `guild_config` è morta e va rimossa o documentata come deprecata**
  → **Stato 04/10:** il motivo dello scarto non vale più: l'intent `message_content` è acceso. Alternativa pianificata: prefisso scelto dal server **solo per i comandi personalizzati** (§22, NF-09). I comandi del bot restano slash.
  → **Stato 28/10 (r12):** fatta: prefisso scelto dal server solo per i comandi personalizzati (`/utility moduli comandi prefisso`, colonna `guild_config.prefix`, `cogs/utility/custom_commands.py`, `tests/test_custom_commands.py`). I comandi del bot restano slash.
- `[x]` 2.5 Esporta configurazione — `/config export`, file `.json`
  con moduli/settings/lingua
  → **Stato 04/10:** esporta solo `guild_config` (REVIEW §12).
- `[x]` 2.6 Importa configurazione — `/config import`, sovrascrive IN
  BLOCCO (non un merge), validazione del formato prima di applicare
  → **Stato 04/10:** validazione completa dal 04/10 (`80322ff`, `965ab35`).
- `[x]` 2.7 Log delle modifiche di setup (audit trail: chi ha
  attivato/disattivato cosa e quando) — esteso oltre la richiesta
  originale con il **rollback**: `/config history` + `/config
  rollback <id>` con conferma a due passaggi (BACKLOG.md §11)
  → **Stato 04/10:** BUG-6 e BUG-32 corretti (`071504a`, `c2a9582`). (da verificare live)

## §3 PREMIUM SYSTEM

- `[x]` 3.1 Registry moduli + flag premium per modulo, tutto OFF di default
- `[x]` 3.2 Whitelist manuale per Server ID (add / remove)
- `[x]` 3.2 Punto unico di invalidazione del verdetto premium in memoria (#145) —
  `core/abbonamenti/premium_cache.py`: whitelist, cassa, abbonamenti e flag del modulo lo
  chiamano; i log avanzati si registrano e dimenticano il verdetto subito (non
  dopo i 60 s). Il boost del server principale resta sul TTL.
- `[x]` 3.2 Comando per **elencare** i server in whitelist —
  `/owner whitelist-list`
- `[x]` 3.2 Attiva/disattiva natura premium di un singolo modulo
- `[x]` 3.2 Visualizza stato premium di **tutti** i server —
  `/owner premium-status-all`, un meccanismo di sblocco (whitelist/
  nitro boost/premium via cassa/abbonamenti per modulo) per riga, non
  solo un True/False complessivo
- `[x]` 3.3 Controllo runtime (`requires_module`)
  → **Stato r10:** i 6 moduli premium controllano il premium, comandi e ascoltatori (`tests/test_security_premium_f1.py`, `test_advanced_logs_premium.py`).
- `[x]` 3.1 Metodo sblocco: **Boost Nitro** sul server principale
  (`Member.premium_since`) — richiesto esplicitamente dall'utente
  ("per ora attivi solo... nitro boost..."). `core.premium.
  _guild_owner_boosts_main_guild`: l'OWNER del server richiedente
  deve avere un boost attivo su `config.MAIN_GUILD_ID` — sblocca
  TUTTI i moduli premium per quel server (come whitelist), non uno
  specifico. Assunzione presa per inferenza (nessun dettaglio più
  fine specificato): controlla l'owner del server, non un admin
  qualsiasi — da correggere se non è quello che si intendeva
- `[x]` 3.1 Metodo sblocco: 1.000.000 coin per modulo — `/admin-bot premium sblocca` (r10, `core/abbonamenti/premium_modulo_service.py`, 30 giorni dalla cassa del server, conferma a due passaggi); era **rimandato**
  su richiesta esplicita dell'utente ("per ora attivi solo... nitro
  boost, pagamento mensile|annuale"), non scartato: resta un metodo
  di sblocco previsto, solo non prioritario ora
  → **Stato r10:** fatto con le monete della cassa; il pagamento vero è NF-22.
- `[x]` 3.1 Metodo sblocco: pagamento **mensile o annuale** per
  modulo — l'utente ha aggiunto "mensile" a quanto originariamente
  previsto ("annuale" da solo). Nessun gateway di pagamento reale
  integrato (Discord non ne fornisce uno nativo utilizzabile da un
  bot normale, e questo progetto non processa mai pagamenti — stesso
  principio già in `core/abbonamenti/premium_purchase_service.py` per il premium
  via cassa): il pagamento avviene FUORI dal bot, l'OWNER concede
  l'abbonamento a mano con `/owner premium-grant <server> <modulo>
  <mensile|annuale>` dopo averlo incassato — `/owner premium-revoke`
  e `/owner premium-subscriptions` completano il ciclo.
  `core.repositories.module_subscription_repo`, una riga per
  (server, modulo): a differenza di nitro boost/whitelist (sbloccano
  TUTTO), questo resta scoped al singolo modulo per design, come
  esplicitamente previsto dallo schema originale ("per modulo")
  → **Stato 04/10:** resta la concessione a mano; il pagamento vero è NF-22.
- `[x]` **Override temporaneo di fase ALPHA** — **voce nuova**, non
  nello schema originale, aggiunta su richiesta esplicita
  dell'utente: "mi raccomando per ora (dato che è in alpha, tutte le
  feature premium sono sbloccate per tutti)". `config.
  PREMIUM_ALPHA_UNLOCK_ALL` (default **true**): quando attivo,
  `guild_has_premium_access` sblocca SEMPRE tutto per tutti, a
  prescindere da whitelist/boost/abbonamento — controllato PRIMA di
  ogni altra condizione. Va impostato a `false` in `.env` quando
  l'alpha finisce, per far valere davvero i metodi di sblocco sopra
  → **Stato 04/10:** in produzione il default è spento (`576f155`, `2596734`).
- `[x]` 3.3 Ricarica delle flag premium dal DB all'avvio — **debito
  reale trovato in questa sessione**: `premium_module_flags` esiste
  già (`_apply_premium_toggle` in `cogs/utility/owner_premium.py`
  la scrive), ma nessun consumatore la rileggeva mai all'avvio, quindi
  lo stato premium impostato con `/owner premium-toggle` si perdeva
  ad ogni riavvio del bot anche restando persistito in tabella.
  Corretto con `core.premium.reload_premium_flags_from_database()`,
  chiamata da `main.py.setup_hook` **subito dopo** `load_all_cogs()`
  (non durante `Database.run_migrations`: a quel punto i moduli non
  sono ancora registrati e `registry.set_module_premium` solleverebbe
  `ValueError` "non registrato"). Righe di moduli non (più) registrati
  o diventati sempre-gratuiti vengono ignorate in silenzio, mai un
  crash all'avvio

## §4 VERIFY + FINGERPRINT + ANTI-ALT — Verify Base presente, il resto dipende dal Web Panel (fase F10)

- `[x]` 4.1 Verify Base
  → **Stato 04/10:** vedi le voci sotto.
  - `[x]` Button verify — `VerifyPanelView`, persistente (stesso
    pattern di ticket/vocali temporanei)
    → **Stato 11/10:** `defer` o modulo come prima risposta (LIM-9) — fatto.
    Aggiunti (#118): `/admin-sicurezza verify opzioni` (ruolo «non verificato» all'ingresso, fino a 3 ruoli extra), `manuale`, `tentativi`, `statistiche` (VER-014, 015, 016, 030, 031).
    → **Stato 27/10 (r10, #118):** `/admin-sicurezza verify invia` (VER-017); `tempi azione_eta` (VER-019: account troppo giovane resta in attesa e riceve un DM al via libera, scadenza e promemoria partono da allora, oppure viene espulso); `tempi sospendi_ore` (VER-020: modalità cieca, ruolo subito e riga nel log); `statistiche` con ingressi, uscite, captcha inviati e falliti, completate, scaduti (VER-030); `tentativi csv:` (VER-031: CSV di un utente o di tutto il server, una volta all'ora, senza formule).
    → **Stato 14/10 (r6, #118):** `/admin-sicurezza verify tempi` (promemoria in DM con avviso di 15 s nel canale se i DM sono chiusi, tempo massimo con kick o ban, azione su chi non passa, verifica solo per account sospetti: VER-008, 009, 011, 012, 013); `/utility verifica` per il membro (VER-010).
  - `[x]` Reaction verify — `on_raw_reaction_add`. **Non supporta il
    captcha**: una reazione non è un'Interaction, non può aprire un
    Modal — combinazione rifiutata esplicitamente a `/verify setup`
    con un messaggio chiaro, non implementata a metà
  - `[x]` Captcha — testuale (domanda di somma generata al click,
    diversa ogni volta), solo in modalità button per il motivo sopra.
    Nessuna immagine: evita Pillow come nuova dipendenza solo per
    questo
    → **Stato 04/10:** debole contro i bot: captcha a immagine in §22 (NF-18).
  - `[x]` Controllo età account
  - `[x]` Controllo mutual servers — confermato il limite già noto:
    il bot vede solo quanti server IN CUI SI TROVA LUI contengono
    anche l'utente, non tutti i server dell'utente in assoluto
  - `[x]` Invite tracker (cache inviti + diff al join) — costruito
    come infrastruttura condivisa in `core/utilita/invite_tracker.py`
    (durante lo sviluppo di Spam Trap §7.3, che ne aveva bisogno per
    primo)
    → **Stato 04/10:** attribuzione sbagliata con ingressi simultanei; scarica gli inviti di tutti i server (LC-6).
    → **Stato 27/10 (r10):** sistemato (#59 riga 3.17: inviti letti solo dove servono, un blocco per server).
- `[x]` 4.2 Verify Avanzato — modalità «Pagina web» di `/admin-sicurezza verify setup` (NF-21, #92)
  → **Stato 16/10 (r8):** fatto. Il bottone dà un link personale firmato (15 minuti) alla pagina
  `/verifica/…` del pannello; lì gli stessi controlli e ruoli del bottone (`core/web/panel_bridge.py`).
  - `[x]` Impronta della rete (IPv4, /64 per IPv6): HMAC con sale segreto e id del server, mai l'IP
  - `[x]` Impronta del browser (User-Agent e lingua), stesso HMAC
  - `[x]` OAuth2 `identify`: non serve, il link è legato al membro dal bot (firma); l'alternativa regolare (D18) è questa
  - `[x]` Paese (D53, r14): dall'IP solo durante la verifica web, con banca dati MMDB locale (`GEOIP_PAESI_MMDB`, `scripts/aggiorna_geoip.py`); si salva solo il codice ISO (tabella `verify_paese`, 0490, 30 giorni, nel registro dei dati). Impostazioni `verify_paesi`, `verify_paesi_soglia`, `verify_paesi_minuti`, `verify_paesi_canale_id`: oltre la soglia la verifica resta in attesa e lo staff approva o rifiuta con due bottoni; mai blocco automatico. Segnale debole: lingua del client Discord
  - `[x]` VPN e proxy (D64, r15vpn): bloccati subito nella verifica web, a strati: ASN di hosting (`GEOIP_ASN_MMDB`), nodi Tor, reti di VPN e data center, intestazioni di proxy, fuso orario del browser (debole), servizio esterno facoltativo (`VPN_PROXYCHECK_KEY`, tetto giornaliero, cache). Avviso agli admin con «Lascia passare» (eccezione per persona); impostazione `verify_blocca_vpn` (base vero). Si salva solo esito, metodo e data (tabella `verify_vpn`, 0507, 30 giorni). Elenchi con `scripts/aggiorna_vpn.py`; fonti e licenze in `docs/verifica_vpn.md`
  - `[x]` Blocchi e storico condiviso (D65): dopo ogni blocco della verifica web l'invito a scrivere in privato apre un ticket ModMail col motivo (`verify_blocchi`, 0508); i «Lascia passare» entrano in `verify_vpn_storico`: negli altri server la persona passa e gli admin vedono «già accettato da N server» (nomi solo con `verify_condividi_nome`); `/owner system storico-vpn` e la pagina del proprietario nel pannello mostrano sempre i nomi
  - `[x]` Storico più severo, IP cifrati, invito ovunque (D67, r16verifica): il «Lascia passare» vale negli altri server solo con 3 approvazioni di server, founder e admin diversi a un'ora di distanza (`storico_basta`); gli IP della verifica web si salvano cifrati (`core/verifica/verify_ip.py`, `verify_ip`, 0530, `VERIFY_IP_ENCRYPTION_KEY`) e li vede solo il proprietario (`/owner system storico-vpn`, `/proprietario/storico-vpn`); scadenze: 30 giorni dopo l'uscita della persona o del bot, kick 180 giorni, ban finché attivo + 30 giorni dopo lo sblocco; l'invito al ticket c'è anche per captcha, bottone e reazione (`run_checks_and_finalize(con_invito=True)`)
  - `[x]` IP e impronta del dispositivo per i secondi account (D183, #182): `core/sicurezza/account_segnali.py`, tabella `account_segnali` (1011), raccolti nella verifica dal sito e nel Desktop (`/api/desktop/segnali`), cifrati; li legge solo il proprietario (`/owner system segnali-account`)
  - `[x]` Ban a vita, secondi account, nome di caso, avvisi e ban della rete (D183-D185, D190 §8, #182): `core/moderazione/ban_vita.py` (1010), `core/sicurezza/secondi_account.py` (1012), `core/moderazione/nome_caso.py` (1013), `core/tornei/avvisi_giocatore.py`, `core/moderazione/ban_rete.py`; comandi `/owner system segnali-account`, `codice-caso`, `ban-rete`
  - `[✗]` ISP e città: non raccolti (privacy, D19, D53). L'impronta di rete (IPv4 o /64) basta a riconoscere i doppi
  - `[x]` Salvataggio: `verify_impronte` (0210), 30 giorni, nel registro dei dati
- `[x]` 4.3 Sistema Anti-Alt — NF-21 (#92), solo nello stesso server
  - `[x]` Database delle impronte e dei doppi (`verify_doppi`, 90 giorni)
  - `[x]` Match → avviso allo staff nel log della verifica, NESSUN ban automatico;
    `/admin-sicurezza alt elenco`
  - `[x]` Livello: stessa rete e stesso browser = alto; stesso /64 IPv6 = medio; stesso IPv4 da solo = basso
    (CGNAT, scuole, famiglie: da solo non dice che è la stessa persona; 0211)
- `[x]` 4.4 Whitelist utenti — bypassa tutti i controlli, verificato
  che vinca anche in combinazione con la blacklist (vedi 4.5)
- `[x]` 4.5 Blacklist utenti — **vince sempre**, anche su un utente
  erroneamente anche whitelistato: verificato esplicitamente con un
  test dedicato, non assunto
- `[x]` 4.6 Log completo di ogni tentativo di verify — tabella
  `verify_attempts` + embed nel canale log configurato, per ogni
  esito (successo o fallimento)

## §5 MODERATION

- `[x]` 5.1 Warn, Kick, Ban, Tempban, Timeout, Unban, Untimeout
  → **Stato 04/10:** nessun controllo dei permessi (SEC-1); motivo senza massimo e caso creato prima dell'azione (LIM-8).
  → **Fatto (r10):** permessi sui gruppi `/mod` e `/mod-ban` (F7), motivo `Range` 3–512, ordine azione → caso → log → DM, `defer` prima del lavoro lento; controllati in codice e con test.
  → **Stato 14/10 (r6, #115):** azioni in massa `/mod-ban massa ban|unban|kick`, `/mod-sanzioni massa timeout|warn` (fino a 50 utenti; ban anche per ID fuori dal server: MOD-001…006).
- `[x]` 5.1 **Softban** (ban+unban immediato per cancellare i messaggi)
  → **Stato 04/10:** SEC-1, LIM-8.
  → **Fatto (r10):** come 5.1 (DM prima del ban, annullato se il ban fallisce).
- `[x]` 5.1 **Mute via ruolo** — ruolo "Muted" auto-creato con
  overwrite su ogni canale esistente al momento della creazione
  (canali creati dopo non ereditano l'overwrite, limite noto)
  → **Stato 04/10:** SEC-1; il ruolo non copre thread, forum e canali nuovi (LIM-30).
  → **Fatto (r10):** il blocco copre thread, forum, vocali, palchi e canali nuovi (`on_guild_channel_create`). **Nuovo (MOD-014, 015, 021):** `/mod-sanzioni mute durata: hardmute:` — fine dallo scheduler (max 1 anno, regge i riavvii), hardmute toglie gli altri ruoli (non quelli gestiti né sopra il bot) e li ridà alla fine; il mute resta se l'utente esce e rientra (`mute_stato`, migrazione 0270); i mute sono in `/mod-casi caso attive`.
- `[x]` 5.2 Case system — numerazione atomica per server, ricerca per
  numero, storico per utente
  → **Stato 11/10:** ordine azione→caso→log→DM e liste entro 4000 fatti. Aggiunti: storico per tipo, `/mod-casi caso motivo|elimina|classifica-staff` (MOD-037, 039, 041, 042, 044).
  → **Stato 21/10 (r9):** `/mod-casi caso attive` (MOD-013): tempban, timeout e lock a tempo in corso, dal primo che scade.
  → **Fatto (r10):** `/mod-casi caso registra` (MOD-046, 049: caso a mano, anche a nome di un altro moderatore con «Gestire il server»); casi anche per ban, kick e timeout fatti dal menu di Discord o da altri bot (MOD-047, `/mod-sanzioni opzioni imposta casi_esterni:`, dal registro di controllo; un unban esterno chiude il ban attivo); avvisi allo staff per troppi warn (MOD-036) e per il rientro di chi ha casi (MOD-064).
- `[x]` 5.3 Note utente
  → **Stato 11/10:** `/mod-casi nota rimuovi|modifica|svuota` (MOD-054..056); l'elenco mostra il numero. Warn: `/mod-casi avvisi togli|azzera|classifica` (MOD-028, 029, 031).
- `[x]` 5.4 Report system
  → **Stato 04/10:** motivo oltre 1024 caratteri: segnalazione persa (LIM-4).
  → **Fatto (r10):** `Range[str, 3, 1000]` e `HTTPException` gestita (test_report_limiti).
- `[x]` 5.5 Lock / Unlock canale
  → **Stato 11/10:** ora scrive nel log di moderazione; motivo al massimo 512 caratteri.
  → **Stato 21/10 (r9):** `/mod-canali lock durata:` (MOD-090, max 30 giorni): sblocco dallo scheduler, anche dopo un riavvio, con il permesso di prima; `unlock` o un nuovo lock annullano l'attesa.
- `[x]` 5.6 Slowmode
  → **Stato 11/10:** ora scrive nel log di moderazione.
- `[x]` 5.7 Clear avanzato con filtri
  → **Stato 11/10:** filtri nuovi (testo, link, inviti, embed, menzioni, ruolo, persone, fissati), canale a scelta, riga di log (MOD-069, 071, 073-076, 078, 083, 086, 088). Filtro allegati da riprovare con l'intent acceso (BUG-5).
  → **Fatto (r10):** l'intent `message_content` è acceso in `main.py`; il filtro allegati ha il suo test. Resta la prova su Discord (VERIFICA_LIVE).
  → **Correzione (r16mod, M1):** MOD-077 (solo emoji) e MOD-079 (solo testo) NON erano fatti: i filtri mancavano. Ora ci sono, con `tipo:` (webhook, iyokai, emoji, solo-testo, sospetti: MOD-084, 089, 085) e `modo:` (contiene, inizia, finisce, uguale: MOD-070). Prove su Discord in VERIFICA_LIVE.
  → **Fatto (r16mod, M2):** `modo:regex` (RE2, MOD-072), `dopo:`/`prima:` con ID o link (MOD-081), `piu_vecchi_di:`/`piu_nuovi_di:` (MOD-082), fino a 1.000 messaggi con al massimo 100 più vecchi di 14 giorni per comando (MOD-087, D66), nuovo `/mod-canali reazioni` (MOD-080: toglie le reazioni senza cancellare; tetto 100, pausa, stop dopo 3 risposte 403).
  → **Fatto (r16mod, M3):** `/mod-casi caso durata|nascondi|esporta` (MOD-012, 045, 043), `/mod-casi avvisi elenco|azzera-tutti` (MOD-027, 030), scadenza dei casi AutoMod con `/mod-sanzioni opzioni imposta scadenza_automod:` (MOD-048, base 0 = mai). Migrazione 0510.
  → **Fatto (r17mod, M4):** `/mod-canali vocale muta|sordina|scollega|sposta|sposta-tutti|dove` (MOD-022, 023, 024, 025, 112; spostamento di massa al massimo 200, pausa, stop dopo 3 risposte 403; `dove avvisa:True` = avviso privato allo staff all'ingresso, 24 ore, al massimo 50 per server) e `/mod-sanzioni mute vocale:scollega|sposta canale_vocale:` (MOD-026). Migrazione 0514.
  → **Fatto (r17mod, M5):** `giorni_messaggi:` nel tempban (MOD-009), `cancella_messaggi:` nel kick (MOD-011, ultimi 200 letti, meno di 14 giorni, serve «Gestire i messaggi» a te e al bot), `dm:` sì/no in warn, timeout, mute, kick, ban, tempban, softban (MOD-058), motivo facoltativo nella firma di tutte le sanzioni e delle azioni di massa (MOD-065; `/mod-sanzioni opzioni imposta motivo_obbligatorio:`, base sì), motivi pronti `/mod-casi motivi aggiungi|elenco|togli` (MOD-113, max 25 per server, aggiungi/togli con «Gestire il server») e completamento sul campo «motivo» di tutte le sanzioni e di `/mod-casi caso motivo` (MOD-116, valore `#m<id>`, cache 3 secondi). Migrazione 0512. Non fatta: la durata nel motivo pronto (il disegno la dava «facoltativa»; resta da decidere se serve).
  → **Fatto (r17mod, M7):** `/mod-canali slowmode` con `categoria:` (al massimo 50 canali, MOD-098), `lunga:` da 7h a 7d gestito dal bot (nativo al massimo 6h + messaggi troppo presto cancellati, staff esente, un avviso ogni 10 minuti, al massimo 50 canali per server, MOD-099) e senza valori l'elenco dei canali con slowmode (MOD-100); `/mod-sanzioni nick` (MOD-101, serve «Gestire i soprannomi» a te e al bot); `/mod-ban massa entrati minuti: azione:` con conferma di 60 secondi, ban in blocco o kick uno alla volta, tetto 200, niente DM (MOD-007). Migrazione 0513. MOD-102 fatta in r19mod.
  → **Fatto (r18mod, D68):** i motivi pronti hanno severità (lieve, media, grave, gravissima) e sanzione di base con durata (warn, timeout fino a 28 giorni, kick, ban). Elenco di 14 motivi preimpostato (`core/moderation_motivi.PREIMPOSTATI`), dato a ogni server alla prima lettura e poi suo (si cambia, si toglie, si aggiunge; un segno per server in `moderation_motivi_semina` evita che torni). `/mod-casi motivi aggiungi|modifica` con `severita`, `azione`, `durata`; il completamento mostra la sanzione. `/mod-sanzioni applica membro motivo`: propone la sanzione del motivo pronto, lo staff cambia azione (menu) e durata (finestra) e conferma; la sanzione la esegue il comando vero. Migrazione 0532.
  → **Fatto (r18mod, M6 parziale):** `core/moderazione/moderation_dm.py` è l'unico punto del testo del DM (comandi e AutoMod: warn, kick, ban, tempban). `mod_anonimo` (MOD-050, base no, `/mod-sanzioni opzioni imposta anonimo:`): il DM scrive «Staff di <server>»; log e casi tengono il nome. `mod_dm_testo_<azione>` (MOD-059, 7 azioni, fino a 1.500 caratteri, segnaposto `{server} {motivo} {durata} {moderatore}`): `/mod-sanzioni opzioni dm azione attivo testo:True` apre una finestra.
  → **Fatto (r19mod, M6 resto):** `core/moderazione/moderation_conferma.py` + `core/moderazione/moderation_risposte.py`. `mod_conferma` (MOD-066, base no, `/mod-sanzioni opzioni imposta conferma:`): warn, timeout, mute, kick, ban, tempban e softban mandano a chi comanda un messaggio solo suo con «Conferma» e «Annulla» (60 secondi, un solo clic valido, solo chi ha dato il comando); al clic si ricontrollano livello (Mod o ModBan) e gerarchia; `/mod-sanzioni applica` non chiede una seconda conferma. `mod_risposte` (MOD-067, `normale` di base, `compatta` una riga, `cancella-dopo`) e `mod_risposte_secondi` (5-300, base 30): la risposta pubblica di quei sette comandi; la cancellazione solo entro i 15 minuti del token. Impostazioni nel punto unico (`config_impostazioni`, `SETTINGS_SCHEMA`). Test: `test_moderation_risposte_m6`.
  → **Fatto (r19mod, M9):** `core/moderazione/moderation_ricerca_logic.py` + `cogs/moderation/ricerca.py`. `/mod-ban cerca testo:` (MOD-107): ban per nome, ID o motivo, al massimo 25 righe, lettura fino a 10.000 ban, cache di 5 minuti (`aggiorna:True` la salta); `/mod-ban unban user_id` completa con 25 ban (cache, o una pagina sola in 2 secondi; solo ModBan). `/mod-casi membri` (MOD-108): `nome` (contiene, oppure `re:` + espressione re2 fino a 100 caratteri), `ruolo`, `in_vocale`, `bot`, `entrato_dopo` (AAAA-MM-GG), `account_piu_giovane_di` (es. 7d), `esporta` (CSV fino a 50.000 righe e 9 MiB, celle con formule neutralizzate); dalla cache dei membri, avvisa se è incompleta. `/mod-casi invito codice:` (MOD-110): `fetch_invite` con conteggi; server, canale, creatore, membri, scadenza. `core/moderazione/moderation_prove.py` + `cogs/moderation/prove.py` + migrazione 0511 (tabella `moderation_prove`, in `data_registry`): `/mod-casi caso prova numero file:` e `/mod-casi nota aggiungi file:` (MOD-038): PNG, JPG, GIF, WEBP, PDF, TXT fino a 10 MiB, al massimo 5 per caso o nota; le immagini passano da `analizza_immagine` e si tiene solo la copia PNG ricodificata (sospette o non analizzate rifiutate); PDF e TXT grezzi, mai aperti, tolti dopo 180 giorni; senza `file` il comando mostra le prove (immagini ricodificate, solo a chi comanda). Download di PDF e TXT dal pannello: da fare (dev-web). Test: `test_moderation_ricerca_m9`.
  → **Fatto (r19mod, MOD-102):** `core/automod/automod_nomi_logic.py`; `/admin-automod odio nomi attiva: dehoist: simboli: applica_ora:`. `automod_nomi_dehoist` (via simboli e spazi prima della prima lettera o cifra) e `automod_nomi_simboli` (lettere decorative a lettere normali con NFKC, caratteri invisibili e di direzione tolti, al massimo 2 segni impilati su una lettera; gli accenti veri restano): spenti di base (D66), si applicano all'ingresso e al cambio nome come nickname (nome vuoto: «Nome rimosso», tetto 32); bot, proprietario ed esenti non si toccano; un nome già pulito non cambia (nessun giro a vuoto). `applica_ora:True`: giro una tantum su chi è già nel server, al massimo 1.000 modifiche, 0,4 secondi tra una e l'altra, un solo giro per server. Impostazioni in `config_impostazioni`. Test: `test_automod_nomi_pulizia`.
  → **Fatto (r18mod, M8):** `/mod-casi scheda utente:` (MOD-106: date, casi attivi contati, ultimi 5, note contate, rischio per chi è nel server; anche per ID fuori dal server). Menu col tasto destro «Scheda moderazione» sull'utente (MOD-115, serve il livello Mod; stessa scheda e 5 tasti Warn, Timeout, Kick, Ban, Nota; Kick e Ban solo con il livello di `/mod-ban`; ogni tasto apre una finestra con motivo e, per Timeout e Ban, la durata; il Ban con durata diventa tempban; il livello si ricontrolla all'invio). Menu «Segnala messaggio» sul messaggio (MOD-105, per tutti, motivo fino a 500; nel canale delle segnalazioni link, testo troncato a 1.024 e i 5 messaggi prima, testo intero in `contesto.txt` se serve; `report.invia_segnalazione` è il punto unico anche per `/utility report`). `/utility mie-sanzioni` (MOD-114, a ogni utente, solo i propri casi visibili, mai note; moderatore anonimo con `mod_anonimo`; si spegne con `mod_utente_vede_casi`). Menu per tipo: utente 1 su 15, messaggio 2 su 15 (con «Apri ticket»).
- `[x]` 5.8 DM all'utente moderato
  → **Stato 04/10:** il DM parte prima dell'azione (LIM-8).
- `[x]` 5.9 **"Reason obbligatorio"** — `reason: str` (non più
  `str | None`) su warn/kick/ban/tempban/unban/timeout/softban/
  mute-role/unmute-role, con validazione minimo 3 caratteri.
  `/untimeout` (revoca, non azione punitiva) e `/lock` (stato del
  canale, non azione su un utente) restano con reason opzionale per
  scelta dichiarata, non nella lista esplicita dello schema
  → **Stato 04/10:** manca il massimo di 512 caratteri (LIM-8). Correzione al testo: `/untimeout` non ha il parametro motivo.
- `[x]` 5.10 Moderation logs su canale dedicato — `/mod-log-setup`,
  ogni azione pubblica una copia del case embed lì, oltre alla
  risposta nel canale del comando
  → **Stato 11/10:** `/lock`, `/unlock`, `/slowmode`, `/clear`, `/untimeout`, `/unmute` e la scadenza dei tempban scrivono nel log (M 1.8).
- `[x]` 5.11 **Ban temporaneo con rientro** — alla scadenza l'utente
  riceve l'invito per tornare e, al rientro, riprende i ruoli che
  aveva. L'invito e la data di fine si mandano in privato **prima**
  del ban (dopo, il bot non può più scrivergli); chi ha autorizzato il
  ripristino utenti viene riportato dentro in automatico (issue #138,
  fase F9)
  → **Fatto:** `/mod-ban tempban modo:Fuori, con invito e ruoli al rientro` (invito
  senza scadenza e a un uso, DM prima del ban, ruoli ridati al rientro sotto il
  ruolo del bot). **Rientro automatico:** chi ha autorizzato il ripristino utenti (token valido fino alla fine del ban) rientra da solo alla scadenza con `join_user_via_oauth` (`tempban_stato.oauth_rientro`); gli altri usano l'invito. Un tempban con rientro non parte se non c'è né invito né autorizzazione. **Da provare live.**
- `[x]` 5.12 **Ban in isolamento** — per il tempo scelto l'utente resta
  nel server ma vede un solo canale, che dice quando finisce; alla
  scadenza riprende i ruoli di prima (issue #138, fase F9)
  → **Fatto:** `/mod-ban tempban modo:Isolamento` (ruolo e canale «isolamento», canali
  nuovi nascosti, uscita e rientro non liberano, `/mod-ban unban` libera prima).
- `[x]` 5.14 **Mute a ruolo come gradino della scala e shadowban** (D127, D128, #115) — gradino `mute` in `cogs/automod/escalation.py` via `core/moderazione/moderation_mute_azione.py`; `/mod-sanzioni shadowban dai|togli|canali` (`core/moderazione/moderation_shadowban.py`, `cogs/moderation/shadowban.py`, tabelle `moderation_shadowban` e `moderation_shadowban_config`, 0930): ruoli salvati prima, canali dedicati senza XP né statistiche, un solo shadowban per persona; `canali` chiede «Gestisci canali» a chi comanda e conferma per i canali visibili a tutti, la scadenza resta se `togli` fallisce, niente ruoli automatici o su richiesta (autoruoli, verifica, menu a tasti, premi…) a chi è in shadowban (D136, `add_roles_se_libero`).
- `[x]` 5.13 **Opzioni di moderazione** (MOD-010, 017, 057, 068) — `/mod-sanzioni opzioni
  imposta|dm` e `/founder moderazione immuni`, un solo punto in `core/moderazione/moderation_opzioni.py`: giorni di
  messaggi cancellati quando il ban non li dice; durata del timeout quando non
  la si scrive; DM spento per tipo di azione; ruoli immuni alla moderazione
  manuale (al massimo 25; li sceglie solo il proprietario, che resta libero di
  agire; anche nell'import della configurazione).

## §6 AUTOMOD

- `[x]` 6.1 Anti-badwords (via AutoMod nativo Discord, con merge a tre vie)
  → **Stato 04/10:** una parola oltre 60 caratteri rompe la sincronizzazione; `edit()` cancella le eccezioni messe a mano (LIM-29).
  → **Stato 27/10 (r10, #58, #116):** `/admin-automod parole add modo:` (intera, dentro, inizio, fine) mette gli asterischi della regola nativa e rifiuta oltre 60 caratteri (AMD-013); `parole remove` toglie tutte le forme di una parola. Le eccezioni messe a mano restano (LIM-29). Provato con `tests/test_automod_inviti_parole.py`.
- `[x]` 6.2 Anti-invite (via AutoMod nativo, regex)
  → **Stato 04/10:** LIM-29.
  → **Stato 27/10 (r10, #58, #116):** `/admin-filtri invites permetti:|togli:|propri:` lascia passare inviti scelti (AMD-026) e quelli del server (AMD-027) con la lista delle eccezioni della regola nativa; al massimo 8 inviti (3 voci l'uno, 25 voci); merge a tre vie che conserva le eccezioni dell'admin; `on_invite_create` e `on_invite_delete` aggiornano la regola (migrazione 0280); con «propri» passa anche l'invito personalizzato; se Discord non dà gli inviti restano le eccezioni dell'ultimo sync.
- `[x]` 6.3b Messaggi modificati controllati di nuovo dai filtri lato bot (AMD-021, #116); la modifica non conta per l'anti-spam
- `[x]` 6.3 Anti-link generico (whitelist/blacklist domini) — lato
  bot (`core/automod/automod_advanced_logic.py`), non regola nativa: Discord
  non supporta un elenco whitelist/blacklist di domini come trigger
  nativo. Modalità `off`/`whitelist`/`blacklist` per server,
  `/admin-filtri anti-link-mode` + `/admin-filtri anti-link-domain`
  → **Stato 04/10:** da riprovare con l'intent acceso (BUG-5); lista nera aggirabile (REVIEW §4).
- `[x]` 6.4 Anti-spam messaggi — soglia messaggi/finestra
  configurabile, finestra mobile in memoria
  (`core/automod/automod_rate_tracker.py`, mai persistita: stato "caldo" di
  pochi secondi, stesso principio di `core/utilita/invite_tracker.py`),
  `/admin-filtri anti-spam-messages`
  → **Stato 04/10:** il valore `seconds` viene salvato e ignorato (REVIEW §4).
- `[x]` 6.5 Anti-spam emoji — soglia per SINGOLO messaggio (non nel
  tempo, a differenza di 6.4/6.6/6.10): conta emoji custom Discord +
  un intervallo unicode ampio (nessuna libreria `emoji` aggiunta come
  dipendenza — sotto-conteggio occasionale su emoji unicode rare
  accettato), `/admin-filtri anti-spam-emoji`
  → **Stato 04/10:** da riprovare con l'intent acceso (BUG-5).
- `[x]` 6.6 Anti-spam sticker — soglia sticker/finestra, stesso motore
  a finestra mobile di 6.4, `/admin-filtri anti-spam-sticker`
  → **Stato 04/10:** `seconds` ignorato (REVIEW §4).
- `[x]` 6.7 Anti-caps — percentuale di lettere maiuscole SUL TOTALE
  DELLE LETTERE (non sul totale caratteri: punteggiatura/numeri non
  contano né a favore né contro), soglia + lunghezza minima
  configurabili, `/admin-filtri anti-caps`
  → **Stato 04/10:** da riprovare con l'intent acceso (BUG-5).
- `[x]` 6.8 Anti-zalgo — conteggio segni diacritici unicode
  combinanti (categoria Mn/Me/Mc) oltre una soglia fissa (8, per
  inferenza: il testo normale — accenti italiani compresi — non la
  supera mai), `/admin-filtri anti-zalgo`
  → **Stato 04/10:** da riprovare con l'intent acceso (BUG-5).
- `[x]` 6.9 Anti-mass-mention — soglia di menzioni (utenti+ruoli) per
  messaggio, `@everyone`/`@here` contano sempre come sopra soglia,
  `/admin-filtri anti-mention`
  → **Stato 04/10:** (da verificare live)
- `[x]` 6.10 Anti-attachment-spam — soglia allegati/finestra, stesso
  motore a finestra mobile di 6.4/6.6, `/admin-filtri anti-attachment`
  → **Stato 04/10:** da riprovare con l'intent acceso (BUG-5); `seconds` ignorato.
  → **Stato 27/10 (r10):** filtri 6.3–6.10 provati con messaggi che hanno testo (`tests/test_automod_filtri_messaggi.py`: link con porta/sottodominio, maiuscole, emoji, zalgo, finestra di 5 s e 30 s, sticker, allegati). `seconds` è usato davvero (M 2.5). (da verificare live)
- `[x]` 6.11 Filtri personalizzati per canale — **eccezione**
  (bypassa TUTTI i filtri avanzati insieme, non uno specifico per
  canale: altrimenti servirebbero N eccezioni per N filtri, complessità
  non richiesta), `/admin-automod esenzioni channel-add|remove`
- `[x]` 6.12 Filtri personalizzati per ruolo — stessa logica di 6.11,
  per ruolo, `/admin-automod esenzioni role-add|remove`
- `[x]` 6.13 Azioni multiple configurabili (delete + warn + mute +
  ban) — per violazione, con "delete" sempre eseguito per primo se
  presente; rete di sicurezza: mute/ban non si applicano mai
  all'owner o a chi ha `manage_guild`/administrator (delete/warn
  restano, poco invasivi) — scelta di sicurezza per inferenza, non
  richiesta esplicitamente. `/admin-filtri actions-set` + `/admin-automod
  mute-duration` (durata del timeout, condivisa da ogni azione
  "mute")
- `[x]` 6.14 Log delle azioni automod — riga persistente per ogni
  violazione (`automod_action_log`) + embed opzionale in un canale
  dedicato, `/admin-automod log-channel` + `/admin-automod status` (riepilogo
  configurazione)
  → **Stato 27/10 (r10, #116):** `/admin-automod violazioni utente: pagina:` (10 per pagina, AMD-062) e `/admin-automod violazione-togli numero:` (solo del server, AMD-065); indice in migrazione 0282. `tests/test_automod_inviti_parole.py`.
  → **Stato 01/11 (r15automod, #116, D63):** regole con condizioni e azioni (`core/automod/automod_regole_logic.py`, tabella `automod_regole`, migrazioni 0500-0502): AMD-029, 032-040 (condizioni chi/dove/quando, anche bot e webhook, mai il bot stesso), 042-046, 048-053, 055, 056 (motore `core/automod/automod_azioni.py`, 403 = azione sospesa 10 minuti), 058-061 (contatori `core/automod/automod_contatori.py`), 063/064/066 (`/admin-automod riepilogo`, `azzera`). Le azioni dei filtri stanno nelle regole (`actions-set` scrive lì). Pannello `/admin-automod regole` (A6), liste con nome e liste di sistema, regex RE2, modelli pronti `/admin-automod liste` (011, 012, 015, 016, 025, 028), «Decide lo staff» con bottoni persistenti e migrazione 0503 (047). `tests/test_automod_regole_logic.py`, `_regole_repo.py`, `_regole_filtri.py`, `_azioni.py`, `_contatori.py`.
- `[x]` 6.16 Filtri in più (#116, r6): messaggi ripetuti, troppo corti, link e menzioni nel tempo (`/admin-filtri messaggi`, AMD-001, 004, 006, 007), embed e inoltri letti dai filtri e tipi di file vietati (`contenuto`, AMD-019, 020, 022), canali solo media o senza allegati (`canale-media`, AMD-023, 024), azione kick in `actions-set` (AMD-041)
- `[x]` 6.15 Smart AutoMod Escalation Ladder (BACKLOG.md §11) — scala
- `[x]` 6.17 Parole vietate con varianti (#116, r10, AMD-014): filtro lato bot con normalizzazione (maiuscole, cifre e simboli al posto delle lettere, lettere simili di altri alfabeti, accenti, caratteri invisibili, markdown, separatori, lettere ripetute, lettere censurate con `*`/`█`, parola spezzata a metà, testo girato con U+202E, parola divisa in più messaggi brevi di fila), lista di base di insulti d'odio it/en in `data/automod_parole_odio.txt` accesa di base (spegnerla chiede `conferma`), parole proprie e lecite dell'admin (una voce di base non può diventare lecita) (`/admin-automod odio base|parola|nomi|prova|stato`), cancella il messaggio, conta nella scala di escalation e scrive nel log AutoMod; nickname e nomi visualizzati ripuliti all'ingresso e al cambio (`core/automod/automod_parole_logic.py`, `cogs/automod/parole_odio.py`)
- `[x]` 6.18 Parole d'odio a livelli (D35, r11): blocco preventivo con una regola nativa dell'AutoMod (insulto di base + minaccia o incitamento, testo del banner del server ≤150 caratteri, predefinito «Primo richiamo: la tua affermazione risulta razzista…», `/admin-automod odio blocco`); parola sospetta da sola (cognomi, `data/automod_parole_sospette.txt`) giudicata dall'AI (lavoro «moderazione», `conta_utente=False`, testo pulito, decisione in cache per frase): uso normale passa, insulto cancellato con richiamo che si cancella da solo (o DM) e richiami contati, N richiami in X minuti (3 in 60) portano al timeout (1 ora), configurabili con `/admin-automod odio richiami`; con l'AI ferma si cancella e si avvisa; libreria mondiale multilingue (tabelle `odio_parole`, `odio_segnalazioni`, migrazione 0390) con stati base/candidata/approvata/rifiutata, candidata globale con 3 server di proprietari diversi (0391) o con l'approvazione del proprietario (`/owner parole-odio`), spiegata in `docs/parole_bandite.md` (`core/odio_*.py`, `core/automod/automod_odio_nativo_logic.py`, `core/automod/automod_odio_azioni.py`, test `tests/test_automod_odio_d35.py`). Manca solo la pagina nel pannello `/proprietario` (il comando basta, D39).
- `[x]` 6.19 Filtro immagini sospette (D62, #153, r15immagini): ogni allegato immagine passa da `core/immagini/immagini_pipeline.py`: controlli sui byte senza decoder (`core/immagini/immagini_byte_logic.py`: tipo vero, dimensioni dichiarate, struttura, dati in coda; le foto in movimento JPEG+MP4 non sono un falso positivo), libreria delle impronte SHA-256 e dHash (`immagini_trappola`, 0505 e 0506; candidata nel server, condivisa con 3 proprietari diversi come D39, certa con l'approvazione dell'owner: `/owner immagini-trappola`), quarantena (`quarantena_file`, 0504; `/var/lib/iyokai/quarantena`, 72 ore le sospette), sandbox con un processo nuovo per immagine (512 MiB, 4 s di CPU, 8 s veri; servizio `iyokai-sandbox` o «sandbox ridotta», `docs/immagini-sandbox.md`), coda di 100 lavori e 20 per server, QR con zxing-cpp 3.1.1 (login Discord, phishing, accorciatori, schemi di truffa in `data/automod/truffe_*.txt`) e copia PNG ricodificata. Cog `cogs/automod/immagini.py`; impostazioni `immagini_filtro_attivo` (spento di base), `immagini_azione`, `immagini_timeout_minuti`, `immagini_canale_log_id` (`core/immagini/immagini_opzioni.py`). Mancano: comando `/admin-automod immagini` e aggancio a `core/automod/automod_azioni.py` (filone A), log/backup/ticket con la copia ricodificata (fatti in #152, r152img).
  → **Stato 22/12:** completo: comando in `cogs/automod/regole.py`, azioni dal motore unico, copia ricodificata in log, backup e ticket. Resta la prova su Discord (`VERIFICA_LIVE.md`).
- `[x]` 6.20 Account rubato (D67, #153, r17automod): `core/sicurezza/account_rubato_logic.py` riconosce immagini malevole o lo stesso messaggio o inoltro in 3 canali (anche di server diversi) in 2 minuti; `core/sicurezza/account_rubato.py` manda UN avviso riassuntivo per persona e server (aggiornato, senza file né copie), mette subito il timeout di Discord (1 ora per messaggi uguali, 24 ore per immagini malevole), cancella gli invii contati, scrive in privato il testo di D67 (una volta ogni 6 ore) e registra il blocco che fa aprire il ticket ModMail (`core/verifica/verify_blocchi.py::registra_limitazione`). Nessuna esenzione dello staff. Opzione `account_rubato_attivo` (accesa di base, `core/sicurezza/account_rubato_opzioni.py`, `/admin-automod immagini account_rubato:`). Cog `cogs/automod/account_rubato.py`; il filtro immagini gli passa le malevole.
- `[x]` 6.21 Controllo dei link (AMD-030, D111, D112, #116, r1rete): `core/moderazione/controllo_link.py::valuta(url)` -> sicuro/sospetto/pericoloso con fonte e categoria; liste pubbliche scaricate ogni 12 ore (`core/moderazione/controllo_link_liste.py`: URLhaus, Phishing Army, OpenPhish, Phishing.Database, AGCOM e ADM da `LINK_LISTA_*_URL`; riempiono anche la lista dei malware di AMD-031), servizi con chiave (`core/moderazione/controllo_link_servizi.py`: Google Safe Browsing, Cloudflare Intel, VirusTotal), cache, tetti per servizio, redirect degli accorciatori solo con `safe_http.safe_segui_redirect`. AutoMod: violazione `anti_link_pericolosi` («Link pericolosi», `link_pericolosi` 0/1/2 in `/admin-filtri phishing`); `togli_link_pericolosi` e `url_pubblicabile` per tag, risposte automatiche, embed, alert e saluti. Chiavi in `.env.example`.
  → **Stato 22/12:** completo; le chiavi dei servizi sono facoltative. Resta la prova su Discord.
- `[x]` 6.22 Rete di protezione tra server (VER-025, D111, D112, #118, r1rete): `core/sicurezza/rete_protezione_logic.py` (categorie gravi, tetti, gerarchia), `core/sicurezza/rete_protezione.py`, `core/sicurezza/rete_protezione_vista.py` (tasti DynamicItem), `core/repositories/rete_repo.py`, migrazione 0820 (sei tabelle in `core/base/data_registry.py`). Avviso agli owner o al canale degli altri server dove ci sono utente e bot (server d'origine solo se lo permette; mai messaggi); timeout in tutti i server per account compromessi (da `core/sicurezza/account_rubato.py` e anti-nuke; durata da 1 a 672 ore, base 24; caso scritto, owner avvisati, tasto per toglierlo); rete facoltativa dei ban con proposta o ban automatico, annullabile, senza catene. Cog `cogs/security/rete_protezione.py`: `/admin-sicurezza rete impostazioni|ban|timeout-togli`, `/owner rete`.
- `[x]` 6.21 Regole AutoMod sugli eventi che non sono messaggi (A9, D63, #116, r17automod): AMD-009 spostamenti tra vocali, 010 thread a raffica, 017 nome e soprannome (anche al cambio del nome utente), 075 ingresso, uscita, ruolo dato o tolto, caso di moderazione. Regole personali con `evento` e innesco (`spostamenti_vocali`, `thread_raffica`, `nome`, `sempre`; `ruoli` e `casi` per filtrare). `core/automod/automod_eventi_logic.py` (innesco, conteggi in finestra, freni), `core/automod/automod_eventi.py` (condizioni, azioni col motore unico, registro, contatori), `core/moderazione/caso_eventi.py` (un solo punto: `moderation_repo.create_case` avvisa), cog `cogs/automod/eventi.py`. Freni: gli eventi causati dalle azioni del bot si ignorano 30 secondi, un caso nato da una regola (`origine=automod`) non ne fa scattare un'altra, al massimo 3 regole per persona ed evento ogni 10 secondi, il bot e Mod non si giudicano mai. AMD-018 (stato e attività): solo con l'interruttore `AUTOMOD_STATO_ATTIVO` (spento di base); finché è spento il bot non deve chiedere l'intent Presenze (`core/automod/automod_eventi.py::chiede_intent_presenze`, da usare in `main.py`).
- `[x]` 6.22 Calore e soglie per canale (A10, D63, #116, r18automod): AMD-068 ogni regola ha `calore` (0-100) che si somma per persona e server, AMD-069 il calore cala in modo lineare (`calo_per_minuto`, calcolato quando si legge, nessun ciclo), AMD-072 un canale fermo da `fermo_minuti` pesa `fermo_peso` volte. Alla soglia scattano le azioni del server (avviso, timeout, riga nel log) e il calore riparte. `core/automod/automod_calore_logic.py` (Termometro e CanaliFermi in memoria con tetto, `punti`, `azioni_calore`), impostazioni in `AutomodAdvancedConfig.calore` (JSON, nessuna migrazione) scritte solo da `core/automod/automod_calore_opzioni.py` (`/admin-automod calore`), cog `AutomodCog._scalda`. Solo per i messaggi (non per le modifiche né per gli eventi di A9). AMD-067 (gruppi) è fatto in 6.x del pannello (`/admin-automod gruppo`). AMD-008: innesco `soglia_canale` (N messaggi in X secondi in tutto il canale, bot esclusi; dopo lo scatto quiete per i secondi della soglia, poi il conteggio riparte), campo «Soglia del canale» nella finestra Innesco. Filtro `ruoli` e `casi` degli eventi ruolo_dato, ruolo_tolto e caso: campo «Ruoli» o «Tipi di caso» nella stessa finestra (prima solo da JSON); la finestra non perde più `numero` e `secondi`.
- `[x]` 6.23 Pulizia dei canali (A11, D63, #116, r18automod): AMD-073 un canale si pulisce ogni tanto (`/admin-automod pulizia canale ogni:1h-30d`), AMD-074 per tipo (persone, bot, link, inviti, allegati, tutti). Tabella `automod_pulizie` (migrazione 0509, nel registro dei dati, la riga esce con `on_guild_channel_delete`), `core/automod/automod_pulizia_logic.py` (intervallo, tipi, divisione in blocco o uno per uno), `core/automod/automod_pulizia.py` (un giro), `core/automod/automod_pulizia_service.py` (unico punto di scrittura, tetto 10 canali per server), cog `cogs/automod/pulizia.py` (ciclo ogni 5 minuti, al massimo 10 canali per ciclo). Limiti: legge al massimo 500 messaggi per giro; in blocco da 2 a 100 solo messaggi con meno di 13,9 giorni; i più vecchi uno per uno, al massimo 100 per giro, con pausa di 1 secondo; i messaggi fissati e di sistema restano (i fissati si cancellano solo con `fissati:Sì`); dopo 3 risposte 403 il giro si ferma, la pulizia si spegne e lo staff è avvisato una volta; il giro si segna prima di cancellare; una pulizia nuova o cambiata fa il primo giro dopo un intero intervallo.
  di severità crescente **nel tempo** in base a quante volte un
  utente ha già triggerato l'AutoMod nativo, con reset dopo un
  periodo configurabile di buona condotta. Concettualmente diversa
  da 6.13 (che è più azioni insieme su UN trigger, non su trigger
  ripetuti nel tempo) — voce nuova, non una ridefinizione di 6.13
  → **Stato 04/10:** una violazione conta più volte (LIM-32).
  → **Stato 21/10 (M 1.10, r9):** conteggio corretto (M 2.7); con
  `/admin-sicurezza escalation enable warn_manuali:True` anche i warn dati a mano
  (`/mod-sanzioni warn`, anche in massa) salgono la scala (migrazione 0250); solo con
  azioni che il moderatore può fare da sé, mai kick o ban dai warn in massa (D29).

## §7 SECURITY SUITE — presente, con bug aperti su anti-raid, anti-nuke e spam-trap (fase F1)

  → **Stato 27/10 (r10, AMD-070):** `/admin-sicurezza escalation enable moltiplicatore: tetto_strike:` il timeout oltre l'ultimo gradino dura base x moltiplicatore^ricadute, entro 28 giorni (migrazione 0281). `tests/test_escalation_crescita.py`.
- `[x]` 7.1 Anti-Raid — `cogs/security/anti_raid.py`, modulo CANDIDATO
  PREMIUM (come Spam Trap). Logica di valutazione pura in
  `core/sicurezza/security_logic.py` (`evaluate_join`), finestra mobile in
  memoria per il join rate (`core/sicurezza/security_rate_tracker.py`, mai
  persistita — stesso principio di `core/automod/automod_rate_tracker.py`).
  Comandi: `/admin-antiraid enable|join-rate|account-age|username-check|
  avatar-check|lockdown-action|alert-channel|status|quarantine-hold|rilascia`
  → **Stato 27/10 (r10, #117):** `/admin-antiraid livello` (SIC-036): livelli normale, allerta, alto, blocco; stringono soglia, età minima, segnali di gruppo e azione retroattiva senza toccare le scelte del server; a mano con una durata, o da soli all'inizio di un raid (`al_raid:`). Il collegamento ai profili dell'AutoMod (AMD-067) non c'è: AMD-067 non esiste ancora.
  → **Stato 14/10 (r6, #117):** gruppo di primo livello `/admin-antiraid` (D25). Filtri all'ingresso con azione propria anche fuori dal raid (`filtro-ingresso`, `nomi-vietati`: SIC-023, 024, 026, 027, 028; il bio del profilo non è leggibile dai bot, si guardano nome e nome visualizzato), soglia sui soli sospetti, account creati vicini e nomi simili (`join-rate conta`, `segnali`: SIC-029, 030, 031), kick o ban al raid anche su chi è entrato prima (SIC-032, 033), `ping-ruoli` (SIC-034), `elenco` (SIC-035), segnale di rete (SIC-037), `segnala` (SIC-038). Resta SIC-036.
  → **Stato 04/10:** BUG-12.
  → **Stato 11/10 (#59, #117, ramo `feat/sicurezza-audit`):** un avviso
  solo per episodio; ruolo "Quarantined" preparato all'attivazione e
  sempre senza permessi (SIC-004, anche se esisteva già a mano); blocco
  della quarantena (SIC-003) e `rilascia` (unico, in
  `core/sicurezza/security_quarantine.py`: per caso, tiene la quarantena se
  l'utente ha altri casi); soglie con limiti; avvisi sui ruoli del bot
  (SIC-022). `quarantine-hold` e il rilascio col blocco acceso li cambia
  solo chi gestisce (proprietario ed extra owner).
  - `[x]` Join rate limit (finestra scorrevole) — conteggio join
    guild-wide (non per singolo utente: una `chiave fittizia
    user_id=0`, mai un ID reale su Discord) nella finestra configurata
    → **Stato 04/10:** conta anche i bot aggiunti dagli admin (BUG-12, LC-6).
  - `[x]` Account age check all'ingresso — età minima configurabile
    → **Stato 04/10:** un solo ingresso fa scattare il blocco completo (BUG-12).
  - `[x]` Rilevamento pattern username — regex per inferenza
    (lettere+4 o più cifre finali, tipico di un account generato in
    massa da un raid-bot), disattivabile
    → **Stato 04/10:** BUG-12.
  - `[x]` Rilevamento pattern avatar — assenza di un avatar
    personalizzato, disattivabile (nessun confronto tra avatar
    diversi: solo "ha/non ha un avatar", per semplicità)
    → **Stato 04/10:** BUG-12.
  - `[x]` Lockdown automatico — tre modalità configurabili:
    quarantena, innalzamento del `verification_level` del server, o
    entrambe
    → **Stato 04/10:** il livello di verifica resta alto per sempre (BUG-12).
  - `[x]` Quarantine role — creato automaticamente al primo utilizzo
    (overwrite su ogni canale, stesso schema del ruolo Muted di
    `cogs/moderation/softban_mute.py`, ma un ruolo SEPARATO — un
    sospetto raider appena entrato non è lo stesso caso di un membro
    esistente sanzionato)
    → **Stato 04/10:** più ruoli creati con ingressi simultanei (BUG-12); buchi del ruolo (LIM-30).
  - `[x]` Alert staff — DM all'owner + canale di alert opzionale
    (condiviso con Anti-Nuke)
    → **Stato 04/10:** un DM per ogni ingresso (BUG-12).
- `[x]` 7.2 Anti-Nuke — `cogs/security/anti_nuke.py`, modulo
  CANDIDATO PREMIUM. L'autore di un evento non è mai nel payload
  dell'evento gateway: risolto sempre via audit log
  (`guild.audit_logs`, stesso approccio già usato per il cleanup
  webhook/inviti di Spam Trap), con una finestra di tolleranza di 10s
  tra evento e voce di audit log (`core/sicurezza/security_audit.py`). Comandi:
  `/admin-antinuke enable|limits|trusted-add|trusted-remove|
  trusted-list|punish-action|recovery|status|guardie|casi|rilascia`
  → **Stato 04/10:** può punire il bot stesso (BUG-11).
  → **Stato 21/10 (#59, r9):** `punish-action ripiego:` espelle o banna chi
  quarantena o ruoli tolti non hanno fermato (spento di base).
  → **Stato 11/10 (#59 riga 3.5, #117):** due soglie per categoria (breve
  e oraria, SIC-001); punizione di default la quarantena (SIC-002); una
  sola punizione per attacco, con un caso numerato (`casi`, SIC-017); fiducia
  a livelli: fidato o extra owner, per azione, per categoria di canali, per
  webhook (SIC-018/019/020), con UNA fonte (`trust_entries`) e regole nel core;
  guardie su permessi dei ruoli, ruoli ai membri, link, bot aggiunti, prune
  (SIC-005…010, 025). Soglie, punizione, recovery e fiducia le cambia solo
  chi gestisce.
  - `[x]` Protezione canali (create/delete di massa) — soglia/finestra
    configurabile per categoria
    → **Stato 04/10:** BUG-11; registro letto una volta sola (LIM-31).
  - `[x]` Protezione ruoli — stessa logica, categoria separata
    → **Stato 04/10:** BUG-11, LIM-31.
  - `[x]` Protezione webhook — `on_webhooks_update`, stessa logica
    → **Stato 04/10:** BUG-11, LIM-31.
  - `[x]` Protezione emoji / sticker — `on_guild_emojis_update` +
    `on_guild_stickers_update`. **Soundboard escluso**: limite reale
    della libreria discord.py 2.7 in uso (nessun evento gateway
    dedicato esposto), non una scelta di scope
    → **Stato 04/10:** BUG-11, LIM-31. Correzione al testo: discord.py 2.7.1 **ha** gli eventi soundboard (REVIEW §12).
  - `[x]` Rilevamento mass ban / mass kick — `on_member_ban` diretto;
    per il kick, `on_member_remove` verifica PRIMA nell'audit log se
    si tratta davvero di un'espulsione (altrimenti ogni leave
    volontario alimenterebbe per errore il contatore)
    → **Stato 04/10:** BUG-11, LIM-31.
  - `[x]` Recovery automatico (ricreazione canali/ruoli) — best-effort,
    senza uno snapshot separato persistito: `on_guild_channel_delete`/
    `on_guild_role_delete` ricevono l'oggetto Discord com'era
    nell'ultima cache del client PRIMA della rimozione, quindi
    nome/permessi/posizione sono ancora leggibili al momento della
    ricreazione
    → **Stato 04/10:** ricrea solo canali testuali, senza posizione; le prime 3 cancellazioni non vengono recuperate (REVIEW §12, #30); canali offuscati (LIM-38).
  - `[x]` Whitelist utenti/bot fidati — `trusted_ids`, esenta
    completamente dai controlli (nessuna azione, nessun log)
  - **Rete di sicurezza**: l'autore non viene MAI punito se è il
    proprietario del server (stessa filosofia della rete di sicurezza
    già in AutoMod §6.13, ma invertita: lì è la vittima potenziale ad
    essere protetta, qui l'owner non può mai essere il "nuke" da
    contrastare per errore)
- `[x]` 7.3 **Spam Trap** — completo (solo il ban globale via
  fingerprint resta escluso, per la dipendenza esplicita da §4 sotto)
  → **Stato 04/10:** vedi le voci sotto. BUG-22, BUG-24, BUG-25 corretti il 04/10.
  → **Stato 27/10 (r10, #117 SIC-039):** fino a 5 canali trappola in tutto (`canale_extra_aggiungi|togli` di `/admin-sicurezza spamtrap`); l'indice dei messaggi si pulisce ogni giorno a 30 giorni dal lavoro di retention (PERF-3: prima la pulizia non partiva mai). Da provare su Discord: sequenza del ban e transcript con l'intent dei messaggi acceso (VERIFICA_LIVE).
  → **Stato 11/10 (#59 righe 3.9–3.13, #117):** un solo giro per utente
  (nessun DM, caso o propagazione doppi); trappola e log su canali diversi;
  avvisi su Bannare membri, thread e lettura; transcript con tetto di 40
  messaggi; un appello accolto toglie anche i ban propagati; se la sequenza
  salta la propagazione non resta orfana.
  → **Stato 21/10 (SIC-040, r9):** `/admin-sicurezza spamtrap punizione:` ban (di base,
  sequenza completa), kick (DM prima), timeout di un giorno, solo cancellazione,
  o «decide lo staff» (log con bottoni Ban e Kick persistenti, permesso e
  gerarchia controllati, caso a nome di chi preme).
  - `[x]` `/setup` con selezione canale trappola e canale log — via
    parametri `discord.TextChannel` opzionali (rendono nativamente
    come selettore canale di Discord, non un menù a tendina
    testuale, ma stessa funzione)
  - `[x]` Creazione automatica `#spam-trap` (visibile a everyone, no
    inviti, no webhook) se non selezionato
    → **Stato 04/10:** tetto dei canali non gestito (LIM-36).
  - `[x]` Creazione automatica `#spam-log` (solo administrator) se
    non selezionato
    → **Stato 04/10:** LIM-36.
  - `[x]` Embed di presidio in `#spam-trap`, rosso, in inglese, con
    header grande "DO NOT WRITE IN THIS CHANNEL"
  - `[x]` Embed informativo in `#spam-log`, colore tenue, in inglese
  - `[x]` Sequenza fissa: cattura contenuto → **DM PRIMA del ban** →
    ban con `delete_message_seconds` → purge supplementare → cleanup →
    log
    → **Stato 04/10:** da riprovare con l'intent acceso (BUG-5).
  - `[x]` Cancellazione messaggi 30 giorni (indicizzazione
    `message_id` in DB; nativo copre max 7 giorni, la purge
    supplementare copre 7-30)
    → **Stato 04/10:** la tabella degli indici cresce: la pulizia esiste ma non viene mai chiamata (PERF-3).
  - `[x]` Log con: tag, user ID, data creazione account, data join,
    data ban, codice invito usato, **creatore dell'invito**, contenuto
    che ha fatto scattare la trappola, numero messaggi cancellati per canale
    → **Stato 04/10:** manca la data del ban; la data di ingresso è quasi sempre assente (REVIEW §12); campo oltre 1024 (LIM-20).
  - `[x]` Cleanup webhook creati dall'utente (via audit log)
  - `[x]` Cleanup inviti creati dall'utente (via audit log)
  - `[x]` Ban appeal: DM → thread privato in `#spam-log`, con bottoni
    staff (Unban/Reject/Reply), rate limit 1 appello/24h. Bottoni su
    una `View` NON persistente (timeout 7 giorni) — scelta dichiarata,
    non equivalente ai pannelli persistenti di ticket/vocali: un
    appeal è per natura più breve, non vale la complessità di bottoni
    persistenti per-caso dinamici
    → **Stato 04/10:** i bottoni muoiono a ogni riavvio (LC-5).
  - `[x]` **Transcript HTML** — timestamp, nome+nickname, contenuto
    con escaping rigoroso anti-XSS, allegati immagine rigenerati come
    thumbnail WebP (Pillow, `core/immagini/image_thumbnail.py`), avatar
    dell'utente mostrato una volta per report nell'intestazione. Le
    thumbnail sono incorporate come data URI dentro l'HTML stesso —
    non riospitate da nessuna parte, coerente con "mai riospitare il
    file originale"
    → **Stato 04/10:** da riprovare con l'intent acceso (BUG-5); nessun controllo di peso (LIM-20).
  - `[x]` Opzione ban globale via fingerprint/alt-detection — alternativa (D18, r12): scartata per scelta di NF-21, nessun ban tra server per impronta. Si fanno invece l'avviso allo staff di ogni server quando compare un doppio (`/admin-sicurezza alt elenco`, 4.3) e il ban propagato dello stesso account (7.6); chi banna lo decide una persona. Prima dipendeva
    da §4.2/§4.3 Anti-Alt (raccolta OAuth2 "identify" + IP al momento
    del VERIFY, prima che l'account si comporti male), non costruito.
    Resta bloccato per un motivo strutturale, non solo di tempo: un
    account appena bannato dalla trappola non collaborerebbe mai a un
    flusso OAuth2 dopo il fatto, quindi il fingerprint andrebbe
    comunque raccolto prima, al verify — la stessa dipendenza di
    sempre
    → **Stato 04/10:** in piano con NF-21.
  - `[x]` **Ban globale via propagazione cross-server** — SPEC.md
    §7.6 sotto: NON è il ban globale via fingerprint di cui sopra
    (nessuna euristica su account diversi/alt), ma la propagazione
    reale di un ban Spam Trap sullo STESSO account Discord verso ogni
    altro server aderente. Costruito su richiesta esplicita
    dell'utente, come sostituto concretamente realizzabile oggi
    → **Stato 04/10:** vedi 7.6.
- `[x]` 7.4 Permission Auditor + alert permessi pericolosi —
  `/permission-heatmap` (ruoli con permessi critici + quanti membri
  li possiedono) + DM diretto all'owner quando un membro riceve un
  ruolo con permesso critico
  → **Stato 04/10:** embed oltre 4096 caratteri con molti ruoli (LIM-14).
- `[x]` 7.5 Security Score / health check configurazione server —
  `cogs/security/security_score.py`, comando `/security-score`.
  Modulo SEMPRE GRATUITO (è un check di lettura, non una protezione
  attiva). Punteggio 0-100 (`core.security_logic.
  compute_security_score`, logica pura testata a sé) con pesi scelti
  per inferenza — nessuna formula "ufficiale" esiste per un security
  score di un server Discord: 2FA staff, livello di verifica, quota
  di membri amministratori, Anti-Raid/Anti-Nuke attivi, AutoMod
  attivo — ognuno con un consiglio azionabile in caso di penalità
  → **Stato 04/10:** la risposta è pubblica nel canale (LC-8).
- `[x]` 7.6 **Ban globale via propagazione cross-server** —
  `cogs/security/global_ban.py` (`/global-ban enable|disable|status`),
  richiesto esplicitamente dall'utente come soluzione al gap di 7.3
  sopra. Modulo CANDIDATO PREMIUM.
  → **Stato 04/10:** `/global-ban enable` salta il controllo premium (REVIEW §4).
  → **Stato 11/10 (#117 SIC-044, 046):** due direzioni (invia, ricevi);
  `/admin-sicurezza globalban controlla` (solo il numero di server); la revoca
  (`revoca_ban_propagati`, anche da `/mod-ban unban`) chiude solo le righe
  degli unban riusciti, lascia il ban che un'altra sorgente tiene ancora e
  ferma una propagazione in corso; lo staff (amministratore, moderatore, bot,
  ruolo staff della Spam Trap) del server di arrivo non viene bannato;
  pulizia del registro una volta per giro, con indici.

  **Perché non è "il" ban globale via fingerprint di §4.3**: quello
  risolve un problema diverso — riconoscere che due ACCOUNT DIVERSI
  sono la stessa persona (un alt), cosa che richiede una raccolta
  IP/OAuth2 "identify" fatta al momento del VERIFY, prima che
  l'account si comporti male (§4.2, non costruito). Un account appena
  bannato dalla Spam Trap non collaborerebbe mai a un flusso OAuth2
  dopo il fatto — quella raccolta non potrebbe mai avvenire a ban
  avvenuto, quindi il vero fingerprint resta strutturalmente bloccato
  su §4.2, non solo per mancanza di tempo.

  **Cosa fa invece, concretamente realizzabile oggi**: propaga un ban
  scattato dalla Spam Trap (§7.3) sullo STESSO account Discord (stesso
  user ID, nessuna euristica di somiglianza) verso ogni altro server
  che condivide il bot E ha aderito alla stessa rete — reciprocità
  esplicita: un server che non ha attivato il modulo non riceve mai
  un ban deciso altrove, né i suoi ban vengono propagati. L'opt-in
  riusa l'attivazione modulo già esistente
  (`db.is_module_active_for_guild`/`set_module_active_for_guild` su
  `guild_config`) — nessuna nuova tabella di configurazione, solo un
  log di propagazione (`core/repositories/global_ban_repo.py`,
  `global_ban_log`) per `/global-ban status`. Logica pura di
  decisione isolata in `core/moderazione/global_ban_logic.py`
  (`should_propagate_ban`), stesso pattern di ogni altro modulo di
  questa sezione. Ban con `discord.Object(id=user_id)` (funziona anche
  se l'utente non è mai stato membro del server target — un ban
  preventivo legittimo). Best-effort per server: un `Forbidden`/
  `HTTPException` su UN target (permessi insufficienti, già bannato
  lì) non blocca la propagazione verso gli altri. Integrato nella
  sequenza di ban della Spam Trap (subito dopo il ban reale, prima
  della creazione del case) con un campo aggiuntivo nell'embed di log
  quando la propagazione avviene.

## §8 LOGGING — eventi presenti; log dei messaggi e canali divisi da fare (fase F6)

- `[x]` 8.1 Member join
- `[x]` 8.2 Member leave
- `[x]` 8.3 Member ban / unban
- `[x]` 8.4 Member update — ruoli e nickname, nello stesso evento
  senza uscire in anticipo se solo uno dei due cambia
  → **Stato 27/10:** elenco dei ruoli tagliato a 1000 caratteri (`tests/test_basic_logs_limiti.py`, 60 ruoli).
- `[x]` 8.5 Role create / delete
- `[x]` 8.6 Role **update** (nome, colore, permessi, hoist,
  mentionable) — `cogs/logging/advanced_logs.py`, livello Premium
  (vedi 8.18 sotto)
- `[x]` 8.7 Channel create / delete / update — update copre nome,
  categoria, topic, nsfw, slowmode, posizione; il diff degli
  overwrite di permesso canale-per-canale resta escluso per scelta
  di scope (complessità non richiesta per un log, non un limite
  tecnico)
  → **Stato 27/10:** spostamenti in un solo messaggio, canali offuscati ignorati, e ora anche il diff dei permessi del canale (aggiunti, rimossi, modificati; `tests/test_advanced_logs_router.py`).
- `[x]` 8.8 Invite create / delete / use — "use" risolto con un nuovo
  metodo, `invite_tracker.resolve_join_invite(guild, member_id)`
  (`core/utilita/invite_tracker.py`), non con `find_used_invite()`
  direttamente: quest'ultimo muta la propria cache ad ogni chiamata
  (aggiorna l'istantanea per il prossimo confronto), quindi due
  moduli indipendenti (Spam Trap e il Logging Avanzato) che lo
  chiamassero ciascuno per proprio conto sullo stesso evento di join
  darebbero `None` a chi arriva secondo. `resolve_join_invite()`
  risolve la corsa con un lock + cache per coppia (server, membro):
  la prima chiamata per un dato join fa il lavoro reale, ogni altra
  chiamata per lo stesso join — da qualunque modulo, in qualunque
  ordine (`discord.py` non garantisce un ordine tra i listener di
  Cog diversi sullo stesso evento) — riceve la stessa risposta senza
  un secondo fetch/diff. Spam Trap aggiornato per usare lo stesso
  metodo
  → **Stato 28/10:** ingressi insieme attribuiti bene o «sconosciuto», inviti scaricati solo dove servono (LC-6: `tests/test_invite_tracker.py`, `tests/test_invite_sync_solo_dove_serve.py`).
- `[x]` 8.9 **Voice state**: join / leave / move / mute / deafen —
  "mute"/"deafen" semplificato allo stato EFFETTIVO (server-mute/
  deafen oppure self-mute/self-deafen), non le quattro variabili
  distinte di discord.py, scelta dichiarata per un log leggibile
  → **Stato 27/10:** mute proprio e mute del server sono eventi distinti (`voice_self_mute` e `voice_mute`).
- `[x]` 8.10 Webhook create / update / delete — l'evento gateway
  nativo (`on_webhooks_update`) non distingue le tre azioni né dice
  l'autore: risolto via audit log entro una finestra di tolleranza,
  stesso principio già usato per l'autore in Anti-Nuke (§7.2)
- `[x]` 8.11 Emoji create / delete / update
- `[x]` 8.12 Sticker create / delete / update
- `[x]` 8.13 Soundboard create / delete / update — dagli eventi gateway
  di discord.py 2.7.1 (`on_soundboard_sound_create/update/delete`),
  ascoltati da `cogs/logging/advanced_logs.py`. Il giro periodico
  sull'audit log e il servizio `soundboard_log_service` sono tolti (M 5.7, LIM-31)
- `[x]` 8.14 Thread events — create/delete/update (nome, archiviato,
  bloccato)
- `[x]` 8.15 Server update (impostazioni guild) — nome, icona,
  livello di verifica, canale AFK, canale di sistema, filtro
  contenuti espliciti
- `[x]` 8.16 Message delete / bulk delete / edit — `cogs/logging/message_logs.py`
  (NF-02, issue #73): embed con autore, canale e testo (campi 1024,
  descrizione 4096); cancellazione in blocco = un riepilogo con un
  file `.txt` sotto i 10 MiB; messaggi dei bot, canali, utenti e
  prefissi, ruoli ed espressioni regolari (al massimo 5, solo schemi a
  basso costo: una sola ripetizione senza limite, niente `{n,m}`, al massimo 4 `?`; uno schema che supera 50 ms si disattiva) ignorabili con `/admin-log ignora` (LOG-022, LOG-024, migrazione
  0103); una modifica non si scrive se il testo di prima va ignorato; categorie, thread e bot già ignorati (LOG-021, LOG-023). Fa parte del Logging
  Avanzato (premium). Un messaggio fuori dalla cache di discord.py si
  segnala senza contenuto; la modifica di un messaggio fuori cache non
  si vede
  → **Fatto (r152img, D61, #152):** `core/log/allegati_sicuri.py` + migrazione 0304 (`allegati_copie`, in `data_registry`, 30 giorni): le immagini dei messaggi si copiano a byte intatti (nome casuale, SHA-256, 8 MiB, tipo dai primi byte con elenco chiuso PNG/JPEG/GIF/WEBP, il resto «generico»), in `IYOKAI_ALLEGATI_DIR` (mai dentro la cartella del sito); anteprima solo PNG ricodificato dal processo a parte; sospette non conservate. Il log del cancellato mostra link firmati (7 giorni) e fino a 3 anteprime. Download: `GET /allegato/<token>` del pannello, solo dal sotto-dominio `WEB_ALLEGATI_PUBLIC_URL`, senza cookie, con `attachment`, `nosniff`, CSP `sandbox`. Backup (`file_degli_allegati`), risposte standard dei ticket (`_copie_allegati`) e miniature dello spam trap passano da `copia_ricaricabile` / dalla copia ricodificata; nel database restano solo link del CDN di Discord. Test: `test_allegati_sicuri`, `test_message_logs`, `test_ticket_allegati_sicuri`, `test_backup_messages_logic`, `test_spam_trap_thumbnails`. Da verificare live.
  → **Fatto (r160, D74, #160, prima parte):** `core/log/allegati_tipo_logic.py`: tipo vero dai primi byte (immagini, PDF, audio, video, Office, archivi, eseguibili e script, HTML/SVG, testo, sconosciuto), «travestito» (tipo diverso dal nome o dal content-type, doppia estensione, inversioni di testo), nome pulito e decisione unica `decidi` → `immagine` (strada D62), `scheda` (nome, tipo, peso, SHA-256) o `rifiuta`. Usata da log dei messaggi (`allegati_sicuri.salva`, stati `scheda` e `rifiutata`, nessuna migrazione), backup mirror e copia chat, ricarica chat, risposte standard dei ticket e ModMail (nomi e link). Un file non immagine non si conserva né si rimanda più. **Parte 2a (17/11):** BMP, TIFF, ICO e AVIF ricodificati in PNG dalla sandbox (`immagini_byte_logic`, `FORMATI_SANDBOX`); `core/log/allegati_mostra.py` (copia rifatta o scheda, mai il link all'originale) usato da ModMail (inoltro allo staff), starboard, citazioni dei link ai messaggi, telefono (solo scheda) e ricarica chat (allegato scaduto = scheda). Test: `test_allegati_formati_nuovi`, `test_allegati_mostra`. **Parte 2b (17/11):** `core/immagini/conversioni_worker.py` + `immagini_sandbox.converti` + `core/log/allegati_copia.py` (`copia_sicura`): PDF ricostruito con pypdf, audio Opus/Ogg (10 min), video H.264+AAC/MP4 (2 min, 720p; solo ticket, ModMail e backup), testo `.txt` (256 KiB), tutto nel servizio della sandbox (solo modo A), uscita sotto 9,5 MiB, tetto giornaliero `sandbox_secondi_giorno`; usata da `esamina_allegato`, `allegati_sicuri.salva` (PDF, audio, testo), `allegati_mostra.prepara`, ticket, ModMail e backup; HEIC/HEIF con pillow-heif nel solo worker. Test: `test_conversioni_sandbox`, `test_allegati_copia`. Mancano: PDF come pagine-immagine se la ricostruzione fallisce, ticket/ModMail con copie a 30 giorni, log a nome utente. Test: `test_allegati_tipo_logic`, `test_allegati_sicuri`, `test_message_logs`. Da verificare live.
- `[x]` 8.18 Catalogo log (#119): timeout dati e tolti anche dal menu di Discord (`basic_logs.py`,
  LOG-009); cambio di nome utente, nome visualizzato e avatar (`on_user_update`, LOG-007, LOG-008);
  palchi aperti, modificati, chiusi nel tipo «voce» (`advanced_logs.py`, LOG-013).
  Giro r7: inviti Discord scritti nei messaggi (`message_logs.py`, LOG-005); messaggi fissati e
  tolti, chi scollega o sposta a forza in vocale (`on_audit_log_entry_create`, serve «Visualizzare
  il registro»; Discord unisce gli spostamenti ripetuti dello stesso moderatore e si scrive solo il
  primo; il registro non dice chi è stato spostato, lo dice il log della voce) (LOG-006, LOG-012);
  `/admin-log archivio-canale canale: messaggi:` (fino a 20.000, file sotto i 10 MiB, con i cancellati
  dell'ultima ora tenuti solo in memoria, 100 per canale; serve poter leggere il canale) (LOG-027,
  LOG-030); `/mod-casi caso chat archivio:sì`: archivio degli eventi dei messaggi di un utente
  (3 giorni) dal registro eventi, salvato a ogni sanzione e tenuto con il caso; il TESTO dei messaggi dei canali registrati
  si salva solo cifrato (AES-256-GCM, `LOG_TESTI_KEY`, 7 giorni a scorrimento, scritture a lotti, tetto 20.000 righe per server,
  allegati solo nome, tipo e peso), si copia cifrato nel caso (3 giorni) e si apre solo dalla pagina
  `/server/<id>/moderazione/archivio/<caso>` del pannello (staff con «Gestisci server» o «Modera i membri», riletto a ogni
  richiesta, CSP senza script, nessuna cache); il comando dà il link (LOG-029, D121, D122, 0880, 0900, 0901)
- `[x]` 8.19 Ogni evento acceso o spento (LOG-017): `/admin-log eventi`, un menu con 24 interruttori
  e le scelte rapide «Tutto», «Niente», «Predefinito» (tutto tranne microfono e audio spenti da
  soli); senza scelte tutto acceso come prima. Migrazione 0180 (`log_eventi_spenti`)
- `[x]` 8.20 Rotte e testi dei log (LOG-016, LOG-026, D95): `/admin-log rotta evento: canale:` manda un solo
  evento in un canale di testo suo (torna al gruppo se il canale sparisce); `/admin-log formato evento: testo:
  data:` sostituisce le righe dell'evento con un testo del server (300 caratteri, segnaposto chiusi, mai
  `str.format`). Un solo punto: `core/log/log_personalizza.py`, chiamato da `basic_logs`, `advanced_logs`,
  `message_logs`. Migrazione 0710 (`log_rotte`, `log_formati`). In `/admin-log stato` si vedono rotte e testi.
  Già fatti e ora citati: LOG-001, 002, 003 (messaggi cancellati, modificati, in blocco: `message_logs.py`),
  LOG-004 (nomi dei file e testo degli embed nel cancellato), LOG-014 (`/admin-log canale tipo:`), LOG-015
  (`crea-canali`), LOG-018, 019, 020 (`/admin-log ignora`), LOG-025 (righe vicine in un messaggio, webhook,
  `core/log/log_webhook.py`), LOG-010 e LOG-011 (log di moderazione, M 1.8).
- `[x]` 8.21 Istantanee online (LOG-028, D95): `/admin-log istantanea azione:crea|elenco|revoca`; pagina
  `/istantanea/<segreto>` del pannello (`core/pannello/web_panel_istantanee.py`), solo con l'accesso con Discord e con
  il controllo di chi può vedere a ogni apertura; segreto non salvato (impronta), 5 attive per server, fino a
  7 giorni. Migrazione 0711 (`log_istantanee`, `log_istantanee_righe`).
- `[x]` 8.17 Log eventi unificato multi-indice (BACKLOG.md §3) — ogni
  evento (8.1-8.5, 8.6-8.15 ora costruiti) salvato UNA VOLTA nel DB,
  consultabile da più angolazioni (membro, canale, ruolo, tempo).
  `/logs user`, `/logs channel`, `/logs export` (JSON completo).
  Retention differenziata: 30gg Free, 180gg Premium, pulizia
  giornaliera automatica. **Proiezione su Forum Discord per
  canali/case NON costruita** — decisione esplicita nell'analisi
  (BACKLOG.md §3): "membri" è l'unica dimensione ad alta cardinalità
  che avrebbe fatto esplodere i thread durante un raid, "canali" e
  "case" restano un'estensione futura separata
  → **Stato 27/10:** voci tagliate (LIM-15); `/admin-log cerca utente|canale|ruolo` con filtro «ultimi N giorni».
  → **Stato 28/10 (r12, D48):** fatta la proiezione su forum per canali e casi: `/admin-log vista-forum dimensione:canali|casi forum:#forum`
  (senza forum la vista si spegne; migrazione 0480). Un post per canale (al massimo 200) o per caso; gli eventi con un canale vanno nel post
  del canale, i casi aperti o revocati e gli eventi con un caso nel post del caso. Una coda sola e un lavoratore scrivono piano (1 al secondo,
  500 in coda, oltre si perdono dalla vista ma restano nel database). I membri restano fuori (alta cardinalità). Test: `tests/test_log_forum.py`.
- `[x]` 8.18 Distinzione log semplificato `[Free]` vs completo
  `[Premium]` — due moduli distinti: `cogs/logging/basic_logs.py`
  (`MODULE_LOGGING`, 8.1-8.5, SEMPRE GRATUITO) e
  `cogs/logging/advanced_logs.py` (`MODULE_LOGGING_ADVANCED`,
  8.6-8.15, CANDIDATO PREMIUM). Stesso canale di log configurato una
  volta con `/logs-setup` — è l'attivazione del secondo modulo a
  decidere se gli eventi avanzati iniziano ad arrivarci, non un
  secondo comando di setup
  → **Stato 27/10:** il modulo avanzato controlla il premium (`tests/test_advanced_logs_premium.py`).

## §9 MUSIC — da correggere secondo la decisione D10 (fase F2); comandi ridotti (deliberatamente)

**Stato al 04/10/2026 e disegno deciso (D10).** Leggendo il codice e
wavelink si è visto che oggi **tutti i nodi Lavalink sono collegati con
il bot principale** (`cogs/music/player.py`). I 5 bot musicali usano
quella sessione, quindi Lavalink si presenta a Discord con l'identità
sbagliata: quasi certamente i worker non producono audio (LIM-40). Va
provato live, ma il disegno cambia comunque così:

- un `wavelink.Node` **per ogni bot** e per ogni server Lavalink, con
  identificatore proprio;
- ogni player nasce sul nodo del suo bot (scelta esplicita, mai
  automatica);
- ogni nodo si collega in un task suo, con tentativi limitati;
- un bot per **canale vocale**, non per server;
- Lavalink 4.2.0 o successivo (cifratura vocale DAVE, obbligatoria dal
  01/03/2026) e `wavelink>=3.5.1`;
- i brani locali della radio passano solo dal nodo locale;
- la radio non viene scollegata dai canali vuoti.

Dettaglio e ordine: milestone "F2 — Musica" su GitHub,
`revisione/02-piano/MODIFICHE_ESISTENTE.md` §8.

**Nota storica** (stato prima del 04/10): costruita l'architettura multi-istanza (bot
principale + 5 worker nello stesso processo, instradamento
automatico) e un set di comandi RIDOTTO rispetto allo schema
originale — deliberatamente, su richiesta esplicita dell'utente:
"non voglio filtri audio, non voglio appesantire il bot per niente,
tanto la gente ormai raramente li usa". **Aggiornamento**: l'utente
ha poi chiesto esplicitamente di completare comunque clear, shuffle,
i due loop (traccia/coda) e nowplaying con barra di avanzamento —
fatti in questa sessione. Restano invece **permanentemente
descoperti** (non solo rimandati — richiesta esplicita, mai da
rimettere in lista): search distinta da play, forceskip, remove,
move, seek, lyrics. Filtri audio/DJ-role/voteskip restano scartati
per lo stesso motivo di sempre (9.6/9.7/9.8). Comandi finiti oggi:
play, skip, stop, pause, resume, queue, clear-queue, shuffle, loop
track/queue, nowplaying (con barra), volume (con up/down oltre a
impostare un valore), disconnect, nonstop. **Bug reale trovato e
corretto qui**: il primo tentativo chiamava il nuovo comando
`/clear` — nome già usato da `/clear` di moderation (cancellazione
messaggi) — e un comando slash duplicato fa fallire la
REGISTRAZIONE dell'intero cog, non solo di quel comando;
`core/cog_manager.load_all_cogs` cattura e LOGGA ogni eccezione di
`setup()` per singolo cog senza farla risalire, quindi l'intero
modulo Music si sarebbe disattivato in silenzio, notato solo
rilanciando `scripts/generate_command_list.py` sull'intero albero
comandi reale (il conteggio è sceso da 171 a 153 comandi e la
categoria Music è sparita del tutto) — mai scoperto dai test perché
i test unitari istanziano `MusicCog` da solo, senza mai unire il suo
albero comandi a quello di TUTTI gli altri cog insieme come fa il
bot vero. Rinominato in `/clear-queue`.

**Correzione di comprensione dell'utente su YouTube/Spotify (§9.5)**:
i nodi Lavalink pubblici hanno comunque Spotify (plugin LavaSrc
spesso già presente); è YouTube che su molti nodi pubblici non
funziona più/è spesso rotto — il fallback pinnato sul nodo locale
esisteva finora solo per query Spotify (`is_spotify_query`), non per
YouTube: **nessuna modifica di codice fatta qui**, resta un punto da
eventualmente rivalutare se emergono segnalazioni concrete di
ricerche YouTube vuote sui nodi pubblici, non affrontato in questa
sessione perché non richiesto esplicitamente.

- `[x]` 9.1 Multi-VoiceClient manager (5 applicazioni separate) —
  `core/musica/music_worker_bot.py`, 5 istanze nello stesso processo
  (non 5 processi separati — vedi PROGRESS.md per il perché)
  → **Stato 27/10:** ogni bot ha il suo nodo Lavalink (D10, 9.13); l'audio dei worker resta da provare live.
- `[x]` 9.2 Assegnazione istanza libera per canale (tabella
  `music_sessions`, logica "se bot1 occupato → bot2") —
  `core/musica/music_fleet.py` + `core/repositories/music_session_repo.py`
  → **Stato 27/10:** un bot per canale vocale (`music_sessions` con chiave server+canale, assegnazione atomica); test con due canali dello stesso server.
- `[x]` 9.3 Coda indipendente per canale vocale — ogni `wavelink.
  Player` (uno per worker/server) ha la propria coda, indipendente
  dalle altre per costruzione
  → **Stato 27/10:** ogni canale ha il suo bot e la sua coda (stesso test di 9.2).
- `[x]` 9.4 Comandi: play, skip, stop, pause, resume, queue,
  clear-queue, shuffle, loop track, loop queue, nowplaying (con
  barra di progresso), volume, disconnect. **Limite playlist**:
  `/play` su un
  link a una playlist (es. Spotify) aggiunge al massimo
  `MAX_PLAYLIST_TRACKS` = 750 tracce per singolo link (richiesto
  esplicitamente dall'utente — una playlist enorme non deve poter
  riempire la coda di un server all'infinito in un colpo), il resto
  viene scartato con un avviso esplicito nel messaggio di conferma.
  **Shuffle genuinamente randomico**: `/shuffle` delega direttamente
  a `wavelink.Queue.shuffle()`, che usa `random.shuffle` della
  libreria standard di Python (Fisher-Yates non polarizzato) — non
  un "mix" con pattern nascosti come capita con alcuni bot musicali
  (preoccupazione esplicita dell'utente), verificato leggendo il
  sorgente di wavelink e bloccato con un test di regressione che
  fallirebbe se una futura versione cambiasse questo comportamento.
  **Permanentemente descoperti** (richiesta esplicita dell'utente,
  NON da rimettere in lista in futuro): search distinta da play
  (nemmeno `/music queue cerca:`), forceskip, `/music remove`, move,
  seek, lyrics. (13/10: `/music remove` e `queue cerca` erano stati
  scritti in F2 per errore e sono stati tolti; domanda per l'owner in
  VERIFICA_LIVE.)
  → **Stato 14/10:** sistemati canale diverso (M 8.7), `defer` prima di Lavalink (M 8.16), titolo tagliato (M 8.15). `/music play` accetta anche un file allegato (MUS-009); il bot entra "sordo" (MUS-056). Da verificare live.
- `[x]` 9.5 Sorgenti: YouTube, Spotify (solo risoluzione titolo),
  SoundCloud, URL, file locali — **un nodo wavelink per bot** (D10): il
  bot principale e ogni worker hanno i propri nodi, uno per server in
  `LAVALINK_NODES` (nessun nodo pubblico nel codice) più il nodo
  locale/self-hostato (`LAVALINK_HOST/PORT/PASSWORD`, identificatore
  `iyokai-local-node@<bot>`). La ricerca gira sul nodo del bot che
  suonerà (`MusicCog._cerca`): testo libero → sempre `ytmsearch:`;
  URL http(s) solo se `core.safe_http.url_e_sicuro` li ammette (niente
  reti interne); URI `spotify:` passano così come sono (servono
  LavaSrc sul nodo, che oggi non è attivo: senza risultati si ritenta
  una volta sul nodo locale se c'è); `local:`, percorsi e `file:` sono
  rifiutati (`classify_query`). **File locali** solo per la radio
  condivisa (`/owner radio add-local`), instradati al nodo locale
  (Lavalink >= 4.2.0, `LAVALINK_LOCAL_ROOT`); i nodi pubblici non
  hanno accesso al filesystem della macchina
  → **Stato 27/10:** la ricerca gira sul nodo del bot che suona (LIM-42); `local:` rifiutato per gli utenti e testo sempre `ytmsearch:` (LIM-43, BUG-10). Opzioni r10: `solo-siti-conosciuti` (MUS-064) e `parole-vietate` (MUS-062) in `/admin-musica impostazioni`.
  → **Stato 10/11 (#126 B1, D73):** registro delle fonti in `core/musica/music_sources.py` (classificatore dei link brano/album/playlist/artista, stato accesa/chiavi/pausa, circuito: 8 s, al massimo 2 ripieghi, 3 errori di fila o 2 errori 401/403/429 in 60 s = pausa di 10 minuti con una sola prova). Spotify e Apple Music: solo metadati (LavaSrc), audio da un'altra fonte; se il bot non vede le chiavi nel suo .env prova lo stesso e decide Lavalink (errore = circuito); Yandex/Tidal senza chiavi restano spente. I messaggi «fonte non disponibile» sono in it/en-US (lingua dell'utente). `application.yml` di Lavalink generato da `scripts/genera_lavalink_yml.py` (solo segnaposto `${VAR}`). `/owner radio fonti` mostra lo stato (chiavi solo sì/no). 
  → **Stato 10/11 (#126 B2, D73):** opzione `fonte` di `/music play` (6 scelte fisse: YouTube, SoundCloud, Spotify, Apple Music, Deezer, Tidal; un link vince sempre; fonte spenta = messaggio nascosto prima del defer) e fonte preferita del server `music_default_search` (D16: `SETTINGS_SCHEMA`, scheda «music» in `SCHEDE`, `/admin-musica impostazioni ricerca-predefinita`; «automatica» = YouTube, poi SoundCloud). Deezer (accesa di base): solo metadati dall'API pubblica, mai chiave di decifrazione né cookie; link a brano, album, playlist (fino a 10 brani) e artista; si cerca per ISRC, poi per titolo e artista, su un'altra fonte; l'audio non passa da Deezer. Il link Deezer non va mai a Lavalink. `application.yml` generato: sezioni `tidal` e `yandexmusic` con soli `${TIDAL_TOKEN}` e `${YANDEX_MUSIC_TOKEN}`, Yandex spenta di base. Non fatto in B2: `music_sources_off` e `music_country` per server, avviso scadenza del token Apple (14 giorni), solo-audio (MUS-016).
  → **Stato 16/11 (#126 B3 «coda»):** sotto-gruppo `/music coda` (`cerca`, `salta`, `pulisci`; `/music` passa a 20 figli). MUS-035 `cerca testo:` (1-100, senza maiuscole e accenti, al massimo 10 righe, risposta nascosta). MUS-030 `salta da: a: utente:` (serve almeno un'opzione, solo «Gestisci server»; toglie senza `await` tra lettura e riscrittura). MUS-027 `pulisci` toglie i brani di chi non e' nel canale vocale del player (solo «Gestisci server»; la pulizia automatica all'uscita NON c'e': domanda all'owner). MUS-037 impostazione `music_queue_mode` (`normale`/`equa`, D16: `SETTINGS_SCHEMA`, scheda «music», `/admin-musica impostazioni coda:`): in `equa`, dopo ogni aggiunta in fondo la coda va a giro tra gli utenti (`fair_order`). MUS-038 `/music shuffle resta:` accende/spegne `player.mescola_fisso` (in memoria, non nel database): ogni brano nuovo in fondo entra a caso; con il mescola fisso la coda equa non riordina; `/music queue` mostra una riga di piede. Nessuna migrazione.
  → **Stato 18/11 (#126 r5mus):** MUS-010 `/music radio nome:` cerca stazioni su radio-browser.info (`core/musica/music_radio_mondo.py`, `core/musica/music_mondo_view.py`, `cogs/music/mondo.py`; solo `safe_get` e `url_e_sicuro`, 10 per pagina, al massimo 10 pagine, memoria di 5 minuti, pausa di 3 s per utente; D97).
  → **Stato 18/11 (#126 r5mus):** MUS-014 `/music genere` (menu dei generi, poi delle playlist; al massimo 25 e 25) e `/owner radio genere aggiungi|togli|elenco` (tabella `music_genere_playlist`, migrazione 0730, tetti 25 generi, 25 per genere, 200 in tutto; solo link https di playlist o album di una fonte nota e `url_e_sicuro`; `core/musica/music_generi_logic.py`, `core/repositories/music_generi_repo.py`).
  → **Stato 18/11 (#126 r5mus):** MUS-065 jukebox: `/admin-musica impostazioni prezzo-jukebox:` (0 = spento, base; massimo 100.000 monete per richiesta). In `MusicCog.accoda` l'addebito (`spend_coins_in` + `deposit_in` nella stessa transazione) avviene prima della ricerca e va alla cassa del server; se il brano non entra in coda, per errore o comando annullato, `rimborsa` rimette le monete (`core/musica/music_jukebox_logic.py`, `core/repositories/music_jukebox_repo.py`).
  → **Stato 18/11 (#126 r5mus):** MUS-019 `/fun indovina-canzone giri: ferma:` (`cogs/music/indovina.py`, `core/musica/music_indovina_logic.py`): estratti di 15 s dei brani della playlist dell'owner (i file locali sono esclusi), 30 s per rispondere nel canale, risposte normalizzate, 1 punto al primo, al massimo 10 giri e 5 tentativi a persona per giro, punti non salvati, una partita per server (pausa di 60 s tra due) e al massimo 5 nel bot. Durante la partita `nowplaying`, `queue`, `history`, annunci, riserva e coda salvata non rivelano i titoli.
  → **Stato 21/11 (#126 r6mus):** coda (`cogs/music/controllo.py`): `/music coda togli|ultimo|miei|sposta|cima|subito` (MUS-024, 025, 026, 028, 022, 023); chi non è DJ, staff o solo nel canale tocca solo i propri brani, `subito` solo i privilegiati. Posizione (MUS-033, 034): `/music brano ricomincia|vai-a` (`core/music_dj_logic.parse_posizione`, `player.seek`). Ricerca con scelta (MUS-013): `/music brano cerca`, menu di 10 in `core/musica/music_cerca_view.py`, 60 s, solo di chi cerca (D102).
  → **Stato 21/11 (#126 r6mus):** MUS-051 modalità DJ (`/admin-musica impostazioni modalita-dj ruolo-dj`, un solo controllo: `MusicCog._controlli_base(dj=True)`, regola in `core/musica/music_dj_logic.py`) e MUS-052 voto per saltare (`voto-salto`, di base 50%, un voto a persona, solo nel canale). MUS-053 pausa a canale vuoto e MUS-061 titolo come stato dei bot della flotta (mai del principale, un cambio ogni 15 s): `cogs/music/eventi.py`, `core/musica/music_stato_logic.py`.
  → **Stato 21/11 (#126 r6mus):** MUS-046 testi da LRCLIB (`core/musica/music_lyrics_logic.py`, LIM-60): `/music brano testo` e `/music brano karaoke` (uno per server, una modifica ogni 2,5 s al massimo, fino a 14 minuti). Nessuna migrazione.
  → **Stato 23/11 (#126 r7mus):** MUS-018 cartella di brani dell'owner (D111, D115): `MUSICA_CARTELLA_OWNER` (o `MAIN_RADIO_LOCAL_FOLDER`), scansione ogni 5 minuti e `/owner radio cartella elenco|aggiorna|anteprime-si|anteprime-no` (`cogs/music/cartella.py`, `core/musica/music_cartella_logic.py`: solo estensioni audio, mai file nascosti, link simbolici solo se il percorso vero resta dentro la cartella, tetti di 500 file, 300 MiB per file e 20 GiB, 3 livelli). Tabelle `music_cartella_brani` e `music_owner_impostazioni` (migrazione 0731). Gli utenti usano `/music coda anteprime brano:` (id dal menu o titolo, mai un percorso): il brano e' letto dal nodo locale e ripulito (`core/musica/music_anteprime_logic.py`: niente percorso, nome del file, copertina; sorgente `local` verificata), e non entra mai in playlist salvate o file.
  → **Stato 23/11 (#126 r7mus):** MUS-015 paese delle ricerche (D111, D115): `core/musica/music_paese_logic.py`; di base nessun limite; paese globale dell'owner `/owner radio paese codice:` (tabella `music_owner_impostazioni`, `cogs/music/paese.py`) e filtro del server `/admin-musica impostazioni paese:` (chiave `music_search_country`, «-» lo toglie; il server vince sul globale). In `MusicCog._play_nel_canale` si scartano solo i brani che la fonte dichiara non ascoltabili nel paese (`pluginInfo`: availableMarkets e simili; Deezer: `available_countries`, prima di cercare altrove); senza dato il brano passa (YouTube e Spotify non lo dicono al bot: D115). **r4web (D127, D131):** anche Spotify, con `core/musica/music_spotify_mercati.py` (se `SPOTIFY_CLIENT_ID` e `SPOTIFY_CLIENT_SECRET` stanno anche nell'.env del bot e il server ha un paese: `available_markets` dalla Web API, una richiesta per 50 brani, cache di un giorno, pausa al 429, 2.000 richieste al giorno; agganciato in `cogs/music/player.py`). Test: `tests/test_music_spotify_mercati.py`.
  → **Stato 23/11 (#126 r7mus):** MUS-017 video lunghi (D111, D115): un video oltre 8 ore e' rifiutato (`core/music_capitoli_logic.video_troppo_lungo`, in `/music play` e nelle playlist). Dopo un brano singolo YouTube tra 10 minuti e 8 ore, un task a parte cerca l'elenco con gli orari (capitoli di Lavalink in `pluginInfo.chapters`, poi la descrizione con `YOUTUBE_API_KEY`, `core/musica/music_capitoli_fonti.py`) e propone con due bottoni (solo a chi ha messo il video) di usarlo. Analizzatore `analizza_elenco` (0:00, 00:00, 1:02:03, separatori diversi, orario in fondo alla riga, tetto 100 voci, minimo 3). Le voci sono lo stesso video con inizio e fine (`core/musica/music_capitoli_player.py`: `PlayerCapitoli.play` passa `start` e `end` a Lavalink; posizione e `seek` relativi al brano). Il video non si scarica e non si taglia.
- `[✗]` 9.6 Filtri audio (bassboost, nightcore, vaporwave, 8D) —
  scartato su richiesta esplicita dell'utente, non un limite tecnico
- `[✗]` 9.7 DJ role — scartato, stesso motivo di 9.6
- `[✗]` 9.8 Voteskip — scartato, stesso motivo di 9.6
- `[x]` 9.9 Auto-leave a canale vuoto — `core/music_fleet.
  handle_inactive_player()`, agganciato identicamente su tutti e 6 i
  bot (main + 5 worker). Il timeout (300s di default) è gestito
  internamente da wavelink/Lavalink; qui solo la reazione:
  disconnette e libera il worker nella flotta
  → **Stato 04/10:** Correzione al testo: la disconnessione avviene dopo 300 secondi, non subito.
- `[x]` 9.10 Modalità 24/7 con cap istanze concorrenti — `/nonstop
  on|off` (loop continuo sulla coda del worker attivo) fatto; il cap
  di 5 istanze (TOTAL_WORKERS) resta un vincolo dell'infrastruttura
  (5 token bot worker configurati), non un numero arbitrario da poter
  cambiare via comando — chiarito esplicitamente dall'utente. "Gestito"
  ora significa: `/play` assegna solo un worker EFFETTIVAMENTE
  invitato in quel server (mai uno assente, corretto un bug reale che
  avrebbe altrimenti occupato per sempre uno slot inutilizzabile), e
  quando nessuna istanza è disponibile il messaggio distingue i due
  casi reali — questo server non ha ancora invitato tutte le 5
  istanze (link d'invito generati al volo, mostrati solo a chi ha
  `manage_guild`, un non-admin viene invitato a chiedere all'admin) o
  tutte e 5 sono già presenti ma occupate altrove in questo momento
  (serve un'estensione del limite GLOBALE, indirizzato ad aprire un
  ticket nel server ufficiale iYokai — nessun link fabbricato, il
  server è già raggiungibile pubblicamente)
  → **Stato 27/10:** `/music nonstop on` mette il loop; con premium segna il player e spegne il controllo del canale vuoto: resta anche se tutti escono (LIM-44, D30; anche per memory guard e `handle_inactive_player`). Senza premium esce a canale vuoto.
- `[x]` 9.11 Stream 24/7 con musica di proprietà (D30 confermata 28/10: solo `/owner radio` la governa; istanze oltre 5 con `MUSIC_TOKEN_6..20`, test_music_istanze_dinamiche) (singolo decoder
  condiviso) — `/nonstop-main add-track|add-local|remove-track|
  list-tracks|start|stop`. "Condiviso" ottenuto con un orologio
  logico (`core/musica/main_radio_logic.py`): non un unico decode audio
  fisicamente multicast a più canali (impossibile con l'architettura
  Lavalink — ogni bot ha la propria connessione voce), ma ogni
  server che entra calcola dove dovrebbe essere la riproduzione ORA
  (stessa traccia, stessa posizione, in base al tempo reale
  trascorso) e joina seekando esattamente lì — stesso risultato
  percepito dall'ascoltatore: tutti sentono la stessa cosa nello
  stesso punto. Verificato con un test end-to-end: un secondo server
  che entra 90 secondi dopo riceve la posizione corretta, non
  riparte da zero
  → **Stato 27/10:** file locali dal nodo locale (BUG-10), radio che resta in canale vuoto (LIM-44), avvio automatico (#45).
- `[x]` 9.12 Backend Lavalink — l'intero cog si basa su Lavalink via
  wavelink, nodi pubblici in cascata + nodo locale (vedi PROGRESS.md)
  → **Stato 27/10:** nodi in task separati con tentativi limitati (LIM-41), versione minima controllata (LIM-54, 9.14).

- `[x]` 9.13 Un nodo wavelink per ogni bot per ogni server Lavalink,
  con scelta esplicita del nodo (D10, LIM-40, LIM-42)
- `[x]` 9.14 Controllo della versione di Lavalink all'avvio (4.2.0 o
  successiva) e nodi pubblici solo da `.env` (LIM-54)
- `[x]` 9.15 Cartella `deploy/lavalink/` con `docker-compose.yml`,
  `application.yml` e guida (#47, #48)
- `[x]` 9.16 Radio che parte da sola quando il bot principale entra in
  un canale vocale (#45)
- `[x]` 9.17 Canale richieste con messaggio "player" e bottoni, playlist
  salvate degli utenti (§23, NF-19)
  → **Stato 14/10:** 9.13–9.16 fatte in F2 (#64, #45, #47, #48); 9.17 vedi 23.1. Da verificare live.

## §10 ALERTS & SOCIAL — presente, con limiti di quota da correggere (fase F1)

- `[x]` 10.1 Twitch live — via polling Twitch Helix "Get Streams"
  (non EventSub webhook, vedi nota tecnica sotto). Testato con
  credenziali fittizie su richiesta esplicita dell'utente (server
  locale finto che imita l'API reale); funzionerà con le sue
  credenziali vere una volta registrate su dev.twitch.tv
  → **Stato 27/10:** blocchi da 100 e `first` (LIM-46), modulo spento = nessuna richiesta (LC-7, #67 11.2/11.3/11.4). Filtri r10: pausa, parole del titolo, giochi, pausa minima (`/admin-moduli alert opzioni`, #129).
- `[x]` 10.2 Twitch offline — stesso meccanismo di 10.1
  → **Stato 27/10:** LIM-46 e LC-7 risolti (#67).
- `[x]` 10.3 YouTube nuovo video — via il feed Atom nativo di YouTube
  (`youtube.com/feeds/videos.xml?channel_id=...`), nessuna chiave API
  → **Stato 27/10:** LC-7 risolto; l'ultimo elemento sparito non ripubblica tutto (data ricordata, M 11.5).
- `[x]` 10.4 YouTube live — via il feed RSS del canale (ID dei video
  recenti, nessuna quota) e una `videos.list` della YouTube Data API v3 per
  gruppo di 50 ID, guardando `liveBroadcastContent` (D5; `search.list`
  costava 100 unita' per canale, BUG-16). Come
  Twitch (§10.1/§10.2), env-gated: `YOUTUBE_API_KEY` opzionale,
  `core/alert/youtube_watcher.py` resta inattivo finché non è configurata,
  nessun fallimento all'avvio. Intervallo di controllo più lungo di
  Twitch apposta (300s contro 90s): questo endpoint costa 100 unità
  di quota PER CANALE sottoscritto su una quota giornaliera gratuita
  di 10.000, la stessa ragione per cui questa voce era stata rimandata
  — chi la abilita deve gestire la propria quota. `/alerts
  add-youtube-live` crea la sottoscrizione (prefisso `YT-` in
  `/alerts list`/`/alerts remove`) anche senza la chiave configurata
  (resta semplicemente inattiva, un avviso lo dice chiaramente),
  così non va ripetuta quando l'owner del bot la aggiunge in seguito
  → **Stato 27/10:** D5 in codice: feed RSS + una `videos.list` ogni 50 ID (11.1).
- `[x]` 10.5 TikTok nuovi video — scartato: nessuna API ufficiale
  gratuita per leggere le pubblicazioni di terzi, solo scraping
  fragile. Confermato dall'utente come vincolo accettato, non un
  limite di sforzo
  → **Stato 04/10:** nessuna API gratuita. Alternativa pianificata (D14, NF-32): feed "ponte" e webhook in ingresso, più chiave a pagamento facoltativa.
  → **Stato 28/10 (r12, alternativa D18):** nessuna API ufficiale gratuita, quindi la strada regolare è il feed «ponte»:
  l'admin sceglie un servizio terzo che trasforma il profilo in RSS (istanza propria di RSSHub o servizio a pagamento) e lo
  collega con `/admin-moduli alert feed`, oppure usa un webhook in ingresso (`/admin-moduli alert webhook`). `/admin-moduli alert feed` rifiuta
  l'indirizzo di una pagina TikTok, Instagram o X (non è un feed) e rimanda a `/admin-moduli alert guida-social`. Il bot non
  tiene chiavi di servizi terzi. Test: `tests/test_feed_alerts_behavior.py` (profilo social), `tests/test_alert_opzioni_cog.py` (guida).
- `[x]` 10.6 Instagram — nessuna API permette di monitorare account
  di terzi. Scartato, vedi audit di fattibilità
  → **Stato 04/10:** alternativa pianificata (D14, NF-32).
  → **Stato 14/10 (NF-32, #103):** fatto con le alternative regolari.
  `/admin-moduli alert guida-social` spiega TikTok, Instagram e X (feed
  «ponte» RSS e webhook in ingresso, chiave a pagamento facoltativa).
  `/admin-moduli alert kick` (`KK-<id>`, 0121, tetto 25 per server come
  Twitch e YouTube) con `core/alert/kick_watcher.py` (API pubblica,
  `KICK_CLIENT_ID/SECRET`). `/admin-moduli alert ruolo-live` + campo
  `membro` di `/admin-moduli alert opzioni`: il ruolo «in diretta» si dà a
  inizio diretta e si toglie alla fine (Twitch, YouTube, Kick).
  `/admin-moduli alert opzioni` (#129): ruolo da avvisare (solo se
  menzionabile o se chi configura può pingare), bottone «Guarda»,
  messaggio di fine sì/no, avviso cancellato a fine diretta,
  pubblicazione nei canali annunci; segnaposto `{game}` per Twitch e Kick.
  → **Stato 28/10 (r12, alternativa D18, vale anche per 10.5 e 10.13):** nessuna API ufficiale gratuita, quindi la strada regolare è il feed «ponte»:
  l'admin sceglie un servizio terzo che trasforma il profilo in RSS (istanza propria di RSSHub o servizio a pagamento) e lo
  collega con `/admin-moduli alert feed`, oppure usa un webhook in ingresso (`/admin-moduli alert webhook`). `/admin-moduli alert feed` rifiuta
  l'indirizzo di una pagina TikTok, Instagram o X (non è un feed) e rimanda a `/admin-moduli alert guida-social`. Il bot non
  tiene chiavi di servizi terzi. Test: `tests/test_feed_alerts_behavior.py` (profilo social), `tests/test_alert_opzioni_cog.py` (guida).
- `[x]` 10.7 Reddit — via il feed RSS nativo di Reddit
  (`reddit.com/r/nome/new/.rss`), nessuna chiave API
  → **Stato 27/10:** LC-7 e REVIEW §4 risolti (11.4, 11.5).
- `[x]` 10.8 Custom RSS / webhook — la parte RSS è fatta (`/alerts
  add`, qualsiasi URL RSS/Atom). La parte "webhook" è fatta come
  endpoint proprio (non EventSub/PubSubHubbub, vedi Nota tecnica
  sotto): `/alerts webhook-create` crea un URL segreto
  (`/webhook/<token>`, token opaco da 32 byte, mostrato una sola
  volta e non più recuperabile — stesso modello dei webhook in
  ricezione di Discord/Slack/GitHub); un server HTTP dedicato
  (`core/web/custom_webhook_server.py`, aiohttp, parte solo se esiste già
  almeno un webhook configurato — SEC-14 — indirizzo/porta
  configurabili via `WEB_BIND_HOST`/`ALERTS_WEBHOOK_PORT/PUBLIC_BASE_URL`,
  limite di richieste per token in finestra mobile)
  riceve richieste POST con un corpo JSON (`title`/`message` o
  `content`/`text`, `url` o `link`, troncati rispettivamente a
  256/1500/500 caratteri) e pubblica nel canale scelto usando lo
  stesso sistema di template di 10.9. `/alerts list` mostra il
  webhook (`WH-<id>`) senza mai il token; `/alerts remove WH-<id>`
  lo elimina
  → **Stato 27/10:** LC-7 risolto; tetto di 25 feed per server (LIM-16, 11.8); `canale.send` protetto (11.10). Il token dei webhook in chiaro (11.11) resta in F5.
- `[x]` 10.9 Messaggi personalizzabili per ogni alert — placeholder
  `{label}` `{title}` `{link}` nel template (RSS), `{label}` `{title}`
  `{login}` (Twitch)
  → **Stato 27/10:** modello di messaggio anche per Twitch e YouTube (`render_template`, 11.6).
- `[x]` 10.13 X/Twitter — **voce nuova**, non nello schema originale,
  aggiunta su richiesta esplicita dell'utente. Scartata: la lettura
  via API richiede un abbonamento a pagamento nel tier utile (il
  tier gratuito non permette di leggere i post di terzi in modo
  utilizzabile per il monitoraggio). Nessuna alternativa gratuita
  affidabile nota (i bridge non ufficiali tipo Nitter sono instabili
  e spesso bloccati da X). Confermato dall'utente come vincolo
  accettato
  → **Stato 04/10:** alternativa pianificata (D14, NF-32).
  → **Stato 28/10 (r12):** alternativa regolare come 10.6 (feed «ponte» o webhook; `/admin-moduli alert guida-social`).

**Nota tecnica, vale per Twitch/YouTube/Reddit/RSS**: lo schema
originale chiedeva EventSub (Twitch) e PubSubHubbub (YouTube),
entrambi webhook PUSH — richiedono un endpoint HTTPS pubblico
raggiungibile da Twitch/Google, che questo bot non ha (nessun server
web, solo un client Gateway Discord). Aggiungerlo significherebbe
dominio, certificato TLS, apertura di una porta sulla VM — un cambio
di infrastruttura, non solo di codice. Sostituito con **polling**
periodico (`core/alert/feed_watcher.py` ogni 5 minuti, `core/twitch_
watcher.py` ogni 90s), che raggiunge lo stesso risultato per
l'utente finale senza cambiare il deployment.

**Nota tecnica separata, riguarda solo 10.8 "webhook custom"**: qui
non serve integrarsi con un protocollo esterno specifico
(EventSub/PubSubHubbub sono legati a Twitch/Google, non generici) —
serve solo un endpoint HTTP generico *nostro*, dove chiunque (n8n,
Zapier, IFTTT, un piccolo script) può inviare un POST. Per questo il
vincolo di infrastruttura sopra non si applica allo stesso modo:
serve comunque una porta aperta sulla VM (già presente e riusata
dal server OAuth2 di §11.11, porta diversa per evitare collisioni),
ma non un dominio/TLS/certificazione con un servizio terzo — chi usa
il webhook porta il proprio URL pubblico se vuole esporlo dietro un
reverse proxy (`ALERTS_WEBHOOK_PUBLIC_BASE_URL`), altrimenti il
token va usato con l'IP diretto della VM.

## §11 BACKUP SYSTEM — da rifare secondo la decisione D8 (fase F3)

**Stato al 04/10/2026.** Il disegno originale non può più funzionare:
Discord ha tolto ai bot la possibilità di creare server (luglio 2025) e
discord.py 2.6 segna deprecati `create_guild` e `Guild.delete`. Senza
il server creato dal Creator non nasce la coppia main→backup, e senza
coppia non partono mirror, snapshot dei membri, `/restore-users` e
`/promuovi-backup`. Il token del Creator è ancora obbligatorio
all'avvio (LIM-39).

**Disegno nuovo (D8, seconda versione): il server lo crea un admin, il
Creator lo porta e lo tiene allo stato corrente.**

1. Un admin **crea il server di backup** (anche da un link "modello di
   server" generato dal bot con `Guild.create_template`).
2. Invita lì **iYokai Creator** e il bot principale, poi lancia il
   comando di collegamento con il codice generato nel server principale.
3. Il Creator copia ruoli, canali, permessi, emoji, sticker e suoni, e
   i messaggi **in ordine cronologico** tramite webhook, uno dopo
   l'altro (discord.py aspetta da solo quando interviene il rate limit,
   quindi l'ordine resta giusto).
4. Poi tiene il server aggiornato: mirror dei messaggi nuovi e
   controllo periodico delle differenze.
5. Snapshot settimanale dei membri, `/restore-users` e promozione
   lavorano su quella coppia.

Il lavoro pesante gira sul token del Creator, così non consuma i limiti
di frequenza del bot principale né di iYokai Mod (D15).

**Limiti di Discord che restano veri:** un bot non può entrare da solo
in un server (serve il clic di un umano sull'invito); `guilds.join`
funziona solo per chi ha dato il consenso prima; i token degli utenti
durano circa 7 giorni e vanno rinnovati; al massimo 15 webhook per
canale.

**Cosa viene tolto:** la creazione del server da parte del bot, il
passaggio di proprietà, la cancellazione dei server, la coda con i "10
posti", la pulizia dei server orfani (già disattivata il 04/10 in
`fba882e`). I bug BUG-26, BUG-28 e BUG-29 riguardavano quel flusso:
superati. **iYokai Creator e `YOKAI_CREATOR_TOKEN` restano.**

- `[x]` 11.1 Snapshot del server salvato come dati nel database, con
  più copie datate per server (D8, LIM-39): `/admin-backup salva` e `lista`,
  tabella `backup_strutture` (0191), vedi 11.15
- `[x]` 11.2 Collegamento di un server creato a mano: `/admin-backup
  crea` genera il codice (24 ore, monouso, salvato come impronta) e, a
  richiesta, il link "modello" (`Guild.create_template`); `/admin-backup
  collega` lo usa nel server nuovo (`core/backup/backup_link_logic.py`); la copia
  gira sul client del Creator; nessuna cessione di proprietà (D8); copia
  anche gli ultimi 50 messaggi per canale con il webhook, uno alla volta
  (`core/backup/backup_messages_logic.py`; prova live: ordine e tempi)
- `[x]` 11.3 Clonazione ruoli + permessi — `clone_roles()` in
  `core/backup/backup_clone_logic.py`: salta @everyone ma ne applica i
  permessi, salta i ruoli "managed", riusa per nome quelli già presenti
  (modello) e imposta le posizioni alla fine (gerarchia: prova live)
- `[x]` 11.4 Clonazione categorie + canali — `clone_categories_and_
  channels()`: categorie prima dei canali, permessi rimappati. Copia anche
  forum (con etichette) e stage. Riusa per tipo e nome canali e categorie già
  presenti, cambiando solo i campi diversi; un canale spostato di categoria si
  sposta, non si duplica. Qualità audio limitata a quella
  del server di destinazione (LIM-28); canali `___hidden___` saltati e
  contati (LIM-38)
- `[x]` 11.5 Clonazione emoji — `clone_emoji()`, con controllo dei
  limiti del server di destinazione (`e502c1f`). Senza essere
  proprietario serve il permesso `CREATE_GUILD_EXPRESSIONS`: senza, non prova e
  lo dice nel riepilogo. Niente doppioni per nome; il limite conta i presenti
- `[x]` 11.6 Clonazione sticker — `clone_stickers()`, come 11.5
- `[x]` 11.7 Clonazione soundboard — `clone_soundboard()`, come 11.5; tetto per
  boost della destinazione: 8, 24, 36, 48
- `[x]` 11.8 Clonazione webhook — `clone_webhooks()`: nome e canale
  rimappato, con l'immagine se si scarica (l'URL non è copiabile). Al massimo 14
  per canale: uno dei 15 resta per il mirror (LIM-28)
- `[x]` 11.9 Mirror messaggi in tempo reale via webhook con identità
  utente (coda per canale in ordine, un invio alla volta, 5 messaggi ogni 5
  secondi senza scarto, allegati come file fino a 10 MiB, messaggi di sistema
  esclusi) —
  `core/backup/backup_mirror_logic.py`, `core/backup/backup_mirror_dispatch.py`,
  `cogs/utility/backup_mirror.py`. SEC-22 corretto (`690a5b6`). Da
  riprovare con l'intent acceso (BUG-5); il nome del mittente non
  contiene "discord" né "clyde" (LIM-27); il webhook "iYokai Mirror" si
  riusa se esiste. Raggiungibile dopo 11.2
- `[x]` 11.10 User backup: snapshot periodico (settimanale) dei
  verificati non bannati/kickati — `core/backup/backup_snapshot_logic.py`,
  `core/backup/backup_snapshot_worker.py`. Il worker ora parte (BUG-19,
  `fba882e`), ma non trova coppie finché non c'è 11.2
- `[x]` 11.11 Restore massivo utenti via OAuth2 `guilds.join` — token
  cifrati AES-256-GCM (`core/web/oauth_crypto.py`), tre modalità per
  server (`/configura-restore`), conservazione diversa per uscita,
  kick e ban. Corretti il 04/10: link valido 7 giorni e legato al
  destinatario (BUG-21, SEC-19, `8590e89`); ruolo verificato
  controllato (`67e5771`). Fatti (M 12.10, 12.11, 12.13, 12.15): token
  rinnovati con il refresh token (LIM-37); attesa del `Retry-After` sui
  429, pausa tra i DM, conteggi dopo l'esito, riepilogo nel canale se la
  risposta è scaduta (LIM-7); coppia storica dopo la promozione (BUG-34);
  chiave ruotabile con prefisso di versione, cifrato legato a server e
  utente, riga rovinata saltata (LIM-52, SEC-16). Fatti il 15/10 (M 12.12,
  12.14): a fine verifica, in un server con backup, bottoni «Sì, avvisami /
  No» (tabella `restore_consensi`; bottoni persistenti, anche nel DM e dopo
  un riavvio) e, in modalità "OAuth alla verifica", il
  link OAuth di solo consenso; il restore manda DM solo a chi ha accettato
  o ha già un token
- `[x]` 11.12 Comandi del gruppo `/admin-backup` (D25, 15/10: il blocco intero
  esce da `/admin`; D60: nome per ruolo): `main`, `crea`, `collega`, `promuovi`, `ripristino modo`,
  `ripristino utenti`. Ogni uso finisce nel registro (`/admin-backup registro`,
  365 giorni, BKP-019); `/founder backup permessi` sceglie fra tre livelli chi crea
  e chi carica (BKP-018, predefinito: gli admin creano, solo l'owner carica)
- `[x]` 11.13 Promozione del backup a nuovo main — `/admin-backup promuovi`, con lo
  stesso livello di `/admin-backup carica`; il mirror si toglie dal vecchio main; la
  coppia storica resta per `/admin-backup ripristino utenti` (BUG-34, M 12.13)
- `[x]` 11.14 Il Creator non crea, non cede e non cancella server: entra nel
  server creato dall'admin e lo porta allo stato corrente, messaggi in
  ordine compresi (D8, M 12.1/12.2). Gli allegati tornano come file entro
  10 MiB per messaggio e i fissati si rifissano (BKP-013/016, 15/10)
- `[x]` 11.18 Cancella prima canali e ruoli già presenti (BKP-004, D133, 24/11, `core/backup/backup_pulizia_logic.py`, `ScegliPartiView`/`ConfermaPuliziaView`): due scelte separate nel menu delle parti, spente di base e visibili solo al proprietario del server (ricontrollato al clic e all'esecuzione). Conferma in due passi con i numeri. Mai: @everyone, ruoli gestiti, ruoli pari o sopra il bot, il canale del lavoro e il suo genitore, canali richiesti dalla community. A gruppi di 5 con pausa, motivo ≤ 512, nel registro del server; si ferma e non carica se la cancellazione si interrompe.
- `[x]` 11.17 Aggiornamento continuo del server di backup (D8): ogni 6 ore il
  Creator riallinea **una coppia per giro** dentro `backup_queue_worker`
  (`ALLINEAMENTO_ORE`): ruoli con colore e ordine, canali con permessi,
  espressioni, webhook, mirror dei canali nuovi. Non cancella mai nulla e non
  ricopia i messaggi (`popola_server_backup(con_messaggi=False)`). Ora ed esito
  dell'ultimo giro in `/admin-backup stato` (colonne di `backup_pairs`, 0320)
- `[x]` 11.15 Copie datate della struttura (M 12.17, 15/10): `/admin-backup salva`
  (al massimo 10 per server; a scelta ban, membri e gli ultimi 0-100
  messaggi di ogni canale), `lista`, `carica` (si scelgono le parti in un
  menu; si riusa per nome, tetti di 250 ruoli, 500 canali, 50 per
  categoria, bitrate; chi non è l'owner non modifica, non sposta e non dà
  ruoli pari o sopra il suo più alto), `elimina`, `stato` e `annulla` (BKP-009/010);
  `esporta` in JSON o CSV di struttura, canali, ruoli, un canale, un
  ruolo, ban, reazioni (BKP-032…036); `importa` controlla il file prima di
  toccare il server (BKP-037); `chat-salva` (fino a 1000 messaggi) e
  `chat-carica` anche in un altro canale (BKP-026/027); `copia-canale` e
  `copia-ruolo` (BKP-024/025). Logica in `core/backup/backup_struttura_logic.py`,
  `core/backup/backup_messages_logic.py`, `core/backup/backup_copia_logic.py`
  → **Stato 22/11 (r2bkp):** `lista copia:N` mostra il contenuto (BKP-006); `elimina` chiede conferma e ha
  `tutte` (BKP-007); `/founder backup automatico` fa copie ogni 4-168 ore, 1-8 tenute (BKP-008, 0810,
  `core/backup/backup_automatico_logic.py`); `salva thread:Sì` e parte «thread» nel caricamento (BKP-002); un ruolo nuovo
  con permessi pericolosi nasce senza se non carica l'owner
- `[x]` 11.16 Modelli e sincronia (§23, NF-39, 15/10; 22/11 r2bkp: modelli pronti, elenco, scheda e uso da nome, codice o link discord.new, BKP-020/021/022, `core/backup/backup_modelli_logic.py`; `/founder backup sincronia-canali`, BKP-028, 0811): `/admin-backup modello`
  pubblica una copia con un codice (senza ban, membri, messaggi e permessi
  dei singoli; mai una chat) e la carica in un altro server;
  `/founder backup sincronia` tiene uguali ban e ruoli (per nome) tra due server
  dello stesso owner, al massimo 5 per server, senza eco
  (`core/utilita/server_sync_logic.py`). Il ban fra tutti i server resta il ban
  globale (`cogs/security/global_ban.py`, stesso ID utente): il restore
  OAuth non ripristina chi è bannato (#46)

## §12 TEMPORARY VOICE CHANNELS

- `[x]` 12.1 Modalità automatica (generatore → crea + sposta)
- `[x]` 12.2 Modalità manuale (pannello + bottone persistente)
- `[x]` 12.3 Entrambe sempre visibili a tutti
- `[x]` 12.4 Notifica personale alla creazione del canale — un
  embed nella chat testuale del canale vocale stesso (un
  `VoiceChannel` è Messageable), inviato sia dalla modalità
  automatica (che prima spostava in totale silenzio) sia da quella
  manuale
- `[x]` 12.5 Selezione piattaforma all'ingresso (PC / Console /
  Mobile) — bottoni SOLO informativi (nessun filtro di visibilità,
  come da decisione finale già registrata) mostrati insieme alla
  notifica 12.4 se il server ha configurato almeno un ruolo
  piattaforma (`/voicetemp-platform-setup`)
  → **Stato 27/10:** bottoni persistenti (`timeout=None`, `bot.add_view`).
- `[x]` 12.6 Gestione canale: rename, limite utenti, lock, unlock, kick, transfer, claim (proprietario assente), permit, deny, bitrate, nascondi, invita, stato (#127); il blocco resta dopo un riavvio (#144); `/admin-vocali opzioni`: nome da modello `{utente}`/`{numero}`, canali che nascono bloccati, canale di registro (#127)
  → **Stato 27/10:** rinomina da `core/utilita/channel_rename.py`, `transfer` controllato, blocco nel database, aspetto del pannello (VOC-010), copia del generatore (VOC-013), altri generatori (VOC-016, migrazioni 0300 e 0301).
- `[x]` 12.7 Eliminazione automatica a canale vuoto
  → **Stato 27/10:** pulizia all'avvio dei canali rimasti vuoti (`on_ready`, `tests/test_voice_temp_correzioni.py`).
- `[x]` 12.8 Cap configurabile canali per categoria (`/voicetemp-cap`),
  sempre troncato al limite hard di Discord di 50

## §13 TICKET SYSTEM

- `[x]` 13.1 Pannello apertura con bottone persistente
- `[x]` 13.2 Select menu categorie (`/ticket-category add|remove|list`)
  — se il server ne ha configurato almeno una, il pannello mostra il
  select menu invece del bottone unico; retrocompatibile (nessuna
  categoria configurata -> bottone unico storico)
  → **Stato 27/10:** al massimo 25 voci, etichetta tagliata, emoji non valida rifiutata o tolta (`tests/test_tickets_correzioni.py`).
- `[x]` 13.3 Creazione canale privato
  → **Stato 21/10:** corretto con #62 (M 6.3 canale nato col numero, M 6.4 un solo ticket aperto sotto blocco).
- `[x]` 13.4 Claim
  → **Stato 21/10:** solo staff (M 6.6); con le opzioni del pannello sposta, rende esclusiva e scrive il testo (§13.19).
- `[x]` 13.5 Add / Remove utente
  → **Stato 21/10:** solo staff (M 6.6), anche un ruolo intero (TKT-047).
- `[x]` 13.6 Rename
  → **Stato 21/10:** nome fino a 100 e limite delle rinomine (M 6.2, M 6.3).
- `[x]` 13.7 Priorità
  → **Stato 21/10:** solo staff (M 6.6).
- `[x]` 13.8 Close
  → **Stato 04/10:** BUG-1 e BUG-30 corretti (`6c724d3`, `10d16f1`). (da verificare live)
- `[x]` 13.9 Force close (`/ticket forceclose`, riservato allo staff
  — Manage Server o un ruolo di supporto configurato — elimina il
  canale subito, senza i 10s di preavviso di close normale)
- `[x]` 13.10 Transcript automatico alla chiusura — letto via
  `channel.history()` PRIMA della cancellazione. **Non richiede il
  Message Content Intent**: quell'intent riguarda solo gli eventi
  GATEWAY in tempo reale, non la history REST (governata dal normale
  permesso Read Message History) — stessa verifica già fatta per lo
  Spam Trap in `core/moderazione/spam_trap_logic.py`
  → **Stato 04/10:** Correzione al testo: senza l'intent anche la lettura REST dà messaggi vuoti (REVIEW L8). L'intent ora è acceso: da riprovare (BUG-5).
  → **Stato 21/10:** M 6.8 (transcript con testo, file sotto 10 MiB); il DM all'utente si può spegnere per pannello (TKT-075). (da verificare live)
  → **Stato 28/10 (r12):** il codice è finito e provato (`tests/test_tickets_transcript.py`: testo e allegati, intent spento detto in testa, file sotto 10 MiB divisi, DM che non ferma il log, forum come canale dei log). Resta solo la prova su Discord con l'intent acceso (VERIFICA_LIVE, giro r12).
- `[x]` 13.11 Invio transcript nel canale log configurato (riusa
  `SETTING_LOG_CHANNEL` di §8) + DM all'utente che ha aperto il
  ticket (silenzioso se i DM sono chiusi)
  → **Stato 04/10:** (da verificare live)
- `[x]` 13.12 Statistiche ticket (`/ticket-stats [operatore]`) — prese
  in carico, chiuse, tempo medio di prima risposta (per operatore o
  per l'intero server)
- `[x]` 13.13 Configurazione ruoli di supporto multipli
  (`/admin-ticket ruolo aggiungi|ruolo-remove|ruolo-list`) — combinati con il ruolo
  legacy singolo per retrocompatibilità, nessuna migrazione richiesta
  → **Stato 21/10:** `remove` toglie anche il ruolo storico (M 6.7).
- `[x]` 13.14 Apertura da comando (`/ticket apri`): pannello o motivo, lo staff anche per conto di un
  utente, con il link di un messaggio citato e, a scelta, il suo autore (TKT-007/008/009; il menu col
  tasto destro: dal 02/11 c'è il menu «Apri ticket» sul messaggio, r16ticket T1). (da verificare live)
- `[x]` 13.15 Regole di apertura per pannello e per server: tetto di ticket aperti, ruoli esenti, pausa
  tra due aperture con azzeramento, regole di accesso per ruolo, lista nera, orari con fuso e
  comportamento fuori orario, sospensione con motivo (TKT-017…024; `/admin-ticket-opzioni limiti|orari|accesso`,
  `/admin-ticket lista-nera`, `/admin-ticket sospendi`, `/ticket azzera-pausa`; migrazione 0220). (da verificare live)
- `[x]` 13.16 Canale: nome da modello (`{numero}` `{num}` `{utente}` `{nickname}`), categorie di riserva
  sopra i 50 canali (TKT-025, 030; `/admin-ticket-opzioni canale`).
- `[x]` 13.17 Avvisi all'apertura: ruoli, `@here`, staff reperibile (`/ticket reperibile`), ping cancellato,
  primo messaggio fissato, DM di apertura e di chiusura (TKT-033, 037, 038, 039; `/admin-ticket-opzioni avvisi|messaggi`). (da verificare live)
- `[x]` 13.18 Permessi: permessi tolti all'utente, ruoli osservatori, ruoli dati durante il ticket e tolti
  alla chiusura, squadra di staff per pannello (TKT-041…044; `/admin-ticket-opzioni permessi`).
- `[x]` 13.19 Presa in carico: categoria dei presi, esclusiva (gli altri non scrivono o non vedono),
  al primo dello staff che risponde, testi di presa e rilascio, thread privato delle note
  (`/ticket note`), bottone «Torna all'inizio» (TKT-028, 034, 040, 050, 052, 053; `/admin-ticket-opzioni presa`). (da verificare live)
- `[x]` 13.20 Chiusura: conferma, chi può chiudere, richiesta all'utente con Accetta/Rifiuta e chiusura
  dopo N ore (`/ticket chiedi-chiusura`, azione `ticket_richiesta_chiusura`), transcript in DM a scelta
  (TKT-054, 055, 057, 075; `/admin-ticket-opzioni chiusura|messaggi`). (da verificare live)

- `[x]` 13.20 Chiusura in due passi (TKT-051, 063, 027, 026; migrazione 0302): `/admin-ticket-opzioni chiusura due_passi:sì` tiene il canale dopo la chiusura (l'utente non lo vede più) con Riapri, Transcript, Elimina; `elimina_dopo_ore`, `categoria_chiusi`, prefissi `nome_chiuso` e `nome_preso`; `/ticket riapri`. Prova: `tests/test_ticket_chiusi.py`

- `[x]` 13.21 Blocco T1 del catalogo (D66, migrazioni 0520–0521): motivi pronti per pannello con «Altro»
  (TKT-006; `/admin-ticket pannelli motivo-aggiungi|motivo-togli`, menu a scelta dopo il clic sul pannello),
  menu messaggio «Apri ticket» (TKT-009), livello addetto/admin dei ruoli (TKT-045; `/admin-ticket ruolo aggiungi livello:`;
  senza ruoli admin vale lo staff come prima), ticket «solo admin» (TKT-046; `/admin-ticket-opzioni accesso solo_admin:`
  e menu «Gestisci» sul benvenuto, `tkt:gst:<id>`). (da verificare live)
- `[x]` 13.22 Blocco T2 del catalogo (D66, migrazione 0524): transcript HTML con autoescape, CSP e nessuna
  risorsa remota (avatar a iniziali), formato testo|html|entrambi (TKT-070, 071; `/admin-ticket-opzioni chiusura formato:`)
  e ZIP con le sole immagini ricodificate dalla pipeline D62 più l'elenco degli altri file (TKT-074; `allegati_zip:`).
  Core in `core/ticket/ticket_transcript_logic.py`. File sopra 8 MiB: senza immagini, poi in parti. (da verificare live)
  Archivio esterno (TKT-073, #157): canale scelto (`core/ticket/ticket_archivio_canale.py`) e Google Drive con OAuth del server, ambito
  `drive.file`, token solo cifrato, «scollega» lo revoca e lo cancella (`core/ticket/ticket_archivio_drive.py`, `core/ticket/ticket_drive_logic.py`,
  `core/pannello/web_panel_ticket_drive.py`; migrazione 1084; `/admin-ticket archivio drive:stato|scollega`). (da verificare live)
- `[x]` 13.22b Trascrizioni dei ticket (TKT-072, D111, D114, migrazione 0774): file HTML di base con orario ai secondi, autore
  pulito, testo escapato, immagini solo come PNG ricodificato (tetto 2 MiB l'una, 8 MiB il file; oltre, solo nome), gli altri
  allegati solo nome, tipo e peso, nessun link. Alla chiusura la pagina si cifra (AES-256-GCM, `TICKET_TRASCRIZIONI_KEY` o
  `OAUTH_ENCRYPTION_KEY`, mai nel database) e si conserva fino a 90 giorni (tabella `ticket_trascrizioni`, scadenza dal registro
  dati). Core: `core/ticket/ticket_trascrizioni_logic.py`, `core/ticket/ticket_trascrizioni_servizio.py`,
  `core/repositories/ticket_trascrizioni_repo.py`. (da verificare live)
- `[x]` 13.23 Blocco T3 del catalogo (D66, migrazioni 0522 e 0525): menu «Gestisci» con «Etichette» e «Sposta in un
  altro pannello». Etichette colorate, 25 per server, nome ≤ 32, mostrate nel colore e in un campo del benvenuto, mai nel
  nome del canale (TKT-068; `/admin-ticket etichette aggiungi|togli|elenco`). Spostamento: categoria, permessi dello staff,
  pannello nel database e avviso nel canale; categoria piena = errore chiaro (TKT-067). Articoli (max 200, titolo ≤ 100,
  testo ≤ 4.000): `/admin-ticket risposte articolo` (finestra, correzione, eliminazione), invio a mano con il completamento di
  `/ticket rispondi` (valore `a:<numero>`) e suggerimento nel ticket appena aperto per parole chiave, senza AI (TKT-079).
  Core in `core/ticket/ticket_gestione_logic.py` e `core/repositories/ticket_gestione_repo.py`. (da verificare live)
- `[x]` 13.24 Blocco T4 del catalogo (D66, migrazione 0534): giro ogni 2 minuti (`cogs/tickets/inattivita.py`, regole pure in
  `core/ticket/ticket_autoclose_worker.py`, dati in `core/repositories/ticket_automazioni_repo.py`). «In attesa dell'utente»: dopo N minuti
  dall'ultima risposta dello staff il ticket va nella categoria scelta e torna dov'era quando l'utente scrive; al massimo un
  spostamento ogni 10 minuti, categoria da 50 canali = si salta (TKT-029; `/admin-ticket-opzioni attesa`). Regole di inattività:
  fino a 5 per pannello, minimo 5 minuti, chi (utente, staff, chiunque), azione (chiudi, elimina, messaggio anche ripetuto, al massimo 3 volte senza risposta), testo
  ≤ 1.000 (TKT-064; `/admin-ticket-opzioni regole`). Riserva da 0 a 5 canali vuoti già pronti per pannello, uno per giro: aprire un
  ticket li usa con una sola modifica, anche a categoria piena; un canale pronto che non serve più si elimina (TKT-035; `limiti riserva`). (da verificare live)
- `[x]` 13.25 Ticket come thread privati (#156, D66, migrazione 0526; TKT-031, TKT-032). Opzione per pannello
  (`/admin-ticket-opzioni canale thread:sì canale_thread:#… canale_avvisi:#…`; base: canale come prima). Il thread è privato e non
  invitabile, archivio a 7 giorni (un thread archiviato da Discord con il ticket aperto si riapre). Il bot controlla i permessi nel
  canale padre, che chi apre lo veda e il tetto di 1.000 thread attivi prima di crearlo; un thread cancellato chiude il ticket. Entrano chi apre e i reperibili; i ruoli dello staff sono chiamati
  nel benvenuto; nel canale degli avvisi (mai nel padre, che vedono tutti) c'è l'embed con il bottone «Entra» (`tkt:ent:<id>`, solo staff) per chi non ha
  «Gestisci thread». Chiusura in due passi: l'utente esce dal thread, `Riapri` lo rimette. Nei thread non valgono categorie, permessi
  per ruolo, presa esclusiva, «Solo admin» e «Sposta». Transcript, ZIP, voto ed eliminazione come per i canali. Core in
  `core/ticket/ticket_thread_logic.py`. (da verificare live)

## §14 UTILITY & SERVER MANAGEMENT

- `[x]` 14.1 Reaction Roles — `on_raw_reaction_add`/`remove`
  → **Stato 04/10:** LIM-17.
  → **Stato 27/10 (r10):** controllato nel codice e con i test: i problemi dello stato 04/10 sono corretti (vedi `REGISTRO_RISOLTE.md`).
- `[x]` 14.2 Button Roles — View dinamica persistente per-messaggio
  (`bot.add_view(view, message_id=...)`, pattern nuovo rispetto ai
  pannelli "bottone fisso" già in uso altrove)
  → **Stato 04/10:** `toggle=False` ignorato (REVIEW §4); LIM-17.
  → **Stato 27/10 (r10):** controllato nel codice e con i test: i problemi dello stato 04/10 sono corretti (vedi `REGISTRO_RISOLTE.md`).
- `[x]` 14.3 Select Menu Roles — multi-selezione con sincronizzazione
  che non tocca mai ruoli del membro estranei al menu (verificato
  esplicitamente con un test dedicato)
  → **Stato 04/10:** menu rotto quando resta senza opzioni (LIM-17).
  → **Stato 27/10 (r10):** controllato nel codice e con i test: i problemi dello stato 04/10 sono corretti (vedi `REGISTRO_RISOLTE.md`).
- `[x]` 14.4 Welcome messages — canale + DM opzionale, segnaposto
  `{user}`/`{username}`/`{server}`/`{membercount}`
  → **Stato 04/10:** testo accettato e poi rifiutato in silenzio (LIM-10); DM senza pausa durante un raid (LIM-35).
  → **Stato 27/10 (r10):** controllato nel codice e con i test: i problemi dello stato 04/10 sono corretti (vedi `REGISTRO_RISOLTE.md`).
- `[x]` 14.5 Goodbye messages
  → **Stato 04/10:** LIM-10.
  → **Stato 27/10 (r10):** controllato nel codice e con i test: i problemi dello stato 04/10 sono corretti (vedi `REGISTRO_RISOLTE.md`).
  → **Stato 28/10 (r11, D37):** ban e addio: di base escono tutti e due (prima il «martello», poi «Ciao, è stato bello vederti»); il server sceglie entrambi / solo ban / solo addio / nessuno e la grafica (file o link https) di ciascuno da `/admin-benvenuto extra` → «Ban e addio» (`core/utilita/greetings_uscite_logic.py`, migrazione 0400). Durante un raid niente martello e niente addio ai bannati. Nessuna gif di serie (nessuna con licenza libera verificata): solo testo ed emoji. Test: `tests/test_greetings_uscite.py`.
- `[x]` 14.6 Boost messages — rilevato su `premium_since` che passa
  da `None` a valorizzato, non il caso opposto
  → **Stato 04/10:** LIM-10.
  → **Stato 27/10 (r10):** controllato nel codice e con i test: i problemi dello stato 04/10 sono corretti (vedi `REGISTRO_RISOLTE.md`).
- `[x]` 14.7 Autoresponder (con jolly e condizioni) — NF-10 (#81)
  → **Stato 28/10 (r12):** fatto. `/admin-messaggi risposte crea|risposta-elimina|risposte`
  (`core/utilita/autoresponder_logic.py`, `cogs/utility/autoresponder.py`, 0083): parola intera o frase uguale, jolly `*` dentro la
  parola (`ciao*`, al massimo 5), condizioni di canale e ruolo, una risposta per messaggio, pausa per canale, mai ai bot,
  niente ping veri. Con il Message Content Intent acceso (D9). Test: `tests/test_autoresponder.py`.
- `[x]` 14.8 **Custom Commands — sistema di RICHIESTA** (progettato in
  dettaglio): modal con nome comando + descrizione + esempio → embed
  automatico nel canale `#suggestions` del server principale con nome
  server, ID server, nome utente, **ID utente** (perché il nome può
  cambiare), descrizione, timestamp → bottoni staff approva/rifiuta →
  notifica di ritorno al richiedente
  → **Stato 04/10:** due staff possono decidere insieme (REVIEW §5). I comandi creati dal server sono in §22 (NF-09).
  → **Stato 27/10 (r10):** controllato nel codice e con i test: i problemi dello stato 04/10 sono corretti (vedi `REGISTRO_RISOLTE.md`).
- `[x]` 14.9 Snipe — `/utility snipe messaggio`: l'ultimo messaggio cancellato nel
  canale (testo tagliato a 4096, allegati per nome), ricordato 5
  minuti solo in memoria, solo se il server accende il modulo `snipe`
  (privacy). Niente menzioni vere nella risposta (NF-03, issue #74)
- `[x]` 14.10 Editsnipe — `/utility snipe modifica`: ultima modifica con
  prima e dopo (campi 1024), stesse regole di 14.9
- `[x]` 14.11 Reactionsnipe — `/reactionsnipe`, NON richiede il
  Message Content Intent: `on_raw_reaction_remove` restituisce
  emoji/autore/messaggio senza bisogno del contenuto del messaggio.
  Stato in memoria (non persistito, come tutti i bot "snipe")
- `[x]` 14.12 Ghost ping detection — traccia in memoria i messaggi
  con menzioni (`Message.mentions`, popolato da un campo gateway a
  parte dal contenuto — non azzerato dall'intent, verificato
  leggendo `Message._handle_mentions` nella libreria installata) e
  segnala nel canale log se vengono cancellati, senza mai leggere il
  testo del messaggio. Non segnala se il registro di controllo dice che
  l'ha cancellato un moderatore (M 5.9; se il registro non è leggibile
  vale la regola di prima); scrive nella destinazione «messaggi» del router
- `[x]` 14.13 Sticky messages — `/sticky set|remove`, debounce minimo
  (5s) per non cancellare+reinviare ad ogni singolo messaggio in un
  canale attivo
  → **Stato 04/10:** messaggi persi o doppi (REVIEW §4); errore non gestito (LIM-11).
  → **Stato 27/10 (r10):** controllato nel codice e con i test: i problemi dello stato 04/10 sono corretti (vedi `REGISTRO_RISOLTE.md`).
- `[x]` 14.14 Suggestion system (per i server clienti, distinto da
  14.8) — `/suggestion-setup`, `/suggest`, bottoni persistenti
  approva/rifiuta + reazioni native 👍👎 per il voto
  → **Stato 04/10:** nessun `defer` (LIM-25); due staff decidono insieme (REVIEW §5).
  → **Stato 21/10 (catalogo #128, giro r8):** stati «in valutazione» e «realizzato», motivo dello staff in una finestra
  (512, colonna `decision_reason`, migrazione 0232), DM all'autore, canale dei suggerimenti decisi (UTL-135…138).
  → **Stato 27/10 (r10):** controllato nel codice e con i test: i problemi dello stato 04/10 sono corretti (vedi `REGISTRO_RISOLTE.md`).
- `[x]` 14.15 Poll — Poll nativo di Discord (`discord.Poll`), fino a
  5 opzioni, nessuna logica propria: voto/conteggio/chiusura gestiti
  interamente da Discord
  → **Stato 04/10:** risposta oltre 55 caratteri: errore (LIM-2).
  → **Stato 21/10 (catalogo #128, giro r8):** 10 opzioni; senza opzioni è un sì/no rapido (UTL-087, con il Poll nativo
  invece delle reazioni); `discussione:` apre un thread sul sondaggio (UTL-095).
  → **Stato 27/10 (r10):** controllato nel codice e con i test: i problemi dello stato 04/10 sono corretti (vedi `REGISTRO_RISOLTE.md`).
- `[x]` 14.16 Reminder — `/reminder set|list|cancel`, riusa lo
  scheduler generico esistente (nessuna tabella nuova). Consegna via
  DM, fallback nel canale se i DM sono chiusi
  → **Stato 04/10:** promemoria lunghi persi in silenzio (LIM-13).
  → **Stato 21/10 (catalogo #128, giro r8):** promemoria ripetuti (minimo 30 minuti, riprogrammati prima della consegna),
  pubblicati in un canale, «annulla tutti», elenco e annullamento del server per lo staff (`/admin-messaggi promemoria`)
  (UTL-098, 099, 102, 103).
  → **Stato 27/10 (r10):** controllato nel codice e con i test: i problemi dello stato 04/10 sono corretti (vedi `REGISTRO_RISOLTE.md`).
- `[x]` 14.17 Scheduled messages — `/schedule-message set|list|cancel`,
  riusa lo stesso scheduler dei Reminder (nessuna tabella nuova).
  Diversamente dal Reminder (personale, via DM), pubblica in un
  CANALE del server
  → **Stato 04/10:** messaggi lunghi persi in silenzio (LIM-12); ping di ruolo muti (D12).
  → **Stato 27/10 (r10):** controllato nel codice e con i test: i problemi dello stato 04/10 sono corretti (vedi `REGISTRO_RISOLTE.md`).
- `[x]` 14.18 Server stats (+ grafici) — `/serverstats`: numeri del
  server + grafico a barre della crescita giornaliera (disegnato con
  Pillow, non matplotlib — nessuna nuova dipendenza pesante)
  → **Stato 04/10:** Correzione al testo: il grafico dipende dal modulo logging (REVIEW §12).
- `[x]` 14.20 Schede informative — `/utility scheda` con utente, server, canale, ruolo, ruoli, membri di un ruolo,
  anzianità e permessi; elenchi lunghi a pagine, membri scaricati dopo `defer` (UTL-195, 197–200, 202; RUO-110…112;
  giro r8, 21/10)
- `[x]` 14.21 Strumenti sui ruoli — gruppo `/admin-ruoli` (D25, quinto caso): dai, togli, a tempo (ripristino dallo
  scheduler), azzera, operazioni di massa (una per server, stima, stop, arresto dopo 10 errori di fila), crea, modifica,
  diagnosi, ruoli a scelta (tetto 25, migrazione 0231) presi dai membri con `/utility ruolo` (RUO-042, 043, 090–109, 113;
  giro r8, 21/10)
- `[x]` 14.22 Benvenuto e ruoli, catalogo #123 (giro r1ben, 17/11) — benvenuto: `{math:}` (RUO-022), `{se_nuovo:}` e
  `{se_ruolo:}` (RUO-026), immagine con opacità, allineamento, colore del nome, testo libero e ordine (RUO-004, 007, 008,
  010), embed salvato per benvenuto, DM e addio (RUO-001, 014, 015, `/admin-benvenuto embed`), reazione sul primo messaggio
  (RUO-024), avviso sull'argomento dei canali (RUO-027, `/admin-benvenuto avviso-topic`); ruoli: ruoli ricordati ammessi o
  esclusi (RUO-040, 041, `auto ricorda-ruoli`), ruoli vocali (RUO-044, `/admin-ruoli vocale`, 0647); menu: tetto e minimo
  (RUO-062, 063), posti limitati (RUO-065), liste svuotabili (RUO-068), colore, conferma e risposta (RUO-052, 081, 082,
  085, 086), scadenza (RUO-070), contatori (RUO-084), voce «togli tutti» (RUO-087); gruppo `/admin-menu-ruoli` (D75):
  modelli (RUO-089), canale dei ruoli (RUO-071), coppie in un colpo (RUO-048, 049), modifica opzione e posto (RUO-076,
  077), sposta e aggancia (RUO-072, 073), ripara (RUO-074), emoji di altri server (RUO-075), svuota (RUO-080); cambio di tipo
  (RUO-088) e `elimina tieni_messaggio` (RUO-079). Già presenti e ora provate: RUO-002, 003, 006, 009, 011, 020, 021,
  028-033, 037, 039, 051, 054-061, 064, 066, 067, 078. Migrazioni 0640-0650.
- `[x]` 14.22b Benvenuto e ruoli, catalogo #123 (giro r2ben, 20/11, D98) — `core/ruoli/ruoli_extra_logic.py`, `ruoli_guidata_logic.py`,
  `ruoli_immagini.py`, `repositories/ruoli_extra_repo.py`, `cogs/utility/ruoli_extra.py`: immagini proprie del benvenuto (RUO-012,
  `/admin-benvenuto immagini`), ruolo personale (RUO-045, `/admin-menu-ruoli personale`, `/utility identita ruolo-mio`), colore del nome
  (RUO-046, `/admin-menu-ruoli colori`, `/utility identita colore`), creazione guidata (RUO-047), immagine nel menu (RUO-053),
  gruppo di menu (RUO-069), più ruoli per opzione (RUO-083); SIC-041 (#117): `/admin-filtri phishing azione_extra`
  (`core/moderazione/phishing_azione_logic.py`). Migrazioni 0740-0742.
- `[x]` 14.23 Alert social, catalogo #129 (giro r1alert, 17/11) — gruppo `/admin-alert` (D92): messaggio per ogni tipo con
  `{ruolo}`, `{gioco}`, `{vod}`, `{thumbnail}`, `{descrizione}`, `{durata}` (ALR-020, 021, 022, 023, 029, 012), formato testo o embed
  e embed salvato (ALR-014, 024), Short di YouTube (ALR-009), sposta (ALR-037), ferma-tutti con conferma (ALR-038), elenco con
  «in diretta» (ALR-039), controllo a mano (ALR-040, `diretta`), tetti 25/50 e premium 100/200 (ALR-041), Bluesky (ALR-006),
  podcast (ALR-007), canale YouTube da un link (ALR-011), subreddit e immagini (ALR-014, 016), feed noti di anime, manga e giochi
  gratis (ALR-015, 017), Picarto (ALR-008, 0691), eventi dal calendario Twitch (ALR-013, 0692), frequenza dei controlli da `.env`
  (ALR-034; ALR-035 con alternativa D90), ruolo «in diretta» automatico con regole, esclusi, parole, giochi, eccezioni e annuncio
  (ALR-042..048, `/admin-alert ruolo-live`, D93, 0693). Già presenti e ora provate: ALR-001, 002, 003, 004, 005, 010, 018, 019.
  Migrazioni 0690-0693. Non fatto: ALR-049 (D92). Test: `tests/test_alert_catalogo_r1*.py`.
- `[x]` 14.24 Vocali temporanei, catalogo #127 (giro r1alert, 17/11) — `/voice permit` e `/voice deny` anche per i ruoli, con
  gerarchia (VOC-002, 003); già presenti e provati: nascondi, qualità audio (VOC-004, 005); pannello persistente con otto azioni
  (VOC-009, `cogs/voice_temp/_pannello.py`); `/admin-vocali crea` (VOC-019). VOC-020 fatto dal pannello (§24.8).
  Test: `tests/test_voice_catalogo_r1.py`.
- `[x]` 14.19 **Voce di Yokai: messaggi vocali** — il bot manda veri
  messaggi vocali di Discord da un testo, nella lingua del testo. Sotto
  ogni vocale un messaggio con due bottoni: "Trascrivi" e "Nella mia
  lingua" (li vede solo chi preme, nella lingua del suo client). Si usa
  per i vocali a comando, nei ticket, nei saluti, negli annunci e nel
  resto dell'elenco della issue. discord.py 2.7.1 non li invia: serve
  la chiamata diretta all'API (D22, issue #142, fase F12)
  → **Stato 28/10 (r12):** non è nel lotto di questo ramo: la fa l'agente `r12ai` (voce di Yokai, D22, #142).
  → **Stato 10/11 (r142voce):** saluto vocale all'apertura di un ticket (cogs/ai/voce.py `saluto_ticket`, core/voce/voice_ticket_logic.py, aggancio in cogs/tickets/tickets.py), con la voce accesa e il motore attivo, tono scherzoso. Test: tests/test_ai_voce_ticket.py. Restano nell'issue: sollecito (#139), risposte standard, benvenuto dopo la verifica, annunci, compleanni, livelli, giveaway, promemoria, buongiorno programmato, dungeon/boss, riepilogo, `/chiedi` a voce, «Leggi ad alta voce», canali vocali.

- `[x]` 14.60 Strumenti rapidi (catalogo #128 B1, D69, r19util) — `/utility strumenti caratteri|cronometro|novita` (UTL-203, 212, 221) e `/web wiki|dizionario|emergenza` (UTL-215, 214, 220). Nessun dato salvato; Wikipedia/Wikizionario con cache di 1 ora, defer() e ripiego in inglese. Il cronometro tiene l'inizio nel custom_id (DynamicItem). `data/novita/<lingua>.json` e `data/emergenze.json` li scrive l'owner.

- `[x]` 14.61 Servizi web (catalogo #128 B2, D69, r19util) — `/web meteo` (MET Norway + Nominatim con cache su DB, una richiesta al secondo, niente completamento), `/web film` (serie TVmaze, film sommario Wikipedia), `/web gioco` (Steam, cache 24 h), `/web prezzo` (CoinGecko Demo, chiave `COINGECKO_API_KEY` dell'owner, nell'intestazione e mai in un indirizzo; senza chiave il comando dice che non è attivo), `/web accorcia` (is.gd, spento di base per server, controllo phishing e `url_e_sicuro` prima) — UTL-213, 217, 218, 219, 208. Migrazione 0540. Azioni in borsa: nessuna fonte gratis (D18: il comando lo dice).

- `[x]` 14.62 Messaggi dello staff (catalogo #128 B3, D69, r19util) — `/admin-messaggi scrivi` (finestra 2.000, risposta a un link, menzioni D12), `/admin-messaggi auto` (citazioni dei link ai messaggi: solo se chi scrive vede l'origine, mai da NSFW a non NSFW, max 3; correzione link da un elenco proposto, spenta di base; pubblicazione degli annunci con tetto 10 all'ora per canale e un solo avviso nel log «server»; accorciatore di `/web`), `/admin-messaggi fissi elenco` (pagine da 10) e `modello:` su `fissi imposta` (cinque testi nella lingua del server) — UTL-083, 071, 072, 112, 154, 155. Migrazione 0541, `on_guild_channel_delete` toglie i canali da pubblicare.

- `[x]` 14.63 Embed avanzati (catalogo #128 B4, D69, r19util) — `embed json` (importa da file ≤ 1 MiB o da finestra 4.000; accetta il formato di Discord e il nostro; esporta da un link o dal salvato), `embed pubblica altri:` (fino a 9 altri, 6.000 caratteri in tutto, 10 embed), `embed bottoni` (link e «mostra tag», massimo 25, `eb:<server>:<embed>:<n>` persistenti), `embed pubblica formato:v2` (componenti V2: 40 componenti, 4.000 caratteri; `BaseLayoutView` in core/base/ui_base.py) — UTL-075, 076, 079, 080, 081. Migrazione 0542 (`saved_embeds.formato`, `embed_bottoni` con chiave esterna). `embed modifica` su un messaggio con più embed lo riduce al primo.

- `[x]` 14.64 Messaggi programmati che si ripetono (catalogo #128 B5, D69, r19util) — `programmati crea` con `ripeti` (da 10 minuti, 25 serie per server), `ora` (HH:MM nel fuso del server, ogni giorno; l'ora resta la stessa col cambio dell'ora legale), `salta_se_ultimo`, `ping_ruolo` (secondo messaggio che sparisce dopo 10 s, solo con «Menziona tutti»); `programmati salta id:` con completamento — UTL-105, 106, 107, 108, 109. Il prossimo giro si mette in coda PRIMA dell'invio e i giri persi non si recuperano; l'ID cambia a ogni giro (l'elenco mostra quello in coda); `on_guild_channel_delete` annulla le serie del canale. Nessuna migrazione: le chiavi stanno nel payload di `scheduled_actions` (0543 non usato). UTL-111 (comando più tardi): alternativa D18 non fatta in questo giro.

- `[x]` 14.65 Compleanni, promemoria e orari (catalogo #128 B6, D69, r19util) — `/admin-moduli compleanni membro` (staff registra, `birthdays.inserito_da`; il membro può cambiarlo), `/level compleanno mostra membro:` e `prossimi` (15 per pagina, riparte da gennaio), bottone «Ricordalo anche a me» sui promemoria `nel_canale` (massimo 25 iscritti, serie stabile nelle ripetizioni, solo chi è ancora nel server viene menzionato), `/utility lingua fuso:` (completamento 25) e menu del tasto destro «Orari nel mio fuso» (fuso di chi ha scritto, ripiego Europe/Rome) — UTL-158, 159, 160, 100, 104. Migrazione 0544 (`utente_fuso`, `promemoria_iscritti`, `birthdays.inserito_da`). Il promemoria `nel_canale` ora è un messaggio pubblico senza menzioni.

- `[x]` 14.66 Suggerimenti: opzioni (catalogo #128 B7, D69, r19util) — `/admin-bot config canale-suggerimenti` cresce di `anonimi` (l'embed dice «Anonimo»; il bottone «Chi l'ha scritto» lo vede solo il livello admin e scrive nel registro «moderazione»; resta anche a decisione presa), `soglia` + `colore` (colore dopo N voti 👍, solo in attesa), `esito` (modifica il messaggio o ne scrive uno nuovo) e `solo_da` (canale unico per `/utility suggest`; rimettendolo uguale si toglie) — UTL-139, 140, 141, 142. Migrazione 0545 (`suggestions_config`, `suggestions.anonimo`); `on_guild_channel_delete` libera il canale unico. Il pannello web non ha ancora queste voci (config_impostazioni è di dev-web).

- `[x]` 14.70 Starboard esteso (catalogo #128 B8, D69, r20util) — `/level stelle classifica` (10 per pagina) e `caso`; `starboard imposta` +`blocca` (nega `send_messages` a @everyone, il bot tiene il suo), +`canale_auto` (ogni messaggio vero del canale va in bacheca, cache 60 s), +`senza_auto`. Migrazione 0547.

- `[x]` 14.71 Pulizia ritardata della configurazione (catalogo #128 UTL-226, D111, D116, r3utl) — canali e ruoli citati nella configurazione che spariscono si segnano con la data (`config_orfani`, migrazione 0830); dopo 7 giorni ancora assenti si tolgono (riga nello storico, `rollback` li riporta); se tornano prima il segno cade. `/admin-bot config pulisci` mostra cosa si pulirà e quando; `subito:sì` solo al proprietario del server, con conferma. Giro ogni 6 ore in `config_strumenti.py`; logica in `core/base/config_orfani_logic.py`. Sostituisce `config pulizia`.

- `[x]` 14.72 Azzerare i dati del bot per un server (catalogo #128 UTL-228, D111, D116, r3utl) — `/admin-bot config reset anche_i_dati:sì` (solo il proprietario del server, con finestra: nome del server scritto a mano) registra la richiesta (`richieste_azzeramento`, migrazione 0831); i dati restano 30 giorni, avviso al proprietario all'inizio e 3 giorni prima (scheduler: `azzera_dati_preavviso`, `azzera_dati_esegui`); `annulla_dati:sì` per il proprietario del server o del bot; se il proprietario del server cambia (`on_guild_update` o controllo all'esecuzione) la richiesta si sospende e il nuovo proprietario deve confermarla (30 giorni da capo). Allo scadere cancella con `data_registry` (cancellazione per server, in una transazione). Logica in `core/backup/azzeramento_dati_logic.py`, lavori in `cogs/utility/azzeramento_dati.py`.

- `[x]` 14.73 Strumenti del bot con marchio (catalogo #128 CFG-032, D111, D116, r3utl) — `/admin-bot premium marchio azione:risincronizza i comandi` (riscrive i comandi sull'applicazione del marchio anche se l'albero non è cambiato; una per volta, non più di una ogni 5 minuti se riuscita) e `azione:ultimi errori` (gli ultimi 20 errori del client del marchio: ora, origine e tipo, più stato HTTP e codice; mai testi, token o ID; si svuota al riavvio; `core/base/marchio_errori.py`). Lo stato resta `azione:stato`. Solo il proprietario del server o chi ha collegato il bot (`puo_usare_strumenti`), oltre al livello admin del gruppo.

- `[x]` 14.74 Fermare il suono in corso (catalogo #131 FUN-078, D111, D116, r3utl) — `/music suono-ferma` e il bottone «Ferma il suono» sotto «suono partito» (vale 8 secondi): lo ferma chi l'ha avviato, staff e DJ (`_privilegi`), o chiunque nel canale se chi l'ha avviato non c'è più; da un altro canale mai. Discord non ha un comando per interrompere un suono della soundboard: se il bot è entrato solo per il suono esce dal canale; se sta suonando musica non si tocca e lo si dice. Logica in `core/musica/music_sound_logic.py` (`SuoniInCorso`, `puo_fermare_suono`), cog in `cogs/fun/soundboard.py`.
- `[x]` 14.75 Procedura guidata a passi (catalogo #128 UTL-121, D124, r1guidata) — `core/comandi/procedura_guidata.py`: finestra legata a chi l'ha avviata, Avanti, Indietro, Annulla, riepilogo da confermare, scade dopo 10 minuti; permesso riletto a ogni passo e alla conferma; niente è scritto prima della conferma. Usata da `/admin-giveaway guidato` (premio, durata, vincitori, canale, requisiti; stesso annuncio di `avvia`) e da `/admin-bot setup guidato` (primo setup o modifica: ruoli del bot e moduli; stessi punti unici `imposta_ruolo` e `imposta_modulo`).
- `[x]` 14.76 Cerca qualsiasi cosa (catalogo #128 UTL-216, D124, r1guidata) — `/web cerca` (risposta rapida, web, video): lavoro «ricerca» dello snodo AI, sceglie un fornitore che dichiara `ricerca` in `AI_TIPI_<NOME>` (le `citations` https diventano fonti). Link controllati da `controllo_link` (pericolosi e oltre 6 tolti, gli altri senza anteprima), testo a 1800, menzioni spente, pausa di 20 secondi e 15 ricerche al giorno per persona; consenso, privacy e interruttore «ricerca» del server (D19, D55). Senza servizio adatto messaggio chiaro.

- `[x]` 15.40 Giveaway esteso (catalogo #128 B9-B10, D69, r20util) — `/admin-giveaway partecipanti|opzioni|modifica` e bottone «Partecipanti» (20 per pagina); bottone «Riepilogo» sul messaggio finale (dinamico); `avvia` e `modello` +`ruolo_escluso`, `ruolo_premio` (controllo gerarchia), `immagine`; `opzioni`: colore, emoji e testo del bottone, risposta a chi partecipa (500), messaggio ai vincitori (1000), canale di log, menu fino a 25 ruoli esclusi; menu «Riestrai giveaway» (ripesca senza chi è stato sostituito); `/fun casuale` +`membro` e `ruolo` (nessun ping). Migrazione 0548.
- `[x]` 15.41 Economia e giochi (catalogo #125, D86, r5eco) — `/admin-economia premi|limiti|stato|statistiche|ruolo|azzera|regalabile|azzera-inventari`, `/monete settimanale|mensile|inventario|usa|regala|vendi|oggetto`, `/giochi roulette|carta|scala|statistiche|record`. Saldo di partenza, tetto al saldo, saldo di chi esce, bonus della serie, attese e paghe, puntate e pausa dei giochi, inventario. Codici: ECO-007, 017, 158, 161, ECO-143, 150, 151, 157 (già coperti da /level progressi e /level premi), ECO-148, 149, 153-155, 159, ECO-005, 013, 092, 095-097, 119, ECO-122-124, 130-134, 138, ECO-042-044, 046, 047, 060, ECO-117, 118, 121, ECO-077, 079, 081, 082, 107-109, ECO-033-038, 094, 098, 088, 089, 104, 106, ECO-004, 029-032, 040, 041, 052, 053, 055, 057, ECO-002, 003, 008, 010, 012, 014, 019, 021-026, 028, 058, 059, 070-073, 086, 090, 099, 100, 115, 116. Migrazioni 0670-0686. `/giochi sfide duello|duelli|blackjack`. Test: `test_rischio_b6`, `test_evento_monete_b5`, `test_drop_lasciti_b4`, `test_economia_regole_b1`, `test_economia_cog_b1`, `test_giochi_monete_b2`, `test_inventario_b3`.
- `[x]` 15.42 Economia e giochi, voci rimaste (catalogo #125, D104, r6eco) — `/admin-negozio rotazione|offerta|ricetta|guadagno|evento|fondo`, `/monete shop ricette|crea`, `/monete rischio guadagna`, `/sala roulette|corsa|lotta|bomba|carte|bingo|impiccato|quiz`, `/mercato vendi|elenco|compra|offri|accetta|ritira|dona|fondo`, `/mondo diretta|vacanza|casa|fattoria|personaggio|avventura|autovendita|borsa`, `/fun animali sitter|lotta|incontro|abbandona|adozioni|adotta`, `/fun pesca abilita|attrezzi|stagione|rete|acquario|storico`, `/level righe`. Codici: ECO-075, 076, 078, ECO-091, 101-103, 105, 110-114, ECO-074, 120, ECO-039, 152, ECO-125-129, ECO-135-137, 139-141, ECO-018, 027, 045, 054, 056, 083-085, 087, 142, 144-147. Migrazioni 0687-0689, 0790-0792. Non fatte (motivi in D86): ECO-048, 049, 050, 051, 080, 093, 160, 006. Test: `test_negozio_r6`, `test_sala_r6`, `test_mercato_r6`, `test_contenuti_r6`, `test_animali_pesca_r6`, `test_mondo_r6`.
- `[x]` 15.43 Creature e combattimento a più giocatori (catalogo #125, D134, r8eco) — `/giochi sfide creature|scontro`, `/sala combattimento`, azione «Evoca una creatura» in `/admin-giochi oggetto-azione` e `/monete usa`. Codici: ECO-101, ECO-105. Migrazione 0965. A partita iniziata niente Annulla; partita chiusa in modo atomico alla mossa vincente. Test: `test_creature_eco101`, `test_combattimento_eco105`.

- `[x]` 23.30 Inviti: bonus, esclusi, ingressi non contati (catalogo #128 B11, D69, r20util) — nuovo gruppo `/admin-inviti` (`admin-moduli inviti` diventa `impostazioni`, con `eta_minima_giorni` e `rientri_finti`), `bonus membro quanti` (±10.000, totale ±100.000), `escludi aggiungi|togli|elenco` (membro o ruolo, max 100; spariscono dalla classifica); gli ingressi con account giovane o rientro sono «finti» (si vedono ma non contano). Migrazione 0549 (sposta anche la politica dei comandi).

- `[x]` 23.31 Inviti: codici, nomi, creazione, cancellazione (catalogo #128 B12, D69, r20util) — `/admin-inviti codici|etichetta|crea|cancella` e `/level inviti codici`: elenco a pagine da 10; nome e ruolo per un codice (il ruolo si dà solo se il codice è riconosciuto, dopo la verifica del server, e non più alto di chi configura né del bot); invito senza scadenza (tetto 1000 di Discord); cancellazione per codice, usi o canale con conferma, un invito al secondo, 200 per volta, ci si ferma al primo rifiuto, i link personali restano. Un invito creato dal bot non conta come invitante. Migrazione 0550.

- `[x]` 23.32 Inviti: gestione e benvenuto (catalogo #128 B13, D69, r20util) — `/admin-inviti riallinea` (rilegge da Discord, elenca i codici con ingressi mancanti), `azzera` (conferma), `esporta ingressi|classifica|codici` in CSV o JSON (celle neutralizzate, tetto 8 MiB), `statistiche` (ingressi contati, ancora presenti, attivi dopo 7 giorni da `activity_member_daily`); segnaposto del benvenuto `{invitante}`, `{inviti_invitante}`, `{rientri}`, `{creato_il}`. UTL-184 (`/mod-ban massa invito`) resta a cogs/moderation. Migrazione 0551.
- `[x]` 23.33 Conteggio su più canali (catalogo #128 B14, D69, r20util) — `/admin-giochi conteggio canale` (aggiungi, togli, elenco; fino a 10 canali; modo decimale, binario, romani o lettere; filtro «solo numero» o «numero e commento»), `regole` (punizione 0-1440 minuti con ⛔, ruolo di chi ha contato per ultimo), `/giochi conteggio classifica` (10 per pagina, per canale o per server). Sostituisce `/admin-moduli conteggio`; le righe di prima passano alla tabella nuova. Migrazione 0552.
- `[x]` 23.34 Conteggio: traguardi, avvisi, importazione (catalogo #128 B15, D69, r20util) — `/admin-giochi conteggio traguardo` (aggiungi, togli, elenco; un numero o «ogni» N; ruolo e/o messaggio ≤300; max 25 per canale), `importa` (CSV o JSON, 1 MiB, 5.000 membri; alternativa regolare a UTL-194), `/giochi conteggio avvisami` (max 5 per membro; il bot lo avvisa nel canale, senza @everyone né ruoli, una volta sola; `togli` li cancella). Migrazione 0553.

## §15 LEVELS / ECONOMY / GILDE / CLASSIFICHE

- `[x]` 15.1 XP e livelli (testuale + vocale)
  → **Stato 27/10 (r10):** danno XP solo i messaggi normali e le risposte (`TIPI_DI_MESSAGGIO_CON_XP`); boost, pin e ingressi no. Prova: `tests/test_leveling_messaggi_di_sistema.py`.
- `[x]` 15.2 Anti-farm XP vocale (self_deaf, soli nel canale, AFK, 2h
  stesso canale, cap giornaliero)
- `[x]` 15.3 Economy: daily, work, pay, balance
  → **Stato 27/10 (r10):** l'attesa sta dentro la scrittura (una INSERT … ON CONFLICT … WHERE attesa finita), due invii insieme pagano una volta (`test_leveling_daily_work_insieme.py`). Nome della moneta scelto dal server, minimo, tetto e tassa su `/monete pay` (ECO-001, ECO-015, 0341, 0342): `/admin-livelli xp nome_moneta|tassa_pay|minimo_pay|massimo_pay`; la tassa (per eccesso, così i pagamenti piccoli non la evitano) va alla cassa nella stessa transazione. **Stato 28/10 (r11, D38/D41):** nome solo testo (niente emoji), immagine della moneta (`guild_coin_images`, 0410, `/admin-livelli xp immagine_moneta`) come miniatura in saldo, cassa, giochi e info gilda; senza immagine la moneta di iYokai.
- `[x]` 15.4 Shop — `/shop list|buy|add-item|remove-item`, oggetti
  con prezzo e un ruolo opzionale da concedere all'acquisto
  → **Stato 04/10:** toglie le monete anche se il ruolo non viene dato (BUG-14); lista senza tetto (LIM-18).
  → **Stato 13/10:** sistemati (9.2, 9.12). Aggiunti scorte limitate, ruolo richiesto per comprare,
  `/admin-economia shop-edit` e conferma prima dell'acquisto (`/admin-livelli negozio`, spenta di base);
  migrazioni 0094 e 0095.
  → **Stato 27/10 (r10, 0340):** fatti anche ECO-063 (ruolo che scade: `durata_ruolo_ore`, giro ogni 5 minuti nel cog, dopo la scadenza si può ricomprare), ECO-065 (`posizione`), ECO-066 (`categoria`, filtro in `/monete shop list`), ECO-067 (oggetto «a elenco»: file `.txt` con una riga per acquisto, la riga la vede solo chi compra e arriva anche in DM; un file vuoto, con troppe righe o righe troppo lunghe non crea l'oggetto, torna libera se l'acquisto è rimborsato) ed ECO-068 (`risposta` con `{utente}` e `{oggetto}`). Prove: `tests/test_shop_catalogo_r10.py`.
  → **Stato 14/10 (giro correzioni):** la conferma vale per il prezzo mostrato (se cambia, `buy_item` con
  `prezzo_atteso` rifiuta senza addebito; il prezzo si legge con la riga bloccata); `item_id` va da 1 a 2147483647;
  il nome di soli spazi è rifiutato.
- `[x]` 15.5 Giveaway (con requisiti di ruolo/livello) — `/admin-giveaway`,
  pulsante persistente "Partecipa" (sopravvive a un riavvio del bot,
  registrato di nuovo per ogni giveaway ancora attivo), requisiti di
  livello E ruolo verificati insieme al momento dell'iscrizione
  → **Stato 27/10 (r10):** vincitori avvisati anche in thread, thread archiviati e chat vocali (`test_giveaway_thread_e_forum.py`); premio al massimo 200 caratteri (`MAX_PREMIO_GIVEAWAY`, `test_leveling_limiti.py`).
- `[x]` 15.6 Drop messages — piccola probabilità (0.5%) per
  messaggio idoneo, pulsante "primo che clicca vince", coin
  accreditati atomicamente
  → **Stato 04/10:** BUG-17 è un probabile falso allarme: va confermato con un test.
- `[x]` 15.7 Classifica mensile (via `period_key`, senza reset schedulato)
  → **Stato 27/10 (r10):** anche la classifica della settimana (`/level leaderboard period:Questa settimana`, LIV-058): una riga per settimana ISO in `leveling_activity` (es. `2026-W43`), le settimane di oltre 10 settimane fa si cancellano al decadimento settimanale.
- `[x]` 15.8 Classifica totale all-time
- `[x]` 15.9 Top 3 con medaglie, XP e/o coin a scelta
- `[x]` 15.10 **Classifica Gilde** (mensile + totale) — `/clan
  classifica` con scelta `period` ("Questo mese"/"Di sempre", stesso
  schema di `/leaderboard` personale): la variante totale ordina per
  `clans.total_xp` (cumulativo, mai azzerato); la variante MENSILE
  (era la voce mancante) ordina per `clan_monthly_xp`, una tabella
  per-periodo (`clan_id, period_key, xp_gained`) alimentata da
  `add_xp`/`apply_text_tick` insieme al totale — stesso pattern
  `period_key` senza reset schedulato di 15.7 per la classifica
  personale, non duplicato: `core.leveling_logic.period_key()`
  riusato direttamente. **ANNUNCIO AUTOMATICO in "bacheca clan"**
  aggiunto su richiesta esplicita dell'utente ("ogni mese, il bot
  pubblica in bacheca clan la top 3"): `/admin-economia annunci clan-set|disable`
  configura un canale per server, tick orario idempotente (uno
  annuncio per mese anche con riavvii) — stesso schema di 15.11
  sotto, tabella di configurazione separata
  (`clan_leaderboard_config`, non condivisa con quella personale:
  due bacheche indipendenti)
- `[x]` 15.11 Annuncio automatico dei vincitori a fine mese —
  `/monthly-winners set|disable`, podio XP e coin del mese appena
  concluso, tick orario idempotente (uno solo per mese anche con
  riavvii); la prima configurazione non annuncia retroattivamente il
  mese già passato
- `[x]` 15.12 Notifica di level-up per XP vocale — mandata nel canale
  vocale stesso (i canali vocali moderni hanno la propria chat
  integrata), l'unico posto sensato per un task periodico su più
  server
- `[x]` 15.13 Ruoli-premio per livello raggiunto — `/level-roles
  add|remove|list`, cumulativo (ogni ruolo fino al nuovo livello,
  non solo il più alto), agganciato sia a XP testuale sia vocale
  → **Stato 27/10 (r10):** la lista si sfoglia a pagine (`test_leveling_limiti.py`).
- `[x]` **15.14 SISTEMA GILDE / CLAN — intera sottosezione**
  → **Stato 15/10:** il tick vocale delle gilde raggruppa letture e scritture per server e per clan (M 9.18, PERF-4): due letture dei clan, una transazione per i tick, tre scritture per clan; una riga del registro di tesoreria per clan a ogni tick invece di una per membro.
  (motore economico di backend calibrato e testato — 10 XP + 4 coin
  a tick/minuto in vocale di gilda (×2 letterale del vocale normale),
  decadimento lineare dopo 3h filate
  nello stesso canale, tetto 720 tick/giorno, deficit di creazione
  15.000 coin/24h, costi canale 25k/50k/200k/800k — comandi Discord
  `/clan crea|info|membri|classifica|sciogli|tesoreria dona|
  tesoreria trasferisci|invita|espelli|promuovi|compra-canale|boost
  individuale|boost gilda`, il worker di eliminazione automatica per
  chi non colma il deficit in tempo, i ruoli Discord Capo Clan/Admin
  Clan, l'acquisto di canali extra con doppio requisito coin + ore
  vocali accumulate dalla gilda, i boost XP/coin ×2/24h individuali e
  di gilda, e ORA anche il trasferimento tesoreria→tesoreria tra due
  gilde dello STESSO owner, ANCHE cross-server — un debito di
  documentazione trovato e chiuso: il repository esisteva già da
  prima, non era mai stato collegato a nessun comando)
  → **Stato 27/10 (r10):** tutte le voci sotto sono chiuse e provate.
  - `[x]` Creazione gilda + categoria privata dedicata — `/clan crea`
    valida il tag, crea la categoria Discord (view negata a
    `@everyone`, concessa al fondatore e al bot) PRIMA di scrivere il
    record (se la categoria fallisce non resta un clan senza spazio
    reale), poi `create_clan` con deficit di creazione e finestra di
    grazia di 24h
    → **Stato 27/10 (r10):** `defer()` per primo e categoria tolta se il database rifiuta (`test_clan_defer.py`); nome al massimo 64 caratteri (`test_leveling_limiti.py`).
  - `[x]` Eliminazione automatica se il deficit non è colmato in
    tempo — `core/economia/guild_clan_expiry_worker.py` (nuovo, tick orario):
    elimina canali + categoria Discord (se esistono ancora) e poi il
    record, per i clan non ufficializzati la cui finestra è scaduta
    → **Stato 27/10 (r10):** un trasferimento che copre il deficit rende la gilda ufficiale (`test_clan_finanziato_con_trasferimento.py`).
  - `[x]` Ruoli Capo Clan / Admin Clan — **pari tra gilde diverse**
    (`core/economia/guild_clan_role_service.py`, nuovo): un ruolo Discord
    condiviso "Capo Clan" e uno "Admin Clan" per TUTTO il server,
    riusati da ogni clan (Discord non permette due ruoli alla stessa
    posizione) — l'isolamento reale passa dagli OVERWRITE PER-UTENTE
    sulla categoria del proprio clan (`sync_member_clan_role`/
    `clear_member_clan_presence`), mai dal ruolo condiviso in sé, che
    non dà nessun permesso su nessun canale. Applicato a `/clan crea`
    (Capo Clan al fondatore), `/clan invita` (accesso base),
    `/clan promuovi` (Admin Clan + overwrite estesi o declassamento),
    `/clan espelli` e `/clan sciogli` (rimozione completa)
    → **Stato 27/10 (r10):** `/clan promuovi` assegna anche Co-Owner, uno per gilda (`test_clan_co_owner.py`). SEC-17 corretto il 04/10.
  - `[x]` Isolamento totale: nessun capo/admin può agire su altre
    gilde — ogni comando di gestione membri recupera SEMPRE la gilda
    del chiamante via `get_member_clan_in_guild` e opera solo sulla
    categoria/membri di quella gilda; un Admin Clan non può espellere
    un altro Admin Clan (serve il Capo), solo il Capo Clan può
    promuovere/retrocedere
  - `[x]` Comandi di gestione membri: `/clan invita` (Capo/Admin,
    rispetta il tetto `max_members`, rifiuta chi è già in un'altra
    gilda del server), `/clan espelli` (Capo/Admin, il Capo Clan non
    può essere espulso, un Admin non può espellere un altro Admin),
    `/clan promuovi` (solo Capo Clan, ruolo admin/mod/member, rispetta
    i tetti `MAX_ADMINS_PER_CLAN`/`MAX_MODS_PER_CLAN` in
    `guild_clan_logic.py`)
    → **Stato 27/10 (r10):** `/clan invita` manda un invito con bottoni, entra solo chi accetta; c'è `/clan lascia` (`test_clan_invito_e_lascia.py`).
  - `[x]` Guadagno ×2 XP e coin — vocale: `guild_clan_voice_worker.py`
    applica il tick per la presenza vocale (agganciato a
    `clan_voice_activity_repo`), ×2 LETTERALE rispetto al vocale
    normale (`TICK_XP=10`/`TICK_COINS=4` in `core/economia/guild_clan_logic.py`
    contro `VOICE_XP_PER_MINUTE=5`/`VOICE_COINS_PER_MINUTE=2` in
    `core/economia/leveling_logic.py` — corregge una discrepanza reale trovata
    in una sessione precedente: la prima versione usava 30 XP/2 coin,
    un target mensile assoluto (500-750k XP/mese) invece del ×2
    dichiarato qui, mai un rapporto ×6 XP/×1 coin come si era finito
    per implementare). Testuale: `GuildClanRepository.apply_text_tick`
    agganciato a `on_message` in `cogs/leveling/leveling.py`, ×2
    letterale sull'XP (30 contro i 15 del testo normale), stesso
    cooldown 60s, NESSUNA coin (come nel testo normale) e NESSUN
    boost applicato (individuale/di gilda restano scoped al solo tick
    vocale, confermato in Fase 54)
    → **Stato 27/10 (r10):** niente tick da soli, assordati, in AFK o con compagnia tutta muta (`test_guild_clan_voice_worker.py`).
  - `[x]` Tesoreria: **a SENSO UNICO per design** — solo membro ->
    gilda (`/clan tesoreria dona`, scala il saldo personale e
    accredita la tesoreria, ufficializzando il clan in automatico se
    il deficit viene colmato), MAI gilda -> membro (nessun prelievo
    individuale, confermato esplicitamente dall'utente quando il
    repository fu scritto — non è una voce mancante, è la regola).
    Log movimenti consultabile via `/clan info`. Il bisogno di
    "premio evento" che questa voce indicava erroneamente come
    lacuna è già servito da un percorso diverso e corretto: la cassa
    DI SERVER (§15.15, non la tesoreria di un singolo clan) via
    `/assegna-lobby`/`/assegna-winner` — chiarito esplicitamente
    dall'utente in questa sessione, correggendo un fraintendimento di
    una sessione precedente
    → **Stato 27/10 (r10):** `/clan info` mostra gli ultimi cinque movimenti (`test_clan_storico_e_scioglimento.py`).
  - `[x]` Trasferimento tesoreria→tesoreria tra due gilde dello
    STESSO owner, **ANCHE cross-server** — `core.repositories.
    guild_clan_repo.transfer_between_treasuries` esisteva già da una
    sessione precedente (clan con ID GLOBALE non per server proprio
    per questo) ma non era mai stato collegato a nessun comando
    Discord né tracciato in questo schema: **debito di
    documentazione trovato e chiuso in questa sessione**, non un
    pezzo nuovo. `/clan tesoreria trasferisci <tag_destinazione>
    <importo>`: solo il Capo Clan, cerca il tag tra TUTTE le gilde
    (di QUALUNQUE server) di cui il chiamante è owner
    (`list_clans_owned_by`, nuovo) — l'UNICA condizione è lo stesso
    owner, mai lo stesso server (confermato esplicitamente
    dall'utente quando il repository fu scritto): senza questo
    comando le coin di una seconda gilda su un altro server
    resterebbero bloccate per sempre lì
    → **Stato 27/10 (r10):** blocchi sempre nello stesso ordine, nessuno stallo tra trasferimenti opposti (`test_clan_135_scritture_atomiche.py`); vedi anche BUG-15 sopra.
  - `[x]` Decadimento mensile 10% sulla tesoreria NON spesa —
    `guild_clan_treasury_decay_worker.py`, idempotente per periodo
    (`clans.last_decay_period`), calcolo atomico sotto `FOR UPDATE`,
    deposita il delta nella cassa di server (SPEC.md §15.15). **Bug di
    race condition trovato e corretto in questa sessione**:
    `apply_monthly_decay` restituiva solo il nuovo saldo, costringendo
    il worker a calcolare il delta verso la cassa usando il saldo
    "stale" letto da `list_officialized_clans()` (NON sotto lock) —
    se una donazione arrivava tra quella lettura e il lock, il delta
    depositato in cassa era sbagliato. Corretto seguendo lo stesso
    pattern già usato da `LevelingRepository.apply_weekly_decay`:
    `apply_monthly_decay` ora restituisce `(saldo_prima, saldo_dopo)`,
    entrambi letti sotto lo stesso `FOR UPDATE`, e il worker calcola
    il delta da questa coppia
    → **Stato 27/10 (r10):** la gilda decade solo dopo un mese intero (`test_decadimenti_primo_periodo.py`).
  - `[x]` Acquisto canali: testuale / vocale / forum — `/clan
    compra-canale <tipo> [nome]`, Capo/Admin Clan, crea il canale
    Discord VERO dentro la categoria del clan PRIMA di scalare la
    tesoreria (stesso ordine di `/clan crea` con la categoria — se la
    creazione fallisce non resta una spesa senza contropartita), poi
    `increment_channels_unlocked`
    → **Stato 27/10 (r10):** costo e sblocco in una sola scrittura condizionata, due comandi insieme addebitano una volta e se Discord non crea il canale la tesoreria torna com'era (`test_doppio_clic_premium_e_canale.py`).
  - `[x]` Costo coin raddoppiato/quadruplo per canale successivo
    (25.000 → 50.000 → 200.000 → 800.000) — applicato da `/clan
    compra-canale` via `next_channel_unlock_cost`
  - `[x]` Requisito **ore vocali accumulate in gilda** come sblocco
    canale — separato dal guadagno XP/coin: nuova colonna
    `clans.total_voice_ticks` (persona-tick, non per singolo membro),
    incrementata ad OGNI tick vocale di gilda indipendentemente dal
    decadimento/tetto giornaliero (la presenza conta comunque, a
    differenza della ricompensa), soglie 12h/24h/96h/384h
    (`VOICE_HOURS_REQUIRED` — la stessa scala persona-ora da cui
    erano già stati derivati i costi in coin, ora resa un requisito
    verificato) verificate da `/clan compra-canale` insieme al costo
  - `[x]` Boost individuale acquistabile (D23, #146) — `/clan boost
    individuale tipo:<exp|coin|super>`, QUALUNQUE membro (paga dal
    proprio saldo per il proprio guadagno), ×2 per 24h, coin personali:
    **exp 6.000**, **coin 6.000**, **super 10.000** (exp + coin). Si
    applica SOLO al proprio tick vocale di gilda (mai al leveling
    generale del server); exp raddoppia solo gli XP, coin solo le coin.
  - `[x]` Boost di gilda acquistabile (D23, #146) — `/clan boost gilda
    tipo:<exp|coin|super>`, Capo/Admin Clan, ×2 per 24h dalla
    tesoreria: **exp 60.000**, **coin 60.000**, **super 100.000**; si
    applica al tick di TUTTI i membri. Individuale e di gilda si
    moltiplicano tra loro sullo stesso beneficio (×4 totale).
  - `[x]` Regola d'acquisto (D23): per ambito, un boost si compra solo se
    NESSUNO dei suoi benefici è già attivo (coin attivo: solo exp; exp
    attivo: solo coin; super o exp+coin attivi: niente; il super non si
    compra con exp o coin attivi). Controllo sotto la riga bloccata:
    due acquisti insieme dello stesso beneficio, ne passa uno solo; se
    rifiutato nessun addebito. Nessuna somma delle durate: la scadenza
    è sempre adesso + 24h. Colonne: `boost_exp_expires_at`,
    `boost_coin_expires_at` (membro), `guild_boost_exp_expires_at`,
    `guild_boost_coin_expires_at` (gilda); la migrazione 0020 copia la
    scadenza di prima in entrambe (il boost di oggi diventa un super);
    le colonne vecchie restano ma non si usano più. La scheda del clan
    mostra i boost di gilda attivi per tipo.
  - `[x]` Comandi: `/clan crea|info|membri|classifica|sciogli|
    tesoreria dona|tesoreria trasferisci|invita|espelli|promuovi|
    compra-canale|boost individuale|boost gilda` — tutti i comandi
    previsti per §15.14 sono scritti, nessuna voce mancante (la
    tesoreria resta a senso unico per design, vedi sopra)
    → **Stato 27/10 (r10):** c'è `/clan lascia`; sciogliere o far scadere la gilda toglie i ruoli a tutti gli ufficiali (`test_clan_storico_e_scioglimento.py`).
- `[x]` **15.15 Decadimento economico + cassa di server** (scope
  emerso in conversazione con l'utente dopo la stesura iniziale
  dello schema, non presente nell'elenco originale)
  → **Stato 27/10 (r10):** tutte le voci sotto sono chiuse e provate.
  - `[x]` Decadimento settimanale 10% sui coin PERSONALI di
    QUALUNQUE membro del server (in un clan o no) — logica pura
    (`apply_weekly_personal_decay`, `week_key` in
    `core/economia/leveling_logic.py`: mai negativo, mai sotto 1, sempre
    intero — 10% di 105 → 10 o 11, mai 10,5), persistenza atomica
    (`LevelingRepository.apply_weekly_decay`, colonna
    `last_weekly_decay_period` per riga) e worker (
    `core/economia/weekly_personal_decay_worker.py`, stesso pattern tick
    orario/idempotente per periodo del worker di tesoreria di clan)
    tutti fatti e testati
    → **Stato 27/10 (r10):** il primo decadimento arriva dopo una settimana intera (`test_decadimenti_primo_periodo.py`).
  - `[x]` Cassa di server: `core/repositories/guild_chest_repo.py`
    (tabelle `guild_chest` + `guild_chest_ledger`), alimentata da
    ENTRAMBI i decadimenti — quello settimanale personale
    (`weekly_personal_decay_worker`) e quello mensile della
    tesoreria di clan (`guild_clan_treasury_decay_worker`, aggiornato
    per depositare il delta nella cassa del server del clan). Saldo
    e ultimi movimenti consultabili con `/cassa saldo`
  - `[x]` Uso della cassa: premi per eventi organizzati nel server
    e/o acquisto di mesi di bot premium — lo sblocco premium è
    fatto (`/cassa sblocca-premium`); i premi evento sono fatti con
    due comandi distinti: `/assegna-lobby <importo>` (premio
    partecipazione — accredita `importo` coin a CIASCUN membro
    presente in un canale vocale nell'istante in cui il comando
    viene eseguito, bot esclusi; se nessuno è in vocale o la cassa
    non basta per l'intero gruppo non viene assegnato nulla) e
    `/assegna-winner <membro> <importo>` (premio vincitore —
    accredita `importo` coin a un singolo membro scelto), entrambi
    riservati a chi ha `manage_guild` e a spesa dalla cassa di
    server (non dalla tesoreria di un clan)
    → **Stato 27/10 (r10):** `defer()` per primo, addebito e accrediti in una sola transazione (`test_assegna_lobby_tutto_o_niente.py`).
  - `[x]` Sblocco premium a doppio cancello: **tempo** dal join del
    bot nel server (1° mese dopo 6 mesi, 2° dopo 1 anno, 3° dopo 2
    anni, confermato da `core.premium_pricing_logic.TIER_MONTHS_
    REQUIRED`) **E** costo in coin dalla cassa (500.000/5.000.000/
    50.000.000 sotto i 1.000 membri, ×10 per fascia successiva —
    numeri confermati dall'utente), arrotondato in eccesso a
    multipli di 25.000. `core.premium_purchase_service.
    purchase_premium_tier` orchestra i controlli (tempo, tier già
    comprato, saldo) prima di toccare la cassa; `guild_has_premium_
    access` in `core/abbonamenti/premium.py` ora controlla anche questo stato
    oltre alla whitelist manuale — comando: `/cassa sblocca-premium`
    → **Stato 27/10 (r10):** due clic insieme addebitano una volta (`test_doppio_clic_premium_e_canale.py`).

## §16 FUN & IMMAGINI — SFW presente; NSFW da fare (fase F11)

- `[x]` 16.1 Mini-giochi — `/fun coinflip`, `/fun dice [facce]`,
  `/giochi rps` (carta/forbici/sasso contro il bot), `/fun 8ball
  <domanda>`. A differenza di Ship/Rate (deterministici via hash,
  §16.5/§16.7), qui il risultato è genuinamente casuale ad ogni
  chiamata — è il punto di un mini-gioco (`core/giochi/minigames_logic.py`,
  ogni funzione riceve un `random.Random` dal chiamante, mai
  `random` globale usato direttamente, per restare testabile con un
  seed). **Sotto-comandi di un gruppo `/fun`, non comandi top-level
  separati** — vedi la nota tecnica sotto 16.8
- `[x]` 16.2 Image manipulation — `/immagini grayscale`, `/immagini invert`,
  `/immagini blur [raggio]`, `/immagini pixelate [dimensione-blocco]`, tutti
  con priorità allegato > utente menzionato > avatar dell'autore
  (`core/immagini/image_manipulation.py`, funzioni pure Pillow che restituiscono
  `bytes | None`, mai un'eccezione — `None` se l'input non è
  un'immagine apribile, stesso pattern di `core/immagini/image_thumbnail.py`).
  Validazione su tipo MIME e dimensione massima (15 MB) dell'allegato
  prima di elaborare. Il calcolo Pillow (CPU-bound) gira in
  `asyncio.to_thread(...)` nel cog, mai nel modulo `core/` puro.
  Sotto-comandi del gruppo `/fun` esistente — vedi nota tecnica sotto
  16.8, nessun nuovo slot top-level consumato
  → **Stato 04/10:** SEC-20 corretto il 04/10 (`b2303a5`). (da verificare live)
- `[x]` 16.3 Comandi meme — `/immagini meme [top-text] [bottom-text]`,
  stile classico Impact (testo bianco, contorno nero) su qualunque
  immagine (allegato > utente menzionato > avatar autore), testo
  automaticamente a capo se troppo lungo (`core/giochi/meme_logic.py`,
  `ImageFont.load_default(size=...)` di Pillow, nessun file `.ttf`
  incorporato nel repository). Richiede almeno uno tra top/bottom
  text, altrimenti messaggio d'errore effimero. Stesso gruppo `/fun`,
  nessun nuovo slot top-level
- `[x]` 16.4 Comandi animal — `/immagini animal <specie>` (cane/gatto/
  volpe), immagine casuale da tre API pubbliche GRATUITE, nessuna
  chiave richiesta: dog.ceo, thecatapi.com, randomfox.ca
  (`core/giochi/animal_fetcher.py` interpreta le risposte con `core/animal_
  api_logic.py`, logica pura testata senza rete con un server
  aiohttp finto — stesso principio già seguito per Twitch/YouTube).
  Restituisce un messaggio d'errore effimero (non un'eccezione) se
  la richiesta fallisce. Sotto-comando del gruppo `/fun` esistente,
  nessun nuovo slot top-level
  → **Stato 04/10:** nessun `defer` (LIM-24).
  → **Stato 27/10 (r10):** controllato nel codice e con i test: i problemi dello stato 04/10 sono corretti (vedi `REGISTRO_RISOLTE.md`).
- `[x]` 16.5 Ship — percentuale deterministica via hash, non casuale
  ad ogni chiamata
- `[x]` 16.6 Howgay — deliberatamente non fatto: troppo vicino a un
  attributo protetto (l'orientamento sessuale) per un giochino
  casuale, anche se comune in altri bot Discord
  → **Stato 04/10:** resta non fatto per il motivo scritto. Alternativa pianificata: misuratore casuale a tema libero, senza attributi protetti (NF-40).
  → **Stato 28/10 (r12):** alternativa fatta (D18): `/fun misura` (23.16), tema libero e stabile per il giorno, rifiuta i temi su caratteristiche protette. Test: `tests/test_coin_games_logic.py`.
- `[x]` 16.7 Rate — punteggio 0-10 deterministico via hash
- `[x]` 16.8 Altri comandi di intrattenimento classici — `/fun joke`,
  `/fun citazioni caso fonte:famose` (ex `/fun quote`), `/fun fact`, contenuto testuale curato a mano
  (`core/giochi/classic_entertainment_logic.py`), nessuna dipendenza esterna
  o chiave API richiesta (a differenza di §16.4/§16.9, che hanno
  bisogno di immagini vere da un servizio esterno). **Nota tecnica
  importante, vale anche per 16.1**: il bot era già a 96 comandi
  slash TOP-LEVEL su un limite GLOBALE di Discord di 100 (verificato
  con una prova reale, non solo letto sulla documentazione — caricare
  tutti i cog insieme e contare `bot.tree.get_commands()`). 7 nuovi
  comandi separati avrebbero sfondato il limite, con lo stesso
  identico effetto silenzioso di un nome duplicato: il cog caricato
  DOPO quello che sfonda il limite fallisce la registrazione senza
  errore visibile (`load_all_cogs` lo cattura e lo logga, non lo fa
  risalire). Per questo tutti i comandi di 16.1/16.8 vivono sotto UN
  SOLO gruppo (`cogs/fun/entertainment.py`, `/fun ...`), che consuma
  un solo slot top-level indipendentemente da quanti sotto-comandi
  contiene. Aggiunta una guardia di regressione in
  `tests/test_cog_manager_load_all.py` che fa fallire la suite se il
  totale supera 100 e avvisa se supera 90 — qualunque comando FUTURO
  di §16 (16.2/16.3/16.4/16.9) andrà sotto questo stesso gruppo o un
  gruppo analogo, non come nuovo comando top-level
  → **Stato 04/10:** Correzione al testo: i comandi di primo livello erano 97, non 96.
- `[x]` 16.9 Ricerca immagini SFW — `/immagini search-image <query>`, via
  Pixabay (`PIXABAY_API_KEY`, opzionale come Twitch/YouTube ma —
  a differenza di quelle — il comando non può funzionare affatto
  senza: risponde spiegando come attivare la chiave gratuita invece
  di restare silenziosamente inutilizzabile). `safesearch=true`
  impostato SEMPRE nella richiesta: è Pixabay stesso, lato server, a
  garantire risultati SFW (`core/immagini/image_search_fetcher.py`/`core/
  image_search_logic.py`, logica pura testata senza rete). Sotto-
  comando del gruppo `/fun` esistente, nessun nuovo slot top-level
  → **Stato 04/10:** nessun `defer` (LIM-24); condizioni d'uso di Pixabay non rispettate (LIM-48).
  → **Stato 27/10 (r10):** controllato nel codice e con i test: i problemi dello stato 04/10 sono corretti (vedi `REGISTRO_RISOLTE.md`).
- `[x]` 16.11 Voci piccole SFW (#131, r5) — `cogs/fun/fun_extra.py`:
- `[x]` 16.12 Preferenze delle GIF (catalogo #131 FUN-138, D124, r1guidata) — `/gif preferenze`: genere dei personaggi, preferiti scelti dal catalogo `data/gif_personaggi.json` con completamento (massimo 10), tipo anime / non anime / entrambi. Tabella `gif_preferenze` (0920) nel registro dei dati (esportabile, cancellabile). `ServizioGif.prendi(voce, preferenze)` adatta la ricerca solo per le fonti a testo libero (Giphy); senza preferenze o senza una fonte adatta tutto resta come prima.
  `/fun scegli`, `numero`, `testo` (largo, corsivo, grassetto corsivo,
  gotico, gotico grassetto, doppio tratto, maiuscoletto, emoji, applauso,
  separato, owo), `casuale` (preferiresti, argomento, consiglio, oggetto
  magico), `scherzo` (lancia, presa in giro, Google), `effetto`
  (arcobaleno, R.I.P., ricercato, triggered). In più `/fun dice formula`
  (3d6+2), `/fun joke tema`, `/fun fact animale`; `8ball` e `meme` con
  massimo di lunghezza e senza menzioni. Logica in
  `core/giochi/fun_extra_logic.py` e `core/immagini/image_effects_logic.py`. Restano
  fuori (servono API/chiavi o spazio nel gruppo): FUN-049..057, 066..073,
  giochi di gruppo (FUN-007..021),
  telefono (FUN-079).
  → **Fatto (r21gif, B1 di #131, D70):** GIF di reazione e azione (FUN-081..135, 137, 139). `core/giochi/gif_catalogo.py` + `data/gif_catalogo.json` (29 reazioni, 26 azioni, nomi it/en, sinonimi, categoria per fonte); `core/giochi/gif_fonti.py` legge `config/gif_fornitori.env` (ambiente vince sul file, `GIF_<NOME>_ATTIVO`, `GIF_ORDINE`) e dà una GIF con `safe_get`, cache con tetto (20 GIF per voce, 300 voci, 6 ore), giro tra le fonti accese e ripiego, riposo di 60 s per la fonte muta. Adattatori: nekos.best, purrbot.site, waifu.pics, otakugifs, nekos.life (spenta), Giphy (spenta, serve chiave e permesso). Solo SFW: indirizzi sempre nella parte SFW, `rating=g`, parole per adulti bloccate, domini https ammessi per fonte. Crediti nel footer (e link se la fonte lo dà; «Powered by GIPHY»). `cogs/fun/gif.py`: `/gif reazione` (completamento locale 25, testo ≤200, senza menzioni), `/gif azione` (utente obbligatorio; blocco bot e sé stessi; ping solo al bersaglio; bottone «Ricambia» 10 minuti, solo il bersaglio, una volta), `/gif privacy` (consenti/blocca tutti, blocca/sblocca un utente, elenco; massimo 25 blocchi; sempre nascosto; funziona a modulo spento). Migrazione 0570 (`gif_privacy`, `gif_blocchi`, in `data_registry`). FUN-139: nessun codice, `/admin-bot politica` su `gif azione`. Voci senza fonte oggi (dab, salta, canta, supplica, sposa, fragola, rose, arresta, massaggio, ruba, rombo): restano nel catalogo e rispondono «non trovo una GIF»; si coprono con Giphy o una raccolta propria. Klipy e waifu.im: nel file di configurazione, senza adattatore (documentazione non verificata). FUN-136 e 138: fuori (138 scartata dal disegno). Test: `test_gif_fonti`, `test_gif_catalogo`, `test_gif_comandi`.
  → **Fatto (r21fun, B2 di #131, D70):** FUN-026 `/fun coinflip quante:1-10` (striscia PNG con la moneta del server, `core/giochi/fun_piccoli_logic.py`), FUN-009 `/giochi minato` (5x5, 7x7, 9x9, spoiler), FUN-020 `/fun ship tema:amicizia`, FUN-033 `/fun joke tema:chuck` (`data/barzellette_chuck.json`), FUN-072 `/fun casuale tipo:classe gioco:` (`data/giochi_classi.json`).
  → **Fatto (r21fun, B3 di #131, D70):** tabella `fun_punteggi` + `fun_mazzi` (0571, `core/repositories/fun_gare_repo.py`, `core/giochi/fun_gare_logic.py`): FUN-015 `/giochi dado vista:` (un tiro al giorno, `ON CONFLICT DO NOTHING`), FUN-018 `/giochi spinner` (bottone, 1 giro all'ora controllato nella stessa istruzione, record della settimana), FUN-016 `/giochi mazzo` (52 carte, `FOR UPDATE`), FUN-003 `/admin-giochi punteggi azzera` (conferma a due tasti, livello ricontrollato). Nessuna puntata.
  → **Fatto (r22fun, B6 di #131, D70):** quiz FUN-001/002/004 `/giochi quiz avvia domande: tema: punti: secondi:` (una partita per canale, 4 bottoni A-D, una risposta a testa, punti con una INSERT `aggiungi_punti`), `/giochi quiz classifica` (settimana o sempre, in `fun_punteggi`), 30 domande integrate in `data/quiz_base.json` (videogiochi, cultura, scienza); FUN-005 `/admin-giochi quiz carica|elenca|rimuovi` (CSV/JSON ≤100 KB, 300 domande per server, tetto sotto blocco di transazione); FUN-006 `/admin-giochi quiz regole` (punti 1-50, secondi 10-120, mostra risposta, il bot gioca al 60%). Migrazioni 0572 (`fun_impostazioni`, `quiz_impostazioni`), 0573 (`quiz_domande_server`). Test: `test_fun_quiz`.
  → **Fatto (r22fun, B7 di #131, D70):** FUN-011 `/giochi battitura durata:` (sala d'attesa `cogs/fun/_lobby.py`, testo come immagine Pillow, tempo da `message.created_at`, precisione `difflib` ≥0,95, record in `fun_punteggi` con `registra_massimo`; `on_message` guarda solo il canale di una partita), FUN-012 `/admin-giochi battitura aggiungi|elenca|rimuovi` (finestra a 1 campo ≤300, 8-25 parole, tetto 50 per server sotto blocco di transazione; tetto Premium di D59 non collegato: da fare con `dev-core`), FUN-010 `/giochi acronimi giocatori: turni:` (3-10 giocatori, frasi nascoste da finestra, voto anonimo con menu, punti in `fun_punteggi`). Partite in memoria, una per canale. Migrazione 0574 (`battitura_testi`). Test: `test_fun_gruppo`.
  → **Fatto (r22fun, B8 di #131, D70):** FUN-007/008 gioco di carte «Frasi a sorpresa» (nome nostro, carte originali in `data/carte/` base, nerd, gamer, adulti: nessuna carta di altri giochi). `/giochi carte avvia pacchetto: punti: modo:` (sala 3-10, mano di 7 carte aperta da «Le mie carte» con un messaggio nascosto nuovo a ogni clic, risposte anonime numerate, `modo:giudice` a turno o `voto` di tutti, una carta e un voto a testa, punti finali in `fun_punteggi`), `/admin-giochi carte pacchetti` (base/nerd/gamer/adulti). Il pacchetto adulti è spento di base e parte solo se acceso nel server E in un canale con limite d'età. Migrazione: colonne già in 0572 (`fun_impostazioni`). Test: `test_fun_carte`.
  → **Fatto (r22fun, B9 di #131, D70):** `/web scheda tipo: nome:` (cog `cogs/fun/schede_giochi.py`, logica `core/giochi/schede_giochi_logic.py`; sottocomando di `/web` registrato dal mio cog, senza toccare `cogs/utility/web.py`): Pokémon (PokéAPI, nome italiano o simile, bottone «Debolezze» calcolato in locale), Anime e Manga (AniList GraphQL, descrizione ≤1000, solo link e copertina, `isAdult` solo in canali con limite d'età), Magic (Scryfall, `Accept`+`User-Agent`, 100 ms fra richieste, immagine intatta), Hearthstone (HearthstoneJSON), osu! (OAuth client credentials, token in memoria, ≥1 s fra richieste), Fortnite (fortnite-api.com con chiave). Nuova `safe_http.safe_richiesta` (GET/POST con intestazioni, nessun redirect, log senza query né testo d'errore). Cache comune `cache_esterna` (0575, pulizia giornaliera nel registro dati): 7 giorni Pokémon, 24 h anime/manga/carte, 10 min osu!/Fortnite. osu! e Fortnite si accendono solo con la chiave in `config/giochi_servizi.env` (`GIOCHI_OSU_KEY=client_id:secret`, `GIOCHI_FORTNITE_KEY`); `GIOCHI_<SERVIZIO>_ATTIVO=no` spegne. Test: `test_fun_schede_giochi`.
  → **Fatto (r21fun, B4 di #131, D70):** FUN-049/050/051 `/immagini animal specie: quante:1-5` (Uccello da Pixabay come file, Sorpresa fra le quattro; `ImageSearchFetcherService.fetch_immagini`, tetto 8 MiB in tutto), FUN-052/054 `/immagini foto tema:cibo|buonumore` (query curate, `safesearch`, stessa pausa di 10 s), FUN-035 `/immagini xkcd numero:` (`core/giochi/xkcd_fetcher.py`: `safe_get`, immagine solo da imgs.xkcd.com, cache, credito CC BY-NC 2.5). Foodish e shibe.online non usati.
  → **Fatto (r21fun, B5 di #131, D70):** FUN-062/064 `/immagini effetto` +7 scelte (Pingato tutti, Specchio, Seppia, Pixel art, Cornice, Vignetta, Neon: grafiche nostre, `core/immagini/image_effects_logic.py`, Pillow in `run_image_task`), FUN-063 `/fun scherzo` +3 (Tutto in spoiler, Barra di caricamento, Brindisi; **Nitro finto scartato**). **Non fatta:** FUN-030 `/fun citazioni caso immagine:` (il comando `fun citazioni` di D69 non è su main: va fatta quando c'è).
  → **Fatto (r23fun, B10 di #131, D70):** FUN-053/055 `/immagini post comunita:` (elenco chiuso di 15 comunità Lemmy in `data/lemmy_comunita.json`, `core/alert/lemmy_logic.py`: `api/v3/post/list` senza chiave con `safe_get`, solo immagini https, scarta nsfw del post o della comunità, rimossi e cancellati; cache comune 15 minuti; embed con autore, comunità e link alla fonte; bottone «Segnala»: una per persona, con 3 persone il post si nasconde; migrazione 0576 `immagini_segnalazioni`, in `data_registry`). FUN-056/065 `/gif cerca testo: tema:` (ricerca libera solo SFW con le fonti in `FONTI_RICERCA`, oggi Giphy con la sua chiave e `rating=g`; pausa di 5 s). Spenti di base: chiavi `fun_immagini_post` e `fun_gif_cerca` (`SETTINGS_SCHEMA`, scheda «fun» in `SCHEDE`, comando `/admin-giochi servizi`). **Non fatto:** adattatore Klipy (la documentazione ufficiale non è leggibile senza JavaScript e manca il permesso scritto di D70): si aggiunge a `FONTI_RICERCA` con il suo adattatore. Test: `test_immagini_comunita`, `test_gif_cerca`.
  → **Fatto (r1fun, #131, D111, D117):** FUN-019 battaglia a turni tra due utenti `/giochi sfide battaglia` e `battaglie` (`core/giochi/battaglia_logic.py`, `cogs/fun/battaglia.py`, migrazione 0840; puntata in una sola transazione per entrambi). Test: `test_battaglia_fun`.
  → **Fatto (r1fun, #131, D111, D117):** FUN-017 auto da collezione `/auto catalogo|compra|garage|vedi|potenzia|gara|foto|foto-togli` e `/admin-giochi auto togli-foto` (`core/giochi/auto_logic.py`, `core/immagini/auto_image.py`, `core/repositories/auto_repo.py`, `cogs/fun/auto.py`, migrazione 0841: garage e foto ricodificata). Test: `test_auto_fun`.
  → **Fatto (r2log029, D122, #131):** controllo automatico delle foto per contenuti per adulti: prima di salvare (e alla prossima visualizzazione delle foto già salvate) la foto ricodificata va allo snodo AI, tipo `moderazione_immagine` (`core/immagini/auto_foto_controllo.py`, `ServizioAI.modera_immagine`, `core/ai/ai_moderazione_immagini.py`, migrazione 0902). Per adulti: rifiutata o tolta, con la richiesta di un'altra foto. Controllo non disponibile: la foto passa come prima (D123). Test: `test_auto_foto_controllo_fun017`.
  → **Fatto (r1fun, #131, D111, D117):** FUN-013/014 tela di pixel `/tela vedi|colora|pixel|stato`, `/admin-giochi tela azzera|togli-utente|blocca|sblocca|impostazioni`, pagina pubblica `/tela/<server>` (`core/giochi/tela_logic.py`, `core/giochi/tela_image.py`, `core/repositories/tela_repo.py`, `cogs/fun/tela.py`, `core/pannello/web_panel_tela.py`, migrazione 0842). Test: `test_tela_fun`.
  → **Fatto (r24fun, B12 di #131, D70):** FUN-079/080 telefono tra server, spento di base (`fun_telefono`, scheda «fun»). `/admin-giochi telefono canale|consenso|blocca|registro`, `/fun telefono chiama|riaggancia|segnala` (cog `cogs/fun/telefono.py`, logica `core/giochi/telefono_logic.py`, repo `telefono_repo`, migrazioni 0579-0580). Consenso doppio: l'admin accende, il server chiamato accetta con bottoni (60 s). Un webhook per canale creato a ogni chiamata e tolto alla fine (anche al riavvio); durata max 1 h, 10 min di silenzio; effetti capovolto/mescolato/owo/emoji sui messaggi del chiamante. Inoltro: niente menzioni, link e inviti tolti, allegati come indirizzi, parole vietate del server che riceve, blacklist del bot, utenti bloccati, un messaggio ogni 2 s, coda 5/2 s; su 10015/403 la chiamata si chiude. Contenuto per adulti mai verso canali senza limite d'età. Registro: solo server, ora, durata (14 giorni, `data_registry`). Test: `test_telefono`.
  → **Fatto (r23fun, B11 di #131, D70):** FUN-076 `/admin-musica suono-ruoli suono: modo: ruolo:` (consenti / vieta / togli / mostra; massimo 20 ruoli per suono con blocco `pg_advisory_xact_lock`; il divieto vince, se c'è un ruolo consentito servono quelli, l'amministratore passa sempre; controllo in `/music suono`; un ruolo cancellato esce dalle regole; `core/ruoli/suoni_ruoli_logic.py`, `suoni_ruoli_repo`). FUN-071 `/web turni gioco:` (`core/giochi/turni_logic.py`, `cogs/fun/turni_giochi.py`): Splatoon 3 da splatoon3.ink (2 turni per modalità, Salmon Run, cache comune 15 minuti, orari di Discord) e reset settimanali di WoW calcolati (Stati Uniti martedì 15:00 UTC, Europa mercoledì 04:00 UTC: da confermare dal vivo); Splatoon 2 non fatto (fonte senza dati recenti). FUN-021 `/giochi smash` (`core/giochi/smash_logic.py`, `cogs/fun/smash.py`): solo canali con limite d'età, personaggio a caso dai 1000 più amati di AniList e solo se ogni numero scritto nell'età è almeno 18, link alla pagina (nessuna immagine nostra), bottoni Smash/Pass, un voto a testa per personaggio e settimana (`smash_voti`). FUN-057 `/immagini fusione a: b:` (`core/giochi/fusione_logic.py`, `cogs/fun/fusione.py`): nome fuso + le due immagini ufficiali di PokéAPI affiancate con Pillow (`safe_richiesta_byte`, `safe_open_image`, `run_image_task`), pausa 10 s; **rischio sul marchio Pokémon: decide l'owner**. Migrazione 0577 (`suoni_ruoli`, `smash_voti`, in `data_registry`). Test: `test_suoni_ruoli`, `test_web_turni`, `test_giochi_smash`, `test_immagini_fusione`.
  → **Fatto (r2fun, D127, D129):** FUN-075 `/music suono-altri` (menu con anteprima testuale, «Ascolta in anteprima» e «Invia») e `/admin-musica suono-condividi` (`cogs/fun/suoni_altri.py`, `core/utilita/suoni_altri_logic.py`, `suoni_condivisi_repo`, migrazione 0940; test `test_suoni_altri_*`, `test_suoni_condivisi_repo`). GIF: Tenor, accensione con la chiave, tetti orari, ordine per categoria poi ricerca; FUN-104 con otakugifs «sing», le altre 9 voci via Giphy/Tenor (`tests/test_gif_servizi_d127.py`). ECO-112 e ECO-087 anche come immagini fisse (`core/giochi/bingo_image.py` 528x336, `core/giochi/casa_image.py` 688x528, Pillow in `run_image_task`, ripiego testuale; `tests/test_casa_bingo_immagini.py`).
- `[x]` 16.10 NSFW / Rule 34 → **applicazione separata iYokai NSFW**
  → **Stato 21/10 (r9):** fatto, da provare live (`NSFW_TOKEN`; senza token non parte). Da attivare: l'app «iYokai NSFW» nel Developer Portal e `NSFW_TOKEN` nel `.env` (r12). Alternativa (D18):
  niente Rule 34 né altri siti «booru» (non dichiarano età e consenso, e hanno disegni di personaggi minorenni):
  la fonte è RedGifs, solo elementi di creatori **verificati**; disegni, AI e cosplay bloccati.
  - `[x]` Solo canali con flag NSFW, verificato a runtime a ogni post; comandi con il segno `nsfw` di Discord
  - `[x]` Comando ricerca: `/nsfw cerca tag` → contenuto a caso (tag della lista permessa)
  - `[x]` Auto-post configurabile: `/nsfw-admin autopost` ogni 30–1440 minuti, tag scelto o a caso
  - `[x]` **Filtro a due strati obbligatori**: `/nsfw-admin tag-aggiungi|tag-togli` + lista vietata fissa
    (`core/nsfw/nsfw_filter_logic.py`), su ricerca manuale E auto-post
  - `[x]` Log con hash (SHA-256 dell'anteprima) di ogni immagine pubblicata; bottone «Segnala» che blocca in
    tutti i server
  - `[x]` Invito solo dopo la verifica dell'età sul pannello (NF-20, 22/12/2026): in `/nsfw-eta`, a verifica fatta, compare un bottone per ogni server dove chi guarda può aggiungere bot (`bot_info.url_invito_nsfw`, permessi minimi). Nessun comando mostra l'invito; l'app lavora solo dove un admin l'ha accesa.
  - `[x]` Data di nascita dichiarata sul sito (D195, #94, 12/12/2026, `core/nsfw/nsfw_eta.py`, `core/pannello/web_panel_nsfw_eta.py`, migrazione 1035): pagina `/nsfw-eta` dopo l'accesso con Discord (data plausibile, casella di conferma, link ai termini, CSRF, limite di richieste, it/en e le altre lingue). Una dichiarazione per persona, mai cambiata da lei; sotto i 18 anni blocco senza nuovi tentativi. Ogni comando di `/nsfw` e `/nsfw-admin` e la pubblicazione automatica (chi l'ha impostata) chiedono una dichiarazione maggiorenne e non bloccata; senza, risposta effimera con il link. `/nsfw-admin segnala-minorenne` (Gestisci server o iYokai) blocca subito, con riga nel registro (chi, dove, perché). Sblocco e correzione della data solo con le funzioni dello staff iYokai (`nsfw_eta.sblocca`, `nsfw_eta.correggi`), sempre registrate. Comandi: `/owner nsfw` con `azione` stato|sblocca|correggi (`cogs/utility/owner_nsfw.py`, solo OWNER_ID, motivo obbligatorio per sbloccare e correggere, data per correggere, nessuna data nelle risposte). La data esce nell'esportazione dei dati; alla cancellazione resta solo il blocco dei minorenni, senza data. Il flag età del canale resta obbligatorio. Da provare live.
  - `[x]` Verifica dell'età con selfie (D204, #94, 14/12/2026, `core/verifica/verifica_eta.py`, `verifica_eta_didit.py`, `verifica_eta_finta.py`, `web_panel_nsfw_eta.py`, migrazione 1088): interfaccia `FornitoreVerificaEta` (avvia, esito, firma del webhook), fornitore da `.env` (`NSFW_ETA_FORNITORE=didit`; spenta senza chiavi, resta l'età dichiarata). La persona fa il selfie sul sito del fornitore: a iYokai arriva solo maggiorenne sì/no, età stimata, fornitore e data (tabella `nsfw_eta_verifica`; il selfie non si conserva). Sessione monouso di un'ora legata alla persona (`nsfw_eta_sessioni`, stato solo come impronta, riferimento casuale al posto dell'ID Discord), webhook `POST /api/nsfw-eta/webhook/{fornitore}` con firma HMAC e data, tetto 64 KiB, esito riletto dal fornitore con la nostra chiave. `nsfw_eta.stato_di`: blocco dello staff sempre, poi l'esito verificato (minore = bloccato, adulto = ok), poi la dichiarazione; `NSFW_ETA_VERIFICA_RICHIESTA` rende il selfie obbligatorio. Da provare live (VERIFICA_LIVE NS2).

## §17 OWNER / GLOBAL ADMIN

- `[x]` 17.1 Gestione Premium List (add / remove)
- `[x]` 17.2 Toggle flag premium per modulo
- `[x]` 17.3 Eval / Exec / Shell (con secondo fattore di conferma) —
  `/owner eval`/`/owner shell`, il codice/comando va mostrato per
  intero prima dell'esecuzione (bottoni Esegui/Annulla), ogni
  invocazione loggata in modo persistente
  → **Stato 04/10:** spenti di default in produzione (D7); BUG-23 corretto. (da verificare live)
- `[x]` 17.4 Blacklist globale utenti — cache come per i moduli,
  blocca ogni interazione tramite `BlacklistAwareCommandTree`
  → **Stato 04/10:** ora ferma anche bottoni, moduli e listener (SEC-10, SEC-21). (da verificare live)
- `[x]` 17.5 Blacklist globale server — uscita automatica su
  `on_guild_join` se già in blacklist, uscita immediata se aggiunto
  mentre il bot è già dentro
  → **Stato 11/10:** corretto (M 13.2): escono il bot principale e i cinque worker musicali
  (`core/moderazione/blacklist_exit.py`), sia al comando sia all'ingresso. (da verificare live)
- `[x]` 17.6 Forced cog load / unload / reload — `/owner cog-load|
  cog-unload|cog-reload`. Due bug sistemici trovati e corretti
  facendolo: i nomi dei metodi Python collidevano con hook di ciclo
  di vita riservati di `discord.py` (`cog_load`/`cog_unload`,
  rompeva ogni cog del bot), e sia `registry.register()` che
  `scheduler.register_handler()` sollevavano su un reload legittimo
  (ogni cog con un modulo premium/handler scheduler era rotto)
- `[x]` 17.7 Annuncio globale a tutti i server — `/owner announce`,
  riusa la stessa catena di fallback del messaggio di benvenuto
  (system_channel → primo canale scrivibile → DM proprietario),
  estratta in un metodo generico su `iYokaiBot`
- `[x]` 17.8 Statistiche globali (guild count, shard health, RAM,
  latenza, comandi/minuto, errori) — `/owner stats`, contatori a
  finestra scorrevole di 60s (`core/base/bot_stats.py`)
  → **Stato r10:** la coda ha un tetto (`tests/test_bot_stats.py`).
- `[x]` 17.9 Leave guild forzato
- `[x]` 17.10 Pannello premium interattivo con conferma a due step e
  log persistente di ogni modifica — `/owner premium-panel`, Select
  + conferma, `premium_toggle_history` (append-only, distinta dallo
  stato più recente)
  → **Stato r10:** tendina da 25 moduli per pagina (`tests/test_owner_premium_limiti.py`).
- `[x]` 17.11 **Aggiornamento a caldo** — l'owner aggiorna il bot da
  Discord senza entrare nel server: il bot prende il codice rivisto da
  GitHub (oppure un file allegato dall'owner), controlla che sia
  valido, tiene una copia del vecchio, ricarica il cog e torna indietro
  da solo se il caricamento fallisce (D21, issue #141, fase F9)
  → **Stato 14/10:** `/owner cog reload` con le opzioni `commit` (solo `main`), `file` (.py o .zip) e `registro`; `core/base/hot_patch.py`, registro `hot_patch_log` (0134). Spento senza `ENABLE_HOT_PATCH=1`; i file di `core/` chiedono il riavvio. Da provare live.

## §18 ROUTER DEI CANALI E LOG SU FORUM — fatto per i log (fase F6)

- `[x]` 18.1 Un canale per **tipo** di uscita (NF-01, `core/utilita/channel_router.py`,
  migrazione 0028). Fatti i tipi di log: eventi, messaggi, voce, server
  (`/admin-log canale tipo:…`, `/admin-log stato`). Mod-log (casi), log dell'AutoMod,
  phishing e allarmi passano dal router con il loro canale di sempre come
  predefinito (forum e un solo avviso al proprietario). Anche il benvenuto (r12): un forum scelto con `/admin-benvenuto messaggio` lo riceve in un solo post (`TIPO_BENVENUTO`, senza immagine né reazioni),
  un canale sparito avvisa il proprietario una volta (`tests/test_greetings_ingresso_bot.py`).
- `[x]` 18.2 Canale di testo oppure forum; nel forum un post per tipo
  di log (D3). Il post nasce al primo log e, se cancellato, si ricrea
- `[x]` 18.3 `/admin-log crea-canali` (categoria privata + un canale per tipo)
  e `/admin-log crea-forum`, visibili solo al bot e a chi ha permessi di
  amministratore; tetto di 500 canali controllato
- `[x]` 18.4 Canale sparito o senza permessi: un solo DM al proprietario
  del server, poi niente finché un invio non riesce di nuovo (LC-6, M 5.5)
- `[x]` 18.5 Le impostazioni esistenti restano valide: senza una scelta per
  il tipo vale il canale generale `log_channel_id` (nessun dato da migrare)
- `[x]` 18.6 Ignora canali, categorie, utenti, ruoli: `/admin-log ignora` vale per i messaggi e per voce, canali, thread e membri (`core/log/log_ignora_filtro.py`); prefissi ed espressioni solo per i messaggi. Non nasconde mai ruoli, timeout, permessi dei canali, canali cancellati e mute del server (D34)
- `[x]` 18.7 Log delle azioni oggi mai registrate: `/lock`, `/unlock`,
  `/slowmode`, `/clear`, `/untimeout`, `/unmute-role`, scadenza dei
  tempban, azioni dell'escalation
  → **Stato 28/10 (r12):** tutte nel log di moderazione (canale `TIPO_MODERAZIONE`, passa dal router). Test:
  `tests/test_moderation_clear_filtri.py` (clear, lock, unlock, slowmode), `tests/test_moderation_lock_tempo.py` (untimeout),
  `tests/test_moderation_mute_tempo.py` (unmute), `tests/test_moderation_tempban_modi.py` (scadenza),
  `tests/test_escalation_warn_manuali.py` (gradini della scala, nuovo: `_scrivi_nel_log`).

## §19 DATI, PRIVACY E GDPR — fatto per i dati personali (fase F5); restano policy e intent

- `[x]` 19.1 Registro dei dati personali: ogni tabella con `user_id` o
  `guild_id` è dichiarata, con il modo di cancellarla (NF-04) —
  `core/base/data_registry.py`, 87 tabelle (compresi `command_usage`,
  `rank_card_prefs`, `event_log`, `log_ignora`, `output_channels`); un test legge lo
  schema vero e fallisce se una tabella o una colonna con una persona non è dichiarata
- `[x]` 19.2 Uscita da un server: dati cancellati dopo 90 giorni,
  tranne ban e kick di sicurezza (D6, GDPR-1) — `on_guild_remove` segna `guild_presence.left_at`
  (migrazione 0034); un rientro prima dei 90 giorni azzera il conto; la colonna calcolata
  `moderation_cases.retain_for_security` (0035, rifatta in 0050) tiene ban, tempban, softban, kick, escalation dell'automod e mute con ruolo (#46)
  → **Scelta (da confermare):** la cancellazione richiesta dall'utente toglie tutto ciò che non è
  di sicurezza e dice cosa resta; non rifiuta l'intera richiesta.
- `[x]` 19.3 Cancellazione dei dati di un utente su richiesta (GDPR-2) —
  `core/backup/forget_user_service.py`, una transazione; richieste in `data_deletion_requests` (0036),
  una in attesa per utente, esito senza dati personali, conservato 24 mesi
- `[x]` 19.4 Esportazione dei dati di un utente in un file (art. 15) — JSON sotto 8 MiB,
  senza token, solo righe DELL'utente (non quelle dove ha solo agito su altri), in ordine di chiave
  primaria, tabelle grandi accorciate e tagli dichiarati
- `[x]` 19.5 Pulizia giornaliera delle tabelle che crescono (GDPR-3,
  PERF-3) — `core/backup/retention_worker.py` (scadenze nel registro: 30 giorni azioni concluse,
  90 verifiche, 180 automod e trascrizioni, 365 sicurezza/storico/casse); `event_log.id` BIGINT (0037)
- `[x]` 19.6 Comandi: richiesta dell'utente, approvazione dell'owner —
  `/utility privacy esporta|cancella`, `/owner privacy richieste|approva|rifiuta`. (da verificare live)
- `[x]` 19.7 Privacy policy e termini pubblicati (serve anche per la
  verifica dell'app a 100 server)
  → **Stato 28/10 (r12):** pagine `/privacy` e `/termini` del pannello (testo dal registro dei dati). Da attivare: l'owner rilegge la bozza e scrive gli indirizzi pubblici nel Developer Portal (Privacy Policy URL e Terms of Service URL). Vedi VERIFICA_LIVE.
- `[x]` 19.8 Elenco delle funzioni che usano ogni intent privilegiato
  (serve per la domanda a Discord da 10.000 utenti, D11)
  → **Stato 28/10 (r12):** `core/log/intent_usage.py` (funzioni e file per ogni intent privilegiato, in inglese) e `docs/INTENT_PRIVILEGIATI.md` generato; `tests/test_intent_usage.py` controlla che ogni cog con un ascoltatore di membri o messaggi sia nell'elenco. Presences: mai acceso.
- `[x]` 19.9 Token dei webhook salvati come hash; chiave dei token
  OAuth ruotabile (SEC-16, LIM-52)
  → **Stato 28/10 (r12):** token dei webhook ricevuti come impronta SHA-256 (0450, `hash_webhook_token`; il token in chiaro si mostra solo alla creazione; quelli vecchi sono convertiti e funzionano). Chiave OAuth ruotabile: già fatta (M 12.15, più chiavi separate da virgola, `tests/test_oauth_crypto.py`). Test: `tests/test_custom_webhook_repo.py`.

## §20 NUOVA STRUTTURA DEI COMANDI — fatto (fase F7, D24/D25)

- `[x]` 20.1 13 gruppi (D2), poi riordinati per tema e per ruolo (D56, D60): `/owner`, 20 gruppi `/admin-…`, 4 `/mod-…`, `/founder`,
  e per tutti `/ticket /voice /music /level /clan /fun /utility /immagini /giochi /sondaggi /assistente /monete` (NF-05)
- `[x]` 20.2 Ogni gruppo dello staff ha i suoi permessi predefiniti:
  chi non può usare un comando non lo vede (SEC-1)
- `[x]` 20.3 Ogni gruppo funziona solo dentro un server (LC-2)
- `[x]` 20.4 `/owner` registrato solo nel server dell'owner
- `[x]` 20.5 Nessuna compatibilità con i vecchi nomi (D4)
- `[x]` 20.6 Al massimo 25 figli per gruppo e un livello di
  sotto-gruppi, controllati da un test (LIM-57)
- `[x]` 20.7 `COMMAND_LIST.md` rigenerato dall'albero vero
- `[x]` 20.8 Gruppi nascosti dalla lista a chi non li può usare, per ruolo scelto dall'admin (#148, OAuth2)
  → **Stato 12/10:** `core/comandi/command_permissions.py`: state firmato di **5 minuti** e **monouso**
  (`consuma_state`/`rilascia_state`), link con scope `applications.commands.permissions.update identify`,
  fusione con le regole già impostate dall'admin (una regola «nega» sul ruolo scelto diventa «consenti»),
  tetto di 100 regole, client HTTP, rinnovo del token (solo `invalid_grant` cancella; 429/5xx/rete lo
  tengono; un rinnovo alla volta per server), `command_permission_tokens` (0039, token cifrato, cancellato
  all'uscita del bot), aggancio a `imposta_ruolo`. **Fatto il 12/10:** l'indirizzo di ritorno (stessa
  `/oauth/callback` del restore, `gestisci_callback`) e il bottone-link «Nascondi i comandi…» sotto
  `/admin-bot setup attiva` senza categoria (solo con OAuth2 configurato), nessun comando nuovo.
  **Stato 16/10 (r8):** il pannello web sceglie i ruoli con `imposta_ruolo` (i permessi si scrivono) e ha
  la sezione «Comandi nascosti»: stato (chi ha autorizzato e fino a quando, mai il token), link
  «Autorizza con Discord», «Riscrivi adesso» (una volta al minuto per server) e revoca.
  **Resta (`[~]`):** prova live. Senza autorizzazione resta la base (permessi di Discord + controllo nel codice).
- `[x]` 20.9 Comandi dello staff sotto il loro ruolo (D60): 20 gruppi `/admin-<modulo>`, 4 `/mod-<modulo>` e `/founder`;
  377 comandi cambiano percorso (migrazione 0488). Il prefisso dice il ruolo e non si traduce; nessun gruppo per tutti
  inizia con `admin`, `mod` o `founder`. `/founder` passa solo a `guild.owner_id` (`Livello.FOUNDER`). Nella politica dei
  comandi resta sempre acceso solo `admin-bot` (`PREFISSI_SEMPRE_APERTI`).
- `[x]` 20.10 Configurazione, permessi e premium, catalogo #122 (giro r1cfg, 18/11, D96) — risposte del server
  `/admin-bot config risposte`: sempre private, cancellazione dopo N secondi, colori premium (CFG-013, 014, 033,
  `core/base/risposte_server.py`); ruoli richiesti per comando o gruppo (CFG-012, `policy_ruoli_richiesti`); `/admin-bot config staff`
  e `permessi` (CFG-022, 023, 025, 026, `core/base/permessi_vista.py`); lingua di partenza dal locale di Discord (CFG-029);
  posti premium di una persona (CFG-034, 035, migrazione 0720, `core/abbonamenti/premium_posti_service.py`); esportazione con nomi e
  importazione senza ID di altri server (CFG-043, `core/base/config_trasloco.py`). Già presenti e ora provate: CFG-007 (parte),
  028, 031, 035, 037, 042, 045. Non fatte: CFG-024, 039 (D96; 036, 040, 041 in 20.11); CFG-015, 016, 017, 044 (altre aree);
  CFG-001, 002, 003, 006, 027 (pannello web). Test: `tests/test_risposte_server.py`, `test_permessi_vista.py`,
  `test_premium_posti.py`, `test_config_trasloco.py`, `test_lingua_iniziale.py`, `test_cfg_gia_coperte.py`.
- `[x]` 20.11 Piani, Patreon e @everyone programmato, catalogo #122 #128 (giro r1premium, 23/11, D59, D124, D127) — livelli
  Gratuito, Premium, Ultra, VIP in un solo punto (`core/comandi/piani.py`: concessioni mensile/annuale/a vita, boost di più server
  dell'owner con `PREMIUM_BOOST_GUILD_IDS`, posti, chiave propria), limiti numerici per livello (copie di backup, serie
  programmate, pannelli ticket, @everyone al giorno) scelti con `/owner premium piano` e letti dai moduli, prezzi e sconti
  senza valori nel codice (CFG-040, 041, migrazione 0910); chiavi API proprie cifrate per server o persona, VIP a chi le
  mette, `/admin-bot premium chiave` con finestra (AI-003, 0911); messaggi programmati con @everyone/@here solo per
  proprietario o «Menziona @everyone» riletto all'invio, tetto, log (UTL-110, 0912); Patreon con OAuth, webhook firmato,
  eventi idempotenti, token cifrati, spento senza chiavi (CFG-036, 0913). Test: `tests/test_piani.py`,
  `test_patreon.py`, `test_everyone_programmati.py`.
  Correzioni #122 (D135): la chiave propria si prova presso il servizio e dà il VIP solo se verificata (0970; un 401/403
  la invalida); un account Patreon ricollegato toglie la concessione al vecchio utente; pagina `/premium` del pannello con
  «Collega Patreon»/«Scollega» (`core/pannello/web_panel_patreon.py`, test `test_web_panel_patreon.py`).

## §21 LINGUE E RICERCA DEI COMANDI — da fare (fase F8)

- `[x]` 21.1 Tutti i testi in un file per lingua, italiano e inglese
  (NF-06) — `locales/<lingua>/testi.json`, cartelle it e en-US (stesse chiavi e segnaposto, `tests/test_i18n_completo.py`);
  `core/base/i18n.py` (`t`, `lingua_risposta`, `lingua_interazione`)
  → **Stato r10:** nel catalogo anche setup, wizard, configurazione, privacy, cerca-comando, premium, marchio e app utente (`tests/test_i18n_cog_core.py`; i comandi dell'owner restano in italiano). Mancano i cog delle altre aree.
  → **Stato 14/10:** nel catalogo ci sono i messaggi del gestore errori, del controllo accessi e dei comandi di lingua.
  Gli altri cog scrivono ancora in italiano: si portano nel catalogo file per file, quando li si tocca (21.6).
  → **Stato 28/10 (r12):** catalogo esteso a app utente, desktop, role menu, verifica, spam-trap e benvenuti (risposte dirette). Mancano circa 1.100 frasi in 73 cog di altre aree.
  → **Stato 01/11 (r12 lingue):** circa 2.500 frasi di ~70 cog nel catalogo; i testi che leggono tutti (pannelli, canali, log dello staff) usano la lingua del server (`tests/test_i18n_pubblica.py`); limiti di Discord anche in inglese (`tests/test_i18n_limiti.py`). Mancano: circa 630 frasi scritte nel codice in 80 file (soprattutto comandi dell'owner, `ai/config`, log di base e dei messaggi, livelli, spam-trap) e i messaggi mandati senza interazione (log automatici, avvisi a orario), ancora in italiano.
  → **Stato 22/12:** completo: 10.191 testi in 10 lingue, nessuna frase nel codice (`tests/test_cricchetto_frasi_nel_codice.py`, elenco vuoto). Restano in italiano solo i testi per l'owner (D152).
- `[x]` 21.2 La lingua del server decide la lingua delle risposte pubbliche — `/admin-bot lingua set`
  (solo `it`/`en`); le risposte che vede solo l'utente seguono la sua lingua personale, se l'ha scelta
  (`/utility lingua`, tabella `user_language`, migrazione 0130, nel registro dei dati). Senza database: italiano.
- `[x]` 21.3 Nomi e descrizioni dei comandi tradotti da Discord secondo la lingua dell'utente (D1) —
  `core/comandi/command_translator.py` + `locales/en-US/comandi.json` (nomi, descrizioni di tutti i 447 comandi e gruppi,
  owner compreso); `TraduttoreYokai` risponde per en-US/en-GB; l'impronta della sync include le traduzioni;
  test sull'albero vero (fratelli unici, nome 32, descrizione 100, totale 8000 contando la traduzione più lunga per campo).
  **Scarto da D1:** la base nel codice resta l'italiano (cambiarla vorrebbe dire rinominare ~300 comandi); l'inglese
  è la traduzione. Le descrizioni delle OPZIONI (562) non sono ancora tradotte (cricchetto `MINIMO_PARAMETRI_TRADOTTI`).
- `[x]` 21.4a Struttura multilingue (D58): `locales/<lingua>/testi.json` e `comandi.json`, codici di Discord `it`, `en-US` (vale
  anche `en-GB`), `de`, `es-ES`, `fr`, `ja`, `ko`, `ru`, `uk`, `zh-CN`; le 8 nuove sono vuote (non tradotte: scelta dell'owner).
  Ripiego lingua → en-US → it in `core/base/i18n.py` (un testo vuoto vale «da tradurre»); il traduttore dei comandi legge ogni
  `comandi.json` (nomi validi per Discord, prefissi `admin-`/`mod-`/`founder` intatti); peso dei comandi con la versione più
  lunga tra le lingue (`tests/test_command_tree_invariants.py`); sezione `aiuto` (spiegazione lunga, per ora vuota) letta da
  cerca-comando; `scripts/controlla_lingue.py` (riepilogo) e `scripts/nuova_lingua.py <codice>`; bottone «Chiedi una lingua»
  in `/utility lingua` (modulo nome 50, nota 300, DM all'owner, una al giorno per utente, `core/comandi/lingua_richieste.py`).
  Tests: `tests/test_lingue_struttura.py`. Mancano: tradurre le lingue; lo script che riempie le chiavi mancanti con i
  servizi AI (D54), segnandole «da rivedere» (D58); le parole chiave di cerca-comando per ogni lingua (oggi solo it/en); la lingua personale resta `it`/`en` finché una migrazione
  non allarga il CHECK di `user_language`; tetto giornaliero in memoria (si azzera al riavvio).
  → **Stato 22/12:** completo: le 8 lingue nuove sono tradotte (testi, comandi, opzioni) e la lingua personale le accetta tutte (migrazione 0973).
- `[x]` 21.4 `COMMAND_LIST_ITA.md` e `COMMAND_LIST_ENG.md` generati da `scripts/generate_command_list.py`
  (anche `/owner`, che prima mancava)
- `[x]` 21.5 `cerca-comando`: sinonimi nelle due lingue, solo i comandi che l'utente può usare e con il
  modulo attivo — punteggio sul testo italiano E inglese, parole vuote e gruppi di sinonimi inglesi, risultati,
  completamento e pannello nella lingua di chi cerca (`cerca_*` nel catalogo); `filtra_per_moduli` toglie i
  comandi i cui moduli (`MODULE_*` del file) sono tutti spenti nel server. Restano in italiano le etichette dei
  bottoni del pannello. (da verificare live)
- `[x]` 21.6 Risposte oggi in inglese (role menu, verify, spam-trap,
  benvenuti) portate nel file dei testi
  → **Stato 14/10:** non fatto qui: i cog sono di altre aree (utility/role menu, security, welcome). La
  struttura c'è (`t`, `lingua_interazione`, `testo_per`); ogni area porta i suoi testi quando tocca il file.
  → **Stato 28/10 (r12):** risposte dirette di role menu, verifica, spam-trap e benvenuti nel catalogo it/en, e testi di base dei benvenuti nella lingua del server (test_i18n_risposte_r12). Restano le frasi interne di `VerifyOutcome`, del pannello di verifica e del canale-trappola.
  → **Stato 01/11:** il pannello di verifica è nel catalogo, nella lingua del server. Restano le frasi interne di `VerifyOutcome` e del canale-trappola.
  → **Stato 22/12:** completo, vedi 21.1.

## §22 FUNZIONI NUOVE, PRIMO GRUPPO — da fare (fase F9)

- `[x]` 22.1 Ruolo automatico all'ingresso (NF-07)
  → **Stato 13/10:** `/admin-ruoli auto aggiungi|auto-rimuovi|auto-elenco` (0080); salta i bot, aspetta schermata di verifica e ruolo Verify, in pausa durante un raid. Da provare live.
- `[x]` 22.2 Ruoli ridati a chi rientra entro 30 giorni (NF-07)
  → **Stato 13/10:** `/admin-ruoli auto ricorda`: ruoli ricordati al massimo 30 giorni (0080).
- `[x]` 22.3 Ruoli dati dopo un ritardo (NF-07)
  → **Stato 13/10:** ritardo configurabile per regola, via scheduler (0080).
  → **Stato 21/10 (catalogo #123, giro r8):** condizioni «solo con» e «non con» altri ruoli (ricontrollate allo
  scatto dei ritardati), ruoli ridati se tolti a mano, sincronizzazione dei membri già presenti (RUO-034, 035, 036, 038;
  migrazione 0230). I ruoli a tempo dati da `/admin-ruoli` non si ricordano all'uscita.
- `[x]` 22.4 Starboard (NF-08)
  → **Stato 13/10:** `/admin-moduli starboard imposta|soglia|disattiva` (0081): un post per messaggio, canali vietati ai minori esclusi. Da provare live.
- `[x]` 22.5 Comandi personalizzati creati dal server: testo o embed,
  ruolo, pausa; prefisso facoltativo solo per questi (NF-09)
  → **Stato 13/10:** `/admin-messaggi tag crea|modifica|elimina|elenco|prefisso`, `/utility tag` (0082); massimo 50 per server, menzioni neutralizzate. Resta lo scripting avanzato (condizioni, variabili, cron).
- `[x]` 22.6 Costruttore di embed con anteprima e modifica (NF-17)
  → **Stato 13/10:** `/admin-messaggi embed crea|modifica|pubblica|elenco|elimina` (0086), limiti Discord controllati al salvataggio.
- `[x]` 22.7 Immagine di benvenuto con avatar, nome e sfondo (NF-11)
  → **Stato 13/10:** `/admin-benvenuto immagine` (0084): 4 modelli e sfondo proprio. L'editor completo resta al pannello web (NF-20).
- `[x]` 22.8 Rank card come immagine (NF-12)
  → **Stato 11/10:** `/level rank` disegna la card (avatar, livello, barra, posizione, coin);
  colore e tema (scuro, chiaro, notte) salvati per utente (migrazione 0031).
  → **Stato 15/10:** sfondo con immagine propria (`/level rank sfondo:<immagine>`, 0202): ritagliata e ricompressa
  (JPEG 800x360, al massimo 256 KiB) con `safe_open_image` in un thread; vale anche per il profilo; `reimposta` la toglie.
  Per tutti (scelta: MEE6 la fa pagare, qui niente premium per un'immagine); lo staff la spegne nel suo server con
  `/admin-livelli card sfondi:No` (alternativa a LIV-057). `rank_card_prefs` e `rank_card_sfondi` sono nel registro dei dati.
- `[x]` 22.9 Ticket: modulo con domande prima dell'apertura (NF-13)
  → **Stato 13/10:** fino a 5 domande per pannello (`/admin-ticket pannelli modulo-aggiungi|modulo-rimuovi|modulo-mostra`), finestra
  Discord, risposte nell'embed del ticket (migrazione 0100). Pannello con 0 domande: il ticket si apre subito.
- `[x]` 22.10 Ticket: più pannelli in un messaggio (NF-13)
  → **Stato 13/10:** fino a 25 pannelli per server (`pannello-crea|rimuovi|lista|pubblica`); un messaggio porta fino a 25 bottoni
  persistenti (`DynamicItem`, custom_id `tkt:pan:<id>`). Il pannello storico (`/admin-ticket panel`) resta com'è.
- `[x]` 22.11 Ticket: chiusura automatica per inattività o utente
  uscito (NF-13)
  → **Stato 13/10:** per inattività (`/admin-ticket chiusura-auto`, scheduler, azione `ticket_autoclose`, 5 min - 30 giorni,
  vale per i ticket nati da un pannello) e quando l'utente lascia il server.
- `[x]` 22.12 Ticket: voto a fine ticket e limite per utente (NF-13)
  → **Stato 13/10:** voto a 5 stelle in DM alla chiusura (`/admin-ticket voto`), una volta sola, media in `/admin-ticket stats`.
  Limite di ticket aperti per utente configurabile da 1 a 5, predefinito 1 (`/admin-ticket limite`, impostazione
  `ticket_max_per_utente`, migrazione 0106 che sostituisce l'indice unico con un controllo sotto blocco in `ticket_repo.create_ticket`).
- `[x]` 22.13 Modalità dei reaction roles: unique, verify, drop,
  reversed, binding, temp, lock; ruoli ammessi ed esclusi (NF-14)
  → **Stato 13/10:** `/admin-ruoli menu crea|menu-modifica|menu-accesso|menu-elenco` (0085). Da provare live.
- `[x]` 22.14 Livelli: canali e ruoli senza XP, moltiplicatori, canale
  del level-up, premi "accumula" o "togli i precedenti", valori
  configurabili (NF-15)
  → **Stato 09/11 (#124 B1):** `/admin-livelli azzera server` (finestra con il nome del server, copia di sicurezza di 30 giorni, LIV-068/069),
  `azzera ripristina` (conferma; non toglie mai XP, LIV-069), `azzera auto` (azzera chi esce o viene bannato, copia facoltativa; blocco al proprietario di XP a mano e azzeramenti, LIV-070/071),
  `/admin-livelli diagnosi` (perché un membro non prende XP, LIV-075). Migrazione 0581, `core/economia/leveling_azzera_logic.py`, `core/repositories/leveling_copie_repo.py`, `cogs/leveling/azzeramenti.py`; prove in `tests/test_leveling_azzera*.py`.
  → **Stato 17/11 (#124 r3liv):** `/admin-livelli guadagno formula|messaggi|comandi|prefissi|canali|contesti|vocale|reazioni` (LIV-004, 006, 007, 017, 018, 021, 014-016, 011, 012, 008, 009; migrazioni 0660-0662, `cogs/leveling/guadagno.py`, `xp_messaggio`, `ha_prefisso_ignorato`, `add_reaction_xp`);
  classifiche per minuti in vocale e reazioni in `/level leaderboard` (LIV-059, 060); card: `colore_testo` e `velo` in `/level rank`, sfondo e colore del server in `/admin-livelli card` (LIV-051, 054, 055, 056, 0663); segnaposto `{xp}` (LIV-031). LIV-001/002/003 (XP minimo e massimo, pausa fino a 3600 s, velocità %, 0664); `/admin-livelli classifica-ruoli` con lavoro orario (LIV-044, 045, 0665, `cogs/leveling/ruoli_classifica.py`). Scelte in D80. Già in codice, provate da `tests/test_leveling_guadagno_b4.py`: LIV-010, 022-025, 028-030, 040, 049, 050, 052, 073.
  → **Stato 10/11 (#124 B2):** fino a 3 ruoli per livello (LIV-042, Premium solo dal secondo ruolo, di base gratuito: funzione `livelli_piu_ruoli`), ricontrollo dei premi con `sincronizza_premi` da `/level rank`, ingresso e dopo azzera/ripristina (LIV-043, pausa 10 minuti, lotti da 50),
  DM al premio con `avvisa_dm` (LIV-047), testo dell'annuncio con `{utente} {livello} {server} {ruolo_premio} {premio:...}` (LIV-034), prova con `prova:sì` in `/admin-livelli annuncio` (LIV-038, una ogni 5 minuti). Il ripristino rimette anche gli XP di mese e settimana; copia e azzeramento in una sola istruzione. Migrazione 0582; prove in `tests/test_leveling_premi_b2.py`.
  → **Stato 15/10 (catalogo #124/#125):** `/level premi` elenco pubblico di ruoli-premio e moltiplicatori (LIV-048, LIV-027);
  `/monete attese` con le pause di daily e work (ECO-020); `/level livelli-recenti` con gli ultimi 25 level-up (LIV-039, 0203, anche ad annuncio spento).
  → **Stato 11/10:** `/admin-livelli` (mostra, annuncio, premi, xp,
  escludi, moltiplicatore); migrazione 0030; `core/repositories/leveling_settings_repo.py`.
  Annuncio: spento, canale corrente, DM, canale scelto, livello minimo, ogni N,
  solo con premio. Moltiplicatori: somma o massimo. Restano fuori `/daily` e `/work`
  (importi fissi) e il tetto di livello.
  → **Stato 13/10:** fatti anche gli importi di `/monete daily` e `/work` e il livello
  massimo (LIV-005): `/admin-livelli xp daily|lavoro_min|lavoro_max|livello_massimo`
  (migrazione 0090). Al tetto gli XP salgono ma il livello no, e non c'è annuncio.
  → **Stato 14/10 (giro correzioni):** `/admin-livelli membro livello` ha un tetto assoluto di 1000
  (`LIVELLO_MASSIMO`) e `level_for_xp` usa la formula chiusa (nessun ciclo); l'XP a mano passa
  `esecutore` a `_grant_level_rewards`, che non dà né toglie ruoli sopra il ruolo più alto di chi
  ha lanciato il comando (il proprietario del server è escluso dal limite); il minimo del lavoro
  non supera il massimo per vincolo del database (migrazione 0099).
- `[x]` 22.15 Captcha a immagine nella verifica (NF-18)
- `[x]` 22.16 Wizard di primo avvio per categoria, con creazione dei
  canali
  → **Stato 28/10 (r12):** `/admin-bot setup wizard`: un passo per i ruoli del bot, uno per categoria di moduli (`core/comandi/setup_wizard_logic.py`).
  Canali: Log = `/admin-log crea-canali`; Moderazione = canale riservato per i casi (mod-log); Sicurezza = canale riservato per gli
  allarmi (router `allarmi`); Community = canale `benvenuto` (il modulo si accende nel passo). Stessi punti unici dei comandi (D16),
  controllo dei permessi e del tetto di 500 canali. Test: `tests/test_setup_wizard.py`, `tests/test_setup_wizard_logic.py`.
- `[x]` 22.17 Soglie sui warn dati a mano
  → **Stato 28/10 (r12):** `/admin-sicurezza escalation enable warn_manuali:True`: i `/mod-sanzioni warn` salgono la scala di escalation (M 1.10, D29:
  il gradino parte solo se il moderatore potrebbe farlo da sé; dai warn in massa kick e ban non partono). Test: `tests/test_escalation_warn_manuali.py`.

## §23 FUNZIONI NUOVE, SECONDO GRUPPO — da fare (fasi F9, F13, F14)

- `[x]` 23.1 Canale richieste musicali con player e bottoni; playlist
  salvate (NF-19, fase F9)
  → **Stato 14/10:** `/admin-musica canale-richieste` (0170): chi scrive un titolo, un link o allega un file nel canale lo mette in coda; messaggio player con 5 bottoni persistenti, aggiornato al massimo ogni 5 secondi. `/music playlist salva|carica|elenco|elimina|esporta|importa` (0171): 25 playlist per utente, 200 brani, file JSON (MUS-082). Da verificare live.
- `[x]` 23.2 Canali contatore (NF-16)
  → **Stato 13/10:** `/admin-moduli contatori crea|elimina|elenco` (0087), aggiornamento ogni 10 minuti, massimo 5 per server.
- `[x]` 23.2b Catalogo statistiche (#130, 17-18/11/2026, r1sta): contatori con 22 tipi, traguardi, orologio, YouTube, Twitch, Minecraft, categoria, modifica, azzera (0701, massimo 20 per server); filtri per canale, categoria, membro e ruolo («escludi» o «solo»), anonimato, ruoli che vedono le statistiche, stato della voce, regole a due condizioni (0700); viste di `/utility serverstats` (panoramica, messaggi, vocale, canale, membro, membri nel tempo, ingressi e uscite, ritenzione, fonti, inviti, online, giochi), CSV, bottoni persistenti, due menu col tasto destro; `/admin-moduli statistiche esporta`; `/utility scheda invito|emoji|membri file` (STA-001..061, vedi D87).
- `[x]` 23.3 Statistiche di attività per canale e per membro, ruoli per
  attività (NF-25)
  → **Stato 14/10 (r5):** messaggi e minuti in vocale come somme per giorno
  (canale, membro, ora), scritte a lotti ogni minuto in 3 tabelle (0120),
  90 giorni di conservazione, dati personali nel registro dati. `/utility
  serverstats` ha le viste crescita, ingressi, uscite, canali, membri (anche
  per ruolo), ore, giorni della settimana, membro, con bottoni 7/30/90 giorni
  e Aggiorna. `/admin-moduli statistiche impostazioni|ruolo-aggiungi|ruolo-elimina|
  elenco|diagnosi`: esclusioni di canali e ruoli, fino a 10 regole "ruolo a
  chi è attivo" (controllo ogni 30 minuti, al massimo 25 cambi per regola e
  giro). `activity_stats_repo.member_total` è il punto da usare per il
  requisito messaggi dei giveaway (oggi `giveaway_message_counts`, in
  `cogs/leveling`, non toccato qui).
- `[x]` 23.4 Compleanni (NF-26)
  → **Stato 13/10:** `/level compleanno imposta|rimuovi|mostra`, `/admin-moduli compleanni canale|ruolo` (0088): solo giorno e mese.
- `[x]` 23.5 Inviti: comando personale e classifica (NF-27)
  → **Stato 13/10:** `/level inviti utente|classifica` (0089), con avviso sull'attribuzione (LC-6). Da provare live.
  → **Stato 28/10 (r10, D32):** link personali «finto vanity» (alternativa D18 al vanity vero, che vuole il boost 3): `/level inviti link`, pagina «I miei inviti» e `/invito/<slug>` sul sito (redirect a un invito Discord dedicato, creato una volta e ricreato se sparisce, limite per IP, nessun nome); storico con tipo di link (personale, normale, vanity, sconosciuto) e uscite (0380); `/level inviti storico` (da chi è stato invitato e ultimi invitati), `utente` dice anche da chi; opzioni (modulo acceso/spento, canale del registro, ruolo che può avere il link) da `core/utilita/invite_service.py` con `/admin-moduli inviti` e pagina «Inviti» del pannello; tabelle nel registro dati (D6). Il vanity vero si segue con `guild.vanity_invite()`. Da provare live.
  → **Stato 28/10 (r11, D36):** chi ha il link personale lo decide il server: tutti / solo chi ha «Crea invito» / solo un ruolo / spento (`/admin-moduli inviti chi:`, pagina `/server/<id>/inviti`, un solo punto `core/utilita/invite_service.py`; chiave `inviti_link_mode`). Il permesso «Crea invito» del membro conta solo nella seconda modalità; il canale resta uno visibile a @everyone. Test: `tests/test_invite_service.py`.
- `[x]` 23.6 Giveaway avanzati: modelli, più ingressi, requisito sui
  messaggi, programmati (NF-28)
  → **Nota:** il requisito sui messaggi conta dall'inizio del giveaway, non dallo storico (che arriva con NF-25): da far accettare all'owner.
  → **Stato 13/10:** `/admin-giveaway avvia` (min_messaggi, ruolo_bypass, ruolo_extra +
  ingressi_extra, inizia_tra) e `/admin-giveaway modello` (salva, elenco, elimina, avvia;
  25 modelli per server); migrazione 0091. I messaggi si contano **dall'inizio del giveaway** (non lo storico):
  il conteggio storico per canale e membro arriva con NF-25. Il worker fa partire i programmati.
  Avviso ai vincitori in thread e forum: già fatto (M 9.15).
  → **Stato 14/10 (revisione):** senza conferma l'acquisto nello shop vale per il prezzo letto (se cambia, nessun addebito); `/admin-livelli membro` avvisa se i ruoli-premio non si aggiornano; `/admin-moduli conteggio` e i giveaway programmati controllano i permessi del bot nel canale; l'annuncio dei vincitori avvisa solo i vincitori.
  → **Stato 14/10 (giro correzioni):** i comandi staff stanno nel gruppo `/admin-economia` (D25, D60), non più in `/gestione`.
  Il worker conclude un giveaway con una scrittura condizionata (`mark_ended` vero a uno solo: un annuncio solo);
  un programmato che non parte (canale sparito, bot senza permessi, invio rifiutato) non si chiude: resta con il
  motivo (migrazione 0098) e `/admin-giveaway programmati` lo elenca o lo annulla; «Partecipa» è rifiutato dopo
  `ends_at`; i messaggi si contano con l'attesa dell'XP e non nei canali esclusi; l'elenco dei modelli sta in 2000
  caratteri; il blocco dei salvataggi usa una chiave propria (non quella di `security_repo`).
- `[x]` 23.7 Blocco totale del server e "panic mode" (NF-29)
- `[x]` 23.8 Anti-nuke con due soglie (al minuto e all'ora) e
  quarantena come punizione di default
  → **Stato 28/10 (r12):** `/admin-antinuke limits … max_per_hour` (0 = soglia oraria spenta); punizione di base `quarantine`
  (`core/sicurezza/security_logic.py`). Test: `tests/test_anti_nuke_117.py` (attacco lento), `tests/test_security_fiducia_117.py` (due soglie, default).
- `[x]` 23.9 Appello anche per i ban dati a mano (NF-30) — `/mod-ban appelli canale|elenco`; bottone «Fai appello» nel DM di ban e tempban, un appello ogni 24 ore, Accetta/Rifiuta solo a chi può bannare (da provare live); chi scrive al bot in privato con un ban manuale attivo riceve il bottone (stesso ingresso dei DM dello spam-trap, un bottone per server, al massimo 25)
- `[x]` 23.10 Blocco dei link di phishing (NF-31); accorciatori di link e inviti a server per adulti con interruttore proprio (SIC-042, r6)
- `[x]` 23.11 Alert Kick e ruolo "in diretta" (NF-32)
  → **Stato 28/10 (r12):** `/admin-moduli alert kick` e `/admin-moduli alert ruolo-live` (vedi 10.6). Test: `tests/test_kick_watcher.py`
  (alert, ruolo dato e tolto, tetto per server). Da attivare: `KICK_CLIENT_ID/SECRET` nel `.env`.
- `[x]` 23.12 Ticket via messaggio privato (NF-33)
  → **Stato 13/10:** `cogs/tickets/modmail.py`: un DM apre un canale dello staff (`/admin-ticket modmail attiva`), risposta anche anonima
  (`/ticket rispondi`), chiusura con transcript solo al log (`/ticket dm-chiudi`), blocco utenti (`/admin-ticket modmail blocca`),
  menu se l'utente è in più server (migrazione 0101). Il testo dei messaggi non è salvato nel database.
  Con un solo server il primo DM chiede conferma con un bottone prima di creare il canale; il menu e la conferma scadono
  e liberano l'utente. Il blocco (`modmail_blocks`) è conservato come l'elenco della verifica.
- `[x]` 23.13 Moduli e candidature (NF-34)
  → **Stato 13/10:** `/admin-moduli candidature crea|elimina|elenco`, `/utility modulo` (0096): fino a 5 domande, Accetta/Rifiuta persistenti, ruolo all'accettazione. Da provare live.
- `[x]` 23.14 Effetti sonori in vocale (NF-35)
  → **Stato 14/10:** `/music suono` (il gruppo `/fun` ha 25 figli): suono della soundboard del server o di Discord, mandato dal bot musicale del canale (la musica continua) o dal primo libero, che poi esce; pausa di 10 secondi per utente. Da verificare live.
- `[x]` 23.15 Bot con marchio proprio per i server premium (NF-38)
  → **Stato 14/10:** `/admin-bot premium marchio` (token da finestra, cifrato; tabella `whitelabel_bots`, 0133): il bot del marchio sta online nel suo server con nome, avatar e testo di stato. **Stato 16/10 (r8):** anche dal pannello, pagina «Bot con marchio» del server (stato senza token, collega, testo di stato, accendi/spegni, scollega), dalle stesse funzioni di `core/backup/whitelabel_bot.py`. **Stato r10:** il bot del marchio registra i comandi nel suo server e il principale li esegue (risposta con nome e avatar del marchio); da provare live. Da provare live.
- `[x]` 23.16 Profili, collezioni e giochi con le monete, senza soldi
  veri; gioco del conteggio (NF-40)
  → **Stato 15/10:** `/level profilo` è un'immagine (avatar, nome, presentazione, livello, XP, posizione, coin, collezione),
  con il colore dello sfondo comprato, il tema della rank card e lo sfondo con immagine propria; i badge (emoji) nel testo; se il disegno fallisce, l'embed di prima.
  → **Stato 13/10:** `/giochi gioca` (monetina, dadi, slot; puntata 1-10000, una sola scrittura sul saldo, pausa di 5 s),
  `/fun misura` (tema libero, stabile per il giorno, rifiuta temi su caratteristiche protette),
  `/admin-moduli conteggio` (canale, spegni, stato; a turno, record) con `core/repositories/counting_game_repo.py` (migrazione 0092);
  `/level profilo` (presentazione di 140 caratteri, badge, sfondo come colore) e `/level collezione negozio|compra|equipaggia`
  (14 oggetti nel codice, migrazione 0093, acquisto atomico). Resta fuori: sfondo con immagine (serve il disegno della card
  e un controllo delle immagini) e profilo come immagine; le vincite dei giochi non contano nella classifica del mese.
  → **Stato 14/10 (giro correzioni):** l'attesa tra due partite la decide il database nella stessa scrittura
  della puntata (`leveling_totals.ultima_partita_at`, migrazione 0097): dieci richieste insieme giocano una partita
  sola; `/giochi gioca` richiede anche il modulo Livelli; il filtro di `/fun misura` guarda le parole intere
  (non le sottostringhe) e normalizza lettere cirilliche/greche simili, caratteri invisibili, punteggiatura e
  lettere staccate.
  → **Stato 27/10 (r10):** profilo come immagine e sfondo con immagine fatti il 15/10; le vincite dei giochi con le monete restano fuori dalla classifica del mese per scelta (niente premi per il gioco d'azzardo).
- `[x]` 23.17 Idee rimandate di `BACKLOG.md`: missioni, traguardi,
- `[x]` 23.35 Citazioni, uso dei comandi, registro dello staff (catalogo #128 B16, D69, r21util) — `/fun citazioni aggiungi|caso|cerca|elimina` (testo ≤1000, max 500 per server, elimina solo quelle salvate da te), menu «Salva citazione», `/admin-moduli citazioni azione` (esporta/importa JSON 1 MiB, elimina tutte con conferma); `metrica:Comandi usati` in `/utility serverstats` (conteggio per server e giorno, 90 giorni); evento di log «Comandi dello staff usati» (25° interruttore, menu dei log pieno). `/fun quote` è diventato `caso fonte:famose` (migrazione 0558 della politica). Migrazione 0555.
- `[x]` 23.36 Strumenti del server (catalogo #128 B17, D69, r21util) — `/mod-canali espressione` (emoji da file o da un'emoji di un altro server, o sticker; controlla `create_expressions` di chi scrive e del bot, 256 KiB emoji / 512 KiB sticker, posti per livello di boost, immagine passata da safe_image), `/mod-canali thread` (crea, archivia, elimina con conferma e permesso ricontrollato al tasto), `/voice vai` (il bot salta il limite di posti: lo controlla a mano), `/admin-ruoli massa azione:esporta l'elenco formato:csv|txt|json` (stessi filtri; fino a 50.000 righe; il csv difende dalle formule).
- `[x]` 23.37 Risposte automatiche: regex, «inizia con», svuota, globali (catalogo #128 B18, D69, r21util) — `/admin-messaggi risposte crea` con modalità «espressione regolare» (RE2, ≤200 caratteri, nessun backtracking) e «il messaggio inizia così» (segnaposto `{resto}`, ≤500 caratteri, menzioni neutralizzate); `risposte svuota` con conferma; `risposte globali accese:` ; `/owner system risposte-globali` (max 20, solo OWNER_ID; valgono solo se il server non ha una sua risposta e non le ha spente). Il passaggio a `/admin-tag risposte` viene col gruppo `/admin-tag` (B19). Migrazione 0556.
- `[x]` 23.38 Tag: gruppi `/tag` e `/admin-tag`, opzioni, risposte con peso (catalogo #128 B19, D69, r21util) — `/utility tag` diventa `/tag usa`; i comandi `admin-messaggi tag|risposte …` diventano `/admin-tag tag …` e `/admin-tag risposte …` (la politica salvata segue il nome, migrazione 0557). `/tag usa` ha `bersaglio:`. `/admin-tag tag opzioni` (permesso Discord richiesto, bersaglio `{bersaglio}`, cancella l'innesco col prefisso, risposta nel canale / in privato / in un altro canale, solo NSFW; il canale cancellato riporta il tag a rispondere dove si usa), `/admin-tag tag risposte` (finestra, fino a 5 risposte con peso `3| testo`, una a caso in proporzione). Testo dei tag fino a 4.000 caratteri: testo semplice in due messaggi, embed 4.096.
- `[x]` 23.39 Tag: reazioni, cancellazioni, messaggi modificati (catalogo #128 B20, D69, r21util) — `/admin-tag tag opzioni` con `reazioni` (fino a 5 emoji), `si_cancella_dopo` (5–3.600 secondi, prenotato dallo scheduler), `cancella_messaggi` (ultimi 1–100 messaggi non fissati e più giovani di 14 giorni; chi usa il tag deve avere «Gestire i messaggi» nel canale), `anche_modificati` (un messaggio modificato in un comando fa scattare il tag una volta sola, entro 10 minuti dall'invio).
- `[x]` 23.40 Tag: proprietà, scambio e gruppi (catalogo #128 B21, D69, r21util) — `/tag crea|modifica|elimina|prendi` (solo con il ruolo scelto da `/admin-tag tag creatori`; max 10 tag a testa, testo ≤2.000 senza menzioni, mai ruoli né ping); `/admin-tag tag sostituisci da: a:` (anteprima del numero e conferma; i tag che passerebbero i 4.000 caratteri non si toccano), `esporta formato:codice|file` (codice di 8 caratteri valido 7 giorni; JSON ≤1 MiB; senza ruoli né canali) e `importa codice:|file:` (salta nomi già presi e oltre i 50), `gruppi azione: gruppo: canale: ruolo:` (un tag di un gruppo si usa solo nel canale e/o col ruolo del gruppo; `opzioni gruppo:` lo assegna).
- `[x]` 23.41 Ban o kick in blocco per invito (catalogo #128 UTL-184, D69, r21util) — `/mod-ban massa invito codice: azione: reason:` con completamento sui codici registrati: prende chi è entrato con quel codice e non è uscito (max 200), poi la stessa conferma, gli stessi controlli, tetto, pause e stop ai 403 di `/mod-ban massa entrati`.
- `[x]` 23.42 Sondaggio a bottoni (catalogo #128 B22, D69, r22util) — `/sondaggi bottoni domanda: opzioni: durata: anonimo: risultati: multipla: ruolo: pesato: chiudi_a_voti: canale:` (2-20 opzioni separate da `|`, bottoni persistenti `sb:<id>:<n>` in 5 righe da 5, max 5 sondaggi aperti a testa); voto senza corse (blocco per sondaggio), anonimo (nessun elenco di votanti), risultati alla fine, ruoli riservati (menu in «Gestisci»), pesi per ruolo (`/admin-moduli sondaggi pesi`, max 25, vale il più alto), chiusura a N votanti e alla scadenza (scheduler), `/sondaggi modifica` (finestra; togliere un'opzione votata chiede conferma); chi esce o è bannato perde il voto. Alla chiusura restano i totali. Migrazione 0559.
- `[x]` 23.43 Sondaggi programmati e gestione (catalogo #128 B23, D69, r23util) — `inizia_tra` su `/sondaggi bottoni` e `/sondaggi crea` (da 1 minuto a 30 giorni: stato «programmato», si pubblica dallo scheduler, una volta sola); `chiudi_a_voti` anche sul sondaggio nativo (conteggio da `on_raw_poll_vote_add/remove`, chiusura con `end_poll`); `/sondaggi gestisci azione:elenco|riepilogo|chiudi sondaggio:` (autore o Gestisci messaggi; con risultati nascosti il riepilogo mostra solo i votanti). Voto su opzione tolta: testo proprio. Migrazione 0560 (`sondaggi_nativi`).
- `[x]` 23.44 Eventi con iscrizioni (catalogo #128 B24, D69, r23util) — gruppo `/eventi` per tutti: `crea titolo: quando: posti: descrizione: ruolo_ping: canale: evento_discord:` (serve «Crea eventi»; data `24/12/2026 21:00` nel fuso salvato o in Europe/Rome, oppure `3d`), `elenco [evento]` (prossimi, o iscritti a pagine da 15), `modifica`, `annulla` (autore o «Gestisci eventi»). Bottoni persistenti «Ci sono», «Forse», «Esco», «Iscritti»; posti mai superati (blocco per evento), lista d'attesa in ordine di arrivo con avviso a chi entra; promemoria 15 minuti prima a chi ha detto sì (scheduler, saltato se l'evento è stato spostato); ruolo avvisato solo con «Menziona tutti»; evento nativo di Discord esterno di 3 ore a richiesta. Max 10 eventi in programma a testa. Finiti restano 90 giorni. Migrazione 0561.
- `[x]` 23.45 Motore degli script dei tag (catalogo #128 B25, D69, r24util) — il testo di un tag può avere chiamate `{funzione:arg|arg}` (italiano con alias inglesi): `se` (confronti `== != > < >= <= ~ !~`), `e`, `o`, `non`, `var` (e lettura `{nome}`, max 50), `lista`, `caso`, `ripeti` (max 50), `calcola` (AST sicuro di `user_app_strumenti`), `maiuscolo`, `minuscolo`, `titolo`, `sostituisci`, `regex` (solo re2, modello ≤100), `lunghezza`, `data` (direttive ammesse e nomi in italiano), `tra` (`<t:…:R>`, fino a 365 giorni). Interprete nostro (`core/utilita/tag_script_logic.py`): mai `eval`/`exec`/Jinja, nessun accesso a rete, file o oggetti Python. Tetti: 200 operazioni, profondità 10, script 4.000, valore intermedio 2.000, uscita 4.000, tempo 1 s; oltre si ferma. Un `{nome}` sconosciuto resta scritto (segnaposto `{user}` ecc. come prima). `args` e `username` arrivano con le menzioni rese inerti; l'invio resta con `AllowedMentions` esplicito (everyone mai, ruoli solo se il tag lo chiede). I tag senza chiamate non passano dal motore. Test `tests/test_tag_script_logic.py`, `tests/test_tag_script_cog.py`.
- `[x]` 23.46 Dati, errori e prova degli script (catalogo #128 B26, D69, r24util) — `{dati:get|chiave|predefinito}`, `{dati:set|chiave|valore}`, `{dati:del|chiave}` (alias `store`, `db`): dati per server, max 1.000 chiavi (5.000 con il Premium), valore 1 KB, chiave `[a-z0-9_.-]` fino a 64, 10 scritture per uso. Gli errori dello script si registrano (ultimi 10 per tag, spariscono con il tag): `/admin-automazioni script errori nome:` (gruppo nuovo, `manage_guild`). `/tag prova` (staff e creatori di tag): finestra con script (≤ 4.000) e argomenti, stessi tetti, legge i dati veri ma non scrive nulla e non salva niente. UTL-024 (tag che lancia comandi) resta come alternativa: le azioni da un elenco chiuso arrivano con B27. Migrazione 0562 (`tag_dati`, `tag_errori`), `core/repositories/tag_script_repo.py`, `cogs/utility/automazioni.py`. Test `tests/test_tag_script_dati.py`, `tests/test_automazioni_script.py`.
- `[x]` 23.47 Inneschi dei tag (catalogo #128 B27, D69, r24util) — `/admin-automazioni inneschi aggiungi tag: tipo: valore: ruolo: canale: escludi:`, `elenco`, `togli`, `avvia-ora` (scelta dall'elenco). Tipi: reazione (un'emoji, in ogni canale o in uno), intervallo (`30m`, `2h`, `1g`, da 10 minuti a 30 giorni), orario (cron a 5 campi, almeno 10 minuti tra due giri, ora di Roma), bottone (`embed:posizione` di un bottone «tag» che esiste: il tag risponde nel canale, davanti a tutti), ruolo dato o tolto. `escludi` salta ore e giorni (`23-7 sab dom`). A tempo e a ruolo serve il canale. Max 25 per server; i giri sono dello scheduler (azione `tag_innesco`, il giro dopo si prenota prima di eseguire; un innesco tolto fa finire la catena). A tempo parla il bot e non tocca i ruoli; con una persona valgono permesso, gruppo e pausa del tag. Un canale cancellato porta via i suoi inneschi, un tag eliminato i suoi. Migrazione 0563 (`tag_inneschi`), `core/utilita/tag_inneschi_logic.py`, `core/repositories/tag_inneschi_repo.py`, `cogs/utility/inneschi.py`, `CustomCommandsCog.esegui_innesco`. Test `tests/test_tag_inneschi.py`, `tests/test_inneschi_cog.py`, `tests/test_innesco_esecuzione.py`.
- `[x]` 23.48 Comandi e menu del server (catalogo #128 B28, D69, D60, r24util) — `/admin-automazioni slash pubblica nome: tag: sotto: descrizione:`, `togli`, `elenco`, `menu azione: tipo: nome: tag:`. Il comando risponde come `/tag usa` (stessi permessi, pausa, script, opzione `argomenti` ≤ 200); con `sotto` il nome diventa un gruppo. Tetti nostri: 25 nomi per server (Discord 100), 25 sotto-comandi, 5 voci di menu per tipo utente/messaggio (Discord 15); nomi ≤ 32, mai uguali a un comando globale, mai con admin, mod, founder in testa (D60); la voce di menu del messaggio passa il testo (≤ 200) come argomenti, quella dell'utente il bersaglio. Sync con Discord: una sola `tree.sync(guild=...)` (sovrascrittura in blocco) per server, solo se l'impronta delle definizioni è cambiata, al massimo una ogni 5 minuti (le altre si fondono in una sola, prenotata nello scheduler e riprovata dopo un errore) e al massimo 200 creazioni al giorno (LIM tab. 85). All'avvio i comandi si rimettono nell'albero senza sync. Migrazione 0564 (`comandi_server`, `menu_server`, `slash_server_stato`), `core/comandi/slash_server_logic.py`, `core/repositories/slash_server_repo.py`, `cogs/utility/slash_server.py`. Test `tests/test_slash_server.py`, `tests/test_slash_server_cog.py`.
  serie, battle pass, profilo globale positivo, punteggio di rischio,
  carico dello staff (NF-41, fase F14)
  → **Stato 1/11 (r12, D49, D50, D51):** fatto tutto. `/level progressi` apre una finestra con menu: missioni del giorno, della
  settimana e di tutto il server; traguardi per categoria e nascosti; serie con regola delle 36 ore, scudo comprabile (150 monete),
  promemoria a 20 ore per chi lo chiede e premi estetici a 7/14/30/60/100 giorni; pass di 90 giorni con 50 livelli e traccia premium
  (boost o 500.000 monete); profilo globale. `/admin-livelli progressi attivo: obiettivo_server:`. `/mod-casi rischio`; `/mod-casi carico` solo ADMIN, con
  tempo di risposta, ticket riaperti, sanzioni annullate in appello, voto e proposta di turni. File: `core/economia/progressi_logic.py`,
  `core/economia/progressi_service.py`, `core/repositories/progressi_repo.py`, `cogs/leveling/progressi.py`, `core/tornei/staff_rischio_logic.py`,
  `core/repositories/staff_carico_repo.py`, `cogs/moderation/rischio_staff.py`; migrazioni 0481-0484. Test: `tests/test_progressi.py`,
  `tests/test_staff_rischio.py`, `tests/test_profiles.py`.

## §24 PANNELLO WEB: CONFIGURAZIONE DEI SERVER — da fare (fase F10)

Completa la parte C più sotto (pagine di verifica e dell'owner).

- `[x]` 24.1 Accesso con Discord e scelta del server (NF-20)
  → **Stato 14/10:** `core/pannello/web_panel_server.py` (aiohttp, nello stesso processo del bot, porta `WEB_PANEL_PORT`): OAuth2 `identify` con `state` legato al browser, sessioni nel database (0150, solo l'impronta), cookie HttpOnly/SameSite=Lax (`Secure` e `__Host-` su https), CSRF, controllo dell'origine, limite di frequenza, CSP. Permessi come `/admin` controllati a **ogni** richiesta (`core/web/panel_bridge.py`, membri chiesti a Discord tenuti 30 s); il ruolo admin del bot si sceglie solo con «Amministratore» (D28); `X-Forwarded-For` letto solo dai proxy di `WEB_PANEL_TRUSTED_PROXY`. Spento senza le variabili del `.env`. Da provare live.
- `[x]` 24.2 Una pagina per modulo, con interruttore e impostazioni
  → **Stato 27/10 (r10):** una pagina per server: interruttore di ogni modulo (per categoria), ruoli del bot, lingua, storico, premium, marchio, aspetto e, dal r10, `/server/<id>/admin-ai` (consenso e accensione, privacy, lunghezza, memoria; punto unico `core/ai/ai_impostazioni.py`, lo stesso di `/admin-ai`). Mancano le impostazioni interne degli altri moduli (canali, testi, soglie): ognuna va portata dall'area che la possiede in un punto unico come `core/base/config_schema.py`, poi aggiunta al pannello.
  → **Stato 28/10 (r12):** pagine per modulo `/server/<id>/modulo/<nome>` con interruttore e impostazioni per i moduli verify, music, tickets, moderazione, segnalazioni, comandi personali, suggerimenti, spam-trap, automod, inviti (`core/base/config_impostazioni.py`, test_config_impostazioni, test_web_panel_moduli). Restano i moduli senza scheda e le chiavi a elenco, che si cambiano dai comandi.
  → **Stato 22/12:** completo, vedi 24.15.
- `[x]` 24.3 Il pannello scrive le **stesse** impostazioni dei comandi,
  con gli stessi controlli (`core/base/config_schema.py`)
  → **Stato 27/10 (r10):** tutte le scritture del pannello passano da un punto unico (moduli, lingua, ruoli, permessi, marchio, aspetto, premium dell'owner `core/abbonamenti/premium_flags.py`, manutenzione AI `core/ai/ai_servizio.py`). Prima: moduli e lingua da `core/base/config_schema.py` (usato anche da `/admin-bot setup attiva`, configurazione guidata, `/admin-bot lingua set`), ruoli da `core.command_access.imposta_ruolo`. Ogni nuova impostazione del pannello va prima portata in un punto unico.
- `[x]` 24.4 Il bot vede un cambio fatto dal pannello senza riavvio
  → **Stato 14/10:** il pannello gira nel processo del bot e scrive dagli stessi metodi del database, che svuotano le cache; parte anche `modules_updated`.
- `[x]` 24.5 Editor visuali: embed, immagine di benvenuto, rank card,
  moduli dei ticket
  → **Stato 28/10 (r12):** editor di embed salvati e del messaggio di benvenuto con anteprima (`core/web/web_editor.py`, `core/pannello/web_panel_editor.py`, test_web_panel_editor).
  → **Stato 22/12/2026:** completi. Immagine di benvenuto e rank card del server con anteprima PNG vera, prima di salvare (`core/pannello/web_panel_editor_immagini.py`, punti unici `core/utilita/benvenuto_immagine.py` e `core/economia/card_server.py`, usati anche dai comandi); domande dei moduli nella pagina dei pannelli ticket (`core/ticket/ticket_pannello_opzioni.py`).
- `[x]` 24.6 Pagine legali: privacy policy e termini
  → **Stato 27/10 (r10):** `/privacy` e `/termini` fatte (vedi C.5). Manca la rilettura del testo da parte dell'owner.
  → **Stato 28/10 (r12):** pagine fatte (vedi C.5). Da attivare: l'owner rilegge il testo (bozza) e scrive gli indirizzi nel Developer Portal.
- `[x]` 24.7 Pagamento del premium: abbonamento dentro Discord e
  pagamento esterno registrato dall'owner (NF-22)
  → **Stato 14/10:** fatti abbonamento Discord (`premium_entitlements`, 0131), `/admin-bot premium stato` e codici (`/admin-bot premium riscatta`, 0132); pagamento esterno = `/owner premium grant`. Pagina del pannello `/server/<id>/premium` fatta (stesse righe di `/admin-bot premium stato` e link al negozio). Da provare live (serve l'app verificata): `VERIFICA_LIVE.md`.
- `[x]` 24.8 Ruoli del pannello, panoramica, pagine per area e pagine pubbliche (CFG-001, CFG-002, CFG-003, CFG-006, CFG-027, VOC-020, STA-012, LIV-062, STA-061; r1web)
  → **Stato 20/11 (r1web):** `core/pannello/web_panel_accesso.py` (livelli admin, scrittura, lettura da `web_panel_ruoli`, 0750; politica dei comandi valida nelle scritture), `core/pannello/web_panel_panoramica.py` (pagina iniziale), `core/pannello/web_panel_vocali.py`, `core/pannello/web_panel_pubblico.py` (statistiche pubbliche, indirizzo breve della classifica, chiave API; 0751), `core/pannello/web_panel_avvisi.py` (avvisi nel sito o in DM, niente email; 0752), rotte in `core/pannello/web_panel_pagine.py`. Test: `tests/test_panel_accesso.py`, `test_panel_vocali.py`, `test_panel_pubblico.py`, `test_panel_avvisi.py`. Non fatto: ALR-049 (D99, manca l'OAuth di Twitch).
- `[x]` 24.9 Pagine web per backup, ticket, ruoli collegati e interruttori AI (BKP-041, TKT-085, ALR-049, AI-017; r2web)
  → **Stato 22/11 (r2web):** `core/pannello/web_panel_backup.py` (elenco, scheda, eliminazione con conferma; stessi permessi di `/admin-backup`; nessun caricamento dal web), `core/pannello/web_panel_ticket.py` (risposta dal sito, solo staff del ticket, menzioni spente), `core/pannello/web_panel_ruoli_collegati.py` + `core/ruoli/ruoli_collegati_logic.py` + `core/ruoli/ruoli_collegati_rete.py` + `core/repositories/ruoli_collegati_repo.py` (OAuth di Twitch e di Discord, `state` firmato, token cifrati, migrazione 0753), `/server/<id>/ai/interruttori` in `core/pannello/web_panel_ai.py`, schede nuove per log e livelli in `core/base/config_impostazioni.py`. Vedi D107. Da provare dal vivo: `VERIFICA_LIVE.md`, sezione r2web.

- `[x]` 24.10 Identità dei bot secondari nel server (MUS-090, D111; r3web)
  → **Stato 23/11 (r3web):** `core/base/bot_identita.py` (nickname e avatar del server di Mod, Creator, NSFW, App con `Member.edit`; bot musicali esclusi; permesso «Gestisci server» riletto; pausa 4 cambi ogni 10 minuti; ritorno all'originale sempre possibile; logo ricodificato dalla pipeline D74) e `cogs/utility/identita_bot.py` (`/admin-bot setup identita-bot`). Test: `tests/test_bot_identita.py`. Prova live in `VERIFICA_LIVE.md`.
- `[x]` 24.11 Verifica con i ruoli collegati di Discord (VER-027, D111; r3web, #118)
  → **Stato 23/11 (r3web):** sulla base di ALR-049. `core/ruoli/ruoli_collegati_verifica.py` (corpo unico Twitch più verifica, rinnovo del token, aggiornamento quando la verifica del server riesce: gancio in `cogs/security/verify.py`), `core/repositories/ruoli_collegati_verifica_repo.py` (0754), rotte `/ruoli-collegati/verifica/avvia` e `/scollega` in `core/pannello/web_panel_ruoli_collegati.py`. Tre metadati: `verifica_superata`, `eta_account_giorni` (almeno), `avatar_presente`; con i due di Twitch fanno 5, il massimo di Discord. `state` firmato (scopo `vf`), monouso, dell'utente della sessione; token cifrati; l'età si ricava dall'ID. Test: `tests/test_panel_ruoli_collegati_verifica.py`. Prova live in `VERIFICA_LIVE.md`.
- `[x]` 24.12 Pagina di consenso del rientro dopo un ripristino (BKP-039, D113; r3web, #121)
  → **Stato 23/11 (r3web):** `core/pannello/web_panel_join.py` (`/join/<nome>`, `/join/<nome>/colori.css`, impostazioni `/server/<id>/join`), colonne `join_*` di `web_panel_pubblico` (0755, `core/repositories/web_panel_pubblico_repo.py`). Nome breve unico e validato come LIV-062 più riservati; senza nome vale l'ID; colori `#rrggbb`. Il consenso riusa `build_authorize_url` del ripristino (stesso `state`, sola modalità consenso, stessa callback). Stessa 404 per «non esiste» e «non disponibile». Test: `tests/test_panel_join.py`. Prova live in `VERIFICA_LIVE.md`. Scelte aperte: D118.
- `[x]` 24.13 Raccolta pubblica dei modelli di server (BKP-022/023, D127, D130; r3bkp, #121)
  → **Stato 23/11 (r3bkp):** `core/backup/backup_raccolta_logic.py` (struttura ricostruita senza dati personali, tetti, nomi puliti, ruoli pericolosi, elementi mancanti), `core/repositories/backup_raccolta_repo.py` (revisione, voti unici, solo approvati visibili), `core/pannello/web_panel_raccolta.py` (elenco pubblico in sola lettura, revisione e modifica dell'owner), `/admin-backup raccolta`, `Caricatore(solo_mancanti, pericolosi_ok)`; migrazione 0950. (da verificare live)
- `[x]` 24.14 Regola di ammissione alla pagina di consenso: controllo VPN e di rete senza salvare l'IP (BKP-040, D127, D130; r3bkp, #121)
  → **Stato 23/11 (r3bkp):** `core/pannello/web_panel_join.py` (`rete_bloccata` chiama `verify_vpn.rileva` dentro `avvia`), interruttore nella pagina del pannello, colonna `join_controllo_rete` (0951). Test: `tests/test_panel_join.py` (VPN rifiutata senza IP in nessuna tabella). (da verificare live)

- `[x]` 24.13 Ruoli collegati Twitch: giro periodico e invito dalle connessioni (ALR-049, D127, D131; r4web, #129)
  → **Stato 23/11 (r4web):** `core/ruoli/ruoli_collegati_giro.py` (ogni 12 ore, avviato dal sito con `giro_ruoli_collegati=True` in `main.py`: rinnova il token Twitch, rilegge affiliato o partner, riscrive su Discord solo se cambia, scollega se il token è revocato; tetto 500 persone per giro, pausa tra una e l'altra, stop al primo 429), `core/repositories/ruoli_collegati_connessioni_repo.py` e migrazione 0960 (colonne `aggiornato_il`, `errori`; tabella a due sì/no). Invito facoltativo: `/ruoli-collegati/connessioni/avvia` chiede a Discord `connections` solo a chi preme il bottone, legge i tipi, salva «ha Twitch» e «ha Kick», revoca il token; la pagina propone Twitch e mostra i server in comune con ruoli che chiedono un collegamento. Kick: nessun collegamento di ruolo (D131). Test: `tests/test_panel_ruoli_collegati_giro.py`, `tests/test_panel_ruoli_collegati_invito.py`.
- `[x]` 24.14 Risposta ai ticket dal sito in tempo reale e anonima (TKT-085, D127, D131; r4web, #120)
  → **Stato 23/11 (r4web):** `core/pannello/web_panel_ticket.py` (webhook del bot per nome e avatar di chi risponde, oppure «Staff» con l'icona del server; ripiego sul messaggio del bot senza «Gestisci webhook»; menzioni spente; `/server/<id>/ticket/<n>/stato` con ETag e 304), `pannello_web/static/ticket_live.js` (controllo ogni 5 secondi, fino a 30 se non cambia niente, fermo a scheda nascosta; mai il testo dei messaggi, D74), CSP della sola scheda con `script-src 'self'` e `connect-src 'self'` (`CSP_TICKET`). Test: `tests/test_panel_ticket_live.py`, `tests/test_panel_ticket.py`.
- `[x]` 24.15 Copertura del pannello: ogni impostazione dei comandi anche dal sito, dallo stesso punto unico (D16, #91; WP1)
  → **Stato 13/12 (WP1, gruppi 1-2):** pagina Risposte (`core/pannello/web_panel_risposte.py`), età minima e rientri finti negli Inviti, 19 chiavi nuove nelle schede dei moduli (colore `#rrggbb`, testi lunghi). Gruppo 1: inventario in `revisione/02-piano/PANNELLO_COPERTURA.md` e cricchetto `tests/test_panel_copertura.py` (chiavi di `SETTINGS_SCHEMA` e funzioni `imposta_*` chiamate dai comandi: coperta, o nell'insieme `KNOWN_SENZA_PANNELLO_*` da svuotare; ogni `applica_*` del ponte deve avere una rotta). Fatti: `POST /proprietario/livello` (`panel_bridge.applica_livello_funzione`, stesso punto di `/owner premium piano`) e canale dello staff del torneo nella pagina Tornei (`imposta_canale_staff`).
  → **13/12 (WP1, gruppo 3):** pagina `/server/<id>/ticket/impostazioni` (`core/ticket/ticket_setup.py`, Bloxlink, archivio) e modalità di ripristino del backup nella pagina di rientro (`core/backup/backup_ripristino_modo.py`, `POST /server/<id>/join/modo`).
  → **13/12 (WP1, gruppo 4):** pagine «Moderazione» (`core/pannello/web_panel_moderazione.py`: DM per azione, aspetto dei casi, punto unico `moderation_aspetto.imposta_aspetto`) e «AutoMod» (`core/pannello/web_panel_automod.py`: emergenza con `automod_emergenza.imposta_config`, parole vietate).
  → **13/12 (WP1, gruppo 5):** pagine «Politica dei comandi» (`core/pannello/web_panel_politica.py`, selezione multipla con tetto) e «Sicurezza» (`core/pannello/web_panel_sicurezza.py`; punti unici `core/verifica/verify_opzioni.py`, `security_access.modifica_ruoli_staff`). Cricchetto delle chiavi vuoto.
  → **Stato 22/12:** completo: gli elenchi delle impostazioni senza pannello (`tests/test_panel_copertura.py`) sono vuoti.
- `[x]` 24.9b Pagina `/server/<id>/ticket/trascrizioni` (TKT-072): elenco con ricerca (utente, pannello, voto, motivo), apertura con CSP
  propria, opzioni (accesa, giorni 1-90) per gli admin; `core/pannello/web_panel_ticket_trascrizioni.py`. (da verificare live)

## §25 MOTORE AI — in corso (fase F12, issue #95, #50, #132)

Stato 14/10 (r6): motore in `core/ai_*.py` (porta unica `core/ai/ai_servizio.py`), fornitori dal `.env`
(D26), comandi `/admin-ai`, `/assistente`, `chiedi`, `/ticket assistente`; migrazione 0140.

Prerequisiti: privacy policy pubblicata con l'elenco dei fornitori;
consenso dell'admin per server; tetto di spesa (D13). Vietato usare i
messaggi per addestrare modelli.

L'elenco completo delle funzioni AI discusse, con la fonte, chi l'ha
chiesta e come farla, è in `revisione/01-analisi/FUNZIONI_AI.md`. Ogni
voce qui sotto porta il suo codice `AI-R`. Le voci 25.1–25.9 sono
quelle di prima. Da 25.10 in poi ci sono le funzioni discusse che non
erano in questa lista: una voce per funzione, nell'ordine dei gruppi
di quel file.

- `[x]` 25.1 Router con più fornitori in cascata e risposta locale di
  riserva (NF-24; AI-R-001, AI-R-002, AI-R-007)
- `[x]` 25.2 Cache delle risposte a domande uguali o molto simili
  (AI-R-004)
- `[x]` 25.3 Filtri di sicurezza in ingresso e in uscita; dati personali
  tolti prima dell'invio (AI-R-013)
- `[x]` 25.4 Conteggio dell'uso e tetto di spesa per server (AI-R-009,
  AI-R-010)
- `[x]` 25.5 Helpdesk: risposte sui comandi e sul server (AI-R-024,
  AI-R-033)
- `[x]` 25.6 Riassunti di canali e ticket (AI-R-043, AI-R-075)
- `[x]` 25.7 Lore: tono e ambientazione scelti dal server (tabella e
  comando possono nascere prima del motore, vedi `BACKLOG.md` §8;
  AI-R-049, AI-R-051)
- `[x]` 25.8 Generazione di immagini (AI-R-065)
- `[x]` 25.9 Interruttore per server e per canale (AI-R-017, AI-R-019)
  → **Stato 22/11 (r2bkp):** `/admin-ai interruttore` spegne una funzione per volta (AI-017, `ai_config.funzioni_spente`, 0812, controllo in `ServizioAI.controlla_accesso`); `/assistente scrivi` è il testo a richiesta (AI-001); l'immagine generata si ricontrolla e si ricodifica prima di inviarla (AI-004)

**Motore e infrastruttura**

- `[x]` 25.10 Pausa automatica del fornitore che dà errori (AI-R-003)
- `[x]` 25.11 Libreria dei contenuti generati, che cresce da sola
  (AI-R-005)
- `[x]` 25.12 Smistamento delle domande: prima regole e database, AI
  solo se serve (AI-R-006)
  → **Stato 14/10 (r6):** cache e libreria comune prima dell'AI; `chiedi` torna alla ricerca per parole. Manca uno smistamento a regole per tutte le funzioni.
  → **Stato 29/10 (r12ai):** smistamento locale prima dell'AI (`core/ai/ai_ricerca_logic.py`).
- `[x]` 25.13 Passaggio alle chiavi a pagamento con un interruttore
  (AI-R-008)
- `[x]` 25.14 Quota per utente (AI-R-011; catalogo AI-002)
- `[x]` 25.15 Quota per funzione (AI-R-012)
- `[x]` 25.16 Lista delle richieste vietate e limite di richieste per
  utente (AI-R-014)
- `[x]` 25.17 Regola "l'AI propone, una persona conferma" (AI-R-015)
- `[x]` 25.18 Livelli di privacy dell'AI per server (AI-R-016)
- `[x]` 25.19 Tempo di conservazione del contesto dell'AI (AI-R-018)
- `[x]` 25.20 Modulo AI in manutenzione o a mezzo servizio, senza
  fermare il resto (AI-R-020)
  → **Stato 27/10 (r10):** interruttore per server e per canale; se i fornitori sono fermi ogni funzione dà la sua risposta senza AI. `/owner ai manutenzione` (solo owner, migrazione 0350, tabella `ai_globale`) ferma l'AI in tutti i server con un messaggio, anche per le risposte in cache; il resto del bot continua.
- `[✗]` 25.21 AI in un processo separato (AI-R-021)
  → **Stato 29/10 (r12ai):** [✗] Rimandata (D52): era una proposta, non una richiesta dell'owner. Coda e limiti di 25.22 bastano alle misure; un secondo processo duplicherebbe pool, cache e quote su 2 CPU. Si riapre se le misure lo chiedono.
- `[x]` 25.22 Coda e limite per molte richieste insieme (AI-R-022)
  → **Stato 27/10 (r10):** limite al minuto per persona e per la moderazione (20 controlli al minuto per server). Coda vera in `core/ai/ai_coda_logic.py`: 4 chiamate insieme, fino a 40 in fila (8 per server), attesa massima 25 secondi; oltre, risposta locale «troppe richieste in fila». Il processo separato (25.21) resta a parte.
- `[x]` 25.23 AI come diritto premium a parte, con periodo di prova
  (AI-R-023)
  → **Stato 27/10 (r10):** modulo `ai` registrato: l'owner lo rende premium. Se il server non l'ha sbloccato, il consenso di `/admin-ai attiva` fa partire una prova di 7 giorni (una sola volta, `ai_config.prova_inizio`, 0350); finita la prova la porta unica risponde «prova finita». La prova vale anche per i comandi del modulo (`richiede_ai`); l'inizio resta in `ai_prove` (0351) anche dopo la cancellazione dei dati del server: togliere e rimettere il bot non la fa ripartire.

**Assistente e helpdesk**

- `[x]` 25.24 Base di conoscenza caricata dall'admin (AI-R-025)
- `[x]` 25.25 Cerca comando a parole, in qualsiasi lingua (AI-R-026)
  → **Stato 14/10 (r6):** `chiedi` risponde con l'AI nella lingua della domanda; `cerca-comando` resta per parole.
  → **Stato 29/10 (r12ai):** ricerca per parole in ogni lingua, poi AI (`cogs/utility/command_search.py`).
- `[x]` 25.26 Registro unico dei comandi letto dall'AI (AI-R-027)
- `[x]` 25.27 Risposta con al massimo 3 comandi e bottoni che aprono la
  configurazione (AI-R-028)
  → **Stato 27/10 (r10):** al massimo 3 comandi, cliccabili. Se tra i citati c'è un comando di configurazione (`/admin-ai`, `/admin`, `/admin-moduli`, `/admin-ruoli`) e il pannello è acceso (`WEB_PANEL_PUBLIC_URL`), sotto la risposta c'è il bottone «Apri nel pannello» con la pagina giusta del server (`core/ai_testi_logic.link_configurazione`). Un bot non può aprire un comando slash con un bottone: il link al pannello è l'alternativa più vicina (D18).
- `[x]` 25.28 Stato del comando nella risposta (AI-R-029)
  → **Stato 29/10 (r12ai):** stato del comando (acceso, spento, serve permesso) nella risposta.
- `[x]` 25.29 Ricerca che guarda il server e propone di attivare ciò che
  manca (AI-R-030)
  → **Stato 29/10 (r12ai):** propone di attivare i moduli spenti con bottone per l'admin.
- `[x]` 25.30 Richiesta composta: più comandi in fila e "Configura
  tutto" (AI-R-031)
  → **Stato 29/10 (r12ai):** piano in più passi e «Configura tutto».
- `[x]` 25.31 Scoperta delle funzioni: "cosa posso fare qui?" (AI-R-032)
  → **Stato 14/10 (r6):** `chiedi` risponde anche a "cosa posso fare qui?" con l'elenco dei comandi che la persona può usare.
  → **Stato 29/10 (r12ai):** «cosa posso fare qui?» con eventi in corso e comandi vicini.
- `[x]` 25.32 Il bot risponde in chat quando viene menzionato (AI-R-034;
  catalogo AI-009)
- `[x]` 25.33 Memoria corta della conversazione (AI-R-035; catalogo
  AI-011)
- `[x]` 25.34 Chiedere a parole di eseguire un comando (AI-R-036;
  catalogo AI-013)
  → **Stato 14/10 (r6):** un bot non può lanciare un comando slash per l'utente né precompilarlo: l'AI indica il comando cliccabile e i valori da mettere; la persona lo lancia.
  → **Stato 29/10 (r12ai):** **alternativa (D18):** il bot non può eseguire comandi a nome della persona; «Configura tutto» accende i moduli dal punto unico e mostra i passi cliccabili.
- `[x]` 25.35 Costruzione del server con l'AI (AI-R-037; catalogo
  AI-025)
- `[x]` 25.36 Messaggi "nello stile" di un utente (AI-R-038; catalogo
  AI-024)
  → **Stato 14/10 (r6):** `/assistente stile` usa solo i messaggi di chi lo chiede: imitare un'altra persona senza consenso non si fa (privacy).
  → **Stato 29/10 (r12ai):** /assistente stile ha l'opzione «di»: imitare un'altra persona si può solo se lei lo ha permesso con /assistente preferenza stile:Sì (migrazione 0429, di partenza no); il messaggio dice che non l'ha scritto lei. Test: tests/test_ai_stile.py

**Moderazione e sicurezza con AI**

- `[x]` 25.37 Aiuto alla moderazione: l'AI segnala, lo staff decide
  (AI-R-039; catalogo AI-018)
- `[x]` 25.38 Classificazione delle segnalazioni degli utenti (AI-R-040)
  → **Stato 29/10 (r12ai):** categoria e urgenza su `/utility report` (scelta della persona, AI o parole); menu staff persistente.
- `[x]` 25.39 Riassunto di un incidente (AI-R-041)
  → **Stato 29/10 (r12ai):** **alternativa (D42):** `/admin-ai staff incidente` al posto di `/admin-sicurezza panico riassunto` (`/admin-sicurezza` e `/admin-automod` sono al limite di peso); elenco in ordine senza AI.
- `[x]` 25.40 Assistente per le regole di AutoMod (AI-R-042)
  → **Stato 29/10 (r12ai):** **alternativa (D42):** `/admin-ai staff regola`; bottone «Attiva», nessuna regola parte da sola.

**Riassunti e ricerca**

- `[x]` 25.41 Riepilogo del server, ogni giorno o ogni settimana
  (AI-R-044)
  → **Stato 29/10 (r12ai):** `/admin-ai riepilogo imposta` (canale, ora, frequenza, canali letti); pubblica da solo, un solo bot (prenotazione), migrazioni 0422-0423.
- `[x]` 25.42 Contenuto del riepilogo fatto di numeri (AI-R-045)
  → **Stato 29/10 (r12ai):** numeri da statistiche, bacheca stelle e clan; l'AI scrive solo il tono e non può perdere le menzioni. Alternativa: «discussione più lunga» diventa «canale più vivace» (non c'è un conteggio per discussione).
- `[x]` 25.43 Avviso su parole chiave quando una discussione si accende
  (AI-R-046)
  → **Stato 29/10 (r12ai):** `/assistente avviso`: 3 parole, soglia 10 messaggi in 10 minuti, avviso in privato solo se la persona vede il canale; conteggi in memoria.
- `[x]` 25.44 Ricerca nei log con una domanda (AI-R-047)
  → **Stato 29/10 (r12ai):** **alternativa (D42):** `/admin-ai staff cerca-log` al posto di `/admin-log cerca domanda`; l'AI propone i filtri, cerca il database.
- `[x]` 25.45 Ricerca assistita sul web o su una base di conoscenza
  (AI-R-048)
  → **Stato 29/10 (r12ai):** opzione `cerca` di `chiedi`; **da attivare:** `RICERCA_WEB_URL` e `RICERCA_WEB_CHIAVE` in `.env` (spenta se mancano).

**Lore, giochi e narrazione**

- `[x]` 25.46 Temi pronti (AI-R-050)
- `[x]` 25.47 La lore viene chiesta durante il setup (AI-R-052)
  → **Stato 29/10 (r12ai):** passo del tema alla fine del wizard (saltabile) e riga nel benvenuto.
- `[x]` 25.48 La lore entra in ogni testo dell'AI del server (AI-R-053)
- `[x]` 25.49 World Boss: evento di gruppo contro un mostro (AI-R-054)
  → **Stato 29/10 (r12ai):** `/admin-ai boss` (`cogs/ai/boss.py`).
- `[x]` 25.50 World Boss: comparsa a orario e avvio a mano (AI-R-055)
  → **Stato 29/10 (r12ai):** orario e avvio a mano.
- `[x]` 25.51 World Boss: mostro creato dall'AI secondo la lore
  (AI-R-056)
  → **Stato 29/10 (r12ai):** mostro dalla libreria o scritto dall'AI.
- `[x]` 25.52 World Boss: danno secondo il livello, vita secondo i
  membri attivi (AI-R-057)
  → **Stato 29/10 (r12ai):** danno per livello, vita per attivi.
- `[x]` 25.53 Dungeon di gruppo con scelte votate (AI-R-058)
  → **Stato 29/10 (r12ai):** `/admin-ai dungeon` con voto a bottoni.
- `[x]` 25.54 Dungeon: la storia continua scritta dall'AI (AI-R-059)
  → **Stato 29/10 (r12ai):** stanze mancanti scritte dall'AI e salvate.
- `[x]` 25.55 Dungeon: esito secondo classi e livelli di chi vota
  (AI-R-060)
  → **Stato 29/10 (r12ai):** esito per classi e livelli.
- `[x]` 25.56 Misteri: frammenti di storia nascosti dall'admin
  (AI-R-061)
  → **Stato 29/10 (r12ai):** **alternativa (D18):** il premio «XP per 24 ore» è un premio XP una tantum; canale segreto riaperto e richiuso dallo scheduler.
- `[x]` 25.57 Personaggi AI creati dagli utenti (AI-R-062; catalogo
  AI-014)
- `[x]` 25.58 Installare e togliere personaggi dal server (AI-R-063;
  catalogo AI-015)
- `[x]` 25.59 Boss ed eventi di gioco uguali in più server (AI-R-064)
  → **Stato 29/10 (r12ai):** mostri e storie in libreria comune per tema.

**Immagini, voce e media**

- `[x]` 25.60 Variazioni di un'immagine appena generata (AI-R-066;
  catalogo AI-005)
- `[x]` 25.61 Ingrandimento dell'immagine generata (AI-R-067; catalogo
  AI-006)
- `[x]` 25.62 Ingrandire e ripulire un'immagine caricata (AI-R-068;
  catalogo AI-007)
- `[x]` 25.63 Quota di immagini e pacchetti in più (AI-R-069; catalogo
  AI-008)
- `[x]` 25.64 Immagine del boss nell'annuncio (AI-R-070)
  → **Stato 29/10 (r12ai):** immagine del boss nell'annuncio.

**Ticket e staff**

- `[x]` 25.65 Bottone "Chiedi all'assistente" dentro il ticket
  (AI-R-071)
  → **Stato 14/10 (r6):** `/ticket assistente` al posto del bottone (il messaggio di apertura è dei file dei ticket).
  → **Stato 29/10 (r12ai):** bottone «Chiedi all'assistente» nel messaggio di apertura (vista persistente `aitk:chiedi`, solo dove l'AI è accesa); il comando resta.
- `[x]` 25.66 Prima risposta automatica nei ticket (AI-R-072)
  → **Stato 29/10 (r12ai):** `/admin-ai staff prima-risposta` per pannello; una sola risposta per ticket, subito se c'è già testo (motivo, modulo) o al primo messaggio; la risposta standard dello staff ha la precedenza; migrazione 0424.
- `[x]` 25.67 Bozza di risposta per lo staff (AI-R-073)
- `[x]` 25.68 Smistamento dei ticket (AI-R-074)

**Livelli, economia e community**

- `[x]` 25.69 Nomi a tema per moneta, punti e titoli (AI-R-076)
  → **Stato 29/10 (r12ai):** nomi a tema (`/admin-ai lore nomi_a_tema`), migrazione 0422.
- `[x]` 25.70 Premi del World Boss (AI-R-077)
  → **Stato 29/10 (r12ai):** premi con tetti e ruolo a tempo.
- `[x]` 25.71 Frammenti di lore da collezionare (AI-R-078)
  → **Stato 29/10 (r12ai):** `/assistente frammenti`.
- `[x]` 25.72 Spirito Yokai: affinità che cresce con l'attività
  (AI-R-079)
  → **Stato 29/10 (r12ai):** `/assistente spirito`.
- `[x]` 25.73 Traguardo "primo comando scoperto con l'AI" (AI-R-080)
  → **Stato 29/10 (r12ai):** traguardo registrato.

**Traduzione e lingue**

- `[x]` 25.74 Traduci un messaggio o un testo (AI-R-081; vedi B.2)
- `[x]` 25.75 Traduzione automatica dei messaggi di un canale (AI-R-082;
  catalogo AI-020)
- `[x]` 25.76 Traduzione reagendo con una bandiera (AI-R-083; catalogo
  AI-021)
- `[x]` 25.77 Traduzione che raccoglie i messaggi successivi dello
  stesso autore (AI-R-084; catalogo AI-022; NF-36)
  → **Stato 29/10 (r12ai):** core/comandi/traduzione_gruppo_logic.py e cogs/ai/traduzione.py: i messaggi di fila della stessa persona (attesa 4 s, al massimo 6 messaggi e 1500 caratteri) si traducono con una sola richiesta; la risposta cita il primo messaggio. Test: tests/test_ai_cogs.py, tests/test_ai_voce.py
- `[x]` 25.78 Elenco delle lingue per la traduzione (AI-R-085; catalogo
  AI-023; NF-36)
- `[x]` 25.79 Riconoscere la lingua della domanda (AI-R-086)
- `[x]` 25.80 Cache delle traduzioni (AI-R-087)
- `[x]` 25.81 L'AI risponde nella lingua giusta (AI-R-088; catalogo
  AI-016)

**Owner e analisi**

- `[x]` 25.82 Scelta del modello e della lunghezza delle risposte
  (AI-R-089; catalogo AI-012)
  → **Stato 14/10 (r6):** lunghezza delle risposte per server (`/admin-ai privacy`); i modelli si scelgono nel `.env` per fornitore.
  → **Stato 29/10 (r12ai):** /owner ai modello (solo owner, core/ai/ai_override_logic.py, imposta_scelte_owner): modello di ogni fornitore e tetto di lunghezza delle risposte per tutti i server, a caldo, migrazione 0428 (D52). Test: tests/test_ai_scelte_owner.py
- `[x]` 25.83 Spesa e uso visti dall'owner (AI-R-090)
- `[x]` 25.84 Richieste di cancellazione dei dati lette prima dall'AI
  (AI-R-091)
  → **Stato 29/10 (r12ai):** core/ai/ai_privacy_logic.py, cogs/ai/_privacy_ai.py: /owner privacy richieste mostra per ogni richiesta un riassunto e un'azione proposta dall'AI (eseguire, chiedere chiarimenti, rifiutare), o una proposta fissa se l'AI è ferma. Non cancella nulla: approva e rifiuta restano a mano. Test: tests/test_ai_privacy.py

**App utente e Desktop**

- `[x]` 25.85 Cerca comando e scoperta delle funzioni dentro l'app
  utente (AI-R-092)
  → **Stato 29/10 (r12ai):** cogs/user_app/assistente_app.py, core/app/user_app_assistente_logic.py: /trova in iYokai App cerca tra comandi e menu sul messaggio dell'app, senza AI. Test: tests/test_user_app_assistente.py
- `[x]` 25.86 Assistente AI personale (AI-R-093)
  → **Stato 29/10 (r12ai):** /assistente in iYokai App: assistente personale con l'AI che conosce l'elenco delle funzioni dell'app, memoria breve, rispetta la preferenza personale (/assistente preferenza); con l'AI ferma risponde come /trova.
- `[x]` 25.87 Preferenza personale: assistente acceso o spento
  (AI-R-094)
  → **Stato 29/10 (r12ai):** `/assistente preferenza`.
- `[x]` 25.88 Spiega o riassumi un messaggio (AI-R-095; vedi B.2)
  → **Stato 14/10 (r6):** `/assistente spiega` con il link del messaggio; il menu sul messaggio arriva con l'app utente (B.2).
  → **Stato 29/10 (r12ai):** Fatto dal ramo r12piatt (B.2): menu «Spiega o riassumi» sul messaggio dell'app, con /assistente spiega nel bot principale.
- `[x]` 25.89 "Spiega questo Yokai": scheda di lore a richiesta
  (AI-R-096)
- `[x]` 25.90 Desktop: traduzione rapida (AI-R-097; vedi D.8)
  → **Stato 29/10 (r12ai):** Fatto dal ramo r12piatt (D.8): traduzione rapida di iYokai Desktop, che usa la stessa funzione di traduzione dell'app.

**Pannello web**

- `[x]` 25.91 Pagina AI del pannello (AI-R-098; vedi 24.2)
  → **Stato 29/10 (r12ai):** core/pannello/web_panel_ai.py (una riga in web_panel_server): oltre alla pagina base, /server/<id>/ai/altro con lore, tetto di spesa e quote, parole vietate e canali spenti, dagli stessi punti dei comandi (core/ai/ai_impostazioni.py). Test: tests/test_web_panel_ai.py
- `[x]` 25.92 Riepilogo del server visibile sul pannello (AI-R-099)
  → **Stato 29/10 (r12ai):** l'ultimo riepilogo è salvato in `ai_riepiloghi.ultimo_testo`; la pagina `/server/<id>/ai/riepilogo` del pannello lo mostra (vedi 25.91).
- `[x]` 25.93 Pagina "Uso dell'AI" nel centro privacy (AI-R-100)
  → **Stato 29/10 (r12ai):** /server/<id>/ai/uso: livello dei messaggi, servizi esterni in uso e tabella di cosa conserva l'AI (dal registro dei dati, stessa fonte della privacy policy).

**Richieste dell'owner del 05/10/2026** (D19)

- `[x]` 25.94 Scelta del servizio per tipo di lavoro e per fascia:
  chat semplice, testo, giudizio, codice, traduzione, confronto,
  immagini, audio, musica, video (AI-R-101)
  → **Stato 14/10 (r6):** tipi chat, testo, giudizio, codice, traduzione, confronto, immagine; audio, musica e video sono accettati nella configurazione ma non hanno ancora un trasporto.
  → **Stato 29/10 (r12ai):** /owner ai modello cambia fascia e tipi di lavoro di ogni fornitore a caldo; l'audio passa dal motore della voce (D44); musica e video restano accettati ma senza trasporto, per mancanza di un servizio adatto (D52, alternativa D18).
- `[x]` 25.95 Quote di ogni servizio contate in anticipo, con cambio
  di servizio prima di finirle (AI-R-102)
- `[x]` 25.96 Controllo delle chiavi ogni ora e avviso all'owner
  (AI-R-103)
- `[x]` 25.97 Risposte standard imparate dalle risposte dello staff
  nei ticket, con i loro allegati (AI-R-104; vedi §13)
  → **Stato 13/10 (parte senza AI):** alla chiusura il bot propone nel canale dei log la prima risposta dello staff (allegati
  ricaricati nel log); bottoni Approva/Modifica/Scarta (persistenti); ricerca per parole (`core/ticket/ticket_standard_logic.py`);
  accese per pannello (`/admin-ticket risposte standard`), migrazione 0102. Resta con l'AI: scelta della risposta migliore e delle
  parole chiave, riconoscimento del tema oltre le parole, archivio durevole dei file (oggi: link nel canale dei log).
  **Dati personali (giro 14/10, migrazione 0105):** la riga ricorda `user_id` di chi aveva scritto (esportazione e cancellazione
  dati nel registro); titolo, parole e corpo non tengono menzioni, e-mail, link, numeri lunghi né il nome dell'utente
  (`{utente}` nel corpo, sostituito al momento dell'uso); se dopo la risposta pronta l'utente scrive ancora, lo staff è chiamato.
  → **Stato 21/10 (parte con l'AI):** se le parole non bastano e l'AI è accesa nel server, l'AI sceglie tra le sole risposte
  approvate (`core/ticket/ticket_ai_logic.py`, porta `core/ai/ai_servizio.py`); non scrive testo libero. Restano: parole chiave proposte
  dall'AI e archivio durevole dei file.
  → **Stato 29/10 (r12ai):** parole chiave scelte anche dall'AI, file delle risposte conservati nel database (migrazione 0425) e rimandati con la risposta; la scelta della risposta migliore era già fatta (#139).
- `[x]` 25.98 Ticket senza risposta dopo N minuti: il bot chiede
  nella lingua dell'utente, risponde se sa, altrimenti chiama il ruolo
  giusto (AI-R-105; vedi §13)
  → **Stato 13/10 (parte senza AI):** timer nello scheduler (`ticket_sollecito`, `/admin-ticket sollecito`), domanda in
  italiano, risposta standard se c'è, altrimenti chiama il ruolo scelto per il pannello (o i ruoli di supporto). Resta con
  l'AI: lingua dell'utente e scelta tra moderatore e amministratore secondo il caso.
  → **Stato 21/10 (parte con l'AI):** sollecito tradotto nella lingua dell'utente (senza AI: italiano o italiano e inglese);
  se il pannello non ha un ruolo scelto, l'AI dice se chiamare il ruolo moderatore o amministratore del bot (senza AI:
  i ruoli di supporto). (da verificare live)
- `[x]` 25.99 Storie di dungeon intere, con tutte le strade e i
  finali, salvate e riusate in ogni server con lo stesso tema
  (AI-R-106)
  → **Stato 29/10 (r12ai):** storie intere salvate in libreria.
- `[x]` 25.100 Funzione richiesta che non esiste: bozza del codice in
  una pull request per l'owner (AI-R-107)
  → **Stato 29/10 (r12ai):** cogs/ai/bozze.py, core/ai/ai_bozza_logic.py, core/web/github_bozze.py, migrazione 0427: una richiesta di comando approvata dall'owner (flusso già esistente) diventa una bozza scritta dall'AI (tipo codice, al massimo 5 al giorno), salvata in ai_bozze e, con GITHUB_BOZZE_TOKEN e GITHUB_BOZZE_REPO, una pull request in bozza con un file di proposta in bozze_ai/. Senza token la bozza arriva all'owner come file in DM. Non unisce mai. Test: tests/test_ai_bozze.py
- `[x]` 25.101 Cerca comando: mostra anche le alternative, spiegate
  (AI-R-108; vedi §21)
  → **Stato 29/10 (r12ai):** alternative spiegate.
- `[x]` 25.102 Sintesi vocale sul server, con cache dell'audio e toni (altre lingue: fornitore `audio` locale Kokoro facoltativo, `core/voce/voice_sintesi.py`; PCM → OGG Opus in `core/voce/voice_audio.py`; `/ai parla` con `lingua` e `privato`, traduzione del vocale salvata per lingua in `ai_voce_traduzioni`, migrazione 1060)
  della voce scelti dall'admin (AI-R-109; vedi 14.19)
  → **Stato 29/10 (r12ai):** cogs/ai/voce.py, core/voice_*.py (profili e toni, cache, motore Piper Paola via sherpa-onnx dietro MotoreVoce). Si accende da .env (VOCE_MODELLO_DIR); spento il bot manda solo il testo. Da attivare: installare sherpa-onnx e il modello. Test: tests/test_ai_voce.py
- `[x]` 25.103 Trascrizione e traduzione del vocale nella lingua di chi
  preme il bottone (AI-R-110)
  → **Stato 29/10 (r12ai):** VocaleView (aivc:tr, aivc:tl): bottoni persistenti sotto ogni vocale, risposta privata nella lingua del client; testo salvato 90 giorni in ai_vocali (migrazione 0426).
- `[x]` 25.104 Trascrivi e traduci i vocali registrati dalle persone,
  anche dall'app utente (AI-R-111)
  → **Stato 29/10 (r12ai):** Menu «Trascrivi vocale» in iYokai App (cogs/user_app/voce_app.py), limite 120 s e 8 MiB. Spento finché manca VOCE_TRASCRIZIONE_URL con VOCE_TRASCRIZIONE_ADDESTRA=no (D19). Da attivare: scegliere il servizio.
- `[x]` 25.105 Saluti a voce: risposta al "buongiorno" con il nome, una
  sola risposta per più persone (AI-R-112)
  → **Stato 13/12 (VO2, voce 5):** `a_voce` su `/ai scrivi` e `/assistente` (vocale solo nei privati), menu «Leggi ad alta voce» in iYokai App (300 caratteri, filtri del server, stesso limite per persona), dungeon e boss raccontati a voce (eventi `dungeon` e `boss`: il testo è quello della libreria, l'audio resta in cache senza scadenza e vale per ogni server con la stessa storia). Annunci dello staff: già `/admin-ai voce parla` + «Nella mia lingua».
  → **Stato 13/12 (VO2):** interruttore `saluti` per server (`evento`+`acceso` in /admin-ai voce imposta, migrazione 1070), risposta nella lingua del saluto; benvenuto dopo la verifica nella lingua del client (canale di benvenuto); compleanni (`birthday_worker`), salita di livello (pausa 2 min), vincitori giveaway (`giveaway_fine`), promemoria (frase fissa, mai il testo dell'utente) e buongiorno programmato (canale + ora UTC, una volta al giorno) con `core/voce_eventi_logic.lancia_evento_vocale`; stesso schema per compleanni, livelli, giveaway, promemoria e buongiorno (`core/voce/voce_eventi_logic.py`).
  → **Stato 14/12 (VO3, passi 2 e 5):** interruttore `ticket` (migrazione 1085; chi aveva la voce accesa lo ha acceso) per il saluto all'apertura, il sollecito (#139) e le risposte standard, detti anche a voce sotto il testo, nella lingua del testo (`AiVoceCog.vocale_ticket`, aggancio unico `_dillo_a_voce` in `cogs/tickets/risposte.py`); lingua senza voce = solo testo. Radio nei canali vocali: interruttore `radio`, sigla ogni 4 brani e «Ora in onda» prima di ogni brano come file OGG in `<cartella inediti>/.voce/` letti dal nodo Lavalink locale (`core/musica/voce_radio.py`, `core/musica/voce_radio_logic.py`, aggancio in `_avvia_radio_interna`); stessa cache e coda di sintesi di sempre. Test: `tests/test_ai_voce_ticket.py`, `tests/test_ticket_standard.py`, `tests/test_ai_voce_radio.py`.
  → **Stato 29/10 (r12ai):** Saluti a voce nei canali scelti con /admin-ai voce imposta: raccolta di 6 s con fino a 3 nomi, pausa di 2 minuti per canale, frasi fisse in cache senza scadenza.
- `[x]` 25.106 Lunghezza della lore: 1.000 caratteri di base, 2.000 da Premium in su (AI-010, D127, D131; r4web)
  → **Stato 23/11 (r4web):** `core/ai/ai_impostazioni.py` (`lore_massima`, `lore_del_server`, controllo in `imposta_lore`, punto unico di comando e pannello), `core/ai/ai_testi_logic.py` (`MAX_LORE_BASE`, `MAX_LORE_PREMIUM`, `testo_lore(..., massimo)`), `cogs/ai/config.py` (campo fino a 2000, errore chiaro oltre il tetto), `core/pannello/web_panel_ai.py` e `ai_altro.html` (tetto del server nel modulo). Letture: `core/ai/ai_servizio.py` e i cog Storia, Riepilogo e Lore. Test: `tests/test_ai_lore_limite.py`.

---

# B. iYOKAI APPLICATION (user-installable) — in corso (NF-36, fase F13)

**Stato 21/10 (r9):** applicazione separata (`YOKAI_APP_TOKEN`, `core/app/user_app_bot.py`, albero suo):
`/promemoria crea|elenco|annulla` (DM), `/profilo`, menu «Profilo» e «Testo pulito». Sul bot principale
`cerca-comando` e `chiedi` sono installabili dall'utente (dove il bot non c'è valgono come in DM). I comandi
installati sull'utente contano negli stessi 100 dell'app (`LIMITI.md` §1.3).

Comandi che l'utente installa **su di sé** e usa ovunque: in qualsiasi
server (anche dove il bot non c'è), nei DM e nei gruppi. L'elenco
completo, con limiti e motivi, è in
`revisione/01-analisi/APP_UTENTE_E_DESKTOP.md`.

- `[x]` B.1 Applicazione separata con installazione sull'utente
  (`USER_INSTALL`) e i tre contesti (server, DM con il bot, DM e gruppi)
- `[x]` B.2 Menu sul messaggio: Traduci, Salva nei segnalibri,
  Ricordamelo, Citazione come immagine, Meme da questa immagine,
  Controlla i link, Segnala alla rete iYokai, Spiega/riassumi (AI)
  → **Stato 28/10 (r12):** menu Traduci, Segnalibri, Ricordamelo, Citazione come immagine, Meme, Controlla i link, Segnala, Spiega o riassumi, Salva come risposta pronta in `cogs/user_app/`. Discord ammette 15 menu per tipo: `AlberoApp` in `core/app/user_app_bot.py` alza il tetto locale di discord.py (5). Test: test_user_app, test_user_app_messaggi_cog.
- `[x]` B.3 Menu sull'utente: Profilo iYokai (scheda Discord, livello e clan), Stato nella rete di
  sicurezza (solo per chi lo chiede, risposta privata). `cogs/user_app/personal.py`, `tests/test_user_app_strumenti.py`
- `[x]` B.4 Utility personali: promemoria, note, liste, fusi orari,
  conversioni, calcolatrice, QR, colori. `core/app/user_app_strumenti.py`, `cogs/user_app/strumenti.py`, migrazione 0360
- `[x]` B.5 Risposte salvate personali ("comandi custom" dell'utente):
  testi ed embed richiamabili ovunque
  → **Stato 28/10 (r12):** comando `risposta` (salva, usa, elenco, rimuovi) e menu «Salva come risposta pronta»; testo o embed, mai a nome della persona. Test: test_user_app_risposte, test_user_app_repo.
- `[x]` B.6 Profilo globale: livello, clan, medaglie, rank card
  → **Stato 28/10 (r12):** profilo globale (livello, clan, medaglie) solo se la persona sceglie di mostrarlo, con la carta (opzione `carta`). Test: test_user_app_profilo.
- `[x]` B.7 Divertimento e immagini ovunque (stessi comandi di `/fun`)
  → **Stato 28/10 (r12):** gruppo `divertimento` e menu sulle immagini nell'app, stessa logica di `fun` (core/app/user_app_ai.py: solo provider gratuiti). Test: test_user_app_divertimento.
- `[x]` B.8 Musica senza bot nel canale: Attività "radio iYokai"
  (ascolto condiviso dentro un'Attività di Discord), testi, playlist
  personali
  → **Stato 28/10 (r12):** comandi `playlist` (crea, aggiungi, togli, mostra, elenco, elimina) e `radio ora` con link di ricerca del testo (C17, C18: i testi non si copiano, per i diritti). Activity «radio iYokai»: pagina e stato JSON in `core/pannello/web_panel_attivita.py`, SDK MIT in `pannello_web/static/`, riquadro ammesso solo a Discord. Test: test_user_app_playlist, test_web_panel_attivita. **Da attivare:** Activities nel Developer Portal, mappa URL `/` sul dominio del pannello, `RADIO_STREAM_URL` (facoltativo). discord.py 2.7.1 non crea il comando d'ingresso: lo crea il Portal.
- `[x]` B.9 Assistenza: apri un ticket con il supporto iYokai da ovunque
  → **Stato 28/10 (r12):** comando `supporto` apre un thread nel canale staff e inoltra le risposte in DM (core/web/support_service.py, cog supporto e supporto_staff). Test: test_support_service, test_user_app_supporto_cog. **Da attivare:** `SUPPORT_CHANNEL_ID`; senza, l'app rimanda al server di supporto.
- `[x]` B.10 Storico dei propri comandi e impostazioni personali
  (lingua, risposte private o pubbliche)
  → **Stato 28/10 (r12):** comandi `storico` (opt-in, azzerabile) e `impostazioni` personali (lingua, risposta privata, storico). Test: test_user_app_impostazioni, test_user_app_repo.

---

# C. WEB PANEL (iYokai Panel) — fatto in gran parte (NF-20, NF-21, fase F10)

- `[x]` C.1 Pagina di verify avanzato (IP, ISP, geo, fingerprint)
  → **Stato 27/10 (r10):** fatta in r8 (`/verifica/…`, §4.2): impronte HMAC di rete e browser, doppi, avviso allo staff. Alternativa più vicina (D18, D19): ISP e geolocalizzazione non si raccolgono, per privacy; l'IP non si salva mai in chiaro.
- `[x]` C.2 Flusso OAuth2 `identify` (verify)
  → **Stato 27/10 (r10):** fatto: accesso al pannello con `identify` e `state` legato al browser (§24.1); la verifica dei membri usa il link firmato del bot, che lega già la persona.
- `[x]` C.3 Flusso OAuth2 `guilds.join` separato (restore utenti)
  → **Stato 27/10 (r10):** fatto: `core/backup/restore_web_server.py` e `core/backup/restore_oauth_logic.py` (§11.11), flusso e callback separati dal pannello.
- `[x]` C.4 Dashboard owner: premium list, toggle moduli premium
  → **Stato 27/10 (r10):** pagina `/proprietario` (solo `OWNER_ID`, controllato a ogni richiesta): moduli premium con interruttore (punto unico `core/abbonamenti/premium_flags.py`, lo stesso di `/owner premium toggle`), server con stato premium (i 50 più grandi), AI in manutenzione. Le pagine di configurazione dei server sono in §24.
- `[x]` C.5 Privacy policy pubblicata + informativa GDPR (prerequisito
  legale per C.1, non opzionale)
  → **Stato 27/10 (r10):** pagine pubbliche `/privacy` e `/termini` nel pannello; l'elenco dei dati è generato dal registro dei dati e i fornitori AI da quelli configurati. Manca: che l'owner rilegga il testo (bozza) e inserisca l'indirizzo pubblico nel Developer Portal.
  → **Stato 28/10 (r12):** pagine `/privacy` e `/termini` complete (registro dei dati, fornitori AI, elenco intent in `docs/INTENT_PRIVILEGIATI.md`). Da attivare: l'owner rilegge la bozza e inserisce l'indirizzo pubblico nel Developer Portal.

---

# D. iYOKAI DESKTOP — da fare (NF-37, fase F13)

Programma per PC collegato al proprio account iYokai (accesso con
Discord). Offre in modo regolare ciò che programmi come Nighty fanno
automatizzando l'account dell'utente. L'elenco completo, funzione per
funzione, è in `revisione/01-analisi/APP_UTENTE_E_DESKTOP.md`.

- `[✗]` D.0 Modulo selfbot con user token — **scartato**: viola i ToS
  Discord e fa bannare l'utente finale. Ogni funzione di quel tipo è
  sostituita qui sotto dall'alternativa regolare più vicina.
- `[x]` D.1 App locale collegata al client Discord (IPC) e al servizio
  iYokai (accesso OAuth2, canale in tempo reale)
  → **Stato 28/10 (r12):** Programma in `desktop/` (README, solo Python standard); test tests/test_desktop_prog_*. Collegamento locale IPC (`ipc.py`) e servizio con codice personale (comando `desktop` dell'app: collega, scollega; migrazione 0452, solo impronta; `core/app/desktop_api.py`, limiti, corpo 8 KB). Canale in tempo reale = attesa lunga (long polling). Accesso OAuth2 sostituito dal codice creato dentro Discord. **Da attivare:** `--servizio` e `--app-id` (applicazione Discord della rich presence). **30/11 (DK0, D155):** dispositivi con nome e ambiti (`base`, `staff`), accoppiamento con codice breve (`/desktop collega codice:…`, il codice lungo non lascia il PC), `/desktop dispositivi` e `/desktop staff`, `GET/DELETE /api/desktop/dispositivi`, `GET /api/desktop/riepilogo` con ETag, `api: 2`; nel programma il codice sta nel deposito delle credenziali (keyring) e la logica è in `libreria.py`. Test `test_desktop_dispositivi_api`, `test_desktop_prog_dk0`, `test_desktop_prog_e2e`. **30/11 (DK1, D157):** finestra PySide6 (`desktop/iyokai_desktop/gui/`, `python -m iyokai_desktop gui`): Home, Avvisi, Stato, Strumenti, Dispositivi, Impostazioni, collegamento con codice breve, icona nella barra, notifiche native con bottoni, tasti globali (RegisterHotKey), avvio con Windows, istanza unica; testi in 10 lingue (`lingue/*.json`); costruzione Nuitka + Inno Setup (`desktop/costruzione/`), firma spenta. Test `test_desktop_gui_finestra`, `test_desktop_gui_impostazioni`, `test_desktop_gui_cricchetti`. Da provare su Windows (`DSK-DK1`).
- `[x]` D.2 Stato personalizzato (rich presence): attività, immagini,
  testi, bottoni, tempo
  → **Stato 28/10 (r12):** Programma in `desktop/` (README, solo Python standard); test tests/test_desktop_prog_*. `presenza.py`: details, state, immagini, 2 bottoni, timer, limiti di Discord. **Da attivare:** caricare le immagini in Art Assets del Portal.
- `[x]` D.3 Rotazione automatica di più stati
  → **Stato 28/10 (r12):** Programma in `desktop/` (README, solo Python standard); test tests/test_desktop_prog_*. `rotazione` (minimo 20 secondi), toglie lo stato alla fine.
- `[x]` D.4 Profili salvati
  → **Stato 28/10 (r12):** Programma in `desktop/` (README, solo Python standard); test tests/test_desktop_prog_*. `profilo salva|elenco|elimina`, file sul PC, scrittura sicura.
- `[x]` D.5 Notifiche a schermo: menzioni, parole chiave, risposte ai
  ticket, promemoria, giveaway vinti, dirette, avvisi per lo staff
  → **Stato 28/10 (r12):** Programma in `desktop/` (README, solo Python standard); test tests/test_desktop_prog_*. Avvisi per menzioni, risposte, parole chiave (cog `cogs/utility/desktop_menzioni.py`, spenti di base, 90 giorni), promemoria e risposte dell'assistenza (`core/app/desktop_eventi.py`). Notifica con gli strumenti del sistema. Restano da collegare a `avvisa_utente` i produttori di giveaway vinti, dirette e avvisi staff (altre aree).
- `[x]` D.6 Storico delle menzioni con salto al messaggio (nei server
  dove c'è iYokai)
  → **Stato 28/10 (r12):** Programma in `desktop/` (README, solo Python standard); test tests/test_desktop_prog_*. `menzioni [--apri N]`: elenco con salto al messaggio (solo link discord.com/channels).
- `[x]` D.7 Storico dei propri comandi e delle azioni fatte dal bot per
  conto dell'utente
  → **Stato 28/10 (r12):** Programma in `desktop/` (README, solo Python standard); test tests/test_desktop_prog_*. `storico`: i propri comandi (se acceso lo storico) e le azioni eseguite dal bot (`desktop_azioni`).
- `[x]` D.8 Traduzione rapida (appunti e tasto rapido) e risposte
  salvate da incollare
  → **Stato 28/10 (r12):** Programma in `desktop/` (README, solo Python standard); test tests/test_desktop_prog_*. `traduci`, `traduci-appunti` (testo negli appunti, lo incolla la persona), `incolla NOME` per le risposte salvate. Tasto rapido = scorciatoia del sistema sul comando (README); invio automatico a nome della persona non fatto (selfbot).
- `[x]` D.9 Pannello rapido per lo staff: azioni eseguite dal bot nei
  server dove l'utente ha i permessi (blocca canale, timeout, giveaway)
  → **Stato 28/10 (r12):** Programma in `desktop/` (README, solo Python standard); test tests/test_desktop_prog_*. `staff blocca|sblocca|timeout|annuncio|azioni` (`core/app/desktop_staff.py`): agisce il bot con i permessi veri della persona; ogni azione è registrata. Giveaway non presente nel bot: non incluso.
- `[x]` D.10 I miei server: elenco, dove c'è iYokai, dove sono staff
  (scope OAuth2 `guilds` e `guilds.members.read`)
  → **Stato 28/10 (r12):** Programma in `desktop/` (README, solo Python standard); test tests/test_desktop_prog_*. `server`: server dove c'è iYokai e la persona è membro, dove è staff, link al pannello. I server senza iYokai non si vedono (servirebbe lo scope OAuth `guilds`, da attivare).
- `[x]` D.11 Funzioni che richiedono l'approvazione di Discord (scope
  `rpc`): notifiche del client, controllo di microfono e cuffie
  → **Stato 28/10 (r12):** Programma in `desktop/` (README, solo Python standard); test tests/test_desktop_prog_*. `rpc_avanzato.py`: notifiche del client e voce restano spente («da attivare»): serve l'approvazione di Discord per gli scope rpc.
- `[✗]` D.12 Stato testuale con emoji, bio animate, avatar e banner a
  rotazione, temi del client — **impossibile senza user token**.
  Alternativa: D.2, il profilo globale B.6 e i "Game Stats Widget" del
  profilo Discord, se l'app viene ammessa.
- `[x]` D.13 Hub degli streamer (D158, #108, 01/12/2026): dirette di Twitch e Kick, sezione «Con iYokai» con consenso, categorie, ricerca, preferiti, lettore ufficiale con chat, griglia fino a 6, avvisi dei preferiti
- `[x]` D.14 Clip di iYokai Desktop, parte del bot (D159, #108, 06/12/2026): archivio nel canale «archivio clip» del server del bot (solo ID salvati), rotte `/api/desktop/clip…` (carica, elenco, destinazioni, condividi, rimuovi, social), condivisione con inoltro ufficiale, pagina pubblica `/clip/<codice>` con link fresco, bottone «Qualità troppo bassa», connettori social spenti (core/clip_*.py, core/pannello/web_panel_clip.py)
  → **Stato 01/12 (blocco H):** bot e pannello. `core/app/hub_streamer_logic.py` (parser, cache 24 ore, attesa 429, consenso), `hub_streamer_rete.py` (richieste con i token dei watcher, Kick 1 al secondo), `hub_streamer_servizio.py` (un solo punto per Desktop e pannello), `hub_streamer_avvisi.py` (avviso `streamer` al passaggio a live), `web_panel_hub.py` (`/hub`, `/hub/guarda/…`, `/hub/griglia`, CSP propria); rotte `/api/desktop/streamer…` (ambito base); migrazione 0988. Tab Desktop (finestra) non ancora fatta: blocco successivo. Test: tests/test_hub_streamer_*.py, test_desktop_streamer_api.py, test_web_panel_hub.py.
  → **Stato 06/12 (blocco DK2):** programma. Pagina «Streamer» in `desktop/iyokai_desktop/gui/pagine/streamer.py` (schede, categorie, ricerca 1 ogni 2 s, preferiti, griglia fino a 6), lettore `gui/lettore.py` (QtWebView su una pagina https del pannello, ripiego sul browser), rotte in `servizio.py`/`libreria.py` (pagina del pannello verificata, anteprime solo in memoria), avviso `streamer` nel centro avvisi e nelle notifiche (Guarda, Apri su…), testi nelle 10 lingue. Test: `test_desktop_prog_streamer`, `test_desktop_gui_streamer`, cricchetti. Prova su Windows in `DSK-STREAMER`.
- `[x]` D.14 Clip «come Medal» (#108, 06/12/2026): registrazione in memoria del gioco o dello schermo, tasto «salva clip», galleria con editor, compressione sotto 100 MB e condivisione tramite il bot
  → **Stato 06/12 (blocco CL1):** programma. Logica pura `desktop/iyokai_desktop/clip.py` (codificatori, comandi ffmpeg come liste, buffer a segmenti, bitrate, decisione invia/comprimi/oltre il limite), `clip_registratore.py` (ffmpeg esterno, buffer, salvataggio senza fermare), `clip_galleria.py`, `clip_windows.py` (gioco dal processo in primo piano, solo il nome), rotte `servizio.py` (`/api/desktop/clip*`, caricamento a pezzi), `libreria.py`, pagina `gui/pagine/clip.py`, tasto `Ctrl+Alt+C`, testi nelle 10 lingue. Oltre i 100 MB non carica: spiega e propone alternative. Test: `test_desktop_clip_*`, `test_desktop_gui_clip` (con ffmpeg vero per taglio, miniatura, compressione, unione). Prova su Windows in `DSK-CLIP`.
  → **Stato 06/12 (blocco CL3, D162):** buffer su disco fino a 15 minuti (`clip.DURATE`, `BITRATE_QUALITA`, `stima_buffer`, `controlla_spazio`: serve il doppio libero), disco del buffer scelto (`clip_buffer` e `clip_sessioni` dentro), tasti `F10` clip rapida e `F11` momenti salienti (F1-F24 da soli solo per `gui/windows.TASTI_CLIP`, registrati solo a buffer acceso), sessioni congelate con hard link (`clip_sessioni.py`), segnalibri, «auto/editor/segna» (`clip.apri_editor`, `clip_windows.gioco_a_schermo_intero`), editor a miniature (`clip_editor.py`, `gui/pagine/editor_clip.py`: parti, separate/unisci/tutto, taglio al segmento o preciso con `Strumenti.taglia_segmenti` e `unisci_selezioni`), pulizia dopo N giorni e sotto un tetto (`sessioni_da_cancellare`). Test: `test_desktop_clip_buffer_lungo`, `test_desktop_gui_editor_clip` (ffmpeg vero per i tagli) + cricchetti.
- `[x]` D.15 Indice dei comandi e wiki in iYokai Desktop (D160, #108, 06/12/2026): `/api/desktop/comandi` con «puoi usarlo» o i motivi calcolati con i controlli veri (livello, permessi e Integrazioni di Discord, politica del server con il canale, moduli, premium, livelli), alias e prefissi del server, ETag; `/api/desktop/wiki`; pagine «Comandi» e «Wiki» del programma, modulo del testo, Copia, «Incolla in Discord» (spento di base: solo Ctrl+V, mai Invio), preferiti e recenti, copia della wiki sul PC (core/app/desktop_comandi.py, desktop/iyokai_desktop/gui/pagine/comandi.py, wiki.py, gui/incolla.py)
- `[x]` D.16 Aggiornamenti firmati, licenza e integrità di iYokai Desktop (D163, #108, 06/12/2026): rilasci ospitati dal pannello (`GET /api/desktop/versione`, `GET /scarica/<percorso>` con Range/ETag/limite), manifesto firmato Ed25519 con versione minima e build, `scripts/firma_rilascio.py` e `scripts/ospita_ffmpeg.py`, aggiornamento automatico nel programma (`aggiornamenti.py`, barra di avanzamento, ripresa, SHA, Authenticode), controllo dei file installati (`integrita.py`), intestazioni `X-Iyokai-Versione`/`X-Iyokai-Build` con 426 e 403, licenza `desktop_licenze` (limite 2 dispositivi per piattaforma, Windows e Android: D179, #181; revoca, blacklist), comando `/owner desktop licenza` e sezione del pannello `/proprietario` (core/base/rilasci.py, core/pannello/web_panel_rilasci.py, core/app/desktop_licenze.py, cogs/utility/desktop_licenze.py, desktop/iyokai_desktop/aggiornamenti.py, integrita.py, gui/aggiornamento.py)
- `[x]` D.19 iYokai AC, firma del rapporto (AC3, #179, D164, 13/12/2026): nonce monouso a tempo (`GET /api/ac/nonce`), firma ECDSA sul testo grezzo, chiave del PC al primo uso, rapporto non firmato fuori dal punteggio con segnale `rapporto_non_firmato` (core/anticheat/ac_firma_logic.py, core/anticheat/iyokai_ac_servizio.py, core/anticheat/iyokai_ac_api.py, core/repositories/tornei_repo.py, migrazione 1049; campi AC4 nel rapporto: BIOS, TPM e log TCG, SR-IOV/AER/ROM/VPD, sonde casuali, tempo secondario, overlay del cliente, `cattura` delle finestre, in core/anticheat/ac_rapporto_logic.py e pesi in core/anticheat/ac_rischio_logic.py); varianti per torneo da `/admin-torneo variante aggiungi|elenco|togli` e dal pannello (`core/pannello/web_panel_tornei.py`, stesse funzioni di `iyokai_ac_servizio`); canale dello staff del torneo con `/admin-torneo staff` (migrazione 1020, `imposta_canale_staff`, `avvisa_staff_torneo`: avviso AC anche lì, embed troncato, nessuna menzione); Desktop: pagina Tornei con pannello iYokai AC, `Tornei.accendi_anticheat|ac_avvia|ac_riavvio|ac_rapporto_ora`, `Servizio.ac_nonce|ac_rapporto` (desktop/iyokai_desktop/tornei.py, ac_avvio.py, servizio.py, gui/pagine/tornei.py)
- `[x]` D.19 iYokai AC, pezzi del PC e ban dell'hardware (D231, D232, #179, 23/12/2026): RAM, processore, monitor e contaore NVMe nel rapporto (ac_driver/servizio/pezzi.c, pezzi_analisi.c), confronto con lo storico della persona e con gli esclusi (core/anticheat/ac_hwid_logic.py, core/repositories/ac_hwid_repo.py), ban da tutti i tornei con l'AC che segue la persona su ogni PC nuovo e gli account sullo stesso PC (core/anticheat/ac_ban.py, ac_ban_logic.py, core/repositories/ac_ban_repo.py, migrazione 1305), controllo prima dei match `POST /api/ac/pc`, comando `/owner system ban-ac` con il secondo codice; whitelist per server o ovunque e persone di fiducia con `/admin-torneo whitelist-ac` (D233, migrazione 1306)
- `[x]` D.17 iYokai AC, parte del bot (D164, #108, 06/12/2026): tornei con codice generato dagli admin, iscrizione, match, consenso per modulo e per sessione con scadenza e versione dei documenti, verdetto accettato solo con match in corso e consenso valido, coda di segnalazioni ai partner del torneo (solo `.env`, consenso ricontrollato all'invio, dati minimi, firma HMAC), diritto di vedere e cancellare, rotte `/api/ac/` (core/anticheat/iyokai_ac_logic.py, core/anticheat/iyokai_ac_servizio.py, core/anticheat/iyokai_ac_api.py, cogs/tornei/tornei.py, core/repositories/tornei_repo.py, migrazione 0995), punteggi e classifiche (core/tornei/tornei_punteggi_servizio.py, migrazione 0996), registrazioni con impronte SHA-256 e richiesta del moderatore o del regolamento (core/anticheat/ac_registrazioni_servizio.py, migrazione 0997; contratto in revisione/02-piano/CONTRATTO_API_AC.md); tornei completi (D167, #108, 06/12/2026): spazio S3 del server con URL firmati SigV4 e controllo diretto dell'oggetto, ripiego con quota, visione dei moderatori, pulizia a fine revisione, dettagli del match, classifica con nomi, ETag e diretta (core/web/s3_firma.py, core/anticheat/ac_spazio.py, core/anticheat/ac_spazio_servizio.py, core/anticheat/ac_dettagli_servizio.py, core/pannello/web_panel_tornei.py, migrazione 0998) e adattamento del client (desktop/iyokai_desktop/servizio.py, tornei.py)
- `[~]` D.19 iYokai AC, lato server (AC2, D189-D194, #179): rapporto ABI 1 e 2 controllato campo per campo con tetti e campi sconosciuti scartati, sezioni dell'ABI 2 mancanti segnalate, salvato accanto al verdetto, rotta `POST /api/ac/rapporto` fino a 1 MB (core/anticheat/ac_rapporto_logic.py, core/anticheat/iyokai_ac_servizio.py, core/anticheat/iyokai_ac_api.py, migrazione 1045); punteggio di rischio con segnali pesati, soglie in un punto solo e profili per scheda madre e BIOS che si riempiono con i rapporti puliti (core/anticheat/ac_rischio_logic.py, migrazione 1046); avvisi nello storico del giocatore (solo quando il livello sale) e avviso all'owner se «alto» con conferma di `/owner ban-rete`, mai ban automatici (core/anticheat/iyokai_ac_api.py `_avvisa_rischio`); varianti per torneo (D172): impronte SHA-256 dei file con finestra di validità, un rapporto di variante sconosciuta o scaduta si rifiuta con 409 senza salvare, tetto di 12 per torneo (core/anticheat/ac_varianti_logic.py, `aggiungi_variante` in core/anticheat/iyokai_ac_servizio.py, migrazione 1047; manca il comando/lo strumento che le registra e l'impronta nel rapporto del servizio); Desktop: client della pipe `iyokai-ac` con AVVIO, RIAVVIO («Riavvia ora» o tra 5 minuti, rimandabile una volta), SONDE, GIOCO e RAPPORTO, invio del rapporto firmato a `POST /api/ac/rapporto`, solo su Windows (desktop/iyokai_desktop/ac_avvio.py, `Servizio.ac_rapporto`); manca il collegamento alla pagina Tornei e al modulo anticheat
- `[~]` D.18 Driver kernel di iYokai AC (D165, #108, 06/12/2026): anti-cheat dichiarato e a consenso, driver KMDF in sola lettura (PCI e spazio di configurazione, protezioni del sistema, impronte di SMBIOS e ACPI, moduli del kernel, protezione del solo processo del servizio), 13 IOCTL `METHOD_BUFFERED` solo per SYSTEM (AC1: `GET_BOOTINFO`, `GET_EVENTS`, `PCI_EXT`, `PCI_PROBE`, `GET_SMM`, `SMM_SAMPLE`), servizio in C a avvio su richiesta con pipe ristretta (solo durante un torneo con l'AC il driver è ad avvio con Windows, comandi `AVVIO` e `RIAVVIO`, D188), registro dall'avvio di processi, immagini e moduli (AC1 voce 2, `GET_EVENTS`, D188), coerenza PCI Express con i 4 KB di ogni funzione, collegamento visto dalla porta, catena delle capacità, ATS, funzione presente in Windows e sonde su dispositivi senza driver (AC1 voce 3, `PCI_EXT`, `PCI_PROBE`, comando `SONDE`, D189-D190), tracce della SMM e del firmware: conteggio delle SMI, tempo rubato con il TSC, registri di protezione, WSMT, Win32_DeviceGuard, privilegio UEFI e variabili UEFI (AC1 voce 4, `GET_SMM`, `SMM_SAMPLE`, D187), overlay nascosti: inventario delle finestre sopra il gioco con affinità di visualizzazione e processi con handle sugli oggetti degli overlay noti, elenco in un file di dati (AC1 voce 5, comando `GIOCO`, D188), elenco firmato, rapporto firmato con nonce del server; workflow `ac-driver-windows` senza firma (ac_driver/, docs in ac_driver/docs/). AC immacolato (#179, D197, D187, 13/12/2026): chiave del torneo nata nel servizio (`SESSIONE`, `POST /api/ac/sessione`), build per torneo e giocatore con riserva di driver attestati (`GET /api/ac/pacchetto`, `strumenti/costruisci.py`, `riserva_driver.py`, `scripts/ac_costruttore.py`), manomissione separata dalla copia trovata (`core/anticheat/ac_controllo.py`), pulizia totale (`PULIZIA`, `POST /api/ac/pulizia`), riavvio forzato a T-5, inventario delle finestre nel Desktop (niente aiutante), avviso in chiaro contro il reverse in 10 lingue, servizio ricambiato ogni 4 ore e domande a sorpresa (`/api/ac/domanda`, `DOMANDA`). Manca: firma (owner), verifica di sicurezza ed esterna, modulo AC del Desktop e rotta del bot
  → **Anti-manomissione del servizio (#179, D164, D190, D210, D213):** `servizio/autocontrollo.c` e `autocontrollo_analisi.c`. All'avvio e prima di ogni comando il servizio guarda se stesso: debugger user-mode agganciato (`IsDebuggerPresent`, `CheckRemoteDebuggerPresent`, `ProcessDebugPort`, `ProcessDebugObjectHandle`, `ProcessDebugFlags`) e, prima dei comandi con i segreti (`SESSIONE`, `ATTIVA`, `DOMANDA`, `RAPPORTO`), il proprio codice in memoria contro quello del file (rilocazioni del caricatore escluse). Alla prima manomissione: avviso con i segnali `servizio_manomesso`, `debugger_utente_agganciato`, `integrita_servizio_fallita` firmato una volta con la chiave di sessione (stesso formato `FIRMA`/`CHIAVE`/`FORNITORE` del rapporto), poi chiave di firma, AIK e sfida azzerate, nessuna nuova chiave né firma della build (`IyacManomesso()`), servizio fermo con codice `IYAC_ERR_MANOMESSO`. Solo rileva, azzera, segnala, ferma: niente file toccati, ban o arresti; il debugger del kernel resta il segnale `debugger_kernel_attivo`. Test: `ac_driver/tests/test_ac_anti_manomissione*.py`. Prova su Windows in `VERIFICA_LIVE.md` (`AC-MANOMISSIONE`). CI Windows da fare.
- `[x]` D.19 Modulo Tornei di iYokai Desktop (D166, #108, 06/12/2026) sulle rotte `/api/ac/` (D164): moduli spenti di base con consenso della persona e del servizio (per torneo e modulo) e scadenza a ogni accensione, indicatori sempre visibili, codice del torneo o elenco dei tornei con i documenti del torneo, match attivo e classifica, registrazione integrale sul PC del giocatore (pezzi a 720p30, impronta SHA-256 di ogni pezzo al servizio, caricamento solo con una richiesta del servizio e indirizzi firmati, 30 giorni di conservazione), punteggio dal gioco (CS2 su 127.0.0.1) o dal capitano con l'indirizzo della schermata su Discord, anticheat spento («in arrivo»), sincronia audio/video di clip e registrazioni (desktop/iyokai_desktop/moduli.py, tornei.py, tornei_registrazione.py, tornei_punteggio.py, gui/pagine/tornei.py)
- `[~]` D.20 Flusso del torneo con l'AC (TR1, #179, D197, 13/12/2026): inizio e fine previsti da `/admin-torneo crea|impostazioni` e dal pannello Tornei (stessa funzione, anticipo minimo 15 minuti, la chiusura vera resta `/admin-torneo chiudi`; migrazione 1071); consenso entro T-10 con giro del bot che esclude chi non ha accettato o ha rifiutato, insieme alla squadra, motivo fisso «rifiuto dell'anticheat richiesto dal torneo», DM e avviso nel canale dello staff, non è un ban (migrazione 1072, core/tornei/tornei_flusso_logic.py, core/tornei/tornei_flusso_servizio.py); tentata manomissione: esclusione di giocatore e squadra con motivo «tentata manomissione dell'anticheat», copia dei file trovata: solo avviso allo staff (dal gancio `al_manomissione` di AC5, che chiama `escludi_per_manomissione` e `notifica_esclusioni`); `/api/ac/tornei` con `ac_richiesto`, orari, `riavvio_alle`, `consenso_entro`, esclusi e `ora_server`; Desktop: riavvio forzato a T-5 con un rinvio, popup di fine torneo, `PULIZIA` e riavvio, `iYokai.exe` (nome nuovo, il programma di installazione toglie il vecchio e aggiorna l'avvio con Windows), modalità torneo con rilancio da amministratore, pacchetto AC da `GET /api/ac/pacchetto` con manifesto firmato, inventario delle finestre di `ac_overlay` mandato ogni 60 secondi con `ClientAc.giro_overlay` (desktop/iyokai_desktop/tornei_flusso.py, tornei_elevazione.py, tornei_pacchetto.py). registrazione cifrata dell'intera sessione: sessione per torneo e giocatore con chiave AES-256 generata dal servizio e tenuta avvolta (il PC la riceve a ogni ripresa, mai su disco), pezzi cifrati in catena (ogni anello dipende dal precedente) con firma HMAC della sessione, ordine e tetto controllati, caricamento sul nostro server con indirizzi a tempo e riprese, chiusura a fine torneo, visione dei moderatori con controllo della catena e chiave, cancellazione di pezzi e chiave alla fine della finestra di revisione (migrazione 1073, core/tornei/tornei_sessione_logic.py, core/tornei/tornei_sessione_servizio.py, core/tornei/tornei_sessione_api.py, core/repositories/tornei_sessioni_repo.py, rotte `/api/ac/sessione-reg/...`; Desktop: desktop/iyokai_desktop/tornei_sessione.py, collegato in tornei.py). Manca: prova su un PC Windows
- `[~]` D.20 App Android di iYokai (D193, D180, D179, #183, 12/12/2026): app nativa Kotlin e Jetpack Compose in `android/` (minSdk 26), collegamento con codice breve da 5 minuti e `piattaforma = android` (al massimo 2 telefoni, token creato sul telefono e cifrato con l'Android Keystore), hub degli streamer, clip dal telefono, avvisi con notifiche, tornei (iscrizione, consenso del solo modulo `tornei`, classifica, match), profilo e dispositivi; il servizio rifiuta ai token Android le funzioni solo Windows con 403 `solo_windows` (`core/app/desktop_logic.py` `android_ammesso`, `core/app/desktop_api.py`); APK firmato con chiave fuori dal repository (`android/README.md`). Resta da provare su un telefono vero e da pubblicare l'APK dal sito
- `[~]` D.21 App web di iYokai (D230, 23/12/2026): pagina `/app` del pannello da aggiungere alla schermata Home di iPhone, Android e PC (`core/pannello/web_panel_app.py`, manifesto, icone, barra in basso); avvisi personali con le notifiche Web Push cifrate (`core/app/web_push.py`, `core/app/web_push_logic.py`, migrazione 1304), clip, tornei (codice, consenso del solo modulo `tornei`, classifica); le dirette sono in `/hub`. Resta da provare su un iPhone vero
- `[~]` D.22 Copie dei dati (D234, 23/12/2026): intera ogni notte sul server dell'owner, 30 giorni, con prova di ripristino la domenica (`core/base/copie_db*.py`, `scripts/copia_db.py`); una per server nel canale `database-server` creato dal setup, mai cancellata, con ripristino per il fondatore (`core/backup/copia_server*.py`). Manca la prova sul server vero (`COPIE-DB`).

---

# E. APPLICAZIONI DEL PROGETTO

Bot che girano nello stesso processo: principale, Mod, Creator, 5
musicali, più NSFW quando verrà fatto.

- `[x]` iYokai (principale) — comandi e interfaccia
- `[x]` iYokai Mod (log e moderazione) — D15. Facoltativo (`YOKAI_MOD_TOKEN`), nessun comando e
  nessun listener: gli eventi li ascolta il principale, `core/base/bot_roles.py` sceglie per server chi
  scrive i log (router, mod-log, AutoMod, allarmi) ed esegue AutoMod, escalation, anti-raid,
  anti-nuke, spam-trap e fine dei tempban. Mod assente, scollegato, senza permesso, sotto il
  bersaglio o in rate limit lungo (oltre 30 s) → fa il principale, una volta sola. Invito in
  `/utility info` e `/admin-bot setup attiva`. Log via webhook (D33): `/admin-log webhook attivo` (e `a_nome_utente`, D74: nome e avatar dell'utente nei log dei messaggi, base spento, `log_webhook_utente`), `core/log/log_webhook.py`,
  migrazione 0361, `tests/test_log_webhook.py`.
- `[~]` iYokai Creator (backup) — resta; non crea più server, porta e
  tiene aggiornato il server di backup (D8, §11)
- `[~]` iYokai Music #1-5 — vedi §9
  → **Stato 04/10:** il codice c'è; l'audio dei worker va corretto (LIM-40, D10).
- `[~]` iYokai NSFW — vedi §16.10 (fatto r9, da provare live)
- `[x]` iYokai App (installabile dall'utente) — vedi B (prima parte r9)
  → **Stato 28/10 (r12):** B.2, B.5-B.10 fatte e provate con test; restano le attivazioni nel Portal (vedi VERIFICA_LIVE).
- `[x]` iYokai Desktop — vedi D
  → **Stato 28/10 (r12):** programma in `desktop/` con README e prove; server in `core/app/desktop_api.py`. Da attivare: indirizzo del servizio, ID applicazione, immagini della rich presence, approvazione Discord per gli scope rpc.
- `[~]` iYokai Panel (sito) — vedi C e §24
  → **Stato 28/10 (r12):** pannello completo per accesso, moduli, ruoli, premium, marchio, aspetto, AI, inviti, privacy, editor e wiki; restano le voci aperte di 24.2.

---

# Note storiche (fino al 28/09/2026)

**Il conteggio aggiornato è nel riquadro "Legenda e stato" in cima al
file.** Il testo qui sotto è la cronaca delle sessioni precedenti,
tenuta come storico. I numeri e i "COMPLETO al 100%" che contiene **non
valgono più**: la revisione del 28/09 (`revisione/01-analisi/REVIEW.md`
§12) ha mostrato che molte voci segnate fatte non lo erano.

Su 273 voci totali: **167 fatte, 1 parziale, 105 mancanti** — circa
il 61% dello schema (contando i parziali a metà peso). **§15 Levels/
Gilde è ora COMPLETO al 100%** (34/34): chiusa l'ultima voce parziale
rimasta in tutto §15, la variante MENSILE di 15.10 Classifica Gilde,
più l'annuncio automatico della top 3 in "bacheca clan" richiesto
esplicitamente dall'utente. **§10 Alerts
& Social: la parte "webhook" di §10.8 è ora fatta** (endpoint
proprio in ricezione, `/alerts webhook-create`, token segreto
mostrato una sola volta) — §10 resta parziale solo per §10.4
(YouTube live, rimandato per limiti di API, non un debito di questa
sessione). **§11 Backup
System è ora COMPLETO al 100%** (13/13): orchestrazione
automatizzabile, mirror in tempo reale, auto-propagazione e restore
utenti via OAuth2 con la progettazione di sicurezza concordata
esplicitamente con l'utente (cifratura AES-256-GCM, tre modalità di
consenso, retention differenziata per uscita/kick/ban). §15
Levels: il Sistema Gilde/Clan (§15.14) ha ora il motore economico,
tutti i comandi Discord previsti (`/clan crea|info|membri|classifica|
sciogli|tesoreria dona|tesoreria trasferisci|invita|espelli|
promuovi|compra-canale|boost individuale|boost gilda`), il worker di
eliminazione automatica, i ruoli Discord condivisi Capo Clan/Admin
Clan, l'acquisto di canali extra con doppio requisito (coin + ore
vocali accumulate dalla gilda), i boost XP/coin ×2 per 24h
(individuale e di gilda, si moltiplicano tra loro), e ORA anche il
trasferimento tesoreria→tesoreria tra due gilde dello STESSO owner
ANCHE cross-server (`/clan tesoreria trasferisci`) — un debito di
documentazione trovato durante un controllo dell'utente e chiuso in
questa sessione: `transfer_between_treasuries` esisteva già dal
secondo pezzo del repository (l'ID globale dei clan, non per server,
era stato scelto proprio per questo) ma non era mai stato collegato
a nessun comando Discord né tracciato in questo schema. ORA anche il
lato TESTUALE del guadagno ×2 è fatto (`GuildClanRepository.
apply_text_tick`, agganciato a `on_message`) — e nello stesso
controllo si è corretta una discrepanza reale trovata nel lato
vocale: la prima calibrazione usava 30 XP/2 coin al tick (un target
mensile assoluto), non il ×2 letterale dichiarato qui; ora è 10 XP/4
coin, ×2 esatto del vocale normale. **§15.14 è ORA COMPLETO**: la
voce che sembrava ancora aperta (un comando di PRELIEVO dalla
tesoreria verso un membro) era un fraintendimento di una sessione
precedente, chiarito esplicitamente dall'utente in questa sessione —
la tesoreria di clan resta a SENSO UNICO per design (membro -> gilda
sempre, gilda -> membro MAI), e il bisogno reale di "premio evento"
è già servito da un percorso diverso e corretto: la cassa DI SERVER
(§15.15), non la tesoreria di un singolo clan. Il decadimento
mensile 10% sulla tesoreria (l'altra voce `[~]` di §15.14) è ORA
COMPLETO: bug di race condition trovato e corretto — il delta
depositato nella cassa di server era calcolato sul saldo "stale"
letto da `list_officialized_clans()` (non sotto lock) invece che
sulla coppia `(saldo_prima, saldo_dopo)` letta sotto lo stesso `FOR
UPDATE` di `apply_monthly_decay`, stesso pattern già corretto di
`LevelingRepository.apply_weekly_decay`. Unica voce genuinamente
ancora aperta in tutto §15: la variante MENSILE di 15.10 Classifica
Gilde (oggi solo il totale cumulativo). §15.15
(non nello schema
originale, emersa in conversazione) è ORA COMPLETO: decadimento
settimanale personale, cassa di server alimentata da entrambi i
decadimenti, sblocco premium a doppio cancello (tempo dal join +
costo dalla cassa) — comandi `/cassa saldo` e `/cassa
sblocca-premium` — e ORA anche i due comandi di spesa dedicati ai
premi evento: `/assegna-lobby <importo>` (premio partecipazione, a
tutti i presenti in vocale nell'istante dell'esecuzione) e
`/assegna-winner <membro> <importo>` (premio vincitore, a un membro
scelto), entrambi a spesa dalla cassa di server.

Correzione del 21/09: il marcatore parziale (`` `[~]` ``) era definito nella
legenda ma non era mai stato usato — §9.4/9.5 e §10.8 erano marcati
come completamente fatti quando in realtà erano solo iniziati.
Audit a campione sul resto del documento (§5, §6, §12, §13, §15) non
ha trovato altri casi: i comandi/funzionalità elencati nelle voci
controllate esistono davvero nel codice.

**§12 Temporary Voice Channels è ORA COMPLETO al 100%** (8/8):
notifica personale alla creazione del canale (automatica E manuale,
prima solo quest'ultima rispondeva), selezione piattaforma PC/
Console/Mobile puramente informativa (`/voicetemp-platform-setup`),
cap configurabile per categoria (`/voicetemp-cap`, sempre troncato al
limite hard di Discord di 50).

**§13 Ticket System è ORA COMPLETO al 100%** (13/13): select menu
categorie (`/ticket-category`), force close riservato allo staff
(`/ticket forceclose`), transcript automatico alla chiusura inviato
nel canale log + in DM all'utente (`/ticket close`/`forceclose`, via
`channel.history()` PRIMA di cancellare il canale — **non richiede
il Message Content Intent**, verificato: quell'intent riguarda solo
gli eventi gateway in tempo reale, non la history REST governata dal
normale permesso Read Message History, stessa assunzione già
verificata per lo Spam Trap), statistiche (`/ticket-stats`, tempo
medio di prima risposta per operatore o per server), ruoli di
supporto multipli (`/ticket-support-role`, combinati col ruolo
legacy singolo per retrocompatibilità).

**§14 Utility: chiusi 14.11 Reactionsnipe e 14.12 Ghost ping
detection**, entrambi VERIFICATI punto per punto contro il Message
Content Intent invece di essere liquidati in blocco come "famiglia
snipe bloccata" (l'errore già fatto e corretto su §8.13/§8.8, vedi
Fase 70b): nessuno dei due ha bisogno del contenuto del messaggio
(`on_raw_reaction_remove` non lo richiede affatto; `Message.mentions`
arriva da un campo gateway separato dal contenuto, non azzerato
dall'intent). 14.9 Snipe, 14.10 Editsnipe e 14.7 Autoresponder restano
`[ ]` — genuinamente bloccati, stesso motivo di §8.16: servono il
contenuto del messaggio nel momento stesso dell'evento gateway
(`on_message`/`on_message_delete`/`on_message_edit`), che è
esattamente il campo azzerato senza il Message Content Intent, e a
differenza del transcript ticket non c'è modo di recuperarlo dopo
via REST (per Snipe/Editsnipe il messaggio non esiste più; per
l'Autoresponder la decisione va presa SUBITO, non in un secondo
momento).

**§2 Setup & Dashboard: chiusi 2.1 Reset configurazione, 2.2 Wizard
guidato, 2.5 Esporta configurazione, 2.6 Importa configurazione**
(`/config reset`, `/setup-wizard`, `/config export`, `/config
import`). Reset e import sovrascrivono la configurazione IN BLOCCO
(mai un merge) con una singola voce di storico ciascuno, annullabile
con `/config rollback` come qualunque altra voce. Il wizard
(`/setup-wizard`) è un'esperienza deliberatamente diversa da
`/setup`: un modulo curato alla volta (Moderazione, AutoMod, Logging,
Greetings, Vocali temporanei, Ticket) con Attiva/Disattiva + Avanti/
Indietro, invece del select menu con tutti i moduli insieme.
**2.3 Lingua per server è marcata `[~]`, non `[x]`**: il comando
(`/config language show|set`) e la colonna `language` sono ora
davvero collegati, con un piccolo registro di traduzioni
(`core/base/i18n.py`) per un insieme limitato di stringhe generiche
condivise — ma NON è un sistema i18n applicato a tutto il bot, che
resta in italiano nella stragrande maggioranza dei suoi messaggi;
tradurre l'intero bot è un lavoro enormemente più grande di questa
singola voce e non è stato tentato. 2.4 Prefisso personalizzato resta
`[✗]` scartato (slash-command-only, decisione già presa in una
sessione precedente).

**§3 Premium System è ORA COMPLETO al 100%** (11/11): mancavano solo
due comandi di sola LETTURA, mai scritti prima perché add/remove/
toggle bastavano per il lavoro quotidiano ma non davano una vista
d'insieme. `/owner whitelist-list` elenca i server whitelistati
(id, chi li ha aggiunti, quando, motivo) — nessuna sorpresa nella
query, solo un `ORDER BY added_at`. `/owner premium-status-all`
itera su TUTTI i server in cui il bot è presente e mostra, per
ciascuno, OGNI meccanismo di sblocco davvero attivo (whitelist/
nitro boost sul server principale/premium via cassa/abbonamenti per
modulo) invece di un singolo True/False — nuova funzione pubblica
`core.premium.get_guild_premium_breakdown()`, che riusa la stessa
logica già verificata di `guild_has_premium_access` (stessi
repository, stesse condizioni) ma restituisce il dettaglio completo
invece di fermarsi al primo sblocco trovato. Formattazione delle
righe estratta in `core/abbonamenti/premium_status_logic.py`, logica pura
testabile senza database né bot vero — stesso principio già seguito
per ticket/snipe.

**§10 Alerts & Social è ORA COMPLETO al 100%** per tutto ciò che non
è stato esplicitamente scartato: 10.4 YouTube live era l'ultima voce
rimandata (vedi la nota più sopra in questo stesso documento,
risalente a una sessione precedente — "§10 resta parziale solo per
§10.4"), ora chiusa con lo stesso principio già usato per Twitch
(§10.1/§10.2): un metodo di sblocco opzionale via variabile
d'ambiente (`YOUTUBE_API_KEY`), watcher (`core/alert/youtube_watcher.py`)
inattivo finché non è configurata, nessun impatto sull'avvio del bot
per chi non la usa. `core/alert/youtube_api_logic.py` interpreta la
risposta di `videos.list` (logica pura, testata senza rete);
`core/repositories/youtube_subscription_repo.py` persiste le
sottoscrizioni (stesso schema di twitch_subscription_repo.py);
`/alerts add-youtube-live` le crea (prefisso `YT-`, integrato in
`/alerts list`/`/alerts remove` esistenti). 10.5 TikTok, 10.6
Instagram e 10.13 X/Twitter restano `[✗]` scartati, decisioni già
prese e confermate dall'utente in sessioni precedenti — non
rivisitate qui.

**§16 Fun & Immagini: chiusi 16.1 Mini-giochi e 16.8 Altri comandi
di intrattenimento classici** (2/0/13 → 4/0/11), primo dei tre lotti
in cui è stato diviso questo settore (16.2/16.3 Pillow-based e
16.4/16.9 basati su API esterne seguiranno in commit separati — la
sezione è troppo ampia per un solo giro, ma resta un unico punto
della direttiva "fai tutto a parte bcde"). Entrambe le voci sono
testuali/casuali, senza bisogno di rete o chiavi API: `/coinflip`,
`/dice`, `/rps`, `/8ball` (`cogs/fun/minigames.py`, `core/minigames_
logic.py`) e `/joke`, `/quote`, `/fact` (`cogs/fun/classic_
entertainment.py`, `core/giochi/classic_entertainment_logic.py`, liste
curate a mano). Entrambi i cog condividono il modulo "fun" già
registrato da `cogs/fun/ship_rate.py` (Ship/Rate, §16.5/§16.7) —
stesso raggruppamento logico per l'utente finale, non un modulo
separato per ogni singolo comando.

**§16 Fun & Immagini, secondo lotto: chiusi 16.2 Image manipulation
e 16.3 Comandi meme** (4/0/11 → 6/0/9), tutto basato su Pillow, senza
alcuna dipendenza esterna o chiave API (a differenza del terzo lotto
previsto, 16.4/16.9, che avrà bisogno di un servizio esterno per le
immagini di animali/ricerca SFW). Cinque nuovi sotto-comandi —
`/immagini grayscale`, `/immagini invert`, `/immagini blur [raggio]`, `/immagini pixelate
[dimensione-blocco]`, `/immagini meme [top-text] [bottom-text]` — tutti
aggiunti come sotto-comandi del gruppo `/fun` già esistente in
`cogs/fun/entertainment.py` (nessun nuovo slot top-level: il conteggio
resta a 97/100, verificato dalla guardia di regressione in
`tests/test_cog_manager_load_all.py`). Logica pura in due nuovi
moduli, entrambi con lo stesso pattern già seguito da
`core/immagini/image_thumbnail.py` (`Image.open(io.BytesIO(...))` in un
try/except che restituisce `None`, mai un'eccezione, se l'input non è
un'immagine apribile): `core/immagini/image_manipulation.py` (grayscale,
invert, blur con raggio limitato 1-50, pixelate con dimensione
blocco limitata 2-100) e `core/giochi/meme_logic.py` (testo bianco con
contorno nero in stile Impact, `ImageFont.load_default(size=...)` di
Pillow — nessun file `.ttf` incorporato nel repository, stesso
principio di `core/utilita/server_stats_image.py`). Tutti i cinque comandi
condividono la stessa priorità di sorgente immagine, pensata per non
richiedere sempre un allegato esplicito: allegato > utente menzionato
> avatar dell'autore del comando (helper `_resolve_image_bytes` nel
cog), con validazione di tipo MIME e dimensione massima (15 MB)
sull'allegato prima di elaborarlo. Il calcolo Pillow (CPU-bound) gira
sempre in `asyncio.to_thread(...)` nel cog, mai nel modulo `core/`
puro, per non bloccare il loop asyncio del bot. `/immagini meme` richiede
almeno uno tra top-text e bottom-text, altrimenti risponde con un
messaggio d'errore effimero invece di generare un meme vuoto.
Terzo e ultimo lotto di questo settore (16.4 Comandi animal + 16.9
Ricerca immagini SFW, basati su API esterne) e §16.10 NSFW/Rule34
restano da fare in commit separati.

**§16 Fun & Immagini, terzo e ultimo lotto: chiusi 16.4 Comandi
animal e 16.9 Ricerca immagini SFW** (6/0/9 → 8/0/7). Due nuovi
sotto-comandi del gruppo `/fun` esistente — nessun nuovo slot
top-level, il totale resta a 97/100. `/immagini animal <specie>`
(cane/gatto/volpe) usa tre API pubbliche GRATUITE senza chiave
(dog.ceo, thecatapi.com, randomfox.ca — `core/giochi/animal_fetcher.py`,
`core/giochi/animal_api_logic.py`), a differenza di `/immagini search-image
<query>` (§16.9) che usa Pixabay e QUINDI richiede una chiave
gratuita (`PIXABAY_API_KEY` in `core/base/config.py`, stesso principio di
sblocco opzionale già usato per Twitch/YouTube) — con una differenza
importante rispetto a quelle due integrazioni: senza `PIXABAY_
API_KEY` il comando NON PUÒ funzionare affatto (non è un extra
opzionale come "sapere quando un canale va live"), quindi risponde
con un messaggio che spiega come attivare la chiave gratuita invece
di restare silenziosamente inutilizzabile. `safesearch=true` è
impostato SEMPRE nella richiesta a Pixabay — è Pixabay stesso, lato
server, a garantire risultati SFW, non questo codice a dover
rifiltrare (`core/immagini/image_search_fetcher.py`, `core/image_search_
logic.py`).

Entrambi i fetcher (`core/giochi/animal_fetcher.py`, `core/image_search_
fetcher.py`) seguono lo stesso schema di gestione errori già usato
da `core/alert/twitch_watcher.py`/`core/alert/youtube_watcher.py`: sessione
aiohttp riusata, timeout esplicito, log + `None` (mai un'eccezione)
se la richiesta fallisce (rete, timeout, status non-200) o la
risposta non ha la forma aspettata. Testati con un server aiohttp
VERO in locale (`aiohttp.test_utils.TestServer`) che imita la forma
delle risposte reali — non un mock della sessione HTTP — stesso
principio già seguito da `tests/test_twitch_watcher.py`/`tests/
test_youtube_watcher.py`.

**Tutto il settore §16 Fun & Immagini SFW è ORA COMPLETO** per tutto
ciò che non è stato esplicitamente scartato o rimandato a
un'applicazione separata: 16.1/16.2/16.3/16.4/16.5/16.7/16.8/16.9
fatti; 16.6 scartato deliberatamente (attributo protetto); 16.10
NSFW/Rule34 resta l'ultima voce, rimandata all'applicazione separata
iYokai NSFW (Task #24, non ancora iniziato).

SPEC.md: §16 6/0/9 → **8/0/7**. Ricalcolo meccanico di TUTTA la
tabella dei totali: **238/3/35**.



## Appendice — Giro r1doc: voci del catalogo citate solo nei documenti (23/11/2026, D119)

Controllo delle 89 voci in `revisione/01-analisi/catalogo/CONTROLLO_AREE_CHIUSE.md` (sezione «Voci solo nei documenti»). Fatte in questo giro: LIV-013 (XP da messaggi e da vocale, 0850), LIV-046 (ruolo premio con livello vocale, 0852), LIV-053 (sfondi pronti), LIV-061 (top 10 settimanale, 0851), LIV-090 (filtro sulla presentazione), LIV-091 (XP globali), CFG-011 (risposte private fuori dal canale dei bot), VOC-017 (azioni del vocale per ruolo), MUS-043 (`/music queue file:`), FUN-030 (`caso immagine:`), AI-022 (Traduci unisce i messaggi di fila). Già fatte ma senza il codice nei test, ora segnate: LIV-020, 026, 035, 036, 037, 065, 066, 067; AI-012, 016, 023, 025; CFG-015, 016, 017; FUN-020, 033, 063, 136, 139; MOD-001, 028, 029, 042; RUO-035; SIC-045; TKT-038; UTL-154, 158, 159, 160; VOC-021.

## Appendice — Giro r1rep: reputazione, annuncio, import, voto (23/11/2026, D120)

Fatte: reputazione (LIV-076…088; `cogs/leveling/reputazione.py`, `core/repositories/reputazione_repo.py`, `core/economia/reputazione_logic.py`, 0870), annuncio con embed e immagine (LIV-032, 033; 0871), import da file (LIV-072; `cogs/leveling/importa_livelli.py`, `core/economia/livelli_import_logic.py`), profilo globale come immagine (LIV-089; `cogs/leveling/progressi.py`), modulo voto (LIV-019, ECO-048, ECO-049, CFG-039; `cogs/leveling/voto.py`, `core/web/voto_server.py`, `core/web/voto_logic.py`, `core/repositories/voto_repo.py`, 0872). Tutte le scelte in D120.


## Appendice — Giro r1med: voci medie rimaste (D121)

- `[x]` ECO-006 (D121): `/admin-economia annunci vincitori-set registro:sì` manda ogni minuto un riepilogo dei movimenti di monete (ECO-006, 0881, `core/economia/economia_registro.py`).

- `[x]` ECO-050 (D121): `/monete work automatico:sì` (premium): lavoro da solo ogni 4 ore (ECO-050, 0882, `core/economia/economia_autolavoro.py`).

- `[x]` SIC-021 (D121): `/owner system chiave-soccorso` e `scripts/chiave_soccorso.py verifica` (SIC-021, 0883).

- `[x]` MUS-016 (D121): `/admin-musica impostazioni solo-audio:sì` (MUS-016).

- `[x]` RUO-005 (D121): `/admin-benvenuto immagine trasparente: larghezza: altezza:` (RUO-005, 0884).

- `[x]` CFG-044 (D121): `/admin-ticket pannelli duplica` (CFG-044).

- `[x]` VOC-014 (D121): `/admin-vocali opzioni scorta:sì` tiene una stanza vuota pronta (VOC-014).

- `[x]` ECO-160 (D121): `/admin-giochi sospensione` e bottone «Chiedi una revisione» (ECO-160, 0885).

- `[x]` UTL-024 (D121): `/admin-tag tag azioni` (UTL-024, 0886).

- `[x]` UTL-111 (D121): `/admin-automazioni programma` (UTL-111, 0886).

- `[x]` ECO-051 (D121): `/sondaggi crea premio_monete: vincitori:` (ECO-051, 0887).

- `[x]` Traduci nei ticket (D176, #180): bottone «Traduci» (`core/moderazione_traduci.bottone_traduci`, persistente) nel messaggio di apertura, nei log delle azioni con un motivo o una risposta scritti da una persona e nell'esito della chiusura con motivo.
- `[x]` TKT-073 (D66): archivio interno (TKT-072) scaricabile dal pannello e copia nel canale scelto con `/admin-ticket archivio`; Google Drive resta un disegno in `revisione/02-piano/TKT-073_google_drive.md` (serve l'OAuth del pannello).
  → **Stato 22/12:** completo: anche Google Drive (`core/ticket/ticket_archivio_drive.py`, `core/pannello/web_panel_ticket_drive.py`). Per usarlo servono le chiavi di Google.
- `[x]` TKT-088 (D66, D121): chiave Bloxlink per server da `/admin-ticket bloxlink` (finestra, salvata cifrata in `ticket_integrazioni`, `core/ticket/ticket_integrazioni_servizio.py`); `/admin-ticket setup roblox:sì` mostra il profilo nel ticket (`core/ticket/ticket_roblox.py`, cache 24 h, su 401/403 si spegne e si avvisa lo staff).

- `[x]` ECO-093 (D121): `/sala tamburo` (ECO-093).

- `[x]` ECO-080 (D121): `/admin-economia limiti negozio_web:sì` e pagina `/n/{id}` (ECO-080).

- `[x]` SIC-016 (D121): `/admin-backup carica ultima_automatica:sì` e copie ogni 3 ore (SIC-016, 0888).

Fatte in questo giro (migrazioni 0880-0888, scelte in D121): LOG-029 (archivio degli eventi dei messaggi legato al caso, `/mod-casi caso chat archivio:sì`);
ECO-006 (`/admin-economia annunci vincitori-set registro:sì`); ECO-050 (`/monete work automatico:sì`, premium); ECO-051 (`/sondaggi crea premio_monete:`);
ECO-080 (pagina `/n/{id}` e `/admin-economia limiti negozio_web:sì`); ECO-093 (`/sala tamburo`); ECO-160 (`/admin-giochi sospensione`);
CFG-044 (`/admin-ticket pannelli duplica`); MUS-016 (`/admin-musica impostazioni solo-audio:sì`); RUO-005 (`/admin-benvenuto immagine trasparente: larghezza: altezza:`);
SIC-016 (`/admin-backup carica ultima_automatica:sì`, copie ogni 3 ore); SIC-021 (`/owner system chiave-soccorso`, `scripts/chiave_soccorso.py`);
UTL-024 (`/admin-tag tag azioni`); UTL-111 (`/admin-automazioni programma`); VOC-014 (`/admin-vocali opzioni scorta:sì`); TKT-088 (`/admin-ticket bloxlink`, `/admin-ticket setup roblox:sì`).
TKT-073 (D66): archivio interno cifrato scaricabile dal pannello (`?scarica=1`) e canale di archivio `/admin-ticket archivio` (`core/ticket/ticket_archivio_canale.py`); Google Drive solo come disegno (`revisione/02-piano/TKT-073_google_drive.md`).
