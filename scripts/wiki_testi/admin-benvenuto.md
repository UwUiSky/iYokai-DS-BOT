Il primo e l'ultimo messaggio: chi entra, chi esce, chi potenzia il server.

## Benvenuto

Nel testo puoi usare `{user}` (menzione), `{username}` (nome), `{server}` e `{membercount}` (quanti siete).

### messaggio
Lo accende, sceglie canale e testo. `dm:True` manda anche un messaggio privato.
> /admin-benvenuto messaggio enabled:True channel:#benvenuto message:Ciao {user}! Siamo in {membercount}.

### immagine
Aggiunge un'immagine con foto e nome di chi entra: quattro modelli pronti o uno sfondo tuo.
> /admin-benvenuto immagine attiva:True modello:scuro titolo:Benvenuto nella tana

### immagini
Fino a 10 immagini tue: a ogni ingresso ne esce una a caso.
> /admin-benvenuto immagini azione:aggiungi allegato:(file)

### embed
Usa un embed già salvato al posto del testo semplice. `togli` torna al testo.
> /admin-benvenuto embed dove:benvenuto nome:regole

### extra
Apre un menu: testo del privato, più versioni del benvenuto, reazioni, messaggio quando qualcuno viene bannato.

### anteprima
Fa vedere il risultato **solo a te**, prima di usarlo davvero.
> /admin-benvenuto anteprima kind:Welcome

## Altri messaggi

### addio
Quando qualcuno esce.
> /admin-benvenuto addio enabled:True channel:#benvenuto message:{username} ci ha lasciati.

### boost
Un grazie a chi potenzia il server.
> /admin-benvenuto boost enabled:True channel:#generale message:Grazie {user} per il boost!

### avviso-topic
Avvisa quando cambia l'argomento di un canale. Solo per i canali che vedono tutti. Senza canale si spegne.
> /admin-benvenuto avviso-topic canale:#novita
