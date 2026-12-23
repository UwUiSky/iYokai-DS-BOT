I giochi del bot: da soli, contro un amico o con tutto il canale. Dove c'è una **puntata** si usano le monete del server, mai soldi veri. Lo staff può mettere un minimo, un massimo e una pausa.

## Contro il bot, con puntata

### gioca
Tre giochi rapidi: monetina, dadi, slot.
> /giochi gioca gioco:Monetina (testa o croce, vinci il doppio) puntata:50 scelta:Testa

### roulette
Punta su colore, pari o dispari, dozzina, colonna o un numero. Più è difficile, più paga: da 2 a 36 volte.
> /giochi roulette puntata:50 scommessa:Rosso (x2)
> /giochi roulette puntata:10 scommessa:Un numero (x36) numero:17

### carta
Indovina la carta: colore, seme o valore.
> /giochi carta puntata:50 tipo:Seme (x3,8) scelta:cuori

### scala
Sali un gradino alla volta: a ogni passo il premio cresce, ma puoi cadere. Fermati quando vuoi.
> /giochi scala puntata:50

### rps
Sasso, carta, forbici, con o senza monete.
> /giochi rps scelta:Sasso

### sfide blackjack
Contro il banco: chiedi carta, stai, raddoppia o arrenditi.
> /giochi sfide blackjack puntata:100

### sfide alto-basso
La prossima carta sarà più alta o più bassa? Il premio cresce a ogni risposta giusta.
> /giochi sfide alto-basso puntata:50

### sfide torre
Scegli dove salire: ogni piano rende di più, ma la torre può crollare.
> /giochi sfide torre puntata:50

## Sfidare un membro

L'altro deve accettare con un bottone. Le due poste restano bloccate fino alla fine.

### sfide duello
Un colpo solo, decide il caso.
> /giochi sfide duello membro:@Luca posta:100

### sfide battaglia
A turni, con attacco, difesa e abilità. Si può giocare gratis.
> /giochi sfide battaglia membro:@Luca puntata:100

### sfide tris
Il classico tre in fila.
> /giochi sfide tris membro:@Luca

### sfide forza4
Quattro in fila.
> /giochi sfide forza4 membro:@Luca puntata:50

### sfide scontro
Le vostre creature di fantasia combattono. Si ottengono con gli oggetti del negozio che ne evocano una.
> /giochi sfide scontro membro:@Luca posta:100

### sfide creature
Le tue creature: forza, vittorie e numero.

### sfide battaglie
Le battaglie vinte e perse, e i migliori del server.

### sfide duelli
La classifica dei duelli e i tuoi ultimi.

## Con tutto il canale

### quiz avvia
Domande con quattro risposte e un tempo per rispondere: videogiochi, cultura, scienza o quelle caricate dal tuo server.
> /giochi quiz avvia domande:10 tema:Videogiochi secondi:20

### quiz classifica
Chi sa di più, questa settimana o di sempre.

### indovina-canzone
In vocale: parte un pezzo della canzone e vince chi scrive per primo il titolo.
> /giochi indovina-canzone giri:5

### acronimi
Il bot dà delle lettere, ognuno inventa una frase, poi si vota la migliore.
> /giochi acronimi giocatori:6 turni:3

### carte avvia
Completa la frase con la carta più divertente. Decide un giudice a turno o il voto di tutti. Il pacchetto per adulti parte solo in un canale con limite d'età.
> /giochi carte avvia pacchetto:Gamer punti:5

### battitura
Chi copia per primo, senza errori, il testo dell'immagine.
> /giochi battitura durata:60

### mazzo
Un mazzo da 52 carte condiviso, per giocare a quello che volete voi.
> /giochi mazzo azione:Pesca quante:5

## Da soli, in un minuto

### minato
Il campo minato fatto con gli spoiler, in tre grandezze.
> /giochi minato difficolta:Medio (7x7)

### spinner
Fai girare lo spinner: vince chi lo tiene in moto più a lungo.

### dado-del-giorno
Un tiro al giorno da 1 a 100, con la classifica del server.

### smash
Un personaggio adulto degli anime: smash o pass? Solo nei canali con limite d'età.

## Conteggio

In un canale scelto dallo staff si conta: 1, 2, 3… una persona per volta. Chi sbaglia riporta tutto a zero.

### conteggio classifica
Chi ha contato più numeri giusti.

### conteggio avvisami
Ti chiama quando si arriva a un numero, per esempio il 1000.
> /giochi conteggio avvisami numero:1000

## La tela di pixel

Un disegno comune di 100×100 punti: ognuno colora un pixel, poi aspetta.

### tela vedi
Guarda la tela, o ingrandisce una zona.
> /giochi tela vedi x:20 y:30 zoom:3

### tela colora
Colora un punto. Con `accorcia:True` paghi monete per saltare l'attesa.
> /giochi tela colora x:20 y:30 colore:5

### tela pixel
Chi ha messo un punto e quando.
> /giochi tela pixel x:20 y:30

### tela stato
Quanto manca al prossimo, quanti ne hai messi e quanto costa saltare l'attesa.

## I tuoi numeri

### statistiche
Partite, vincite e perdite, gioco per gioco.

### record
Le 10 vincite più grosse del server.
