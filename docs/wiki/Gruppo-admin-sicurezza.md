<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-security.md)

# /admin-sicurezza

La sicurezza in generale: quanto è protetto il server, la scala delle punizioni, il panico, la trappola per gli spammer e le reti di ban tra server. Le due difese principali hanno un gruppo loro: [anti-raid](Gruppo-admin-sicurezza-antiraid.md) e [anti-nuke](Gruppo-admin-sicurezza-antinuke.md).

22 comandi · Categoria: [Sicurezza e verifica](Comandi-Sicurezza.md) · Guida: [Sicurezza e verifica](Sicurezza.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Controllo generale](#controllo-generale)**

- [`/admin-sicurezza score`](#admin-sicurezza-score): Calcola il punteggio di sicurezza del server con consigli.
- [`/admin-sicurezza heatmap`](#admin-sicurezza-heatmap): Mostra quali ruoli hanno permessi critici e chi li possiede.
- [`/admin-sicurezza alt elenco`](#admin-sicurezza-alt-elenco): Gli account doppi trovati dalla verifica web.

**[Scala delle punizioni (escalation)](#scala-delle-punizioni-escalation)**

- [`/admin-sicurezza escalation enable`](#admin-sicurezza-escalation-enable): Attiva l'escalation ladder.
- [`/admin-sicurezza escalation set-step`](#admin-sicurezza-escalation-set-step): Configura l'azione per un livello della scala.
- [`/admin-sicurezza escalation remove-step`](#admin-sicurezza-escalation-remove-step): Rimuove un livello dalla scala personalizzata.
- [`/admin-sicurezza escalation status`](#admin-sicurezza-escalation-status): Mostra la scala di escalation configurata.
- [`/admin-sicurezza escalation set-reset-days`](#admin-sicurezza-escalation-set-reset-days): Giorni di buona condotta per azzerare il conteggio.
- [`/admin-sicurezza escalation reset`](#admin-sicurezza-escalation-reset): Azzera il conteggio infrazioni di un membro.
- [`/admin-sicurezza escalation disable`](#admin-sicurezza-escalation-disable): Disattiva l'escalation ladder.

**[Panico](#panico)**

- [`/admin-sicurezza panico attiva`](#admin-sicurezza-panico-attiva): Accende il panico: blocco totale con le regole d'emergenza.
- [`/admin-sicurezza panico togli`](#admin-sicurezza-panico-togli): Spegne il panico e riapre il server com'era.
- [`/admin-sicurezza panico stato`](#admin-sicurezza-panico-stato): Mostra se il server e' bloccato e le scelte del panico.
- [`/admin-sicurezza panico configura`](#admin-sicurezza-panico-configura): Scelte del panico: ruoli avvisati, categorie escluse, sblocco, regole.

**[Trappola per spammer](#trappola-per-spammer)**

- [`/admin-sicurezza spamtrap`](#admin-sicurezza-spamtrap): Configura i canali trappola e log dello Spam Trap.

**[Ban globali della trappola](#ban-globali-della-trappola)**

- [`/admin-sicurezza globalban enable`](#admin-sicurezza-globalban-enable): Aderisci alla rete di ban globali (propaga e ricevi).
- [`/admin-sicurezza globalban status`](#admin-sicurezza-globalban-status): Mostra lo stato e la storia recente del ban globale.
- [`/admin-sicurezza globalban controlla`](#admin-sicurezza-globalban-controlla): Da quanti server della rete questo utente è stato bannato dalla Spam Trap.
- [`/admin-sicurezza globalban disable`](#admin-sicurezza-globalban-disable): Abbandona la rete di ban globali.

**[Rete di protezione](#rete-di-protezione)**

- [`/admin-sicurezza rete impostazioni`](#admin-sicurezza-rete-impostazioni): Rete di protezione: avvisi dagli altri server e timeout di sicurezza.
- [`/admin-sicurezza rete ban`](#admin-sicurezza-rete-ban): Rete facoltativa dei ban: aderisci, scegli proposta o automatico, annulla.
- [`/admin-sicurezza rete timeout-togli`](#admin-sicurezza-rete-timeout-togli): Toglie il timeout messo dalla rete per un account compromesso.

## Controllo generale

### /admin-sicurezza score

**Calcola il punteggio di sicurezza del server con consigli.**

Un voto da 0 a 100 con i consigli su cosa sistemare, dal più importante. Il punto di partenza.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza score`
- **Modulo da accendere:** Security Score (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessuno: la configurazione è già solida.

### /admin-sicurezza heatmap

**Mostra quali ruoli hanno permessi critici e chi li possiede.**

Quali ruoli hanno permessi pericolosi e quante persone li hanno. Spesso si scopre un ruolo dimenticato con «Amministratore».

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza heatmap`
- **Modulo da accendere:** Permission Risk Heatmap (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessun ruolo con permessi critici trovato — buon segno.

### /admin-sicurezza alt elenco

**Gli account doppi trovati dalla verifica web.**

Gli account doppi trovati dalla verifica con pagina web. È solo un elenco: il bot non punisce nessuno per questo.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza alt elenco`

**Quando dice di no, o avvisa:**

- Nessun doppio trovato. Le coppie si vedono qui solo se il server usa la verifica dalla pagina web (`/admin-sicurezza-verifica setup`, modalità Pagina web).

## Scala delle punizioni (escalation)

Alla prima infrazione un avviso, poi un timeout, poi il ban: i gradini li decidi tu. Vale per l'AutoMod e, se vuoi, per gli avvisi dati a mano.

### /admin-sicurezza escalation enable

**Attiva l'escalation ladder.**

Accende la scala. `warn_manuali` conta anche `/mod-sanzioni warn`; `moltiplicatore` allunga il timeout a ogni ricaduta oltre l'ultimo gradino; `azzera_dopo_scatto` riparte da zero dopo ogni sanzione.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza escalation enable warn_manuali:True moltiplicatore:2`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `warn_manuali` | no | Conta anche i warn dati a mano con /mod-sanzioni warn. Vuoto: resta com'è (sì o no) |  |
| `moltiplicatore` | no | Il timeout oltre l'ultimo gradino dura base x questo numero a ogni ricaduta (1 = fisso) (numero) | da 1.0 a 10.0 |
| `tetto_strike` | no | Ricadute contate per il moltiplicatore (da 1 a 10). Vuoto: resta com'è (numero intero) | da 1 a 10 |
| `azzera_dopo_scatto` | no | Dopo una sanzione della scala il conteggio riparte da zero (i casi restano). Vuoto: resta com'è (sì o no) |  |

### /admin-sicurezza escalation set-step

**Configura l'azione per un livello della scala.**

Definisce un gradino: «alla terza infrazione, timeout di un'ora». Con `finestra_giorni` conta solo quelle recenti.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza escalation set-step level:3 action:Timeout duration_minutes:60`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `level` | sì | Numero dell'infrazione (1 = prima volta, 2 = seconda...) (numero intero) | da 1 a 20 |
| `action` | sì | Azione da applicare (testo) | scegli tra: Warn, Timeout, Mute (ruolo), Kick, Ban, Tempban |
| `duration_minutes` | no | Durata in minuti (timeout, mute e tempban) (numero intero) | da 1 a 40320 |
| `finestra_giorni` | no | Conta solo le infrazioni degli ultimi N giorni (da 1 a 90). Vuoto: tutte (numero intero) | da 1 a 90 |

**Quando dice di no, o avvisa:**

- Specifica una durata in minuti per l'azione timeout.

### /admin-sicurezza escalation remove-step

**Rimuove un livello dalla scala personalizzata.**

Toglie un gradino tuo.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza escalation remove-step level:3`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `level` | sì | Il livello da rimuovere (numero intero) |  |

### /admin-sicurezza escalation status

**Mostra la scala di escalation configurata.**

Tutti i gradini, il moltiplicatore e dopo quanti giorni si azzera.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza escalation status`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

### /admin-sicurezza escalation set-reset-days

**Giorni di buona condotta per azzerare il conteggio.**

Dopo quanti giorni senza infrazioni il conteggio riparte.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza escalation set-reset-days days:30`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `days` | sì | Numero di giorni (default 30) (numero intero) | da 1 a 365 |

### /admin-sicurezza escalation reset

**Azzera il conteggio infrazioni di un membro.**

Azzera il conteggio di una persona. I casi restano.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza escalation reset member:@Luca`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da azzerare (membro) |  |

### /admin-sicurezza escalation disable

**Disattiva l'escalation ladder.**

Spegne la scala: le infrazioni non fanno più salire la punizione.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza escalation disable`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

## Panico

Il pulsante rosso: chiude tutto il server quando qualcosa va storto.

### /admin-sicurezza panico attiva

**Accende il panico: blocco totale con le regole d'emergenza.**

Blocca i canali e avvisa i ruoli scelti. Se hai impostato i comandi riservati, solo il proprietario e i fidati possono moderare.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza panico attiva motivo:account di un admin rubato`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `motivo` | no | Perche' si accende il panico (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- Errore imprevisto: il blocco potrebbe essere rimasto a meta'. Usa `/mod-canali blocco togli` per riaprire tutto com'era.

### /admin-sicurezza panico togli

**Spegne il panico e riapre il server com'era.**

Riapre com'era. Con i comandi riservati lo fa solo il proprietario o un fidato dell'anti-nuke.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza panico togli`

**Quando dice di no, o avvisa:**

- Errore imprevisto durante la riapertura. Rilancia `/mod-canali blocco togli`: riprende da dove si e' fermato.

### /admin-sicurezza panico stato

**Mostra se il server e' bloccato e le scelte del panico.**

Se è acceso, da chi e da quando, con le scelte attuali.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza panico stato`

### /admin-sicurezza panico configura

**Scelte del panico: ruoli avvisati, categorie escluse, sblocco, regole.**

Da preparare **prima**: chi avvisare, quali categorie lasciare aperte (per esempio quella dello staff), dopo quanto si spegne, e se deve partire da solo dopo un attacco.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza panico configura aggiungi_ruolo:@Admin automatico:True sblocco_minuti:120`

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

## Trappola per spammer

### /admin-sicurezza spamtrap

**Configura i canali trappola e log dello Spam Trap.**

Crea un canale che nessuna persona ha motivo di usare: chi ci scrive è quasi sempre un bot. Scegli tu la punizione, dal cancellare il messaggio al ban, oppure lascia decidere lo staff con i bottoni. Ricordati di esentare i ruoli dello staff.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza spamtrap staff_role_add:@Staff punizione:Decide lo staff (bottoni nei log)`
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

## Ban globali della trappola

Una rete a cui si aderisce: chi cade nella trappola di un server viene bannato anche negli altri.

### /admin-sicurezza globalban enable

**Aderisci alla rete di ban globali (propaga e ricevi).**

Entra nella rete. Scegli se **mandare** i tuoi ban, se **ricevere** quelli degli altri, o entrambi.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza globalban enable invia:True ricevi:True`
- **Modulo da accendere:** Ban Globale (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `invia` | no | Propaga i ban della Spam Trap di questo server agli altri server della rete (sì o no) |  |
| `ricevi` | no | Applica qui i ban della Spam Trap degli altri server della rete (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli almeno una direzione: invia o ricevi. Per uscire dalla rete usa `/admin-sicurezza globalban disable`.

### /admin-sicurezza globalban status

**Mostra lo stato e la storia recente del ban globale.**

Se sei dentro, cosa mandi e cosa ricevi, e gli ultimi ban arrivati.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza globalban status`
- **Modulo da accendere:** Ban Globale (`/admin-bot setup attiva`)

### /admin-sicurezza globalban controlla

**Da quanti server della rete questo utente è stato bannato dalla Spam Trap.**

In quanti server della rete una persona è stata presa. Dice solo il numero, mai quali.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza globalban controlla utente:@Luca`
- **Modulo da accendere:** Ban Globale (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | L'utente da controllare (anche se non è nel server) (membro) |  |

**Quando dice di no, o avvisa:**

- Solo i server che partecipano alla rete possono consultarla: `/admin-sicurezza globalban enable`.

### /admin-sicurezza globalban disable

**Abbandona la rete di ban globali.**

Esce dalla rete.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza globalban disable`
- **Modulo da accendere:** Ban Globale (`/admin-bot setup attiva`)

## Rete di protezione

Diversa dalla precedente: riguarda i ban **gravi decisi da persone** e gli account rubati.

### /admin-sicurezza rete impostazioni

**Rete di protezione: avvisi dagli altri server e timeout di sicurezza.**

Se ricevere gli avvisi degli altri server, in quale canale, se mostrare il nome del tuo, e quante ore di timeout dare a un account rubato.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza rete impostazioni ricezione:True canale:#sicurezza`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ricezione` | no | Ricevere gli avvisi sugli utenti sanzionati in altri server (di base sì) (sì o no) |  |
| `canale` | no | Canale dove arrivano gli avvisi (senza: messaggio privato al proprietario) (canale) | tipo: testo, annunci |
| `togli_canale` | no | Torna al messaggio privato al proprietario (sì o no) |  |
| `mostra_origine` | no | Far vedere il nome di questo server negli avvisi che partono da qui (di base no) (sì o no) |  |
| `timeout_ore` | no | Ore di timeout per un account compromesso (da 1 a 672, di base 24) (numero intero) | da 1 a 672 |

**Quando dice di no, o avvisa:**

- Il ban non è riuscito. Controlla i miei permessi.

### /admin-sicurezza rete ban

**Rete facoltativa dei ban: aderisci, scegli proposta o automatico, annulla.**

Entra o esci dalla rete dei ban. Con **Solo proposta** decidi tu con un tasto; con **automatico** il ban si applica da solo. `annulla` toglie quello arrivato dalla rete.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza rete ban aderisce:True modo:Solo proposta con tasto`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `aderisce` | no | Entrare (sì) o uscire (no) dalla rete dei ban (sì o no) |  |
| `modo` | no | Cosa fare quando un server aderente banna per un motivo grave (testo) | scegli tra: Solo proposta con tasto, Ban automatico |
| `annulla` | no | Toglie il ban messo dalla rete a questo utente (membro) |  |

### /admin-sicurezza rete timeout-togli

**Toglie il timeout messo dalla rete per un account compromesso.**

Quando una persona ha recuperato il suo account, le toglie il timeout messo dalla rete.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza rete timeout-togli utente:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | L'utente a cui togliere il timeout (membro) |  |

**Quando dice di no, o avvisa:**

- Solo il proprietario del server o del bot può farlo (per i ban basta il permesso di bannare).
