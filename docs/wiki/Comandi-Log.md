<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

# Comandi: Log

16 comandi. Come si configura e si usa: [Log](Log.md). Come leggere le schede: [Come si leggono i comandi](Come-si-leggono-i-comandi.md).

| Comando | Cosa fa |
|---|---|
| [`/admin-log archivio-canale`](#admin-log-archivio-canale) | Scarica in un file gli ultimi messaggi di un canale, anche quelli appena cancellati. |
| [`/admin-log canale`](#admin-log-canale) | Imposta il canale (o il forum) dei log del server. |
| [`/admin-log cerca canale`](#admin-log-cerca-canale) | Mostra lo storico eventi di un canale. |
| [`/admin-log cerca ruolo`](#admin-log-cerca-ruolo) | Mostra lo storico eventi di un ruolo. |
| [`/admin-log cerca utente`](#admin-log-cerca-utente) | Mostra lo storico eventi di un utente. |
| [`/admin-log crea-canali`](#admin-log-crea-canali) | Crea una categoria privata con un canale per ogni tipo di log. |
| [`/admin-log crea-forum`](#admin-log-crea-forum) | Crea un forum privato per i log: un post per ogni tipo. |
| [`/admin-log esporta`](#admin-log-esporta) | Esporta lo storico eventi completo del server come file JSON. |
| [`/admin-log eventi`](#admin-log-eventi) | Accendi o spegni ogni singolo evento dei log. |
| [`/admin-log formato`](#admin-log-formato) | Scrivi tu il testo di un evento di log, con i segnaposto. Senza testo, torna al testo di prima. |
| [`/admin-log ignora`](#admin-log-ignora) | Cosa i log non registrano (canali, utenti, ruoli; testi solo per i messaggi). |
| [`/admin-log istantanea`](#admin-log-istantanea) | Un canale in una pagina web privata che scade. Crea, elenca o togli. |
| [`/admin-log rotta`](#admin-log-rotta) | Manda un solo tipo di evento in un canale tutto suo. Senza canale, torna al canale del gruppo. |
| [`/admin-log stato`](#admin-log-stato) | Mostra dove vanno i log del server. |
| [`/admin-log vista-forum`](#admin-log-vista-forum) | Un forum con un post per canale o per caso. Senza forum, la vista si spegne. |
| [`/admin-log webhook`](#admin-log-webhook) | Manda i log da un webhook del canale, raggruppati, con limiti suoi. |

### /admin-log archivio-canale

Scarica in un file gli ultimi messaggi di un canale, anche quelli appena cancellati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log archivio-canale canale:#canale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il canale da archiviare (canale) | tipo: testo, annunci |
| `messaggi` | no | Quanti messaggi, dai più recenti (default 200, massimo 20000) (numero intero) | da 1 a 20000 |

**Quando dice di no, o avvisa:**

- Non puoi leggere la cronologia di quel canale.
- Non posso leggere la cronologia di quel canale (mi serve «Leggere la cronologia»).
- Sto già preparando un archivio per questo server. Riprova quando è pronto.
- Non sono riuscito a mandare il file. Riprova tra poco.

### /admin-log canale

Imposta il canale (o il forum) dei log del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log canale channel:#canale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Canale di testo o forum dove verranno inviati i log (canale) | tipo: testo, annunci, forum, thread |
| `tipo` | no | Che cosa inviare nel canale (default: eventi del server) (testo) | scegli tra: Eventi del server, Messaggi cancellati e modificati, Entrate e uscite dai vocali, Canali, inviti e impostazioni del server, Sanzioni di moderazione |

**Quando dice di no, o avvisa:**

- Mi mancano i permessi in …: servono Vedere il canale, Inviare messaggi, Incorporare link e, per un forum, Creare post e Inviare messaggi nei post.
- Le sanzioni vanno in un canale di testo, non in un forum.

### /admin-log cerca canale

Mostra lo storico eventi di un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log cerca canale channel:#canale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Il canale da consultare (canale) | tipo: testo, annunci |
| `limit` | no | Quante voci mostrare (default 15, massimo 25) (numero intero) | da 1 a 25 |
| `giorni` | no | Solo gli ultimi N giorni (1-180) (numero intero) | da 1 a 180 |

**Quando dice di no, o avvisa:**

- Nessun evento registrato per …….

### /admin-log cerca ruolo

Mostra lo storico eventi di un ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log cerca ruolo ruolo:@ruolo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Il ruolo da consultare (ruolo) |  |
| `limit` | no | Quante voci mostrare (default 15, massimo 25) (numero intero) | da 1 a 25 |
| `giorni` | no | Solo gli ultimi N giorni (1-180) (numero intero) | da 1 a 180 |

**Quando dice di no, o avvisa:**

- Nessun evento registrato per …….

### /admin-log cerca utente

Mostra lo storico eventi di un utente.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log cerca utente member:@utente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | L'utente da consultare (membro) |  |
| `limit` | no | Quante voci mostrare (default 15, massimo 25) (numero intero) | da 1 a 25 |
| `giorni` | no | Solo gli ultimi N giorni (1-180) (numero intero) | da 1 a 180 |

**Quando dice di no, o avvisa:**

- Nessun evento registrato per …….

### /admin-log crea-canali

Crea una categoria privata con un canale per ogni tipo di log.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log crea-canali`

**Quando dice di no, o avvisa:**

- Mi mancano dei permessi nel server: …
- Il server è quasi al limite di … canali: non c'è posto per … canali nuovi.
- Non sono riuscito a creare tutti i canali (controlla i miei permessi).
- Creati: …

### /admin-log crea-forum

Crea un forum privato per i log: un post per ogni tipo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log crea-forum`

**Quando dice di no, o avvisa:**

- Mi mancano dei permessi nel server: …
- Il server ha già … canali.
- Non sono riuscito a creare il forum. Servono le Community attive sul server e il permesso Gestire i canali.

### /admin-log esporta

Esporta lo storico eventi completo del server come file JSON.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log esporta`

**Quando dice di no, o avvisa:**

- Il lavoro è durato troppo per questa risposta e non posso scriverti in DM: apri i messaggi privati e rilancia il comando.
- Non sono riuscito a inviare il file dell'export. Riprova tra poco.

### /admin-log eventi

Accendi o spegni ogni singolo evento dei log.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log eventi`

**Quando dice di no, o avvisa:**

- Tutti gli eventi dei log sono accesi. Scegli nel menu quelli da tenere.

### /admin-log formato

Scrivi tu il testo di un evento di log, con i segnaposto. Senza testo, torna al testo di prima.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log formato evento:Ingressi nel server`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `evento` | sì | L'evento di log da riscrivere (testo) | scegli tra: Ingressi nel server, Uscite ed espulsioni, Ban e sban, Ruoli dati e tolti ai membri, Nickname, Timeout, Nome utente, nome visualizzato, avatar, Messaggi cancellati, Messaggi modificati, Inviti scritti nei messaggi, Messaggi fissati e tolti, Ruoli creati, modificati, eliminati, Canali creati, modificati, spostati, Inviti creati, eliminati, usati, Webhook, Emoji e sticker, Thread, Suoni della soundboard, Impostazioni del server, Palchi (stage), Entrate, uscite e cambi di vocale, Mutati e assordati dal server, Microfono e audio spenti da soli, Scollegati o spostati da un moderatore, Comandi dello staff usati |
| `testo` | no | Il testo (fino a 300 caratteri) con segnaposto come {utente} o {canale} (testo) | da 1 a 300 caratteri |
| `data` | no | Come mostrare {data} (default: data e ora breve) (testo) | scegli tra: Data e ora breve, Data e ora lunga, Solo data breve, Solo data lunga, Solo ora breve, Solo ora lunga, Relativa (3 ore fa) |

**Quando dice di no, o avvisa:**

- Questo evento non esiste.

### /admin-log ignora

Cosa i log non registrano (canali, utenti, ruoli; testi solo per i messaggi).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log ignora azione:Aggiungi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Aggiungere, togliere o vedere l'elenco (testo) | scegli tra: Aggiungi, Togli, Elenco |
| `canale` | no | Canale o categoria da ignorare (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |
| `utente` | no | Utente da ignorare (membro) |  |
| `prefisso` | no | Messaggi che iniziano così (fino a 20 caratteri) (testo) | da 1 a 20 caratteri |
| `ruolo` | no | Chi ha questo ruolo (ruolo) |  |
| `espressione` | no | Espressione regolare (fino a 100 caratteri, al massimo 5) (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Hai già … espressioni: toglierne una prima.
- Hai già … voci: toglierne qualcuna prima.

### /admin-log istantanea

Un canale in una pagina web privata che scade. Crea, elenca o togli.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log istantanea azione:Crea`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Creare una istantanea, vedere quelle attive o toglierne una (testo) | scegli tra: Crea, Elenco, Togli |
| `canale` | no | Il canale (per creare) (canale) | tipo: testo, annunci |
| `messaggi` | no | Quanti messaggi, dai più recenti (default 100, massimo 200) (numero intero) | da 1 a 200 |
| `giorni` | no | Per quanti giorni resta aperta (default 3, massimo 7) (numero intero) | da 1 a 7 |
| `accesso` | no | Chi può vederla (default: solo chi gestisce il server) (testo) | scegli tra: Solo chi gestisce il server, Chi gestisce il server e chi ha un ruolo, I membri del server con il link |
| `ruolo` | no | Il ruolo che la può vedere (serve con «ruolo») (ruolo) |  |
| `codice` | no | Il numero dell'istantanea (per toglierla) (numero intero) | da 1 a 1000000000000000 |

**Quando dice di no, o avvisa:**

- Nessuna istantanea attiva.
- Per toglierla serve il numero (lo vedi con «Elenco»).
- Scegli il canale da fotografare.
- Con «ruolo» scegli un ruolo del server (non @everyone).
- Il pannello web non ha un indirizzo pubblico: non posso fare un link. Per un file usa `/admin-log archivio-canale`.
- Non puoi leggere la cronologia di quel canale.
- Non posso leggere la cronologia di quel canale (mi serve «Leggere la cronologia»).
- Questo canale è tra quelli che i log ignorano: non faccio l'istantanea.
- Sto già preparando un'istantanea per questo server: riprova tra poco.

### /admin-log rotta

Manda un solo tipo di evento in un canale tutto suo. Senza canale, torna al canale del gruppo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log rotta evento:Ingressi nel server`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `evento` | sì | L'evento di log da spostare (testo) | scegli tra: Ingressi nel server, Uscite ed espulsioni, Ban e sban, Ruoli dati e tolti ai membri, Nickname, Timeout, Nome utente, nome visualizzato, avatar, Messaggi cancellati, Messaggi modificati, Inviti scritti nei messaggi, Messaggi fissati e tolti, Ruoli creati, modificati, eliminati, Canali creati, modificati, spostati, Inviti creati, eliminati, usati, Webhook, Emoji e sticker, Thread, Suoni della soundboard, Impostazioni del server, Palchi (stage), Entrate, uscite e cambi di vocale, Mutati e assordati dal server, Microfono e audio spenti da soli, Scollegati o spostati da un moderatore, Comandi dello staff usati |
| `canale` | no | Il canale di testo dove scriverlo (vuoto: toglie la scelta) (canale) | tipo: testo, annunci |

### /admin-log stato

Mostra dove vanno i log del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log stato`

**Quando dice di no, o avvisa:**

- Nessun canale di log configurato. Usa `/admin-log canale`.

### /admin-log vista-forum

Un forum con un post per canale o per caso. Senza forum, la vista si spegne.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log vista-forum dimensione:Un post per canale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `dimensione` | sì | Cosa ha un post: ogni canale o ogni caso di moderazione (testo) | scegli tra: Un post per canale, Un post per caso di moderazione |
| `forum` | no | Il forum scelto (vuoto: spegne questa vista) (canale) | tipo: forum, thread |

**Quando dice di no, o avvisa:**

- Vista spenta. I post già creati restano nel forum.
- Questa vista non era accesa.

### /admin-log webhook

Manda i log da un webhook del canale, raggruppati, con limiti suoi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log webhook`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | no | Sì per accendere, no per spegnere (e cancellare i webhook creati) (sì o no) |  |
| `a_nome_utente` | no | Sì: i log dei messaggi escono col nome e l'avatar di chi ha scritto (base: no) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli almeno un'opzione: `attivo` o `a_nome_utente`.
- Prima accendi i log via webhook (`attivo: sì`): i log a nome utente escono da lì.
- Il bot non può salvare i token dei webhook in modo sicuro (manca la chiave di cifratura): avvisa il proprietario del bot.
- Mi manca il permesso «Gestisci webhook» nel server: dammelo e riprova.
