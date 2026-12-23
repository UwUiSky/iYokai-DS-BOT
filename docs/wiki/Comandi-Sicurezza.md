<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

# Comandi: Sicurezza e verifica

63 comandi. Come si configura e si usa: [Sicurezza e verifica](Sicurezza.md). Come leggere le schede: [Come si leggono i comandi](Come-si-leggono-i-comandi.md).

| Comando | Cosa fa |
|---|---|
| [`/admin-sicurezza alt elenco`](#admin-sicurezza-alt-elenco) | Gli account doppi trovati dalla verifica web. |
| [`/admin-sicurezza escalation disable`](#admin-sicurezza-escalation-disable) | Disattiva l'escalation ladder. |
| [`/admin-sicurezza escalation enable`](#admin-sicurezza-escalation-enable) | Attiva l'escalation ladder. |
| [`/admin-sicurezza escalation remove-step`](#admin-sicurezza-escalation-remove-step) | Rimuove un livello dalla scala personalizzata. |
| [`/admin-sicurezza escalation reset`](#admin-sicurezza-escalation-reset) | Azzera il conteggio infrazioni di un membro. |
| [`/admin-sicurezza escalation set-reset-days`](#admin-sicurezza-escalation-set-reset-days) | Giorni di buona condotta per azzerare il conteggio. |
| [`/admin-sicurezza escalation set-step`](#admin-sicurezza-escalation-set-step) | Configura l'azione per un livello della scala. |
| [`/admin-sicurezza escalation status`](#admin-sicurezza-escalation-status) | Mostra la scala di escalation configurata. |
| [`/admin-sicurezza globalban controlla`](#admin-sicurezza-globalban-controlla) | Da quanti server della rete questo utente è stato bannato dalla Spam Trap. |
| [`/admin-sicurezza globalban disable`](#admin-sicurezza-globalban-disable) | Abbandona la rete di ban globali. |
| [`/admin-sicurezza globalban enable`](#admin-sicurezza-globalban-enable) | Aderisci alla rete di ban globali (propaga e ricevi). |
| [`/admin-sicurezza globalban status`](#admin-sicurezza-globalban-status) | Mostra lo stato e la storia recente del ban globale. |
| [`/admin-sicurezza heatmap`](#admin-sicurezza-heatmap) | Mostra quali ruoli hanno permessi critici e chi li possiede. |
| [`/admin-sicurezza panico attiva`](#admin-sicurezza-panico-attiva) | Accende il panico: blocco totale con le regole d'emergenza. |
| [`/admin-sicurezza panico configura`](#admin-sicurezza-panico-configura) | Scelte del panico: ruoli avvisati, categorie escluse, sblocco, regole. |
| [`/admin-sicurezza panico stato`](#admin-sicurezza-panico-stato) | Mostra se il server e' bloccato e le scelte del panico. |
| [`/admin-sicurezza panico togli`](#admin-sicurezza-panico-togli) | Spegne il panico e riapre il server com'era. |
| [`/admin-sicurezza rete ban`](#admin-sicurezza-rete-ban) | Rete facoltativa dei ban: aderisci, scegli proposta o automatico, annulla. |
| [`/admin-sicurezza rete impostazioni`](#admin-sicurezza-rete-impostazioni) | Rete di protezione: avvisi dagli altri server e timeout di sicurezza. |
| [`/admin-sicurezza rete timeout-togli`](#admin-sicurezza-rete-timeout-togli) | Toglie il timeout messo dalla rete per un account compromesso. |
| [`/admin-sicurezza score`](#admin-sicurezza-score) | Calcola il punteggio di sicurezza del server con consigli. |
| [`/admin-sicurezza spamtrap`](#admin-sicurezza-spamtrap) | Configura i canali trappola e log dello Spam Trap. |
| [`/admin-sicurezza-antiraid account-age`](#admin-sicurezza-antiraid-account-age) | Età minima dell'account per non essere considerato sospetto. |
| [`/admin-sicurezza-antiraid alert-channel`](#admin-sicurezza-antiraid-alert-channel) | Canale dove ricevere gli alert di sicurezza (Anti-Raid + Anti-Nuke). |
| [`/admin-sicurezza-antiraid avatar-check`](#admin-sicurezza-antiraid-avatar-check) | Attiva/disattiva il rilevamento avatar assente. |
| [`/admin-sicurezza-antiraid elenco`](#admin-sicurezza-antiraid-elenco) | File con tutti gli account dei raid nelle ultime ore. |
| [`/admin-sicurezza-antiraid enable`](#admin-sicurezza-antiraid-enable) | Attiva o disattiva l'Anti-Raid. |
| [`/admin-sicurezza-antiraid filtro-ingresso`](#admin-sicurezza-antiraid-filtro-ingresso) | Azione per un filtro all'ingresso (vale anche fuori da un raid). |
| [`/admin-sicurezza-antiraid join-rate`](#admin-sicurezza-antiraid-join-rate) | Configura il limite di join in un intervallo di tempo. |
| [`/admin-sicurezza-antiraid livello`](#admin-sicurezza-antiraid-livello) | Livelli di allerta: normale, allerta, alto, blocco. |
| [`/admin-sicurezza-antiraid lockdown-action`](#admin-sicurezza-antiraid-lockdown-action) | Cosa fare quando un raid viene rilevato. |
| [`/admin-sicurezza-antiraid nomi-vietati`](#admin-sicurezza-antiraid-nomi-vietati) | Lista di parole o schemi (con *) vietati nei nomi di chi entra. |
| [`/admin-sicurezza-antiraid ping-ruoli`](#admin-sicurezza-antiraid-ping-ruoli) | Ruoli dello staff pingati al primo allarme di un raid (vuoto: nessuno). |
| [`/admin-sicurezza-antiraid quarantine-hold`](#admin-sicurezza-antiraid-quarantine-hold) | Impedisce a chi non è fidato di togliere la quarantena a mano. |
| [`/admin-sicurezza-antiraid rilascia`](#admin-sicurezza-antiraid-rilascia) | Toglie la quarantena a un membro (il modo giusto, col blocco attivo). |
| [`/admin-sicurezza-antiraid segnala`](#admin-sicurezza-antiraid-segnala) | Segnala a chi gestisce il bot un raid che non è stato riconosciuto. |
| [`/admin-sicurezza-antiraid segnali`](#admin-sicurezza-antiraid-segnali) | Segnali di raid sugli ultimi ingressi e azione su chi è entrato prima. |
| [`/admin-sicurezza-antiraid status`](#admin-sicurezza-antiraid-status) | Mostra la configurazione attuale dell'Anti-Raid. |
| [`/admin-sicurezza-antiraid username-check`](#admin-sicurezza-antiraid-username-check) | Attiva/disattiva il rilevamento pattern username sospetti. |
| [`/admin-sicurezza-antinuke canale-allarmi`](#admin-sicurezza-antinuke-canale-allarmi) | Sceglie dove arrivano gli allarmi dell'Anti-Nuke (canale o forum). |
| [`/admin-sicurezza-antinuke casi`](#admin-sicurezza-antinuke-casi) | Registro degli attacchi fermati: elenco o dettaglio di un caso. |
| [`/admin-sicurezza-antinuke enable`](#admin-sicurezza-antinuke-enable) | Attiva o disattiva l'Anti-Nuke. |
| [`/admin-sicurezza-antinuke guardie`](#admin-sicurezza-antinuke-guardie) | Protezioni su azioni singole: permessi dei ruoli, ruoli ai membri, link, bot. |
| [`/admin-sicurezza-antinuke limits`](#admin-sicurezza-antinuke-limits) | Configura la soglia di rilevamento per una categoria. |
| [`/admin-sicurezza-antinuke punish-action`](#admin-sicurezza-antinuke-punish-action) | Cosa fare all'autore di un'azione distruttiva di massa. |
| [`/admin-sicurezza-antinuke recovery`](#admin-sicurezza-antinuke-recovery) | Attiva/disattiva la ricreazione automatica di canali/ruoli cancellati durante un attacco. |
| [`/admin-sicurezza-antinuke rilascia`](#admin-sicurezza-antinuke-rilascia) | Toglie la quarantena all'autore di un caso e gli rimette i ruoli. |
| [`/admin-sicurezza-antinuke status`](#admin-sicurezza-antinuke-status) | Mostra la configurazione attuale dell'Anti-Nuke. |
| [`/admin-sicurezza-antinuke trusted-add`](#admin-sicurezza-antinuke-trusted-add) | Esenta un utente, un bot o un webhook dai controlli Anti-Nuke. |
| [`/admin-sicurezza-antinuke trusted-list`](#admin-sicurezza-antinuke-trusted-list) | Elenca chi è esentato dai controlli Anti-Nuke e con quali limiti. |
| [`/admin-sicurezza-antinuke trusted-remove`](#admin-sicurezza-antinuke-trusted-remove) | Rimuove un utente, un bot o un webhook dalla lista fidati Anti-Nuke. |
| [`/admin-sicurezza-verifica blacklist-add`](#admin-sicurezza-verifica-blacklist-add) | Aggiungi un utente alla blacklist. |
| [`/admin-sicurezza-verifica blacklist-remove`](#admin-sicurezza-verifica-blacklist-remove) | Rimuovi un utente dalla blacklist. |
| [`/admin-sicurezza-verifica invia`](#admin-sicurezza-verifica-invia) | Rimanda a un membro il messaggio per verificarsi. |
| [`/admin-sicurezza-verifica manuale`](#admin-sicurezza-verifica-manuale) | Verifica a mano un membro, senza controlli. |
| [`/admin-sicurezza-verifica opzioni`](#admin-sicurezza-verifica-opzioni) | Ruolo «non verificato» e ruoli extra. |
| [`/admin-sicurezza-verifica panel`](#admin-sicurezza-verifica-panel) | Pubblica il pannello di verifica. |
| [`/admin-sicurezza-verifica setup`](#admin-sicurezza-verifica-setup) | Configura il Verify. |
| [`/admin-sicurezza-verifica statistiche`](#admin-sicurezza-verifica-statistiche) | Ingressi, uscite, captcha e verifiche. |
| [`/admin-sicurezza-verifica tempi`](#admin-sicurezza-verifica-tempi) | Promemoria, tempo massimo, azione su chi fallisce, verifica solo ai sospetti. |
| [`/admin-sicurezza-verifica tentativi`](#admin-sicurezza-verifica-tentativi) | Tentativi di verifica di un utente. |
| [`/admin-sicurezza-verifica whitelist-add`](#admin-sicurezza-verifica-whitelist-add) | Aggiungi un utente alla whitelist. |
| [`/admin-sicurezza-verifica whitelist-remove`](#admin-sicurezza-verifica-whitelist-remove) | Rimuovi un utente dalla whitelist. |

## admin-sicurezza

### /admin-sicurezza alt elenco

Gli account doppi trovati dalla verifica web.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza alt elenco`

**Quando dice di no, o avvisa:**

- Nessun doppio trovato. Le coppie si vedono qui solo se il server usa la verifica dalla pagina web (`/admin-sicurezza-verifica setup`, modalità Pagina web).

### /admin-sicurezza escalation disable

Disattiva l'escalation ladder.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza escalation disable`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

### /admin-sicurezza escalation enable

Attiva l'escalation ladder.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza escalation enable`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `warn_manuali` | no | Conta anche i warn dati a mano con /mod-sanzioni warn. Vuoto: resta com'è (sì o no) |  |
| `moltiplicatore` | no | Il timeout oltre l'ultimo gradino dura base x questo numero a ogni ricaduta (1 = fisso) (numero) | da 1.0 a 10.0 |
| `tetto_strike` | no | Ricadute contate per il moltiplicatore (da 1 a 10). Vuoto: resta com'è (numero intero) | da 1 a 10 |
| `azzera_dopo_scatto` | no | Dopo una sanzione della scala il conteggio riparte da zero (i casi restano). Vuoto: resta com'è (sì o no) |  |

### /admin-sicurezza escalation remove-step

Rimuove un livello dalla scala personalizzata.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza escalation remove-step level:10`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `level` | sì | Il livello da rimuovere (numero intero) |  |

### /admin-sicurezza escalation reset

Azzera il conteggio infrazioni di un membro.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza escalation reset member:@utente`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da azzerare (membro) |  |

### /admin-sicurezza escalation set-reset-days

Giorni di buona condotta per azzerare il conteggio.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza escalation set-reset-days days:10`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `days` | sì | Numero di giorni (default 30) (numero intero) | da 1 a 365 |

### /admin-sicurezza escalation set-step

Configura l'azione per un livello della scala.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza escalation set-step level:10 action:Warn`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `level` | sì | Numero dell'infrazione (1 = prima volta, 2 = seconda...) (numero intero) | da 1 a 20 |
| `action` | sì | Azione da applicare (testo) | scegli tra: Warn, Timeout, Mute (ruolo), Kick, Ban, Tempban |
| `duration_minutes` | no | Durata in minuti (timeout, mute e tempban) (numero intero) | da 1 a 40320 |
| `finestra_giorni` | no | Conta solo le infrazioni degli ultimi N giorni (da 1 a 90). Vuoto: tutte (numero intero) | da 1 a 90 |

**Quando dice di no, o avvisa:**

- Specifica una durata in minuti per l'azione timeout.

### /admin-sicurezza escalation status

Mostra la scala di escalation configurata.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza escalation status`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

### /admin-sicurezza globalban controlla

Da quanti server della rete questo utente è stato bannato dalla Spam Trap.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza globalban controlla utente:@utente`
- **Modulo da accendere:** Ban Globale (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | L'utente da controllare (anche se non è nel server) (membro) |  |

**Quando dice di no, o avvisa:**

- Solo i server che partecipano alla rete possono consultarla: `/admin-sicurezza globalban enable`.

### /admin-sicurezza globalban disable

Abbandona la rete di ban globali.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza globalban disable`
- **Modulo da accendere:** Ban Globale (`/admin-bot setup attiva`)

### /admin-sicurezza globalban enable

Aderisci alla rete di ban globali (propaga e ricevi).

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza globalban enable`
- **Modulo da accendere:** Ban Globale (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `invia` | no | Propaga i ban della Spam Trap di questo server agli altri server della rete (sì o no) |  |
| `ricevi` | no | Applica qui i ban della Spam Trap degli altri server della rete (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli almeno una direzione: invia o ricevi. Per uscire dalla rete usa `/admin-sicurezza globalban disable`.

### /admin-sicurezza globalban status

Mostra lo stato e la storia recente del ban globale.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza globalban status`
- **Modulo da accendere:** Ban Globale (`/admin-bot setup attiva`)

### /admin-sicurezza heatmap

Mostra quali ruoli hanno permessi critici e chi li possiede.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza heatmap`
- **Modulo da accendere:** Permission Risk Heatmap (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessun ruolo con permessi critici trovato — buon segno.

### /admin-sicurezza panico attiva

Accende il panico: blocco totale con le regole d'emergenza.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza panico attiva`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `motivo` | no | Perche' si accende il panico (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- Errore imprevisto: il blocco potrebbe essere rimasto a meta'. Usa «togli» per riaprire tutto com'era.

### /admin-sicurezza panico configura

Scelte del panico: ruoli avvisati, categorie escluse, sblocco, regole.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza panico configura`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `aggiungi_ruolo` | no | Ruolo da avvisare con un ping quando scatta il panico (ruolo) |  |
| `togli_ruolo` | no | Ruolo da non avvisare piu' (ruolo) |  |
| `escludi_categoria` | no | Categoria che il blocco non tocca (canale) | tipo: categoria |
| `includi_categoria` | no | Categoria da bloccare di nuovo (canale) | tipo: categoria |
| `sblocco_minuti` | no | Dopo quanti minuti il panico si spegne da solo (0 = mai) (numero intero) | da 0 a 1440 |
| `solo_proprietario` | no | Durante il panico la moderazione solo a proprietario e fidati (sì o no) |  |
| `automatico` | no | Il panico parte da solo dopo un attacco di anti-nuke o anti-raid (sì o no) |  |

**Quando dice di no, o avvisa:**

- Solo il proprietario o un utente fidato dell'anti-nuke cambia le scelte del panico.
- Al massimo … ruoli da avvisare: toglierne qualcuno prima.
- Al massimo … categorie escluse: includerne qualcuna prima.

### /admin-sicurezza panico stato

Mostra se il server e' bloccato e le scelte del panico.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza panico stato`

### /admin-sicurezza panico togli

Spegne il panico e riapre il server com'era.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza panico togli`

**Quando dice di no, o avvisa:**

- Errore imprevisto durante la riapertura. Rilancia «togli»: riprende da dove si e' fermato.

### /admin-sicurezza rete ban

Rete facoltativa dei ban: aderisci, scegli proposta o automatico, annulla.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza rete ban`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `aderisce` | no | Entrare (sì) o uscire (no) dalla rete dei ban (sì o no) |  |
| `modo` | no | Cosa fare quando un server aderente banna per un motivo grave (testo) | scegli tra: Solo proposta con tasto, Ban automatico |
| `annulla` | no | Toglie il ban messo dalla rete a questo utente (membro) |  |

### /admin-sicurezza rete impostazioni

Rete di protezione: avvisi dagli altri server e timeout di sicurezza.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza rete impostazioni`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ricezione` | no | Ricevere gli avvisi sugli utenti sanzionati in altri server (di base sì) (sì o no) |  |
| `canale` | no | Canale dove arrivano gli avvisi (senza: messaggio privato al proprietario) (canale) | tipo: testo, annunci |
| `togli_canale` | no | Torna al messaggio privato al proprietario (sì o no) |  |
| `mostra_origine` | no | Far vedere il nome di questo server negli avvisi che partono da qui (di base no) (sì o no) |  |
| `timeout_ore` | no | Ore di timeout per un account compromesso (da 1 a 672, di base 24) (numero intero) | da 1 a 672 |

**Quando dice di no, o avvisa:**

- Il ban non è riuscito. Controlla i miei permessi.

### /admin-sicurezza rete timeout-togli

Toglie il timeout messo dalla rete per un account compromesso.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza rete timeout-togli utente:@utente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | L'utente a cui togliere il timeout (membro) |  |

**Quando dice di no, o avvisa:**

- Solo il proprietario del server o del bot può farlo (per i ban basta il permesso di bannare).

### /admin-sicurezza score

Calcola il punteggio di sicurezza del server con consigli.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza score`
- **Modulo da accendere:** Security Score (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessuno: la configurazione è già solida.

### /admin-sicurezza spamtrap

Configura i canali trappola e log dello Spam Trap.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza spamtrap`
- **Modulo da accendere:** Spam Trap (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `trap_channel` | no | Canale trappola (se non scelto: quello già configurato, o uno nuovo) (canale) | tipo: testo, annunci |
| `log_channel` | no | Canale dei log (se non scelto: quello già configurato, o uno nuovo) (canale) | tipo: testo, annunci |
| `staff_role_add` | no | SEC-8b: ruolo da esentare dal ban della trappola (aggiunto alla lista) (ruolo) |  |
| `staff_role_remove` | no | SEC-8b: ruolo da togliere dalla lista dei ruoli esentati (ruolo) |  |
| `punizione` | no | Cosa fare a chi scrive nella trappola (vuoto: resta com'è; di base ban) (testo) | scegli tra: Ban (sequenza completa), Kick, Timeout di un giorno, Solo cancellare il messaggio, Decide lo staff (bottoni nei log) |
| `canale_extra_aggiungi` | no | SIC-039: un altro canale trappola (fino a 5 in tutto) (canale) | tipo: testo, annunci |
| `canale_extra_togli` | no | SIC-039: toglie un canale trappola in più (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Il canale trappola e il canale dei log devono essere due canali diversi: chi scrive nella trappola viene bannato, e lo staff deve poter scrivere nei log.
- Non sono riuscito a creare i canali dello Spam Trap. Discord ha risposto: «…» Un server può avere al massimo 500 canali (50 per categoria) e mi serve il permesso Gestisci canali. Se il limite è raggiunto elimina un canale, oppure indica due canali che esistono già con le opzioni `trap_channel` e `log_channel`.
- Non sono riuscito a scrivere l'avviso in ….

## admin-sicurezza-antiraid

### /admin-sicurezza-antiraid account-age

Età minima dell'account per non essere considerato sospetto.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antiraid account-age seconds:10`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `seconds` | sì | Età minima in secondi (es. 86400 = 1 giorno; 0 = nessun minimo; massimo 1 anno) (numero intero) | da 0 a 31536000 |

### /admin-sicurezza-antiraid alert-channel

Canale dove ricevere gli alert di sicurezza (Anti-Raid + Anti-Nuke).

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antiraid alert-channel channel:#canale`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | canale (canale) | tipo: testo, annunci |

### /admin-sicurezza-antiraid avatar-check

Attiva/disattiva il rilevamento avatar assente.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antiraid avatar-check enabled:True`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | sì o no (sì o no) |  |

### /admin-sicurezza-antiraid elenco

File con tutti gli account dei raid nelle ultime ore.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antiraid elenco`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ore` | no | Quante ore indietro guardare (da 1 a 168) (numero intero) | da 1 a 168 |

**Quando dice di no, o avvisa:**

- Nessun account di raid nelle ultime … ore.

### /admin-sicurezza-antiraid enable

Attiva o disattiva l'Anti-Raid.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antiraid enable enabled:True`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | sì o no (sì o no) |  |

### /admin-sicurezza-antiraid filtro-ingresso

Azione per un filtro all'ingresso (vale anche fuori da un raid).

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antiraid filtro-ingresso filtro:Account troppo giovane azione:Niente (filtro spento)`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `filtro` | sì | Il filtro da regolare (testo) | scegli tra: Account troppo giovane, Bot non verificato da Discord, Invito Discord nel nome, Nome nella lista dei vietati |
| `azione` | sì | Cosa fare a chi non lo passa (testo) | scegli tra: Niente (filtro spento), Quarantena, Timeout di un giorno, Kick, Ban |
| `messaggio_dm` | no | Solo età: messaggio privato che spiega il requisito, mandato prima dell'azione (testo) | da 0 a 500 caratteri |

### /admin-sicurezza-antiraid join-rate

Configura il limite di join in un intervallo di tempo.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antiraid join-rate max_joins:10 seconds:10`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `max_joins` | sì | Numero massimo di join consentiti nella finestra (da 1 a 1000) (numero intero) | da 1 a 1000 |
| `seconds` | sì | Finestra in secondi (da 1 a 3600) (numero intero) | da 1 a 3600 |
| `conta` | no | Quali ingressi contare (vuoto: non cambia) (testo) | scegli tra: Tutti gli ingressi, Solo gli account sospetti |

### /admin-sicurezza-antiraid livello

Livelli di allerta: normale, allerta, alto, blocco.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antiraid livello`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | no | Livello da attivare adesso (vuoto: non cambia) (testo) | scegli tra: Normale, Allerta, Alto, Blocco |
| `ore` | no | Per quante ore (vuoto: fino al prossimo cambio) (numero intero) | da 1 a 168 |
| `al_raid` | no | Livello che scatta da solo quando comincia un raid (vuoto: non cambia) (testo) | scegli tra: Nessuno, Allerta, Alto, Blocco |

### /admin-sicurezza-antiraid lockdown-action

Cosa fare quando un raid viene rilevato.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antiraid lockdown-action action:Quarantena (ruolo dedicato)`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `action` | sì | testo (testo) | scegli tra: Quarantena (ruolo dedicato), Innalza il livello di verifica del server, Entrambe, Kick degli account del raid, Ban degli account del raid |

### /admin-sicurezza-antiraid nomi-vietati

Lista di parole o schemi (con *) vietati nei nomi di chi entra.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antiraid nomi-vietati operazione:Aggiungi`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `operazione` | sì | Cosa fare sulla lista (testo) | scegli tra: Aggiungi, Togli, Mostra, Svuota |
| `schema` | no | Parola o schema con * (es. *free*nitro*) (testo) | da 1 a 64 caratteri |

**Quando dice di no, o avvisa:**

- La lista è vuota.
- Scrivi lo schema.
- `…` è già nella lista.
- La lista è piena (… schemi): togline uno.

### /admin-sicurezza-antiraid ping-ruoli

Ruoli dello staff pingati al primo allarme di un raid (vuoto: nessuno).

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antiraid ping-ruoli`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo_1` | no | Primo ruolo (ruolo) |  |
| `ruolo_2` | no | Secondo ruolo (ruolo) |  |
| `ruolo_3` | no | Terzo ruolo (ruolo) |  |

### /admin-sicurezza-antiraid quarantine-hold

Impedisce a chi non è fidato di togliere la quarantena a mano.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antiraid quarantine-hold enabled:True`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Se attivo, la quarantena tolta a mano torna: usa /admin-sicurezza-antiraid rilascia (sì o no) |  |

### /admin-sicurezza-antiraid rilascia

Toglie la quarantena a un membro (il modo giusto, col blocco attivo).

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antiraid rilascia membro:@utente`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro da liberare dalla quarantena (membro) |  |

**Quando dice di no, o avvisa:**

- … non è in quarantena.
- Discord non mi ha lasciato togliere il ruolo (il mio ruolo è più in basso?).

### /admin-sicurezza-antiraid segnala

Segnala a chi gestisce il bot un raid che non è stato riconosciuto.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antiraid segnala`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nota` | no | Cosa è successo (facoltativo) (testo) | da 0 a 500 caratteri |

**Quando dice di no, o avvisa:**

- Non sono riuscito a mandare la segnalazione: riprova più tardi.

### /admin-sicurezza-antiraid segnali

Segnali di raid sugli ultimi ingressi e azione su chi è entrato prima.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antiraid segnali`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `account_vicini` | no | Raid se tanti account nella finestra sono creati vicini (0 = spento) (numero intero) | da 0 a 50 |
| `margine_minuti` | no | Quanto vicini, in minuti, devono essere creati gli account (numero intero) | da 1 a 1440 |
| `nomi_simili` | no | Raid se tanti ingressi nella finestra hanno nomi simili (0 = spento) (numero intero) | da 0 a 50 |
| `retroattivo` | no | Al raid agisce anche su chi è entrato nella finestra prima della soglia (sì o no) |  |

### /admin-sicurezza-antiraid status

Mostra la configurazione attuale dell'Anti-Raid.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antiraid status`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

### /admin-sicurezza-antiraid username-check

Attiva/disattiva il rilevamento pattern username sospetti.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antiraid username-check enabled:True`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | sì o no (sì o no) |  |

## admin-sicurezza-antinuke

### /admin-sicurezza-antinuke canale-allarmi

Sceglie dove arrivano gli allarmi dell'Anti-Nuke (canale o forum).

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antinuke canale-allarmi channel:#canale`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Canale di testo o forum degli allarmi (canale) | tipo: testo, annunci, forum, thread |

### /admin-sicurezza-antinuke casi

Registro degli attacchi fermati: elenco o dettaglio di un caso.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antinuke casi`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | no | Numero del caso da vedere nel dettaglio (vuoto: l'elenco) (numero intero) | da 1 a 1000000 |
| `pagina` | no | Pagina dell'elenco (10 casi per pagina) (numero intero) | da 1 a 100 |

**Quando dice di no, o avvisa:**

- Nessun attacco registrato.
- La pagina … è vuota.
- Il caso #… non esiste.

### /admin-sicurezza-antinuke enable

Attiva o disattiva l'Anti-Nuke.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antinuke enable enabled:True`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | sì o no (sì o no) |  |

### /admin-sicurezza-antinuke guardie

Protezioni su azioni singole: permessi dei ruoli, ruoli ai membri, link, bot.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antinuke guardie`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `permessi_ruoli` | no | Annulla l'aggiunta di permessi pericolosi a un ruolo, se l'autore non è fidato (testo) | scegli tra: Spenta, Solo @everyone e ruoli di quasi tutti, Ogni ruolo |
| `ruoli_ai_membri` | no | Toglie un ruolo con permessi pericolosi dato a un membro da chi non è fidato (sì o no) |  |
| `link_personalizzato` | no | Avvisa (e prova a ripristinare) se cambia il link personalizzato del server (sì o no) |  |
| `aggiunta_bot` | no | Espelle un bot aggiunto da chi non è fidato (sì o no) |  |

### /admin-sicurezza-antinuke limits

Configura la soglia di rilevamento per una categoria.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antinuke limits category:Canali max_actions:10 seconds:10`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `category` | sì | Tipo di azione da controllare (testo) | scegli tra: Canali, Ruoli, Webhook, Emoji/Sticker, Ban/Kick, Permessi dei canali |
| `max_actions` | sì | Azioni consentite nella finestra breve (poi scatta la punizione) (numero intero) | da 0 a 1000 |
| `seconds` | sì | Durata della finestra breve in secondi (da 1 a 3600) (numero intero) | da 1 a 3600 |
| `max_per_hour` | no | Azioni consentite in un'ora, per l'attacco lento (0 = soglia oraria spenta) (numero intero) | da 0 a 10000 |

### /admin-sicurezza-antinuke punish-action

Cosa fare all'autore di un'azione distruttiva di massa.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antinuke punish-action action:Quarantena: ruoli tolti, resta nel server (un bot viene espulso)`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `action` | sì | testo (testo) | scegli tra: Quarantena: ruoli tolti, resta nel server (un bot viene espulso), Rimuovi tutti i ruoli (un bot viene espulso), Banna |
| `ripiego` | no | Se quarantena o ruoli tolti non bastano (ruolo sopra il mio). Vuoto: resta com'è (testo) | scegli tra: Nessuno: solo l'avviso allo staff, Espelli, Banna |

### /admin-sicurezza-antinuke recovery

Attiva/disattiva la ricreazione automatica di canali/ruoli cancellati durante un attacco.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antinuke recovery enabled:True`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | sì o no (sì o no) |  |

### /admin-sicurezza-antinuke rilascia

Toglie la quarantena all'autore di un caso e gli rimette i ruoli.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antinuke rilascia caso:10`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `caso` | sì | Numero del caso (vedi /admin-sicurezza-antinuke casi) (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- Il caso #… non esiste.
- Il caso #… è già stato rilasciato.
- L'autore non è nel server (espulso, bannato o uscito): non c'è niente da rimettere. Se è bannato, toglilo dai ban.
- Discord non mi ha lasciato cambiare i ruoli di quel membro (il mio ruolo è più in basso del suo?).

### /admin-sicurezza-antinuke status

Mostra la configurazione attuale dell'Anti-Nuke.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antinuke status`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

### /admin-sicurezza-antinuke trusted-add

Esenta un utente, un bot o un webhook dai controlli Anti-Nuke.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antinuke trusted-add user_id:testo`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `user_id` | sì | ID dell'utente, del bot o del webhook da esentare (testo) | da 1 a 20 caratteri |
| `tipo` | no | Che cos'è l'ID (predefinito: utente o bot) (testo) | scegli tra: Utente o bot, Webhook |
| `livello` | no | Fidato: esente. Extra owner: come il proprietario (lo assegna solo il proprietario) (testo) | scegli tra: Fidato (esente), Extra owner (come il proprietario) |
| `azione` | no | Esenta solo da questo tipo di azione (predefinito: tutte) (testo) | scegli tra: Canali, Ruoli, Webhook, Emoji/Sticker, Ban/Kick, Permessi dei canali, Permessi dei ruoli, Ruoli dati ai membri, Aggiunta di bot |
| `categoria_canali` | no | Esenta solo per i canali di questa categoria di Discord (canale) | tipo: categoria |

**Quando dice di no, o avvisa:**

- ID non valido.

### /admin-sicurezza-antinuke trusted-list

Elenca chi è esentato dai controlli Anti-Nuke e con quali limiti.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antinuke trusted-list`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

### /admin-sicurezza-antinuke trusted-remove

Rimuove un utente, un bot o un webhook dalla lista fidati Anti-Nuke.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antinuke trusted-remove user_id:testo`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `user_id` | sì | ID da togliere dalla lista (utente, bot o webhook) (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- ID non valido.

## admin-sicurezza-verifica

### /admin-sicurezza-verifica blacklist-add

Aggiungi un utente alla blacklist.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-verifica blacklist-add member:@utente`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | L'utente (anche se non è nel server) (membro) |  |

### /admin-sicurezza-verifica blacklist-remove

Rimuovi un utente dalla blacklist.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-verifica blacklist-remove member:@utente`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | L'utente (anche se non è nel server) (membro) |  |

### /admin-sicurezza-verifica invia

Rimanda a un membro il messaggio per verificarsi.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-verifica invia membro:@utente`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro a cui mandare l'invito in DM (membro) |  |

**Quando dice di no, o avvisa:**

- Il membro è già verificato, oppure il Verify non è configurato.

### /admin-sicurezza-verifica manuale

Verifica a mano un membro, senza controlli.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-verifica manuale member:@utente`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da verificare (membro) |  |

**Quando dice di no, o avvisa:**

- Configura prima il Verify con `/admin-sicurezza-verifica setup`.
- Non sono riuscito a dare i ruoli: controlla i miei permessi.

### /admin-sicurezza-verifica opzioni

Ruolo «non verificato» e ruoli extra.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-verifica opzioni`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `non_verificato` | no | Dato all'ingresso, tolto alla verifica (ruolo) |  |
| `extra_1` | no | Ruolo extra alla verifica (ruolo) |  |
| `extra_2` | no | Altro ruolo extra (ruolo) |  |
| `extra_3` | no | Altro ruolo extra (ruolo) |  |
| `azzera` | no | Togli questi ruoli (sì o no) |  |
| `log_compatto` | no | Nel log una riga sola per tentativo, invece della scheda completa (sì o no) |  |
| `ruolo_avviso_alt` | no | Ruolo avvisato a ogni account doppio (serve il permesso «Menziona tutti») (ruolo) |  |
| `captcha_lunghezza` | no | Lettere del captcha a immagine (da 4 a 8) (numero intero) | da 4 a 8 |
| `testo_pagina` | no | Testo mostrato sopra il bottone della pagina web di verifica (fino a 1000 caratteri) (testo) | da 1 a 1000 caratteri |
| `captcha_misura` | no | Grandezza dell'immagine del captcha (testo) | scegli tra: Piccola, Media, Grande |
| `captcha_colore` | no | Colore delle lettere, scuro, per esempio #3a2a2a (testo) | da 6 a 7 caratteri |

**Quando dice di no, o avvisa:**

- Il colore va scritto come #3a2a2a ed è troppo chiaro se non si legge sullo sfondo: scegline uno più scuro.
- Per scegliere il ruolo da avvisare serve il permesso «Menziona tutti», e non può essere @everyone.

### /admin-sicurezza-verifica panel

Pubblica il pannello di verifica.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-verifica panel`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `titolo` | no | Titolo del pannello (vuoto: quello di base) (testo) | da 1 a 256 caratteri |
| `testo` | no | Testo del pannello (vuoto: quello di base) (testo) | da 1 a 2000 caratteri |
| `colore` | no | Colore, per esempio #c24a3a (testo) | da 6 a 7 caratteri |
| `bottone` | no | Scritta del bottone (vuoto: «Verify») (testo) | da 1 a 80 caratteri |
| `emoji` | no | Emoji del bottone (testo) | da 1 a 60 caratteri |

**Quando dice di no, o avvisa:**

- Configura prima il Verify con `/admin-sicurezza-verifica setup`.
- Non riesco ad aggiungere la reazione … al pannello (mi manca Aggiungi reazioni?). Aggiungila a mano: il pannello funziona lo stesso.

### /admin-sicurezza-verifica setup

Configura il Verify.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-verifica setup method:Button verified_role:@ruolo`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `method` | sì | Modalità: bottone (supporta captcha), reazione o pagina web (riconosce gli account doppi) (testo) | scegli tra: Button, Reaction, Pagina web |
| `verified_role` | sì | Ruolo da assegnare dopo la verifica (ruolo) |  |
| `min_account_age_days` | no | Età minima dell'account in giorni (0 = disattivato) (numero intero) | da 0 a 3650 |
| `min_mutual_servers` | no | Server in comune minimi richiesti (0 = disattivato) (numero intero) | da 0 a 100 |
| `captcha_enabled` | no | Richiedi un captcha (solo modalità bottone) (sì o no) |  |
| `log_channel` | no | Canale dove loggare ogni tentativo (canale) | tipo: testo, annunci |
| `captcha_tipo` | no | Tipo di captcha: somma scritta o immagine con lettere storte (testo) | scegli tra: Somma scritta, Immagine |

**Quando dice di no, o avvisa:**

- Il captcha non è supportato in modalità reaction: una reazione non può aprire una finestra di verifica. Usa la modalità Button se vuoi il captcha.
- La pagina web sostituisce il captcha: scegli la pagina web senza captcha, oppure il bottone con il captcha.
- La verifica dalla pagina web richiede il pannello web del bot acceso: per ora non lo è. Scegli il bottone o la reazione.

### /admin-sicurezza-verifica statistiche

Ingressi, uscite, captcha e verifiche.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-verifica statistiche`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `giorni` | no | Giorni indietro (default 7) (numero intero) | da 1 a 365 |

### /admin-sicurezza-verifica tempi

Promemoria, tempo massimo, azione su chi fallisce, verifica solo ai sospetti.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-verifica tempi`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `promemoria_minuti` | no | DM di promemoria dopo questi minuti (0 = spento) (numero intero) | da 0 a 1440 |
| `scadenza_minuti` | no | Tempo massimo per verificarsi, in minuti (0 = nessun limite) (numero intero) | da 0 a 1440 |
| `azione_scadenza` | no | Cosa fare a chi non si verifica in tempo (testo) | scegli tra: Kick, Ban |
| `azione_fallita` | no | Cosa fare a chi non passa la verifica (testo) | scegli tra: Niente, Quarantena, Kick, Ban |
| `solo_sospetti` | no | Verifica solo account giovani (meno di 7 giorni) o senza avatar (sì o no) |  |
| `azione_eta` | no | Account più giovane dell'età minima: aspetta il via libera o viene espulso (testo) | scegli tra: Attendi, Kick |
| `sospendi_ore` | no | Modalità cieca: per queste ore chi entra riceve subito il ruolo (0 = spenta) (numero intero) | da 0 a 720 |
| `dm_ingresso` | no | Chi entra riceve subito un messaggio privato con il modo di verificarsi (sì o no) |  |

### /admin-sicurezza-verifica tentativi

Tentativi di verifica di un utente.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-verifica tentativi`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | no | L'utente (anche se non è nel server) (membro) |  |
| `csv` | no | Esporta in un file CSV (senza utente: tutto il server, una volta all'ora) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Indica un utente, oppure scegli l'esportazione CSV di tutto il server.
- Nessun tentativo registrato.
- L'esportazione di tutto il server si può chiedere una volta all'ora. Riprova più tardi, oppure indica un utente.

### /admin-sicurezza-verifica whitelist-add

Aggiungi un utente alla whitelist.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-verifica whitelist-add member:@utente`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | L'utente (anche se non è nel server) (membro) |  |

### /admin-sicurezza-verifica whitelist-remove

Rimuovi un utente dalla whitelist.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-verifica whitelist-remove member:@utente`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | L'utente (anche se non è nel server) (membro) |  |
