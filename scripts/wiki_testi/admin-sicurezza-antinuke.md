Ferma chi distrugge il server **da dentro**: un admin impazzito, un account rubato, un bot malevolo. Conta le azioni pericolose di ognuno e, oltre la soglia, gli toglie il potere. Il ruolo del bot deve stare **in cima**, altrimenti non può fermare chi gli sta sopra.

## Accendere e controllare

### enable
Accende o spegne la difesa e prepara il ruolo di quarantena.
> /admin-sicurezza-antinuke enable enabled:True

### status
Soglie, punizione, guardie e canale degli allarmi.

### canale-allarmi
Dove arrivano gli allarmi: un canale o un forum che gli altri admin non possano cancellare facilmente.
> /admin-sicurezza-antinuke canale-allarmi channel:#allarmi

## Soglie e punizione

### limits
Per ogni tipo di azione, quante se ne possono fare in pochi secondi e in un'ora. La soglia oraria prende chi distrugge **piano** per non farsi notare.
> /admin-sicurezza-antinuke limits category:Canali max_actions:3 seconds:30 max_per_hour:10

### punish-action
Cosa succede a chi supera la soglia. `ripiego` vale se la prima scelta non basta, per esempio perché ha un ruolo sopra quello del bot.
> /admin-sicurezza-antinuke punish-action action:Quarantena: ruoli tolti, resta nel server (un bot viene espulso) ripiego:Banna

### recovery
Ricrea da solo canali e ruoli cancellati durante l'attacco. I messaggi dentro non tornano: per quelli servono i backup.
> /admin-sicurezza-antinuke recovery enabled:True

### guardie
Protezioni che scattano **al primo colpo**, senza contare: permessi pericolosi aggiunti a un ruolo, ruoli potenti dati a qualcuno, link del server cambiato, bot aggiunti da chi non è fidato.
> /admin-sicurezza-antinuke guardie permessi_ruoli:Ogni ruolo aggiunta_bot:True

## Persone e bot fidati

Il proprietario è sempre fidato. Tutti gli altri, admin compresi, sono controllati.

### trusted-add
Esenta una persona, un bot o un webhook. Meglio esentare solo da ciò che serve, con `azione` o con una sola categoria di canali.
> /admin-sicurezza-antinuke trusted-add user_id:123456789012345678 azione:Canali

### trusted-list
Chi è esentato e con quali limiti. Da rileggere ogni tanto.

### trusted-remove
Toglie la fiducia.
> /admin-sicurezza-antinuke trusted-remove user_id:123456789012345678

## Dopo un attacco

### casi
Gli attacchi fermati: chi, cosa ha fatto, cosa ha fatto il bot. Con `numero` il dettaglio.
> /admin-sicurezza-antinuke casi numero:4

### rilascia
Se era un errore: toglie la quarantena a quella persona e rimette i ruoli. Se ha più casi, si rilasciano uno per uno. I ruoli cancellati nel frattempo non possono tornare.
> /admin-sicurezza-antinuke rilascia caso:4
