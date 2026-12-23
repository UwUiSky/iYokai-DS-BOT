<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-security-antiraid.md)

# /admin-sicurezza-antiraid

Ferma le ondate di account falsi che entrano tutti insieme. Appena acceso funziona già con valori sensati; il resto serve ad adattarlo al tuo server.

17 comandi · Categoria: [Sicurezza e verifica](Comandi-Sicurezza.md) · Guida: [Sicurezza e verifica](Sicurezza.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Accendere e controllare](#accendere-e-controllare)**

- [`/admin-sicurezza-antiraid enable`](#admin-sicurezza-antiraid-enable): Attiva o disattiva l'Anti-Raid.
- [`/admin-sicurezza-antiraid status`](#admin-sicurezza-antiraid-status): Mostra la configurazione attuale dell'Anti-Raid.
- [`/admin-sicurezza-antiraid alert-channel`](#admin-sicurezza-antiraid-alert-channel): Canale dove ricevere gli alert di sicurezza (Anti-Raid + Anti-Nuke).
- [`/admin-sicurezza-antiraid ping-ruoli`](#admin-sicurezza-antiraid-ping-ruoli): Ruoli dello staff pingati al primo allarme di un raid (vuoto: nessuno).

**[Quando è un raid](#quando-è-un-raid)**

- [`/admin-sicurezza-antiraid join-rate`](#admin-sicurezza-antiraid-join-rate): Configura il limite di join in un intervallo di tempo.
- [`/admin-sicurezza-antiraid account-age`](#admin-sicurezza-antiraid-account-age): Età minima dell'account per non essere considerato sospetto.
- [`/admin-sicurezza-antiraid avatar-check`](#admin-sicurezza-antiraid-avatar-check): Attiva/disattiva il rilevamento avatar assente.
- [`/admin-sicurezza-antiraid username-check`](#admin-sicurezza-antiraid-username-check): Attiva/disattiva il rilevamento pattern username sospetti.
- [`/admin-sicurezza-antiraid segnali`](#admin-sicurezza-antiraid-segnali): Segnali di raid sugli ultimi ingressi e azione su chi è entrato prima.

**[Cosa fare durante un raid](#cosa-fare-durante-un-raid)**

- [`/admin-sicurezza-antiraid lockdown-action`](#admin-sicurezza-antiraid-lockdown-action): Cosa fare quando un raid viene rilevato.
- [`/admin-sicurezza-antiraid livello`](#admin-sicurezza-antiraid-livello): Livelli di allerta: normale, allerta, alto, blocco.

**[Filtri all'ingresso](#filtri-allingresso)**

- [`/admin-sicurezza-antiraid filtro-ingresso`](#admin-sicurezza-antiraid-filtro-ingresso): Azione per un filtro all'ingresso (vale anche fuori da un raid).
- [`/admin-sicurezza-antiraid nomi-vietati`](#admin-sicurezza-antiraid-nomi-vietati): Lista di parole o schemi (con *) vietati nei nomi di chi entra.

**[Dopo il raid](#dopo-il-raid)**

- [`/admin-sicurezza-antiraid elenco`](#admin-sicurezza-antiraid-elenco): File con tutti gli account dei raid nelle ultime ore.
- [`/admin-sicurezza-antiraid rilascia`](#admin-sicurezza-antiraid-rilascia): Toglie la quarantena a un membro (il modo giusto, col blocco attivo).
- [`/admin-sicurezza-antiraid quarantine-hold`](#admin-sicurezza-antiraid-quarantine-hold): Impedisce a chi non è fidato di togliere la quarantena a mano.
- [`/admin-sicurezza-antiraid segnala`](#admin-sicurezza-antiraid-segnala): Segnala a chi gestisce il bot un raid che non è stato riconosciuto.

## Accendere e controllare

### /admin-sicurezza-antiraid enable

**Attiva o disattiva l'Anti-Raid.**

Accende o spegne la difesa. Crea anche il ruolo di quarantena: se non ci riesce, al bot manca «Gestire i ruoli» e te lo dice.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antiraid enable enabled:True`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | sì o no (sì o no) |  |

### /admin-sicurezza-antiraid status

**Mostra la configurazione attuale dell'Anti-Raid.**

Tutte le soglie e i filtri attuali.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Si scrive:** `/admin-sicurezza-antiraid status`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

### /admin-sicurezza-antiraid alert-channel

**Canale dove ricevere gli alert di sicurezza (Anti-Raid + Anti-Nuke).**

Dove arrivano gli allarmi. Senza, potresti non accorgerti di un attacco.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antiraid alert-channel channel:#sicurezza`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | canale (canale) | tipo: testo, annunci |

### /admin-sicurezza-antiraid ping-ruoli

**Ruoli dello staff pingati al primo allarme di un raid (vuoto: nessuno).**

Fino a 3 ruoli avvisati al primo allarme.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antiraid ping-ruoli ruolo_1:@Admin`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ruolo_1` | no | Primo ruolo (ruolo) |  |
| `ruolo_2` | no | Secondo ruolo (ruolo) |  |
| `ruolo_3` | no | Terzo ruolo (ruolo) |  |

## Quando è un raid

### /admin-sicurezza-antiraid join-rate

**Configura il limite di join in un intervallo di tempo.**

Quanti ingressi in quanti secondi fanno scattare l'allarme. In un server grande alza il numero, o conta solo gli account sospetti.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antiraid join-rate max_joins:15 seconds:60 conta:Solo gli account sospetti`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `max_joins` | sì | Numero massimo di join consentiti nella finestra (da 1 a 1000) (numero intero) | da 1 a 1000 |
| `seconds` | sì | Finestra in secondi (da 1 a 3600) (numero intero) | da 1 a 3600 |
| `conta` | no | Quali ingressi contare (vuoto: non cambia) (testo) | scegli tra: Tutti gli ingressi, Solo gli account sospetti |

### /admin-sicurezza-antiraid account-age

**Età minima dell'account per non essere considerato sospetto.**

Sotto quale età un account è sospetto. In secondi: un giorno è 86400.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antiraid account-age seconds:259200`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `seconds` | sì | Età minima in secondi (es. 86400 = 1 giorno; 0 = nessun minimo; massimo 1 anno) (numero intero) | da 0 a 31536000 |

### /admin-sicurezza-antiraid avatar-check

**Attiva/disattiva il rilevamento avatar assente.**

Considera sospetto chi non ha una foto profilo.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antiraid avatar-check enabled:True`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | sì o no (sì o no) |  |

### /admin-sicurezza-antiraid username-check

**Attiva/disattiva il rilevamento pattern username sospetti.**

Considera sospetti i nomi che sembrano generati da un programma.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antiraid username-check enabled:True`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | sì o no (sì o no) |  |

### /admin-sicurezza-antiraid segnali

**Segnali di raid sugli ultimi ingressi e azione su chi è entrato prima.**

Due indizi più fini: tanti account creati quasi nello stesso momento, o con nomi simili. `retroattivo` agisce anche su chi è entrato poco prima dell'allarme.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antiraid segnali account_vicini:5 margine_minuti:60 nomi_simili:5 retroattivo:True`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `account_vicini` | no | Raid se tanti account nella finestra sono creati vicini (0 = spento) (numero intero) | da 0 a 50 |
| `margine_minuti` | no | Quanto vicini, in minuti, devono essere creati gli account (numero intero) | da 1 a 1440 |
| `nomi_simili` | no | Raid se tanti ingressi nella finestra hanno nomi simili (0 = spento) (numero intero) | da 0 a 50 |
| `retroattivo` | no | Al raid agisce anche su chi è entrato nella finestra prima della soglia (sì o no) |  |

## Cosa fare durante un raid

### /admin-sicurezza-antiraid lockdown-action

**Cosa fare quando un raid viene rilevato.**

La risposta: quarantena, verifica di Discord più severa, entrambe, espulsione o ban degli account del raid. La quarantena è la più prudente: si torna indietro.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antiraid lockdown-action action:Quarantena (ruolo dedicato)`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `action` | sì | testo (testo) | scegli tra: Quarantena (ruolo dedicato), Innalza il livello di verifica del server, Entrambe, Kick degli account del raid, Ban degli account del raid |

### /admin-sicurezza-antiraid livello

**Livelli di allerta: normale, allerta, alto, blocco.**

Alza la guardia in anticipo, per esempio prima di un evento. Con `al_raid` il livello sale da solo quando comincia un attacco.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antiraid livello nome:Allerta ore:6 al_raid:Alto`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | no | Livello da attivare adesso (vuoto: non cambia) (testo) | scegli tra: Normale, Allerta, Alto, Blocco |
| `ore` | no | Per quante ore (vuoto: fino al prossimo cambio) (numero intero) | da 1 a 168 |
| `al_raid` | no | Livello che scatta da solo quando comincia un raid (vuoto: non cambia) (testo) | scegli tra: Nessuno, Allerta, Alto, Blocco |

## Filtri all'ingresso

Valgono **sempre**, anche senza raid.

### /admin-sicurezza-antiraid filtro-ingresso

**Azione per un filtro all'ingresso (vale anche fuori da un raid).**

Per ogni filtro (account giovane, bot non verificato, invito nel nome, nome vietato) scegli cosa fare. Per l'età puoi scrivere un messaggio che spieghi perché.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antiraid filtro-ingresso filtro:Invito Discord nel nome azione:Kick`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `filtro` | sì | Il filtro da regolare (testo) | scegli tra: Account troppo giovane, Bot non verificato da Discord, Invito Discord nel nome, Nome nella lista dei vietati |
| `azione` | sì | Cosa fare a chi non lo passa (testo) | scegli tra: Niente (filtro spento), Quarantena, Timeout di un giorno, Kick, Ban |
| `messaggio_dm` | no | Solo età: messaggio privato che spiega il requisito, mandato prima dell'azione (testo) | da 0 a 500 caratteri |

### /admin-sicurezza-antiraid nomi-vietati

**Lista di parole o schemi (con *) vietati nei nomi di chi entra.**

La lista di nomi che non possono entrare. `*` vuol dire «qualsiasi cosa».

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antiraid nomi-vietati operazione:Aggiungi schema:*free*nitro*`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `operazione` | sì | Cosa fare sulla lista (testo) | scegli tra: Aggiungi, Togli, Mostra, Svuota |
| `schema` | no | Parola o schema con * (es. *free*nitro*) (testo) | da 1 a 64 caratteri |

**Quando dice di no, o avvisa:**

- La lista è vuota.
- Scrivi lo schema.
- `…` è già nella lista.
- La lista è piena (… schemi): togline uno.

## Dopo il raid

### /admin-sicurezza-antiraid elenco

**File con tutti gli account dei raid nelle ultime ore.**

Un file con tutti gli account coinvolti nelle ultime ore.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antiraid elenco ore:12`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `ore` | no | Quante ore indietro guardare (da 1 a 168) (numero intero) | da 1 a 168 |

**Quando dice di no, o avvisa:**

- Nessun account di raid nelle ultime … ore.

### /admin-sicurezza-antiraid rilascia

**Toglie la quarantena a un membro (il modo giusto, col blocco attivo).**

Libera una persona presa per sbaglio e le ridà i ruoli. Se è in quarantena anche per l'anti-nuke, si libera da lì.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antiraid rilascia membro:@Luca`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `membro` | sì | Il membro da liberare dalla quarantena (membro) |  |

**Quando dice di no, o avvisa:**

- … non è in quarantena.
- Discord non mi ha lasciato togliere il ruolo (il mio ruolo è più in basso?).

### /admin-sicurezza-antiraid quarantine-hold

**Impedisce a chi non è fidato di togliere la quarantena a mano.**

Se qualcuno toglie il ruolo di quarantena a mano, il bot lo rimette. Evita che un moderatore ingannato liberi un attaccante.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antiraid quarantine-hold enabled:True`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `enabled` | sì | Se attivo, la quarantena tolta a mano torna: usa /admin-sicurezza-antiraid rilascia (sì o no) |  |

### /admin-sicurezza-antiraid segnala

**Segnala a chi gestisce il bot un raid che non è stato riconosciuto.**

Se un raid **non** è stato riconosciuto, manda i dati degli ultimi ingressi a chi gestisce il bot, così si può migliorare.

- **Chi:** chi ha il permesso «Amministratore» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-sicurezza-antiraid segnala nota:sono entrati piano, uno al minuto`
- **Modulo da accendere:** Anti-Raid (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nota` | no | Cosa è successo (facoltativo) (testo) | da 0 a 500 caratteri |

**Quando dice di no, o avvisa:**

- Non sono riuscito a mandare la segnalazione: riprova più tardi.
