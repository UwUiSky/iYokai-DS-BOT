<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-owner.md)

# /owner

Questi comandi sono **solo del proprietario del bot** e si vedono solo nel suo server. Quelli delicati chiedono anche un codice a 6 cifre dell'app di autenticazione (`codice`).

45 comandi · Categoria: [Proprietario del bot](Comandi-Owner.md) · Guida: [Proprietario del bot](Proprietario-del-bot.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Come sta il bot](#come-sta-il-bot)**

- [`/owner system stats`](#owner-system-stats): Statistiche globali del bot.
- [`/owner system memory-status`](#owner-system-memory-status): Consumo di RAM del processo.
- [`/owner system announce`](#owner-system-announce): Annuncio a tutti i server.
- [`/owner system leave-guild`](#owner-system-leave-guild): Il bot lascia un server.
- [`/owner system richieste-canale`](#owner-system-richieste-canale): Imposta canale richieste
- [`/owner system risposte-globali`](#owner-system-risposte-globali): Risposte globali (max 20)

**[Parti del programma](#parti-del-programma)**

- [`/owner cog reload`](#owner-cog-reload): Ricarica o aggiorna un'estensione.
- [`/owner cog load`](#owner-cog-load): Carica un'estensione.
- [`/owner cog unload`](#owner-cog-unload): Scarica un'estensione.
- [`/owner system eval`](#owner-system-eval): Esegue codice Python.
- [`/owner system shell`](#owner-system-shell): Esegue un comando shell.
- [`/owner system chiave-soccorso`](#owner-system-chiave-soccorso): Chiave di soccorso

**[Premium](#premium)**

- [`/owner premium panel`](#owner-premium-panel): Pannello dei moduli premium.
- [`/owner premium piano`](#owner-premium-piano): Limiti, prezzi e sconti
- [`/owner premium toggle`](#owner-premium-toggle): Rende premium un modulo, o no.
- [`/owner premium list`](#owner-premium-list): Premium dei moduli
- [`/owner premium grant`](#owner-premium-grant): Dà premium o crea un codice
- [`/owner premium revoke`](#owner-premium-revoke): Revoca un abbonamento
- [`/owner premium subscriptions`](#owner-premium-subscriptions): Abbonamenti attivi di un server.
- [`/owner premium status-all`](#owner-premium-status-all): Premium di ogni server
- [`/owner premium whitelist-add`](#owner-premium-whitelist-add): Aggiunge alla whitelist
- [`/owner premium whitelist-list`](#owner-premium-whitelist-list): Elenca la whitelist
- [`/owner premium whitelist-remove`](#owner-premium-whitelist-remove): Toglie dalla whitelist
- [`/owner desktop licenza`](#owner-desktop-licenza): Licenza Desktop di una persona.

**[Bloccare persone e server](#bloccare-persone-e-server)**

- [`/owner blacklist utente-add`](#owner-blacklist-utente-add): Blocca un utente dal bot.
- [`/owner blacklist utente-list`](#owner-blacklist-utente-list): Utenti bloccati.
- [`/owner blacklist utente-remove`](#owner-blacklist-utente-remove): Toglie un utente.
- [`/owner blacklist server-add`](#owner-blacklist-server-add): Blocca un server (il bot esce).
- [`/owner blacklist server-list`](#owner-blacklist-server-list): Server bloccati.
- [`/owner blacklist server-remove`](#owner-blacklist-server-remove): Toglie un server.
- [`/owner system ban-rete`](#owner-system-ban-rete): Ban di rete (con conferma)
- [`/owner rete`](#owner-rete): Blocca server che segnalano male.
- [`/owner system ban-ac`](#owner-system-ban-ac): Ban dai tornei con l'anticheat

**[Sicurezza](#sicurezza)**

- [`/owner system segnali-account`](#owner-system-segnali-account): IP e impronta di una persona
- [`/owner system storico-vpn`](#owner-system-storico-vpn): Storico dei server e IP (VPN).
- [`/owner system codice-caso`](#owner-system-codice-caso): Di chi è un codice di caso
- [`/owner immagini-trappola`](#owner-immagini-trappola): Libreria delle immagini trappola.
- [`/owner parole-odio`](#owner-parole-odio): Libreria delle parole.

**[Dati personali](#dati-personali)**

- [`/owner privacy richieste`](#owner-privacy-richieste): Richieste di cancellazione in attesa.
- [`/owner privacy approva`](#owner-privacy-approva): Esegue una cancellazione e avvisa.
- [`/owner privacy rifiuta`](#owner-privacy-rifiuta): Rifiuta una richiesta.
- [`/owner nsfw`](#owner-nsfw): Età nel bot NSFW

**[Intelligenza artificiale](#intelligenza-artificiale)**

- [`/owner ai modello`](#owner-ai-modello): Modello, fascia e tipi; tetto.
- [`/owner ai manutenzione`](#owner-ai-manutenzione): AI in manutenzione ovunque.
- [`/owner ai boss-rete`](#owner-ai-boss-rete): Pubblica o chiude il boss di rete.

## Come sta il bot

### /owner system stats

**Statistiche globali del bot.**

Quanti server, persone, comandi.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner system stats`

### /owner system memory-status

**Consumo di RAM del processo.**

Quanta memoria usa.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner system memory-status`

### /owner system announce

**Annuncio a tutti i server.**

Un annuncio in **tutti** i server.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner system announce message:Stanotte manutenzione dalle 2 alle 3 codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `message` | sì | Il testo dell'annuncio (testo) | da 1 a 4000 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner system leave-guild

**Il bot lascia un server.**

Il bot esce da un server.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner system leave-guild guild_id:123456789012345678 codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `guild_id` | sì | ID del server da cui uscire (testo) | da 1 a 25 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner system richieste-canale

**Imposta canale richieste**

Dove arrivano le proposte di nuovi comandi.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner system richieste-canale channel:#richieste`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `channel` | sì | Canale delle richieste (canale) | tipo: testo, annunci |

**Quando dice di no, o avvisa:**

- Questo comando va usato nel server principale.

### /owner system risposte-globali

**Risposte globali (max 20)**

Fino a 20 risposte automatiche, uguali ovunque. Ogni server può spegnerle.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner system risposte-globali azione:elenco`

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

## Parti del programma

### /owner cog reload

**Ricarica o aggiorna un'estensione.**

Ricarica una parte senza riavviare; può prenderla da GitHub.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner cog reload extension:cogs.fun.fun codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `extension` | no | Percorso del modulo (testo) | da 1 a 100 caratteri |
| `commit` | no | GitHub: «main» o SHA di un commit (testo) | da 4 a 40 caratteri |
| `file` | no | Un .py o uno .zip (file) |  |
| `registro` | no | Sì: ultimi aggiornamenti (sì o no) |  |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner cog load

**Carica un'estensione.**

Accende una parte.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner cog load extension:cogs.fun.fun codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `extension` | sì | Percorso del modulo (testo) | da 1 a 100 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner cog unload

**Scarica un'estensione.**

Spegne una parte.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner cog unload extension:cogs.fun.fun codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `extension` | sì | Percorso completo del modulo (testo) | da 1 a 100 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner system eval

**Esegue codice Python.**

Esegue codice Python dentro il bot. **Pericoloso**: mai incollare codice scritto da altri.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner system eval code:len(bot.guilds) codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `code` | sì | Il codice Python da eseguire (testo) | da 1 a 4000 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner system shell

**Esegue un comando shell.**

Esegue un comando sul computer dove gira il bot. **Pericoloso** allo stesso modo.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner system shell command:uptime codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `command` | sì | Il comando shell da eseguire (testo) | da 1 a 4000 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner system chiave-soccorso

**Chiave di soccorso**

Una chiave da tenere in un posto sicuro, per rientrare se perdi l'accesso. Si vede una volta sola.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner system chiave-soccorso azione:stato`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Che cosa fare con la chiave (testo) | scegli tra: crea, stato, revoca |
| `sostituisci` | no | Sì: sostituisce la chiave (sì o no) |  |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- C'è già una chiave di soccorso. Per cambiarla usa `sostituisci:sì`: la vecchia smette di valere.
- Chiave di soccorso creata. Scrivila ORA e tienila fuori da Discord (carta, cassaforte): non si può rivedere. ``` … ``` Se perdi l'account: sul server del bot lancia `python scripts/chiave_soccorso.py verifica`, poi cambia `OWNER_ID` nel `.env` a mano. Dopo 5 errori la chiave si blocca.
- Non c'è nessuna chiave di soccorso.

## Premium

### /owner premium panel

**Pannello dei moduli premium.**

Il pannello con tutti i moduli e i prezzi.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner premium panel`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner premium piano

**Limiti, prezzi e sconti**

Limiti, prezzi e sconti dei piani.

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

### /owner premium toggle

**Rende premium un modulo, o no.**

Un modulo diventa a pagamento, o torna gratis.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner premium toggle module_name:music active:True codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `module_name` | sì | Nome del modulo (testo) | da 1 a 100 caratteri |
| `active` | sì | Sì: premium; no: gratis (sì o no) |  |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner premium list

**Premium dei moduli**

Quali moduli sono a pagamento.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner premium list`

### /owner premium grant

**Dà premium o crea un codice**

Regala il premium a un server, dà posti a una persona, o crea un codice da regalare.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner premium grant module_name:tutti duration:Mensile guild_id:123456789012345678 codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `module_name` | sì | Modulo o «tutti» (testo) | da 1 a 100 caratteri |
| `duration` | sì | Mensile, annuale o permanente (testo) | scegli tra: Mensile, Annuale, Permanente |
| `guild_id` | no | ID server; vuoto: crea un codice (testo) | da 1 a 25 caratteri |
| `utente` | no | Persona a cui dare posti premium (membro) |  |
| `posti` | no | Posti (1-10); 0 li toglie tutti (numero intero) | da 0 a 10 |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner premium revoke

**Revoca un abbonamento**

Lo toglie.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner premium revoke guild_id:123456789012345678 module_name:music codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `guild_id` | sì | ID del server (testo) | da 1 a 25 caratteri |
| `module_name` | sì | Nome tecnico del modulo (testo) | da 1 a 100 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner premium subscriptions

**Abbonamenti attivi di un server.**

Gli abbonamenti di un server.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner premium subscriptions guild_id:123456789012345678`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `guild_id` | sì | ID del server (testo) | da 1 a 25 caratteri |

### /owner premium status-all

**Premium di ogni server**

Quelli di tutti.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner premium status-all`

### /owner premium whitelist-add

**Aggiunge alla whitelist**

Un server con tutto gratis.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner premium whitelist-add guild_id:123456789012345678 reason:amici codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `guild_id` | sì | ID del server da aggiungere (testo) | da 1 a 25 caratteri |
| `reason` | no | Motivo (facoltativo) (testo) | da 1 a 512 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner premium whitelist-list

**Elenca la whitelist**

Quali sono.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner premium whitelist-list`

### /owner premium whitelist-remove

**Toglie dalla whitelist**

Ne toglie uno.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner premium whitelist-remove guild_id:123456789012345678 codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `guild_id` | sì | ID del server da rimuovere (testo) | da 1 a 25 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner desktop licenza

**Licenza Desktop di una persona.**

La licenza di iYokai Desktop di una persona: stato, revoca, quanti dispositivi.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner desktop licenza azione:stato utente:@Luca`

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

## Bloccare persone e server

### /owner blacklist utente-add

**Blocca un utente dal bot.**

Quella persona non può più usare il bot, da nessuna parte.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner blacklist utente-add user_id:123456789012345678 reason:abuso codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `user_id` | sì | ID Discord dell'utente (testo) | da 1 a 25 caratteri |
| `reason` | no | Motivo (facoltativo) (testo) | da 1 a 512 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner blacklist utente-list

**Utenti bloccati.**

Chi è bloccato.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner blacklist utente-list`

### /owner blacklist utente-remove

**Toglie un utente.**

Lo sblocca.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner blacklist utente-remove user_id:123456789012345678 codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `user_id` | sì | ID Discord dell'utente (testo) | da 1 a 25 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner blacklist server-add

**Blocca un server (il bot esce).**

Il bot esce dal server e non ci torna.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner blacklist server-add guild_id:123456789012345678 codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `guild_id` | sì | ID del server (testo) | da 1 a 25 caratteri |
| `reason` | no | Motivo (facoltativo) (testo) | da 1 a 512 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner blacklist server-list

**Server bloccati.**

I server bloccati.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner blacklist server-list`

### /owner blacklist server-remove

**Toglie un server.**

Ne sblocca uno.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner blacklist server-remove guild_id:123456789012345678 codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `guild_id` | sì | ID del server (testo) | da 1 a 25 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

### /owner system ban-rete

**Ban di rete (con conferma)**

Segna una persona a vita nella rete iYokai, e avvisa i server che lo vogliono sapere. Chiede conferma.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner system ban-rete utente:@Luca motivo:raid in più server codice:123456`
- **Modulo da accendere:** Ban Globale (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | Chi bannare dalla rete (membro) |  |
| `motivo` | sì | Motivo (max 200 caratteri) (testo) | da 5 a 200 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando è solo per il proprietario del bot.
- Non si può bannare dalla rete un bot o il proprietario del bot.

### /owner rete

**Blocca server che segnalano male.**

Blocca un **server** che manda segnalazioni false.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner rete azione:Elenca`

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

### /owner system ban-ac

**Ban dai tornei con l'anticheat**

Fuori da tutti i tornei con l'anticheat, persona e PC. Con `togli` lo riammette, con `fiducia` permette a qualcuno di togliere questi ban, senza niente mostra lo storico.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner system ban-ac utente:@Luca motivo:cheat confermato codice:123456`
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

## Sicurezza

### /owner system segnali-account

**IP e impronta di una persona**

I segnali di un account, compreso l'indirizzo IP. Lo vede **solo il proprietario del bot**, in privato: mai gli admin dei server.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner system segnali-account utente:@Luca codice:123456`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | Chi (membro) |  |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando è solo per il proprietario del bot.

### /owner system storico-vpn

**Storico dei server e IP (VPN).**

In quali server è stata vista una persona con la VPN.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner system storico-vpn utente:@Luca codice:123456`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | Di chi vedere lo storico (membro) |  |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando è solo per il proprietario del bot.

### /owner system codice-caso

**Di chi è un codice di caso**

Di chi è un codice di caso: serve per le richieste delle autorità.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner system codice-caso codice:ban_12.abc234 codice_2fa:123456`
- **Modulo da accendere:** Verify (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `codice` | sì | Codice (es. ban_12.abc234) (testo) | da 3 a 40 caratteri |
| `codice_2fa` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando è solo per il proprietario del bot.

### /owner immagini-trappola

**Libreria delle immagini trappola.**

Le immagini usate per le truffe, che i server possono far riconoscere: approvare, rifiutare, aggiungere.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner immagini-trappola azione:elenca`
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

### /owner parole-odio

**Libreria delle parole.**

Le varianti delle parole d'odio che i filtri riconoscono.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner parole-odio azione:elenca`
- **Modulo da accendere:** AutoMod (`/admin-bot setup attiva`)

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare (testo) | scegli tra: elenca, approva, rifiuta, aggiungi |
| `testo` | no | La variante (testo) | da 3 a 60 caratteri |
| `lingua` | no | Lingua, es. it (testo) | da 2 a 8 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Solo il proprietario del bot può usare questo comando.

## Dati personali

### /owner privacy richieste

**Richieste di cancellazione in attesa.**

Chi ha chiesto di cancellare i propri dati.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Si scrive:** `/owner privacy richieste`

**Quando dice di no, o avvisa:**

- Nessuna richiesta in attesa.

### /owner privacy approva

**Esegue una cancellazione e avvisa.**

Li cancella e avvisa la persona.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner privacy approva richiesta:4 codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `richiesta` | sì | Il numero della richiesta (numero intero) | da 1 a 9007199254740991 |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Richiesta … non trovata o già chiusa.

### /owner privacy rifiuta

**Rifiuta una richiesta.**

Rifiuta, spiegando perché.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner privacy rifiuta richiesta:4 motivo:c'è un ban ancora attivo codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `richiesta` | sì | Il numero della richiesta (numero intero) | da 1 a 9007199254740991 |
| `motivo` | sì | Il motivo per l'utente (testo) | da 1 a 300 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Richiesta … non trovata o già chiusa.

### /owner nsfw

**Età nel bot NSFW**

Corregge l'età di una persona nel bot per adulti, o la sblocca.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner nsfw azione:Stato utente:@Luca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Stato, sblocco o correzione (testo) | scegli tra: Stato, Sblocca, Correggi |
| `utente` | sì | Persona interessata (membro) |  |
| `motivo` | no | Motivo (per sbloccare e correggere) (testo) | da 5 a 512 caratteri |
| `data` | no | Nuova data di nascita (AAAA-MM-GG) (testo) | da 10 a 10 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

## Intelligenza artificiale

### /owner ai modello

**Modello, fascia e tipi; tetto.**

Quale servizio usa il bot e quanto può scrivere.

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

### /owner ai manutenzione

**AI in manutenzione ovunque.**

Ferma l'AI ovunque, con un messaggio.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner ai manutenzione acceso:True messaggio:Torniamo tra poco codice:123456`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `acceso` | sì | Sì: l'AI si ferma; no: riparte (sì o no) |  |
| `messaggio` | no | Cosa vedranno gli utenti (testo) | da 1 a 300 caratteri |
| `codice` | no | 2FA (testo) | da 6 a 6 caratteri |

**Quando dice di no, o avvisa:**

- Questo comando è solo del proprietario del bot.

### /owner ai boss-rete

**Pubblica o chiude il boss di rete.**

Un boss che compare in tutti i server che partecipano. Senza nome lo chiude.

- **Chi:** solo il proprietario del bot
- **Dove:** nel server
- **Esempio:** `/owner ai boss-rete nome:Oni di brace codice:123456`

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
