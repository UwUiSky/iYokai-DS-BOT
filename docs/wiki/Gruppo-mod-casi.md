<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-mod-cases.md)

# /mod-casi

La memoria dello staff: ogni sanzione ha un numero, un motivo e un autore. Da qui si legge lo storico, si corregge un errore, si aggiungono prove e note. Le note non le vede mai la persona interessata.

32 comandi · Categoria: [Moderazione](Comandi-Moderazione.md) · Guida: [Moderazione](Moderazione.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Conoscere una persona](#conoscere-una-persona)**

- [`/mod-casi scheda`](#mod-casi-scheda): La scheda di un utente: date, casi, note e rischio (anche fuori dal server).
- [`/mod-casi rischio`](#mod-casi-rischio): Punteggio di rischio di un membro, con i motivi. Solo un aiuto per decidere.
- [`/mod-casi nomi`](#mod-casi-nomi): Mostra i nomi e i soprannomi che un membro ha avuto.
- [`/mod-casi membri`](#mod-casi-membri): Cerca tra i membri del server con dei filtri.
- [`/mod-casi invito`](#mod-casi-invito): Mostra cosa c'è dietro un invito: server, canale, chi l'ha creato.

**[I casi](#i-casi)**

- [`/mod-casi caso vedi`](#mod-casi-caso-vedi): Mostra i dettagli di un singolo caso.
- [`/mod-casi caso storico`](#mod-casi-caso-storico): Mostra lo storico casi di un membro.
- [`/mod-casi caso attive`](#mod-casi-caso-attive): Sanzioni ancora in corso: tempban, timeout, mute, lock a tempo.
- [`/mod-casi caso motivo`](#mod-casi-caso-motivo): Cambia il motivo di un caso già registrato.
- [`/mod-casi caso durata`](#mod-casi-caso-durata): Cambia la durata di un tempban, di un timeout o di un mute ancora in corso.
- [`/mod-casi caso prova`](#mod-casi-caso-prova): Allega una prova (immagine, PDF o TXT) a un caso; senza file mostra quelle già allegate.
- [`/mod-casi caso chat`](#mod-casi-caso-chat): Manda il registro degli ultimi messaggi del canale salvato con un caso.
- [`/mod-casi caso registra`](#mod-casi-caso-registra): Registra un caso senza eseguire l'azione (sanzione data fuori dal bot).
- [`/mod-casi caso nascondi`](#mod-casi-caso-nascondi): Nasconde un caso (non conta in classifiche e avvisi) o lo riattiva.
- [`/mod-casi caso elimina`](#mod-casi-caso-elimina): Elimina un caso (serve «Gestire il server»).
- [`/mod-casi caso esporta`](#mod-casi-caso-esporta): Manda in un file di testo i casi e le note di un membro.
- [`/mod-casi caso classifica-staff`](#mod-casi-caso-classifica-staff): Classifica dei moderatori per numero di azioni, o casi di uno solo.
- [`/mod-casi carico`](#mod-casi-carico): Carico dello staff e turni proposti. Solo amministratori, mai pubblico.

**[Avvisi accumulati](#avvisi-accumulati)**

- [`/mod-casi avvisi elenco`](#mod-casi-avvisi-elenco): Tutti i warn attivi del server, a pagine.
- [`/mod-casi avvisi classifica`](#mod-casi-avvisi-classifica): I membri con più warn attivi.
- [`/mod-casi avvisi togli`](#mod-casi-avvisi-togli): Toglie un singolo warn (per numero di caso).
- [`/mod-casi avvisi azzera`](#mod-casi-avvisi-azzera): Toglie tutti i warn attivi di un membro (serve «Gestire il server»).
- [`/mod-casi avvisi azzera-tutti`](#mod-casi-avvisi-azzera-tutti): Toglie i warn attivi di tutto il server (serve «Gestire il server»).

**[Note dello staff](#note-dello-staff)**

- [`/mod-casi nota aggiungi`](#mod-casi-nota-aggiungi): Aggiunge una nota su un utente.
- [`/mod-casi nota elenca`](#mod-casi-nota-elenca): Elenca le note su un utente.
- [`/mod-casi nota modifica`](#mod-casi-nota-modifica): Cambia il testo di una nota.
- [`/mod-casi nota rimuovi`](#mod-casi-nota-rimuovi): Toglie una nota (il numero è nell'elenco delle note).
- [`/mod-casi nota svuota`](#mod-casi-nota-svuota): Cancella tutte le note di un membro (serve «Gestire il server»).

**[Motivi pronti](#motivi-pronti)**

- [`/mod-casi motivi aggiungi`](#mod-casi-motivi-aggiungi): Aggiunge un motivo pronto, da richiamare nel campo «motivo» (serve «Gestire il server»).
- [`/mod-casi motivi modifica`](#mod-casi-motivi-modifica): Cambia testo, severità o sanzione di un motivo pronto (serve «Gestire il server»).
- [`/mod-casi motivi elenco`](#mod-casi-motivi-elenco): Mostra i motivi pronti del server.
- [`/mod-casi motivi togli`](#mod-casi-motivi-togli): Toglie un motivo pronto (serve «Gestire il server»).

## Conoscere una persona

### /mod-casi scheda

**La scheda di un utente: date, casi, note e rischio (anche fuori dal server).**

Tutto in una schermata: quando è nata l'iscrizione, quando è entrata, casi, note e rischio. Funziona anche con l'ID di chi non è più nel server. È la stessa del menu col tasto destro «Scheda moderazione».

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-casi scheda utente:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | L'utente, anche se non è nel server (membro) |  |

### /mod-casi rischio

**Punteggio di rischio di un membro, con i motivi. Solo un aiuto per decidere.**

Un punteggio con i motivi scritti accanto (account nuovo, avvisi recenti…). **Aiuta a decidere e basta**: il bot non punisce nessuno per il punteggio.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi rischio member:@utente`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro da valutare (membro) |  |

### /mod-casi nomi

**Mostra i nomi e i soprannomi che un membro ha avuto.**

I nomi e i soprannomi usati negli ultimi 90 giorni. Bisogna averlo acceso prima con `/mod-sanzioni opzioni memoria nomi:True`.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi nomi utente:@utente`
- **Modulo da accendere:** Moderazione — Azioni base (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | Di chi (anche fuori dal server) (membro) |  |

**Quando dice di no, o avvisa:**

- Lo storico dei nomi è spento: si accende con `/mod-sanzioni opzioni memoria`.
- Nessun cambio di nome registrato per questa persona.

### /mod-casi membri

**Cerca tra i membri del server con dei filtri.**

Cerca tra i membri con più filtri insieme: nome, ruolo, in vocale o no, bot, data d'ingresso, età dell'account. Con `esporta:True` ti dà anche un file CSV.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-casi membri account_piu_giovane_di:7d`
- **Esempio:** `/mod-casi membri ruolo:@Membro in_vocale:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | no | Parte del nome, oppure re:espressione per un'espressione regolare (testo) | da 1 a 105 caratteri |
| `ruolo` | no | Solo chi ha questo ruolo (ruolo) |  |
| `in_vocale` | no | Solo chi è (o non è) in un canale vocale (sì o no) |  |
| `bot` | no | Solo bot (sì) o solo persone (no) (sì o no) |  |
| `entrato_dopo` | no | Entrati dopo questa data (AAAA-MM-GG) (testo) | da 8 a 10 caratteri |
| `account_piu_giovane_di` | no | Account creati da meno di questo tempo, es. 7d, 12h (testo) | da 2 a 12 caratteri |
| `esporta` | no | Manda anche un file CSV con tutti i risultati (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun membro corrisponde ai filtri.
- Un filtro non è valido: la data va scritta AAAA-MM-GG, il tempo come 7d o 12h.

### /mod-casi invito

**Mostra cosa c'è dietro un invito: server, canale, chi l'ha creato.**

Prima di cliccare un link d'invito sospetto, guarda qui: dice a quale server porta, in che canale e chi l'ha creato.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-casi invito codice:discord.gg/abc123`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | sì | Il codice o il link dell'invito (testo) | da 2 a 120 caratteri |

**Quando dice di no, o avvisa:**

- Questo non sembra un codice o un link di invito.
- Questo invito non esiste o è scaduto.
- Discord non risponde per questo invito. Riprova tra poco.

## I casi

### /mod-casi caso vedi

**Mostra i dettagli di un singolo caso.**

Tutto su un caso: chi, a chi, quando, perché, quanto dura, prove.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-casi caso vedi case_number:42`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `case_number` | sì | Il numero del caso da visualizzare (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Nessun caso #… trovato su questo server.

### /mod-casi caso storico

**Mostra lo storico casi di un membro.**

Tutti i casi di una persona dal più recente, anche di un tipo solo.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-casi caso storico member:@Luca`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro di cui vedere lo storico (membro) |  |
| `tipo` | no | Mostra solo un tipo di caso (warn, ban, kick...) (testo) | scegli tra: Warn, Kick, Ban, Tempban, Softban, Timeout, Mute (ruolo), Isolamento |

**Quando dice di no, o avvisa:**

- Nessun caso registrato per ….

### /mod-casi caso attive

**Sanzioni ancora in corso: tempban, timeout, mute, lock a tempo.**

Le sanzioni che stanno ancora correndo, con l'ora di fine: tempban, timeout, mute e canali bloccati a tempo.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi caso attive`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

### /mod-casi caso motivo

**Cambia il motivo di un caso già registrato.**

Corregge il motivo. Utile quando hai punito in fretta e vuoi scriverlo bene dopo.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-casi caso motivo case_number:42 reason:spam di link a un altro server`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `case_number` | sì | Il numero del caso (numero intero) | da 1 a 2147483647 |
| `reason` | sì | Il nuovo motivo (anche un motivo pronto) (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- Nessun caso #… trovato su questo server.
- Il motivo deve avere almeno 3 caratteri significativi.
- In questo server il motivo è obbligatorio.

### /mod-casi caso durata

**Cambia la durata di un tempban, di un timeout o di un mute ancora in corso.**

Allunga o accorcia un tempban, un timeout o un mute **ancora in corso**. La nuova durata parte da adesso.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-casi caso durata case_number:42 durata:2d`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `case_number` | sì | Il numero del caso (numero intero) | da 1 a 2147483647 |
| `durata` | sì | La nuova durata, contata da adesso (es. 2h, 7d) (testo) | da 2 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Nessun caso #… trovato su questo server.
- Per cambiare questa durata ti serve lo stesso permesso della sanzione (bannare, timeout o gestire i ruoli).
- Il membro non è nel server: il timeout non si può cambiare.
- Non sono riuscito a cambiare la durata: controlla i miei permessi e la posizione del mio ruolo.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-casi caso prova

**Allega una prova (immagine, PDF o TXT) a un caso; senza file mostra quelle già allegate.**

Allega un'immagine, un PDF o un TXT (fino a 10 MB, al massimo 5 per caso). Senza file mostra le prove che ci sono; PDF e TXT si scaricano solo dal pannello web.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-casi caso prova numero:42 file:(file)`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero del caso (numero intero) | da 1 a 2147483647 |
| `file` | no | La prova: immagine, PDF o TXT fino a 10 MiB (al massimo 5 per caso) (file) |  |

**Quando dice di no, o avvisa:**

- Nessun caso #… trovato su questo server.
- Il caso #… non ha prove.

### /mod-casi caso chat

**Manda il registro degli ultimi messaggi del canale salvato con un caso.**

Gli ultimi messaggi del canale nel momento della sanzione, come file visibile solo a te. Vale se il registro della chat era acceso (`/mod-sanzioni opzioni memoria`).

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi caso chat numero:10`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero del caso (numero intero) | da 1 a 2147483647 |
| `archivio` | no | Sì: l'archivio dei messaggi dell'utente (3 giorni) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Per questo caso non c'è un registro della chat (spento, scaduto dopo 30 giorni o caso senza canale).
- Per questo caso non c'è un archivio dei messaggi (nessun messaggio cancellato o modificato dall'utente nei 3 giorni prima).

### /mod-casi caso registra

**Registra un caso senza eseguire l'azione (sanzione data fuori dal bot).**

Scrive un caso **senza fare niente** alla persona: per sanzioni date a voce, con un altro bot o prima di avere iYokai. Con `a_nome_di` lo attribuisci al moderatore che l'ha decisa.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-casi caso registra utente:@Luca tipo:Warn reason:richiamo fatto a voce`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | L'utente sanzionato (anche fuori dal server) (membro) |  |
| `tipo` | sì | Che sanzione è stata data (testo) | scegli tra: Warn, Kick, Ban, Tempban, Softban, Timeout, Mute (ruolo), Isolamento |
| `reason` | sì | Motivo della sanzione (testo) | da 3 a 512 caratteri |
| `a_nome_di` | no | Il moderatore che l'ha data, se non sei tu (serve «Gestire il server») (membro) |  |

**Quando dice di no, o avvisa:**

- Il motivo deve avere almeno 3 caratteri significativi.
- Non riesco a verificare i tuoi permessi in questo server.

### /mod-casi caso nascondi

**Nasconde un caso (non conta in classifiche e avvisi) o lo riattiva.**

Il caso resta, ma non conta più in avvisi e classifiche. Con `nascosto:False` torna a contare. È la scelta giusta per un errore, meglio di eliminarlo.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi caso nascondi case_number:42`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `case_number` | sì | Il numero del caso (numero intero) | da 1 a 2147483647 |
| `nascosto` | no | Sì per nascondere, no per riattivare (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessun caso #… trovato su questo server.

### /mod-casi caso elimina

**Elimina un caso (serve «Gestire il server»).**

Cancella il caso per sempre.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi caso elimina case_number:42`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `case_number` | sì | Il numero del caso da eliminare (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Nessun caso #… trovato su questo server.

### /mod-casi caso esporta

**Manda in un file di testo i casi e le note di un membro.**

Un file di testo con casi e note di una persona, per esempio per discuterne tra staff.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi caso esporta utente:@utente`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | Il membro (anche se ha lasciato il server) (membro) |  |

**Quando dice di no, o avvisa:**

- Questo utente non ha casi né note.

### /mod-casi caso classifica-staff

**Classifica dei moderatori per numero di azioni, o casi di uno solo.**

Quante azioni ha fatto ogni moderatore, a 7, 30 e 90 giorni. Con `moderatore` si vede il dettaglio di uno solo.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi caso classifica-staff`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `moderatore` | no | Se indicato, mostra i suoi ultimi casi invece della classifica (membro) |  |
| `tipo` | no | Con un moderatore: solo questo tipo di caso (testo) | scegli tra: Warn, Kick, Ban, Tempban, Softban, Timeout, Mute (ruolo), Isolamento |

**Quando dice di no, o avvisa:**

- Nessun caso fatto da ….
- Ancora nessun caso registrato.

### /mod-casi carico

**Carico dello staff e turni proposti. Solo amministratori, mai pubblico.**

Come è distribuito il lavoro tra lo staff e quali turni converrebbero, guardando gli ultimi giorni. Lo vedono solo gli amministratori e non è una classifica.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/mod-casi carico giorni:30`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `giorni` | no | Quanti giorni guardare, da 1 a 90 (di base 30) (numero intero) | da 1 a 90 |

## Avvisi accumulati

### /mod-casi avvisi elenco

**Tutti i warn attivi del server, a pagine.**

Tutti gli avvisi che contano ancora, di tutto il server, a pagine.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi avvisi elenco`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessun warn attivo sul server.

### /mod-casi avvisi classifica

**I membri con più warn attivi.**

Chi ne ha di più. Utile per capire dove intervenire.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi avvisi classifica`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessun warn attivo sul server.

### /mod-casi avvisi togli

**Toglie un singolo warn (per numero di caso).**

Ne toglie uno solo, con il numero del caso.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-casi avvisi togli case_number:42`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `case_number` | sì | Il numero del caso di tipo warn (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Il caso #… non esiste o non è un warn.
- Non puoi togliere i warn dati a te stesso: chiedi a un altro moderatore.
- Questo warn è già stato tolto.

### /mod-casi avvisi azzera

**Toglie tutti i warn attivi di un membro (serve «Gestire il server»).**

Toglie tutti quelli di una persona: per ripartire da zero dopo un periodo buono.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi avvisi azzera member:@utente`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro a cui azzerare i warn (membro) |  |

### /mod-casi avvisi azzera-tutti

**Toglie i warn attivi di tutto il server (serve «Gestire il server»).**

Toglie quelli di **tutto il server**. Per sicurezza devi scrivere quanti sono adesso: il numero è in `/mod-casi avvisi elenco`.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-casi avvisi azzera-tutti conferma:37`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `conferma` | sì | Scrivi quanti warn attivi ha il server adesso (lo vedi con /mod-casi avvisi elenco) (numero intero) | da 0 a 2147483647 |

**Quando dice di no, o avvisa:**

- Il numero non è giusto: il server ha … warn attivi. Riscrivilo per confermare.

## Note dello staff

Appunti privati: «ne abbiamo parlato, è tranquillo», «attenzione, account doppio di…».

### /mod-casi nota aggiungi

**Aggiunge una nota su un utente.**

Scrive una nota, anche con un file.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-casi nota aggiungi member:@Luca note:ha chiarito in vocale, tutto ok`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro a cui aggiungere la nota (membro) |  |
| `note` | sì | Testo della nota (testo) | da 1 a 1000 caratteri |
| `file` | no | Una prova: immagine, PDF o TXT fino a 10 MiB (file) |  |

### /mod-casi nota elenca

**Elenca le note su un utente.**

Le note di una persona, con il numero di ognuna.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi nota elenca member:@utente`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro di cui vedere le note (membro) |  |

**Quando dice di no, o avvisa:**

- Nessuna nota per ….

### /mod-casi nota modifica

**Cambia il testo di una nota.**

Cambia il testo di una nota, con il numero preso dall'elenco.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi nota modifica nota_id:10 note:testo`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nota_id` | sì | Il numero della nota (numero intero) | da 1 a 2147483647 |
| `note` | sì | Il nuovo testo (testo) | da 1 a 1000 caratteri |

**Quando dice di no, o avvisa:**

- Nessuna nota #… su questo server.

### /mod-casi nota rimuovi

**Toglie una nota (il numero è nell'elenco delle note).**

Toglie una nota sola.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi nota rimuovi nota_id:10`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nota_id` | sì | Il numero della nota (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Nessuna nota #… su questo server.

### /mod-casi nota svuota

**Cancella tutte le note di un membro (serve «Gestire il server»).**

Le toglie tutte a quella persona.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi nota svuota member:@utente`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | Il membro di cui cancellare le note (membro) |  |

## Motivi pronti

Si scrivono una volta e compaiono come suggerimento nel campo «motivo» di ogni comando. Ogni motivo può proporre la sua sanzione, da dare con `/mod-sanzioni applica`.

### /mod-casi motivi aggiungi

**Aggiunge un motivo pronto, da richiamare nel campo «motivo» (serve «Gestire il server»).**

Nome breve, testo completo, quanto è grave e, se vuoi, la sanzione consigliata.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Esempio:** `/mod-casi motivi aggiungi nome:spam testo:Spam o pubblicità non richiesta severita:Media azione:Timeout durata:1h`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Nome breve del motivo (fino a 32 caratteri) (testo) | da 1 a 32 caratteri |
| `testo` | sì | Il testo del motivo (da 3 a 512 caratteri) (testo) | da 3 a 512 caratteri |
| `severita` | no | Quanto è grave (D68) (testo) | scegli tra: Lieve, Media, Grave, Gravissima |
| `azione` | no | La sanzione che il bot propone (testo) | scegli tra: Avviso (warn), Timeout, Espulsione (kick), Ban |
| `durata` | no | Durata del timeout proposto, es. 1h, 24h, 7d (max 28 giorni) (testo) | da 1 a 20 caratteri |

### /mod-casi motivi modifica

**Cambia testo, severità o sanzione di un motivo pronto (serve «Gestire il server»).**

Cambia solo le parti che scrivi; il resto rimane.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi motivi modifica nome:testo`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il motivo da cambiare (testo) | da 1 a 32 caratteri |
| `testo` | no | Il nuovo testo (da 3 a 512 caratteri) (testo) | da 3 a 512 caratteri |
| `severita` | no | La nuova severità (testo) | scegli tra: Lieve, Media, Grave, Gravissima |
| `azione` | no | La nuova sanzione proposta (testo) | scegli tra: Avviso (warn), Timeout, Espulsione (kick), Ban |
| `durata` | no | Nuova durata del timeout, es. 1h, 24h, 7d (max 28 giorni) (testo) | da 1 a 20 caratteri |

### /mod-casi motivi elenco

**Mostra i motivi pronti del server.**

Tutti i motivi pronti del server, con la sanzione che propongono.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi motivi elenco`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessun motivo pronto. Aggiungine uno con `/mod-casi motivi aggiungi`.

### /mod-casi motivi togli

**Toglie un motivo pronto (serve «Gestire il server»).**

Lo toglie dai suggerimenti. I casi già scritti con quel motivo non cambiano.

- **Chi:** chi ha il permesso «Mettere in timeout i membri» o il ruolo mod del bot
- **Dove:** nel server
- **Si scrive:** `/mod-casi motivi togli nome:testo`
- **Modulo da accendere:** Moderazione — Case System avanzato (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome del motivo da togliere (testo) | da 1 a 32 caratteri |
