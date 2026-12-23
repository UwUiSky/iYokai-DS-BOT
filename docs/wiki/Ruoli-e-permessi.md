🇬🇧 [Read this page in English](Roles-and-permissions.md)

# Ruoli e permessi

## I livelli

Ogni comando dello staff chiede un livello. Si ha un livello in **due modi**: con un permesso di Discord, oppure con il ruolo del bot scelto dall'admin. Ne basta uno.

| Livello | Permesso di Discord che basta | Oppure il ruolo del bot | Cosa apre |
|---|---|---|---|
| **Mod** | Mettere in timeout i membri | ruolo mod | `/mod-sanzioni`, `/mod-casi`, `/mod-canali` |
| **Ban** | Bannare i membri | ruolo ban | `/mod-ban` |
| **Admin** | Gestire il server | ruolo admin | quasi tutti gli `/admin-…` e i log |
| **Sicurezza** | Amministratore | ruolo admin | anti-raid, anti-nuke, verifica, panico |
| **Proprietario del server** | — | — | `/founder`: nessun permesso o ruolo lo sostituisce |
| **Proprietario del bot** | — | — | `/owner` e `/owner-radio`, solo nel suo server |

La scheda di ogni comando dice il livello alla voce «Chi».

## Scegliere i ruoli dello staff

`/admin-bot-config staff` mostra i ruoli e li cambia (`admin`, `mod`, `ban`). Si può fare anche con `/admin-bot setup guidato` o dal pannello.

Regole che il bot fa rispettare:

- il ruolo **admin** del bot lo sceglie solo chi su Discord è già Amministratore, perché apre anche la sicurezza;
- il ruolo **mod** lo sceglie solo chi può mettere in timeout, il ruolo **ban** solo chi può bannare: nessuno può dare ad altri un potere che non ha.

`/admin-bot-config permessi` dice il livello di un membro e da dove viene.

## Un permesso solo, per un'azione sola

Vuoi un ruolo che possa solo dare avvisi, e niente altro? `/mod-sanzioni opzioni azioni` dà a un ruolo il permesso di **una** azione di moderazione, senza farlo diventare mod.

## Chi non si può punire

- Il proprietario del server e chi ha un ruolo pari o superiore a quello di chi dà il comando.
- Chi ha un ruolo pari o superiore a quello del bot: lo impedisce Discord.
- I ruoli immuni, scelti dal proprietario con `/founder moderazione immuni`.

## Decidere dove e chi può usare i comandi

| Vuoi | Comando |
|---|---|
| spegnere un comando in tutto il server | `/admin-bot politica comando` |
| far rispondere il bot solo in certi canali, o mai in altri | `/admin-bot politica canali` |
| far ignorare un ruolo o una persona | `/admin-bot politica ignora` |
| chiedere un ruolo per usare un comando | `/admin-bot politica ruolo-richiesto` |
| vedere tutte le regole | `/admin-bot politica elenco` |
| capire perché un comando non va | `/admin-bot politica diagnosi` |

`/admin-bot` non si può spegnere: resta sempre un modo per tornare indietro. In tutto si possono scrivere 250 regole.

C'è anche il metodo di Discord: Impostazioni del server → Integrazioni → iYokai, dove si sceglie per ogni comando chi lo vede. Le due cose si sommano: deve dire di sì sia Discord sia il bot.

## I permessi che servono al bot

L'invito chiede **Amministratore**. Se non vuoi darlo, questi sono i permessi per funzione:

| Funzione | Permessi del bot |
|---|---|
| Rispondere e scrivere | Vedere il canale, Inviare messaggi, Incorporare link, Allegare file, Leggere la cronologia |
| Moderazione | Espellere, Bannare, Mettere in timeout, Gestire i messaggi, Gestire i soprannomi |
| Ruoli, quarantena, verifica | Gestire i ruoli, con il ruolo del bot sopra gli altri |
| Ticket, vocali temporanei, contatori, blocco dei canali | Gestire i canali |
| Anti-nuke e log con l'autore | Vedere il registro di controllo |
| Log e copie dei messaggi | Gestire i webhook |
| Inviti | Gestire il server |
| Musica | Connettersi e Parlare, per i **bot musicali** |
| Vocali: spostare e silenziare | Spostare, Silenziare e Assordare i membri |

## I ruoli che il bot dà alle persone

Vale per menu dei ruoli, premi dei livelli, negozio, verifica, compleanni e ruoli automatici. Il bot rifiuta un ruolo se:

- è `@everyone` o appartiene a un'integrazione;
- sta sopra al ruolo del bot, o sopra al ruolo di chi lo sta scegliendo;
- ha un permesso forte: Amministratore, Gestire server, ruoli, canali o webhook, Bannare, Espellere, Mettere in timeout, Menzionare tutti.

`/admin-ruoli diagnosi` spiega perché il bot non riesce a dare un certo ruolo.

## Ruoli creati dal bot

| Ruolo | Quando nasce | A cosa serve |
|---|---|---|
| Quarantined | quando accendi l'anti-raid o serve una quarantena | blocca scrittura, thread, reazioni e voce in ogni canale |
| Muted | al primo `/mod-sanzioni mute`, o scelto con `/mod-sanzioni opzioni muto` | silenzia anche oltre i 28 giorni del timeout |

Non dare permessi a questi ruoli e non spostarli sopra quello del bot.
