<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-messages.md)

# /admin-messaggi

Tutto ciò che il bot scrive al posto tuo: messaggi, riquadri colorati (embed), messaggi programmati e messaggi che restano sempre in fondo al canale.

18 comandi · Categoria: [Messaggi, benvenuti, inviti e automazioni](Comandi-Messaggi.md) · Guida: [Messaggi e automazioni](Messaggi-e-automazioni.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Scrivere subito](#scrivere-subito)**

- [`/admin-messaggi scrivi`](#admin-messaggi-scrivi): Fai scrivere un messaggio al bot in un canale.

**[Embed](#embed)**

- [`/admin-messaggi embed crea`](#admin-messaggi-embed-crea): Crea un embed e guarda l'anteprima.
- [`/admin-messaggi embed modifica`](#admin-messaggi-embed-modifica): Cambia un embed salvato (e il messaggio già pubblicato).
- [`/admin-messaggi embed bottoni`](#admin-messaggi-embed-bottoni): Aggiungi o togli i bottoni di un embed (link o mostra tag).
- [`/admin-messaggi embed pubblica`](#admin-messaggi-embed-pubblica): Manda un embed salvato in un canale.
- [`/admin-messaggi embed elenco`](#admin-messaggi-embed-elenco): Mostra gli embed salvati.
- [`/admin-messaggi embed colore`](#admin-messaggi-embed-colore): Il colore predefinito dei tuoi embed (vuoto per toglierlo).
- [`/admin-messaggi embed json`](#admin-messaggi-embed-json): Importa un embed da un JSON o esportalo in un file.
- [`/admin-messaggi embed elimina`](#admin-messaggi-embed-elimina): Elimina un embed salvato (il messaggio pubblicato resta).

**[Messaggi programmati](#messaggi-programmati)**

- [`/admin-messaggi programmati crea`](#admin-messaggi-programmati-crea): Programma un messaggio.
- [`/admin-messaggi programmati elenco`](#admin-messaggi-programmati-elenco): Mostra i messaggi programmati di questo server.
- [`/admin-messaggi programmati salta`](#admin-messaggi-programmati-salta): Salta il prossimo giro di un messaggio che si ripete.
- [`/admin-messaggi programmati annulla`](#admin-messaggi-programmati-annulla): Annulla un messaggio programmato.

**[Messaggi fissi](#messaggi-fissi)**

- [`/admin-messaggi fissi imposta`](#admin-messaggi-fissi-imposta): Imposta lo sticky message di un canale.
- [`/admin-messaggi fissi elenco`](#admin-messaggi-fissi-elenco): Elenca i messaggi fissi del server.
- [`/admin-messaggi fissi togli`](#admin-messaggi-fissi-togli): Rimuove lo sticky message di un canale.

**[Automatismi](#automatismi)**

- [`/admin-messaggi auto`](#admin-messaggi-auto): Automatismi: citazioni, correzione link, pubblicazione annunci, accorciatore.
- [`/admin-messaggi promemoria`](#admin-messaggi-promemoria): Per lo staff: i promemoria impostati in questo server.

## Scrivere subito

### /admin-messaggi scrivi

**Fai scrivere un messaggio al bot in un canale.**

Apre una finestra: scrivi il testo e il bot lo manda nel canale. Con `rispondi_a` risponde a un messaggio preciso.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi scrivi canale:#annunci`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Dove scrivere (canale) | tipo: testo, annunci |
| `rispondi_a` | no | Link a un messaggio di quel canale a cui rispondere (testo) | da 1 a 200 caratteri |

**Quando dice di no, o avvisa:**

- Non posso scrivere in ….
- Tu non puoi scrivere in ….

## Embed

Un embed è un riquadro con titolo, colore, immagini e campi. Si crea una volta, si salva con un nome e si riusa: anche nel benvenuto e negli avvisi.

### /admin-messaggi embed crea

**Crea un embed e guarda l'anteprima.**

Lo crea e mostra l'anteprima. Ancora non pubblica niente.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi embed crea nome:regole titolo:Regole del server descrizione:Rispetto prima di tutto. colore:#C24A3A`
- **Modulo da accendere:** Costruttore di embed (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome per ritrovarlo (a-z, cifre, - e _; massimo 32) (testo) | da 1 a 32 caratteri |
| `titolo` | no | Il titolo (testo) | da 1 a 256 caratteri |
| `descrizione` | no | Il testo (testo) | da 1 a 4096 caratteri |
| `colore` | no | Colore #RRGGBB (testo) | da 4 a 7 caratteri |
| `immagine` | no | Indirizzo (https) di un'immagine grande (testo) | da 1 a 2000 caratteri |
| `miniatura` | no | Indirizzo (https) di una miniatura (testo) | da 1 a 2000 caratteri |
| `piede` | no | Il testo in fondo (testo) | da 1 a 2048 caratteri |
| `autore` | no | Il nome in cima, sopra il titolo (testo) | da 1 a 256 caratteri |
| `link` | no | Indirizzo (https) che si apre dal titolo (testo) | da 1 a 2000 caratteri |
| `data` | no | Mostra la data e l'ora dell'invio (sì o no) |  |

**Quando dice di no, o avvisa:**

- Il nome può avere solo lettere minuscole (a-z), cifre, - e _, senza spazi.
- Esiste già un embed `…`: usa `/admin-messaggi embed modifica`.
- Questo server ha già … embed salvati: eliminane uno.
- L'indirizzo della … non è ammesso (indirizzo interno o porta non consentita).

### /admin-messaggi embed modifica

**Cambia un embed salvato (e il messaggio già pubblicato).**

Cambia una parte o aggiunge un campo. Se l'avevi già pubblicato, **si aggiorna anche il messaggio nel canale**. Un trattino `-` toglie quella parte.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi embed modifica nome:regole campo_nome:Spam campo_valore:Vietato ovunque`
- **Modulo da accendere:** Costruttore di embed (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | L'embed da cambiare (testo) | da 1 a 32 caratteri |
| `titolo` | no | Nuovo titolo ("-" lo toglie) (testo) | da 1 a 256 caratteri |
| `descrizione` | no | Nuovo testo ("-" lo toglie) (testo) | da 1 a 4096 caratteri |
| `colore` | no | Nuovo colore #RRGGBB (testo) | da 1 a 7 caratteri |
| `immagine` | no | Nuova immagine ("-" la toglie) (testo) | da 1 a 2000 caratteri |
| `miniatura` | no | Nuova miniatura ("-" la toglie) (testo) | da 1 a 2000 caratteri |
| `piede` | no | Nuovo piede ("-" lo toglie) (testo) | da 1 a 2048 caratteri |
| `campo_nome` | no | Aggiungi un campo: il suo nome (testo) | da 1 a 256 caratteri |
| `campo_valore` | no | Aggiungi un campo: il suo testo (testo) | da 1 a 1024 caratteri |
| `campo_inline` | no | Il campo sta in riga con gli altri? (sì o no) |  |
| `togli_campo` | no | Il numero (1-25) di un campo da togliere (numero intero) | da 1 a 25 |
| `autore` | no | Nuovo autore ("-" lo toglie) (testo) | da 1 a 256 caratteri |
| `link` | no | Nuovo link del titolo ("-" lo toglie) (testo) | da 1 a 2000 caratteri |
| `data` | no | Mostra o nascondi la data e l'ora dell'invio (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non c'è un embed con quel nome.
- Per aggiungere un campo servono nome e testo insieme.
- L'embed ha … campi.
- L'embed non è stato cambiato: Discord non mi lascia modificare il messaggio già pubblicato.

### /admin-messaggi embed bottoni

**Aggiungi o togli i bottoni di un embed (link o mostra tag).**

Aggiunge bottoni: aprono un link, o mostrano un tag solo a chi li preme.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi embed bottoni azione:aggiungi nome:regole tipo:link etichetta:Il nostro sito valore:https://esempio.it`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: aggiungi, togli, elenco |
| `nome` | sì | L'embed salvato (testo) | da 1 a 32 caratteri |
| `tipo` | no | Aggiungi: link o tag (di base link) (testo) | scegli tra: link, tag |
| `etichetta` | no | Aggiungi: il testo sul bottone (massimo 80) (testo) | da 1 a 80 caratteri |
| `valore` | no | Aggiungi: l'indirizzo (link) o il nome del tag (testo) | da 1 a 512 caratteri |
| `numero` | no | Togli: il numero del bottone (vedi elenco) (numero intero) | da 1 a 25 |

**Quando dice di no, o avvisa:**

- Non c'è nessun embed salvato con quel nome.
- Questo embed non ha bottoni.
- Indica il numero di un bottone esistente (vedi l'elenco).
- Il messaggio pubblicato non si è potuto aggiornare: ripubblicalo.

### /admin-messaggi embed pubblica

**Manda un embed salvato in un canale.**

Lo manda nel canale, anche insieme ad altri (fino a 10 in tutto).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi embed pubblica nome:regole canale:#regole`
- **Modulo da accendere:** Costruttore di embed (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | L'embed da mandare (testo) | da 1 a 32 caratteri |
| `canale` | no | Il canale (di norma quello dove sei) (canale) | tipo: testo, annunci |
| `altri` | no | Altri embed nello stesso messaggio: nomi separati da virgola (fino a 9) (testo) | da 1 a 400 caratteri |
| `formato` | no | classico (embed) o v2 (componenti V2: un solo embed, niente testo a parte) (testo) | scegli tra: classico, v2 |

**Quando dice di no, o avvisa:**

- Scegli un canale di testo.
- Tu non puoi scrivere in …: non puoi pubblicare lì a nome del server.
- Non c'è un embed con quel nome.
- In … al bot servono i permessi per scrivere e incorporare link.
- Un embed al minuto: riprova tra … secondi.
- Il formato V2 pubblica un embed solo: togli «altri».
- Puoi unire al massimo 9 altri embed (10 in tutto).
- Non c'è nessun embed salvato che si chiami «…».
- Discord non ha accettato il messaggio.

### /admin-messaggi embed elenco

**Mostra gli embed salvati.**

Quelli salvati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi embed elenco`
- **Modulo da accendere:** Costruttore di embed (`/admin-bot setup attiva`)

### /admin-messaggi embed colore

**Il colore predefinito dei tuoi embed (vuoto per toglierlo).**

Il colore usato quando non ne scrivi uno.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi embed colore colore:#C24A3A`
- **Modulo da accendere:** Costruttore di embed (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `colore` | no | Colore #RRGGBB; vuoto: torna al colore di Discord (testo) | da 4 a 7 caratteri |

### /admin-messaggi embed json

**Importa un embed da un JSON o esportalo in un file.**

Porta dentro o fuori un embed come file: utile per copiarlo da un altro bot o da un sito che li disegna.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi embed json azione:esporta nome:regole`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Importare o esportare (testo) | scegli tra: importa, esporta |
| `nome` | sì | Il nome dell'embed salvato (massimo 32) (testo) | da 1 a 32 caratteri |
| `file` | no | Importa: il file .json (massimo 1 MiB); senza file si apre una finestra per incollarlo (file) |  |
| `messaggio` | no | Esporta: il link a un messaggio con un embed (senza link si esporta quello salvato) (testo) | da 1 a 200 caratteri |

**Quando dice di no, o avvisa:**

- Il nome può avere solo lettere minuscole, cifre, - e _.
- Il file è troppo grande (massimo 1 MiB).
- Non riesco a leggere il file.
- L'embed non è valido:

### /admin-messaggi embed elimina

**Elimina un embed salvato (il messaggio pubblicato resta).**

Cancella quello salvato; il messaggio già pubblicato resta.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi embed elimina nome:regole`
- **Modulo da accendere:** Costruttore di embed (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | L'embed da eliminare (testo) | da 1 a 32 caratteri |

## Messaggi programmati

### /admin-messaggi programmati crea

**Programma un messaggio.**

Un messaggio tra un po', una volta o a ripetizione. `salta_se_ultimo` evita che il bot parli da solo in un canale fermo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi programmati crea channel:#annunci duration:2h message:Si comincia!`
- **Esempio:** `/admin-messaggi programmati crea channel:#generale duration:1d message:Buongiorno! ora:09:00 salta_se_ultimo:True`
- **Modulo da accendere:** Scheduled Messages (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Il canale dove pubblicare il messaggio (canale) | tipo: testo, annunci |
| `duration` | sì | Tra quanto tempo, es. 2h, 1d, 7d (testo) | da 1 a 20 caratteri |
| `message` | sì | Il testo del messaggio (testo) | da 1 a 1800 caratteri |
| `ripeti` | no | Ripeti ogni, es. 30m, 6h, 2d (almeno 10 minuti) (testo) | da 2 a 20 caratteri |
| `ora` | no | Ripeti ogni giorno a quest'ora fissa (HH:MM, fuso del server) (testo) | da 4 a 5 caratteri |
| `salta_se_ultimo` | no | Non ripetere se l'ultimo messaggio del canale è già questo (sì o no) |  |
| `ping_ruolo` | no | Un ruolo da avvisare con un secondo messaggio (sparisce dopo 10 s) (ruolo) |  |

**Quando dice di no, o avvisa:**

- Tu non puoi scrivere in …: non puoi pubblicare lì a nome del server.
- Per programmare un messaggio con @everyone o @here devi essere il proprietario del server o avere il permesso «Menziona @everyone».
- Un server può avere al massimo … messaggi che si ripetono.
- L'ora fissa serve con una ripetizione.
- «salta_se_ultimo» serve solo per i messaggi che si ripetono.
- Per avvisare un ruolo ti serve il permesso «Menziona tutti».
- Il bot non può avvisare quel ruolo: rendilo menzionabile.

### /admin-messaggi programmati elenco

**Mostra i messaggi programmati di questo server.**

Quelli in attesa, con il numero.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi programmati elenco`
- **Modulo da accendere:** Scheduled Messages (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessun messaggio programmato per questo server.

### /admin-messaggi programmati salta

**Salta il prossimo giro di un messaggio che si ripete.**

Salta solo la prossima volta di un messaggio che si ripete.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi programmati salta id:4`
- **Modulo da accendere:** Scheduled Messages (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `id` | sì | Il messaggio programmato (scrivi per cercare) (numero intero) |  |

**Quando dice di no, o avvisa:**

- Nessun messaggio programmato trovato con questo ID in questo server.
- Questo messaggio non si ripete: se non lo vuoi, annullalo.

### /admin-messaggi programmati annulla

**Annulla un messaggio programmato.**

Lo ferma per sempre.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi programmati annulla schedule_id:4`
- **Modulo da accendere:** Scheduled Messages (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `schedule_id` | sì | ID (mostrato da /admin-messaggi programmati elenco) (numero intero) |  |

**Quando dice di no, o avvisa:**

- Nessun messaggio programmato trovato con questo ID in questo server.

## Messaggi fissi

Un messaggio che torna **sempre in fondo** al canale: comodo per regole e istruzioni che non devono perdersi. Ce n'è uno per canale.

### /admin-messaggi fissi imposta

**Imposta lo sticky message di un canale.**

Il testo tuo, o uno già pronto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi fissi imposta channel:#presentazioni message:Presentati con nome, età e giochi preferiti`
- **Modulo da accendere:** Sticky Messages (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Il canale dove impostare lo sticky (canale) | tipo: testo, annunci |
| `message` | no | Il testo dello sticky message (massimo 2000 caratteri) (testo) | da 1 a 2000 caratteri |
| `modello` | no | Oppure un testo pronto (regole, benvenuto, faq, annunci, eventi) (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Tu non puoi scrivere in …: non puoi pubblicare lì a nome del server.
- Scrivi il testo oppure scegli un modello (regole, benvenuto, faq, annunci, eventi).

### /admin-messaggi fissi elenco

**Elenca i messaggi fissi del server.**

Quelli attivi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi fissi elenco`
- **Modulo da accendere:** Sticky Messages (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pagina` | no | Quale pagina (10 canali per pagina) (numero intero) | da 1 a 100 |

**Quando dice di no, o avvisa:**

- Non ci sono messaggi fissi in questo server.

### /admin-messaggi fissi togli

**Rimuove lo sticky message di un canale.**

Toglie quello di un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi fissi togli channel:#presentazioni`
- **Modulo da accendere:** Sticky Messages (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Il canale da cui rimuovere lo sticky (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Nessuno sticky message configurato per ….

## Automatismi

### /admin-messaggi auto

**Automatismi: citazioni, correzione link, pubblicazione annunci, accorciatore.**

Quattro aiuti da accendere quando vuoi: mostrare il contenuto dei link a messaggi del server, correggere i link di siti che Discord non mostra bene, pubblicare da solo i canali annunci, permettere di accorciare i link.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-messaggi auto citazioni:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `citazioni` | no | Cita i link ai messaggi del server (sì o no) |  |
| `correggi_link` | no | Accendi o spegni la correzione di un dominio (ogni scelta cambia lo stato) (testo) | scegli tra: x.com → fixupx.com, twitter.com → fxtwitter.com, instagram.com → ddinstagram.com, tiktok.com → vxtiktok.com, reddit.com → rxddit.com, pixiv.net → phixiv.net, bsky.app → fxbsky.app, spegni tutte |
| `pubblica` | no | Un canale annunci i cui messaggi si pubblicano da soli (canale) | tipo: testo, annunci |
| `togli_pubblica` | no | Un canale annunci da non pubblicare più (canale) | tipo: testo, annunci |
| `accorcia` | no | Permetti /utility-web accorcia in questo server (sì o no) |  |

### /admin-messaggi promemoria

**Per lo staff: i promemoria impostati in questo server.**

I promemoria che i membri hanno impostato qui, per togliere quelli fuori posto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi promemoria`
- **Modulo da accendere:** Reminders (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Solo gli admin del server vedono questo elenco.
- Nessun promemoria in sospeso in questo server.
