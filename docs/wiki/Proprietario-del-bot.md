🇬🇧 [Read this page in English](Bot-owner.md)

# Per il proprietario del bot

I comandi di chi **gestisce** iYokai. Si vedono solo nel suo server e rispondono solo a lui.

Tutti i comandi: [Comandi del proprietario](Comandi-Owner.md). Le guide per installarlo e tenerlo aggiornato sono in [docs/guide](../guide/LEGGIMI.md).

## La sicurezza

- Rispondono solo all'account scritto in `OWNER_ID`.
- I comandi delicati chiedono anche il codice a 6 cifre dell'app di autenticazione, nel campo `codice` o `codice_2fa`: così un account Discord rubato non basta. Serve `OWNER_TOTP_SECRET` nel file `.env`; finché è vuoto quei comandi **si rifiutano**.
- Ogni uso resta nel registro.

## Ogni giorno

| Vuoi | Comando |
|---|---|
| sapere come sta il bot | `/owner system stats`, `/owner system memory-status` |
| rispondere alle richieste di cancellazione dati | `/owner privacy richieste` |
| leggere le proposte di comandi | il canale scelto con `/owner system richieste-canale` |
| dare Premium a un server | `/owner premium grant` |
| decidere quali moduli sono premium | `/owner premium panel` |
| prezzi e limiti | `/owner premium piano` |
| bloccare una persona o un server | `/owner blacklist utente-add`, `/owner blacklist server-add` |
| annunciare a tutti | `/owner system announce` |

## Le copie

Ogni notte alle 00:00 UTC il bot:

1. salva l'intero database, cifrato, sul server dove gira, e cancella le copie più vecchie di 30 giorni;
2. carica in un **forum del tuo server** un post per ogni server, con i suoi dati e la sua struttura, cifrati.

Il forum lo crea il bot da solo nel server di `MAIN_GUILD_ID`. Servono la **Comunità** accesa in quel server e «Gestire i canali» al bot. Per ripristinare un server premi il bottone sotto la sua copia: funziona solo per te.

**Tieni al sicuro, fuori dal server:** il file `.env` e la chiave delle copie. Senza la chiave le copie non si aprono, e nessuno la può recuperare.

## Aggiornare

`/owner cog reload` ricarica una parte senza riavviare. Per un aggiornamento vero segui la [guida](../guide/LEGGIMI.md).

## Emergenze

| Succede | Cosa fare |
|---|---|
| una funzione dà problemi | `/owner cog unload` |
| l'AI risponde male ovunque | `/owner ai manutenzione` |
| una persona è pericolosa per tutti | `/owner system ban-rete` |
| un server abusa delle segnalazioni | `/owner rete` |
| hai perso l'account Discord | la chiave di `/owner system chiave-soccorso`, creata **prima** e scritta su carta |

## La musica

`/owner-radio cartella` rilegge la cartella di brani tuoi. I bot musicali si configurano nel file `.env`.
