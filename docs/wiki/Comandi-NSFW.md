<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

# Comandi: iYokai NSFW

8 comandi. Come si configura e si usa: [iYokai NSFW](NSFW.md). Come leggere le schede: [Come si leggono i comandi](Come-si-leggono-i-comandi.md).

| Comando | Cosa fa |
|---|---|
| [`/nsfw cerca`](#nsfw-cerca) | Pubblica qui un contenuto con un tag permesso dal server. |
| [`/nsfw-admin attiva`](#nsfw-admin-attiva) | Accende o spegne l'istanza NSFW in questo server. |
| [`/nsfw-admin autopost`](#nsfw-admin-autopost) | Pubblica da solo in un canale vietato ai minori. |
| [`/nsfw-admin autopost-ferma`](#nsfw-admin-autopost-ferma) | Ferma la pubblicazione automatica (vuoto: tutte). |
| [`/nsfw-admin segnala-minorenne`](#nsfw-admin-segnala-minorenne) | Segnala un account come minorenne: nel bot NSFW è bloccato subito. |
| [`/nsfw-admin stato`](#nsfw-admin-stato) | Mostra le impostazioni NSFW del server. |
| [`/nsfw-admin tag-aggiungi`](#nsfw-admin-tag-aggiungi) | Aggiunge un tag alla lista permessa del server. |
| [`/nsfw-admin tag-togli`](#nsfw-admin-tag-togli) | Toglie un tag dalla lista permessa del server. |

### /nsfw cerca

Pubblica qui un contenuto con un tag permesso dal server.

- **Chi:** tutti
- **Dove:** nei canali vietati ai minori
- **Si scrive:** `/nsfw cerca tag:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tag` | sì | Un tag della lista permessa del server (testo) | da 2 a 32 caratteri |

### /nsfw-admin attiva

Accende o spegne l'istanza NSFW in questo server.

- **Chi:** tutti
- **Dove:** nei canali vietati ai minori
- **Si scrive:** `/nsfw-admin attiva accesa:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `accesa` | sì | Accesa o spenta (sì o no) |  |
| `conferma` | no | Confermo le regole sui contenuti per adulti (sì o no) |  |

**Quando dice di no, o avvisa:**

- … Ripeti il comando con `conferma: True`.

### /nsfw-admin autopost

Pubblica da solo in un canale vietato ai minori.

- **Chi:** tutti
- **Dove:** nei canali vietati ai minori
- **Si scrive:** `/nsfw-admin autopost canale:#canale`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Canale vietato ai minori (canale) | tipo: testo, annunci |
| `tag` | no | Tag della lista permessa (vuoto: uno a caso) (testo) | da 2 a 32 caratteri |
| `minuti` | no | Ogni quanti minuti (numero intero) | da 30 a 1440 |

### /nsfw-admin autopost-ferma

Ferma la pubblicazione automatica (vuoto: tutte).

- **Chi:** tutti
- **Dove:** nei canali vietati ai minori
- **Si scrive:** `/nsfw-admin autopost-ferma`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Il canale da fermare; vuoto per fermarle tutte (canale) | tipo: testo, annunci |

### /nsfw-admin segnala-minorenne

Segnala un account come minorenne: nel bot NSFW è bloccato subito.

- **Chi:** chi dicono le risposte qui sotto
- **Dove:** nei canali vietati ai minori
- **Si scrive:** `/nsfw-admin segnala-minorenne utente:@utente motivo:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | Il membro da segnalare (membro) |  |
| `motivo` | sì | Perché lo ritieni minorenne (fino a 512 caratteri) (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- Serve il permesso «Gestisci server».
- Un bot non ha un'età da dichiarare.

### /nsfw-admin stato

Mostra le impostazioni NSFW del server.

- **Chi:** tutti
- **Dove:** nei canali vietati ai minori
- **Si scrive:** `/nsfw-admin stato`

### /nsfw-admin tag-aggiungi

Aggiunge un tag alla lista permessa del server.

- **Chi:** tutti
- **Dove:** nei canali vietati ai minori
- **Si scrive:** `/nsfw-admin tag-aggiungi tag:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tag` | sì | Il tag da permettere (2-32 caratteri) (testo) | da 2 a 32 caratteri |

### /nsfw-admin tag-togli

Toglie un tag dalla lista permessa del server.

- **Chi:** tutti
- **Dove:** nei canali vietati ai minori
- **Si scrive:** `/nsfw-admin tag-togli tag:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tag` | sì | Il tag da togliere (testo) | da 2 a 32 caratteri |
