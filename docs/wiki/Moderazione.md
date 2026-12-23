🇬🇧 [Read this page in English](Moderation.md)

# Moderazione

Avvisi, timeout, ban, storico dei casi, note, blocco dei canali e appelli.

Tutti i comandi: [Comandi di moderazione](Comandi-Moderazione.md).

## Come si configura

1. Accendi i moduli «Moderazione» con `/admin-bot setup attiva`.
2. Scegli i ruoli mod e ban con `/admin-bot-config staff`. Chi ha già i permessi di Discord non ne ha bisogno: vedi [Ruoli e permessi](Ruoli-e-permessi.md).
3. Scegli dove scrivere le sanzioni: `/admin-log canale`, tipo «Sanzioni di moderazione».
4. Apri `/mod-sanzioni opzioni imposta` e guarda le scelte: quanti giorni di messaggi cancellare al ban, durata del timeout quando non la scrivi, motivo obbligatorio, moderatore anonimo, conferma prima di punire.
5. Se vuoi dare una seconda possibilità, scegli il canale degli appelli con `/mod-ban appelli canale`.

**Il bot deve poter:** espellere, bannare, mettere in timeout, gestire ruoli, messaggi, canali e soprannomi, con il suo ruolo sopra quello dei membri.

## Le sanzioni, dalla più leggera

| Sanzione | Cosa succede | Quanto dura | Si toglie con |
|---|---|---|---|
| `/mod-sanzioni warn` | un avviso scritto, contato | finché non lo togli | `/mod-casi avvisi togli` |
| `/mod-sanzioni timeout` | non può scrivere né parlare (funzione di Discord) | al massimo 28 giorni | `/mod-sanzioni untimeout` |
| `/mod-sanzioni mute` | come il timeout, ma con un ruolo | quanto vuoi, fino a un anno o senza fine | `/mod-sanzioni unmute` |
| `/mod-sanzioni quarantena` | perde i ruoli e resta fermo | a tempo o senza fine | `/mod-sanzioni libera` |
| `/mod-sanzioni shadowban dai` | vede solo due canali dedicati | a tempo o senza fine | `/mod-sanzioni shadowban togli` |
| `/mod-ban kick` | esce dal server, può rientrare | — | — |
| `/mod-ban softban` | esce e i messaggi recenti spariscono, può rientrare | — | — |
| `/mod-ban tempban` | bannato a tempo | quella scritta | da solo, o `/mod-ban unban` |
| `/mod-ban ban` | bannato | per sempre | `/mod-ban unban` |

Prima della sanzione il bot prova ad avvisare la persona in privato. Se ha i messaggi privati chiusi, la sanzione parte lo stesso. Con `/mod-sanzioni opzioni avvisi` l'avviso può andare in un canale; con `/mod-sanzioni opzioni dm` si sceglie per ogni tipo se mandarlo.

**Tempban con isolamento:** la persona resta nel server ma vede un canale solo. Serve quando vuoi parlarle prima di decidere.

**Più persone insieme:** `/mod-sanzioni massa warn`, `/mod-sanzioni massa timeout`, `/mod-ban massa ban`, `/mod-ban massa kick`. Dopo un'ondata di account falsi: `/mod-ban massa entrati` (chi è entrato negli ultimi minuti) e `/mod-ban massa invito` (chi è entrato con un certo invito).

## I casi

Ogni sanzione diventa un **caso** con un numero. Dal numero si vede tutto e si può correggere:

- `/mod-casi caso vedi`, `/mod-casi caso storico`: leggere;
- `/mod-casi caso motivo`, `/mod-casi caso durata`: correggere;
- `/mod-casi caso prova`: allegare un'immagine, un PDF o un testo;
- `/mod-casi caso nascondi`: non conta più, ma resta;
- `/mod-casi caso elimina`: cancellare (serve il livello admin).

`/mod-casi scheda` riunisce date, casi, note e rischio di una persona, anche se è fuori dal server. È lo stesso del menu col tasto destro «Scheda moderazione».

**Casi fatti fuori dal bot.** Se un moderatore banna dal menu di Discord, il bot può creare il caso da solo: opzione `casi_esterni` di `/mod-sanzioni opzioni imposta`.

**Il rischio** (`/mod-casi rischio`) è un punteggio con i motivi scritti accanto. Aiuta a decidere, non decide e non punisce.

## Motivi pronti

Con `/mod-casi motivi aggiungi` si scrive una volta un motivo («spam», «insulti») con la sanzione consigliata. Poi:

- nel campo «motivo» di ogni comando compare come suggerimento;
- `/mod-sanzioni applica` dà direttamente la sua sanzione, dopo una conferma.

## Appelli

Scelto il canale, il messaggio privato del ban porta il bottone **Fai appello**. La persona scrive il testo (un appello ogni 24 ore), lo staff lo trova nel canale con **Accetta** e **Rifiuta**. Accettare toglie il ban e avvisa la persona.

- Decide solo chi può bannare.
- `/mod-ban appelli timeout` li accende anche per i timeout.
- Con `appello: No` in `/mod-ban ban` quel ban non si può contestare.
- Chi ha perso il messaggio può scrivere al bot in privato.

## Canali

| Vuoi | Comando |
|---|---|
| cancellare messaggi con filtri | `/mod-canali clear` (controlla fino a 1000 messaggi) |
| chiudere e riaprire un canale | `/mod-canali lock`, `/mod-canali unlock` |
| rallentare un canale o una categoria | `/mod-canali slowmode` |
| chiudere **tutto il server** | `/mod-canali blocco attiva`, poi `/mod-canali blocco togli` |
| chiudere solo alcuni canali | `/mod-canali blocco canali` |

Il blocco del server salva i permessi di prima e li rimette identici alla fine, anche se il bot si riavvia nel mezzo.

## Segnalazioni dei membri

`/utility report` e il menu «Segnala messaggio» mandano la segnalazione nel canale scelto con `/admin-bot-config canale-report`. Al massimo 5 segnalazioni ogni 10 minuti per persona.

Un membro vede le proprie sanzioni con `/utility mie-sanzioni`, se l'admin lo permette (`utente_vede_casi`). Non vede mai le note dello staff.

## Cosa non fa

- Non punisce chi ha un ruolo pari o superiore al tuo o a quello del bot, né il proprietario.
- Non cancella in blocco i messaggi più vecchi di 14 giorni in un colpo solo: Discord obbliga a toglierli uno alla volta, quindi è lento.
- Non legge i messaggi privati tra le persone.
- Il timeout non supera 28 giorni (limite di Discord): per di più usa il mute.
