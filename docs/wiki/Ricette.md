🇬🇧 [Read this page in English](Recipes.md)

# Ricette: server già pronti

Copia i comandi nell'ordine. Prima di tutto fai i passi 1, 2 e 3 di [Primi passi](Primi-passi.md): bot invitato, ruolo in alto, setup guidato. Ogni ricetta si può mescolare con le altre.

## Il minimo per ogni server

| Passo | Comando | A cosa serve |
|---|---|---|
| 1 | `/admin-log crea-canali` | sapere cosa succede |
| 2 | `/admin-sicurezza-antinuke enable` | fermare chi distrugge il server |
| 3 | `/admin-sicurezza-antiraid enable` | fermare le ondate di account |
| 4 | `/admin-automod-filtri phishing` | cancellare i link truffa |
| 5 | `/founder backup automatico` | una copia ogni tante ore |
| 6 | `/admin-sicurezza score` | il voto, e cosa manca |

## Un piccolo server di amici

1. Moduli: **Fun**, **Livelli & Economia**, **Music**, **Vocali temporanei**.
2. `/admin-vocali crea`: stanze che nascono da sole.
3. `/admin-moduli compleanni canale`: gli auguri.
4. `/admin-moduli starboard imposta`: i messaggi più belli in un canale.
5. `/admin-giochi conteggio canale`: contare tutti insieme.

Niente verifica e pochi filtri: vi conoscete già.

## Una community di gioco

1. `/admin-sicurezza-verifica setup`, poi `/admin-sicurezza-verifica panel`: chi entra dimostra di essere una persona.
2. `/admin-ruoli-menu guidata`: ognuno sceglie i suoi giochi e la piattaforma.
3. `/admin-vocali crea` e `/admin-vocali piattaforme`: una stanza per squadra, con PC, Console o Mobile in vista.
4. `/admin-livelli premi aggiungi`: ruoli a chi è più attivo.
5. `/admin-ticket-pannelli modello`, poi `/admin-ticket-pannelli pubblica`: le richieste di aiuto non si perdono.
6. `/utility-server eventi crea`: le serate, con posti e lista d'attesa.

## Uno streamer

1. `/admin-alert piattaforme twitch` (o `/admin-alert piattaforme kick`, `/admin-alert piattaforme youtube-live`): l'avviso quando sei in diretta.
2. `/admin-alert piattaforme opzioni`: il ruolo da avvisare e il bottone «Guarda».
3. `/admin-ruoli-menu modello`: un menu per chi vuole le notifiche. Così non disturbi tutti con `@everyone`.
4. `/admin-alert youtube`: anche i video nuovi.
5. `/admin-inviti crea` con un'etichetta per ogni social: scopri da dove arriva la gente.
6. `/admin-giveaway guidato`: i premi.

## Un server che organizza tornei

1. `/admin-torneo crea`, `/admin-torneo documento` e `/admin-torneo staff`.
2. `/admin-torneo apri`: i giocatori usano `/torneo iscriviti`.
3. `/admin-torneo match genera`: le partite si creano da sole.
4. `/admin-torneo classifica`: sempre aggiornata.
5. `/admin-ticket-pannelli crea`: un pannello solo per le contestazioni.

Tutto il resto in [Tornei e anticheat](Tornei-e-anticheat.md).

## Un server di assistenza

1. `/admin-ticket-pannelli modello`: parte già con domande, motivi e risposte.
2. `/admin-ticket archivio`: una copia di ogni ticket chiuso.
3. `/admin-messaggi-tag crea`: risposte pronte alle domande di sempre.
4. `/admin-messaggi fissi imposta`: le istruzioni restano sempre in fondo al canale.
5. Facoltativo: `/admin-ai conoscenza aggiungi` e `/admin-ai staff prima-risposta`.

## Quando il server è cresciuto

- `/admin-bot politica diagnosi`: capire perché qualcuno non può usare un comando.
- `/admin-automod calore`: punti che calano col tempo, invece di punire al primo errore.
- `/admin-backup main`: un secondo server di riserva, vedi [Backup](Backup.md).
- `/admin-bot-config export`: una copia di tutte le impostazioni.
