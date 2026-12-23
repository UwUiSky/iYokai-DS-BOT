Il bot avvisa quando uno streamer va in diretta, esce un video, un post, un episodio. Ogni avviso ha un codice (`TW-2`, `RSS-1`): serve per cambiarlo o toglierlo.

## Dirette

### piattaforme twitch
Quando uno streamer va in diretta su Twitch. Scrivi il nome utente, non l'indirizzo.
> /admin-alert piattaforme twitch twitch_login:iyokai channel:#dirette label:iYokai

### piattaforme kick
Lo stesso per Kick.
> /admin-alert piattaforme kick kick:iyokai channel:#dirette label:iYokai

### piattaforme youtube-live
Le **dirette** di YouTube. Serve l'ID del canale (`UC…`).
> /admin-alert piattaforme youtube-live youtube_channel_id:UCxxxxxxxxxxxxxxxxxxxxxx channel:#dirette label:iYokai

### picarto
Le dirette di disegno su Picarto.
> /admin-alert picarto canale_picarto:nomeartista canale:#dirette etichetta:Nome Artista

### diretta
Controlla **adesso** se qualcuno è in diretta, senza creare un avviso.
> /admin-alert diretta servizio:Twitch nome:iyokai

### eventi-twitch
Crea gli eventi del server dal calendario di un canale Twitch già seguito.
> /admin-alert eventi-twitch id_avviso:TW-2 attivo:True

## Video, post, podcast e notizie

Si controllano ogni 5 minuti. La prima volta il bot si segna ciò che c'è già, senza pubblicarlo.

### youtube
I **video** nuovi. Va bene qualsiasi link: del canale, di un video, di uno Short.
> /admin-alert youtube link:https://youtube.com/@iyokai canale:#video etichetta:iYokai

### bluesky
I post di un profilo.
> /admin-alert bluesky profilo:nome.bsky.social canale:#social etichetta:Nome

### subreddit
I post nuovi di un subreddit.
> /admin-alert subreddit nome:aww canale:#meme formato:embed

### podcast
Cerchi per nome, scegli dai risultati, e ti avvisa a ogni episodio.
> /admin-alert podcast nome:il podcast delle volpi canale:#podcast

### feed-noto
Fonti già pronte: notizie di anime e manga, giochi gratis.
> /admin-alert feed-noto argomento:Giochi e contenuti gratis del momento (GamerPower) canale:#giochi-gratis

### piattaforme feed
Qualsiasi sito che ha un feed RSS.
> /admin-alert piattaforme feed feed_url:https://esempio.it/rss channel:#notizie label:Esempio

### piattaforme webhook
Un indirizzo segreto da dare a un altro servizio, che così può scrivere nel canale. Non farlo vedere a nessuno.
> /admin-alert piattaforme webhook channel:#notizie label:Il mio sito

### piattaforme guida-social
TikTok, Instagram e X non permettono avvisi diretti: qui trovi come arrivarci lo stesso.

## Cambiare un avviso

### piattaforme elenco
Tutti gli avvisi, con il loro codice.

### messaggio
Il testo, anche quello di fine diretta.
> /admin-alert messaggio id_avviso:TW-2 testo:{ruolo} {label} è in diretta: {title} {link}

### formato
Testo semplice o embed, e per YouTube se includere gli Short.
> /admin-alert formato id_avviso:RSS-1 formato:embed shorts:senza Short

### piattaforme opzioni
Ruolo da avvisare, messaggio di fine, bottone «Guarda», solo certe parole o un gioco, pausa.
> /admin-alert piattaforme opzioni id_avviso:TW-2 ruolo:@Dirette bottone:True

### sposta
In un altro canale.
> /admin-alert sposta id_avviso:TW-2 canale:#annunci

### piattaforme rimuovi
Lo toglie.
> /admin-alert piattaforme rimuovi subscription_id:TW-2

### ferma-tutti
Li cancella tutti, o solo quelli di un canale. Con conferma.
> /admin-alert ferma-tutti canale:#dirette

## Ruolo «in diretta» ai membri

Chi trasmette riceve un ruolo, che sparisce alla fine.

### piattaforme ruolo-live
Il ruolo per chi è **collegato a un avviso** (campo `membro` nelle opzioni).
> /admin-alert piattaforme ruolo-live ruolo:@In diretta

### ruolo-live aggiungi
Vale per **chiunque** nel server stia trasmettendo. Funziona se il proprietario del bot ha acceso la lettura delle presenze.
> /admin-alert ruolo-live aggiungi ruolo:@In diretta solo_ruolo:@Streamer

### ruolo-live elenco
Le regole, con il numero.

### ruolo-live filtri
Solo con certe parole nel titolo o certi giochi.
> /admin-alert ruolo-live filtri numero:1 giochi:Minecraft

### ruolo-live annuncio
Avvisa anche in un canale. Senza canale si spegne.
> /admin-alert ruolo-live annuncio numero:1 canale:#dirette

### ruolo-live esclusi
Chi non lo riceve mai.
> /admin-alert ruolo-live esclusi numero:1 chi:@Luca

### ruolo-live eccezioni
Chi lo riceve **sempre**, anche senza le parole o il gioco giusti.
> /admin-alert ruolo-live eccezioni numero:1 membro:@Sara

### ruolo-live rimuovi
Toglie una regola.
> /admin-alert ruolo-live rimuovi numero:1
