<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-automod-filters.md)

# /admin-automod-filtri

I filtri pronti, uno per uno. Si accendono con la soglia di base e poi si regolano guardando il log. Consiglio: accendine due o tre per volta, con la sola azione «cancella», e aggiungi le punizioni dopo qualche giorno.

17 comandi · Categoria: [AutoMod](Comandi-AutoMod.md) · Guida: [AutoMod](AutoMod.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Cosa succede quando un filtro scatta](#cosa-succede-quando-un-filtro-scatta)**

- [`/admin-automod-filtri actions-set`](#admin-automod-filtri-actions-set): Configura quali azioni eseguire quando un filtro avanzato scatta.

**[Spam](#spam)**

- [`/admin-automod-filtri anti-spam-messages`](#admin-automod-filtri-anti-spam-messages): Configura l'anti-spam messaggi (troppi messaggi in poco tempo).
- [`/admin-automod-filtri anti-spam-emoji`](#admin-automod-filtri-anti-spam-emoji): Configura l'anti-spam emoji (troppe emoji in un messaggio).
- [`/admin-automod-filtri anti-spam-sticker`](#admin-automod-filtri-anti-spam-sticker): Configura l'anti-spam sticker (troppi sticker in poco tempo).
- [`/admin-automod-filtri anti-attachment`](#admin-automod-filtri-anti-attachment): Configura l'anti-attachment-spam (troppi allegati in poco tempo).
- [`/admin-automod-filtri anti-mention`](#admin-automod-filtri-anti-mention): Configura l'anti-mass-mention (troppi utenti taggati in un messaggio).
- [`/admin-automod-filtri messaggi`](#admin-automod-filtri-messaggi): Ripetuti, troppo corti, link e menzioni contati nel tempo (0 = spento).

**[Forma del testo](#forma-del-testo)**

- [`/admin-automod-filtri anti-caps`](#admin-automod-filtri-anti-caps): Configura l'anti-caps (troppo maiuscolo).
- [`/admin-automod-filtri anti-zalgo`](#admin-automod-filtri-anti-zalgo): Attiva o disattiva l'anti-zalgo (testo con segni diacritici anomali).
- [`/admin-automod-filtri forma-testo`](#admin-automod-filtri-forma-testo): Limiti sulla forma del messaggio: a-capo, lunghezza, spoiler (0 = spento).

**[Link e inviti](#link-e-inviti)**

- [`/admin-automod-filtri invites`](#admin-automod-filtri-invites): Attiva o disattiva il blocco automatico degli inviti Discord.
- [`/admin-automod-filtri phishing`](#admin-automod-filtri-phishing): Attiva o disattiva il blocco dei link di phishing (finti regali, finti login).
- [`/admin-automod-filtri anti-link-mode`](#admin-automod-filtri-anti-link-mode): Imposta la modalità del filtro link.
- [`/admin-automod-filtri anti-link-domain`](#admin-automod-filtri-anti-link-domain): Aggiunge o rimuove un dominio dalla whitelist/blacklist link.

**[File e canali speciali](#file-e-canali-speciali)**

- [`/admin-automod-filtri contenuto`](#admin-automod-filtri-contenuto): Embed e inoltri controllati dai filtri; tipi di file vietati.
- [`/admin-automod-filtri canale-media`](#admin-automod-filtri-canale-media): Canale solo media, senza allegati o normale.

**[Emergenza](#emergenza)**

- [`/admin-automod-filtri emergenza`](#admin-automod-filtri-emergenza): Blocco dei canali per troppe menzioni e modalità panico dell'AutoMod.

## Cosa succede quando un filtro scatta

### /admin-automod-filtri actions-set

**Configura quali azioni eseguire quando un filtro avanzato scatta.**

Per ogni filtro decide le azioni: cancella, avviso, timeout, espulsione, ban. Se ne possono sommare più di una. Il comando **riscrive** tutta la scelta di quel filtro.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod-filtri actions-set violation:Anti-Spam Messaggi delete:True mute:True`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `violation` | sì | Quale filtro (testo) | scegli tra: Anti-Link, Anti-Spam Messaggi, Anti-Spam Emoji, Anti-Spam Sticker, Anti-Caps, Anti-Zalgo, Anti-Mass-Mention, Anti-Attachment-Spam, Anti-Phishing, Troppi a-capo, Messaggio troppo lungo, Troppi spoiler, Accorciatori di link, Siti pericolosi, Link pericolosi, Inviti a server per adulti, Messaggi ripetuti, Messaggio troppo corto, Troppi link nel tempo, Troppe menzioni nel tempo, Tipo di file vietato, Canale solo media, Canale senza allegati, File pericolosi, Parole vietate |
| `delete` | no | Cancella il messaggio (sì o no) |  |
| `warn` | no | Assegna un warn (sì o no) |  |
| `mute` | no | Timeout temporaneo (durata: /admin-automod mute-duration) (sì o no) |  |
| `ban` | no | Banna l'utente (sì o no) |  |
| `kick` | no | Espelle l'utente (sì o no) |  |

## Spam

### /admin-automod-filtri anti-spam-messages

**Configura l'anti-spam messaggi (troppi messaggi in poco tempo).**

Troppi messaggi in pochi secondi dalla stessa persona.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod-filtri anti-spam-messages enabled:True max_messages:6 seconds:8`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva/disattiva (sì o no) |  |
| `max_messages` | no | Numero massimo consentito (numero intero) |  |
| `seconds` | no | Finestra in secondi (da 1 a 300) (numero intero) | da 1 a 300 |

### /admin-automod-filtri anti-spam-emoji

**Configura l'anti-spam emoji (troppe emoji in un messaggio).**

Troppe emoji nello stesso messaggio.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod-filtri anti-spam-emoji enabled:True max_emoji:8`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva/disattiva (sì o no) |  |
| `max_emoji` | no | Numero massimo di emoji per messaggio (numero intero) |  |

### /admin-automod-filtri anti-spam-sticker

**Configura l'anti-spam sticker (troppi sticker in poco tempo).**

Troppi sticker di fila.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod-filtri anti-spam-sticker enabled:True`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva/disattiva (sì o no) |  |
| `max_sticker` | no | Numero massimo consentito (numero intero) |  |
| `seconds` | no | Finestra in secondi (da 1 a 300) (numero intero) | da 1 a 300 |

### /admin-automod-filtri anti-attachment

**Configura l'anti-attachment-spam (troppi allegati in poco tempo).**

Troppi allegati in poco tempo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod-filtri anti-attachment enabled:True max_attachments:6 seconds:30`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva/disattiva (sì o no) |  |
| `max_attachments` | no | Numero massimo consentito (numero intero) |  |
| `seconds` | no | Finestra in secondi (da 1 a 300) (numero intero) | da 1 a 300 |

### /admin-automod-filtri anti-mention

**Configura l'anti-mass-mention (troppi utenti taggati in un messaggio).**

Troppe persone menzionate in un messaggio solo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod-filtri anti-mention enabled:True max_mentions:5`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva/disattiva (sì o no) |  |
| `max_mentions` | no | Numero massimo di menzioni per messaggio (numero intero) |  |

### /admin-automod-filtri messaggi

**Ripetuti, troppo corti, link e menzioni contati nel tempo (0 = spento).**

Le soglie che guardano **più messaggi insieme**: lo stesso testo ripetuto, messaggi troppo corti, link e menzioni contati nel tempo. `0` spegne la singola soglia.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod-filtri messaggi max_ripetuti:3 max_link:4 finestra_link:60`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `max_ripetuti` | no | Stesso testo mandato più di N volte di fila (numero intero) | da 0 a 20 |
| `min_caratteri` | no | Messaggi di testo più corti di N caratteri (numero intero) | da 0 a 2000 |
| `max_link` | no | Più di N link nella finestra (numero intero) | da 0 a 50 |
| `finestra_link` | no | Finestra dei link, in secondi (numero intero) | da 1 a 300 |
| `max_menzioni` | no | Più di N menzioni nella finestra, su più messaggi (numero intero) | da 0 a 100 |
| `finestra_menzioni` | no | Finestra delle menzioni, in secondi (numero intero) | da 1 a 300 |

## Forma del testo

### /admin-automod-filtri anti-caps

**Configura l'anti-caps (troppo maiuscolo).**

Chi scrive TUTTO MAIUSCOLO. Conta solo i messaggi abbastanza lunghi, così «OK» non scatta.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod-filtri anti-caps enabled:True percent:80 min_length:15`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva/disattiva (sì o no) |  |
| `percent` | no | Percentuale di lettere maiuscole per far scattare il filtro (numero intero) |  |
| `min_length` | no | Lunghezza minima del messaggio (in lettere) da valutare (numero intero) |  |

### /admin-automod-filtri anti-zalgo

**Attiva o disattiva l'anti-zalgo (testo con segni diacritici anomali).**

Il testo «rotto» pieno di segni sopra e sotto le righe.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod-filtri anti-zalgo enabled:True`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva/disattiva (sì o no) |  |

### /admin-automod-filtri forma-testo

**Limiti sulla forma del messaggio: a-capo, lunghezza, spoiler (0 = spento).**

Muri di testo, messaggi lunghissimi, troppi spoiler. `0` spegne.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod-filtri forma-testo max_a_capo:25 max_spoiler:10`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `max_a_capo` | no | Massimo di righe a capo (muri di testo); 0 = spento (numero intero) | da 0 a 200 |
| `max_lunghezza` | no | Massimo di caratteri per messaggio; 0 = spento (numero intero) | da 0 a 4000 |
| `max_spoiler` | no | Massimo di pezzi \|\|nascosti\|\|; 0 = spento (numero intero) | da 0 a 100 |

## Link e inviti

### /admin-automod-filtri invites

**Attiva o disattiva il blocco automatico degli inviti Discord.**

Blocca gli inviti ad altri server. Puoi far passare quelli del tuo e una lista di inviti amici.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod-filtri invites enabled:True propri:True`
- **Esempio:** `/admin-automod-filtri invites permetti:discord.gg/abc123`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | no | True per bloccare gli inviti, False per consentirli (sì o no) |  |
| `permetti` | no | Un invito da lasciar passare (link o codice) (testo) | da 2 a 100 caratteri |
| `togli` | no | Un invito da non lasciar più passare (link o codice) (testo) | da 2 a 100 caratteri |
| `propri` | no | True per lasciar passare gli inviti di questo server (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli almeno un'opzione: enabled, permetti, togli o propri.
- Non ho i permessi per leggere/gestire le regole AutoMod di questo server (serve Manage Server).
- Discord non mi ha fatto leggere le regole AutoMod: …
- Non riesco a leggere gli inviti del server (serve Gestire server): restano le eccezioni dell'ultimo aggiornamento riuscito.
- Discord ha rifiutato la regola «…»: …

### /admin-automod-filtri phishing

**Attiva o disattiva il blocco dei link di phishing (finti regali, finti login).**

Blocca finti regali, finte pagine di accesso e siti pericolosi. Può controllare ogni link con liste di sicurezza, fermare gli accorciatori e aggiungere una punizione (mai allo staff). **Da accendere sempre.**

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod-filtri phishing enabled:True link_pericolosi:Solo i pericolosi canale_log:#log-automod`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva/disattiva (sì o no) |  |
| `canale_log` | no | Canale o forum dove scrivere ogni link bloccato (vuoto: il log dell'AutoMod) (canale) | tipo: testo, annunci, forum, thread |
| `accorciatori` | no | Blocca anche gli accorciatori di link (bit.ly, tinyurl...); vuoto: non cambia (sì o no) |  |
| `inviti_adulti` | no | Blocca anche gli inviti a server per adulti; vuoto: non cambia (sì o no) |  |
| `azione_extra` | no | Sanzione in più oltre alla cancellazione (mai sullo staff); vuoto: non cambia (testo) | scegli tra: nessuna, timeout, kick, ban |
| `siti` | no | Blocca siti che catturano l'IP, per adulti o malware; «nessuno» li spegne (testo) | scegli tra: Nessuno, Cattura dell'IP, Per adulti, Malware, Tutti |
| `link_pericolosi` | no | Controlla ogni link con liste e servizi di sicurezza; vuoto: non cambia (testo) | scegli tra: Spento, Solo i pericolosi, Anche i sospetti |

### /admin-automod-filtri anti-link-mode

**Imposta la modalità del filtro link.**

Come trattare i link: **Whitelist** lascia passare solo i siti elencati; **Blacklist** blocca solo quelli elencati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod-filtri anti-link-mode mode:Whitelist`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `mode` | sì | off = spento, whitelist = solo i domini elencati, blacklist = blocca i domini elencati (testo) | scegli tra: Disattivato, Whitelist, Blacklist |

### /admin-automod-filtri anti-link-domain

**Aggiunge o rimuove un dominio dalla whitelist/blacklist link.**

Aggiunge o toglie un sito da una delle due liste.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod-filtri anti-link-domain action:Aggiungi lista:Whitelist domain:youtube.com`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `action` | sì | add o remove (testo) | scegli tra: Aggiungi, Rimuovi |
| `lista` | sì | whitelist o blacklist (testo) | scegli tra: Whitelist, Blacklist |
| `domain` | sì | Il dominio, es. esempio.com (testo) | da 1 a 253 caratteri |

**Quando dice di no, o avvisa:**

- Non riconosco un dominio in quello che hai scritto. Esempio: `esempio.com`.
- La … ha già … domini, il massimo. Rimuovi un dominio con `/admin-automod-filtri anti-link-domain` prima di aggiungerne altri.

## File e canali speciali

### /admin-automod-filtri contenuto

**Embed e inoltri controllati dai filtri; tipi di file vietati.**

Toglie programmi, script e file travestiti (già acceso di base), vieta altre estensioni, e fa leggere ai filtri anche embed e messaggi inoltrati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod-filtri contenuto estensioni_vietate:exe bat scr inoltrati:True`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `embed` | no | I filtri dei link leggono anche gli embed del messaggio (sì o no) |  |
| `inoltrati` | no | I filtri di testo leggono anche i messaggi inoltrati (sì o no) |  |
| `estensioni_vietate` | no | Estensioni separate da spazi (es. exe bat scr); «-» svuota la lista (testo) | da 1 a 400 caratteri |
| `file_pericolosi` | no | Togliere programmi, script, pagine attive e file travestiti (acceso di base) (sì o no) |  |

### /admin-automod-filtri canale-media

**Canale solo media, senza allegati o normale.**

Un canale solo di immagini, file e link, dove il testo da solo viene cancellato; oppure il contrario: solo testo, senza allegati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod-filtri canale-media canale:#foto modo:Solo media: senza immagine, file o link si cancella`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il canale (canale) | tipo: testo, annunci |
| `modo` | sì | Cosa vale nel canale (testo) | scegli tra: Solo media: senza immagine, file o link si cancella, Senza allegati: solo testo, Normale |

**Quando dice di no, o avvisa:**

- Al massimo … canali per tipo.

## Emergenza

### /admin-automod-filtri emergenza

**Blocco dei canali per troppe menzioni e modalità panico dell'AutoMod.**

Due freni automatici. Troppe menzioni in pochi secondi: il bot blocca i canali per qualche minuto. Troppe persone diverse che infrangono le regole insieme: entra il **panico**, e gli account sospetti che sbagliano vanno in timeout.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-automod-filtri emergenza menzioni_soglia:40 menzioni_secondi:10 menzioni_minuti:15 panico:True`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `menzioni_soglia` | no | Blocca i canali se il server riceve più di N menzioni nella finestra (0 = spento, da 5 a 500) (numero intero) | da 0 a 500 |
| `menzioni_secondi` | no | Finestra delle menzioni, in secondi (da 5 a 300) (numero intero) | da 5 a 300 |
| `menzioni_minuti` | no | Dopo quanti minuti il blocco si toglie da solo (da 1 a 1440) (numero intero) | da 1 a 1440 |
| `panico` | no | Panico: dopo un'ondata di violazioni, gli account sospetti che violano vanno in timeout (sì o no) |  |
| `panico_utenti` | no | Persone diverse che violano una regola in un minuto per accendere il panico (da 3 a 50) (numero intero) | da 3 a 50 |
