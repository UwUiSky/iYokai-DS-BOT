<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-economy.md)

# /admin-economia

Le monete del server: quanto se ne guadagna, cosa si vende, come si premiano le persone. Eventi, ricette, stipendi e offerte sono in [`/admin-economia-negozio`](Gruppo-admin-economia-negozio.md).

21 comandi · Categoria: [Livelli, monete e clan](Comandi-Livelli-ed-economia.md) · Guida: [Livelli, monete e clan](Livelli-ed-economia.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Regole](#regole)**

- [`/admin-economia stato`](#admin-economia-stato): Tutte le regole dell'economia in un colpo.
- [`/admin-economia statistiche`](#admin-economia-statistiche): Monete in giro nel server e come sono distribuite.
- [`/admin-economia premi`](#admin-economia-premi): Premio giornaliero, serie di giorni, settimanale, mensile e lavoro.
- [`/admin-economia limiti`](#admin-economia-limiti): Saldo di partenza, tetto al saldo, puntate dei giochi e saldo di chi esce.
- [`/admin-economia drop`](#admin-economia-drop): Drop casuali: probabilità, importi, pausa e canale.

**[Il negozio](#il-negozio)**

- [`/admin-economia shop-add`](#admin-economia-shop-add): Aggiunge un oggetto allo shop.
- [`/admin-economia shop-edit`](#admin-economia-shop-edit): Cambia un oggetto dello shop (prezzo, scorte, ruolo richiesto...).
- [`/admin-economia shop-remove`](#admin-economia-shop-remove): Rimuove un oggetto dallo shop.
- [`/admin-economia regalabile`](#admin-economia-regalabile): Decidi se un oggetto del negozio si può regalare.

**[Dare e togliere monete](#dare-e-togliere-monete)**

- [`/admin-economia monete`](#admin-economia-monete): Modifica il saldo di un membro.
- [`/admin-economia ruolo`](#admin-economia-ruolo): Aggiungi o togli monete a tutti i membri di un ruolo.
- [`/admin-economia assegna-winner`](#admin-economia-assegna-winner): Premio vincitore: assegna coin a un membro, dalla cassa del server.
- [`/admin-economia assegna-lobby`](#admin-economia-assegna-lobby): Premio partecipazione: assegna coin a chi è in vocale ORA, dalla cassa del server.
- [`/admin-economia forziere`](#admin-economia-forziere): Fai comparire dei forzieri di monete in un canale.
- [`/admin-economia cassa-premium`](#admin-economia-cassa-premium): Sblocca un mese di bot premium spendendo dalla cassa.

**[Annunci](#annunci)**

- [`/admin-economia annunci vincitori-set`](#admin-economia-annunci-vincitori-set): Imposta il canale dove annunciare i vincitori del mese.
- [`/admin-economia annunci vincitori-off`](#admin-economia-annunci-vincitori-off): Disattiva l'annuncio dei vincitori del mese.
- [`/admin-economia annunci clan-set`](#admin-economia-annunci-clan-set): Imposta il canale dove annunciare la top 3 gilde del mese.
- [`/admin-economia annunci clan-off`](#admin-economia-annunci-clan-off): Disattiva l'annuncio automatico della top 3 gilde.

**[Azzerare](#azzerare)**

- [`/admin-economia azzera`](#admin-economia-azzera): Azzera i saldi di tutto il server (scrivi il nome del server).
- [`/admin-economia azzera-inventari`](#admin-economia-azzera-inventari): Svuota gli inventari di tutto il server (scrivi il nome del server).

## Regole

### /admin-economia stato

**Tutte le regole dell'economia in un colpo.**

Tutte le regole in una schermata.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia stato`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

### /admin-economia statistiche

**Monete in giro nel server e come sono distribuite.**

Quante monete girano e come sono divise. Se pochi hanno tutto, alza le tasse o le spese.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia statistiche`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

### /admin-economia premi

**Premio giornaliero, serie di giorni, settimanale, mensile e lavoro.**

Premio giornaliero e sua serie, settimanale, mensile, paga del lavoro e pause.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia premi daily:200 bonus_serie:10 settimanale:1000`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `daily` | no | Monete del premio periodico (0-10000) (numero intero) | da 0 a 10000 |
| `daily_ore` | no | Ogni quante ore si riscuote (1-720; di base 24) (numero intero) | da 1 a 720 |
| `bonus_serie` | no | Monete in più per ogni giorno di fila (0-1000; 0 = spento) (numero intero) | da 0 a 1000 |
| `serie_max` | no | Giorni di fila che contano per il bonus (1-365) (numero intero) | da 1 a 365 |
| `settimanale` | no | Monete del premio settimanale (0 = spento) (numero intero) | da 0 a 100000 |
| `mensile` | no | Monete del premio mensile (0 = spento) (numero intero) | da 0 a 1000000 |
| `lavoro_min` | no | Paga minima del lavoro (0-10000) (numero intero) | da 0 a 10000 |
| `lavoro_max` | no | Paga massima del lavoro (0-10000) (numero intero) | da 0 a 10000 |
| `lavoro_attesa` | no | Minuti tra due lavori (1-1440; di base 60) (numero intero) | da 1 a 1440 |

**Quando dice di no, o avvisa:**

- Scegli almeno un valore da cambiare.

### /admin-economia limiti

**Saldo di partenza, tetto al saldo, puntate dei giochi e saldo di chi esce.**

Monete all'ingresso, saldo massimo, puntate dei giochi, furti sì o no, cosa succede alle monete di chi esce.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia limiti saldo_iniziale:100 puntata_max:500 furto:False`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `saldo_iniziale` | no | Monete date a chi entra nel server, una volta sola (0 = niente) (numero intero) | da 0 a 1000000 |
| `tetto_saldo` | no | Saldo massimo di ogni membro (0 = nessun tetto) (numero intero) | da 0 a 1000000000 |
| `puntata_min` | no | Puntata minima dei giochi (numero intero) | da 1 a 1000000 |
| `puntata_max` | no | Puntata massima dei giochi (numero intero) | da 1 a 1000000 |
| `attesa_gioco` | no | Secondi tra una partita e l'altra (0-3600) (numero intero) | da 0 a 3600 |
| `saldo_uscita` | no | Cosa fare del saldo di chi esce dal server (testo) | scegli tra: Tieni il saldo, Cancella il saldo |
| `furto` | no | Sì = si possono rubare i contanti agli altri (spento di base) (sì o no) |  |
| `furto_quota` | no | Quota dei contanti della vittima che si può rubare, in % (1-50) (numero intero) | da 1 a 50 |
| `furto_successo` | no | Probabilità che un furto riesca, in % (1-90) (numero intero) | da 1 a 90 |
| `colpo_successo` | no | Probabilità che un colpo riesca, in % (1-90) (numero intero) | da 1 a 90 |
| `controllo` | no | Probabilità (in millesimi, 0-500) del controllo anti-automazione nei comandi di guadagno (0 =… (numero intero) | da 0 a 500 |
| `negozio_web` | no | Sì = il negozio si vede anche sul sito, in sola lettura (spento di base) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli almeno un valore da cambiare.

### /admin-economia drop

**Drop casuali: probabilità, importi, pausa e canale.**

Monete che compaiono in chat ogni tanto. La probabilità è in millesimi: `5` vuol dire una volta ogni 200 messaggi circa.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia drop per_mille:5 minimo:10 massimo:50 canale:#generale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `per_mille` | no | Probabilità per messaggio in millesimi (5 = 0,5%; 0 = spenti) (numero intero) | da 0 a 100 |
| `minimo` | no | Monete minime (numero intero) | da 1 a 100000 |
| `massimo` | no | Monete massime (numero intero) | da 1 a 100000 |
| `pausa` | no | Secondi minimi tra due drop (numero intero) | da 0 a 3600 |
| `canale` | no | Solo in questo canale (canale) | tipo: testo, annunci |
| `ovunque` | no | Sì = in tutti i canali (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli almeno un valore da cambiare.

## Il negozio

### /admin-economia shop-add

**Aggiunge un oggetto allo shop.**

Mette in vendita qualcosa: un ruolo (anche a tempo), un testo o un codice. Scorte, categoria e ruolo richiesto sono facoltativi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia shop-add name:VIP per una settimana price:2000 role:@VIP durata_ruolo_ore:168`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `name` | sì | Nome dell'oggetto (testo) | da 1 a 80 caratteri |
| `price` | sì | Prezzo in coin (numero intero) | da 1 a 1000000 |
| `role` | no | Ruolo da assegnare all'acquisto (facoltativo) (ruolo) |  |
| `description` | no | Descrizione (facoltativa) (testo) | da 1 a 200 caratteri |
| `scorte` | no | Quanti pezzi in vendita (vuoto = illimitati) (numero intero) | da 1 a 1000000 |
| `ruolo_richiesto` | no | Chi non ha questo ruolo non può comprare (facoltativo) (ruolo) |  |
| `posizione` | no | Ordine nella lista: i numeri bassi vengono prima (facoltativo) (numero intero) | da 0 a 9999 |
| `categoria` | no | Categoria dell'oggetto (facoltativa) (testo) | da 1 a 30 caratteri |
| `risposta` | no | Testo detto a chi compra; {utente} e {oggetto} si sostituiscono (facoltativo) (testo) | da 1 a 500 caratteri |
| `durata_ruolo_ore` | no | Il ruolo comprato si toglie dopo queste ore (facoltativo) (numero intero) | da 1 a 8760 |
| `righe` | no | File .txt con una riga per acquisto, per codici o chiavi (facoltativo) (file) |  |

**Quando dice di no, o avvisa:**

- Il nome dell'oggetto non può essere vuoto.
- La durata serve solo se l'oggetto dà un ruolo.

### /admin-economia shop-edit

**Cambia un oggetto dello shop (prezzo, scorte, ruolo richiesto...).**

Cambia solo ciò che scrivi di un oggetto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia shop-edit item_id:4 price:1500`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `item_id` | sì | ID dell'oggetto (vedi /monete shop list) (numero intero) | da 1 a 2147483647 |
| `name` | no | Nuovo nome (testo) | da 1 a 80 caratteri |
| `price` | no | Nuovo prezzo (numero intero) | da 1 a 1000000 |
| `scorte` | no | Nuove scorte (0 = esaurito) (numero intero) | da 0 a 1000000 |
| `scorte_illimitate` | no | Togli il limite alle scorte (sì o no) |  |
| `description` | no | Nuova descrizione (testo) | da 1 a 200 caratteri |
| `ruolo_richiesto` | no | Nuovo ruolo richiesto (ruolo) |  |
| `senza_ruolo_richiesto` | no | Togli il ruolo richiesto (sì o no) |  |
| `posizione` | no | Nuova posizione nella lista (numero intero) | da 0 a 9999 |
| `categoria` | no | Nuova categoria (testo) | da 1 a 30 caratteri |
| `senza_categoria` | no | Togli la categoria (sì o no) |  |
| `risposta` | no | Nuovo testo detto a chi compra (testo) | da 1 a 500 caratteri |
| `senza_risposta` | no | Togli il testo di risposta (sì o no) |  |
| `durata_ruolo_ore` | no | Il ruolo comprato dura queste ore (numero intero) | da 1 a 8760 |
| `senza_scadenza` | no | Il ruolo comprato non scade più (sì o no) |  |
| `righe` | no | File .txt con altre righe da consegnare (oggetto a elenco) (file) |  |

**Quando dice di no, o avvisa:**

- Il nome dell'oggetto non può essere vuoto.
- Scegli almeno un valore da cambiare.
- Nessun oggetto trovato con questo ID.
- La durata serve solo se l'oggetto dà un ruolo.

### /admin-economia shop-remove

**Rimuove un oggetto dallo shop.**

Lo toglie dalla vendita.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia shop-remove item_id:4`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `item_id` | sì | ID dell'oggetto (vedi /monete shop list) (numero intero) | da 1 a 2147483647 |

### /admin-economia regalabile

**Decidi se un oggetto del negozio si può regalare.**

Se i membri possono passarselo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia regalabile item_id:4 regalabile:False`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `item_id` | sì | ID dell'oggetto (numero intero) | da 1 a 2147483647 |
| `regalabile` | sì | Sì = si può regalare (sì o no) |  |

## Dare e togliere monete

### /admin-economia monete

**Modifica il saldo di un membro.**

Aggiunge, toglie, imposta o azzera il saldo di una persona.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia monete azione:Aggiungi coin membro:@Luca importo:500`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: Aggiungi coin, Togli coin, Imposta il saldo, Azzera il saldo |
| `membro` | sì | Il membro (membro) |  |
| `importo` | no | Quante coin (non serve per azzerare) (numero intero) | da 0 a 1000000000 |

**Quando dice di no, o avvisa:**

- I bot non hanno coin.
- Indica l'importo.

### /admin-economia ruolo

**Aggiungi o togli monete a tutti i membri di un ruolo.**

Lo stesso per tutti quelli che hanno un ruolo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia ruolo ruolo:@Staff azione:Aggiungi importo:200`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo` | sì | Il ruolo (ruolo) |  |
| `azione` | sì | Aggiungi o togli (testo) | scegli tra: Aggiungi, Togli |
| `importo` | sì | Monete a testa (1-1000000) (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- Il ruolo ha troppi membri (massimo …).
- Nessun membro (non bot) ha questo ruolo.

### /admin-economia assegna-winner

**Premio vincitore: assegna coin a un membro, dalla cassa del server.**

Premia il vincitore di un evento **con le monete della cassa**.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia assegna-winner membro:@Sara importo:1000`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro da premiare (membro) |  |
| `importo` | sì | Quante coin assegnare (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- Questo utente non può ricevere premi.
- La cassa non basta — servono **…** coin (ne avete **…**).

### /admin-economia assegna-lobby

**Premio partecipazione: assegna coin a chi è in vocale ORA, dalla cassa del server.**

Premia chi è in vocale in questo momento, dalla cassa.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia assegna-lobby importo:50`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `importo` | sì | Quante coin assegnare a CIASCUNO dei presenti in vocale (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- Nessuno è in vocale in questo momento — nessuna coin assegnata.
- La cassa non basta — servono **…** coin per **…** persone in vocale (ne avete **…**).

### /admin-economia forziere

**Fai comparire dei forzieri di monete in un canale.**

Fa comparire forzieri da aprire con un clic.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia forziere quanti:3 canale:#generale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `quanti` | sì | Quanti forzieri (1-5) (numero intero) | da 1 a 5 |
| `canale` | sì | Dove farli comparire (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Non posso scrivere in questo canale.

### /admin-economia cassa-premium

**Sblocca un mese di bot premium spendendo dalla cassa.**

Usa la cassa per sbloccare un mese di Premium. I tre mesi disponibili si aprono dopo 6 mesi, un anno e due anni dall'arrivo del bot.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia cassa-premium tier:1`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tier` | sì | Quale mese sbloccare: 1° (dopo 6 mesi), 2° (dopo 1 anno) o 3° (dopo 2 anni) (numero intero) | da 1 a 3 |

## Annunci

### /admin-economia annunci vincitori-set

**Imposta il canale dove annunciare i vincitori del mese.**

Annuncia i primi del mese, oppure la top 10 di ogni lunedì. Con `registro:True` il canale riceve ogni minuto il riepilogo dei movimenti di monete.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia annunci vincitori-set channel:#classifica`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Canale dell'annuncio (canale) | tipo: testo, annunci |
| `settimanale` | no | Sì = annuncia la top 10 di ogni settimana (il lunedì) invece dei vincitori del mese (sì o no) |  |
| `registro` | no | Sì = il canale riceve ogni minuto il riepilogo dei movimenti di monete (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non posso scrivere in …: mi servono «Vedere il canale» e «Inviare messaggi».

### /admin-economia annunci vincitori-off

**Disattiva l'annuncio dei vincitori del mese.**

Spegne uno di questi annunci.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia annunci vincitori-off`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `settimanale` | no | Sì = spegne la top 10 della settimana invece dei vincitori del mese (sì o no) |  |
| `registro` | no | Sì = spegne il registro dei movimenti di monete (sì o no) |  |

### /admin-economia annunci clan-set

**Imposta il canale dove annunciare la top 3 gilde del mese.**

Annuncia ogni mese i tre migliori clan.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia annunci clan-set channel:#clan`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Canale dell'annuncio (la 'bacheca clan') (canale) | tipo: testo, annunci |

### /admin-economia annunci clan-off

**Disattiva l'annuncio automatico della top 3 gilde.**

Lo spegne.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-economia annunci clan-off`

## Azzerare

### /admin-economia azzera

**Azzera i saldi di tutto il server (scrivi il nome del server).**

Tutti i saldi a zero. Va scritto il nome esatto del server. XP e livelli non cambiano.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia azzera conferma:Nome del tuo server`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `conferma` | sì | Scrivi qui il nome esatto del server per confermare (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Ti serve il permesso «Gestisci server».
- Il nome scritto non è quello del server: non ho azzerato niente.

### /admin-economia azzera-inventari

**Svuota gli inventari di tutto il server (scrivi il nome del server).**

Svuota gli inventari di tutti. Anche qui serve il nome.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-economia azzera-inventari conferma:Nome del tuo server`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `conferma` | sì | Scrivi qui il nome esatto del server (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Ti serve il permesso «Gestisci server».
- Il nome scritto non è quello del server: non ho azzerato niente.
