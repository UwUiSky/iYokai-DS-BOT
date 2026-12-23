🇬🇧 [Read this page in English](Security-and-verification.md)

# Sicurezza e verifica

Difende il server da ondate di account falsi, da chi prova a distruggerlo e da chi si finge un altro.

Tutti i comandi: [Comandi di sicurezza](Comandi-Sicurezza.md). Serve il livello **Sicurezza**: vedi [Ruoli e permessi](Ruoli-e-permessi.md).

**Il bot deve poter:** gestire ruoli e canali, bannare, espellere, vedere il registro di controllo, con il suo ruolo **in cima** alla lista. Un attaccante con un ruolo sopra quello del bot non si può fermare.

`/admin-sicurezza score` dà un voto da 0 a 100 e dice cosa manca. Parti da lì.

## Verifica dei nuovi membri

Chi entra vede un canale solo e deve dimostrare di essere una persona.

1. Crea un canale `#verifica` visibile a tutti, e un ruolo `Verificato`.
2. Nascondi gli altri canali a `@everyone` e mostrali a `Verificato`.
3. `/admin-sicurezza-verifica setup`: scegli il metodo e il ruolo.
4. `/admin-sicurezza-verifica panel` **dentro** `#verifica`: pubblica il messaggio con il bottone.
5. Prova con un secondo account.

| Metodo | Come funziona | Note |
|---|---|---|
| Bottone | un clic, più un captcha se lo accendi | il più semplice |
| Reazione | si mette un'emoji | senza captcha: Discord non lo permette |
| Pagina web | si apre una pagina | riconosce account doppi e VPN; serve il [pannello web](Pannello-web.md) |

Il captcha è una somma o un'immagine con lettere storte. Si hanno 3 minuti e 3 tentativi.

Altre scelte:

- `/admin-sicurezza-verifica opzioni`: ruolo «non verificato» dato all'ingresso, fino a 3 ruoli extra, aspetto del captcha;
- `/admin-sicurezza-verifica tempi`: promemoria, tempo massimo, cosa fare a chi non riesce, verifica solo agli account sospetti (meno di 7 giorni o senza avatar);
- `/admin-sicurezza-verifica manuale`: verifica una persona a mano;
- `/admin-sicurezza-verifica tentativi`, `/admin-sicurezza-verifica statistiche`: controllare;
- `/admin-sicurezza-verifica whitelist-add` e `/admin-sicurezza-verifica blacklist-add`: chi passa sempre e chi mai.

**VPN e proxy.** Con la pagina web, chi arriva da una VPN o da un proxy viene fermato. Lo staff riceve un avviso con il bottone **Lascia passare**. Nessun metodo è perfetto: qualche rete aziendale può sembrare una VPN. La regola si può spegnere dal pannello.

**Account doppi.** `/admin-sicurezza alt elenco` mostra i sospetti. Il bot non banna mai per questo: decide lo staff.

## Anti-raid

Ferma molti ingressi in poco tempo.

1. `/admin-sicurezza-antiraid enable`.
2. `/admin-sicurezza-antiraid alert-channel`: dove arrivano gli allarmi.
3. `/admin-sicurezza-antiraid lockdown-action`: cosa fare agli account del raid (quarantena, livello di verifica più alto, espulsione, ban).
4. `/admin-sicurezza-antiraid status` per controllare.

Valori di partenza: raid con 10 ingressi in 60 secondi; account sospetto se ha meno di un giorno, un nome da bot o nessun avatar; risposta: quarantena. La soglia si cambia con `/admin-sicurezza-antiraid join-rate`.

**Filtri sempre attivi**, anche senza raid: `/admin-sicurezza-antiraid filtro-ingresso` (account giovane, bot non verificato, invito nel nome, nome vietato).

**Livelli di allerta** (`/admin-sicurezza-antiraid livello`): normale, allerta, alto, blocco. Più è alto, più la soglia è bassa e l'account deve essere vecchio (3, 7 o 14 giorni).

**Liberare qualcuno:** `/admin-sicurezza-antiraid rilascia` toglie la quarantena nel modo giusto e ridà i ruoli.

## Anti-nuke

Ferma chi distrugge il server da dentro: canali e ruoli cancellati, ban in massa, webhook, permessi cambiati.

1. `/admin-sicurezza-antinuke enable`.
2. `/admin-sicurezza-antinuke trusted-add`: aggiungi i bot e le persone di cui ti fidi, solo per le azioni che fanno davvero.
3. `/admin-sicurezza-antinuke punish-action`: quarantena (di base), togliere i ruoli o ban.
4. `/admin-sicurezza-antinuke status`.

| Azione | Di base scatta oltre | Attacco lento, in un'ora |
|---|---|---|
| Canali | 3 in 60 secondi | 10 |
| Ruoli | 3 in 60 secondi | 10 |
| Webhook | 3 in 60 secondi | 10 |
| Emoji e sticker | 5 in 60 secondi | 20 |
| Ban e kick | 3 in 60 secondi | 10 |
| Permessi dei canali | 5 in 60 secondi | 20 |

Le soglie si cambiano con `/admin-sicurezza-antinuke limits`. Canali e ruoli cancellati durante l'attacco vengono ricreati. `/admin-sicurezza-antinuke casi` è il registro degli attacchi.

**Guardie** (`/admin-sicurezza-antinuke guardie`), spente di base: annullano un singolo gesto pericoloso, come dare il permesso di amministratore a `@everyone` o aggiungere un bot senza essere fidati.

I messaggi di un canale ricreato non tornano. Per il resto ci sono le copie: vedi [Backup](Backup.md).

## Panico

`/admin-sicurezza panico attiva` chiude tutto in una volta: canali, inviti, livello di verifica. Durante il panico modera solo il proprietario con i fidati. `/admin-sicurezza panico togli` riapre il server com'era.

Preparalo prima con `/admin-sicurezza panico configura`: ruoli da avvisare, categorie da non toccare, sblocco automatico, partenza automatica dopo un attacco (spenta di base).

## Trappola per lo spam

Un canale dove nessuno dovrebbe scrivere. I programmi di spam scrivono ovunque e ci cascano.

1. `/admin-sicurezza spamtrap`: crea o sceglie il canale e il suo log.
2. Scrivi nel canale, ben visibile: «Non scrivere qui, verrai bannato».

Di base chi scrive viene bannato, i suoi messaggi recenti cancellati e lo staff riceve la copia. Si può scegliere kick, timeout, sola cancellazione o decisione dello staff. Chi gestisce i messaggi e i ruoli esentati non vengono toccati. Chi è stato bannato può fare appello.

## Reti tra server

Due cose separate, entrambe facoltative:

| Rete | Cosa fa | Comando |
|---|---|---|
| **Ban globale** | passa i ban della trappola tra i server che hanno aderito | `/admin-sicurezza globalban enable` |
| **Rete di protezione** | avvisa se un membro è stato sanzionato altrove; mette in timeout gli account rubati; ban a proposta o automatico | `/admin-sicurezza rete impostazioni`, `/admin-sicurezza rete ban` |

Negli avvisi non c'è mai il contenuto dei messaggi. Il nome del tuo server si vede solo se lo permetti. Un ban della rete si annulla sempre.

## Controllare i permessi

`/admin-sicurezza heatmap` mostra quali ruoli hanno permessi pericolosi e chi li ha. Quando un membro ne riceve uno, il proprietario del server viene avvisato in privato.

## Cosa non fa

- Non ferma il proprietario del server, né chi ha un ruolo sopra quello del bot.
- Non recupera i messaggi di un canale cancellato, se non c'era una copia.
- Non mostra agli admin gli indirizzi IP di nessuno: vedi [Privacy](Privacy.md).
- Non è una certezza: un gruppo piccolo e paziente può somigliare a persone normali. Per questo i segnali dubbi vanno allo staff e non diventano ban.
