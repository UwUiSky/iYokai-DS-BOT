<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-games.md)

# /giochi

I giochi del bot: da soli, contro un amico o con tutto il canale. Dove c'è una **puntata** si usano le monete del server, mai soldi veri. Lo staff può mettere un minimo, un massimo e una pausa.

35 comandi · Categoria: [Giochi e divertimento](Comandi-Giochi.md) · Guida: [Giochi](Giochi.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Contro il bot, con puntata](#contro-il-bot-con-puntata)**

- [`/giochi gioca`](#giochi-gioca): Gioca le tue coin: monetina, dadi o slot.
- [`/giochi roulette`](#giochi-roulette): Roulette: colore, pari, dozzina, colonna o numero.
- [`/giochi carta`](#giochi-carta): Indovina la carta estratta: colore, seme o valore.
- [`/giochi scala`](#giochi-scala): Scala fortunata: più sali, più rende.
- [`/giochi rps`](#giochi-rps): Carta, forbici, sasso contro il bot.
- [`/giochi sfide blackjack`](#giochi-sfide-blackjack): Blackjack contro il banco: carta, stai, raddoppia, arrenditi.
- [`/giochi sfide alto-basso`](#giochi-sfide-alto-basso): Più alta o più bassa? Il premio cresce a ogni risposta giusta.
- [`/giochi sfide torre`](#giochi-sfide-torre): Sali la torre: ogni piano rende di più, ma può crollare.

**[Sfidare un membro](#sfidare-un-membro)**

- [`/giochi sfide duello`](#giochi-sfide-duello): Sfida un membro a duello: chi vince prende la posta.
- [`/giochi sfide battaglia`](#giochi-sfide-battaglia): Battaglia a turni contro un membro: attacco, difesa e abilità, anche con una puntata.
- [`/giochi sfide tris`](#giochi-sfide-tris): Tris contro un membro, anche con una puntata.
- [`/giochi sfide forza4`](#giochi-sfide-forza4): Forza 4 contro un membro, anche con una puntata.
- [`/giochi sfide scontro`](#giochi-sfide-scontro): Fai combattere la tua creatura contro quella di un membro, con una posta.
- [`/giochi sfide creature`](#giochi-sfide-creature): Le tue creature di fantasia: forza e vittorie.
- [`/giochi sfide battaglie`](#giochi-sfide-battaglie): Le battaglie vinte e perse di un membro e i migliori del server.
- [`/giochi sfide duelli`](#giochi-sfide-duelli): Classifica dei duelli e i tuoi ultimi.

**[Con tutto il canale](#con-tutto-il-canale)**

- [`/giochi quiz avvia`](#giochi-quiz-avvia): Avvia un quiz a domande nel canale.
- [`/giochi quiz classifica`](#giochi-quiz-classifica): Classifica del quiz: questa settimana o di sempre.
- [`/giochi indovina-canzone`](#giochi-indovina-canzone): Indovina la canzone da un breve estratto, in vocale.
- [`/giochi acronimi`](#giochi-acronimi): Inventa frasi che seguono le lettere date e vota la migliore.
- [`/giochi carte avvia`](#giochi-carte-avvia): Gioco di carte: completa la frase con la carta più divertente.
- [`/giochi battitura`](#giochi-battitura): Gara di battitura: copia il testo mostrato nell'immagine.
- [`/giochi mazzo`](#giochi-mazzo): Un mazzo di 52 carte per il server: pesca, rimescola, controlla.

**[Da soli, in un minuto](#da-soli-in-un-minuto)**

- [`/giochi minato`](#giochi-minato): Campo minato: tocca gli spoiler ed evita le mine.
- [`/giochi spinner`](#giochi-spinner): Fai girare lo spinner: vince chi lo fa girare più a lungo.
- [`/giochi dado-del-giorno`](#giochi-dado-del-giorno): Un tiro al giorno da 1 a 100 e la classifica del server.
- [`/giochi smash`](#giochi-smash): Smash or pass: un personaggio adulto di AniList (solo canali con limite d'età).

**[Conteggio](#conteggio)**

- [`/giochi conteggio classifica`](#giochi-conteggio-classifica): Chi ha contato più numeri giusti.
- [`/giochi conteggio avvisami`](#giochi-conteggio-avvisami): Ti avviso nel canale quando il conteggio arriva a un numero.

**[La tela di pixel](#la-tela-di-pixel)**

- [`/giochi tela vedi`](#giochi-tela-vedi): Guarda la tela di pixel del server, o una zona ingrandita.
- [`/giochi tela colora`](#giochi-tela-colora): Colora un pixel della tela (c'è una pausa tra un pixel e l'altro).
- [`/giochi tela pixel`](#giochi-tela-pixel): Chi ha colorato un pixel e quando.
- [`/giochi tela stato`](#giochi-tela-stato): La tua pausa, i tuoi pixel e quanto costa saltarla.

**[I tuoi numeri](#i-tuoi-numeri)**

- [`/giochi statistiche`](#giochi-statistiche): Le tue partite, vincite e perdite per gioco.
- [`/giochi record`](#giochi-record): Le 10 vincite più grosse del server.

## Contro il bot, con puntata

### /giochi gioca

**Gioca le tue coin: monetina, dadi o slot.**

Tre giochi rapidi: monetina, dadi, slot.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi gioca gioco:Monetina (testa o croce, vinci il doppio) puntata:50 scelta:Testa`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `gioco` | sì | A cosa giocare (testo) | scegli tra: Monetina (testa o croce, vinci il doppio), Dadi (tu contro il bot), Slot (tre rulli) |
| `puntata` | sì | Quante coin puntare (il server può limitare minimo e massimo) (numero intero) | da 1 a 1000000 |
| `scelta` | no | Solo per la monetina: testa o croce (testo) | scegli tra: Testa, Croce |

**Quando dice di no, o avvisa:**

- Le coin vivono nel modulo Livelli, che qui non è attivo: un amministratore può attivarlo con `/admin-bot setup attiva`.
- Per la monetina scegli testa o croce.
- Piano! Aspetta ancora … secondi tra una partita e l'altra.

### /giochi roulette

**Roulette: colore, pari, dozzina, colonna o numero.**

Punta su colore, pari o dispari, dozzina, colonna o un numero. Più è difficile, più paga: da 2 a 36 volte.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi roulette puntata:50 scommessa:Rosso (x2)`
- **Esempio:** `/giochi roulette puntata:10 scommessa:Un numero (x36) numero:17`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `puntata` | sì | Quante monete puntare (numero intero) | da 1 a 1000000 |
| `scommessa` | sì | Su cosa punti (testo) | scegli tra: Rosso (x2), Nero (x2), Pari (x2), Dispari (x2), 1-18 (x2), 19-36 (x2), Prima dozzina 1-12 (x3), Seconda dozzina 13-24 (x3), Terza dozzina 25-36 (x3), Colonna 1 (x3), Colonna 2 (x3), Colonna 3 (x3), Un numero (x36) |
| `numero` | no | Solo per «Un numero»: da 0 a 36 (numero intero) | da 0 a 36 |

**Quando dice di no, o avvisa:**

- Per puntare su un numero scrivilo nell'opzione `numero` (da 0 a 36).
- Piano! Aspetta ancora … secondi tra una partita e l'altra.

### /giochi carta

**Indovina la carta estratta: colore, seme o valore.**

Indovina la carta: colore, seme o valore.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi carta puntata:50 tipo:Seme (x3,8) scelta:cuori`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `puntata` | sì | Quante monete puntare (numero intero) | da 1 a 1000000 |
| `tipo` | sì | Cosa indovinare (testo) | scegli tra: Colore (x1,9), Seme (x3,8), Valore (x12) |
| `scelta` | sì | rosso o nero; cuori, quadri, fiori o picche; A, 2-10, J, Q, K (testo) | da 1 a 10 caratteri |

**Quando dice di no, o avvisa:**

- Scelta non valida. Puoi scrivere: ….
- Piano! Aspetta ancora … secondi tra una partita e l'altra.

### /giochi scala

**Scala fortunata: più sali, più rende.**

Sali un gradino alla volta: a ogni passo il premio cresce, ma puoi cadere. Fermati quando vuoi.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi scala puntata:50`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `puntata` | sì | Quante monete puntare (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- Piano! Aspetta ancora … secondi tra una partita e l'altra.

### /giochi rps

**Carta, forbici, sasso contro il bot.**

Sasso, carta, forbici, con o senza monete.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi rps scelta:Sasso`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `scelta` | sì | Sasso, carta o forbici (testo) | scegli tra: Sasso, Carta, Forbici |
| `puntata` | no | Monete da puntare (facoltativo: senza puntata è solo un gioco) (numero intero) | da 1 a 1000000 |

### /giochi sfide blackjack

**Blackjack contro il banco: carta, stai, raddoppia, arrenditi.**

Contro il banco: chiedi carta, stai, raddoppia o arrenditi.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi sfide blackjack puntata:100`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `puntata` | sì | Quante monete puntare (numero intero) | da 1 a 1000000 |

### /giochi sfide alto-basso

**Più alta o più bassa? Il premio cresce a ogni risposta giusta.**

La prossima carta sarà più alta o più bassa? Il premio cresce a ogni risposta giusta.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi sfide alto-basso puntata:50`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `puntata` | sì | Quante monete puntare (numero intero) | da 1 a 1000000 |

### /giochi sfide torre

**Sali la torre: ogni piano rende di più, ma può crollare.**

Scegli dove salire: ogni piano rende di più, ma la torre può crollare.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi sfide torre puntata:50`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `puntata` | sì | Quante monete puntare (numero intero) | da 1 a 1000000 |

## Sfidare un membro

L'altro deve accettare con un bottone. Le due poste restano bloccate fino alla fine.

### /giochi sfide duello

**Sfida un membro a duello: chi vince prende la posta.**

Un colpo solo, decide il caso.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi sfide duello membro:@Luca posta:100`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Chi sfidi (membro) |  |
| `posta` | sì | Monete in palio (1-100000) (numero intero) | da 1 a 100000 |

**Quando dice di no, o avvisa:**

- Non puoi sfidare te stesso né un bot.
- Questa persona non accetta niente da te.
- Hai già una sfida aperta: aspetta la risposta.

### /giochi sfide battaglia

**Battaglia a turni contro un membro: attacco, difesa e abilità, anche con una puntata.**

A turni, con attacco, difesa e abilità. Si può giocare gratis.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi sfide battaglia membro:@Luca puntata:100`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Chi sfidi (membro) |  |
| `puntata` | no | Monete in palio (0 = solo per divertimento) (numero intero) | da 0 a 100000 |

**Quando dice di no, o avvisa:**

- Non puoi sfidare te stesso né un bot.
- Questa persona non accetta niente da te.

### /giochi sfide tris

**Tris contro un membro, anche con una puntata.**

Il classico tre in fila.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi sfide tris membro:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Chi sfidi (membro) |  |
| `puntata` | no | Monete in palio (0 = solo per divertimento) (numero intero) | da 0 a 100000 |

**Quando dice di no, o avvisa:**

- Non puoi sfidare te stesso né un bot.
- Questa persona non accetta niente da te.

### /giochi sfide forza4

**Forza 4 contro un membro, anche con una puntata.**

Quattro in fila.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi sfide forza4 membro:@Luca puntata:50`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Chi sfidi (membro) |  |
| `puntata` | no | Monete in palio (0 = solo per divertimento) (numero intero) | da 0 a 100000 |

**Quando dice di no, o avvisa:**

- Non puoi sfidare te stesso né un bot.
- Questa persona non accetta niente da te.

### /giochi sfide scontro

**Fai combattere la tua creatura contro quella di un membro, con una posta.**

Le vostre creature di fantasia combattono. Si ottengono con gli oggetti del negozio che ne evocano una.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi sfide scontro membro:@Luca posta:100`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Chi sfidi (membro) |  |
| `posta` | sì | Monete in palio (1-100000) (numero intero) | da 1 a 100000 |
| `creatura` | no | ID della tua creatura (vedi /giochi sfide creature); di base la più forte (numero intero) | da 1 a 2000000000 |

**Quando dice di no, o avvisa:**

- Non puoi sfidare te stesso né un bot.
- Questa persona non accetta niente da te.
- Chi hai sfidato non ha nessuna creatura.
- Hai già una sfida aperta: aspetta la risposta.

### /giochi sfide creature

**Le tue creature di fantasia: forza e vittorie.**

Le tue creature: forza, vittorie e numero.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi sfide creature`

**Quando dice di no, o avvisa:**

- Non hai nessuna creatura. Compra un oggetto-creatura al negozio e usalo con `/monete usa`.

### /giochi sfide battaglie

**Le battaglie vinte e perse di un membro e i migliori del server.**

Le battaglie vinte e perse, e i migliori del server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi sfide battaglie`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | no | Di chi vuoi le statistiche (di base le tue) (membro) |  |

### /giochi sfide duelli

**Classifica dei duelli e i tuoi ultimi.**

La classifica dei duelli e i tuoi ultimi.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi sfide duelli`

**Quando dice di no, o avvisa:**

- Nessuna partita registrata.

## Con tutto il canale

### /giochi quiz avvia

**Avvia un quiz a domande nel canale.**

Domande con quattro risposte e un tempo per rispondere: videogiochi, cultura, scienza o quelle caricate dal tuo server.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi quiz avvia domande:10 tema:Videogiochi secondi:20`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `domande` | no | Quante domande, da 3 a 15 (di base 5) (numero intero) | da 3 a 15 |
| `tema` | no | Da dove prendere le domande (di base: tutte) (testo) | scegli tra: Videogiochi, Cultura, Scienza, Domande del server, Tutte |
| `punti` | no | Punti per ogni risposta giusta, da 1 a 50 (di base: regole del server) (numero intero) | da 1 a 50 |
| `secondi` | no | Secondi per domanda, da 10 a 120 (di base: regole del server) (numero intero) | da 10 a 120 |

**Quando dice di no, o avvisa:**

- In questo canale c'è già un quiz in corso.
- Per questo tema ci sono meno di … domande. Caricane con `/admin-giochi quiz carica`.

### /giochi quiz classifica

**Classifica del quiz: questa settimana o di sempre.**

Chi sa di più, questa settimana o di sempre.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi quiz classifica`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `vista` | no | Quale classifica (di base: questa settimana) (testo) | scegli tra: Questa settimana, Di sempre |

### /giochi indovina-canzone

**Indovina la canzone da un breve estratto, in vocale.**

In vocale: parte un pezzo della canzone e vince chi scrive per primo il titolo.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Esempio:** `/giochi indovina-canzone giri:5`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `giri` | no | Quanti brani (1-10) (numero intero) | da 1 a 10 |
| `ferma` | no | Ferma la partita in corso (sì o no) |  |

**Quando dice di no, o avvisa:**

- L'owner non ha ancora messo brani utilizzabili per il gioco.
- C'è già una partita in questo server.
- La partita si è fermata: non riesco più a suonare.
- Non c'è nessuna partita in corso.
- Solo chi ha avviato la partita, o chi gestisce il server, può fermarla.

### /giochi acronimi

**Inventa frasi che seguono le lettere date e vota la migliore.**

Il bot dà delle lettere, ognuno inventa una frase, poi si vota la migliore.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi acronimi giocatori:6 turni:3`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `giocatori` | no | Quanti giocatori al massimo, da 3 a 10 (di base 6) (numero intero) | da 3 a 10 |
| `turni` | no | Quanti turni, da 1 a 5 (di base 3) (numero intero) | da 1 a 5 |

**Quando dice di no, o avvisa:**

- In questo canale c'è già una partita.
- Partita annullata: non ci sono abbastanza giocatori.

### /giochi carte avvia

**Gioco di carte: completa la frase con la carta più divertente.**

Completa la frase con la carta più divertente. Decide un giudice a turno o il voto di tutti. Il pacchetto per adulti parte solo in un canale con limite d'età.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi carte avvia pacchetto:Gamer punti:5`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pacchetto` | no | Quali carte usare (di base: tutte quelle accese nel server) (testo) | scegli tra: Tutti, Base, Nerd, Gamer, Adulti (solo canali con limite d'età) |
| `punti` | no | Punti per vincere, da 2 a 10 (di base 5) (numero intero) | da 2 a 10 |
| `modo` | no | Chi sceglie la risposta migliore (di base: un giudice a turno) (testo) | scegli tra: Giudice a turno, Voto di tutti |

**Quando dice di no, o avvisa:**

- In questo canale c'è già una partita.
- Partita annullata: non ci sono abbastanza giocatori.
- Non ci sono abbastanza carte per … giocatori con questo pacchetto: scegli «Tutti».
- Il pacchetto adulti parte solo se è acceso nel server (`/admin-giochi carte pacchetti`) e in un canale con limite d'età.

### /giochi battitura

**Gara di battitura: copia il testo mostrato nell'immagine.**

Chi copia per primo, senza errori, il testo dell'immagine.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi battitura durata:60`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `durata` | no | Secondi a disposizione, da 20 a 120 (di base 60) (numero intero) | da 20 a 120 |

**Quando dice di no, o avvisa:**

- In questo canale c'è già una partita.
- Partita annullata: non ci sono abbastanza giocatori.

### /giochi mazzo

**Un mazzo di 52 carte per il server: pesca, rimescola, controlla.**

Un mazzo da 52 carte condiviso, per giocare a quello che volete voi.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi mazzo azione:Pesca quante:5`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | no | Cosa fare (di base: pesca) (testo) | scegli tra: Pesca, Rimescola, Carte restanti |
| `quante` | no | Quante carte pescare, da 1 a 10 (numero intero) | da 1 a 10 |

## Da soli, in un minuto

### /giochi minato

**Campo minato: tocca gli spoiler ed evita le mine.**

Il campo minato fatto con gli spoiler, in tre grandezze.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi minato difficolta:Medio (7x7)`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `difficolta` | no | Quanto è grande il campo (di base: facile) (testo) | scegli tra: Facile (5x5), Medio (7x7), Difficile (9x9) |

### /giochi spinner

**Fai girare lo spinner: vince chi lo fa girare più a lungo.**

Fai girare lo spinner: vince chi lo tiene in moto più a lungo.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi spinner`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

### /giochi dado-del-giorno

**Un tiro al giorno da 1 a 100 e la classifica del server.**

Un tiro al giorno da 1 a 100, con la classifica del server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi dado-del-giorno`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `vista` | no | Quale classifica mostrare (di base: oggi) (testo) | scegli tra: Oggi, Ieri, Sempre |

### /giochi smash

**Smash or pass: un personaggio adulto di AniList (solo canali con limite d'età).**

Un personaggio adulto degli anime: smash o pass? Solo nei canali con limite d'età.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi smash`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Smash or pass si gioca solo in un canale con limite d'età.
- Non riesco a pescare un personaggio adesso. Riprova tra poco.

## Conteggio

In un canale scelto dallo staff si conta: 1, 2, 3… una persona per volta. Chi sbaglia riporta tutto a zero.

### /giochi conteggio classifica

**Chi ha contato più numeri giusti.**

Chi ha contato più numeri giusti.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi conteggio classifica`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Un canale del conteggio (se vuoto, tutto il server) (canale) | tipo: testo, annunci |
| `pagina` | no | Pagina (10 per pagina) (numero intero) | da 1 a 100 |

**Quando dice di no, o avvisa:**

- Nessuno ha ancora contato.

### /giochi conteggio avvisami

**Ti avviso nel canale quando il conteggio arriva a un numero.**

Ti chiama quando si arriva a un numero, per esempio il 1000.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi conteggio avvisami numero:1000`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | no | Il numero da aspettare (numero intero) | da 1 a 999999999 |
| `canale` | no | Il canale (se il server ne ha uno solo si capisce da sé) (canale) | tipo: testo, annunci |
| `togli` | no | Togli tutti i tuoi avvisi (sì o no) |  |

**Quando dice di no, o avvisa:**

- Avvisi tolti: ….
- Indica un canale del conteggio e il numero da aspettare.
- Quel numero è già stato superato: scegline uno più avanti.
- Hai già 5 avvisi in questo server: toglili con «togli» prima di aggiungerne.

## La tela di pixel

Un disegno comune di 100×100 punti: ognuno colora un pixel, poi aspetta.

### /giochi tela vedi

**Guarda la tela di pixel del server, o una zona ingrandita.**

Guarda la tela, o ingrandisce una zona.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi tela vedi x:20 y:30 zoom:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `x` | no | Colonna al centro della zona (0-99) (numero intero) | da 0 a 99 |
| `y` | no | Riga al centro della zona (0-99) (numero intero) | da 0 a 99 |
| `zoom` | no | 1 = tutta la tela, 4 = zona piccolissima (numero intero) | da 1 a 4 |

### /giochi tela colora

**Colora un pixel della tela (c'è una pausa tra un pixel e l'altro).**

Colora un punto. Con `accorcia:True` paghi monete per saltare l'attesa.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi tela colora x:20 y:30 colore:5`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `x` | sì | Colonna (0-99) (numero intero) | da 0 a 99 |
| `y` | sì | Riga (0-99) (numero intero) | da 0 a 99 |
| `colore` | sì | Il colore (0-15) (numero intero) | da 0 a 15 |
| `accorcia` | no | Se sei in pausa, paga monete per saltarla (sì o no) |  |

### /giochi tela pixel

**Chi ha colorato un pixel e quando.**

Chi ha messo un punto e quando.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi tela pixel x:20 y:30`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `x` | sì | Colonna (0-99) (numero intero) | da 0 a 99 |
| `y` | sì | Riga (0-99) (numero intero) | da 0 a 99 |

**Quando dice di no, o avvisa:**

- Il pixel (…, …) è ancora vuoto.

### /giochi tela stato

**La tua pausa, i tuoi pixel e quanto costa saltarla.**

Quanto manca al prossimo, quanti ne hai messi e quanto costa saltare l'attesa.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi tela stato`

## I tuoi numeri

### /giochi statistiche

**Le tue partite, vincite e perdite per gioco.**

Partite, vincite e perdite, gioco per gioco.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi statistiche`

**Quando dice di no, o avvisa:**

- Nessuna partita registrata.

### /giochi record

**Le 10 vincite più grosse del server.**

Le 10 vincite più grosse del server.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi record`

**Quando dice di no, o avvisa:**

- Nessuna partita registrata.
