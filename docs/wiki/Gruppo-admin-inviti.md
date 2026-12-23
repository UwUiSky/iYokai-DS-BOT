<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-invites.md)

# /admin-inviti

Sapere chi porta persone nel server, e gestire i link d'invito.

11 comandi · Categoria: [Messaggi, benvenuti, inviti e automazioni](Comandi-Messaggi.md) · Guida: [Messaggi e automazioni](Messaggi-e-automazioni.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Impostare](#impostare)**

- [`/admin-inviti impostazioni`](#admin-inviti-impostazioni): Registro degli inviti, link personale e ingressi non contati.
- [`/admin-inviti escludi`](#admin-inviti-escludi): Nascondi membri o ruoli dalla classifica degli inviti.
- [`/admin-inviti bonus`](#admin-inviti-bonus): Aggiungi o togli inviti a un membro (punti dello staff).

**[Gestire i link](#gestire-i-link)**

- [`/admin-inviti crea`](#admin-inviti-crea): Crea un invito senza scadenza, con nome e ruolo.
- [`/admin-inviti etichetta`](#admin-inviti-etichetta): Dai un nome a un codice, con un ruolo per chi entra.
- [`/admin-inviti codici`](#admin-inviti-codici): I codici d'invito creati da un membro, a pagine da 10.
- [`/admin-inviti cancella`](#admin-inviti-cancella): Cancella inviti: uno, quelli poco usati o quelli di un canale.

**[Controllare](#controllare)**

- [`/admin-inviti statistiche`](#admin-inviti-statistiche): Quanti membri portati dagli inviti restano e sono attivi.
- [`/admin-inviti esporta`](#admin-inviti-esporta): Esporta ingressi, classifica o codici in un file.
- [`/admin-inviti riallinea`](#admin-inviti-riallinea): Rileggi gli inviti da Discord e confrontali con gli ingressi salvati.
- [`/admin-inviti azzera`](#admin-inviti-azzera): Cancella lo storico degli inviti e i bonus del server.

## Impostare

### /admin-inviti impostazioni

**Registro degli inviti, link personale e ingressi non contati.**

Dove scrivere chi entra e con quale link, chi può avere il link personale, quanti giorni deve avere un account per contare, se chi esce e rientra conta.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-inviti impostazioni canale:#log-inviti eta_minima_giorni:7 rientri_finti:True`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Dove scrivere chi entra e con quale link (canale) | tipo: testo, annunci |
| `ruolo` | no | Solo chi ha questo ruolo può avere il link personale (ruolo) |  |
| `togli` | no | Togli il canale del registro o il ruolo (il modulo si accende con /admin-bot setup attiva) (testo) | scegli tra: canale del registro, ruolo richiesto |
| `chi` | no | Chi ha il link personale (testo) | scegli tra: tutti, chi può creare inviti, solo un ruolo, nessuno |
| `eta_minima_giorni` | no | Gli account più giovani di tanti giorni non contano (0 = spento) (numero intero) | da 0 a 365 |
| `rientri_finti` | no | Chi esce e rientra conta come ingresso non valido? (non cambia se vuoto) (sì o no) |  |

### /admin-inviti escludi

**Nascondi membri o ruoli dalla classifica degli inviti.**

Nasconde persone o ruoli dalla classifica, per esempio lo staff.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-inviti escludi azione:aggiungi ruolo:@Staff`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: aggiungi, togli, elenco |
| `utente` | no | Il membro (membro) |  |
| `ruolo` | no | Il ruolo (chi lo ha non compare) (ruolo) |  |

**Quando dice di no, o avvisa:**

- Scegli un membro o un ruolo.
- Puoi escludere al massimo … tra membri e ruoli.

### /admin-inviti bonus

**Aggiungi o togli inviti a un membro (punti dello staff).**

Aggiunge o toglie punti a mano.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-inviti bonus membro:@Luca quanti:5`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | A chi cambiare i punti (membro) |  |
| `quanti` | sì | Quanti punti aggiungere (negativo per togliere) (numero intero) | da -10000 a 10000 |

**Quando dice di no, o avvisa:**

- Scegli un membro vero e un numero diverso da zero.

## Gestire i link

### /admin-inviti crea

**Crea un invito senza scadenza, con nome e ruolo.**

Un invito che non scade, con un nome e un ruolo per chi entra da lì: così sai che un ospite viene da un certo posto.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-inviti crea canale:#benvenuto etichetta:instagram ruolo:@DaInstagram`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Il canale dell'invito (canale) | tipo: testo, annunci, vocale, palco, forum, thread |
| `usi` | no | Quante volte si può usare (0 = sempre, al massimo 100) (numero intero) | da 0 a 100 |
| `etichetta` | no | Il nome del codice (testo) | da 1 a 50 caratteri |
| `ruolo` | no | Ruolo dato a chi entra con questo codice (ruolo) |  |

**Quando dice di no, o avvisa:**

- In quel canale tu non puoi creare inviti.
- In quel canale il bot non può creare inviti.
- Il server ha già … inviti, il massimo di Discord. Cancellane qualcuno con `/admin-inviti cancella`.
- Discord non ha creato l'invito. Riprova.
- Il server ha già troppi codici con un nome: toglierne qualcuno prima.

### /admin-inviti etichetta

**Dai un nome a un codice, con un ruolo per chi entra.**

Dà un nome a un invito che c'è già.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-inviti etichetta codice:abc123 testo:tiktok`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | sì | Il codice dell'invito (testo) | da 2 a 64 caratteri |
| `testo` | sì | Il nome del codice (testo) | da 1 a 50 caratteri |
| `ruolo` | no | Ruolo dato a chi entra con questo codice (ruolo) |  |

### /admin-inviti codici

**I codici d'invito creati da un membro, a pagine da 10.**

Gli inviti di una persona.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-inviti codici membro:@Luca`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Di chi vedere i codici (membro) |  |
| `pagina` | no | Pagina dell'elenco (numero intero) | da 1 a 100 |

**Quando dice di no, o avvisa:**

- Per vedere gli inviti al bot serve il permesso «Gestire il server».
- … non ha codici d'invito attivi.

### /admin-inviti cancella

**Cancella inviti: uno, quelli poco usati o quelli di un canale.**

Uno, quelli usati poco, o tutti quelli di un canale. Prima dice quanti sono.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-inviti cancella usi_sotto:1`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | no | Il codice da cancellare (testo) | da 2 a 64 caratteri |
| `usi_sotto` | no | Cancella gli inviti usati meno di tante volte (numero intero) | da 1 a 100000 |
| `canale` | no | Cancella tutti gli inviti di questo canale (canale) | tipo: palco, vocale, testo, annunci, categoria, forum, thread |

**Quando dice di no, o avvisa:**

- Scegli una sola cosa: un codice, gli usi sotto un numero oppure un canale.
- Per vedere gli inviti al bot serve il permesso «Gestire il server».
- Nessun invito da cancellare (i link personali dei membri non si cancellano a mano).

## Controllare

### /admin-inviti statistiche

**Quanti membri portati dagli inviti restano e sono attivi.**

Quanti di quelli arrivati restano e scrivono davvero.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-inviti statistiche`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

### /admin-inviti esporta

**Esporta ingressi, classifica o codici in un file.**

Un file con ingressi, classifica o codici.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-inviti esporta cosa:classifica formato:csv`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `cosa` | sì | Cosa esportare (testo) | scegli tra: ingressi, classifica, codici |
| `formato` | no | Il tipo di file (testo) | scegli tra: csv, json |

**Quando dice di no, o avvisa:**

- Non c'è niente da esportare.
- Per vedere gli inviti al bot serve il permesso «Gestire il server».

### /admin-inviti riallinea

**Rileggi gli inviti da Discord e confrontali con gli ingressi salvati.**

Rilegge gli inviti da Discord: da usare se il bot è stato spento e i numeri non tornano.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-inviti riallinea`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Per vedere gli inviti al bot serve il permesso «Gestire il server».

### /admin-inviti azzera

**Cancella lo storico degli inviti e i bonus del server.**

Cancella tutto lo storico e i bonus, con conferma. Non si torna indietro.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-inviti azzera`
- **Modulo da accendere:** Inviti (`/admin-bot setup attiva`)
