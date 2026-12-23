Questi comandi sono **solo del proprietario del bot** e si vedono solo nel suo server. Quelli delicati chiedono anche un codice a 6 cifre dell'app di autenticazione (`codice`).

## Come sta il bot

### system stats
Quanti server, persone, comandi.

### system memory-status
Quanta memoria usa.

### system announce
Un annuncio in **tutti** i server.
> /owner system announce message:Stanotte manutenzione dalle 2 alle 3 codice:123456

### system leave-guild
Il bot esce da un server.
> /owner system leave-guild guild_id:123456789012345678 codice:123456

### system richieste-canale
Dove arrivano le proposte di nuovi comandi.
> /owner system richieste-canale channel:#richieste

### system risposte-globali
Fino a 20 risposte automatiche, uguali ovunque. Ogni server può spegnerle.
> /owner system risposte-globali azione:elenco

## Parti del programma

### cog reload
Ricarica una parte senza riavviare; può prenderla da GitHub.
> /owner cog reload extension:cogs.fun.fun codice:123456

### cog load
Accende una parte.
> /owner cog load extension:cogs.fun.fun codice:123456

### cog unload
Spegne una parte.
> /owner cog unload extension:cogs.fun.fun codice:123456

### system eval
Esegue codice Python dentro il bot. **Pericoloso**: mai incollare codice scritto da altri.
> /owner system eval code:len(bot.guilds) codice:123456

### system shell
Esegue un comando sul computer dove gira il bot. **Pericoloso** allo stesso modo.
> /owner system shell command:uptime codice:123456

### system chiave-soccorso
Una chiave da tenere in un posto sicuro, per rientrare se perdi l'accesso. Si vede una volta sola.
> /owner system chiave-soccorso azione:stato

## Premium

### premium panel
Il pannello con tutti i moduli e i prezzi.

### premium piano
Limiti, prezzi e sconti dei piani.

### premium toggle
Un modulo diventa a pagamento, o torna gratis.
> /owner premium toggle module_name:musica active:True codice:123456

### premium list
Quali moduli sono a pagamento.

### premium grant
Regala il premium a un server, dà posti a una persona, o crea un codice da regalare.
> /owner premium grant module_name:tutti duration:Mensile guild_id:123456789012345678 codice:123456

### premium revoke
Lo toglie.
> /owner premium revoke guild_id:123456789012345678 module_name:musica codice:123456

### premium subscriptions
Gli abbonamenti di un server.
> /owner premium subscriptions guild_id:123456789012345678

### premium status-all
Quelli di tutti.

### premium whitelist-add
Un server con tutto gratis.
> /owner premium whitelist-add guild_id:123456789012345678 reason:amici codice:123456

### premium whitelist-list
Quali sono.

### premium whitelist-remove
Ne toglie uno.
> /owner premium whitelist-remove guild_id:123456789012345678 codice:123456

### desktop licenza
La licenza di iYokai Desktop di una persona: stato, revoca, quanti dispositivi.
> /owner desktop licenza azione:stato utente:@Luca

## Bloccare persone e server

### blacklist utente-add
Quella persona non può più usare il bot, da nessuna parte.
> /owner blacklist utente-add user_id:123456789012345678 reason:abuso codice:123456

### blacklist utente-list
Chi è bloccato.

### blacklist utente-remove
Lo sblocca.
> /owner blacklist utente-remove user_id:123456789012345678 codice:123456

### blacklist server-add
Il bot esce dal server e non ci torna.
> /owner blacklist server-add guild_id:123456789012345678 codice:123456

### blacklist server-list
I server bloccati.

### blacklist server-remove
Ne sblocca uno.
> /owner blacklist server-remove guild_id:123456789012345678 codice:123456

### system ban-rete
Segna una persona a vita nella rete iYokai, e avvisa i server che lo vogliono sapere. Chiede conferma.
> /owner system ban-rete utente:@Luca motivo:raid in più server codice:123456

### rete
Blocca un **server** che manda segnalazioni false.
> /owner rete azione:Elenca

### system ban-ac
Fuori da tutti i tornei con l'anticheat, persona e PC. Con `togli` lo riammette, con `fiducia` permette a qualcuno di togliere questi ban, senza niente mostra lo storico.
> /owner system ban-ac utente:@Luca motivo:cheat confermato codice:123456

## Sicurezza

### system segnali-account
I segnali di un account, compreso l'indirizzo IP. Lo vede **solo il proprietario del bot**, in privato: mai gli admin dei server.
> /owner system segnali-account utente:@Luca codice:123456

### system storico-vpn
In quali server è stata vista una persona con la VPN.
> /owner system storico-vpn utente:@Luca codice:123456

### system codice-caso
Di chi è un codice di caso: serve per le richieste delle autorità.
> /owner system codice-caso codice:ban_12.abc234 codice_2fa:123456

### immagini-trappola
Le immagini usate per le truffe, che i server possono far riconoscere: approvare, rifiutare, aggiungere.
> /owner immagini-trappola azione:elenca

### parole-odio
Le varianti delle parole d'odio che i filtri riconoscono.
> /owner parole-odio azione:elenca

## Dati personali

### privacy richieste
Chi ha chiesto di cancellare i propri dati.

### privacy approva
Li cancella e avvisa la persona.
> /owner privacy approva richiesta:4 codice:123456

### privacy rifiuta
Rifiuta, spiegando perché.
> /owner privacy rifiuta richiesta:4 motivo:c'è un ban ancora attivo codice:123456

### nsfw
Corregge l'età di una persona nel bot per adulti, o la sblocca.
> /owner nsfw azione:Stato utente:@Luca

## Intelligenza artificiale

### ai modello
Quale servizio usa il bot e quanto può scrivere.

### ai manutenzione
Ferma l'AI ovunque, con un messaggio.
> /owner ai manutenzione acceso:True messaggio:Torniamo tra poco codice:123456

### ai boss-rete
Un boss che compare in tutti i server che partecipano. Senza nome lo chiude.
> /owner ai boss-rete nome:Oni di brace codice:123456
