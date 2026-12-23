🇬🇧 [Read this page in English](Getting-started.md)

# Primi passi

Questa pagina porta un server da zero a configurato. Servono circa dieci minuti. Tutto quello che si fa con i comandi si può fare anche dal [pannello web](Pannello-web.md).

## 1. Aggiungi il bot

1. Apri il link d'invito (lo dà `/utility info`, oppure il proprietario del bot).
2. Scegli il server e lascia il permesso **Amministratore**. Moderazione, sicurezza e backup toccano quasi tutto il server: con meno permessi alcune funzioni si fermano e lo dicono.
3. Facoltativo: aggiungi **iYokai Mod**, un secondo bot che scrive i log e continua a proteggere il server. Chiede solo i permessi che usa.

## 2. Metti il ruolo del bot in alto

Impostazioni del server → Ruoli → trascina il ruolo **iYokai** sopra tutti i ruoli che il bot deve dare, togliere o punire.

Discord non lascia a nessun bot toccare un ruolo, o un membro, che sta sopra al suo. È la causa più comune di «il bot non riesce a dare il ruolo».

## 3. Fai il setup guidato

Scrivi `/admin-bot setup guidato`. Ti chiede, un passo alla volta:

1. il ruolo **admin**, il ruolo **mod** e il ruolo **ban** del bot (chi può usare i comandi dello staff, vedi [Ruoli e permessi](Ruoli-e-permessi.md));
2. il prefisso per i comandi scritti, se ne vuoi uno oltre a `!`;
3. quali moduli accendere, categoria per categoria.

Alla fine vedi il riepilogo: niente viene salvato finché non confermi. Lo stesso comando serve dopo per cambiare le scelte.

Per accendere o spegnere un modulo solo basta `/admin-bot setup attiva`.

## 4. Scegli i canali che servono

Quasi ogni modulo vuole sapere **dove scrivere**. I primi tre da fare:

| Cosa | Comando |
|---|---|
| Log del server | `/admin-log crea-canali` crea da solo una categoria privata con un canale per tipo |
| Segnalazioni dei membri | `/admin-bot-config canale-report` |
| Benvenuto | `/admin-benvenuto messaggio` |

L'elenco completo è in [Canali](Canali.md).

## 5. Proteggi il server

In quest'ordine, dal più importante:

1. `/admin-sicurezza-antinuke enable`: ferma chi cancella canali e ruoli in massa.
2. `/admin-sicurezza-antiraid enable`: ferma le ondate di account falsi.
3. `/admin-sicurezza-verifica setup`: chi entra deve dimostrare di essere una persona.
4. `/founder backup automatico`: una copia della struttura ogni tante ore.
5. `/admin-sicurezza score`: dà un voto alla sicurezza del server e dice cosa manca.

Spiegazione passo passo in [Sicurezza e verifica](Sicurezza.md) e [Backup](Backup.md).

## 6. Accendi il resto

[Ticket](Ticket.md), [Livelli](Livelli-ed-economia.md), [Musica](Musica.md), [Vocali temporanei](Vocali-temporanei.md), [Ruoli](Ruoli.md), [Avvisi](Avvisi.md): ogni guida ha la sezione «Come si configura».

## Cambiare idea

| Vuoi | Comando |
|---|---|
| vedere chi ha cambiato cosa | `/admin-bot-config history` |
| tornare al valore di prima | `/admin-bot-config rollback` |
| salvare la configurazione in un file | `/admin-bot-config export` |
| copiarla in un altro server | `/admin-bot-config import` |
| ricominciare da zero | `/admin-bot-config reset` |

`reset` azzera la configurazione. Se chiedi di cancellare **anche i dati** (livelli, monete, casi…), la cancellazione avviene dopo 30 giorni e fino ad allora si può annullare con lo stesso comando.

## Cosa il bot non fa da solo

- Non accende moduli che non hai scelto.
- Non sceglie i ruoli dello staff: li scegli tu.
- Non dà ruoli con permessi forti (amministratore, gestire il server, bannare…) dai menu o come premio, nemmeno se glielo chiedi: sarebbe una porta aperta.
