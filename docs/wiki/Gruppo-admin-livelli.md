<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-levels.md)

# /admin-livelli

Quanto si guadagna, cosa si vince, dove si annuncia. I dettagli fini su **come** si guadagna sono in [`/admin-livelli-guadagno`](Gruppo-admin-livelli-guadagno.md).

19 comandi · Categoria: [Livelli, monete e clan](Comandi-Livelli-ed-economia.md) · Guida: [Livelli, monete e clan](Livelli-ed-economia.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Regole di base](#regole-di-base)**

- [`/admin-livelli mostra`](#admin-livelli-mostra): Mostra le impostazioni dei livelli di questo server.
- [`/admin-livelli xp`](#admin-livelli-xp): Quanti XP e coin si guadagnano, e come si sommano i moltiplicatori.
- [`/admin-livelli moltiplicatore`](#admin-livelli-moltiplicatore): XP moltiplicati in un canale o per un ruolo (fattore 1 = toglie la regola).
- [`/admin-livelli escludi`](#admin-livelli-escludi): Un canale, una categoria o un ruolo non dà XP (rifallo per toglierlo).
- [`/admin-livelli progressi`](#admin-livelli-progressi): Accende o spegne missioni, serie, traguardi e pass, e fissa l'obiettivo del server.

**[Annunci e aspetto](#annunci-e-aspetto)**

- [`/admin-livelli annuncio`](#admin-livelli-annuncio): Dove e quando annunciare i level-up.
- [`/admin-livelli card`](#admin-livelli-card): Mostra o nascondi in questo server gli sfondi con immagine di card e profili.

**[Premi](#premi)**

- [`/admin-livelli premi aggiungi`](#admin-livelli-premi-aggiungi): Assegna un ruolo a chi raggiunge un livello.
- [`/admin-livelli premi elenco`](#admin-livelli-premi-elenco): Mostra i ruoli-premio configurati su questo server.
- [`/admin-livelli premi modo`](#admin-livelli-premi-modo): Ruoli-premio: tienili tutti o tieni solo quello più alto.
- [`/admin-livelli premi togli`](#admin-livelli-premi-togli): Rimuove un ruolo-premio configurato.
- [`/admin-livelli classifica-ruoli`](#admin-livelli-classifica-ruoli): Un ruolo al primo della classifica XP, ai primi 3 o ai primi 10 (aggiornato ogni ora).
- [`/admin-livelli negozio`](#admin-livelli-negozio): Chiedi conferma prima di ogni acquisto nel negozio (si può spegnere).

**[Correggere](#correggere)**

- [`/admin-livelli membro`](#admin-livelli-membro): Modifica XP e livello di un membro.
- [`/admin-livelli diagnosi`](#admin-livelli-diagnosi): Spiega perché un membro non prende XP in un canale.

**[Azzerare e importare](#azzerare-e-importare)**

- [`/admin-livelli azzera server`](#admin-livelli-azzera-server): Azzera gli XP di tutto il server (prima fa una copia di sicurezza).
- [`/admin-livelli azzera ripristina`](#admin-livelli-azzera-ripristina): Rimette gli XP di una copia di sicurezza (valida 30 giorni).
- [`/admin-livelli azzera auto`](#admin-livelli-azzera-auto): Azzera chi esce o viene bannato; blocca XP e azzeramenti al proprietario.
- [`/admin-livelli azzera importa`](#admin-livelli-azzera-importa): Carica gli XP da un file JSON o CSV esportato da un altro bot.

## Regole di base

### /admin-livelli mostra

**Mostra le impostazioni dei livelli di questo server.**

Tutte le regole attuali in una schermata.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli mostra`

### /admin-livelli xp

**Quanti XP e coin si guadagnano, e come si sommano i moltiplicatori.**

XP per messaggio e per minuto in vocale, monete, attesa tra due messaggi che contano, livello massimo, tasse sui pagamenti, nome e immagine della moneta. Cambia solo ciò che scrivi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli xp testo:15 testo_max:25 attesa:60`
- **Esempio:** `/admin-livelli xp nome_moneta:lanterne`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | no | XP per ogni messaggio che conta (1-100); è il minimo se c'è anche un massimo (numero intero) | da 1 a 100 |
| `attesa` | no | Secondi tra due messaggi che danno XP (10-3600) (numero intero) | da 10 a 3600 |
| `voce_xp` | no | XP per ogni minuto in vocale (0-50; 0 = niente XP in vocale) (numero intero) | da 0 a 50 |
| `voce_coin` | no | Coin per ogni minuto in vocale (0-50) (numero intero) | da 0 a 50 |
| `moltiplicatori` | no | Più moltiplicatori insieme: si sommano oppure vale solo il più alto (testo) | scegli tra: Si sommano, Vale solo il più alto |
| `daily` | no | Coin di /monete daily (0-10000) (numero intero) | da 0 a 10000 |
| `lavoro_min` | no | Coin minimi di /monete work (0-10000) (numero intero) | da 0 a 10000 |
| `lavoro_max` | no | Coin massimi di /monete work (0-10000) (numero intero) | da 0 a 10000 |
| `livello_massimo` | no | Livello massimo raggiungibile (0 = nessun tetto) (numero intero) | da 0 a 1000 |
| `nome_moneta` | no | Come chiamate la moneta nei messaggi (di base «coin») (testo) | da 1 a 20 caratteri |
| `tassa_pay` | no | Percentuale di /monete pay che va alla cassa del server (0-50) (numero intero) | da 0 a 50 |
| `massimo_pay` | no | Massimo per ogni /monete pay (0 = nessun tetto) (numero intero) | da 0 a 1000000 |
| `minimo_pay` | no | Minimo per ogni /monete pay (0 = nessuno) (numero intero) | da 0 a 1000000 |
| `immagine_moneta` | no | Immagine della moneta, mostrata accanto al saldo (di base: la moneta di iYokai) (file) |  |
| `senza_immagine` | no | Sì = togli l'immagine e torna alla moneta di iYokai (sì o no) |  |
| `testo_max` | no | XP massimo per messaggio: l'XP è a sorte tra testo e questo (0 = fisso) (numero intero) | da 0 a 100 |
| `velocita` | no | Velocità dei livelli in % su ogni guadagno (25-500; 100 = normale) (numero intero) | da 25 a 500 |

**Quando dice di no, o avvisa:**

- Scegli: o carichi un'immagine, o la togli.
- Scegli almeno un valore da cambiare.
- L'immagine è troppo grande: al massimo 8 MB.
- La moneta deve essere un'immagine (PNG, JPEG, WEBP).
- Non riesco ad aprire questa immagine: prova con un PNG o un JPEG più piccolo.
- Non sono riuscito a scaricare l'immagine: riprova.

### /admin-livelli moltiplicatore

**XP moltiplicati in un canale o per un ruolo (fattore 1 = toglie la regola).**

In un canale, o per un ruolo, si guadagna di più (o di meno). `1` toglie la regola.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli moltiplicatore fattore:2 ruolo:@Booster`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `fattore` | sì | Da 0.1 a 10 (2 = XP doppi); 1 toglie la regola (numero) | da 0.1 a 10.0 |
| `canale` | no | Il canale (anche vocale) (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |
| `ruolo` | no | Il ruolo (ruolo) |  |

**Quando dice di no, o avvisa:**

- Scegli un canale oppure un ruolo, non entrambi.
- Hai già … moltiplicatori di questo tipo.

### /admin-livelli escludi

**Un canale, una categoria o un ruolo non dà XP (rifallo per toglierlo).**

Un canale, una categoria o un ruolo non dà XP. Ripeterlo lo rimette.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli escludi canale:#spam`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Il canale senza XP (anche vocale o forum). Una categoria vale per tutti i suoi canali (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |
| `ruolo` | no | Il ruolo i cui membri non prendono XP (ruolo) |  |

**Quando dice di no, o avvisa:**

- Scegli un canale oppure un ruolo, non entrambi.
- Hai già … esclusioni di questo tipo.

### /admin-livelli progressi

**Accende o spegne missioni, serie, traguardi e pass, e fissa l'obiettivo del server.**

Accende missioni, giorni di fila, traguardi e pass, e fissa la missione di tutto il server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli progressi attivo:True obiettivo_server:5000`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | no | Sì per accenderli (i premi sono monete e oggetti), no per spegnerli (sì o no) |  |
| `obiettivo_server` | no | Messaggi della settimana per la missione di tutto il server (50-100000) (numero intero) | da 50 a 100000 |

## Annunci e aspetto

### /admin-livelli annuncio

**Dove e quando annunciare i level-up.**

Dove dire che qualcuno è salito: nel canale, in privato, in un canale scelto o da nessuna parte. Puoi scrivere il testo e annunciare solo ogni tot livelli. Con `prova` lo vedi prima.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli annuncio modo:In un canale scelto canale:#livelli ogni:5`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `modo` | no | Dove annunciare: spento, canale in cui scrive, messaggio privato o canale scelto (testo) | scegli tra: Spento, Nel canale in cui scrive, Messaggio privato, In un canale scelto |
| `canale` | no | Il canale (solo con 'canale scelto') (canale) | tipo: testo, annunci |
| `livello_minimo` | no | Non annunciare sotto questo livello (numero intero) | da 0 a 1000 |
| `ogni` | no | Annuncia solo ogni N livelli (5 = ai livelli 5, 10, 15...) (numero intero) | da 1 a 100 |
| `solo_premi` | no | Annuncia solo i livelli che danno un ruolo-premio (sì o no) |  |
| `testo` | no | Il tuo testo: {utente} {livello} {xp} {server} {ruolo_premio} {premio:testo se c'è un ruolo} (testo) | da 1 a 1800 caratteri |
| `testo_base` | no | Sì = torna al testo di iYokai (sì o no) |  |
| `embed` | no | Nome di un embed salvato per l'annuncio (con gli stessi segnaposto); «-» lo toglie (testo) | da 1 a 32 caratteri |
| `immagine` | no | Sì = allega una piccola card con avatar e livello (sì o no) |  |
| `prova` | no | Sì = manda subito un annuncio di prova (una prova ogni 5 minuti) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Non c'è un embed salvato con questo nome (si crea con `/admin-messaggi embed`).
- Scegli almeno un valore da cambiare.
- Aspetta ancora … secondi prima di una nuova prova.
- L'annuncio è spento o senza canale: scegli prima dove annunciare.
- Non posso scrivere in …: mi servono «Vedere il canale» e «Inviare messaggi».

### /admin-livelli card

**Mostra o nascondi in questo server gli sfondi con immagine di card e profili.**

Sfondo e colore delle schede per chi non ne ha scelti, e se permettere immagini personali.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli card colore:#C24A3A`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `sfondi` | no | Sì = ognuno vede la sua immagine; No = solo colori e temi (sì o no) |  |
| `sfondo` | no | Sfondo di tutte le card del server per chi non ne ha uno suo (PNG, JPEG, WEBP; max 8 MB) (file) |  |
| `senza_sfondo` | no | Sì = togli lo sfondo del server (sì o no) |  |
| `colore` | no | Colore di tutte le card per chi non ne ha scelto uno: #RRGGBB oppure auto (dall'icona) (testo) | da 1 a 7 caratteri |
| `senza_colore` | no | Sì = togli il colore del server (sì o no) |  |
| `sfondo_pronto` | no | Sfondo già pronto (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Ti serve il permesso «Gestisci server».
- Scegli: o carichi un'immagine, o la togli.
- Scegli almeno un valore da cambiare.

## Premi

### /admin-livelli premi aggiungi

**Assegna un ruolo a chi raggiunge un livello.**

Un ruolo a chi raggiunge un livello, fino a 3 per livello. Si può chiedere anche un livello in vocale.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli premi aggiungi level:10 role:@Attivo avvisa_dm:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `level` | sì | Livello richiesto (numero intero) | da 1 a 1000 |
| `role` | sì | Ruolo da assegnare al raggiungimento (fino a 3 per livello) (ruolo) |  |
| `avvisa_dm` | no | Manda un messaggio privato a chi riceve il ruolo (sì o no) |  |
| `livello_vocale` | no | Serve anche questo livello vocale (0 = basta il livello) (numero intero) | da 0 a 1000 |

**Quando dice di no, o avvisa:**

- Questo livello ha già … ruoli. Togline uno con `/admin-livelli premi togli`.
- Più ruoli per lo stesso livello sono una funzione del livello …. Il primo ruolo di ogni livello resta libero.

### /admin-livelli premi elenco

**Mostra i ruoli-premio configurati su questo server.**

Tutti i premi, con il loro numero.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli premi elenco`

**Quando dice di no, o avvisa:**

- Nessun ruolo-premio configurato su questo server.

### /admin-livelli premi modo

**Ruoli-premio: tienili tutti o tieni solo quello più alto.**

**Accumula**: si tengono tutti i ruoli. **Sostituisci**: resta solo il più alto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli premi modo modo:Sostituisci (togli i precedenti)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `modo` | sì | 'accumula' li tiene tutti, 'sostituisci' toglie i precedenti (testo) | scegli tra: Accumula (tieni tutti i ruoli), Sostituisci (togli i precedenti) |

**Quando dice di no, o avvisa:**

- Scegli almeno un valore da cambiare.

### /admin-livelli premi togli

**Rimuove un ruolo-premio configurato.**

Toglie un premio, con il numero.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli premi togli reward_id:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `reward_id` | sì | ID della ricompensa (vedi /admin-livelli premi elenco) (numero intero) |  |

### /admin-livelli classifica-ruoli

**Un ruolo al primo della classifica XP, ai primi 3 o ai primi 10 (aggiornato ogni ora).**

Un ruolo a chi è in cima: primo, primi 3 o primi 10. Si aggiorna ogni ora; chi scende lo perde.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli classifica-ruoli fascia:Primi 3 ruolo:@Podio`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `fascia` | sì | A chi va il ruolo (numero intero) | scegli tra: Primo della classifica, Primi 3, Primi 10 |
| `ruolo` | no | Il ruolo (vuoto = togli quello di questa fascia) (ruolo) |  |

**Quando dice di no, o avvisa:**

- Non puoi scegliere un ruolo alto quanto il tuo o più.
- Il bot non può dare questo ruolo: …

### /admin-livelli negozio

**Chiedi conferma prima di ogni acquisto nel negozio (si può spegnere).**

Se chiedere «confermi?» prima di ogni acquisto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli negozio conferma:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `conferma` | sì | Sì = chiede «Confermi?» prima di comprare; No = compra subito (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli almeno un valore da cambiare.

## Correggere

### /admin-livelli membro

**Modifica XP e livello di un membro.**

Aggiunge, toglie o imposta XP e livello di una persona. I ruoli premio si aggiornano.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli membro azione:Imposta il livello membro:@Luca valore:12`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: Aggiungi XP, Togli XP, Imposta il livello, Imposta gli XP dentro il livello, Azzera XP e livello |
| `membro` | sì | Il membro (membro) |  |
| `valore` | no | XP o livello (non serve per azzerare) (numero intero) | da 0 a 10000000 |

**Quando dice di no, o avvisa:**

- Questo lo può fare solo il proprietario del server.
- I bot non hanno XP.
- Indica quanti XP (almeno 1).
- Il livello massimo impostabile è ….

### /admin-livelli diagnosi

**Spiega perché un membro non prende XP in un canale.**

«Perché non prende XP?» Dice se il canale è escluso, se è in attesa, se il modulo è spento.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli diagnosi membro:@Luca canale:#generale`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro (membro) |  |
| `canale` | no | Il canale (di base quello in cui scrivi) (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |

## Azzerare e importare

### /admin-livelli azzera server

**Azzera gli XP di tutto il server (prima fa una copia di sicurezza).**

Azzera gli XP di tutti. Prima fa una copia e chiede di scrivere il nome del server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-livelli azzera server`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Questo lo può fare solo il proprietario del server.

### /admin-livelli azzera ripristina

**Rimette gli XP di una copia di sicurezza (valida 30 giorni).**

Rimette una copia fatta negli ultimi 30 giorni. Chi nel frattempo ne ha guadagnati di più li tiene.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli azzera ripristina copia:1`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `copia` | sì | La copia da rimettere (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Non trovo questa copia: è scaduta oppure non è di questo server.
- Questo lo può fare solo il proprietario del server.

### /admin-livelli azzera auto

**Azzera chi esce o viene bannato; blocca XP e azzeramenti al proprietario.**

Azzera chi esce o viene bannato, e può riservare al proprietario le modifiche a mano: contro gli abusi dello staff.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli azzera auto azzera_su:Chi viene bannato blocca_azzeramento:True`
- **Modulo da accendere:** Livelli & Economia (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azzera_su` | no | Quando azzerare gli XP di una persona (testo) | scegli tra: Nessuno, Chi esce o viene espulso, Chi viene bannato, Uscita e ban |
| `copia` | no | Tieni 30 giorni una copia degli XP azzerati (di base no) (sì o no) |  |
| `blocca_xp` | no | Gli XP a mano (/admin-livelli membro) solo al proprietario del server (sì o no) |  |
| `blocca_azzeramento` | no | Azzerare e ripristinare solo il proprietario del server (sì o no) |  |

**Quando dice di no, o avvisa:**

- Scegli almeno un valore da cambiare.
- Questo lo può fare solo il proprietario del server.

### /admin-livelli azzera importa

**Carica gli XP da un file JSON o CSV esportato da un altro bot.**

Porta gli XP da un altro bot, con un file JSON o CSV. Non toglie mai XP a nessuno.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli azzera importa file:(file)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `file` | sì | File .json o .csv con id e xp di ogni persona (al massimo 50000 righe, 2 MB) (file) |  |

**Quando dice di no, o avvisa:**

- Serve il permesso «Gestisci server».
- Import non fatto: …
- File troppo grande.
- File non scaricabile.
