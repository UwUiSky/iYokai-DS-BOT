<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-messages-tag.md)

# /admin-messaggi-tag

I **tag** sono i comandi personalizzati del server: scrivi `regole`, il bot risponde col testo che hai scelto. Si usano con `/utility-server tag usa` o con `!nome` in chat.

16 comandi · Categoria: [Messaggi, benvenuti, inviti e automazioni](Comandi-Messaggi.md) · Guida: [Messaggi e automazioni](Messaggi-e-automazioni.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Creare e cambiare](#creare-e-cambiare)**

- [`/admin-messaggi-tag crea`](#admin-messaggi-tag-crea): Crea un comando personalizzato.
- [`/admin-messaggi-tag modifica`](#admin-messaggi-tag-modifica): Cambia un comando personalizzato.
- [`/admin-messaggi-tag elenco`](#admin-messaggi-tag-elenco): Mostra i comandi personalizzati del server.
- [`/admin-messaggi-tag info`](#admin-messaggi-tag-info): Scheda di un tag: autore, usi, nomi alternativi e testo grezzo.
- [`/admin-messaggi-tag elimina`](#admin-messaggi-tag-elimina): Elimina un comando personalizzato.

**[Rendere un tag più ricco](#rendere-un-tag-più-ricco)**

- [`/admin-messaggi-tag risposte`](#admin-messaggi-tag-risposte): Dai a un tag fino a 5 risposte, ognuna con il suo peso.
- [`/admin-messaggi-tag azioni`](#admin-messaggi-tag-azioni): Azioni sicure di un tag: ruolo, messaggio, reazione (fino a 3).
- [`/admin-messaggi-tag alias`](#admin-messaggi-tag-alias): Nomi alternativi di un tag (al massimo 3).
- [`/admin-messaggi-tag opzioni`](#admin-messaggi-tag-opzioni): Come si comporta un tag: permesso, bersaglio, dove risponde.

**[Chi può usarli e dove](#chi-può-usarli-e-dove)**

- [`/admin-messaggi-tag divieti`](#admin-messaggi-tag-divieti): Vieta un tag a un ruolo, un canale o un utente (al massimo 10 per elenco).
- [`/admin-messaggi-tag gruppi`](#admin-messaggi-tag-gruppi): Regole per gruppo di tag: un solo canale e/o un ruolo richiesto.
- [`/admin-messaggi-tag creatori`](#admin-messaggi-tag-creatori): Scegli il ruolo di chi può creare tag propri con /utility-server tag crea.
- [`/admin-messaggi-tag prefisso`](#admin-messaggi-tag-prefisso): Aggiunge un prefisso a «!» per usare i comandi scrivendo nel canale.

**[Tanti tag insieme](#tanti-tag-insieme)**

- [`/admin-messaggi-tag sostituisci`](#admin-messaggi-tag-sostituisci): Cambia un testo in tutti i tag, dopo l'anteprima.
- [`/admin-messaggi-tag esporta`](#admin-messaggi-tag-esporta): Esporta i tag del server in un codice o in un file.
- [`/admin-messaggi-tag importa`](#admin-messaggi-tag-importa): Importa tag da un codice o da un file JSON.

## Creare e cambiare

### /admin-messaggi-tag crea

**Crea un comando personalizzato.**

Un comando nuovo. Può anche dare o togliere un ruolo a chi lo usa.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi-tag crea nome:regole testo:Ciao {user}, le regole sono in #regole`
- **Esempio:** `/admin-messaggi-tag crea nome:notifiche testo:Fatto! ruolo:@Notifiche azione:alterna`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome (lettere minuscole, cifre, - e _; massimo 32) (testo) | da 1 a 32 caratteri |
| `testo` | sì | La risposta. Segnaposto: {user} {username} {server} {channel} {args} (testo) | da 1 a 4000 caratteri |
| `come_embed` | no | Mandare la risposta come embed? (sì o no) |  |
| `ruolo` | no | Ruolo da dare o togliere a chi lo usa (ruolo) |  |
| `azione` | no | Cosa fare col ruolo (testo) | scegli tra: nessuna, dai il ruolo, togli il ruolo, alterna |
| `pausa_secondi` | no | Pausa tra un uso e l'altro, per ogni utente (numero intero) | da 0 a 3600 |

**Quando dice di no, o avvisa:**

- Il nome può avere solo lettere minuscole (a-z), cifre, - e _, senza spazi.
- Ruolo e azione vanno insieme: scegli un ruolo e un'azione, oppure nessuno dei due.

### /admin-messaggi-tag modifica

**Cambia un comando personalizzato.**

Cambia testo, ruolo o pausa.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi-tag modifica nome:regole testo:Leggi #regole prima di scrivere`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il comando da cambiare (testo) | da 1 a 32 caratteri |
| `testo` | no | Nuova risposta (testo) | da 1 a 4000 caratteri |
| `come_embed` | no | Mandare la risposta come embed? (sì o no) |  |
| `ruolo` | no | Nuovo ruolo (serve anche l'azione) (ruolo) |  |
| `azione` | no | Cosa fare col ruolo ("nessuna" toglie il ruolo dal comando) (testo) | scegli tra: nessuna, dai il ruolo, togli il ruolo, alterna |
| `pausa_secondi` | no | Nuova pausa tra un uso e l'altro (numero intero) | da 0 a 3600 |
| `in_coda` | no | Testo da aggiungere in fondo alla risposta, senza riscriverla (testo) | da 1 a 4000 caratteri |

**Quando dice di no, o avvisa:**

- Scegli: o il testo nuovo o il testo da aggiungere in coda, non tutti e due.
- Non hai indicato nulla da cambiare.
- Se scegli un ruolo, scegli anche l'azione.
- Non ho aggiunto il testo: il comando non esiste o la risposta supererebbe … caratteri.
- Ruolo e azione vanno insieme: scegli un ruolo e un'azione, oppure nessuno dei due.

### /admin-messaggi-tag elenco

**Mostra i comandi personalizzati del server.**

Tutti i tag del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi-tag elenco`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

### /admin-messaggi-tag info

**Scheda di un tag: autore, usi, nomi alternativi e testo grezzo.**

Chi l'ha fatto, quante volte è stato usato, il testo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi-tag info nome:regole grezzo:True`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il tag (testo) | da 1 a 32 caratteri |
| `grezzo` | no | Mostra anche il testo così com'è, senza segnaposto risolti (sì o no) |  |

### /admin-messaggi-tag elimina

**Elimina un comando personalizzato.**

Lo cancella.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi-tag elimina nome:regole`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il comando da eliminare (testo) | da 1 a 32 caratteri |

## Rendere un tag più ricco

### /admin-messaggi-tag risposte

**Dai a un tag fino a 5 risposte, ognuna con il suo peso.**

Fino a 5 risposte diverse: ne esce una a caso, le più «pesanti» più spesso.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi-tag risposte nome:saluto`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il tag da cambiare (testo) | da 1 a 32 caratteri |

**Quando dice di no, o avvisa:**

- Non c'è un tag con questo nome.

### /admin-messaggi-tag azioni

**Azioni sicure di un tag: ruolo, messaggio, reazione (fino a 3).**

Fino a 3 azioni: dare o togliere un ruolo, mandare un messaggio, mettere una reazione. **Mai** ban, espulsioni o altro di moderazione.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi-tag azioni nome:saluto operazione:aggiungi tipo:reazione emoji:👋`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il tag (testo) | da 1 a 32 caratteri |
| `operazione` | sì | Che cosa fare (testo) | scegli tra: elenco, aggiungi, togli |
| `tipo` | no | Il tipo di azione (per «aggiungi») (testo) | scegli tra: dai ruolo, togli ruolo, reazione, messaggio |
| `ruolo` | no | Il ruolo (dai o togli: lo riceve chi usa il tag) (ruolo) |  |
| `canale` | no | Il canale (per «messaggio») (canale) | tipo: testo, annunci |
| `testo` | no | Il testo del messaggio (massimo 200, senza menzioni) (testo) | da 1 a 200 caratteri |
| `emoji` | no | L'emoji (per «reazione»: sul messaggio che usa il tag) (testo) | da 1 a 64 caratteri |
| `numero` | no | Il numero dell'azione da togliere (lo vedi con «elenco») (numero intero) | da 1 a 3 |

**Quando dice di no, o avvisa:**

- Non c'è un tag con questo nome.
- Il tag non ha azioni.
- Azione non valida: …

### /admin-messaggi-tag alias

**Nomi alternativi di un tag (al massimo 3).**

Altri nomi per lo stesso tag, fino a 3.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi-tag alias nome:regole azione:aggiungi alias:rules`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il tag (testo) | da 1 a 32 caratteri |
| `azione` | sì | Cosa fare (testo) | scegli tra: aggiungi, togli, elenco |
| `alias` | no | Il nome alternativo (serve per aggiungi e togli) (testo) | da 1 a 32 caratteri |

**Quando dice di no, o avvisa:**

- Nomi alternativi di `…`: …
- Il nome può avere solo lettere minuscole (a-z), cifre, - e _, senza spazi.

### /admin-messaggi-tag opzioni

**Come si comporta un tag: permesso, bersaglio, dove risponde.**

Dove risponde, chi serve per usarlo, se cancellare il messaggio di chi lo chiama, dopo quanto sparisce la risposta. Cambia solo ciò che scrivi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi-tag opzioni nome:regole permesso:serve: gestire i messaggi`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il tag da cambiare (testo) | da 1 a 32 caratteri |
| `permesso` | no | Il permesso Discord che serve per usarlo (testo) | scegli tra: nessuno, serve: gestire i messaggi, serve: gestire i canali, serve: gestire i ruoli, serve: gestire il server, serve: gestire i thread, serve: gestire i nickname, serve: mettere in timeout, serve: espellere, serve: bannare, serve: essere amministratore |
| `bersaglio` | no | Il tag chiede un membro (segnaposto {bersaglio}) (sì o no) |  |
| `cancella_innesco` | no | Col prefisso, cancella il messaggio che lo ha chiamato (sì o no) |  |
| `invio` | no | Dove va la risposta (testo) | scegli tra: nel canale dove si usa, in privato a chi lo usa, in un altro canale |
| `canale` | no | Il canale, se la risposta va in un altro canale (canale) | tipo: testo, annunci |
| `solo_nsfw` | no | Si usa solo nei canali per adulti (sì o no) |  |
| `reazioni` | no | Fino a 5 emoji che il bot mette alla risposta (vuoto: nessuna) (testo) | da 0 a 200 caratteri |
| `si_cancella_dopo` | no | La risposta sparisce dopo tanti secondi (da 5 a 3600; 0: resta) (numero intero) | da 0 a 3600 |
| `cancella_messaggi` | no | Prima di rispondere cancella gli ultimi N messaggi (0: nessuno; non oltre 14 giorni) (numero intero) | da 0 a 100 |
| `anche_modificati` | no | Scatta anche se il messaggio viene modificato in un comando (sì o no) |  |
| `gruppo` | no | Il gruppo del tag, con le sue regole di canale e ruolo (vuoto: nessuno) (testo) | da 0 a 32 caratteri |
| `ambito_pausa` | no | Chi aspetta tra un uso e l'altro: ogni utente, ogni canale o tutto il server (testo) | scegli tra: ogni utente, ogni canale, tutto il server |
| `embed` | no | Un embed salvato (/admin-messaggi) da mandare con la risposta (vuoto: nessuno) (testo) | da 0 a 32 caratteri |

**Quando dice di no, o avvisa:**

- Non c'è un tag con questo nome.
- Non hai cambiato nessuna opzione.
- Scrivi al massimo 5 emoji, separate da spazi (di Unicode, o personalizzate di questo server).
- La risposta può sparire dopo almeno … secondi.
- Il nome del gruppo ha da 1 a 32 lettere, cifre, - o _.
- Non c'è un embed salvato con quel nome.
- Per rispondere in un altro canale scegli anche il canale.
- Nel canale scelto il bot, o tu, non potete scrivere.

## Chi può usarli e dove

### /admin-messaggi-tag divieti

**Vieta un tag a un ruolo, un canale o un utente (al massimo 10 per elenco).**

Vieta un tag a un ruolo, un canale o una persona. Senza scegliere niente mostra i divieti.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi-tag divieti nome:regole canale:#generale`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il tag (testo) | da 1 a 32 caratteri |
| `ruolo` | no | Ruolo a cui è vietato (ruolo) |  |
| `canale` | no | Canale dove è vietato (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |
| `utente` | no | Utente a cui è vietato (membro) |  |
| `togli` | no | Toglie il divieto invece di metterlo (senza scelte: mostra gli elenchi) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Divieti di `…` Ruoli: … Canali: … Utenti: …

### /admin-messaggi-tag gruppi

**Regole per gruppo di tag: un solo canale e/o un ruolo richiesto.**

Una regola per tanti tag insieme: «quelli dei giochi solo in #giochi».

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi-tag gruppi azione:imposta o cambia gruppo:giochi canale:#giochi`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: imposta o cambia, togli, elenco |
| `gruppo` | no | Il nome del gruppo (lo dai ai tag con /admin-messaggi-tag opzioni) (testo) | da 1 a 32 caratteri |
| `canale` | no | I tag del gruppo si usano solo qui (canale) | tipo: testo, annunci |
| `ruolo` | no | I tag del gruppo si usano solo con questo ruolo (ruolo) |  |

**Quando dice di no, o avvisa:**

- Nessun gruppo.

### /admin-messaggi-tag creatori

**Scegli il ruolo di chi può creare tag propri con /utility-server tag crea.**

Un ruolo che può crearsi tag propri, senza essere staff.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi-tag creatori ruolo:@Fedelissimo`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | no | Il ruolo (vuoto: nessuno, solo lo staff crea tag) (ruolo) |  |

### /admin-messaggi-tag prefisso

**Aggiunge un prefisso a «!» per usare i comandi scrivendo nel canale.**

Un simbolo in più oltre a `!`.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi-tag prefisso simbolo://`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `simbolo` | no | Il prefisso in più, 1-5 simboli (es. //) — vuoto = toglilo (resta «!») (testo) | da 0 a 5 caratteri |

**Quando dice di no, o avvisa:**

- Prefisso in più tolto: i comandi si usano con `!nome` o con `/utility-server tag usa`.

## Tanti tag insieme

### /admin-messaggi-tag sostituisci

**Cambia un testo in tutti i tag, dopo l'anteprima.**

Cambia una parola in tutti i tag. Prima mostra dove, poi chiede conferma.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi-tag sostituisci da:vecchio-sito.it a:nuovo-sito.it`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `da` | sì | Il testo da cercare (maiuscole contano) (testo) | da 1 a 200 caratteri |
| `a` | no | Il testo nuovo (vuoto: lo toglie) (testo) | da 0 a 200 caratteri |

### /admin-messaggi-tag esporta

**Esporta i tag del server in un codice o in un file.**

Li mette in un file, o in un codice da dare a un altro server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi-tag esporta formato:codice (vale 7 giorni)`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `formato` | sì | Un codice da dare a chi importa, o un file JSON (testo) | scegli tra: codice (vale 7 giorni), file JSON |

**Quando dice di no, o avvisa:**

- Questo server non ha tag.
- Ecco i … tag in un file.

### /admin-messaggi-tag importa

**Importa tag da un codice o da un file JSON.**

Li prende da un codice o da un file. Quelli con un nome già usato si saltano.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi-tag importa codice:AB12CD34`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | no | Il codice dato da /admin-messaggi-tag esporta (testo) | da 6 a 16 caratteri |
| `file` | no | Oppure un file JSON esportato (1 MiB) (file) |  |

**Quando dice di no, o avvisa:**

- Quel codice non esiste o è scaduto.
