I filtri pronti, uno per uno. Si accendono con la soglia di base e poi si regolano guardando il log. Consiglio: accendine due o tre per volta, con la sola azione «cancella», e aggiungi le punizioni dopo qualche giorno.

## Cosa succede quando un filtro scatta

### actions-set
Per ogni filtro decide le azioni: cancella, avviso, timeout, espulsione, ban. Se ne possono sommare più di una. Il comando **riscrive** tutta la scelta di quel filtro.
> /admin-automod-filtri actions-set violation:Anti-Spam Messaggi delete:True mute:True

## Spam

### anti-spam-messages
Troppi messaggi in pochi secondi dalla stessa persona.
> /admin-automod-filtri anti-spam-messages enabled:True max_messages:6 seconds:8

### anti-spam-emoji
Troppe emoji nello stesso messaggio.
> /admin-automod-filtri anti-spam-emoji enabled:True max_emoji:8

### anti-spam-sticker
Troppi sticker di fila.
> /admin-automod-filtri anti-spam-sticker enabled:True

### anti-attachment
Troppi allegati in poco tempo.
> /admin-automod-filtri anti-attachment enabled:True max_attachments:6 seconds:30

### anti-mention
Troppe persone menzionate in un messaggio solo.
> /admin-automod-filtri anti-mention enabled:True max_mentions:5

### messaggi
Le soglie che guardano **più messaggi insieme**: lo stesso testo ripetuto, messaggi troppo corti, link e menzioni contati nel tempo. `0` spegne la singola soglia.
> /admin-automod-filtri messaggi max_ripetuti:3 max_link:4 finestra_link:60

## Forma del testo

### anti-caps
Chi scrive TUTTO MAIUSCOLO. Conta solo i messaggi abbastanza lunghi, così «OK» non scatta.
> /admin-automod-filtri anti-caps enabled:True percent:80 min_length:15

### anti-zalgo
Il testo «rotto» pieno di segni sopra e sotto le righe.
> /admin-automod-filtri anti-zalgo enabled:True

### forma-testo
Muri di testo, messaggi lunghissimi, troppi spoiler. `0` spegne.
> /admin-automod-filtri forma-testo max_a_capo:25 max_spoiler:10

## Link e inviti

### invites
Blocca gli inviti ad altri server. Puoi far passare quelli del tuo e una lista di inviti amici.
> /admin-automod-filtri invites enabled:True propri:True
> /admin-automod-filtri invites permetti:discord.gg/abc123

### phishing
Blocca finti regali, finte pagine di accesso e siti pericolosi. Può controllare ogni link con liste di sicurezza, fermare gli accorciatori e aggiungere una punizione (mai allo staff). **Da accendere sempre.**
> /admin-automod-filtri phishing enabled:True link_pericolosi:Solo i pericolosi canale_log:#log-automod

### anti-link-mode
Come trattare i link: **Whitelist** lascia passare solo i siti elencati; **Blacklist** blocca solo quelli elencati.
> /admin-automod-filtri anti-link-mode mode:Whitelist

### anti-link-domain
Aggiunge o toglie un sito da una delle due liste.
> /admin-automod-filtri anti-link-domain action:Aggiungi lista:Whitelist domain:youtube.com

## File e canali speciali

### contenuto
Toglie programmi, script e file travestiti (già acceso di base), vieta altre estensioni, e fa leggere ai filtri anche embed e messaggi inoltrati.
> /admin-automod-filtri contenuto estensioni_vietate:exe bat scr inoltrati:True

### canale-media
Un canale solo di immagini, file e link, dove il testo da solo viene cancellato; oppure il contrario: solo testo, senza allegati.
> /admin-automod-filtri canale-media canale:#foto modo:Solo media: senza immagine, file o link si cancella

## Emergenza

### emergenza
Due freni automatici. Troppe menzioni in pochi secondi: il bot blocca i canali per qualche minuto. Troppe persone diverse che infrangono le regole insieme: entra il **panico**, e gli account sospetti che sbagliano vanno in timeout.
> /admin-automod-filtri emergenza menzioni_soglia:40 menzioni_secondi:10 menzioni_minuti:15 panico:True
