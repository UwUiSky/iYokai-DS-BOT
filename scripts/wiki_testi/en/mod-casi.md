The staff's memory: every sanction has a number, a reason and an author. From here you read the history, fix a mistake, add evidence and notes. The person concerned never sees the notes.

## Getting to know a person

### scheda
Everything on one screen: when the account was created, when they joined, cases, notes and risk. It also works with the ID of someone who has left. It is the same as the "Moderation card" right-click menu.

### rischio
A score with the reasons written next to it (new account, recent warnings…). **It only helps you decide**: the bot never punishes anyone because of the score.

### nomi
The names and nicknames used in the last 90 days. You must have turned it on first with `/mod-sanzioni opzioni memoria nomi:True`.

### membri
Searches the members with several filters together: name, role, in voice or not, bot, join date, account age. With `esporta:True` it also gives you a CSV file.

### invito
Before clicking a suspicious invite link, look here: it says which server it leads to, which channel, and who created it.

## Cases

### caso vedi
Everything about a case: who, to whom, when, why, how long, evidence.

### caso storico
All the cases of a person, newest first, or just one type.

### caso attive
The sanctions still running, with their end time: tempbans, timeouts, mutes and channels locked for a while.

### caso motivo
Corrects the reason. Useful when you had to act quickly and want to write it properly afterwards.

### caso durata
Makes a tempban, timeout or mute **still running** longer or shorter. The new duration starts now.

### caso prova
Attaches an image, a PDF or a TXT (up to 10 MB, 5 per case at most). Without a file it shows the evidence already there; PDFs and TXTs can only be downloaded from the web panel.

### caso chat
The last messages in the channel at the time of the sanction, as a file only you can see. It works if the chat record was on (`/mod-sanzioni opzioni memoria`).

### caso registra
Writes a case **without doing anything** to the person: for sanctions given by voice, with another bot, or before you had iYokai. With `a_nome_di` you credit it to the moderator who decided it.

### caso nascondi
The case stays, but no longer counts in warnings and rankings. With `nascosto:False` it counts again. It is the right choice for a mistake, better than deleting it.

### caso elimina
Deletes the case forever.

### caso esporta
A text file with a person's cases and notes, for example to discuss them among staff.

### caso classifica-staff
How many actions each moderator has taken over 7, 30 and 90 days. With `moderatore` you see one person in detail.

### carico
How the work is spread across the staff and which shifts would help, based on the last days. Only administrators see it, and it is not a ranking.

## Accumulated warnings

### avvisi elenco
All the warnings that still count, for the whole server, page by page.

### avvisi classifica
Who has the most. Useful to see where to step in.

### avvisi togli
Removes just one, by case number.

### avvisi azzera
Removes all of one person's: to start fresh after a good period.

### avvisi azzera-tutti
Removes those of the **whole server**. For safety you must write how many there are now: the number is in `/mod-casi avvisi elenco`.

## Staff notes
Private jottings: "we talked about it, all calm", "careful, alt account of…".

### nota aggiungi
Writes a note, with a file if you like.

### nota elenca
A person's notes, each with its number.

### nota modifica
Changes the text of a note, using the number from the list.

### nota rimuovi
Removes one note.

### nota svuota
Removes all the notes about that person.

## Ready-made reasons
You write them once and they appear as suggestions in the "reason" field of every command. Each reason can suggest its own sanction, to give with `/mod-sanzioni applica`.

### motivi aggiungi
A short name, the full text, how serious it is and, if you want, the recommended sanction.

### motivi modifica
Changes only the parts you write; the rest stays.

### motivi elenco
All the server's ready-made reasons, with the sanction they suggest.

### motivi togli
Removes it from the suggestions. Cases already written with that reason don't change.
