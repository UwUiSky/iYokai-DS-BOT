<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-fun.md)

# /fun

Passatempi veloci, senza monete in palio: dadi, barzellette, citazioni, il telefono tra server.

20 comandi · Categoria: [Giochi e divertimento](Comandi-Giochi.md) · Guida: [Giochi](Giochi.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Caso e fortuna](#caso-e-fortuna)**

- [`/fun dice`](#fun-dice): Tira un dado.
- [`/fun coinflip`](#fun-coinflip): Lancia una moneta: testa o croce.
- [`/fun numero`](#fun-numero): Un numero a caso in un intervallo.
- [`/fun scegli`](#fun-scegli): Scelgo a caso tra le opzioni che scrivi.
- [`/fun 8ball`](#fun-8ball): Fai una domanda alla palla magica 8.
- [`/fun casuale`](#fun-casuale): Preferiresti, argomento, consiglio, oggetto magico, classe.

**[Tra amici](#tra-amici)**

- [`/fun ship`](#fun-ship): Calcola la compatibilità tra due utenti.
- [`/fun rate`](#fun-rate): Valuta qualcosa da 0 a 10.
- [`/fun misura`](#fun-misura): Misura da 0 a 100% quanto c'è di una cosa a tua scelta.
- [`/fun scherzo`](#fun-scherzo): Uno scherzo innocuo verso un utente.

**[Da leggere e scrivere](#da-leggere-e-scrivere)**

- [`/fun joke`](#fun-joke): Racconta una barzelletta a caso.
- [`/fun fact`](#fun-fact): Mostra una curiosità a caso.
- [`/fun testo`](#fun-testo): Scrivi un testo in uno stile speciale.

**[Citazioni del server](#citazioni-del-server)**

- [`/fun citazioni aggiungi`](#fun-citazioni-aggiungi): Salva una citazione del server.
- [`/fun citazioni caso`](#fun-citazioni-caso): Mostra una citazione a caso: del server o tra quelle famose.
- [`/fun citazioni cerca`](#fun-citazioni-cerca): Cerca una parola tra le citazioni del server.
- [`/fun citazioni elimina`](#fun-citazioni-elimina): Elimina una citazione che hai salvato tu.

**[Il telefono tra server](#il-telefono-tra-server)**

- [`/fun telefono chiama`](#fun-telefono-chiama): Chiama un altro server a caso (spento di base).
- [`/fun telefono riaggancia`](#fun-telefono-riaggancia): Chiudi la chiamata in corso.
- [`/fun telefono segnala`](#fun-telefono-segnala): Segnala la chiamata, blocca l'altro server e riaggancia.

## Caso e fortuna

### /fun dice

**Tira un dado.**

Tira un dado con le facce che vuoi, o una formula da gioco di ruolo.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/fun dice sides:20`
- **Esempio:** `/fun dice formula:3d6+2`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `sides` | no | Numero di facce del dado (default 6, minimo 2, massimo 1000) (numero intero) |  |
| `formula` | no | Formula da gioco di ruolo, per esempio 3d6+2 (al posto delle facce) (testo) | da 2 a 20 caratteri |

**Quando dice di no, o avvisa:**

- Il dado deve avere tra 2 e 1000 facce.

### /fun coinflip

**Lancia una moneta: testa o croce.**

Testa o croce, fino a 10 monete insieme.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/fun coinflip quante:3`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `quante` | no | Quante monete lanciare, da 1 a 10 (facoltativo) (numero intero) | da 1 a 10 |

### /fun numero

**Un numero a caso in un intervallo.**

Un numero a caso tra due estremi.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/fun numero minimo:1 massimo:50`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `minimo` | no | Estremo più basso (numero intero) | da -1000000 a 1000000 |
| `massimo` | no | Estremo più alto (numero intero) | da -1000000 a 1000000 |

### /fun scegli

**Scelgo a caso tra le opzioni che scrivi.**

Indeciso? Scrivi le opzioni separate da virgola e sceglie il bot.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/fun scegli opzioni:pizza, sushi, hamburger`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `opzioni` | sì | Opzioni separate da virgola (da 2 a 20) (testo) | da 3 a 500 caratteri |

### /fun 8ball

**Fai una domanda alla palla magica 8.**

Una domanda alla palla magica. La risposta è a caso: non prenderla sul serio.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/fun 8ball domanda:Vincerò stasera?`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `domanda` | sì | La tua domanda (massimo 300 caratteri) (testo) | da 1 a 300 caratteri |

### /fun casuale

**Preferiresti, argomento, consiglio, oggetto magico, classe.**

Pesca una cosa a tua scelta: «preferiresti…», un argomento per rompere il ghiaccio, un consiglio, un oggetto magico, un membro, la classe di un gioco.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/fun casuale tipo:Argomento di conversazione`
- **Esempio:** `/fun casuale tipo:Membro a caso ruolo:@Partecipante`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Cosa vuoi (testo) | scegli tra: Preferiresti…?, Argomento di conversazione, Consiglio, Oggetto magico, Membro a caso, Classe di un gioco |
| `ruolo` | no | Solo per «Membro a caso»: pesca tra chi ha questo ruolo (ruolo) |  |
| `gioco` | no | Solo per «Classe di un gioco»: quale gioco (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Scegli un gioco dall'elenco nel campo `gioco`.
- Non trovo nessun membro da estrarre.

## Tra amici

### /fun ship

**Calcola la compatibilità tra due utenti.**

La «compatibilità» tra due persone, in amore o in amicizia. Solo per ridere.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/fun ship user1:@Luca user2:@Sara tema:Amicizia`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `user1` | sì | Il primo utente (membro) |  |
| `user2` | sì | Il secondo utente (membro) |  |
| `tema` | no | Amore (di base) o amicizia (testo) | scegli tra: Amore, Amicizia |

### /fun rate

**Valuta qualcosa da 0 a 10.**

Il bot dà un voto da 0 a 10 a quello che scrivi.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/fun rate thing:la mia playlist`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `thing` | sì | Cosa vuoi far valutare (testo) | da 1 a 100 caratteri |

### /fun misura

**Misura da 0 a 100% quanto c'è di una cosa a tua scelta.**

Una percentuale per qualunque cosa: coraggio, fame, sonno.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/fun misura tema:voglia di lunedì membro:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tema` | sì | Cosa misurare, per esempio: coraggio, fame, voglia di lunedì (testo) | da 1 a 60 caratteri |
| `membro` | no | Chi misurare (di default tu) (membro) |  |

**Quando dice di no, o avvisa:**

- Su questo tema non misuro: scegline un altro (niente caratteristiche personali come origine, religione, salute o orientamento).

### /fun scherzo

**Uno scherzo innocuo verso un utente.**

Uno scherzo innocuo: lancia un oggetto, una presa in giro, un brindisi, una finta barra di caricamento.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/fun scherzo tipo:Brindisi utente:@Luca`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tipo` | sì | Che scherzo (testo) | scegli tra: Lancia un oggetto, Presa in giro, Cercalo su Google, Tutto in spoiler, Barra di caricamento, Brindisi |
| `utente` | sì | Chi riceve lo scherzo (membro) |  |
| `testo` | no | Per Google e Tutto in spoiler: il testo (massimo 100 caratteri) (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Questo utente non vuole ricevere azioni.
- Scrivi il testo nel campo `testo`.

## Da leggere e scrivere

### /fun joke

**Racconta una barzelletta a caso.**

Una barzelletta, anche a tema.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/fun joke tema:Informatica`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tema` | no | Un tema (facoltativo) (testo) | scegli tra: Papà, Videogiochi, Informatica, Chuck |

### /fun fact

**Mostra una curiosità a caso.**

Una curiosità; volendo solo su gatti o cani.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/fun fact animale:Gatti`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `animale` | no | Curiosità su gatti o cani (facoltativo) (testo) | scegli tra: Gatti, Cani |

### /fun testo

**Scrivi un testo in uno stile speciale.**

Riscrive una frase in corsivo, gotico, emoji, spaziato e altri stili, da copiare dove vuoi.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/fun testo stile:Gotico testo:Benvenuti nella tana`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `stile` | sì | Come trasformare il testo (testo) | scegli tra: Largo, Corsivo, Corsivo grassetto, Gotico, Gotico grassetto, Doppio, Maiuscoletto, Emoji, Applauso, Separato, Owo |
| `testo` | sì | Il testo (massimo 500 caratteri) (testo) | da 1 a 500 caratteri |
| `separatore` | no | Solo per lo stile Separato: carattere o emoji tra le parole (testo) | da 1 a 10 caratteri |

## Citazioni del server

Le frasi memorabili, salvate una per una. Si salvano anche col tasto destro su un messaggio, «Salva citazione».

### /fun citazioni aggiungi

**Salva una citazione del server.**

Salva una frase e chi l'ha detta.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/fun citazioni aggiungi testo:Non ero io, era il gatto autore:@Luca`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | Cosa è stato detto (testo) | da 1 a 1000 caratteri |
| `autore` | no | Chi l'ha detto (membro) |  |

**Quando dice di no, o avvisa:**

- Il messaggio non ha testo da salvare.
- Questo server ha già … citazioni: eliminarne qualcuna prima.

### /fun citazioni caso

**Mostra una citazione a caso: del server o tra quelle famose.**

Ne mostra una a caso, del server o famosa, anche come immagine.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/fun citazioni caso immagine:True`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `fonte` | no | Di quale raccolta (di base quella del server) (testo) | scegli tra: del server, famose |
| `immagine` | no | Sì = la frase come immagine (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nessuna citazione trovata.

### /fun citazioni cerca

**Cerca una parola tra le citazioni del server.**

Cerca una parola.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/fun citazioni cerca testo:gatto`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `testo` | sì | La parola o la frase da cercare (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Nessuna citazione trovata.

### /fun citazioni elimina

**Elimina una citazione che hai salvato tu.**

Toglie una citazione salvata **da te**, con il numero.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/fun citazioni elimina numero:7`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | sì | Il numero della citazione (lo vedi tra parentesi) (numero intero) | da 1 a 9000000000000000 |

## Il telefono tra server

Mette in contatto due server a caso, per chiacchierare a messaggi. È **spento** finché lo staff non lo accende.

### /fun telefono chiama

**Chiama un altro server a caso (spento di base).**

Chiama. Dall'altra parte devono accettare, altrimenti finisce da sola.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/fun telefono chiama`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `effetto` | no | Come cambiare i tuoi messaggi mentre parli (testo) | scegli tra: nessuno, capovolto, mescolato, owo, emoji |

**Quando dice di no, o avvisa:**

- Il telefono è spento in questo server. Un admin lo accende con `/admin-giochi telefono consenso`.
- Manca il canale del telefono. Un admin lo sceglie con `/admin-giochi telefono canale`.
- Non puoi usare il telefono.
- Il telefono di questo server è già in chiamata o sta squillando.
- Non c'è nessun server libero da chiamare adesso. Riprova più tardi.

### /fun telefono riaggancia

**Chiudi la chiamata in corso.**

Chiude la chiamata.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Si scrive:** `/fun telefono riaggancia`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Chiamata annullata.
- Non c'è nessuna chiamata in corso.
- Serve il permesso «Gestisci server» (o «Gestisci messaggi» per riagganciare) o aver fatto partire la chiamata.

### /fun telefono segnala

**Segnala la chiamata, blocca l'altro server e riaggancia.**

Se dall'altra parte sono maleducati: segnala, blocca quel server e riaggancia.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nel server
- **Si scrive:** `/fun telefono segnala`
- **Modulo da accendere:** Fun (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Non c'è nessuna chiamata in corso.
- Serve il permesso «Gestisci server» (o «Gestisci messaggi» per riagganciare) o aver fatto partire la chiamata.
