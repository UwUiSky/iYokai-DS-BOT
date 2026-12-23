Il registro di ciò che succede: messaggi cancellati, ruoli cambiati, ingressi, sanzioni. Serve a capire **chi ha fatto cosa**. Il canale deve vederlo solo lo staff.

## Dove arrivano i log

### crea-canali
La via più rapida: crea una categoria privata con un canale per ogni tipo.

### crea-forum
Come sopra, ma in un solo forum con un post per tipo: più ordinato se hai pochi canali liberi.

### canale
Sceglie a mano un canale o un forum per un tipo di log.
> /admin-log canale channel:#log-messaggi tipo:Messaggi cancellati e modificati

### rotta
Sposta **un solo evento** in un canale suo, lasciando gli altri dove sono.
> /admin-log rotta evento:Ban e sban canale:#ban

### vista-forum
In più rispetto ai log normali, un forum con un post per ogni canale o per ogni caso di moderazione: tutta la storia di una cosa in un posto solo.
> /admin-log vista-forum dimensione:Un post per caso di moderazione forum:#storie

### stato
Dove va ogni tipo di log e se il bot riesce a scriverci.

## Cosa registrare

### eventi
Apre un pannello dove accendere o spegnere ogni singolo evento.

### ignora
Canali, persone o ruoli che non vanno registrati, o messaggi che iniziano in un certo modo (per esempio i comandi di un altro bot).
> /admin-log ignora azione:Aggiungi canale:#comandi-bot

### formato
Riscrive il testo di un evento con segnaposto come `{utente}`, `{canale}`, `{data}`. Senza testo torna quello di base.
> /admin-log formato evento:Ingressi nel server testo:{utente} è entrato {data} data:Relativa (3 ore fa)

### webhook
I log escono raggruppati, più in fretta e con meno messaggi. Utile nei server molto attivi. Spegnerlo cancella i webhook creati.
> /admin-log webhook attivo:True

## Cercare nel passato

### cerca utente
Cosa è successo a una persona, o per mano sua.
> /admin-log cerca utente member:@Luca giorni:7

### cerca canale
La storia di un canale.
> /admin-log cerca canale channel:#generale limit:25

### cerca ruolo
Chi l'ha dato, tolto o modificato.
> /admin-log cerca ruolo ruolo:@Moderatore

### esporta
Tutto lo storico in un file JSON. Se è enorme si ferma e dice da che punto manca.

## Salvare una conversazione

### archivio-canale
Un file con gli ultimi messaggi di un canale, **anche quelli appena cancellati** che il bot ricorda ancora.
> /admin-log archivio-canale canale:#generale messaggi:500

### istantanea
Mette i messaggi di un canale in una pagina web privata che scade da sola, al massimo dopo 7 giorni. Scegli chi può aprirla. Serve il pannello web.
> /admin-log istantanea azione:Crea canale:#generale messaggi:100 giorni:3
