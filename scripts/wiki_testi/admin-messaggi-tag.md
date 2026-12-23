I **tag** sono i comandi personalizzati del server: scrivi `regole`, il bot risponde col testo che hai scelto. Si usano con `/utility-server tag usa` o con `!nome` in chat.

## Creare e cambiare

### crea
Un comando nuovo. Può anche dare o togliere un ruolo a chi lo usa.
> /admin-messaggi-tag crea nome:regole testo:Ciao {user}, le regole sono in #regole
> /admin-messaggi-tag crea nome:notifiche testo:Fatto! ruolo:@Notifiche azione:alterna

### modifica
Cambia testo, ruolo o pausa.
> /admin-messaggi-tag modifica nome:regole testo:Leggi #regole prima di scrivere

### elenco
Tutti i tag del server.

### info
Chi l'ha fatto, quante volte è stato usato, il testo.
> /admin-messaggi-tag info nome:regole grezzo:True

### elimina
Lo cancella.
> /admin-messaggi-tag elimina nome:regole

## Rendere un tag più ricco

### risposte
Fino a 5 risposte diverse: ne esce una a caso, le più «pesanti» più spesso.
> /admin-messaggi-tag risposte nome:saluto

### azioni
Fino a 3 azioni: dare o togliere un ruolo, mandare un messaggio, mettere una reazione. **Mai** ban, espulsioni o altro di moderazione.
> /admin-messaggi-tag azioni nome:saluto operazione:aggiungi tipo:reazione emoji:👋

### alias
Altri nomi per lo stesso tag, fino a 3.
> /admin-messaggi-tag alias nome:regole azione:aggiungi alias:rules

### opzioni
Dove risponde, chi serve per usarlo, se cancellare il messaggio di chi lo chiama, dopo quanto sparisce la risposta. Cambia solo ciò che scrivi.
> /admin-messaggi-tag opzioni nome:regole permesso:serve: gestire i messaggi

## Chi può usarli e dove

### divieti
Vieta un tag a un ruolo, un canale o una persona. Senza scegliere niente mostra i divieti.
> /admin-messaggi-tag divieti nome:regole canale:#generale

### gruppi
Una regola per tanti tag insieme: «quelli dei giochi solo in #giochi».
> /admin-messaggi-tag gruppi azione:imposta o cambia gruppo:giochi canale:#giochi

### creatori
Un ruolo che può crearsi tag propri, senza essere staff.
> /admin-messaggi-tag creatori ruolo:@Fedelissimo

### prefisso
Un simbolo in più oltre a `!`.
> /admin-messaggi-tag prefisso simbolo://

## Tanti tag insieme

### sostituisci
Cambia una parola in tutti i tag. Prima mostra dove, poi chiede conferma.
> /admin-messaggi-tag sostituisci da:vecchio-sito.it a:nuovo-sito.it

### esporta
Li mette in un file, o in un codice da dare a un altro server.
> /admin-messaggi-tag esporta formato:codice (vale 7 giorni)

### importa
Li prende da un codice o da un file. Quelli con un nome già usato si saltano.
> /admin-messaggi-tag importa codice:AB12CD34
