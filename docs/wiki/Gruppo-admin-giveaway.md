<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-giveaway.md)

# /admin-giveaway

Estrazioni a premi. I membri partecipano con un bottone e alla fine il bot sceglie i vincitori.

10 comandi · Categoria: [Messaggi, benvenuti, inviti e automazioni](Comandi-Messaggi.md) · Guida: [Messaggi e automazioni](Messaggi-e-automazioni.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Creare](#creare)**

- [`/admin-giveaway guidato`](#admin-giveaway-guidato): Crea un giveaway passo per passo: premio, durata, canale e requisiti.
- [`/admin-giveaway avvia`](#admin-giveaway-avvia): Avvia un giveaway.
- [`/admin-giveaway modello`](#admin-giveaway-modello): Modelli di giveaway: salva, elenca, elimina, avvia.

**[Mentre è in corso](#mentre-è-in-corso)**

- [`/admin-giveaway elenco`](#admin-giveaway-elenco): I giveaway in corso nel server.
- [`/admin-giveaway partecipanti`](#admin-giveaway-partecipanti): Chi partecipa a un giveaway, a pagine da 20.
- [`/admin-giveaway modifica`](#admin-giveaway-modifica): Cambia durata, vincitori, premio o immagine di un giveaway.
- [`/admin-giveaway programmati`](#admin-giveaway-programmati): Giveaway programmati: elenca (anche quelli in errore) o annulla.

**[Finire](#finire)**

- [`/admin-giveaway chiudi`](#admin-giveaway-chiudi): Chiude un giveaway prima del tempo ed estrae i vincitori.
- [`/admin-giveaway annulla`](#admin-giveaway-annulla): Annulla un giveaway in corso, senza vincitori.

**[Aspetto](#aspetto)**

- [`/admin-giveaway opzioni`](#admin-giveaway-opzioni): Aspetto, messaggi, log e ruoli esclusi dei giveaway.

## Creare

### /admin-giveaway guidato

**Crea un giveaway passo per passo: premio, durata, canale e requisiti.**

Il modo più facile: un passo alla volta, premio, durata, canale e requisiti.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-giveaway guidato`

**Quando dice di no, o avvisa:**

- Questa procedura funziona solo in un server.
- Non hai più il permesso per questa procedura. Non è stato salvato niente.

### /admin-giveaway avvia

**Avvia un giveaway.**

Tutto in un comando. Requisiti possibili: livello, ruolo, messaggi scritti. Alcuni ruoli possono saltarli o avere più probabilità.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giveaway avvia prize:Nitro duration_minutes:1440 winners:2`
- **Esempio:** `/admin-giveaway avvia prize:Skin duration_minutes:4320 min_level:5 ruolo_extra:@Booster ingressi_extra:2`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `prize` | sì | Cosa si vince (testo) | da 1 a 200 caratteri |
| `duration_minutes` | sì | Durata in minuti (numero intero) | da 1 a 43200 |
| `winners` | no | Numero di vincitori (default 1) (numero intero) | da 1 a 50 |
| `min_level` | no | Livello minimo richiesto (facoltativo) (numero intero) | da 0 a 1000 |
| `required_role` | no | Ruolo richiesto per partecipare (facoltativo) (ruolo) |  |
| `min_messaggi` | no | Messaggi da scrivere dopo la partenza (facoltativo) (numero intero) | da 0 a 100000 |
| `ruolo_bypass` | no | Chi ha questo ruolo salta i requisiti (ruolo) |  |
| `ruolo_extra` | no | Ruolo con più ingressi (ruolo) |  |
| `ingressi_extra` | no | Ingressi in più per il ruolo extra (numero intero) | da 0 a 20 |
| `inizia_tra` | no | Parte tra tanti minuti (facoltativo) (numero intero) | da 1 a 43200 |
| `ruolo_escluso` | no | Chi ha questo ruolo non può partecipare (ruolo) |  |
| `ruolo_premio` | no | Ruolo dato ai vincitori (ruolo) |  |
| `immagine` | no | Immagine dell'annuncio (facoltativa) (file) |  |

**Quando dice di no, o avvisa:**

- Gli ingressi extra servono a un ruolo: indica anche quale.
- Giveaway programmato: parte <t:…:R> in questo canale e dura … minuti.
- Non sono riuscito a scrivere l'annuncio nel canale: il giveaway è stato annullato.
- Giveaway avviato nel canale.
- Non posso far partire qui il giveaway: ….

### /admin-giveaway modello

**Modelli di giveaway: salva, elenca, elimina, avvia.**

Salva un giveaway tipo e lo rilancia quando vuoi.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giveaway modello azione:Salva (o aggiorna) nome:nitro premio:Nitro durata_minuti:1440 vincitori:1`
- **Esempio:** `/admin-giveaway modello azione:Avvia un giveaway dal modello nome:nitro`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: Salva (o aggiorna), Elenca, Elimina, Avvia un giveaway dal modello |
| `nome` | no | Nome del modello (testo) | da 1 a 32 caratteri |
| `premio` | no | Cosa si vince (testo) | da 1 a 200 caratteri |
| `vincitori` | no | Numero di vincitori (numero intero) | da 1 a 50 |
| `durata_minuti` | no | Durata in minuti (numero intero) | da 1 a 43200 |
| `min_livello` | no | Livello minimo (numero intero) | da 0 a 1000 |
| `ruolo_richiesto` | no | Ruolo richiesto (ruolo) |  |
| `min_messaggi` | no | Messaggi richiesti dopo la partenza (numero intero) | da 0 a 100000 |
| `ruolo_bypass` | no | Ruolo che salta i requisiti (ruolo) |  |
| `ruolo_extra` | no | Ruolo con più ingressi (ruolo) |  |
| `ingressi_extra` | no | Ingressi in più per il ruolo extra (numero intero) | da 0 a 20 |
| `inizia_tra` | no | Parte tra tanti minuti (solo avvia) (numero intero) | da 1 a 43200 |
| `ruolo_escluso` | no | Chi ha questo ruolo non può partecipare (ruolo) |  |
| `ruolo_premio` | no | Ruolo dato ai vincitori (ruolo) |  |
| `immagine` | no | Immagine dell'annuncio (facoltativa) (file) |  |

**Quando dice di no, o avvisa:**

- Indica il nome del modello.
- Modello eliminato.
- Questo modello non esiste.
- Nessun modello salvato.
- Per salvare servono almeno il premio e la durata.
- Gli ingressi extra servono a un ruolo: indica anche quale.
- Ci sono già 25 modelli: eliminane uno prima.
- Giveaway programmato: parte <t:…:R> in questo canale e dura … minuti.
- Non sono riuscito a scrivere l'annuncio nel canale: il giveaway è stato annullato.
- Giveaway avviato nel canale.
- Non posso far partire qui il giveaway: ….

## Mentre è in corso

### /admin-giveaway elenco

**I giveaway in corso nel server.**

Quelli aperti, con il numero.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-giveaway elenco`

### /admin-giveaway partecipanti

**Chi partecipa a un giveaway, a pagine da 20.**

Chi si è iscritto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giveaway partecipanti id:12`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `id` | sì | Il numero del giveaway (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Non trovo questo giveaway.

### /admin-giveaway modifica

**Cambia durata, vincitori, premio o immagine di un giveaway.**

Cambia durata, vincitori, premio o immagine.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giveaway modifica id:12 vincitori:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `id` | sì | Il giveaway da cambiare (numero intero) | da 1 a 2147483647 |
| `durata` | no | Minuti da adesso alla fine (se non è partito: la durata) (numero intero) | da 1 a 43200 |
| `vincitori` | no | Nuovo numero di vincitori (numero intero) | da 1 a 50 |
| `premio` | no | Nuovo premio (testo) | da 1 a 200 caratteri |
| `immagine` | no | Nuova immagine (file) |  |

**Quando dice di no, o avvisa:**

- Dimmi cosa cambiare: durata, vincitori, premio o immagine.
- Questo giveaway non c'è o è già finito.

### /admin-giveaway programmati

**Giveaway programmati: elenca (anche quelli in errore) o annulla.**

Quelli che devono ancora partire, anche per annullarne uno.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giveaway programmati azione:Elenca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: Elenca, Annulla |
| `numero` | no | Numero del giveaway (solo annulla) (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Giveaway … annullato.
- Nessun giveaway programmato con questo numero (o è già partito).
- Nessun giveaway programmato.
- Indica il numero del giveaway da annullare (lo vedi nell'elenco).

## Finire

### /admin-giveaway chiudi

**Chiude un giveaway prima del tempo ed estrae i vincitori.**

Lo chiude **adesso ed estrae** i vincitori.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giveaway chiudi id:12`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `id` | sì | Il giveaway da chiudere (numero intero) | da 1 a 2147483647 |

### /admin-giveaway annulla

**Annulla un giveaway in corso, senza vincitori.**

Lo ferma **senza** vincitori.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giveaway annulla id:12`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `id` | sì | Il giveaway da annullare (numero intero) | da 1 a 2147483647 |

**Quando dice di no, o avvisa:**

- Non c'è un giveaway in corso con quel numero.

## Aspetto

### /admin-giveaway opzioni

**Aspetto, messaggi, log e ruoli esclusi dei giveaway.**

Colore, scritta sul bottone, messaggio ai vincitori, ruoli esclusi, canale del registro.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-giveaway opzioni canale_log:#log`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale_log` | no | Dove scrivere la fine di ogni giveaway (canale) | tipo: testo, annunci |
| `senza_log` | no | Smetti di scrivere nel canale di log (sì o no) |  |

**Quando dice di no, o avvisa:**

- Nel canale … al bot servono «Vedere il canale», «Inviare messaggi» e «Incorporare link».
