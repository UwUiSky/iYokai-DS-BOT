<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-utility-server.md)

# /utility-server

La vita del server: eventi, sondaggi, inviti, compleanni, comandi personalizzati e bacheca.

25 comandi · Categoria: [Utilità](Comandi-Utility.md) · Guida: [Utilità](Utilita.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Eventi](#eventi)**

- [`/utility-server eventi crea`](#utility-server-eventi-crea): Crea un evento con iscrizioni, posti e promemoria.
- [`/utility-server eventi elenco`](#utility-server-eventi-elenco): I prossimi eventi, o gli iscritti di un evento.
- [`/utility-server eventi modifica`](#utility-server-eventi-modifica): Cambia titolo, data, posti o descrizione di un evento.
- [`/utility-server eventi annulla`](#utility-server-eventi-annulla): Annulla un evento: gli iscritti non possono più cambiare.

**[Sondaggi](#sondaggi)**

- [`/utility-server sondaggi crea`](#utility-server-sondaggi-crea): Crea un sondaggio (fino a 10 opzioni).
- [`/utility-server sondaggi bottoni`](#utility-server-sondaggi-bottoni): Crea un sondaggio a bottoni (fino a 20 opzioni).
- [`/utility-server sondaggi modifica`](#utility-server-sondaggi-modifica): Cambia domanda, opzioni o durata di un sondaggio a bottoni aperto.
- [`/utility-server sondaggi gestisci`](#utility-server-sondaggi-gestisci): Elenco, riepilogo o chiusura dei sondaggi a bottoni.

**[Inviti](#inviti)**

- [`/utility-server inviti utente`](#utility-server-inviti-utente): Quante persone ha invitato un membro.
- [`/utility-server inviti classifica`](#utility-server-inviti-classifica): I 10 membri che hanno invitato più persone.
- [`/utility-server inviti storico`](#utility-server-inviti-storico): Chi ha invitato un membro e le ultime persone che ha portato.
- [`/utility-server inviti codici`](#utility-server-inviti-codici): I tuoi codici d'invito, a pagine da 10.
- [`/utility-server inviti link`](#utility-server-inviti-link): Il tuo link d'invito personale, che passa dal sito del bot.

**[Compleanni](#compleanni)**

- [`/utility-server compleanno imposta`](#utility-server-compleanno-imposta): Registra il tuo compleanno (solo giorno e mese).
- [`/utility-server compleanno mostra`](#utility-server-compleanno-mostra): Mostra il tuo compleanno o quello di un membro.
- [`/utility-server compleanno prossimi`](#utility-server-compleanno-prossimi): I prossimi compleanni del server.
- [`/utility-server compleanno rimuovi`](#utility-server-compleanno-rimuovi): Cancella il tuo compleanno.

**[Comandi personalizzati (tag)](#comandi-personalizzati-tag)**

- [`/utility-server tag usa`](#utility-server-tag-usa): Usa un comando personalizzato di questo server.
- [`/utility-server tag crea`](#utility-server-tag-crea): Crea un tag tuo (serve il ruolo scelto dal server).
- [`/utility-server tag modifica`](#utility-server-tag-modifica): Cambia il testo di un tag che hai creato tu.
- [`/utility-server tag elimina`](#utility-server-tag-elimina): Elimina un tag che hai creato tu.
- [`/utility-server tag prendi`](#utility-server-tag-prendi): Prendi un tag il cui autore ha lasciato il server.
- [`/utility-server tag prova`](#utility-server-tag-prova): Prova uno script di tag: non salva niente e non scrive i dati veri.

**[Bacheca](#bacheca)**

- [`/utility-server stelle caso`](#utility-server-stelle-caso): Un messaggio a caso dalla bacheca.
- [`/utility-server stelle classifica`](#utility-server-stelle-classifica): Chi ha ricevuto più stelle in bacheca.

## Eventi

### /utility-server eventi crea

**Crea un evento con iscrizioni, posti e promemoria.**

Un evento con iscrizioni a bottoni, posti limitati, lista d'attesa e promemoria. Può creare anche l'evento di Discord.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-server eventi crea titolo:Torneo di carte quando:24/12/2026 21:00 posti:16`
- **Esempio:** `/utility-server eventi crea titolo:Serata film quando:3d evento_discord:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `titolo` | sì | Il titolo (massimo 100 caratteri) (testo) | da 1 a 100 caratteri |
| `quando` | sì | Data e ora (24/12/2026 21:00, nel tuo fuso) oppure tra quanto (3d, 5h) (testo) | da 2 a 20 caratteri |
| `posti` | no | Quanti posti (massimo 500); con i posti pieni c'è la lista d'attesa (numero intero) | da 1 a 500 |
| `descrizione` | no | Di cosa si tratta (massimo 1000 caratteri) (testo) | da 0 a 1000 caratteri |
| `ruolo_ping` | no | Un ruolo da avvisare (serve il permesso «Menziona tutti») (ruolo) |  |
| `canale` | no | Dove pubblicarlo (di base questo canale) (canale) | tipo: testo, annunci |
| `evento_discord` | no | Crea anche l'evento nativo di Discord (sì o no) |  |

**Quando dice di no, o avvisa:**

- Per creare un evento serve il permesso «Crea eventi».
- In quel canale non posso scrivere io, o non puoi scrivere tu.
- Hai già … eventi in programma. Annullane uno.
- Non sono riuscito a pubblicare l'evento.

### /utility-server eventi elenco

**I prossimi eventi, o gli iscritti di un evento.**

I prossimi eventi, o gli iscritti di uno.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility-server eventi elenco`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `evento` | no | Un evento: ne mostra gli iscritti (scegli dall'elenco) (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Nessun evento in programma.
- Evento non trovato o già finito.

### /utility-server eventi modifica

**Cambia titolo, data, posti o descrizione di un evento.**

Cambia titolo, data, posti o testo. Se si aggiungono posti, chi è in lista d'attesa entra e viene avvisato.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-server eventi modifica evento:Serata film posti:30`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `evento` | sì | L'evento (scegli dall'elenco) (testo) | da 1 a 20 caratteri |
| `titolo` | no | Nuovo titolo (massimo 100 caratteri) (testo) | da 1 a 100 caratteri |
| `quando` | no | Nuova data e ora, o tra quanto (3d, 5h) (testo) | da 2 a 20 caratteri |
| `posti` | no | Nuovi posti (0 = senza limite) (numero intero) | da 0 a 500 |
| `descrizione` | no | Nuova descrizione (massimo 1000 caratteri) (testo) | da 1 a 1000 caratteri |

**Quando dice di no, o avvisa:**

- Dimmi almeno una cosa da cambiare.
- Evento non trovato o già finito.
- Puoi cambiare solo i tuoi eventi, o servono «Gestisci eventi».

### /utility-server eventi annulla

**Annulla un evento: gli iscritti non possono più cambiare.**

Lo annulla: gli iscritti non possono più cambiare.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-server eventi annulla evento:Serata film`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `evento` | sì | L'evento (scegli dall'elenco) (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Evento non trovato o già finito.
- Puoi cambiare solo i tuoi eventi, o servono «Gestisci eventi».

## Sondaggi

### /utility-server sondaggi crea

**Crea un sondaggio (fino a 10 opzioni).**

Il sondaggio di Discord, fino a 10 opzioni. In più: una discussione collegata, l'inizio programmato, la chiusura a un numero di voti e un premio per i votanti.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-server sondaggi crea question:Che giochiamo stasera? option1:Minecraft option2:Among Us`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `question` | sì | La domanda del sondaggio (massimo 300 caratteri) (testo) | da 1 a 300 caratteri |
| `option1` | no | Prima opzione (vuota con la seconda = sì/no) (testo) | da 1 a 55 caratteri |
| `option2` | no | Seconda opzione (massimo 55 caratteri) (testo) | da 1 a 55 caratteri |
| `option3` | no | Terza opzione (facoltativa) (testo) | da 1 a 55 caratteri |
| `option4` | no | Quarta opzione (facoltativa) (testo) | da 1 a 55 caratteri |
| `option5` | no | Quinta opzione (facoltativa) (testo) | da 1 a 55 caratteri |
| `option6` | no | Sesta opzione (facoltativa) (testo) | da 1 a 55 caratteri |
| `option7` | no | Settima opzione (facoltativa) (testo) | da 1 a 55 caratteri |
| `option8` | no | Ottava opzione (facoltativa) (testo) | da 1 a 55 caratteri |
| `option9` | no | Nona opzione (facoltativa) (testo) | da 1 a 55 caratteri |
| `option10` | no | Decima opzione (facoltativa) (testo) | da 1 a 55 caratteri |
| `duration_hours` | no | Durata in ore (default 24, massimo 768 = 32 giorni) (numero intero) | da 1 a 768 |
| `multiple` | no | Permetti di votare più di un'opzione (sì o no) |  |
| `discussione` | no | Apri un thread per discutere il sondaggio (sì o no) |  |
| `inizia_tra` | no | Si pubblica più tardi: 30m, 12h, 7d (da 1 minuto a 30 giorni) (testo) | da 2 a 6 caratteri |
| `chiudi_a_voti` | no | Si chiude da solo dopo tanti voti (massimo 100000) (numero intero) | da 1 a 100000 |
| `premio_monete` | no | Premio in monete per chi viene estratto tra i votanti (1-100000, a testa) (numero intero) | da 1 a 100000 |
| `vincitori` | no | Quante persone estrarre per il premio (1-10, di base 1) (numero intero) | da 1 a 10 |

**Quando dice di no, o avvisa:**

- Il premio è in monete: serve il modulo livelli ed economia acceso.
- Servono almeno due opzioni (oppure nessuna, per un sì/no).
- Sondaggio pubblicato, ma non ho potuto aprire il thread (permessi?).
- Il sondaggio può iniziare tra 1 minuto e 30 giorni.
- In quel canale non posso scrivere o tu non puoi scrivere.

### /utility-server sondaggi bottoni

**Crea un sondaggio a bottoni (fino a 20 opzioni).**

La versione del bot, fino a 20 opzioni: voto anonimo, risultati solo alla fine, voto riservato a un ruolo, voto pesato.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-server sondaggi bottoni domanda:Nuovo logo? opzioni:Volpe | Lanterna | Luna anonimo:True risultati:alla fine`
- **Modulo da accendere:** Poll (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `domanda` | sì | La domanda (massimo 256 caratteri) (testo) | da 1 a 256 caratteri |
| `opzioni` | sì | Le opzioni separate da \| (da 2 a 20, massimo 80 caratteri l'una) (testo) | da 3 a 1700 caratteri |
| `durata` | no | Quanto dura: 30m, 12h, 7d (massimo 30d; di base 24h) (testo) | da 2 a 6 caratteri |
| `anonimo` | no | Nessuno vede chi ha votato, nemmeno lo staff (sì o no) |  |
| `risultati` | no | Quando si vedono i risultati (testo) | scegli tra: subito, alla fine |
| `multipla` | no | Si può votare più di un'opzione (sì o no) |  |
| `ruolo` | no | Può votare solo chi ha questo ruolo (altri ruoli da «Gestisci») (ruolo) |  |
| `pesato` | no | Il voto vale il peso del ruolo (lo decide lo staff) (sì o no) |  |
| `chiudi_a_voti` | no | Si chiude da solo quando hanno votato tante persone (numero intero) | da 1 a 100000 |
| `canale` | no | Dove pubblicarlo (di base questo canale) (canale) | tipo: testo, annunci |
| `inizia_tra` | no | Si pubblica più tardi: 30m, 12h, 7d (da 1 minuto a 30 giorni) (testo) | da 2 a 6 caratteri |

**Quando dice di no, o avvisa:**

- La durata va da 1 minuto a 30 giorni.
- In quel canale non posso scrivere o tu non puoi scrivere.
- Hai già … sondaggi aperti.
- Il sondaggio può iniziare tra 1 minuto e 30 giorni.
- Non sono riuscito a pubblicare il sondaggio.

### /utility-server sondaggi modifica

**Cambia domanda, opzioni o durata di un sondaggio a bottoni aperto.**

Cambia domanda, opzioni o durata di un sondaggio a bottoni ancora aperto.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-server sondaggi modifica sondaggio:Nuovo logo?`
- **Modulo da accendere:** Poll (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `sondaggio` | sì | Il sondaggio da cambiare (scegli dall'elenco) (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Sondaggio non trovato.
- Non puoi gestire questo sondaggio.

### /utility-server sondaggi gestisci

**Elenco, riepilogo o chiusura dei sondaggi a bottoni.**

Elenco, risultati finora, o chiusura anticipata.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-server sondaggi gestisci azione:elenco`
- **Modulo da accendere:** Poll (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: elenco, riepilogo, chiudi |
| `sondaggio` | no | Il sondaggio (serve per riepilogo e chiudi) (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Sondaggio non trovato.
- Non puoi gestire questo sondaggio.
- Si pubblica ….

## Inviti

Il bot riconosce quasi sempre quale invito è stato usato, non sempre: con tanti ingressi insieme può sbagliare.

### /utility-server inviti utente

**Quante persone ha invitato un membro.**

Quante persone hai portato, e quante sono rimaste.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-server inviti utente utente:@Luca`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | no | Il membro (se vuoto, tu) (membro) |  |

**Quando dice di no, o avvisa:**

- Non ho registrato con quale invito è entrato.

### /utility-server inviti classifica

**I 10 membri che hanno invitato più persone.**

I 10 che hanno invitato di più.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-server inviti classifica giorni:30`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `giorni` | no | Conta solo gli ingressi degli ultimi giorni (vuoto: da sempre) (numero intero) | da 1 a 365 |

**Quando dice di no, o avvisa:**

- Nessun invito registrato finora. …

### /utility-server inviti storico

**Chi ha invitato un membro e le ultime persone che ha portato.**

Chi ha invitato una persona, e chi ha portato lei.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-server inviti storico utente:@Luca`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | no | Il membro (se vuoto, tu) (membro) |  |

**Quando dice di no, o avvisa:**

- Non ho registrato con quale invito è entrato.

### /utility-server inviti codici

**I tuoi codici d'invito, a pagine da 10.**

I tuoi inviti attivi.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility-server inviti codici`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pagina` | no | Pagina dell'elenco (numero intero) | da 1 a 100 |

**Quando dice di no, o avvisa:**

- Per vedere gli inviti al bot serve il permesso «Gestire il server».
- … non ha codici d'invito attivi.

### /utility-server inviti link

**Il tuo link d'invito personale, che passa dal sito del bot.**

Il tuo link personale, che resta uguale per sempre. Chi entra da lì conta come tuo.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility-server inviti link`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Il sito del bot non è attivo: il link personale non può funzionare. Avvisa il proprietario del bot.

## Compleanni

### /utility-server compleanno imposta

**Registra il tuo compleanno (solo giorno e mese).**

Registra il tuo: solo giorno e mese, **mai l'anno**.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-server compleanno imposta giorno:15 mese:6`
- **Modulo da accendere:** Compleanni (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `giorno` | sì | Il giorno (numero intero) | da 1 a 31 |
| `mese` | sì | Il mese (1-12) (numero intero) | da 1 a 12 |

**Quando dice di no, o avvisa:**

- Il … … non esiste.

### /utility-server compleanno mostra

**Mostra il tuo compleanno o quello di un membro.**

Il tuo o quello di un altro.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility-server compleanno mostra`
- **Modulo da accendere:** Compleanni (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | no | Di chi (vuoto = il tuo) (membro) |  |

**Quando dice di no, o avvisa:**

- … compie gli anni il … ….
- … non ha registrato il compleanno.

### /utility-server compleanno prossimi

**I prossimi compleanni del server.**

Chi festeggia nei prossimi giorni.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility-server compleanno prossimi`
- **Modulo da accendere:** Compleanni (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pagina` | no | Quale pagina (15 compleanni per pagina) (numero intero) | da 1 a 100 |

**Quando dice di no, o avvisa:**

- Nessuno ha registrato il compleanno in questo server.

### /utility-server compleanno rimuovi

**Cancella il tuo compleanno.**

Cancella il tuo.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility-server compleanno rimuovi`
- **Modulo da accendere:** Compleanni (`/admin-bot setup attiva`)

## Comandi personalizzati (tag)

Risposte e piccoli comandi creati dal server.

### /utility-server tag usa

**Usa un comando personalizzato di questo server.**

Ne usa uno.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-server tag usa nome:regole`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il comando da usare (testo) | da 1 a 32 caratteri |
| `argomenti` | no | Testo da passare al comando (facoltativo) (testo) | da 0 a 200 caratteri |
| `bersaglio` | no | Il membro a cui è rivolto, se il tag lo chiede (membro) |  |

**Quando dice di no, o avvisa:**

- Questo server non ha un comando con quel nome.
- Aspetta ancora … secondi prima di riusarlo.
- Non riesco a mandare la risposta (messaggi privati chiusi o permessi mancanti).

### /utility-server tag crea

**Crea un tag tuo (serve il ruolo scelto dal server).**

Ne crei uno tuo, se hai il ruolo scelto dal server.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-server tag crea nome:orari testo:Siamo attivi dalle 21!`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il nome (lettere minuscole, cifre, - e _) (testo) | da 1 a 32 caratteri |
| `testo` | sì | Cosa risponde il tag (testo) | da 1 a 2000 caratteri |

### /utility-server tag modifica

**Cambia il testo di un tag che hai creato tu.**

Cambia il testo di un tag tuo.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-server tag modifica nome:orari testo:Siamo attivi dalle 20!`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il tuo tag (testo) | da 1 a 32 caratteri |
| `testo` | sì | Il nuovo testo (testo) | da 1 a 2000 caratteri |

### /utility-server tag elimina

**Elimina un tag che hai creato tu.**

Lo cancella.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-server tag elimina nome:orari`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il tuo tag (testo) | da 1 a 32 caratteri |

### /utility-server tag prendi

**Prendi un tag il cui autore ha lasciato il server.**

Se l'autore ha lasciato il server, il tag diventa tuo.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/utility-server tag prendi nome:orari`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | sì | Il tag (testo) | da 1 a 32 caratteri |

### /utility-server tag prova

**Prova uno script di tag: non salva niente e non scrive i dati veri.**

Apre una finestra per provare uno script: non salva e non tocca niente di vero.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Si scrive:** `/utility-server tag prova`
- **Modulo da accendere:** Comandi personalizzati (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Solo lo staff e chi può creare tag può provare uno script.

## Bacheca

### /utility-server stelle caso

**Un messaggio a caso dalla bacheca.**

Un messaggio a caso tra i migliori.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility-server stelle caso`
- **Modulo da accendere:** Starboard (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Nessun messaggio è ancora arrivato in bacheca.

### /utility-server stelle classifica

**Chi ha ricevuto più stelle in bacheca.**

Chi ha ricevuto più stelle.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/utility-server stelle classifica`
- **Modulo da accendere:** Starboard (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pagina` | no | Pagina della classifica (10 membri per pagina) (numero intero) | da 1 a 100 |

**Quando dice di no, o avvisa:**

- Nessun messaggio è ancora arrivato in bacheca.
