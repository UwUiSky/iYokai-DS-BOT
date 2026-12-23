Le **tue** playlist, che ti seguono in ogni server, e quelle del server, uguali per tutti.

## Creare e ascoltare

### salva
Salva la coda di adesso, o una playlist da un link. Se il nome esiste già la sostituisce.
> /music-playlist salva nome:studio
> /music-playlist salva nome:studio link:https://open.spotify.com/playlist/…

### crea
Una playlist vuota, da riempire.
> /music-playlist crea nome:studio

### carica
La mette in coda.
> /music-playlist carica nome:studio

### elenco
Le tue playlist, o i brani di una con il loro numero.
> /music-playlist elenco nome:studio

## Modificare

### aggiungi
Un brano, o tutto un link. I doppioni si saltano.
> /music-playlist aggiungi nome:studio brano:shiki no uta

### togli
Toglie il brano con quel numero.
> /music-playlist togli nome:studio posizione:4

### aggiorna
Rilegge il link da cui l'avevi salvata: se la playlist originale è cambiata, cambia anche la tua.
> /music-playlist aggiorna nome:studio

### rinomina
Cambia nome.
> /music-playlist rinomina nome:studio nuovo:concentrazione

### elimina
La cancella.
> /music-playlist elimina nome:studio

## Condividere

### condividi
Un codice di 8 caratteri: chi lo scrive in `ricevi` ne ha una **copia**. Il codice si può cambiare o togliere.
> /music-playlist condividi nome:studio

### ricevi
Salva la copia di una playlist condivisa.
> /music-playlist ricevi codice:AB12CD34

### collabora
Qualcuno può modificare la **stessa** playlist con te. Senza utente mostra chi può.
> /music-playlist collabora nome:studio utente:@Sara

### esporta
La scarica come file, da tenere al sicuro.
> /music-playlist esporta nome:studio

### importa
Ricarica il file.
> /music-playlist importa file:(file) nome:studio

## Playlist del server

### server-elenco
Quelle disponibili per tutti.

### server-carica
La mette in coda.
> /music-playlist server-carica nome:serata

### server-salva
Salva la coda come playlist del server. Serve «Gestire il server».
> /music-playlist server-salva nome:serata

### server-elimina
La cancella. Serve «Gestire il server».
> /music-playlist server-elimina nome:serata
