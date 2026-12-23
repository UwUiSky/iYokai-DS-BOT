🇬🇧 [Read this page in English](Backups.md)

# Backup del server

Una copia di ruoli, canali, permessi e impostazioni, da rimettere se qualcosa va storto.

Tutti i comandi: [Comandi del backup](Comandi-Backup.md).

## Fare una copia

- **A mano:** `/admin-backup salva` con un nome. Puoi aggiungere ban, membri con i loro ruoli e gli ultimi messaggi (fino a 100 per canale).
- **Da sola:** `/founder backup automatico`, ogni quante ore (da 3 a 168) e quante copie tenere (da 1 a 8). È del proprietario del server.

`/admin-backup lista` mostra le copie e cosa contengono. Si tengono fino a 10 copie a mano; quelle eliminate restano 7 giorni nel cestino (`recupera` in `/admin-backup elimina`).

Quando l'[anti-nuke](Sicurezza.md) scopre un attacco, le copie di prima vengono protette per 14 giorni: quelle nuove, fatte dopo il danno, non le cancellano.

## Rimettere una copia

1. `/admin-backup carica` e scegli la copia.
2. Scegli le parti: ruoli, canali, permessi, impostazioni, ban, messaggi.
3. Leggi il riepilogo e conferma.
4. `/admin-backup stato` mostra a che punto è, `/admin-backup annulla` lo ferma.

**Il bot deve essere amministratore**, con il suo ruolo in cima. In un server grande servono anche ore: Discord limita la velocità.

## Un server di riserva

Per non restare a piedi se il server viene cancellato:

1. Nel server vero: `/admin-backup main`, poi `/admin-backup crea`. Ricevi un codice.
2. Crea un server vuoto, invita il bot e scrivi `/admin-backup collega` con il codice.
3. Da quel momento la struttura e i messaggi nuovi vengono copiati.
4. Se il primo server si perde: `/admin-backup promuovi` in quello di riserva.

## Far rientrare le persone

Un bot non può trascinare nessuno. Chi si è **verificato dalla pagina web e ha dato il permesso** può essere riaggiunto con `/admin-backup ripristino utenti`; per gli altri resta l'invito. Come farlo si sceglie con `/admin-backup ripristino modo`.

## Altro

| Vuoi | Comando |
|---|---|
| copiare un canale o un ruolo | `/admin-backup copia canale`, `/admin-backup copia ruolo` |
| salvare e ricaricare una chat | `/admin-backup chat salva`, `/admin-backup chat carica` |
| un modello pronto | `/admin-backup modello`, `/admin-backup raccolta` |
| un file | `/admin-backup esporta`, `/admin-backup importa` |
| ban uguali in due server tuoi | `/founder backup sincronia` |
| chi può usare i backup | `/founder backup permessi` |

## La copia del proprietario del bot

Ogni notte il proprietario del bot conserva una copia **cifrata** dei dati e della struttura di ogni server. Serve se si perde tutto. Solo lui la può ripristinare: se ti serve, scrivi al supporto.

## Cosa non fa

- Non rimette gli stessi messaggi: li riscrive con nome e avatar dell'autore, ma sono messaggi nuovi.
- Non recupera boost, reazioni, inviti vecchi, né i file scaduti.
- Non rimette i ruoli sopra quello del bot.
