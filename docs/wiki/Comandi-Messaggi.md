<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

# Comandi: Messaggi, benvenuti, inviti e automazioni

82 comandi. Come si configura e si usa: [Messaggi, benvenuti, inviti e automazioni](Messaggi-e-automazioni.md). Come leggere le schede: [Come si leggono i comandi](Come-si-leggono-i-comandi.md).

| Comando | Cosa fa |
|---|---|
| [`/admin-messaggi auto`](#admin-messaggi-auto) | Automatismi: citazioni, correzione link, pubblicazione annunci, accorciatore. |
| [`/admin-messaggi embed bottoni`](#admin-messaggi-embed-bottoni) | Aggiungi o togli i bottoni di un embed (link o mostra tag). |
| [`/admin-messaggi embed colore`](#admin-messaggi-embed-colore) | Il colore predefinito dei tuoi embed (vuoto per toglierlo). |
| [`/admin-messaggi embed crea`](#admin-messaggi-embed-crea) | Crea un embed e guarda l'anteprima. |
| [`/admin-messaggi embed elenco`](#admin-messaggi-embed-elenco) | Mostra gli embed salvati. |
| [`/admin-messaggi embed elimina`](#admin-messaggi-embed-elimina) | Elimina un embed salvato (il messaggio pubblicato resta). |
| [`/admin-messaggi embed json`](#admin-messaggi-embed-json) | Importa un embed da un JSON o esportalo in un file. |
| [`/admin-messaggi embed modifica`](#admin-messaggi-embed-modifica) | Cambia un embed salvato (e il messaggio già pubblicato). |
| [`/admin-messaggi embed pubblica`](#admin-messaggi-embed-pubblica) | Manda un embed salvato in un canale. |
| [`/admin-messaggi fissi elenco`](#admin-messaggi-fissi-elenco) | Elenca i messaggi fissi del server. |
| [`/admin-messaggi fissi imposta`](#admin-messaggi-fissi-imposta) | Imposta lo sticky message di un canale. |
| [`/admin-messaggi fissi togli`](#admin-messaggi-fissi-togli) | Rimuove lo sticky message di un canale. |
| [`/admin-messaggi programmati annulla`](#admin-messaggi-programmati-annulla) | Annulla un messaggio programmato. |
| [`/admin-messaggi programmati crea`](#admin-messaggi-programmati-crea) | Programma un messaggio. |
| [`/admin-messaggi programmati elenco`](#admin-messaggi-programmati-elenco) | Mostra i messaggi programmati di questo server. |
| [`/admin-messaggi programmati salta`](#admin-messaggi-programmati-salta) | Salta il prossimo giro di un messaggio che si ripete. |
| [`/admin-messaggi promemoria`](#admin-messaggi-promemoria) | Per lo staff: i promemoria impostati in questo server. |
| [`/admin-messaggi scrivi`](#admin-messaggi-scrivi) | Fai scrivere un messaggio al bot in un canale. |
| [`/admin-messaggi-tag alias`](#admin-messaggi-tag-alias) | Nomi alternativi di un tag (al massimo 3). |
| [`/admin-messaggi-tag azioni`](#admin-messaggi-tag-azioni) | Azioni sicure di un tag: ruolo, messaggio, reazione (fino a 3). |
| [`/admin-messaggi-tag crea`](#admin-messaggi-tag-crea) | Crea un comando personalizzato. |
| [`/admin-messaggi-tag creatori`](#admin-messaggi-tag-creatori) | Scegli il ruolo di chi può creare tag propri con /utility-server tag crea. |
| [`/admin-messaggi-tag divieti`](#admin-messaggi-tag-divieti) | Vieta un tag a un ruolo, un canale o un utente (al massimo 10 per elenco). |
| [`/admin-messaggi-tag elenco`](#admin-messaggi-tag-elenco) | Mostra i comandi personalizzati del server. |
| [`/admin-messaggi-tag elimina`](#admin-messaggi-tag-elimina) | Elimina un comando personalizzato. |
| [`/admin-messaggi-tag esporta`](#admin-messaggi-tag-esporta) | Esporta i tag del server in un codice o in un file. |
| [`/admin-messaggi-tag gruppi`](#admin-messaggi-tag-gruppi) | Regole per gruppo di tag: un solo canale e/o un ruolo richiesto. |
| [`/admin-messaggi-tag importa`](#admin-messaggi-tag-importa) | Importa tag da un codice o da un file JSON. |
| [`/admin-messaggi-tag info`](#admin-messaggi-tag-info) | Scheda di un tag: autore, usi, nomi alternativi e testo grezzo. |
| [`/admin-messaggi-tag modifica`](#admin-messaggi-tag-modifica) | Cambia un comando personalizzato. |
| [`/admin-messaggi-tag opzioni`](#admin-messaggi-tag-opzioni) | Come si comporta un tag: permesso, bersaglio, dove risponde. |
| [`/admin-messaggi-tag prefisso`](#admin-messaggi-tag-prefisso) | Aggiunge un prefisso a «!» per usare i comandi scrivendo nel canale. |
| [`/admin-messaggi-tag risposte`](#admin-messaggi-tag-risposte) | Dai a un tag fino a 5 risposte, ognuna con il suo peso. |
| [`/admin-messaggi-tag sostituisci`](#admin-messaggi-tag-sostituisci) | Cambia un testo in tutti i tag, dopo l'anteprima. |
| [`/admin-benvenuto addio`](#admin-benvenuto-addio) | Configura il messaggio di addio. |
| [`/admin-benvenuto anteprima`](#admin-benvenuto-anteprima) | Mostra un'anteprima di come apparirebbe un messaggio. |
| [`/admin-benvenuto avviso-topic`](#admin-benvenuto-avviso-topic) | Avvisa in un canale quando cambia l'argomento di un canale. |
| [`/admin-benvenuto boost`](#admin-benvenuto-boost) | Configura il messaggio di boost. |
| [`/admin-benvenuto embed`](#admin-benvenuto-embed) | Usa un embed salvato per il benvenuto, il DM o l'addio. |
| [`/admin-benvenuto extra`](#admin-benvenuto-extra) | Benvenuto: DM, varianti, reazioni; messaggi di ban e addio. |
| [`/admin-benvenuto immagine`](#admin-benvenuto-immagine) | Aggiungi al benvenuto un'immagine con avatar, nome e numero del membro. |
| [`/admin-benvenuto immagini`](#admin-benvenuto-immagini) | Immagini proprie del benvenuto (al massimo 10): a ogni ingresso se ne sceglie una a caso. |
| [`/admin-benvenuto messaggio`](#admin-benvenuto-messaggio) | Configura il messaggio di benvenuto. |
| [`/admin-automazioni inneschi aggiungi`](#admin-automazioni-inneschi-aggiungi) | Fa partire un tag da solo: reazione, intervallo, orario, bottone, ruolo. |
| [`/admin-automazioni inneschi avvia-ora`](#admin-automazioni-inneschi-avvia-ora) | Fa partire un innesco subito, per provarlo. |
| [`/admin-automazioni inneschi elenco`](#admin-automazioni-inneschi-elenco) | Gli inneschi del server. |
| [`/admin-automazioni inneschi togli`](#admin-automazioni-inneschi-togli) | Toglie un innesco. |
| [`/admin-automazioni programma`](#admin-automazioni-programma) | Programma un'azione sicura per più tardi (ruolo, messaggio, sblocco canale): fino a 5. |
| [`/admin-automazioni risposte crea`](#admin-automazioni-risposte-crea) | Crea una risposta automatica. |
| [`/admin-automazioni risposte elenco`](#admin-automazioni-risposte-elenco) | Mostra le risposte automatiche del server. |
| [`/admin-automazioni risposte elimina`](#admin-automazioni-risposte-elimina) | Elimina una risposta automatica. |
| [`/admin-automazioni risposte escludi`](#admin-automazioni-risposte-escludi) | Utenti, canali e ruoli che non fanno scattare una risposta (10 per elenco). |
| [`/admin-automazioni risposte globali`](#admin-automazioni-risposte-globali) | Accendi o spegni le risposte automatiche dell'owner in questo server. |
| [`/admin-automazioni risposte modifica`](#admin-automazioni-risposte-modifica) | Cambia risposta, modo o limiti di una risposta automatica. |
| [`/admin-automazioni risposte mostra`](#admin-automazioni-risposte-mostra) | Dettaglio di una risposta automatica, anche il testo grezzo. |
| [`/admin-automazioni risposte svuota`](#admin-automazioni-risposte-svuota) | Elimina tutte le risposte automatiche del server. |
| [`/admin-automazioni script errori`](#admin-automazioni-script-errori) | Gli ultimi 10 errori dello script di un tag. |
| [`/admin-automazioni slash elenco`](#admin-automazioni-slash-elenco) | I comandi e i menu del server. |
| [`/admin-automazioni slash menu`](#admin-automazioni-slash-menu) | Voci del menu col tasto destro (su un utente o un messaggio) che rispondono con un tag. |
| [`/admin-automazioni slash pubblica`](#admin-automazioni-slash-pubblica) | Crea un comando del server che risponde con un tag. |
| [`/admin-automazioni slash togli`](#admin-automazioni-slash-togli) | Toglie un comando del server. |
| [`/admin-inviti azzera`](#admin-inviti-azzera) | Cancella lo storico degli inviti e i bonus del server. |
| [`/admin-inviti bonus`](#admin-inviti-bonus) | Aggiungi o togli inviti a un membro (punti dello staff). |
| [`/admin-inviti cancella`](#admin-inviti-cancella) | Cancella inviti: uno, quelli poco usati o quelli di un canale. |
| [`/admin-inviti codici`](#admin-inviti-codici) | I codici d'invito creati da un membro, a pagine da 10. |
| [`/admin-inviti crea`](#admin-inviti-crea) | Crea un invito senza scadenza, con nome e ruolo. |
| [`/admin-inviti escludi`](#admin-inviti-escludi) | Nascondi membri o ruoli dalla classifica degli inviti. |
| [`/admin-inviti esporta`](#admin-inviti-esporta) | Esporta ingressi, classifica o codici in un file. |
| [`/admin-inviti etichetta`](#admin-inviti-etichetta) | Dai un nome a un codice, con un ruolo per chi entra. |
| [`/admin-inviti impostazioni`](#admin-inviti-impostazioni) | Registro degli inviti, link personale e ingressi non contati. |
| [`/admin-inviti riallinea`](#admin-inviti-riallinea) | Rileggi gli inviti da Discord e confrontali con gli ingressi salvati. |
| [`/admin-inviti statistiche`](#admin-inviti-statistiche) | Quanti membri portati dagli inviti restano e sono attivi. |
| [`/admin-giveaway annulla`](#admin-giveaway-annulla) | Annulla un giveaway in corso, senza vincitori. |
| [`/admin-giveaway avvia`](#admin-giveaway-avvia) | Avvia un giveaway. |
| [`/admin-giveaway chiudi`](#admin-giveaway-chiudi) | Chiude un giveaway prima del tempo ed estrae i vincitori. |
| [`/admin-giveaway elenco`](#admin-giveaway-elenco) | I giveaway in corso nel server. |
| [`/admin-giveaway guidato`](#admin-giveaway-guidato) | Crea un giveaway passo per passo: premio, durata, canale e requisiti. |
| [`/admin-giveaway modello`](#admin-giveaway-modello) | Modelli di giveaway: salva, elenca, elimina, avvia. |
| [`/admin-giveaway modifica`](#admin-giveaway-modifica) | Cambia durata, vincitori, premio o immagine di un giveaway. |
| [`/admin-giveaway opzioni`](#admin-giveaway-opzioni) | Aspetto, messaggi, log e ruoli esclusi dei giveaway. |
| [`/admin-giveaway partecipanti`](#admin-giveaway-partecipanti) | Chi partecipa a un giveaway, a pagine da 20. |
| [`/admin-giveaway programmati`](#admin-giveaway-programmati) | Giveaway programmati: elenca (anche quelli in errore) o annulla. |

## admin-messaggi

### /admin-messaggi auto

Automatismi: citazioni, correzione link, pubblicazione annunci, accorciatore.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi auto`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `citazioni` | no | Cita i link ai messaggi del server (sì o no) |  |
| `correggi_link` | no | Accendi o spegni la correzione di un dominio (ogni scelta cambia lo stato) (testo) | scegli tra: x.com → fixupx.com, twitter.com → fxtwitter.com, instagram.com → ddinstagram.com, tiktok.com → vxtiktok.com, reddit.com → rxddit.com, pixiv.net → phixiv.net, bsky.app → fxbsky.app, spegni tutte |
| `pubblica` | no | Un canale annunci i cui messaggi si pubblicano da soli (canale) | tipo: testo, annunci |
| `togli_pubblica` | no | Un canale annunci da non pubblicare più (canale) | tipo: testo, annunci |
| `accorcia` | no | Permetti /utility-web accorcia in questo server (sì o no) |  |

### /admin-messaggi embed bottoni

Aggiungi o togli i bottoni di un embed (link o mostra tag).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi embed bottoni azione:aggiungi nome:testo`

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

### /admin-messaggi embed colore

Il colore predefinito dei tuoi embed (vuoto per toglierlo).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi embed colore`
- **Modulo da accendere:** Costruttore di embed (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `colore` | no | Colore #RRGGBB; vuoto: torna al colore di Discord (testo) | da 4 a 7 caratteri |

### /admin-messaggi embed crea

Crea un embed e guarda l'anteprima.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi embed crea nome:testo`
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

### /admin-messaggi embed elenco

Mostra gli embed salvati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi embed elenco`
- **Modulo da accendere:** Costruttore di embed (`/admin-bot setup attiva`)

### /admin-messaggi embed elimina

Elimina un embed salvato (il messaggio pubblicato resta).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi embed elimina nome:testo`
- **Modulo da accendere:** Costruttore di embed (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | L'embed da eliminare (testo) | da 1 a 32 caratteri |

### /admin-messaggi embed json

Importa un embed da un JSON o esportalo in un file.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi embed json azione:importa nome:testo`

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

### /admin-messaggi embed modifica

Cambia un embed salvato (e il messaggio già pubblicato).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi embed modifica nome:testo`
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

### /admin-messaggi embed pubblica

Manda un embed salvato in un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi embed pubblica nome:testo`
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

### /admin-messaggi fissi elenco

Elenca i messaggi fissi del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi fissi elenco`
- **Modulo da accendere:** Sticky Messages (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pagina` | no | Quale pagina (10 canali per pagina) (numero intero) | da 1 a 100 |

**Quando dice di no, o avvisa:**

- Non ci sono messaggi fissi in questo server.

### /admin-messaggi fissi imposta

Imposta lo sticky message di un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi fissi imposta channel:#canale`
- **Modulo da accendere:** Sticky Messages (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Il canale dove impostare lo sticky (canale) | tipo: testo, annunci |
| `message` | no | Il testo dello sticky message (massimo 2000 caratteri) (testo) | da 1 a 2000 caratteri |
| `modello` | no | Oppure un testo pronto (regole, benvenuto, faq, annunci, eventi) (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Tu non puoi scrivere in …: non puoi pubblicare lì a nome del server.
- Scrivi il testo oppure scegli un modello (regole, benvenuto, faq, annunci, eventi).

### /admin-messaggi fissi togli

Rimuove lo sticky message di un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi fissi togli channel:#canale`
- **Modulo da accendere:** Sticky Messages (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Il canale da cui rimuovere lo sticky (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Nessuno sticky message configurato per ….

### /admin-messaggi programmati annulla

Annulla un messaggio programmato.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi programmati annulla schedule_id:10`
- **Modulo da accendere:** Scheduled Messages (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `schedule_id` | sì | ID (mostrato da /admin-messaggi programmati elenco) (numero intero) |  |

**Quando dice di no, o avvisa:**

- Nessun messaggio programmato trovato con questo ID in questo server.

### /admin-messaggi programmati crea

Programma un messaggio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi programmati crea channel:#canale duration:testo message:testo`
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

Mostra i messaggi programmati di questo server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi programmati elenco`
- **Modulo da accendere:** Scheduled Messages (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessun messaggio programmato per questo server.

### /admin-messaggi programmati salta

Salta il prossimo giro di un messaggio che si ripete.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi programmati salta id:10`
- **Modulo da accendere:** Scheduled Messages (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `id` | sì | Il messaggio programmato (scrivi per cercare) (numero intero) |  |

**Quando dice di no, o avvisa:**

- Nessun messaggio programmato trovato con questo ID in questo server.
- Questo messaggio non si ripete: se non lo vuoi, annullalo.

### /admin-messaggi promemoria

Per lo staff: i promemoria impostati in questo server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi promemoria`
- **Modulo da accendere:** Reminders (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Solo gli admin del server vedono questo elenco.
- Nessun promemoria in sospeso in questo server.

### /admin-messaggi scrivi

Fai scrivere un messaggio al bot in un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi scrivi canale:#canale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Dove scrivere (canale) | tipo: testo, annunci |
| `rispondi_a` | no | Link a un messaggio di quel canale a cui rispondere (testo) | da 1 a 200 caratteri |

**Quando dice di no, o avvisa:**

- Non posso scrivere in ….
- Tu non puoi scrivere in ….

## admin-messaggi-tag

### /admin-messaggi-tag alias

Nomi alternativi di un tag (al massimo 3).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi-tag alias nome:testo azione:aggiungi`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il tag (testo) | da 1 a 32 caratteri |
| `azione` | sì | Cosa fare (testo) | scegli tra: aggiungi, togli, elenco |
| `alias` | no | Il nome alternativo (serve per aggiungi e togli) (testo) | da 1 a 32 caratteri |

**Quando dice di no, o avvisa:**

- Nomi alternativi di `…`: …
- Il nome può avere solo lettere minuscole (a-z), cifre, - e _, senza spazi.

### /admin-messaggi-tag azioni

Azioni sicure di un tag: ruolo, messaggio, reazione (fino a 3).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi-tag azioni nome:testo operazione:elenco`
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

### /admin-messaggi-tag crea

Crea un comando personalizzato.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi-tag crea nome:testo testo:testo`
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

### /admin-messaggi-tag creatori

Scegli il ruolo di chi può creare tag propri con /utility-server tag crea.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi-tag creatori`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | no | Il ruolo (vuoto: nessuno, solo lo staff crea tag) (ruolo) |  |

### /admin-messaggi-tag divieti

Vieta un tag a un ruolo, un canale o un utente (al massimo 10 per elenco).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi-tag divieti nome:testo`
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

### /admin-messaggi-tag elenco

Mostra i comandi personalizzati del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi-tag elenco`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

### /admin-messaggi-tag elimina

Elimina un comando personalizzato.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi-tag elimina nome:testo`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il comando da eliminare (testo) | da 1 a 32 caratteri |

### /admin-messaggi-tag esporta

Esporta i tag del server in un codice o in un file.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi-tag esporta formato:codice (vale 7 giorni)`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `formato` | sì | Un codice da dare a chi importa, o un file JSON (testo) | scegli tra: codice (vale 7 giorni), file JSON |

**Quando dice di no, o avvisa:**

- Questo server non ha tag.
- Ecco i … tag in un file.

### /admin-messaggi-tag gruppi

Regole per gruppo di tag: un solo canale e/o un ruolo richiesto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi-tag gruppi azione:imposta o cambia`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: imposta o cambia, togli, elenco |
| `gruppo` | no | Il nome del gruppo (lo dai ai tag con /admin-messaggi-tag opzioni) (testo) | da 1 a 32 caratteri |
| `canale` | no | I tag del gruppo si usano solo qui (canale) | tipo: testo, annunci |
| `ruolo` | no | I tag del gruppo si usano solo con questo ruolo (ruolo) |  |

**Quando dice di no, o avvisa:**

- Nessun gruppo.

### /admin-messaggi-tag importa

Importa tag da un codice o da un file JSON.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi-tag importa`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | no | Il codice dato da /admin-messaggi-tag esporta (testo) | da 6 a 16 caratteri |
| `file` | no | Oppure un file JSON esportato (1 MiB) (file) |  |

**Quando dice di no, o avvisa:**

- Quel codice non esiste o è scaduto.

### /admin-messaggi-tag info

Scheda di un tag: autore, usi, nomi alternativi e testo grezzo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi-tag info nome:testo`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il tag (testo) | da 1 a 32 caratteri |
| `grezzo` | no | Mostra anche il testo così com'è, senza segnaposto risolti (sì o no) |  |

### /admin-messaggi-tag modifica

Cambia un comando personalizzato.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi-tag modifica nome:testo`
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

### /admin-messaggi-tag opzioni

Come si comporta un tag: permesso, bersaglio, dove risponde.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi-tag opzioni nome:testo`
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

### /admin-messaggi-tag prefisso

Aggiunge un prefisso a «!» per usare i comandi scrivendo nel canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi-tag prefisso`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `simbolo` | no | Il prefisso in più, 1-5 simboli (es. //) — vuoto = toglilo (resta «!») (testo) | da 0 a 5 caratteri |

**Quando dice di no, o avvisa:**

- Prefisso in più tolto: i comandi si usano con `!nome` o con `/utility-server tag usa`.

### /admin-messaggi-tag risposte

Dai a un tag fino a 5 risposte, ognuna con il suo peso.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi-tag risposte nome:testo`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il tag da cambiare (testo) | da 1 a 32 caratteri |

**Quando dice di no, o avvisa:**

- Non c'è un tag con questo nome.

### /admin-messaggi-tag sostituisci

Cambia un testo in tutti i tag, dopo l'anteprima.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-messaggi-tag sostituisci da:testo`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `da` | sì | Il testo da cercare (maiuscole contano) (testo) | da 1 a 200 caratteri |
| `a` | no | Il testo nuovo (vuoto: lo toglie) (testo) | da 0 a 200 caratteri |

## admin-benvenuto

### /admin-benvenuto addio

Configura il messaggio di addio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-benvenuto addio enabled:True`
- **Modulo da accendere:** Greetings (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva o disattiva il goodbye message (sì o no) |  |
| `channel` | no | Canale dove pubblicarlo (canale) | tipo: testo, annunci |
| `message` | no | Testo del messaggio ({username}, {server}, {membercount}) (testo) | da 1 a 2000 caratteri |

**Quando dice di no, o avvisa:**

- Specifica un canale per attivare il goodbye message.

### /admin-benvenuto anteprima

Mostra un'anteprima di come apparirebbe un messaggio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-benvenuto anteprima kind:Welcome`
- **Modulo da accendere:** Greetings (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `kind` | sì | Quale messaggio vedere in anteprima (testo) | scegli tra: Welcome, Goodbye, Boost |

**Quando dice di no, o avvisa:**

- Anteprima:
- Non riesco a mostrare l'anteprima di questo messaggio.

### /admin-benvenuto avviso-topic

Avvisa in un canale quando cambia l'argomento di un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-benvenuto avviso-topic`
- **Modulo da accendere:** Greetings (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Dove mandare l'avviso (se non lo indichi, gli avvisi si spengono) (canale) | tipo: testo, annunci |

### /admin-benvenuto boost

Configura il messaggio di boost.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-benvenuto boost enabled:True`
- **Modulo da accendere:** Greetings (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva o disattiva il boost message (sì o no) |  |
| `channel` | no | Canale dove pubblicarlo (canale) | tipo: testo, annunci |
| `message` | no | Testo del messaggio ({user}, {server}) (testo) | da 1 a 2000 caratteri |

**Quando dice di no, o avvisa:**

- Specifica un canale per attivare il boost message.

### /admin-benvenuto embed

Usa un embed salvato per il benvenuto, il DM o l'addio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-benvenuto embed dove:benvenuto nome:testo`
- **Modulo da accendere:** Greetings (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `dove` | sì | Quale messaggio esce con l'embed (testo) | scegli tra: benvenuto, dm, addio |
| `nome` | sì | Il nome dell'embed salvato (o «togli» per non usarne più) (testo) | da 1 a 32 caratteri |

**Quando dice di no, o avvisa:**

- Scelta non valida.
- Fatto: da ora quel messaggio esce senza embed.
- Non trovo un embed salvato con quel nome: crealo con `/admin-messaggi embed`.

### /admin-benvenuto extra

Benvenuto: DM, varianti, reazioni; messaggi di ban e addio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-benvenuto extra`
- **Modulo da accendere:** Greetings (`/admin-bot setup attiva`)

### /admin-benvenuto immagine

Aggiungi al benvenuto un'immagine con avatar, nome e numero del membro.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-benvenuto immagine attiva:True`
- **Modulo da accendere:** Greetings (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attiva` | sì | Attiva o disattiva l'immagine (sì o no) |  |
| `modello` | no | Il modello pronto da usare (testo) | scegli tra: scuro, chiaro, viola, tramonto |
| `sfondo` | no | Uno sfondo tuo (immagine sotto 3 MB); sostituisce il modello (file) |  |
| `forma_avatar` | no | Avatar tondo o quadrato (testo) | scegli tra: tondo, quadrato |
| `colore_testo` | no | Colore del testo, per esempio #FFFFFF (testo) | da 4 a 7 caratteri |
| `titolo` | no | La scritta in alto (massimo 40 caratteri) (testo) | da 1 a 40 caratteri |
| `togli_sfondo` | no | Torna al modello pronto cancellando lo sfondo caricato (sì o no) |  |
| `opacita` | no | Quanto si vede lo sfondo caricato, da 0 a 100 (di base 65) (numero intero) | da 0 a 100 |
| `testo` | no | Riga di testo sull'immagine, con i segnaposto (massimo 100; «togli» la toglie) (testo) | da 1 a 100 caratteri |
| `ordine` | no | Se l'immagine va con il testo, prima del testo o da sola (testo) | scegli tra: insieme al testo, immagine prima del testo, solo immagine |
| `allineamento` | no | Dove stanno i testi accanto all'avatar (testo) | scegli tra: sinistra, centro, destra |
| `colore_nome` | no | Colore del nome, per esempio #FFD700 (oppure «predefinito») (testo) | da 4 a 11 caratteri |
| `trasparente` | no | Sì = nessuno sfondo: solo avatar e testi (il PNG resta trasparente) (sì o no) |  |
| `larghezza` | no | Larghezza in pixel, da 64 a 2048 (di base 1024) (numero intero) | da 64 a 2048 |
| `altezza` | no | Altezza in pixel, da 64 a 2048 (di base 400) (numero intero) | da 64 a 2048 |

**Quando dice di no, o avvisa:**

- Lo sfondo deve essere un'immagine.
- Lo sfondo pesa troppo: il limite è 3 MB.
- Non riesco ad aprire lo sfondo: usa un PNG, JPEG o WebP.

### /admin-benvenuto immagini

Immagini proprie del benvenuto (al massimo 10): a ogni ingresso se ne sceglie una a caso.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-benvenuto immagini azione:aggiungi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Aggiungi, togli o mostra l'elenco (testo) | scegli tra: aggiungi, togli, elenco |
| `allegato` | no | L'immagine da aggiungere (file) |  |
| `numero` | no | Il numero dell'immagine da togliere (numero intero) | da 1 a 2000000000 |

**Quando dice di no, o avvisa:**

- Immagini del benvenuto: … di …. Numeri: …
- Allega l'immagine da aggiungere.
- Non riesco a usare quell'immagine: formato non ammesso, troppo grande o indirizzo non raggiungibile.
- Ci sono già … immagini: togline una prima.

### /admin-benvenuto messaggio

Configura il messaggio di benvenuto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-benvenuto messaggio enabled:True`
- **Modulo da accendere:** Greetings (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva o disattiva il welcome message (sì o no) |  |
| `channel` | no | Canale dove pubblicarlo (canale) | tipo: testo, annunci, forum, thread |
| `message` | no | Testo del messaggio ({user}, {username}, {server}, {membercount}) (testo) | da 1 a 2000 caratteri |
| `dm` | no | Manda anche un DM all'utente (se non lo indichi resta com'è) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Specifica un canale per attivare il welcome message.

## admin-automazioni

### /admin-automazioni inneschi aggiungi

Fa partire un tag da solo: reazione, intervallo, orario, bottone, ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni inneschi aggiungi tag:testo tipo:reazione (un'emoji sotto un messaggio)`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tag` | sì | Il tag da far partire (testo) | da 1 a 32 caratteri |
| `tipo` | sì | Cosa lo fa partire (testo) | scegli tra: reazione (un'emoji sotto un messaggio), intervallo (ogni tanto, da 10 minuti), orario (cron a 5 campi), bottone di un embed, ruolo dato, ruolo tolto, canale scorciatoia (ogni messaggio è l'argomento) |
| `valore` | no | Emoji, 30m, orario (ogni giorno 09:30, lun gio 18:00), cron o embed:posizione (testo) | da 0 a 100 caratteri |
| `ruolo` | no | Il ruolo (per ruolo dato o tolto) (ruolo) |  |
| `canale` | no | Dove scrive (serve a tempo e a ruolo) (canale) | tipo: testo, annunci |
| `escludi` | no | Ore e giorni da saltare, per esempio 23-7 sab dom (testo) | da 0 a 100 caratteri |

### /admin-automazioni inneschi avvia-ora

Fa partire un innesco subito, per provarlo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni inneschi avvia-ora numero:10`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | L'innesco (scegli dall'elenco) (numero intero) | da 1 a 2147483648 |

### /admin-automazioni inneschi elenco

Gli inneschi del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni inneschi elenco`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

### /admin-automazioni inneschi togli

Toglie un innesco.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni inneschi togli numero:10`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | L'innesco (scegli dall'elenco) (numero intero) | da 1 a 2147483648 |

### /admin-automazioni programma

Programma un'azione sicura per più tardi (ruolo, messaggio, sblocco canale): fino a 5.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni programma operazione:aggiungi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `operazione` | sì | Aggiungi, elenco o togli (testo) | scegli tra: aggiungi, elenco, togli |
| `tipo` | no | Che azione (per «aggiungi») (testo) | scegli tra: dai ruolo, togli ruolo, messaggio, sblocca canale |
| `tra` | no | Fra quanto: 30m, 12h, 7d (da 1 minuto a 30 giorni) (testo) | da 2 a 6 caratteri |
| `ruolo` | no | Il ruolo da dare o togliere (ruolo) |  |
| `utente` | no | A chi dare o togliere il ruolo (membro) |  |
| `canale` | no | Il canale (messaggio o sblocco) (canale) | tipo: testo, annunci |
| `testo` | no | Il testo del messaggio (massimo 200, senza menzioni) (testo) | da 1 a 200 caratteri |
| `numero` | no | L'azione da togliere (il numero dell'elenco) (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Indica fra quanto, per esempio `2h`.
- Azione non valida: …
- Nessuna azione programmata.
- Ci sono già … azioni programmate: togline una.
- L'attesa va da 1 minuto a 30 giorni.

### /admin-automazioni risposte crea

Crea una risposta automatica.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni risposte crea parola:testo risposta:testo`
- **Modulo da accendere:** Risposte automatiche (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `parola` | sì | La parola o frase che fa scattare la risposta (* = pezzo di parola) (testo) | da 1 a 200 caratteri |
| `risposta` | sì | Cosa risponde il bot. Segnaposto: {user} {username} {server} {channel} {resto} (testo) | da 1 a 2000 caratteri |
| `modalita` | no | Come cercare la parola nel messaggio (testo) | scegli tra: parola o frase intera nel messaggio, tutto il messaggio uguale, il messaggio inizia così (il resto è {resto}), il messaggio finisce così, espressione regolare (RE2) |
| `canale` | no | Solo in questo canale (vuoto = ovunque) (canale) | tipo: testo, annunci |
| `ruolo` | no | Solo per chi ha questo ruolo (vuoto = tutti) (ruolo) |  |
| `maiuscole` | no | Le maiuscole contano (di base no) (sì o no) |  |

**Quando dice di no, o avvisa:**

- La parola e la risposta non possono essere vuote o fatte di soli spazi.
- Il segnaposto … funziona solo con «il messaggio inizia così».
- Con il jolly * servono lettere vere e al massimo … asterischi.
- La parola può essere lunga al massimo … caratteri (solo l'espressione regolare arriva a 200).

### /admin-automazioni risposte elenco

Mostra le risposte automatiche del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni risposte elenco`
- **Modulo da accendere:** Risposte automatiche (`/admin-bot setup attiva`)

### /admin-automazioni risposte elimina

Elimina una risposta automatica.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni risposte elimina numero:10`
- **Modulo da accendere:** Risposte automatiche (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero mostrato da /admin-automazioni risposte elenco (numero intero) | da 1 a 2000000000 |

### /admin-automazioni risposte escludi

Utenti, canali e ruoli che non fanno scattare una risposta (10 per elenco).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni risposte escludi numero:10`
- **Modulo da accendere:** Risposte automatiche (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero della risposta (numero intero) | da 1 a 2000000000 |
| `ruolo` | no | Ruolo escluso (ruolo) |  |
| `canale` | no | Canale escluso (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |
| `utente` | no | Utente escluso (membro) |  |
| `togli` | no | Toglie l'esclusione invece di metterla (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli un ruolo, un canale o un utente.
- Non esiste una risposta con quel numero.

### /admin-automazioni risposte globali

Accendi o spegni le risposte automatiche dell'owner in questo server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni risposte globali accese:True`
- **Modulo da accendere:** Risposte automatiche (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `accese` | sì | Sì: il bot usa anche le risposte comuni a tutti i server. No: solo le tue (sì o no) |  |

### /admin-automazioni risposte modifica

Cambia risposta, modo o limiti di una risposta automatica.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni risposte modifica numero:10`
- **Modulo da accendere:** Risposte automatiche (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero mostrato da /admin-automazioni risposte elenco (numero intero) | da 1 a 2000000000 |
| `risposta` | no | Nuova risposta (testo) | da 1 a 2000 caratteri |
| `modalita` | no | Nuovo modo di cercare la parola (testo) | scegli tra: parola o frase intera nel messaggio, tutto il messaggio uguale, il messaggio inizia così (il resto è {resto}), il messaggio finisce così, espressione regolare (RE2) |
| `maiuscole` | no | Le maiuscole contano? (sì o no) |  |
| `canale` | no | Solo in questo canale (canale) | tipo: testo, annunci |
| `ruolo` | no | Solo per chi ha questo ruolo (ruolo) |  |
| `ovunque` | no | Toglie il limite di canale e di ruolo (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non esiste una risposta con quel numero.
- Non hai indicato nulla da cambiare.
- Quel modo non va con la parola di questa risposta: eliminala e creala di nuovo.
- Il segnaposto … funziona solo con «il messaggio inizia così».
- La parola e la risposta non possono essere vuote o fatte di soli spazi.

### /admin-automazioni risposte mostra

Dettaglio di una risposta automatica, anche il testo grezzo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni risposte mostra numero:10`
- **Modulo da accendere:** Risposte automatiche (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero mostrato da /admin-automazioni risposte elenco (numero intero) | da 1 a 2000000000 |

**Quando dice di no, o avvisa:**

- Non esiste una risposta con quel numero.

### /admin-automazioni risposte svuota

Elimina tutte le risposte automatiche del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni risposte svuota`
- **Modulo da accendere:** Risposte automatiche (`/admin-bot setup attiva`)

### /admin-automazioni script errori

Gli ultimi 10 errori dello script di un tag.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni script errori nome:testo`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il tag (testo) | da 1 a 32 caratteri |

**Quando dice di no, o avvisa:**

- Il tag «…» non ha errori registrati.

### /admin-automazioni slash elenco

I comandi e i menu del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni slash elenco`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

### /admin-automazioni slash menu

Voci del menu col tasto destro (su un utente o un messaggio) che rispondono con un tag.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni slash menu azione:aggiungi o cambia tipo:su un utente nome:testo`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: aggiungi o cambia, togli, elenco |
| `tipo` | sì | Dove compare la voce (testo) | scegli tra: su un utente, su un messaggio |
| `nome` | sì | Il nome della voce (max 32) (testo) | da 1 a 32 caratteri |
| `tag` | no | Il tag che risponde (per aggiungere) (testo) | da 0 a 32 caratteri |

### /admin-automazioni slash pubblica

Crea un comando del server che risponde con un tag.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni slash pubblica nome:testo tag:testo`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome del comando (minuscole, cifre, - e _) (testo) | da 1 a 32 caratteri |
| `tag` | sì | Il tag che risponde (testo) | da 1 a 32 caratteri |
| `sotto` | no | Un sotto-comando: il nome diventa un gruppo (testo) | da 0 a 32 caratteri |
| `descrizione` | no | Cosa fa, come lo vedono gli altri (max 100) (testo) | da 0 a 100 caratteri |

### /admin-automazioni slash togli

Toglie un comando del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-automazioni slash togli nome:testo`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il comando (testo) | da 1 a 32 caratteri |
| `sotto` | no | Il sotto-comando, se ce l'ha (testo) | da 0 a 32 caratteri |

## admin-inviti

### /admin-inviti azzera

Cancella lo storico degli inviti e i bonus del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-inviti azzera`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

### /admin-inviti bonus

Aggiungi o togli inviti a un membro (punti dello staff).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-inviti bonus membro:@utente quanti:10`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | A chi cambiare i punti (membro) |  |
| `quanti` | sì | Quanti punti aggiungere (negativo per togliere) (numero intero) | da -10000 a 10000 |

**Quando dice di no, o avvisa:**

- Scegli un membro vero e un numero diverso da zero.

### /admin-inviti cancella

Cancella inviti: uno, quelli poco usati o quelli di un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-inviti cancella`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | no | Il codice da cancellare (testo) | da 2 a 64 caratteri |
| `usi_sotto` | no | Cancella gli inviti usati meno di tante volte (numero intero) | da 1 a 100000 |
| `canale` | no | Cancella tutti gli inviti di questo canale (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |

**Quando dice di no, o avvisa:**

- Scegli una sola cosa: un codice, gli usi sotto un numero oppure un canale.
- Per vedere gli inviti al bot serve il permesso «Gestire il server».
- Nessun invito da cancellare (i link personali dei membri non si cancellano a mano).

### /admin-inviti codici

I codici d'invito creati da un membro, a pagine da 10.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-inviti codici membro:@utente`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Di chi vedere i codici (membro) |  |
| `pagina` | no | Pagina dell'elenco (numero intero) | da 1 a 100 |

**Quando dice di no, o avvisa:**

- Per vedere gli inviti al bot serve il permesso «Gestire il server».
- … non ha codici d'invito attivi.

### /admin-inviti crea

Crea un invito senza scadenza, con nome e ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-inviti crea canale:#canale`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il canale dell'invito (canale) | tipo: testo, annunci, vocale, palco, forum, thread |
| `usi` | no | Quante volte si può usare (0 = sempre, al massimo 100) (numero intero) | da 0 a 100 |
| `etichetta` | no | Il nome del codice (testo) | da 1 a 50 caratteri |
| `ruolo` | no | Ruolo dato a chi entra con questo codice (ruolo) |  |

**Quando dice di no, o avvisa:**

- In quel canale tu non puoi creare inviti.
- In quel canale il bot non può creare inviti.
- Il server ha già … inviti, il massimo di Discord. Cancellane qualcuno con `/admin-inviti cancella`.
- Discord non ha creato l'invito. Riprova.
- Il server ha già troppi codici con un nome: toglierne qualcuno prima.

### /admin-inviti escludi

Nascondi membri o ruoli dalla classifica degli inviti.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-inviti escludi azione:aggiungi`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: aggiungi, togli, elenco |
| `utente` | no | Il membro (membro) |  |
| `ruolo` | no | Il ruolo (chi lo ha non compare) (ruolo) |  |

**Quando dice di no, o avvisa:**

- Scegli un membro o un ruolo.
- Puoi escludere al massimo … tra membri e ruoli.

### /admin-inviti esporta

Esporta ingressi, classifica o codici in un file.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-inviti esporta cosa:ingressi`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `cosa` | sì | Cosa esportare (testo) | scegli tra: ingressi, classifica, codici |
| `formato` | no | Il tipo di file (testo) | scegli tra: csv, json |

**Quando dice di no, o avvisa:**

- Non c'è niente da esportare.
- Per vedere gli inviti al bot serve il permesso «Gestire il server».

### /admin-inviti etichetta

Dai un nome a un codice, con un ruolo per chi entra.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-inviti etichetta codice:testo testo:testo`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | sì | Il codice dell'invito (testo) | da 2 a 64 caratteri |
| `testo` | sì | Il nome del codice (testo) | da 1 a 50 caratteri |
| `ruolo` | no | Ruolo dato a chi entra con questo codice (ruolo) |  |

### /admin-inviti impostazioni

Registro degli inviti, link personale e ingressi non contati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-inviti impostazioni`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Dove scrivere chi entra e con quale link (canale) | tipo: testo, annunci |
| `ruolo` | no | Solo chi ha questo ruolo può avere il link personale (ruolo) |  |
| `togli` | no | Togli il canale del registro o il ruolo (il modulo si accende con /admin-bot setup attiva) (testo) | scegli tra: canale del registro, ruolo richiesto |
| `chi` | no | Chi ha il link personale (testo) | scegli tra: tutti, chi può creare inviti, solo un ruolo, nessuno |
| `eta_minima_giorni` | no | Gli account più giovani di tanti giorni non contano (0 = spento) (numero intero) | da 0 a 365 |
| `rientri_finti` | no | Chi esce e rientra conta come ingresso non valido? (non cambia se vuoto) (sì o no) |  |

### /admin-inviti riallinea

Rileggi gli inviti da Discord e confrontali con gli ingressi salvati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-inviti riallinea`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Per vedere gli inviti al bot serve il permesso «Gestire il server».

### /admin-inviti statistiche

Quanti membri portati dagli inviti restano e sono attivi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-inviti statistiche`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

## admin-giveaway

### /admin-giveaway annulla

Annulla un giveaway in corso, senza vincitori.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-giveaway annulla id:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `id` | sì | Il giveaway da annullare (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Non c'è un giveaway in corso con quel numero.

### /admin-giveaway avvia

Avvia un giveaway.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-giveaway avvia prize:testo duration_minutes:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `prize` | sì | Cosa si vince (testo) | da 1 a 200 caratteri |
| `duration_minutes` | sì | Durata in minuti (numero intero) | da 1 a 43200 |
| `winners` | no | Numero di vincitori (default 1) (numero intero) | da 1 a 50 |
| `min_level` | no | Livello minimo richiesto (facoltativo) (numero intero) | da 0 a 1000 |
| `required_role` | no | Ruolo richiesto per partecipare (facoltativo) (ruolo) |  |
| `min_messaggi` | no | Messaggi da scrivere dopo la partenza (facoltativo) (numero intero) | da 0 a 100000 |
| `ruolo_bypass` | no | Chi ha questo ruolo salta i requisiti (ruolo) |  |
| `ruolo_extra` | no | Ruolo con più ingressi (ruolo) |  |
| `ingressi_extra` | no | Ingressi in più per il ruolo extra (numero intero) | da 0 a 20 |
| `inizia_tra` | no | Parte tra tanti minuti (facoltativo) (numero intero) | da 1 a 43200 |
| `ruolo_escluso` | no | Chi ha questo ruolo non può partecipare (ruolo) |  |
| `ruolo_premio` | no | Ruolo dato ai vincitori (ruolo) |  |
| `immagine` | no | Immagine dell'annuncio (facoltativa) (file) |  |

**Quando dice di no, o avvisa:**

- Gli ingressi extra servono a un ruolo: indica anche quale.
- Giveaway programmato: parte <t:…:R> in questo canale e dura … minuti.
- Non sono riuscito a scrivere l'annuncio nel canale: il giveaway è stato annullato.
- Giveaway avviato nel canale.
- Non posso far partire qui il giveaway: ….

### /admin-giveaway chiudi

Chiude un giveaway prima del tempo ed estrae i vincitori.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-giveaway chiudi id:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `id` | sì | Il giveaway da chiudere (numero intero) | da 1 a 2147483647 |

### /admin-giveaway elenco

I giveaway in corso nel server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-giveaway elenco`

### /admin-giveaway guidato

Crea un giveaway passo per passo: premio, durata, canale e requisiti.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-giveaway guidato`

**Quando dice di no, o avvisa:**

- Questa procedura funziona solo in un server.
- Non hai più il permesso per questa procedura. Non è stato salvato niente.

### /admin-giveaway modello

Modelli di giveaway: salva, elenca, elimina, avvia.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-giveaway modello azione:Salva (o aggiorna)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: Salva (o aggiorna), Elenca, Elimina, Avvia un giveaway dal modello |
| `nome` | no | Nome del modello (testo) | da 1 a 32 caratteri |
| `premio` | no | Cosa si vince (testo) | da 1 a 200 caratteri |
| `vincitori` | no | Numero di vincitori (numero intero) | da 1 a 50 |
| `durata_minuti` | no | Durata in minuti (numero intero) | da 1 a 43200 |
| `min_livello` | no | Livello minimo (numero intero) | da 0 a 1000 |
| `ruolo_richiesto` | no | Ruolo richiesto (ruolo) |  |
| `min_messaggi` | no | Messaggi richiesti dopo la partenza (numero intero) | da 0 a 100000 |
| `ruolo_bypass` | no | Ruolo che salta i requisiti (ruolo) |  |
| `ruolo_extra` | no | Ruolo con più ingressi (ruolo) |  |
| `ingressi_extra` | no | Ingressi in più per il ruolo extra (numero intero) | da 0 a 20 |
| `inizia_tra` | no | Parte tra tanti minuti (solo avvia) (numero intero) | da 1 a 43200 |
| `ruolo_escluso` | no | Chi ha questo ruolo non può partecipare (ruolo) |  |
| `ruolo_premio` | no | Ruolo dato ai vincitori (ruolo) |  |
| `immagine` | no | Immagine dell'annuncio (facoltativa) (file) |  |

**Quando dice di no, o avvisa:**

- Indica il nome del modello.
- Modello eliminato.
- Questo modello non esiste.
- Nessun modello salvato.
- Per salvare servono almeno il premio e la durata.
- Gli ingressi extra servono a un ruolo: indica anche quale.
- Ci sono già 25 modelli: eliminane uno prima.
- Giveaway programmato: parte <t:…:R> in questo canale e dura … minuti.
- Non sono riuscito a scrivere l'annuncio nel canale: il giveaway è stato annullato.
- Giveaway avviato nel canale.
- Non posso far partire qui il giveaway: ….

### /admin-giveaway modifica

Cambia durata, vincitori, premio o immagine di un giveaway.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-giveaway modifica id:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `id` | sì | Il giveaway da cambiare (numero intero) | da 1 a 2147483647 |
| `durata` | no | Minuti da adesso alla fine (se non è partito: la durata) (numero intero) | da 1 a 43200 |
| `vincitori` | no | Nuovo numero di vincitori (numero intero) | da 1 a 50 |
| `premio` | no | Nuovo premio (testo) | da 1 a 200 caratteri |
| `immagine` | no | Nuova immagine (file) |  |

**Quando dice di no, o avvisa:**

- Dimmi cosa cambiare: durata, vincitori, premio o immagine.
- Questo giveaway non c'è o è già finito.

### /admin-giveaway opzioni

Aspetto, messaggi, log e ruoli esclusi dei giveaway.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-giveaway opzioni`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale_log` | no | Dove scrivere la fine di ogni giveaway (canale) | tipo: testo, annunci |
| `senza_log` | no | Smetti di scrivere nel canale di log (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nel canale … al bot servono «Vedere il canale», «Inviare messaggi» e «Incorporare link».

### /admin-giveaway partecipanti

Chi partecipa a un giveaway, a pagine da 20.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-giveaway partecipanti id:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `id` | sì | Il numero del giveaway (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Non trovo questo giveaway.

### /admin-giveaway programmati

Giveaway programmati: elenca (anche quelli in errore) o annulla.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-giveaway programmati azione:Elenca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: Elenca, Annulla |
| `numero` | no | Numero del giveaway (solo annulla) (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Giveaway … annullato.
- Nessun giveaway programmato con questo numero (o è già partito).
- Nessun giveaway programmato.
- Indica il numero del giveaway da annullare (lo vedi nell'elenco).
