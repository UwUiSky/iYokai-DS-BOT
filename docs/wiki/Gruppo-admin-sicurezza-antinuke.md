<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-security-antinuke.md)

# /admin-sicurezza-antinuke

Ferma chi distrugge il server **da dentro**: un admin impazzito, un account rubato, un bot malevolo. Conta le azioni pericolose di ognuno e, oltre la soglia, gli toglie il potere. Il ruolo del bot deve stare **in cima**, altrimenti non può fermare chi gli sta sopra.

12 comandi · Categoria: [Sicurezza e verifica](Comandi-Sicurezza.md) · Guida: [Sicurezza e verifica](Sicurezza.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Accendere e controllare](#accendere-e-controllare)**

- [`/admin-sicurezza-antinuke enable`](#admin-sicurezza-antinuke-enable): Attiva o disattiva l'Anti-Nuke.
- [`/admin-sicurezza-antinuke status`](#admin-sicurezza-antinuke-status): Mostra la configurazione attuale dell'Anti-Nuke.
- [`/admin-sicurezza-antinuke canale-allarmi`](#admin-sicurezza-antinuke-canale-allarmi): Sceglie dove arrivano gli allarmi dell'Anti-Nuke (canale o forum).

**[Soglie e punizione](#soglie-e-punizione)**

- [`/admin-sicurezza-antinuke limits`](#admin-sicurezza-antinuke-limits): Configura la soglia di rilevamento per una categoria.
- [`/admin-sicurezza-antinuke punish-action`](#admin-sicurezza-antinuke-punish-action): Cosa fare all'autore di un'azione distruttiva di massa.
- [`/admin-sicurezza-antinuke recovery`](#admin-sicurezza-antinuke-recovery): Attiva/disattiva la ricreazione automatica di canali/ruoli cancellati durante un attacco.
- [`/admin-sicurezza-antinuke guardie`](#admin-sicurezza-antinuke-guardie): Protezioni su azioni singole: permessi dei ruoli, ruoli ai membri, link, bot.

**[Persone e bot fidati](#persone-e-bot-fidati)**

- [`/admin-sicurezza-antinuke trusted-add`](#admin-sicurezza-antinuke-trusted-add): Esenta un utente, un bot o un webhook dai controlli Anti-Nuke.
- [`/admin-sicurezza-antinuke trusted-list`](#admin-sicurezza-antinuke-trusted-list): Elenca chi è esentato dai controlli Anti-Nuke e con quali limiti.
- [`/admin-sicurezza-antinuke trusted-remove`](#admin-sicurezza-antinuke-trusted-remove): Rimuove un utente, un bot o un webhook dalla lista fidati Anti-Nuke.

**[Dopo un attacco](#dopo-un-attacco)**

- [`/admin-sicurezza-antinuke casi`](#admin-sicurezza-antinuke-casi): Registro degli attacchi fermati: elenco o dettaglio di un caso.
- [`/admin-sicurezza-antinuke rilascia`](#admin-sicurezza-antinuke-rilascia): Toglie la quarantena all'autore di un caso e gli rimette i ruoli.

## Accendere e controllare

### /admin-sicurezza-antinuke enable

**Attiva o disattiva l'Anti-Nuke.**

Accende o spegne la difesa e prepara il ruolo di quarantena.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antinuke enable enabled:True`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | sì o no (sì o no) |  |

### /admin-sicurezza-antinuke status

**Mostra la configurazione attuale dell'Anti-Nuke.**

Soglie, punizione, guardie e canale degli allarmi.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antinuke status`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

### /admin-sicurezza-antinuke canale-allarmi

**Sceglie dove arrivano gli allarmi dell'Anti-Nuke (canale o forum).**

Dove arrivano gli allarmi: un canale o un forum che gli altri admin non possano cancellare facilmente.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antinuke canale-allarmi channel:#allarmi`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Canale di testo o forum degli allarmi (canale) | tipo: testo, annunci, forum, thread |

## Soglie e punizione

### /admin-sicurezza-antinuke limits

**Configura la soglia di rilevamento per una categoria.**

Per ogni tipo di azione, quante se ne possono fare in pochi secondi e in un'ora. La soglia oraria prende chi distrugge **piano** per non farsi notare.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antinuke limits category:Canali max_actions:3 seconds:30 max_per_hour:10`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `category` | sì | Tipo di azione da controllare (testo) | scegli tra: Canali, Ruoli, Webhook, Emoji/Sticker, Ban/Kick, Permessi dei canali |
| `max_actions` | sì | Azioni consentite nella finestra breve (poi scatta la punizione) (numero intero) | da 0 a 1000 |
| `seconds` | sì | Durata della finestra breve in secondi (da 1 a 3600) (numero intero) | da 1 a 3600 |
| `max_per_hour` | no | Azioni consentite in un'ora, per l'attacco lento (0 = soglia oraria spenta) (numero intero) | da 0 a 10000 |

### /admin-sicurezza-antinuke punish-action

**Cosa fare all'autore di un'azione distruttiva di massa.**

Cosa succede a chi supera la soglia. `ripiego` vale se la prima scelta non basta, per esempio perché ha un ruolo sopra quello del bot.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antinuke punish-action action:Quarantena: ruoli tolti, resta nel server (un bot viene espulso) ripiego:Banna`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `action` | sì | testo (testo) | scegli tra: Quarantena: ruoli tolti, resta nel server (un bot viene espulso), Rimuovi tutti i ruoli (un bot viene espulso), Banna |
| `ripiego` | no | Se quarantena o ruoli tolti non bastano (ruolo sopra il mio). Vuoto: resta com'è (testo) | scegli tra: Nessuno: solo l'avviso allo staff, Espelli, Banna |

### /admin-sicurezza-antinuke recovery

**Attiva/disattiva la ricreazione automatica di canali/ruoli cancellati durante un attacco.**

Ricrea da solo canali e ruoli cancellati durante l'attacco. I messaggi dentro non tornano: per quelli servono i backup.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antinuke recovery enabled:True`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | sì o no (sì o no) |  |

### /admin-sicurezza-antinuke guardie

**Protezioni su azioni singole: permessi dei ruoli, ruoli ai membri, link, bot.**

Protezioni che scattano **al primo colpo**, senza contare: permessi pericolosi aggiunti a un ruolo, ruoli potenti dati a qualcuno, link del server cambiato, bot aggiunti da chi non è fidato.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antinuke guardie permessi_ruoli:Ogni ruolo aggiunta_bot:True`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `permessi_ruoli` | no | Annulla l'aggiunta di permessi pericolosi a un ruolo, se l'autore non è fidato (testo) | scegli tra: Spenta, Solo @everyone e ruoli di quasi tutti, Ogni ruolo |
| `ruoli_ai_membri` | no | Toglie un ruolo con permessi pericolosi dato a un membro da chi non è fidato (sì o no) |  |
| `link_personalizzato` | no | Avvisa (e prova a ripristinare) se cambia il link personalizzato del server (sì o no) |  |
| `aggiunta_bot` | no | Espelle un bot aggiunto da chi non è fidato (sì o no) |  |

## Persone e bot fidati

Il proprietario è sempre fidato. Tutti gli altri, admin compresi, sono controllati.

### /admin-sicurezza-antinuke trusted-add

**Esenta un utente, un bot o un webhook dai controlli Anti-Nuke.**

Esenta una persona, un bot o un webhook. Meglio esentare solo da ciò che serve, con `azione` o con una sola categoria di canali.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antinuke trusted-add user_id:123456789012345678 azione:Canali`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `user_id` | sì | ID dell'utente, del bot o del webhook da esentare (testo) | da 1 a 20 caratteri |
| `tipo` | no | Che cos'è l'ID (predefinito: utente o bot) (testo) | scegli tra: Utente o bot, Webhook |
| `livello` | no | Fidato: esente. Extra owner: come il proprietario (lo assegna solo il proprietario) (testo) | scegli tra: Fidato (esente), Extra owner (come il proprietario) |
| `azione` | no | Esenta solo da questo tipo di azione (predefinito: tutte) (testo) | scegli tra: Canali, Ruoli, Webhook, Emoji/Sticker, Ban/Kick, Permessi dei canali, Permessi dei ruoli, Ruoli dati ai membri, Aggiunta di bot |
| `categoria_canali` | no | Esenta solo per i canali di questa categoria di Discord (canale) | tipo: categoria |

**Quando dice di no, o avvisa:**

- ID non valido.

### /admin-sicurezza-antinuke trusted-list

**Elenca chi è esentato dai controlli Anti-Nuke e con quali limiti.**

Chi è esentato e con quali limiti. Da rileggere ogni tanto.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antinuke trusted-list`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

### /admin-sicurezza-antinuke trusted-remove

**Rimuove un utente, un bot o un webhook dalla lista fidati Anti-Nuke.**

Toglie la fiducia.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antinuke trusted-remove user_id:123456789012345678`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `user_id` | sì | ID da togliere dalla lista (utente, bot o webhook) (testo) | da 1 a 20 caratteri |

**Quando dice di no, o avvisa:**

- ID non valido.

## Dopo un attacco

### /admin-sicurezza-antinuke casi

**Registro degli attacchi fermati: elenco o dettaglio di un caso.**

Gli attacchi fermati: chi, cosa ha fatto, cosa ha fatto il bot. Con `numero` il dettaglio.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antinuke casi numero:4`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `numero` | no | Numero del caso da vedere nel dettaglio (vuoto: l'elenco) (numero intero) | da 1 a 1000000 |
| `pagina` | no | Pagina dell'elenco (10 casi per pagina) (numero intero) | da 1 a 100 |

**Quando dice di no, o avvisa:**

- Nessun attacco registrato.
- La pagina … è vuota.
- Il caso #… non esiste.

### /admin-sicurezza-antinuke rilascia

**Toglie la quarantena all'autore di un caso e gli rimette i ruoli.**

Se era un errore: toglie la quarantena a quella persona e rimette i ruoli. Se ha più casi, si rilasciano uno per uno. I ruoli cancellati nel frattempo non possono tornare.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antinuke rilascia caso:4`
- **Modulo da accendere:** Anti-Nuke (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `caso` | sì | Numero del caso (vedi /admin-sicurezza-antinuke casi) (numero intero) | da 1 a 1000000 |

**Quando dice di no, o avvisa:**

- Il caso #… non esiste.
- Il caso #… è già stato rilasciato.
- L'autore non è nel server (espulso, bannato o uscito): non c'è niente da rimettere. Se è bannato, toglilo dai ban.
- Discord non mi ha lasciato cambiare i ruoli di quel membro (il mio ruolo è più in basso del suo?).
