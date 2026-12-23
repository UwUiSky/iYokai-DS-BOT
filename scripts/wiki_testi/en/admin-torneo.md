Running a tournament from start to finish. The usual order is: `crea` → `apri` → `match genera` → `match inizia` → `match fine` → `chiudi`.

## Creating the tournament

### crea
Prepares it as a **draft**: nobody sees it yet. Times are in UTC.

### impostazioni
Microphone rule, times, for how many days to keep the recordings.

### piattaforme
What people can play from. The anticheat only exists for PC.

### documento
Rules, privacy, contracts. If you change it, whoever had accepted must accept again.

### staff
The channel for the anticheat alerts: keep it **private**.

### regola
The rule for people playing without the anticheat, such as consoles. It is shown when signing up.

### apri
Opens the sign-ups.

### elenco
All the server's tournaments.

## Participants

### iscritti
Who is in, and whether their anticheat is ready.

### ammetti
Adds by hand someone who arrived late.

### piattaforma
Corrects a participant's platform.

### codice
A code to tell the players before starting. It is shown only once.

## Matches

### match genera
Creates all the matches from the participants: round robin or knockout.

### match crea
A match by hand. Separate the teams with `|`.

### match inizia
Starts **only if** everyone has given consent. From here on the anticheat checks.

### match fine
Closes it, and the anticheat stops.

### match decidi
You write the result, with the reason: for disputes.

### classifica
Posts a leaderboard that updates by itself.

### chiudi
Ends the tournament.

## Checking the matches
Verdicts are **clues**, not convictions: always look at the match before deciding.

### match verdetti
A match's verdicts, most suspicious first.

### match visione
A link, valid for 15 minutes, to a player's recording.

### whitelist-ac
Lets a person banned from tournaments play **in your server**. The bot owner is informed, and in other servers the ban stays.

### spazio
The space (S3) where recordings are saved. You write the keys in a window; they are encrypted and can't be read again.

### variante aggiungi
For experts: also accepts another version of the program, recognized by its fingerprint.

### variante elenco
The accepted versions.

### variante togli
Removes one.
