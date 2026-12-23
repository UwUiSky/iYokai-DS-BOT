Dare e togliere ruoli: a uno, a tanti, da soli all'ingresso, a tempo. Il ruolo del bot deve stare **sopra** quelli che dà. I menu dove i membri scelgono da soli sono in [`/admin-ruoli-menu`](Gruppo-admin-ruoli-menu.md).

## A una persona

### dai
Fino a 3 ruoli insieme. Con `durata` tornano via da soli (al massimo 30 giorni).
> /admin-ruoli dai membro:@Luca ruolo:@Evento durata:7d

### togli
Il contrario. Anche qui, con `durata`, poi tornano.
> /admin-ruoli togli membro:@Luca ruolo:@Evento

### azzera
Le toglie **tutti** i ruoli, dopo una conferma.
> /admin-ruoli azzera membro:@Luca motivo:inattivo

## A tante persone

### massa
Dà o toglie un ruolo a tutti quelli che passano i filtri: umani o bot, chi ha o non ha un ruolo, chi è entrato in un periodo. Lavora piano per rispettare i limiti di Discord e avvisa alla fine. Può anche solo esportare l'elenco.
> /admin-ruoli massa azione:dai ruolo:@Veterano entrati_prima:2024-01-01 chi:umani

### massa-ferma
Ferma il lavoro in corso. Quello già fatto resta.

## All'ingresso

### auto aggiungi
Un ruolo per chi entra, subito o dopo un po'. Si può dare solo a chi ha (o non ha) un altro ruolo.
> /admin-ruoli auto aggiungi ruolo:@Membro ritardo_minuti:10

### auto togli
Non lo dà più ai nuovi. Chi ce l'ha lo tiene.

### auto elenco
I ruoli automatici e se la memoria dei ruoli è accesa.

### auto sincronizza
Li dà anche a chi è già nel server, una persona al secondo. L'esito arriva nel canale.

### auto ricorda
Chi esce e rientra entro i giorni scelti ritrova i suoi ruoli.
> /admin-ruoli auto ricorda attivo:True giorni:30

### auto ricorda-ruoli
Quali ruoli si ridanno e quali mai. Metti tra gli esclusi quelli dello staff.
> /admin-ruoli auto ricorda-ruoli elenco:esclusi azione:aggiungi ruolo:@Moderatore

## Da soli o in vocale

### scelta
I ruoli che i membri possono prendersi con `/utility ruolo`.
> /admin-ruoli scelta azione:aggiungi ruolo:@Notifiche

### vocale
Un ruolo a chi è in un canale vocale, tolto quando esce: per mostrargli una chat dedicata.
> /admin-ruoli vocale azione:aggiungi canale:#Sala 1 ruolo:@In vocale

## Il ruolo stesso

### crea
Un ruolo nuovo, senza permessi.
> /admin-ruoli crea nome:Artista colore:#9B4D7A separato:True

### modifica
Nome, colore, se si può menzionare, se appare separato. Non tocca i ruoli pari o sopra il tuo.
> /admin-ruoli modifica ruolo:@Artista colore:#C24A3A

### diagnosi
«Perché il bot non dà questo ruolo?» Controlla posizione, permessi e ruoli speciali, e dice come rimediare.
> /admin-ruoli diagnosi ruolo:@Artista
