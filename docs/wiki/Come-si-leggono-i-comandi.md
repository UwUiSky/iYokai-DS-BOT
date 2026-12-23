🇬🇧 [Read this page in English](How-to-read-the-commands.md)

# Come si leggono i comandi

## Come si usa un comando

Scrivi `/` nel canale e scegli il comando dalla lista, oppure scrivi il nome intero. Discord mostra le opzioni: quelle obbligatorie si aprono da sole, le altre si aggiungono cliccando su «+».

I comandi sono divisi in famiglie:

| Famiglia | Per chi |
|---|---|
| `/utility`, `/level`, `/monete`, `/giochi`, `/music`, `/vocali`, `/ai`… | tutti |
| `/ticket` | chi ha un ticket e lo staff dei ticket |
| `/mod-…` | moderatori |
| `/admin-…` | chi gestisce il server |
| `/founder` | solo il proprietario del server |
| `/owner`, `/owner-radio` | solo il proprietario del bot, nel suo server |

I comandi più usati hanno anche un nome breve, per esempio `/play` e `/ban`: vedi [Menu del tasto destro e comandi brevi](Menu-tasto-destro.md).

## I nomi nella tua lingua

Discord mostra i comandi nella lingua della **tua app**. In questa metà della wiki sono scritti in **italiano**; se il tuo Discord è in inglese, usa le [pagine inglesi](Home-EN.md). I nomi in tutte le lingue sono in [docs/comandi](../comandi).

## Anche scrivendo nel canale

Molti comandi funzionano anche con un punto esclamativo e una sigla: `!p titolo` è `/music play`, `!b` è `/mod-ban ban`. L'elenco è in `/admin-bot alias elenco`; l'admin può aggiungere sigle con `/admin-bot alias aggiungi` e un secondo simbolo al posto di `!` con `/admin-bot alias prefisso`.

## Come trovarlo in questa wiki

**Categoria** (per esempio [Musica](Comandi-Musica.md)) → **gruppo** ([`/music`](Gruppo-music.md)) → **sottocategoria** ([La coda](Gruppo-music.md#la-coda)). In cima alla pagina di ogni gruppo c'è l'elenco dei suoi comandi. Tutto è elencato nell'[Indice](Indice.md).

## La scheda di un comando

Sotto il nome c'è una riga in grassetto, la stessa che vedi su Discord, poi la spiegazione: cosa succede, quando serve, a cosa stare attenti. Seguono:

| Voce | Vuol dire |
|---|---|
| **Chi** | il livello che serve. I livelli sono in [Ruoli e permessi](Ruoli-e-permessi.md). «Dipende» vuol dire che cambia secondo il ruolo o ciò che chiedi: lo spiega «Quando dice di no» |
| **Dove** | solo nel server, anche in privato, o ovunque |
| **Esempio** | un uso vero, già pronto. Al posto di `@Luca`, `#generale` e dei numeri metti i tuoi |
| **Si scrive** | per i comandi semplici: come si scrive con le sole opzioni obbligatorie |
| **Scorciatoia** | il comando breve che fa la stessa cosa |
| **Modulo da accendere** | senza quel modulo il comando risponde che è spento |
| **Opzioni** | cosa va scritto, se è obbligatorio, i limiti |
| **Quando dice di no** | le risposte possibili quando il comando non parte, o quando avvisa di qualcosa |

`…` nelle risposte è un pezzo che il bot riempie al momento, per esempio un nome o un numero.

## Come si scrivono i valori

- **Durate**: numero e lettera, per esempio `30m`, `2h`, `7d`. Le opzioni che finiscono in «minuti», «ore» o «giorni» vogliono solo il numero.
- **Sì o no**: Discord mostra `True` (sì) e `False` (no).
- **ID**: accendi la Modalità sviluppatore su Discord (Impostazioni utente → Avanzate), poi tasto destro → «Copia ID».
- **Colori**: codice esadecimale, per esempio `#C24A3A`.

## Risposte uguali per tutti i comandi

| Risposta | Cosa vuol dire | Cosa fare |
|---|---|---|
| Il modulo non è attivo | l'admin non ha acceso quella funzione | `/admin-bot setup attiva` |
| Serve un permesso o un ruolo del bot | il tuo livello non basta | [Ruoli e permessi](Ruoli-e-permessi.md) |
| Il comando è spento in questo server o in questo canale | lo ha deciso l'admin | `/admin-bot politica elenco` |
| Il server è in panico | è acceso il blocco d'emergenza: la moderazione è riservata al proprietario e ai fidati | `/admin-sicurezza panico stato` |
| Funziona solo in un server | lo hai usato in privato | usalo nel server |
| Aspetta qualche secondo | hai usato il comando troppe volte di fila | riprova |
| Qualcosa è andato storto | errore del bot | riprova; se continua, vedi [Problemi](Problemi.md) |

Per sapere perché un comando non risponde proprio a te, un admin può usare `/admin-bot politica diagnosi`.
