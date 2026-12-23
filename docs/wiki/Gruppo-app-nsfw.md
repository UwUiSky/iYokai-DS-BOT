<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-iYokai-NSFW.md)

# iYokai NSFW

Il bot per **adulti**, separato da quello principale. Funziona solo nei canali con limite d'età e solo per i maggiorenni. Alcuni contenuti sono **vietati sempre**, e nessuno può sbloccarli.

8 comandi · Categoria: [iYokai NSFW](Comandi-NSFW.md) · Guida: [NSFW](NSFW.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Per i membri](#per-i-membri)**

- [`/nsfw cerca`](#nsfw-cerca): Pubblica qui un contenuto con un tag permesso dal server.

**[Per lo staff](#per-lo-staff)**

- [`/nsfw-admin attiva`](#nsfw-admin-attiva): Accende o spegne l'istanza NSFW in questo server.
- [`/nsfw-admin stato`](#nsfw-admin-stato): Mostra le impostazioni NSFW del server.
- [`/nsfw-admin tag-aggiungi`](#nsfw-admin-tag-aggiungi): Aggiunge un tag alla lista permessa del server.
- [`/nsfw-admin tag-togli`](#nsfw-admin-tag-togli): Toglie un tag dalla lista permessa del server.
- [`/nsfw-admin autopost`](#nsfw-admin-autopost): Pubblica da solo in un canale vietato ai minori.
- [`/nsfw-admin autopost-ferma`](#nsfw-admin-autopost-ferma): Ferma la pubblicazione automatica (vuoto: tutte).
- [`/nsfw-admin segnala-minorenne`](#nsfw-admin-segnala-minorenne): Segnala un account come minorenne: nel bot NSFW è bloccato subito.

## Per i membri

### /nsfw cerca

**Pubblica qui un contenuto con un tag permesso dal server.**

Pubblica un contenuto con uno dei tag permessi dal server.

- **Chi:** tutti
- **Dove:** nei canali vietati ai minori
- **Si scrive:** `/nsfw cerca tag:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tag` | sì | Un tag della lista permessa del server (testo) | da 2 a 32 caratteri |

## Per lo staff

Serve «Gestire il server».

### /nsfw-admin attiva

**Accende o spegne l'istanza NSFW in questo server.**

Accende o spegne tutto.

- **Chi:** tutti
- **Dove:** nei canali vietati ai minori
- **Esempio:** `/nsfw-admin attiva accesa:True conferma:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `accesa` | sì | Accesa o spenta (sì o no) |  |
| `conferma` | no | Confermo le regole sui contenuti per adulti (sì o no) |  |

**Quando dice di no, o avvisa:**

- … Ripeti il comando con `conferma: True`.

### /nsfw-admin stato

**Mostra le impostazioni NSFW del server.**

Le impostazioni di adesso.

- **Chi:** tutti
- **Dove:** nei canali vietati ai minori
- **Si scrive:** `/nsfw-admin stato`

### /nsfw-admin tag-aggiungi

**Aggiunge un tag alla lista permessa del server.**

Permette un tag. Quelli della lista vietata vengono rifiutati.

- **Chi:** tutti
- **Dove:** nei canali vietati ai minori
- **Si scrive:** `/nsfw-admin tag-aggiungi tag:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tag` | sì | Il tag da permettere (2-32 caratteri) (testo) | da 2 a 32 caratteri |

### /nsfw-admin tag-togli

**Toglie un tag dalla lista permessa del server.**

Lo toglie.

- **Chi:** tutti
- **Dove:** nei canali vietati ai minori
- **Si scrive:** `/nsfw-admin tag-togli tag:testo`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `tag` | sì | Il tag da togliere (testo) | da 2 a 32 caratteri |

### /nsfw-admin autopost

**Pubblica da solo in un canale vietato ai minori.**

Pubblica da solo, ogni tanti minuti, in un canale con limite d'età.

- **Chi:** tutti
- **Dove:** nei canali vietati ai minori
- **Esempio:** `/nsfw-admin autopost canale:#adulti minuti:120`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | sì | Canale vietato ai minori (canale) | tipo: testo, annunci |
| `tag` | no | Tag della lista permessa (vuoto: uno a caso) (testo) | da 2 a 32 caratteri |
| `minuti` | no | Ogni quanti minuti (numero intero) | da 30 a 1440 |

### /nsfw-admin autopost-ferma

**Ferma la pubblicazione automatica (vuoto: tutte).**

Ferma la pubblicazione, in un canale o ovunque.

- **Chi:** tutti
- **Dove:** nei canali vietati ai minori
- **Esempio:** `/nsfw-admin autopost-ferma canale:#adulti`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `canale` | no | Il canale da fermare; vuoto per fermarle tutte (canale) | tipo: testo, annunci |

### /nsfw-admin segnala-minorenne

**Segnala un account come minorenne: nel bot NSFW è bloccato subito.**

Quella persona sembra minorenne? Viene bloccata **subito** nel bot per adulti. Solo lo staff di iYokai può sbloccarla.

- **Chi:** dipende: vedi «Quando dice di no» qui sotto
- **Dove:** nei canali vietati ai minori
- **Esempio:** `/nsfw-admin segnala-minorenne utente:@Luca motivo:ha scritto di avere 15 anni`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `utente` | sì | Il membro da segnalare (membro) |  |
| `motivo` | sì | Perché lo ritieni minorenne (fino a 512 caratteri) (testo) | da 3 a 512 caratteri |

**Quando dice di no, o avvisa:**

- Serve il permesso «Gestisci server».
- Un bot non ha un'età da dichiarare.
