<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-voice.md)

# /admin-vocali

Prepara i vocali che nascono e muoiono da soli: niente più venti canali vuoti.

7 comandi · Categoria: [Canali vocali temporanei](Comandi-Vocali.md) · Guida: [Vocali temporanei](Vocali-temporanei.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Preparare](#preparare)**

- [`/admin-vocali crea`](#admin-vocali-crea): Crea la categoria e il canale generatore e configura tutto in un colpo.
- [`/admin-vocali setup`](#admin-vocali-setup): Configura il canale generatore e la categoria dei vocali temporanei.
- [`/admin-vocali generatore`](#admin-vocali-generatore): Altri canali generatori con regole proprie.
- [`/admin-vocali panel`](#admin-vocali-panel): Pubblica il pannello per la creazione manuale di un vocale.

**[Regole](#regole)**

- [`/admin-vocali opzioni`](#admin-vocali-opzioni): Nome dei nuovi canali, blocco, registro, copia, pannello.
- [`/admin-vocali cap`](#admin-vocali-cap): Imposta il numero massimo di vocali temporanei per categoria.
- [`/admin-vocali piattaforme`](#admin-vocali-piattaforme): Configura i ruoli informativi PC/Console/Mobile per i vocali temporanei.

## Preparare

### /admin-vocali crea

**Crea la categoria e il canale generatore e configura tutto in un colpo.**

Fa tutto: crea la categoria e il canale generatore e li collega. Al bot serve «Gestire i canali».

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-vocali crea nome_categoria:Stanze nome_generatore:➕ Crea la tua stanza`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome_categoria` | no | Nome della categoria nuova (testo) | da 1 a 100 caratteri |
| `nome_generatore` | no | Nome del canale generatore nuovo (testo) | da 1 a 100 caratteri |

**Quando dice di no, o avvisa:**

- Al bot serve il permesso «Gestisci canali» per creare la categoria e il canale.
- Non sono riuscito a farlo: controlla i miei permessi sul canale e riprova.

### /admin-vocali setup

**Configura il canale generatore e la categoria dei vocali temporanei.**

Come sopra, ma con un canale e una categoria che hai già.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-vocali setup generator:#Crea stanza category:Stanze`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `generator` | sì | Il canale vocale che, se raggiunto, crea un vocale temporaneo (canale) | tipo: vocale |
| `category` | sì | La categoria dove verranno creati i vocali temporanei (canale) | tipo: categoria |

### /admin-vocali generatore

**Altri canali generatori con regole proprie.**

Altri generatori con regole proprie: uno per i giochi con 5 posti, uno per lo studio…

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-vocali generatore azione:Aggiungi canale:#Crea squadra categoria:Giochi nome:Squadra {numero} limite:5`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: Aggiungi, Togli, Elenco |
| `canale` | no | Il generatore (canale) | tipo: vocale |
| `categoria` | no | Dove nascono i canali (canale) | tipo: categoria |
| `nome` | no | Modello del nome ({utente}, {numero}) (testo) | da 1 a 90 caratteri |
| `limite` | no | Limite di utenti (0 = nessuno) (numero intero) | da 0 a 99 |

**Quando dice di no, o avvisa:**

- Nessun generatore in più: c'è solo quello di `/admin-vocali setup`.
- Scegli il canale generatore.
- Generatore tolto.
- Quel canale non era un generatore in più.
- Configura prima generatore e categoria con `/admin-vocali setup`.
- Scegli la categoria dei nuovi canali.
- Quello è già il generatore principale: cambialo con `/admin-vocali setup`.
- Hai già … generatori in più: toglierne uno prima.

### /admin-vocali panel

**Pubblica il pannello per la creazione manuale di un vocale.**

Pubblica un bottone per crearsi un vocale senza entrare nel generatore.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-vocali panel`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

## Regole

### /admin-vocali opzioni

**Nome dei nuovi canali, blocco, registro, copia, pannello.**

Nome dei nuovi canali, se nascono chiusi, dove registrare le azioni, se copiare i permessi del generatore, se tenere una stanza vuota sempre pronta. Si può anche togliere a un ruolo una singola azione, per esempio rinominare.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-vocali opzioni nome:Stanza di {utente} scorta:True`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | no | Modello del nome: {utente} e {numero} (es. Stanza {numero}). Vuoto: com'è ora (testo) | da 1 a 90 caratteri |
| `chiusi` | no | I nuovi canali nascono bloccati: li apre il proprietario con /vocali unlock (sì o no) |  |
| `registro` | no | Canale dove scrivere le azioni sui vocali (creazione, blocco, espulsioni…) (canale) | tipo: testo, annunci |
| `predefiniti` | no | Torna ai valori di partenza (sì o no) |  |
| `copia_generatore` | no | Copia permessi, limite e qualità del generatore (sì o no) |  |
| `pannello_titolo` | no | Titolo del pannello (testo) | da 1 a 256 caratteri |
| `pannello_testo` | no | Testo del pannello (testo) | da 1 a 1000 caratteri |
| `pannello_colore` | no | Colore esadecimale (5865F2) (testo) | da 3 a 7 caratteri |
| `azione` | no | Un'azione del proprietario da togliere o rendere a un ruolo (con «ruolo») (testo) | da 1 a 20 caratteri |
| `ruolo` | no | Il ruolo a cui togliere o rendere l'azione (ruolo) |  |
| `consenti` | no | Sì = il ruolo può di nuovo fare l'azione; No = non può (di base) (sì o no) |  |
| `scorta` | no | Sì = tiene sempre una stanza vuota pronta nella categoria (entro il tetto) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Configura prima generatore e categoria con `/admin-vocali setup`.
- Il ruolo … … l'azione «…» sul proprio canale vocale.
- Per cambiare un'azione scegli sia l'azione sia il ruolo.
- Il colore va scritto in esadecimale, per esempio 5865F2.

### /admin-vocali cap

**Imposta il numero massimo di vocali temporanei per categoria.**

Quante stanze possono esistere insieme nella categoria. Discord ne permette 50.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-vocali cap cap:20`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `cap` | no | Canali massimi nella categoria (max 50, limite di Discord). Vuoto: nessun limite. (numero intero) | da 1 a 50 |

**Quando dice di no, o avvisa:**

- Configura prima generatore e categoria con `/admin-vocali setup`.

### /admin-vocali piattaforme

**Configura i ruoli informativi PC/Console/Mobile per i vocali temporanei.**

Ruoli PC, Console e Mobile mostrati nella stanza, per sapere con chi giochi. Sono solo un'informazione, non chiudono niente.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-vocali piattaforme pc:@PC console:@Console mobile:@Mobile`
- **Modulo da accendere:** Vocali temporanei (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `pc` | no | Ruolo per chi gioca da PC (facoltativo) (ruolo) |  |
| `console` | no | Ruolo per chi gioca da Console (facoltativo) (ruolo) |  |
| `mobile` | no | Ruolo per chi gioca da Mobile (facoltativo) (ruolo) |  |

**Quando dice di no, o avvisa:**

- Configura prima generatore e categoria con `/admin-vocali setup`.
