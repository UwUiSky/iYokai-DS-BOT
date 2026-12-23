<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-log.md)

# /admin-log

Il registro di ciò che succede: messaggi cancellati, ruoli cambiati, ingressi, sanzioni. Serve a capire **chi ha fatto cosa**. Il canale deve vederlo solo lo staff.

16 comandi · Categoria: [Log](Comandi-Log.md) · Guida: [Log](Log.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Dove arrivano i log](#dove-arrivano-i-log)**

- [`/admin-log crea-canali`](#admin-log-crea-canali): Crea una categoria privata con un canale per ogni tipo di log.
- [`/admin-log crea-forum`](#admin-log-crea-forum): Crea un forum privato per i log: un post per ogni tipo.
- [`/admin-log canale`](#admin-log-canale): Imposta il canale (o il forum) dei log del server.
- [`/admin-log rotta`](#admin-log-rotta): Manda un solo tipo di evento in un canale tutto suo. Senza canale, torna al canale del gruppo.
- [`/admin-log vista-forum`](#admin-log-vista-forum): Un forum con un post per canale o per caso. Senza forum, la vista si spegne.
- [`/admin-log stato`](#admin-log-stato): Mostra dove vanno i log del server.

**[Cosa registrare](#cosa-registrare)**

- [`/admin-log eventi`](#admin-log-eventi): Accendi o spegni ogni singolo evento dei log.
- [`/admin-log ignora`](#admin-log-ignora): Cosa i log non registrano (canali, utenti, ruoli; testi solo per i messaggi).
- [`/admin-log formato`](#admin-log-formato): Scrivi tu il testo di un evento di log, con i segnaposto. Senza testo, torna al testo di prima.
- [`/admin-log webhook`](#admin-log-webhook): Manda i log da un webhook del canale, raggruppati, con limiti suoi.

**[Cercare nel passato](#cercare-nel-passato)**

- [`/admin-log cerca utente`](#admin-log-cerca-utente): Mostra lo storico eventi di un utente.
- [`/admin-log cerca canale`](#admin-log-cerca-canale): Mostra lo storico eventi di un canale.
- [`/admin-log cerca ruolo`](#admin-log-cerca-ruolo): Mostra lo storico eventi di un ruolo.
- [`/admin-log esporta`](#admin-log-esporta): Esporta lo storico eventi completo del server come file JSON.

**[Salvare una conversazione](#salvare-una-conversazione)**

- [`/admin-log archivio-canale`](#admin-log-archivio-canale): Scarica in un file gli ultimi messaggi di un canale, anche quelli appena cancellati.
- [`/admin-log istantanea`](#admin-log-istantanea): Un canale in una pagina web privata che scade. Crea, elenca o togli.

## Dove arrivano i log

### /admin-log crea-canali

**Crea una categoria privata con un canale per ogni tipo di log.**

La via più rapida: crea una categoria privata con un canale per ogni tipo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log crea-canali`

**Quando dice di no, o avvisa:**

- Mi mancano dei permessi nel server: …
- Il server è quasi al limite di … canali: non c'è posto per … canali nuovi.
- Non sono riuscito a creare tutti i canali (controlla i miei permessi).
- Creati: …

### /admin-log crea-forum

**Crea un forum privato per i log: un post per ogni tipo.**

Come sopra, ma in un solo forum con un post per tipo: più ordinato se hai pochi canali liberi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log crea-forum`

**Quando dice di no, o avvisa:**

- Mi mancano dei permessi nel server: …
- Il server ha già … canali.
- Non sono riuscito a creare il forum. Servono le Community attive sul server e il permesso Gestire i canali.

### /admin-log canale

**Imposta il canale (o il forum) dei log del server.**

Sceglie a mano un canale o un forum per un tipo di log.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-log canale channel:#log-messaggi tipo:Messaggi cancellati e modificati`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Canale di testo o forum dove verranno inviati i log (canale) | tipo: testo, annunci, forum, thread |
| `tipo` | no | Che cosa inviare nel canale (default: eventi del server) (testo) | scegli tra: Eventi del server, Messaggi cancellati e modificati, Entrate e uscite dai vocali, Canali, inviti e impostazioni del server, Sanzioni di moderazione |

**Quando dice di no, o avvisa:**

- Mi mancano i permessi in …: servono Vedere il canale, Inviare messaggi, Incorporare link e, per un forum, Creare post e Inviare messaggi nei post.
- Le sanzioni vanno in un canale di testo, non in un forum.

### /admin-log rotta

**Manda un solo tipo di evento in un canale tutto suo. Senza canale, torna al canale del gruppo.**

Sposta **un solo evento** in un canale suo, lasciando gli altri dove sono.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-log rotta evento:Ban e sban canale:#ban`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `evento` | sì | L'evento di log da spostare (testo) | scegli tra: Ingressi nel server, Uscite ed espulsioni, Ban e sban, Ruoli dati e tolti ai membri, Nickname, Timeout, Nome utente, nome visualizzato, avatar, Messaggi cancellati, Messaggi modificati, Inviti scritti nei messaggi, Messaggi fissati e tolti, Ruoli creati, modificati, eliminati, Canali creati, modificati, spostati, Inviti creati, eliminati, usati, Webhook, Emoji e sticker, Thread, Suoni della soundboard, Impostazioni del server, Palchi (stage), Entrate, uscite e cambi di vocale, Mutati e assordati dal server, Microfono e audio spenti da soli, Scollegati o spostati da un moderatore, Comandi dello staff usati |
| `canale` | no | Il canale di testo dove scriverlo (vuoto: toglie la scelta) (canale) | tipo: testo, annunci |

### /admin-log vista-forum

**Un forum con un post per canale o per caso. Senza forum, la vista si spegne.**

In più rispetto ai log normali, un forum con un post per ogni canale o per ogni caso di moderazione: tutta la storia di una cosa in un posto solo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-log vista-forum dimensione:Un post per caso di moderazione forum:#storie`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `dimensione` | sì | Cosa ha un post: ogni canale o ogni caso di moderazione (testo) | scegli tra: Un post per canale, Un post per caso di moderazione |
| `forum` | no | Il forum scelto (vuoto: spegne questa vista) (canale) | tipo: forum, thread |

**Quando dice di no, o avvisa:**

- Vista spenta. I post già creati restano nel forum.
- Questa vista non era accesa.

### /admin-log stato

**Mostra dove vanno i log del server.**

Dove va ogni tipo di log e se il bot riesce a scriverci.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log stato`

**Quando dice di no, o avvisa:**

- Nessun canale di log configurato. Usa `/admin-log canale`.

## Cosa registrare

### /admin-log eventi

**Accendi o spegni ogni singolo evento dei log.**

Apre un pannello dove accendere o spegnere ogni singolo evento.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log eventi`

**Quando dice di no, o avvisa:**

- Tutti gli eventi dei log sono accesi. Scegli nel menu quelli da tenere.

### /admin-log ignora

**Cosa i log non registrano (canali, utenti, ruoli; testi solo per i messaggi).**

Canali, persone o ruoli che non vanno registrati, o messaggi che iniziano in un certo modo (per esempio i comandi di un altro bot).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-log ignora azione:Aggiungi canale:#comandi-bot`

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

### /admin-log formato

**Scrivi tu il testo di un evento di log, con i segnaposto. Senza testo, torna al testo di prima.**

Riscrive il testo di un evento con segnaposto come `{utente}`, `{canale}`, `{data}`. Senza testo torna quello di base.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-log formato evento:Ingressi nel server testo:{utente} è entrato {data} data:Relativa (3 ore fa)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `evento` | sì | L'evento di log da riscrivere (testo) | scegli tra: Ingressi nel server, Uscite ed espulsioni, Ban e sban, Ruoli dati e tolti ai membri, Nickname, Timeout, Nome utente, nome visualizzato, avatar, Messaggi cancellati, Messaggi modificati, Inviti scritti nei messaggi, Messaggi fissati e tolti, Ruoli creati, modificati, eliminati, Canali creati, modificati, spostati, Inviti creati, eliminati, usati, Webhook, Emoji e sticker, Thread, Suoni della soundboard, Impostazioni del server, Palchi (stage), Entrate, uscite e cambi di vocale, Mutati e assordati dal server, Microfono e audio spenti da soli, Scollegati o spostati da un moderatore, Comandi dello staff usati |
| `testo` | no | Il testo (fino a 300 caratteri) con segnaposto come {utente} o {canale} (testo) | da 1 a 300 caratteri |
| `data` | no | Come mostrare {data} (default: data e ora breve) (testo) | scegli tra: Data e ora breve, Data e ora lunga, Solo data breve, Solo data lunga, Solo ora breve, Solo ora lunga, Relativa (3 ore fa) |

**Quando dice di no, o avvisa:**

- Questo evento non esiste.

### /admin-log webhook

**Manda i log da un webhook del canale, raggruppati, con limiti suoi.**

I log escono raggruppati, più in fretta e con meno messaggi. Utile nei server molto attivi. Spegnerlo cancella i webhook creati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-log webhook attivo:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | no | Sì per accendere, no per spegnere (e cancellare i webhook creati) (sì o no) |  |
| `a_nome_utente` | no | Sì: i log dei messaggi escono col nome e l'avatar di chi ha scritto (base: no) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli almeno un'opzione: `attivo` o `a_nome_utente`.
- Prima accendi i log via webhook (`attivo: sì`): i log a nome utente escono da lì.
- Il bot non può salvare i token dei webhook in modo sicuro (manca la chiave di cifratura): avvisa il proprietario del bot.
- Mi manca il permesso «Gestisci webhook» nel server: dammelo e riprova.

## Cercare nel passato

### /admin-log cerca utente

**Mostra lo storico eventi di un utente.**

Cosa è successo a una persona, o per mano sua.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-log cerca utente member:@Luca giorni:7`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `member` | sì | L'utente da consultare (membro) |  |
| `limit` | no | Quante voci mostrare (default 15, massimo 25) (numero intero) | da 1 a 25 |
| `giorni` | no | Solo gli ultimi N giorni (1-180) (numero intero) | da 1 a 180 |

**Quando dice di no, o avvisa:**

- Nessun evento registrato per …….

### /admin-log cerca canale

**Mostra lo storico eventi di un canale.**

La storia di un canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-log cerca canale channel:#generale limit:25`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Il canale da consultare (canale) | tipo: testo, annunci |
| `limit` | no | Quante voci mostrare (default 15, massimo 25) (numero intero) | da 1 a 25 |
| `giorni` | no | Solo gli ultimi N giorni (1-180) (numero intero) | da 1 a 180 |

**Quando dice di no, o avvisa:**

- Nessun evento registrato per …….

### /admin-log cerca ruolo

**Mostra lo storico eventi di un ruolo.**

Chi l'ha dato, tolto o modificato.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-log cerca ruolo ruolo:@Moderatore`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Il ruolo da consultare (ruolo) |  |
| `limit` | no | Quante voci mostrare (default 15, massimo 25) (numero intero) | da 1 a 25 |
| `giorni` | no | Solo gli ultimi N giorni (1-180) (numero intero) | da 1 a 180 |

**Quando dice di no, o avvisa:**

- Nessun evento registrato per …….

### /admin-log esporta

**Esporta lo storico eventi completo del server come file JSON.**

Tutto lo storico in un file JSON. Se è enorme si ferma e dice da che punto manca.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-log esporta`

**Quando dice di no, o avvisa:**

- Il lavoro è durato troppo per questa risposta e non posso scriverti in DM: apri i messaggi privati e rilancia il comando.
- Non sono riuscito a inviare il file dell'export. Riprova tra poco.

## Salvare una conversazione

### /admin-log archivio-canale

**Scarica in un file gli ultimi messaggi di un canale, anche quelli appena cancellati.**

Un file con gli ultimi messaggi di un canale, **anche quelli appena cancellati** che il bot ricorda ancora.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-log archivio-canale canale:#generale messaggi:500`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il canale da archiviare (canale) | tipo: testo, annunci |
| `messaggi` | no | Quanti messaggi, dai più recenti (default 200, massimo 20000) (numero intero) | da 1 a 20000 |

**Quando dice di no, o avvisa:**

- Non puoi leggere la cronologia di quel canale.
- Non posso leggere la cronologia di quel canale (mi serve «Leggere la cronologia»).
- Sto già preparando un archivio per questo server. Riprova quando è pronto.
- Non sono riuscito a mandare il file. Riprova tra poco.

### /admin-log istantanea

**Un canale in una pagina web privata che scade. Crea, elenca o togli.**

Mette i messaggi di un canale in una pagina web privata che scade da sola, al massimo dopo 7 giorni. Scegli chi può aprirla. Serve il pannello web.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-log istantanea azione:Crea canale:#generale messaggi:100 giorni:3`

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
