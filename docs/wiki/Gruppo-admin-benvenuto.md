<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-welcome.md)

# /admin-benvenuto

Il primo e l'ultimo messaggio: chi entra, chi esce, chi potenzia il server.

9 comandi · Categoria: [Messaggi, benvenuti, inviti e automazioni](Comandi-Messaggi.md) · Guida: [Messaggi e automazioni](Messaggi-e-automazioni.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Benvenuto](#benvenuto)**

- [`/admin-benvenuto messaggio`](#admin-benvenuto-messaggio): Configura il messaggio di benvenuto.
- [`/admin-benvenuto immagine`](#admin-benvenuto-immagine): Aggiungi al benvenuto un'immagine con avatar, nome e numero del membro.
- [`/admin-benvenuto immagini`](#admin-benvenuto-immagini): Immagini proprie del benvenuto (al massimo 10): a ogni ingresso se ne sceglie una a caso.
- [`/admin-benvenuto embed`](#admin-benvenuto-embed): Usa un embed salvato per il benvenuto, il DM o l'addio.
- [`/admin-benvenuto extra`](#admin-benvenuto-extra): Benvenuto: DM, varianti, reazioni; messaggi di ban e addio.
- [`/admin-benvenuto anteprima`](#admin-benvenuto-anteprima): Mostra un'anteprima di come apparirebbe un messaggio.

**[Altri messaggi](#altri-messaggi)**

- [`/admin-benvenuto addio`](#admin-benvenuto-addio): Configura il messaggio di addio.
- [`/admin-benvenuto boost`](#admin-benvenuto-boost): Configura il messaggio di boost.
- [`/admin-benvenuto avviso-topic`](#admin-benvenuto-avviso-topic): Avvisa in un canale quando cambia l'argomento di un canale.

## Benvenuto

Nel testo puoi usare `{user}` (menzione), `{username}` (nome), `{server}` e `{membercount}` (quanti siete).

### /admin-benvenuto messaggio

**Configura il messaggio di benvenuto.**

Lo accende, sceglie canale e testo. `dm:True` manda anche un messaggio privato.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-benvenuto messaggio enabled:True channel:#benvenuto message:Ciao {user}! Siamo in {membercount}.`
- **Modulo da accendere:** Greetings (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva o disattiva il welcome message (sì o no) |  |
| `channel` | no | Canale dove pubblicarlo (canale) | tipo: testo, annunci, forum, thread |
| `message` | no | Testo del messaggio ({user}, {username}, {server}, {membercount}) (testo) | da 1 a 2000 caratteri |
| `dm` | no | Manda anche un DM all'utente (se non lo indichi resta com'è) (sì o no) |  |

**Quando dice di no, o avvisa:**

- Specifica un canale per attivare il welcome message.

### /admin-benvenuto immagine

**Aggiungi al benvenuto un'immagine con avatar, nome e numero del membro.**

Aggiunge un'immagine con foto e nome di chi entra: quattro modelli pronti o uno sfondo tuo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-benvenuto immagine attiva:True modello:scuro titolo:Benvenuto nella tana`
- **Modulo da accendere:** Greetings (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attiva` | sì | Attiva o disattiva l'immagine (sì o no) |  |
| `modello` | no | Il modello pronto da usare (testo) | scegli tra: scuro, chiaro, viola, tramonto |
| `sfondo` | no | Uno sfondo tuo (immagine sotto 3 MB); sostituisce il modello (file) |  |
| `forma_avatar` | no | Avatar tondo o quadrato (testo) | scegli tra: tondo, quadrato |
| `colore_testo` | no | Colore del testo, per esempio #FFFFFF (testo) | da 4 a 7 caratteri |
| `titolo` | no | La scritta in alto (massimo 40 caratteri) (testo) | da 1 a 40 caratteri |
| `togli_sfondo` | no | Torna al modello pronto cancellando lo sfondo caricato (sì o no) |  |
| `opacita` | no | Quanto si vede lo sfondo caricato, da 0 a 100 (di base 65) (numero intero) | da 0 a 100 |
| `testo` | no | Riga di testo sull'immagine, con i segnaposto (massimo 100; «togli» la toglie) (testo) | da 1 a 100 caratteri |
| `ordine` | no | Se l'immagine va con il testo, prima del testo o da sola (testo) | scegli tra: insieme al testo, immagine prima del testo, solo immagine |
| `allineamento` | no | Dove stanno i testi accanto all'avatar (testo) | scegli tra: sinistra, centro, destra |
| `colore_nome` | no | Colore del nome, per esempio #FFD700 (oppure «predefinito») (testo) | da 4 a 11 caratteri |
| `trasparente` | no | Sì = nessuno sfondo: solo avatar e testi (il PNG resta trasparente) (sì o no) |  |
| `larghezza` | no | Larghezza in pixel, da 64 a 2048 (di base 1024) (numero intero) | da 64 a 2048 |
| `altezza` | no | Altezza in pixel, da 64 a 2048 (di base 400) (numero intero) | da 64 a 2048 |

**Quando dice di no, o avvisa:**

- Lo sfondo deve essere un'immagine.
- Lo sfondo pesa troppo: il limite è 3 MB.
- Non riesco ad aprire lo sfondo: usa un PNG, JPEG o WebP.

### /admin-benvenuto immagini

**Immagini proprie del benvenuto (al massimo 10): a ogni ingresso se ne sceglie una a caso.**

Fino a 10 immagini tue: a ogni ingresso ne esce una a caso.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-benvenuto immagini azione:aggiungi allegato:(file)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Aggiungi, togli o mostra l'elenco (testo) | scegli tra: aggiungi, togli, elenco |
| `allegato` | no | L'immagine da aggiungere (file) |  |
| `numero` | no | Il numero dell'immagine da togliere (numero intero) | da 1 a 2000000000 |

**Quando dice di no, o avvisa:**

- Immagini del benvenuto: … di …. Numeri: …
- Allega l'immagine da aggiungere.
- Non riesco a usare quell'immagine: formato non ammesso, troppo grande o indirizzo non raggiungibile.
- Ci sono già … immagini: togline una prima.

### /admin-benvenuto embed

**Usa un embed salvato per il benvenuto, il DM o l'addio.**

Usa un embed già salvato al posto del testo semplice. `togli` torna al testo.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-benvenuto embed dove:benvenuto nome:regole`
- **Modulo da accendere:** Greetings (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `dove` | sì | Quale messaggio esce con l'embed (testo) | scegli tra: benvenuto, dm, addio |
| `nome` | sì | Il nome dell'embed salvato (o «togli» per non usarne più) (testo) | da 1 a 32 caratteri |

**Quando dice di no, o avvisa:**

- Scelta non valida.
- Fatto: da ora quel messaggio esce senza embed.
- Non trovo un embed salvato con quel nome: crealo con `/admin-messaggi embed`.

### /admin-benvenuto extra

**Benvenuto: DM, varianti, reazioni; messaggi di ban e addio.**

Apre un menu: testo del privato, più versioni del benvenuto, reazioni, messaggio quando qualcuno viene bannato.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-benvenuto extra`
- **Modulo da accendere:** Greetings (`/admin-bot setup attiva`)

### /admin-benvenuto anteprima

**Mostra un'anteprima di come apparirebbe un messaggio.**

Fa vedere il risultato **solo a te**, prima di usarlo davvero.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-benvenuto anteprima kind:Welcome`
- **Modulo da accendere:** Greetings (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `kind` | sì | Quale messaggio vedere in anteprima (testo) | scegli tra: Welcome, Goodbye, Boost |

**Quando dice di no, o avvisa:**

- Anteprima:
- Non riesco a mostrare l'anteprima di questo messaggio.

## Altri messaggi

### /admin-benvenuto addio

**Configura il messaggio di addio.**

Quando qualcuno esce.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-benvenuto addio enabled:True channel:#benvenuto message:{username} ci ha lasciati.`
- **Modulo da accendere:** Greetings (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva o disattiva il goodbye message (sì o no) |  |
| `channel` | no | Canale dove pubblicarlo (canale) | tipo: testo, annunci |
| `message` | no | Testo del messaggio ({username}, {server}, {membercount}) (testo) | da 1 a 2000 caratteri |

**Quando dice di no, o avvisa:**

- Specifica un canale per attivare il goodbye message.

### /admin-benvenuto boost

**Configura il messaggio di boost.**

Un grazie a chi potenzia il server.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-benvenuto boost enabled:True channel:#generale message:Grazie {user} per il boost!`
- **Modulo da accendere:** Greetings (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Attiva o disattiva il boost message (sì o no) |  |
| `channel` | no | Canale dove pubblicarlo (canale) | tipo: testo, annunci |
| `message` | no | Testo del messaggio ({user}, {server}) (testo) | da 1 a 2000 caratteri |

**Quando dice di no, o avvisa:**

- Specifica un canale per attivare il boost message.

### /admin-benvenuto avviso-topic

**Avvisa in un canale quando cambia l'argomento di un canale.**

Avvisa quando cambia l'argomento di un canale. Solo per i canali che vedono tutti. Senza canale si spegne.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-benvenuto avviso-topic canale:#novita`
- **Modulo da accendere:** Greetings (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Dove mandare l'avviso (se non lo indichi, gli avvisi si spengono) (canale) | tipo: testo, annunci |
