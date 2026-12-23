Le regole della musica nel server.

## Impostazioni

### impostazioni
Volume massimo, durata massima di un brano, in quale vocale si può suonare, parole vietate, siti permessi, cosa fare a coda finita, dove annunciare i brani. Cambia solo ciò che scrivi.
> /admin-musica impostazioni volume_massimo:100 durata_massima:15
> /admin-musica impostazioni canale_vocale:#Musica resta_a_coda_finita:True

### riepilogo
Tutte le impostazioni in una schermata.

### canale-richieste
Un canale dove basta **scrivere il titolo** per metterlo in coda, con il lettore sempre in vista. Serve «Gestire i messaggi», così il bot lo tiene pulito.
> /admin-musica canale-richieste canale:#richieste-musica

## Effetti sonori

### suono-ruoli
Chi può usare un suono.
> /admin-musica suono-ruoli suono:quack modo:Vieta a questo ruolo ruolo:@Nuovo

### suono-condividi
Se gli altri server possono usare i vostri suoni, e i tuoi membri i loro.
> /admin-musica suono-condividi condividi:True usa_esterni:True
