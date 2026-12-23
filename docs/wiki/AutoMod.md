🇬🇧 [Read this page in English](AutoMod-guide.md)

# AutoMod

Controlla i messaggi da solo e agisce. Sono tre strati, che si possono usare insieme.

Tutti i comandi: [Comandi AutoMod](Comandi-AutoMod.md).

| Strato | Chi lavora | Quando agisce |
|---|---|---|
| **Filtri di Discord** | l'AutoMod nativo, guidato dal bot | prima che il messaggio si veda |
| **Filtri avanzati** | il bot | subito dopo, su spam, link, maiuscole, file… |
| **Regole** | il bot, con condizioni e azioni scelte da te | quando vuoi tu |

## Come si configura

1. Accendi il modulo **AutoMod** con `/admin-bot setup attiva`. Il filtro dei file pericolosi parte già acceso; tutto il resto è spento.
2. Scegli il canale dove vedere cosa viene fatto: `/admin-automod log-channel`.
3. Aggiungi le parole vietate con `/admin-automod parole add` e blocca gli inviti con `/admin-automod-filtri invites`. Queste due diventano regole di Discord.
4. Accendi i filtri che ti servono (tabella sotto).
5. Per ogni filtro scegli cosa succede con `/admin-automod-filtri actions-set`: cancellare, avvisare, timeout, espellere, bannare. Di base il messaggio viene solo cancellato; per i finti regali c'è anche il timeout.
6. Togli dal controllo i canali e i ruoli dello staff con `/admin-automod esenzioni channel-add` e `/admin-automod esenzioni role-add`.
7. Controlla il risultato con `/admin-automod status`.

**Il bot deve poter:** gestire il server (per le regole di Discord), gestire i messaggi, mettere in timeout. Nel portale Discord deve avere l'intent «Message Content».

## I filtri avanzati

| Filtro | Comando | Valori di partenza |
|---|---|---|
| Troppi messaggi | `/admin-automod-filtri anti-spam-messages` | 5 in 10 secondi |
| Troppe emoji | `/admin-automod-filtri anti-spam-emoji` | 5 in un messaggio |
| Troppi sticker | `/admin-automod-filtri anti-spam-sticker` | 5 in 10 secondi |
| Troppi allegati | `/admin-automod-filtri anti-attachment` | 5 in 10 secondi |
| Troppe menzioni | `/admin-automod-filtri anti-mention` | 5 in un messaggio |
| Troppe maiuscole | `/admin-automod-filtri anti-caps` | 70%, da 10 caratteri |
| Testo deformato | `/admin-automod-filtri anti-zalgo` | |
| Link | `/admin-automod-filtri anti-link-mode` | solo i siti elencati, oppure tutti tranne gli elencati |
| Finti regali e finti login | `/admin-automod-filtri phishing` | anche siti pericolosi e accorciatori |
| Righe, lunghezza, spoiler | `/admin-automod-filtri forma-testo` | 0 = spento |
| Ripetuti, corti, link e menzioni nel tempo | `/admin-automod-filtri messaggi` | 0 = spento |
| Tipi di file, embed, inoltri | `/admin-automod-filtri contenuto` | |
| Solo immagini in un canale | `/admin-automod-filtri canale-media` | |

## Parole d'odio

`/admin-automod odio base` accende la lista di insulti già pronta. `/admin-automod odio parola` aggiunge parole tue o salva parole lecite; `/admin-automod odio prova` dice se un testo verrebbe fermato, senza agire.

I richiami: di base, al terzo richiamo in 60 minuti scatta un timeout di 60 minuti (`/admin-automod odio richiami`). `/admin-automod odio nomi` controlla anche i soprannomi.

## Immagini sospette e account rubati

`/admin-automod immagini` accende due difese:

- **filtro immagini:** riconosce le immagini usate per le truffe e quelle che nascondono altro. Vale per tutti, staff compreso, perché un account rubato è spesso di uno staff;
- **account rubato:** quando qualcuno manda lo stesso messaggio in molti canali in pochi secondi, il bot lo limita e avvisa lo staff.

## Le regole

`/admin-automod regole` apre un pannello dove si costruisce una regola con:

- **condizioni:** canali, ruoli, età dell'account, tempo nel server, livello, orari, thread;
- **quando:** messaggio nuovo o modificato, cambio nome, ingresso, uscita, ruolo dato, caso di moderazione;
- **azioni** (fino a 8): cancellare, avvisare, timeout, ruolo, slowmode, thread, messaggio…

Ci sono modelli già pronti: solo YouTube, parolacce, siti-vetrina di inviti, account nuovi senza link. Un server ha fino a 50 regole proprie, 100 con Premium. Le liste di parole e domini usate dalle regole si gestiscono con `/admin-automod liste`.

## Sanzioni che crescono

- **Scala** (`/admin-sicurezza escalation enable`): la prima volta un avviso, poi 10 minuti di timeout, poi un'ora. I gradini si cambiano con `/admin-sicurezza escalation set-step`; il conteggio si azzera dopo 30 giorni puliti.
- **Calore** (`/admin-automod calore`): ogni violazione dà punti che calano col tempo. Alla soglia scatta la sanzione. Di base 100 punti, 5 in meno al minuto, 10 minuti di timeout.

## Emergenza

`/admin-automod-filtri emergenza` blocca i canali se il server riceve un'ondata di menzioni, e mette in timeout gli account sospetti quando molte persone violano le regole nello stesso minuto.

## Correggere un errore

- `/admin-automod violazioni` mostra le violazioni di una persona, `/admin-automod violazione-togli` ne toglie una.
- `/admin-automod azzera` azzera un contatore.
- `/admin-automod sync` riscrive le regole native, se qualcuno le ha toccate a mano.

## Cosa non fa

- Non cancella i messaggi del proprietario del server con le regole native: Discord lo esclude, come chi può gestire il server.
- Non capisce sempre l'ironia: prova un testo con `/admin-automod odio prova` prima di accendere una lista.
- Non apre i file scaricati sul computer delle persone: controlla solo quelli mandati su Discord.
