🇬🇧 [Read this page in English](Logs.md)

# Log

Scrive in un canale quello che succede nel server, e lo conserva per cercarlo dopo.

Tutti i comandi: [Comandi dei log](Comandi-Log.md).

## Come si configura

La strada più corta:

1. Accendi **Logging semplificato** (gratis) e, se disponibile, **Logging Avanzato** con `/admin-bot setup attiva`.
2. `/admin-log crea-canali`: crea una categoria privata con un canale per ogni tipo. Oppure `/admin-log crea-forum`: un forum solo, con un post per tipo.
3. `/admin-log stato`: controlla dove va ogni cosa.
4. `/admin-log eventi`: spegni quello che non ti interessa.

Se hai già i tuoi canali usa `/admin-log canale` una volta per ogni tipo.

**Il bot deve poter:** vedere il canale, scrivere, incorporare link, allegare file; vedere il registro di controllo per dire **chi** ha fatto una cosa; gestire i webhook se li usi.

## I tipi

| Tipo | Cosa contiene | Modulo |
|---|---|---|
| Eventi del server | ingressi, uscite, ban, ruoli e soprannomi | semplificato |
| Messaggi cancellati e modificati | anche in blocco, con gli allegati ripuliti | avanzato |
| Entrate e uscite dai vocali | anche chi scollega o sposta qualcuno | avanzato |
| Canali, inviti e impostazioni | canali, ruoli, webhook, emoji, thread, server | avanzato |
| Sanzioni di moderazione | ogni caso | moderazione |

Tutti gli eventi sono accesi, tranne «microfono e audio spenti da soli», che farebbe troppo rumore.

## Su misura

| Vuoi | Comando |
|---|---|
| un evento solo in un canale suo | `/admin-log rotta` |
| scrivere tu il testo di un evento | `/admin-log formato` |
| non registrare un canale, una persona, un ruolo o un testo | `/admin-log ignora` |
| meno messaggi, raggruppati | `/admin-log webhook` |
| un forum con un post per canale o per caso | `/admin-log vista-forum` |

## Cercare dopo

- `/admin-log cerca utente`, `/admin-log cerca canale`, `/admin-log cerca ruolo`: lo storico.
- `/admin-log esporta`: tutto in un file.
- `/admin-log archivio-canale`: gli ultimi messaggi di un canale in un file, anche quelli appena cancellati.
- `/admin-log istantanea`: una pagina web privata con gli ultimi messaggi di un canale (fino a 200). Scade da sola dopo 3 giorni, al massimo 7.

## Quanto dura

| Cosa | Quanto resta |
|---|---|
| Storico degli eventi | 30 giorni; 180 con Premium |
| Testo dei messaggi dei canali registrati | 7 giorni, cifrato |
| Immagini dei messaggi cancellati | 30 giorni |
| I messaggi nel canale dei log | finché non li cancelli tu |

## Cosa non fa

- Non registra i messaggi scritti **prima** di essere acceso, né quelli di canali che non può vedere.
- Un messaggio molto vecchio, cancellato oggi, può comparire senza il testo: il bot non lo aveva più in memoria.
- Non pubblica gli allegati originali: solo copie ripulite, o una scheda con nome e peso. Un file pericoloso resta fuori.
- Non legge le conversazioni a voce.
