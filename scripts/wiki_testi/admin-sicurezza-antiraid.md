Ferma le ondate di account falsi che entrano tutti insieme. Appena acceso funziona già con valori sensati; il resto serve ad adattarlo al tuo server.

## Accendere e controllare

### enable
Accende o spegne la difesa. Crea anche il ruolo di quarantena: se non ci riesce, al bot manca «Gestire i ruoli» e te lo dice.
> /admin-sicurezza-antiraid enable enabled:True

### status
Tutte le soglie e i filtri attuali.

### alert-channel
Dove arrivano gli allarmi. Senza, potresti non accorgerti di un attacco.
> /admin-sicurezza-antiraid alert-channel channel:#sicurezza

### ping-ruoli
Fino a 3 ruoli avvisati al primo allarme.
> /admin-sicurezza-antiraid ping-ruoli ruolo_1:@Admin

## Quando è un raid

### join-rate
Quanti ingressi in quanti secondi fanno scattare l'allarme. In un server grande alza il numero, o conta solo gli account sospetti.
> /admin-sicurezza-antiraid join-rate max_joins:15 seconds:60 conta:Solo gli account sospetti

### account-age
Sotto quale età un account è sospetto. In secondi: un giorno è 86400.
> /admin-sicurezza-antiraid account-age seconds:259200

### avatar-check
Considera sospetto chi non ha una foto profilo.
> /admin-sicurezza-antiraid avatar-check enabled:True

### username-check
Considera sospetti i nomi che sembrano generati da un programma.
> /admin-sicurezza-antiraid username-check enabled:True

### segnali
Due indizi più fini: tanti account creati quasi nello stesso momento, o con nomi simili. `retroattivo` agisce anche su chi è entrato poco prima dell'allarme.
> /admin-sicurezza-antiraid segnali account_vicini:5 margine_minuti:60 nomi_simili:5 retroattivo:True

## Cosa fare durante un raid

### lockdown-action
La risposta: quarantena, verifica di Discord più severa, entrambe, espulsione o ban degli account del raid. La quarantena è la più prudente: si torna indietro.
> /admin-sicurezza-antiraid lockdown-action action:Quarantena (ruolo dedicato)

### livello
Alza la guardia in anticipo, per esempio prima di un evento. Con `al_raid` il livello sale da solo quando comincia un attacco.
> /admin-sicurezza-antiraid livello nome:Allerta ore:6 al_raid:Alto

## Filtri all'ingresso

Valgono **sempre**, anche senza raid.

### filtro-ingresso
Per ogni filtro (account giovane, bot non verificato, invito nel nome, nome vietato) scegli cosa fare. Per l'età puoi scrivere un messaggio che spieghi perché.
> /admin-sicurezza-antiraid filtro-ingresso filtro:Invito Discord nel nome azione:Kick

### nomi-vietati
La lista di nomi che non possono entrare. `*` vuol dire «qualsiasi cosa».
> /admin-sicurezza-antiraid nomi-vietati operazione:Aggiungi schema:*free*nitro*

## Dopo il raid

### elenco
Un file con tutti gli account coinvolti nelle ultime ore.
> /admin-sicurezza-antiraid elenco ore:12

### rilascia
Libera una persona presa per sbaglio e le ridà i ruoli. Se è in quarantena anche per l'anti-nuke, si libera da lì.
> /admin-sicurezza-antiraid rilascia membro:@Luca

### quarantine-hold
Se qualcuno toglie il ruolo di quarantena a mano, il bot lo rimette. Evita che un moderatore ingannato liberi un attaccante.
> /admin-sicurezza-antiraid quarantine-hold enabled:True

### segnala
Se un raid **non** è stato riconosciuto, manda i dati degli ultimi ingressi a chi gestisce il bot, così si può migliorare.
> /admin-sicurezza-antiraid segnala nota:sono entrati piano, uno al minuto
