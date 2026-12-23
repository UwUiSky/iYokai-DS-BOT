<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

# Comandi: Proprietario del bot

61 comandi. Come si configura e si usa: [Proprietario del bot](Proprietario-del-bot.md). Come leggere le schede: [Come si leggono i comandi](Come-si-leggono-i-comandi.md).

| Comando | Cosa fa |
|---|---|
| [`/owner ai boss-rete`](#owner-ai-boss-rete) | Pubblica o chiude il boss di rete. |
| [`/owner ai manutenzione`](#owner-ai-manutenzione) | AI in manutenzione ovunque. |
| [`/owner ai modello`](#owner-ai-modello) | Modello, fascia e tipi; tetto. |
| [`/owner blacklist server-add`](#owner-blacklist-server-add) | Blocca un server (il bot esce). |
| [`/owner blacklist server-list`](#owner-blacklist-server-list) | Server bloccati. |
| [`/owner blacklist server-remove`](#owner-blacklist-server-remove) | Toglie un server. |
| [`/owner blacklist utente-add`](#owner-blacklist-utente-add) | Blocca un utente dal bot. |
| [`/owner blacklist utente-list`](#owner-blacklist-utente-list) | Utenti bloccati. |
| [`/owner blacklist utente-remove`](#owner-blacklist-utente-remove) | Toglie un utente. |
| [`/owner cog load`](#owner-cog-load) | Carica un'estensione. |
| [`/owner cog reload`](#owner-cog-reload) | Ricarica o aggiorna un'estensione. |
| [`/owner cog unload`](#owner-cog-unload) | Scarica un'estensione. |
| [`/owner desktop licenza`](#owner-desktop-licenza) | Licenza Desktop di una persona. |
| [`/owner immagini-trappola`](#owner-immagini-trappola) | Libreria delle immagini trappola. |
| [`/owner nsfw`](#owner-nsfw) | Età nel bot NSFW |
| [`/owner parole-odio`](#owner-parole-odio) | Libreria delle parole. |
| [`/owner premium grant`](#owner-premium-grant) | Dà premium o crea un codice |
| [`/owner premium list`](#owner-premium-list) | Premium dei moduli |
| [`/owner premium panel`](#owner-premium-panel) | Pannello dei moduli premium. |
| [`/owner premium piano`](#owner-premium-piano) | Limiti, prezzi e sconti |
| [`/owner premium revoke`](#owner-premium-revoke) | Revoca un abbonamento |
| [`/owner premium status-all`](#owner-premium-status-all) | Premium di ogni server |
| [`/owner premium subscriptions`](#owner-premium-subscriptions) | Abbonamenti attivi di un server. |
| [`/owner premium toggle`](#owner-premium-toggle) | Rende premium un modulo, o no. |
| [`/owner premium whitelist-add`](#owner-premium-whitelist-add) | Aggiunge alla whitelist |
| [`/owner premium whitelist-list`](#owner-premium-whitelist-list) | Elenca la whitelist |
| [`/owner premium whitelist-remove`](#owner-premium-whitelist-remove) | Toglie dalla whitelist |
| [`/owner privacy approva`](#owner-privacy-approva) | Esegue una cancellazione e avvisa. |
| [`/owner privacy richieste`](#owner-privacy-richieste) | Richieste di cancellazione in attesa. |
| [`/owner privacy rifiuta`](#owner-privacy-rifiuta) | Rifiuta una richiesta. |
| [`/owner rete`](#owner-rete) | Blocca server che segnalano male. |
| [`/owner system announce`](#owner-system-announce) | Annuncio a tutti i server. |
| [`/owner system ban-ac`](#owner-system-ban-ac) | Ban dai tornei con l'anticheat |
| [`/owner system ban-rete`](#owner-system-ban-rete) | Ban di rete (con conferma) |
| [`/owner system chiave-soccorso`](#owner-system-chiave-soccorso) | Chiave di soccorso |
| [`/owner system codice-caso`](#owner-system-codice-caso) | Di chi è un codice di caso |
| [`/owner system eval`](#owner-system-eval) | Esegue codice Python. |
| [`/owner system leave-guild`](#owner-system-leave-guild) | Il bot lascia un server. |
| [`/owner system memory-status`](#owner-system-memory-status) | Consumo di RAM del processo. |
| [`/owner system richieste-canale`](#owner-system-richieste-canale) | Imposta canale richieste |
| [`/owner system risposte-globali`](#owner-system-risposte-globali) | Risposte globali (max 20) |
| [`/owner system segnali-account`](#owner-system-segnali-account) | IP e impronta di una persona |
| [`/owner system shell`](#owner-system-shell) | Esegue un comando shell. |
| [`/owner system stats`](#owner-system-stats) | Statistiche globali del bot. |
| [`/owner system storico-vpn`](#owner-system-storico-vpn) | Storico dei server e IP (VPN). |
| [`/owner-radio add-local`](#owner-radio-add-local) | Aggiunge un file inedito alla playlist della radio. |
| [`/owner-radio add-track`](#owner-radio-add-track) | Aggiunge una traccia alla playlist della radio. |
| [`/owner-radio blocca-parola`](#owner-radio-blocca-parola) | Parole vietate nei titoli in tutto il bot. |
| [`/owner-radio cartella`](#owner-radio-cartella) | Cartella dell'owner: elenco, rilettura, anteprime. |
| [`/owner-radio fonti`](#owner-radio-fonti) | Mostra lo stato delle fonti musicali (accesa, chiavi sì/no, pausa). |
| [`/owner-radio genere`](#owner-radio-genere) | Playlist del menu /music genere. |
| [`/owner-radio list-tracks`](#owner-radio-list-tracks) | Mostra la playlist della radio. |
| [`/owner-radio log`](#owner-radio-log) | Coda del log del Lavalink locale (senza chiavi). |
| [`/owner-radio nodi`](#owner-radio-nodi) | Mostra i nodi Lavalink di ogni bot musicale (senza password). |
| [`/owner-radio paese`](#owner-radio-paese) | Paese delle ricerche musicali (di base nessuno). |
| [`/owner-radio remove-track`](#owner-radio-remove-track) | Rimuove una traccia dalla playlist della radio. |
| [`/owner-radio riconnetti`](#owner-radio-riconnetti) | Ricollega i nodi Lavalink caduti. |
| [`/owner-radio sorgente`](#owner-radio-sorgente) | Accende o spegne una fonte musicale a bot acceso. |
| [`/owner-radio start`](#owner-radio-start) | Entra nella radio condivisa, nel punto in cui si trova ora. |
| [`/owner-radio stato`](#owner-radio-stato) | Quanti player musicali stanno suonando ora. |
| [`/owner-radio stop`](#owner-radio-stop) | Esce dalla radio su questo server. |

## owner

### /owner ai boss-rete

Pubblica o chiude il boss di rete.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner ai boss-rete`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `nome` | no | Nome del mostro (vuoto: chiude) (testo) | da 2 a 40 caratteri |
| `aspetto` | no | Come appare (testo) | da 0 a 200 caratteri |
| `vita_extra` | no | Vita in più (numero intero) | da 0 a 100000 |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando è solo del proprietario del bot.
- Boss di rete chiuso.
- Nessun boss di rete aperto.

### /owner ai manutenzione

AI in manutenzione ovunque.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner ai manutenzione acceso:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `acceso` | sì | Sì: l'AI si ferma; no: riparte (sì o no) |  |
| `messaggio` | no | Cosa vedranno gli utenti (testo) | da 1 a 300 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando è solo del proprietario del bot.

### /owner ai modello

Modello, fascia e tipi; tetto.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner ai modello`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `fornitore` | no | Fornitore (vuoto: elenco) (testo) | da 1 a 40 caratteri |
| `modello` | no | Nome del modello (testo) | da 1 a 80 caratteri |
| `fascia` | no | bassa, media o alta (testo) | scegli tra: bassa, media, alta |
| `tipi` | no | Lavori, separati da virgola (testo) | da 1 a 100 caratteri |
| `tetto_token` | no | Tetto di token (100-4000) (numero intero) | da 100 a 4000 |
| `togli_tetto` | no | Sì: toglie il tetto (sì o no) |  |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando è solo del proprietario del bot.

### /owner blacklist server-add

Blocca un server (il bot esce).

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner blacklist server-add guild_id:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `guild_id` | sì | ID del server (testo) | da 1 a 25 caratteri |
| `reason` | no | Motivo (facoltativo) (testo) | da 1 a 512 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner blacklist server-list

Server bloccati.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner blacklist server-list`

### /owner blacklist server-remove

Toglie un server.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner blacklist server-remove guild_id:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `guild_id` | sì | ID del server (testo) | da 1 a 25 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner blacklist utente-add

Blocca un utente dal bot.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner blacklist utente-add user_id:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `user_id` | sì | ID Discord dell'utente (testo) | da 1 a 25 caratteri |
| `reason` | no | Motivo (facoltativo) (testo) | da 1 a 512 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner blacklist utente-list

Utenti bloccati.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner blacklist utente-list`

### /owner blacklist utente-remove

Toglie un utente.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner blacklist utente-remove user_id:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `user_id` | sì | ID Discord dell'utente (testo) | da 1 a 25 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner cog load

Carica un'estensione.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner cog load extension:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `extension` | sì | Percorso del modulo (testo) | da 1 a 100 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner cog reload

Ricarica o aggiorna un'estensione.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner cog reload`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `extension` | no | Percorso del modulo (testo) | da 1 a 100 caratteri |
| `commit` | no | GitHub: «main» o SHA di un commit (testo) | da 4 a 40 caratteri |
| `file` | no | Un .py o uno .zip (file) |  |
| `registro` | no | Sì: ultimi aggiornamenti (sì o no) |  |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner cog unload

Scarica un'estensione.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner cog unload extension:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `extension` | sì | Percorso completo del modulo (testo) | da 1 a 100 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner desktop licenza

Licenza Desktop di una persona.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner desktop licenza azione:stato utente:@utente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: stato, revoca, ripristina, limite, piano |
| `utente` | sì | La persona (membro) |  |
| `motivo` | no | Il motivo della revoca (testo) | da 1 a 200 caratteri |
| `numero` | no | Quanti dispositivi (1-10) (numero intero) | da 1 a 10 |
| `piano` | no | Solo per il piano (testo) | scegli tra: gratis, premium |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Comando riservato al proprietario del bot.

### /owner immagini-trappola

Libreria delle immagini trappola.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner immagini-trappola azione:elenca`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: elenca, approva, rifiuta, aggiungi |
| `impronta` | no | SHA-256 o primi 6 caratteri (testo) | da 6 a 64 caratteri |
| `immagine` | no | Immagine da aggiungere (file) |  |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Solo il proprietario del bot può usare questo comando.
- L'immagine è troppo grande (massimo 8 MB).
- Serve un'impronta SHA-256 (64 caratteri) o i primi 6 caratteri.

### /owner nsfw

Età nel bot NSFW

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner nsfw azione:Stato utente:@utente`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Stato, sblocco o correzione (testo) | scegli tra: Stato, Sblocca, Correggi |
| `utente` | sì | Persona interessata (membro) |  |
| `motivo` | no | Motivo (per sbloccare e correggere) (testo) | da 5 a 512 caratteri |
| `data` | no | Nuova data di nascita (AAAA-MM-GG) (testo) | da 10 a 10 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner parole-odio

Libreria delle parole.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner parole-odio azione:elenca`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: elenca, approva, rifiuta, aggiungi |
| `testo` | no | La variante (testo) | da 3 a 60 caratteri |
| `lingua` | no | Lingua, es. it (testo) | da 2 a 8 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Solo il proprietario del bot può usare questo comando.

### /owner premium grant

Dà premium o crea un codice

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner premium grant module_name:testo duration:Mensile`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `module_name` | sì | Modulo o «tutti» (testo) | da 1 a 100 caratteri |
| `duration` | sì | Mensile, annuale o permanente (testo) | scegli tra: Mensile, Annuale, Permanente |
| `guild_id` | no | ID server; vuoto: crea un codice (testo) | da 1 a 25 caratteri |
| `utente` | no | Persona a cui dare posti premium (membro) |  |
| `posti` | no | Posti (1-10); 0 li toglie tutti (numero intero) | da 0 a 10 |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner premium list

Premium dei moduli

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner premium list`

### /owner premium panel

Pannello dei moduli premium.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner premium panel`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner premium piano

Limiti, prezzi e sconti

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner premium piano azione:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | da 1 a 12 caratteri |
| `livello` | no | Livello (testo) | da 1 a 12 caratteri |
| `periodo` | no | Periodo (testo) | da 1 a 12 caratteri |
| `chiave` | no | Limite o sconto (testo) | da 1 a 40 caratteri |
| `valore` | no | Numero (vuoto = toglie) (numero intero) | da 0 a 100000000 |
| `utente` | no | Persona (membro) |  |
| `server` | no | ID del server (testo) | da 1 a 25 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner premium revoke

Revoca un abbonamento

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner premium revoke guild_id:testo module_name:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `guild_id` | sì | ID del server (testo) | da 1 a 25 caratteri |
| `module_name` | sì | Nome tecnico del modulo (testo) | da 1 a 100 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner premium status-all

Premium di ogni server

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner premium status-all`

### /owner premium subscriptions

Abbonamenti attivi di un server.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner premium subscriptions guild_id:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `guild_id` | sì | ID del server (testo) | da 1 a 25 caratteri |

### /owner premium toggle

Rende premium un modulo, o no.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner premium toggle module_name:testo active:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `module_name` | sì | Nome del modulo (testo) | da 1 a 100 caratteri |
| `active` | sì | Sì: premium; no: gratis (sì o no) |  |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner premium whitelist-add

Aggiunge alla whitelist

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner premium whitelist-add guild_id:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `guild_id` | sì | ID del server da aggiungere (testo) | da 1 a 25 caratteri |
| `reason` | no | Motivo (facoltativo) (testo) | da 1 a 512 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner premium whitelist-list

Elenca la whitelist

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner premium whitelist-list`

### /owner premium whitelist-remove

Toglie dalla whitelist

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner premium whitelist-remove guild_id:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `guild_id` | sì | ID del server da rimuovere (testo) | da 1 a 25 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner privacy approva

Esegue una cancellazione e avvisa.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner privacy approva richiesta:10`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `richiesta` | sì | Il numero della richiesta (numero intero) | da 1 a 9007199254740991 |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Richiesta … non trovata o già chiusa.

### /owner privacy richieste

Richieste di cancellazione in attesa.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner privacy richieste`

**Quando dice di no, o avvisa:**

- Nessuna richiesta in attesa.

### /owner privacy rifiuta

Rifiuta una richiesta.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner privacy rifiuta richiesta:10 motivo:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `richiesta` | sì | Il numero della richiesta (numero intero) | da 1 a 9007199254740991 |
| `motivo` | sì | Il motivo per l'utente (testo) | da 1 a 300 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Richiesta … non trovata o già chiusa.

### /owner rete

Blocca server che segnalano male.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner rete azione:Blocca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: Blocca, Sblocca, Elenca |
| `server_id` | no | ID del server (testo) | da 5 a 20 caratteri |
| `motivo` | no | Perché (per blocca) (testo) | da 0 a 200 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Solo il proprietario del bot può farlo.
- Nessun server bloccato.
- L'ID del server non è valido.

### /owner system announce

Annuncio a tutti i server.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner system announce message:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `message` | sì | Il testo dell'annuncio (testo) | da 1 a 4000 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner system ban-ac

Ban dai tornei con l'anticheat

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner system ban-ac utente:@utente`
- **Modulo da accendere:** Ban Globale (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | Chi (membro) |  |
| `motivo` | no | Motivo (vuoto = stato) (testo) | da 5 a 200 caratteri |
| `togli` | no | Togli il ban (sì o no) |  |
| `fiducia` | no | Può sbannare (sì o no) |  |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando è solo per il proprietario del bot.
- Non si può bannare dalla rete un bot o il proprietario del bot.

### /owner system ban-rete

Ban di rete (con conferma)

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner system ban-rete utente:@utente motivo:testo`
- **Modulo da accendere:** Ban Globale (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | Chi bannare dalla rete (membro) |  |
| `motivo` | sì | Motivo (max 200 caratteri) (testo) | da 5 a 200 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando è solo per il proprietario del bot.
- Non si può bannare dalla rete un bot o il proprietario del bot.

### /owner system chiave-soccorso

Chiave di soccorso

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner system chiave-soccorso azione:crea`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Che cosa fare con la chiave (testo) | scegli tra: crea, stato, revoca |
| `sostituisci` | no | Sì: sostituisce la chiave (sì o no) |  |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- C'è già una chiave di soccorso. Per cambiarla usa `sostituisci:sì`: la vecchia smette di valere.
- Chiave di soccorso creata. Scrivila ORA e tienila fuori da Discord (carta, cassaforte): non si può rivedere. ``` … ``` Se perdi l'account: sul server del bot lancia `python scripts/chiave_soccorso.py verifica`, poi cambia `OWNER_ID` nel `.env` a mano. Dopo 5 errori la chiave si blocca.
- Non c'è nessuna chiave di soccorso.

### /owner system codice-caso

Di chi è un codice di caso

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner system codice-caso codice:testo`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | sì | Codice (es. ban_12.abc234) (testo) | da 3 a 40 caratteri |
| `codice_2fa` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando è solo per il proprietario del bot.

### /owner system eval

Esegue codice Python.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner system eval code:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `code` | sì | Il codice Python da eseguire (testo) | da 1 a 4000 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner system leave-guild

Il bot lascia un server.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner system leave-guild guild_id:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `guild_id` | sì | ID del server da cui uscire (testo) | da 1 a 25 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner system memory-status

Consumo di RAM del processo.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner system memory-status`

### /owner system richieste-canale

Imposta canale richieste

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner system richieste-canale channel:#canale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Canale delle richieste (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Questo comando va usato nel server principale.

### /owner system risposte-globali

Risposte globali (max 20)

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner system risposte-globali azione:aggiungi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: aggiungi, togli, elenco |
| `innesco` | no | La frase che la fa scattare (testo) | da 1 a 100 caratteri |
| `risposta` | no | Cosa risponde il bot (testo) | da 1 a 1000 caratteri |
| `numero` | no | Numero da togliere (numero intero) | da 1 a 2000000000 |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Comando riservato al proprietario del bot.
- Nessuna risposta globale.
- Servono un innesco (senza *) e una risposta.

### /owner system segnali-account

IP e impronta di una persona

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner system segnali-account utente:@utente`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | Chi (membro) |  |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando è solo per il proprietario del bot.

### /owner system shell

Esegue un comando shell.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner system shell command:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `command` | sì | Il comando shell da eseguire (testo) | da 1 a 4000 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner system stats

Statistiche globali del bot.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner system stats`

### /owner system storico-vpn

Storico dei server e IP (VPN).

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner system storico-vpn utente:@utente`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | Di chi vedere lo storico (membro) |  |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando è solo per il proprietario del bot.

## owner-radio

### /owner-radio add-local

Aggiunge un file inedito alla playlist della radio.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio add-local filename:testo`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `filename` | sì | File nella cartella inediti (testo) | da 1 a 255 caratteri |
| `label` | no | Nome descrittivo (facoltativo) (testo) | da 1 a 200 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- MAIN_RADIO_LOCAL_FOLDER non è configurata — nessuna cartella inediti impostata su questa istanza.
- Nome file non valido.
- Impossibile trovare o leggere `…` nella cartella inediti — verifica che il nodo Lavalink locale sia attivo e che il file esista lì.

### /owner-radio add-track

Aggiunge una traccia alla playlist della radio.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio add-track query:testo`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `query` | sì | URL o ricerca (testo) | da 1 a 500 caratteri |
| `label` | no | Nome descrittivo (facoltativo) (testo) | da 1 a 200 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Per i file della cartella inediti usa `/owner-radio add-local`.
- Nessun risultato trovato per questa ricerca.

### /owner-radio blocca-parola

Parole vietate nei titoli in tutto il bot.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio blocca-parola azione:Aggiungi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Aggiungi, togli o elenco (testo) | scegli tra: Aggiungi, Togli, Elenco |
| `parola` | no | La parola (2-60 caratteri) (testo) | da 0 a 60 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner-radio cartella

Cartella dell'owner: elenco, rilettura, anteprime.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio cartella azione:Elenco`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: Elenco, Rileggi, Anteprime on, Anteprime off |

**Quando dice di no, o avvisa:**

- Questo comando è solo per il proprietario del bot.
- La cartella dei brani non è impostata: scrivi MUSICA_CARTELLA_OWNER nel file .env e riavvia il bot.
- Nessun brano nella cartella. Metti file audio (mp3, flac, ogg, opus, wav, m4a, aac) e rileggila.
- Non sono riuscito a leggere la cartella: guarda il log del bot.

### /owner-radio fonti

Mostra lo stato delle fonti musicali (accesa, chiavi sì/no, pausa).

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio fonti`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

### /owner-radio genere

Playlist del menu /music genere.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio genere azione:Aggiungi`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Aggiungi, togli o elenco (testo) | scegli tra: Aggiungi, Togli, Elenco |
| `genere` | no | Il genere (testo) | da 0 a 30 caratteri |
| `titolo` | no | Nome della playlist (testo) | da 0 a 80 caratteri |
| `link` | no | Link https (testo) | da 0 a 300 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Nessuna playlist per genere.
- Genere o titolo non validi: 2-30 e 1-80 caratteri, lettere, numeri e punteggiatura semplice.
- Servono un titolo e un link https di una playlist o di un album di una fonte nota (e raggiungibile).

### /owner-radio list-tracks

Mostra la playlist della radio.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio list-tracks`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- La playlist della radio è vuota. Usa `/owner-radio add-track` o `/owner-radio add-local`.

### /owner-radio log

Coda del log del Lavalink locale (senza chiavi).

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio log`

**Quando dice di no, o avvisa:**

- Il file di log non è impostato: scrivi il percorso in LAVALINK_LOG_FILE.
- Non riesco a leggere il file di log di Lavalink.

### /owner-radio nodi

Mostra i nodi Lavalink di ogni bot musicale (senza password).

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio nodi`

### /owner-radio paese

Paese delle ricerche musicali (di base nessuno).

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio paese`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | no | 2 lettere (es. IT); «-» toglie il limite (testo) | da 1 a 2 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando è solo per il proprietario del bot.
- Nessun limite globale: i brani sono ascoltabili in tutto il mondo.

### /owner-radio remove-track

Rimuove una traccia dalla playlist della radio.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio remove-track track_id:10`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `track_id` | sì | ID della traccia (numero intero) |  |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner-radio riconnetti

Ricollega i nodi Lavalink caduti.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio riconnetti`

**Quando dice di no, o avvisa:**

- Aspetta un minuto tra due riconnessioni.

### /owner-radio sorgente

Accende o spegne una fonte musicale a bot acceso.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio sorgente fonte:YouTube stato:Accesa`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `fonte` | sì | La fonte (testo) | scegli tra: YouTube, SoundCloud, Bandcamp, Link diretti, Twitch, Vimeo, Spotify, Apple Music, Tidal, Deezer, Yandex Music |
| `stato` | sì | Accesa, spenta o come da ambiente (testo) | scegli tra: Accesa, Spenta, Da ambiente |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner-radio start

Entra nella radio condivisa, nel punto in cui si trova ora.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio start`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- Devi essere in un canale vocale per usare questo comando.
- La radio è già attiva su questo server. Usa `/owner-radio stop` per fermarla prima.
- La playlist della radio è vuota. Usa `/owner-radio add-track` o `/owner-radio add-local` prima.

### /owner-radio stato

Quanti player musicali stanno suonando ora.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio stato`

### /owner-radio stop

Esce dalla radio su questo server.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner-radio stop`
- **Modulo da accendere:** Music (`/admin-bot setup attiva`)

**Quando dice di no, o avvisa:**

- La radio non è attiva su questo server.
