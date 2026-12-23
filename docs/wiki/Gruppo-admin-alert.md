<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-alerts.md)

# /admin-alert

Il bot avvisa quando uno streamer va in diretta, esce un video, un post, un episodio. Ogni avviso ha un codice (`TW-2`, `RSS-1`): serve per cambiarlo o toglierlo.

29 comandi · Categoria: [Avvisi da Twitch, YouTube, Kick e altri](Comandi-Avvisi.md) · Guida: [Avvisi](Avvisi.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Dirette](#dirette)**

- [`/admin-alert piattaforme twitch`](#admin-alert-piattaforme-twitch): Avvisa quando uno streamer Twitch va live.
- [`/admin-alert piattaforme kick`](#admin-alert-piattaforme-kick): Avvisa quando un canale Kick va in diretta.
- [`/admin-alert piattaforme youtube-live`](#admin-alert-piattaforme-youtube-live): Avvisa quando un canale YouTube va live.
- [`/admin-alert picarto`](#admin-alert-picarto): Avvisa quando un canale Picarto va in diretta.
- [`/admin-alert diretta`](#admin-alert-diretta): Controlla ora se un canale Twitch, Kick o YouTube è in diretta.
- [`/admin-alert eventi-twitch`](#admin-alert-eventi-twitch): Crea eventi Discord dal calendario di un canale Twitch.

**[Video, post, podcast e notizie](#video-post-podcast-e-notizie)**

- [`/admin-alert youtube`](#admin-alert-youtube): Aggiungi un canale YouTube da qualsiasi link: video, Short, @nome, playlist.
- [`/admin-alert bluesky`](#admin-alert-bluesky): Avvisa dei nuovi post di un profilo Bluesky.
- [`/admin-alert subreddit`](#admin-alert-subreddit): Avvisa dei nuovi post di un subreddit, come testo o embed.
- [`/admin-alert podcast`](#admin-alert-podcast): Cerca un podcast per nome e avvisa dei nuovi episodi.
- [`/admin-alert feed-noto`](#admin-alert-feed-noto): Notizie di anime e manga o giochi gratis, da feed già scelti.
- [`/admin-alert piattaforme feed`](#admin-alert-piattaforme-feed): Segui un feed RSS/Atom.
- [`/admin-alert piattaforme webhook`](#admin-alert-piattaforme-webhook): Crea un webhook per pubblicare da servizi esterni.
- [`/admin-alert piattaforme guida-social`](#admin-alert-piattaforme-guida-social): Avvisi per TikTok, Instagram e X.

**[Cambiare un avviso](#cambiare-un-avviso)**

- [`/admin-alert piattaforme elenco`](#admin-alert-piattaforme-elenco): Elenca gli avvisi del server.
- [`/admin-alert messaggio`](#admin-alert-messaggio): Cambia il testo di un avviso (anche Twitch, YouTube, Kick).
- [`/admin-alert formato`](#admin-alert-formato): Testo o embed, embed salvato come modello, Short di YouTube.
- [`/admin-alert piattaforme opzioni`](#admin-alert-piattaforme-opzioni): Opzioni di un avviso: ruolo, fine diretta, bottone.
- [`/admin-alert sposta`](#admin-alert-sposta): Sposta un avviso in un altro canale.
- [`/admin-alert piattaforme rimuovi`](#admin-alert-piattaforme-rimuovi): Rimuove un avviso o un webhook.
- [`/admin-alert ferma-tutti`](#admin-alert-ferma-tutti): Cancella tutti gli avvisi del server o di un canale (con conferma).

**[Ruolo «in diretta» ai membri](#ruolo-in-diretta-ai-membri)**

- [`/admin-alert piattaforme ruolo-live`](#admin-alert-piattaforme-ruolo-live): Ruolo dato a chi è in diretta.
- [`/admin-alert ruolo-live aggiungi`](#admin-alert-ruolo-live-aggiungi): Nuova regola: dà un ruolo a chi va in diretta.
- [`/admin-alert ruolo-live elenco`](#admin-alert-ruolo-live-elenco): Le regole del ruolo «in diretta» del server.
- [`/admin-alert ruolo-live filtri`](#admin-alert-ruolo-live-filtri): Parole del titolo, giochi e ruolo richiesto di una regola.
- [`/admin-alert ruolo-live annuncio`](#admin-alert-ruolo-live-annuncio): Annuncia in un canale chi va in diretta.
- [`/admin-alert ruolo-live esclusi`](#admin-alert-ruolo-live-esclusi): Membri o ruoli che non ricevono mai il ruolo di una regola.
- [`/admin-alert ruolo-live eccezioni`](#admin-alert-ruolo-live-eccezioni): Membri che ricevono il ruolo anche senza le parole o il gioco.
- [`/admin-alert ruolo-live rimuovi`](#admin-alert-ruolo-live-rimuovi): Toglie una regola del ruolo «in diretta».

## Dirette

### /admin-alert piattaforme twitch

**Avvisa quando uno streamer Twitch va live.**

Quando uno streamer va in diretta su Twitch. Scrivi il nome utente, non l'indirizzo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert piattaforme twitch twitch_login:iyokai channel:#dirette label:iYokai`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `twitch_login` | sì | Nome utente Twitch (non l'URL) (testo) | da 1 a 25 caratteri |
| `channel` | sì | Dove pubblicare (canale) | tipo: testo, annunci |
| `label` | sì | Nome usato nel messaggio (testo) | da 1 a 100 caratteri |

### /admin-alert piattaforme kick

**Avvisa quando un canale Kick va in diretta.**

Lo stesso per Kick.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert piattaforme kick kick:iyokai channel:#dirette label:iYokai`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `kick` | sì | Nome del canale Kick o link (testo) | da 1 a 100 caratteri |
| `channel` | sì | Dove pubblicare (canale) | tipo: testo, annunci |
| `label` | sì | Nome usato nel messaggio (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Nome del canale Kick non valido: usa solo lettere, numeri, `_` e `-` (oppure il link kick.com/nome).

### /admin-alert piattaforme youtube-live

**Avvisa quando un canale YouTube va live.**

Le **dirette** di YouTube. Serve l'ID del canale (`UC…`).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert piattaforme youtube-live youtube_channel_id:UCxxxxxxxxxxxxxxxxxxxxxx channel:#dirette label:iYokai`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `youtube_channel_id` | sì | ID del canale YouTube (UC…, non l'URL) (testo) | da 1 a 100 caratteri |
| `channel` | sì | Dove pubblicare (canale) | tipo: testo, annunci |
| `label` | sì | Nome usato nel messaggio (testo) | da 1 a 100 caratteri |

### /admin-alert picarto

**Avvisa quando un canale Picarto va in diretta.**

Le dirette di disegno su Picarto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert picarto canale_picarto:nomeartista canale:#dirette etichetta:Nome Artista`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale_picarto` | sì | Il nome del canale su Picarto (testo) | da 2 a 100 caratteri |
| `canale` | sì | Dove pubblicare (canale) | tipo: testo, annunci |
| `etichetta` | sì | Nome usato nel messaggio (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Nome Picarto non valido: lettere, numeri e trattino basso.
- Questo server ha già il massimo di avvisi in tutto. Rimuovine qualcuno con `/admin-alert piattaforme rimuovi`.
- Nel canale … il bot non può scrivere con gli embed: controlla i permessi.

### /admin-alert diretta

**Controlla ora se un canale Twitch, Kick o YouTube è in diretta.**

Controlla **adesso** se qualcuno è in diretta, senza creare un avviso.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert diretta servizio:Twitch nome:iyokai`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `servizio` | sì | Dove controllare (testo) | scegli tra: Twitch, Kick, Youtube |
| `nome` | sì | Nome utente (Twitch), nome del canale (Kick) o ID del canale (YouTube, UC…) (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Nome non valido per quel servizio. YouTube vuole l'ID del canale (inizia con UC).
- Aspetta ancora … secondi prima di un altro controllo.

### /admin-alert eventi-twitch

**Crea eventi Discord dal calendario di un canale Twitch.**

Crea gli eventi del server dal calendario di un canale Twitch già seguito.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert eventi-twitch id_avviso:TW-2 attivo:True`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `id_avviso` | sì | ID dell'avviso Twitch, es. TW-2 (testo) | da 1 a 20 caratteri |
| `attivo` | sì | Accendi o spegni gli eventi dal calendario (sì o no) |  |

**Quando dice di no, o avvisa:**

- Gli eventi dal calendario valgono solo per gli avvisi Twitch (TW-n).
- Al bot serve il permesso «Gestisci eventi» per creare gli eventi.
- Formato ID non valido. Usa quello di `/admin-alert piattaforme elenco`, es. RSS-3, TW-2, YT-1 o KK-4.
- Nessuna sottoscrizione trovata con questo ID in questo server.

## Video, post, podcast e notizie

Si controllano ogni 5 minuti. La prima volta il bot si segna ciò che c'è già, senza pubblicarlo.

### /admin-alert youtube

**Aggiungi un canale YouTube da qualsiasi link: video, Short, @nome, playlist.**

I **video** nuovi. Va bene qualsiasi link: del canale, di un video, di uno Short.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert youtube link:https://youtube.com/@iyokai canale:#video etichetta:iYokai`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `link` | sì | Un link di YouTube (video, Short, canale, @nome, playlist) o l'ID del canale (testo) | da 3 a 300 caratteri |
| `canale` | sì | Dove pubblicare (canale) | tipo: testo, annunci |
| `etichetta` | sì | Nome usato nel messaggio (testo) | da 1 a 100 caratteri |
| `anche_live` | no | Avvisa anche quando va in diretta (serve YOUTUBE_API_KEY del bot) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non riesco a ricavare il canale da quel link. Prova con il link del canale o con l'ID che inizia con UC.
- Indirizzo non valido o non raggiungibile: deve essere pubblico e usare la porta standard.
- Questo server ha già il massimo di avvisi in tutto. Rimuovine qualcuno con `/admin-alert piattaforme rimuovi`.
- Questo server ha già … feed, il massimo consentito. Rimuovine uno con `/admin-alert piattaforme rimuovi` prima di aggiungerne un altro.
- Nel canale … il bot non può scrivere con gli embed: controlla i permessi.

### /admin-alert bluesky

**Avvisa dei nuovi post di un profilo Bluesky.**

I post di un profilo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert bluesky profilo:nome.bsky.social canale:#social etichetta:Nome`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `profilo` | sì | Il nome del profilo, es. nome.bsky.social (testo) | da 3 a 300 caratteri |
| `canale` | sì | Dove pubblicare (canale) | tipo: testo, annunci |
| `etichetta` | sì | Nome usato nel messaggio (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Non è un profilo Bluesky valido. Scrivi per esempio nome.bsky.social.
- Indirizzo non valido o non raggiungibile: deve essere pubblico e usare la porta standard.
- Questo server ha già il massimo di avvisi in tutto. Rimuovine qualcuno con `/admin-alert piattaforme rimuovi`.
- Questo server ha già … feed, il massimo consentito. Rimuovine uno con `/admin-alert piattaforme rimuovi` prima di aggiungerne un altro.
- Nel canale … il bot non può scrivere con gli embed: controlla i permessi.

### /admin-alert subreddit

**Avvisa dei nuovi post di un subreddit, come testo o embed.**

I post nuovi di un subreddit.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert subreddit nome:aww canale:#meme formato:embed`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome del subreddit, senza r/ (testo) | da 3 a 25 caratteri |
| `canale` | sì | Dove pubblicare (canale) | tipo: testo, annunci |
| `formato` | no | Come pubblicare i post (testo) | scegli tra: testo, embed |
| `immagini` | no | Solo subreddit sicuri di immagini e meme (ogni post come embed) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Indirizzo non valido o non raggiungibile: deve essere pubblico e usare la porta standard.
- Questo server ha già il massimo di avvisi in tutto. Rimuovine qualcuno con `/admin-alert piattaforme rimuovi`.
- Questo server ha già … feed, il massimo consentito. Rimuovine uno con `/admin-alert piattaforme rimuovi` prima di aggiungerne un altro.
- Nel canale … il bot non può scrivere con gli embed: controlla i permessi.

### /admin-alert podcast

**Cerca un podcast per nome e avvisa dei nuovi episodi.**

Cerchi per nome, scegli dai risultati, e ti avvisa a ogni episodio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert podcast nome:il podcast delle volpi canale:#podcast`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome del podcast (testo) | da 2 a 100 caratteri |
| `canale` | sì | Dove pubblicare (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Non ho trovato nessun podcast con quel nome.
- Nel canale … il bot non può scrivere con gli embed: controlla i permessi.

### /admin-alert feed-noto

**Notizie di anime e manga o giochi gratis, da feed già scelti.**

Fonti già pronte: notizie di anime e manga, giochi gratis.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert feed-noto argomento:Giochi e contenuti gratis del momento (GamerPower) canale:#giochi-gratis`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `argomento` | sì | Cosa seguire (testo) | scegli tra: Notizie di anime e manga (Anime News Network), Notizie di MyAnimeList, Nuovi capitoli e uscite manga (MangaUpdates), Discussioni nuove su r/anime, Giochi e contenuti gratis del momento (GamerPower), Offerte gratis trovate su r/FreeGameFindings |
| `canale` | sì | Dove pubblicare (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Indirizzo non valido o non raggiungibile: deve essere pubblico e usare la porta standard.
- Questo server ha già il massimo di avvisi in tutto. Rimuovine qualcuno con `/admin-alert piattaforme rimuovi`.
- Questo server ha già … feed, il massimo consentito. Rimuovine uno con `/admin-alert piattaforme rimuovi` prima di aggiungerne un altro.
- Nel canale … il bot non può scrivere con gli embed: controlla i permessi.

### /admin-alert piattaforme feed

**Segui un feed RSS/Atom.**

Qualsiasi sito che ha un feed RSS.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert piattaforme feed feed_url:https://esempio.it/rss channel:#notizie label:Esempio`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `feed_url` | sì | URL del feed RSS/Atom (testo) | da 1 a 512 caratteri |
| `channel` | sì | Dove pubblicare (canale) | tipo: testo, annunci |
| `label` | sì | Nome usato nel messaggio (testo) | da 1 a 100 caratteri |
| `message_template` | no | Testo (facoltativo): {label} {title} {link} (testo) | da 1 a 500 caratteri |

**Quando dice di no, o avvisa:**

- Quella è la pagina di un profilo (TikTok, Instagram, X o Facebook), non un feed: non posso leggerla. Serve l'indirizzo di un feed RSS «ponte» di un servizio esterno, oppure un webhook. Guarda `/admin-alert piattaforme guida-social`.
- URL non valido o non raggiungibile. Deve iniziare con `http://` o `https://`, usare la porta standard (80 o 443) e puntare a un sito pubblico: indirizzi interni o locali non sono ammessi. Controlla di averlo copiato per intero e riprova.
- Questo server ha già il massimo di avvisi in tutto. Rimuovine qualcuno con `/admin-alert piattaforme rimuovi`.
- Questo server ha già … feed, il massimo consentito. Rimuovine uno con `/admin-alert piattaforme rimuovi` prima di aggiungerne un altro.

### /admin-alert piattaforme webhook

**Crea un webhook per pubblicare da servizi esterni.**

Un indirizzo segreto da dare a un altro servizio, che così può scrivere nel canale. Non farlo vedere a nessuno.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert piattaforme webhook channel:#notizie label:Il mio sito`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Dove pubblicare (canale) | tipo: testo, annunci |
| `label` | sì | Nome usato nel messaggio (testo) | da 1 a 100 caratteri |
| `message_template` | no | Testo (facoltativo): {label} {title} {message} {url} (testo) | da 1 a 500 caratteri |

### /admin-alert piattaforme guida-social

**Avvisi per TikTok, Instagram e X.**

TikTok, Instagram e X non permettono avvisi diretti: qui trovi come arrivarci lo stesso.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-alert piattaforme guida-social`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

## Cambiare un avviso

### /admin-alert piattaforme elenco

**Elenca gli avvisi del server.**

Tutti gli avvisi, con il loro codice.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-alert piattaforme elenco`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessuna sottoscrizione attiva su questo server.

### /admin-alert messaggio

**Cambia il testo di un avviso (anche Twitch, YouTube, Kick).**

Il testo, anche quello di fine diretta.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert messaggio id_avviso:TW-2 testo:{ruolo} {label} è in diretta: {title} {link}`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `id_avviso` | sì | ID dell'avviso, es. TW-2 o RSS-1 (testo) | da 1 a 20 caratteri |
| `testo` | sì | Testo con {label} {title} {link} {login} {gioco} {ruolo}… (testo) | da 1 a 500 caratteri |
| `quale` | no | Quando si usa: all'inizio della diretta (o per ogni voce) o alla fine (testo) | scegli tra: inizio, fine |

**Quando dice di no, o avvisa:**

- Formato ID non valido. Usa quello di `/admin-alert piattaforme elenco`, es. RSS-3, TW-2, YT-1 o KK-4.
- Nessuna sottoscrizione trovata con questo ID in questo server.

### /admin-alert formato

**Testo o embed, embed salvato come modello, Short di YouTube.**

Testo semplice o embed, e per YouTube se includere gli Short.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert formato id_avviso:RSS-1 formato:embed shorts:senza Short`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `id_avviso` | sì | ID dell'avviso, es. RSS-1 o TW-2 (testo) | da 1 a 20 caratteri |
| `formato` | no | Pubblica come testo o come embed (testo) | scegli tra: testo, embed |
| `embed` | no | Nome di un embed salvato da usare come modello («-» per toglierlo) (testo) | da 1 a 32 caratteri |
| `shorts` | no | Solo per i feed di YouTube: tutti i video, senza Short o solo Short (testo) | scegli tra: tutti, senza Short, solo Short |

**Quando dice di no, o avvisa:**

- …: formato …, embed salvato …, Short ….
- L'opzione sugli Short vale solo per i feed (RSS-n).
- Non trovo un embed salvato con quel nome. Si creano con i comandi degli embed.
- Formato ID non valido. Usa quello di `/admin-alert piattaforme elenco`, es. RSS-3, TW-2, YT-1 o KK-4.
- Nessuna sottoscrizione trovata con questo ID in questo server.

### /admin-alert piattaforme opzioni

**Opzioni di un avviso: ruolo, fine diretta, bottone.**

Ruolo da avvisare, messaggio di fine, bottone «Guarda», solo certe parole o un gioco, pausa.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert piattaforme opzioni id_avviso:TW-2 ruolo:@Dirette bottone:True`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `id_avviso` | sì | ID dell'avviso, es. TW-2 o KK-1 (testo) | da 1 a 20 caratteri |
| `ruolo` | no | Ruolo da avvisare (ruolo) |  |
| `fine` | no | Messaggio a fine diretta (sì o no) |  |
| `elimina` | no | Cancella l'avviso a fine diretta (sì o no) |  |
| `bottone` | no | Bottone Guarda (sì o no) |  |
| `annunci` | no | Pubblica nei canali annunci (sì o no) |  |
| `membro` | no | Chi riceve il ruolo in diretta (membro) |  |
| `pausa` | no | Metti l'avviso in pausa (o riaccendilo) senza cancellarlo (sì o no) |  |
| `parole` | no | Parole del titolo, separate da virgola; «-parola» esclude; «-» da solo toglie il filtro (testo) | da 0 a 200 caratteri |
| `gioco` | no | Solo questi giochi, separati da virgola (Twitch e Kick); «-» li ammette tutti (testo) | da 0 a 200 caratteri |
| `attesa` | no | Minuti minimi tra due avvisi (0: nessuna pausa) (numero intero) | da 0 a 1440 |
| `azzera` | no | Torna alle opzioni di base (sì o no) |  |

**Quando dice di no, o avvisa:**

- Formato ID non valido. Usa quello di `/admin-alert piattaforme elenco`, es. RSS-3, TW-2, YT-1 o KK-4.
- Nessuna sottoscrizione trovata con questo ID in questo server.
- Opzioni riportate ai valori di base.
- Fine diretta, ruolo «in diretta», filtri e pausa minima valgono solo per Twitch, YouTube e Kick.
- Il ruolo @everyone non si può usare: gli avvisi non fanno mai @everyone.
- Questo ruolo è gestito da un'integrazione e non si può usare.

### /admin-alert sposta

**Sposta un avviso in un altro canale.**

In un altro canale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert sposta id_avviso:TW-2 canale:#annunci`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `id_avviso` | sì | ID dell'avviso, es. TW-2 (testo) | da 1 a 20 caratteri |
| `canale` | sì | Il nuovo canale (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Nel canale … il bot non può scrivere con gli embed: controlla i permessi.
- Formato ID non valido. Usa quello di `/admin-alert piattaforme elenco`, es. RSS-3, TW-2, YT-1 o KK-4.
- Nessuna sottoscrizione trovata con questo ID in questo server.

### /admin-alert piattaforme rimuovi

**Rimuove un avviso o un webhook.**

Lo toglie.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert piattaforme rimuovi subscription_id:TW-2`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `subscription_id` | sì | ID con prefisso, es. TW-2 o WH-1 (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Formato ID non valido. Usa il formato mostrato da `/admin-alert piattaforme elenco`, es. RSS-3, TW-2 o WH-1.

### /admin-alert ferma-tutti

**Cancella tutti gli avvisi del server o di un canale (con conferma).**

Li cancella tutti, o solo quelli di un canale. Con conferma.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert ferma-tutti canale:#dirette`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Solo gli avvisi di questo canale (vuoto: tutto il server) (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Nessuna sottoscrizione attiva su questo server.
- Annullato: non ho cancellato niente.

## Ruolo «in diretta» ai membri

Chi trasmette riceve un ruolo, che sparisce alla fine.

### /admin-alert piattaforme ruolo-live

**Ruolo dato a chi è in diretta.**

Il ruolo per chi è **collegato a un avviso** (campo `membro` nelle opzioni).

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert piattaforme ruolo-live ruolo:@In diretta`
- **Modulo da accendere:** Feed Alerts (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | no | Il ruolo (vuoto: mostra quello attuale) (ruolo) |  |

**Quando dice di no, o avvisa:**

- Ruolo «in diretta»: <@&…>.
- Nessun ruolo «in diretta» impostato.
- Questo ruolo non si può usare: serve un ruolo normale, non @everyone né di un'integrazione.
- Non puoi scegliere un ruolo uguale o superiore al tuo.
- Non riesco a dare questo ruolo: mi serve il permesso «Gestire i ruoli» e il mio ruolo più alto deve stare sopra quello scelto.

### /admin-alert ruolo-live aggiungi

**Nuova regola: dà un ruolo a chi va in diretta.**

Vale per **chiunque** nel server stia trasmettendo. Funziona se il proprietario del bot ha acceso la lettura delle presenze.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert ruolo-live aggiungi ruolo:@In diretta solo_ruolo:@Streamer`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Il ruolo «in diretta» (ruolo) |  |
| `solo_ruolo` | no | Lo riceve solo chi ha già questo ruolo (vuoto: tutti) (ruolo) |  |

**Quando dice di no, o avvisa:**

- Hai già … regole, il massimo. Toglierne una con `/admin-alert ruolo-live rimuovi`.

### /admin-alert ruolo-live elenco

**Le regole del ruolo «in diretta» del server.**

Le regole, con il numero.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-alert ruolo-live elenco`

**Quando dice di no, o avvisa:**

- Nessuna regola. Creane una con `/admin-alert ruolo-live aggiungi`.

### /admin-alert ruolo-live filtri

**Parole del titolo, giochi e ruolo richiesto di una regola.**

Solo con certe parole nel titolo o certi giochi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert ruolo-live filtri numero:1 giochi:Minecraft`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero della regola (numero intero) | da 1 a 2000000000 |
| `parole` | no | Parole del titolo separate da virgola; «-parola» esclude; «-» da solo toglie il filtro (testo) | da 0 a 200 caratteri |
| `giochi` | no | Solo questi giochi, separati da virgola; «-» li ammette tutti (testo) | da 0 a 200 caratteri |
| `solo_ruolo` | no | Ruolo richiesto (ruolo) |  |
| `tutti` | no | Togli il ruolo richiesto (sì o no) |  |

### /admin-alert ruolo-live annuncio

**Annuncia in un canale chi va in diretta.**

Avvisa anche in un canale. Senza canale si spegne.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert ruolo-live annuncio numero:1 canale:#dirette`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero della regola (numero intero) | da 1 a 2000000000 |
| `canale` | no | Dove annunciare (vuoto: spegni) (canale) | tipo: testo, annunci |
| `testo` | no | Con {utente} {titolo} {gioco} {link} (testo) | da 1 a 300 caratteri |
| `pausa` | no | Minuti minimi tra due annunci dello stesso membro (predefinito 360) (numero intero) | da 1 a 10080 |

**Quando dice di no, o avvisa:**

- Nel canale … il bot non può scrivere con gli embed: controlla i permessi.

### /admin-alert ruolo-live esclusi

**Membri o ruoli che non ricevono mai il ruolo di una regola.**

Chi non lo riceve mai.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert ruolo-live esclusi numero:1 chi:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero della regola (numero intero) | da 1 a 2000000000 |
| `chi` | sì | Il membro o il ruolo (membro o ruolo) |  |
| `togli` | no | Togli dall'elenco degli esclusi (sì o no) |  |

### /admin-alert ruolo-live eccezioni

**Membri che ricevono il ruolo anche senza le parole o il gioco.**

Chi lo riceve **sempre**, anche senza le parole o il gioco giusti.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert ruolo-live eccezioni numero:1 membro:@Sara`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero della regola (numero intero) | da 1 a 2000000000 |
| `membro` | sì | Il membro (membro) |  |
| `togli` | no | Togli dalle eccezioni (sì o no) |  |

### /admin-alert ruolo-live rimuovi

**Toglie una regola del ruolo «in diretta».**

Toglie una regola.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-alert ruolo-live rimuovi numero:1`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero della regola (lo vedi in /admin-alert ruolo-live elenco) (numero intero) | da 1 a 2000000000 |
