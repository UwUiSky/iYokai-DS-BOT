<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-admin-levels-earnings.md)

# /admin-livelli-guadagno

Le regole fini su cosa dà XP. Quelle di base vanno bene per quasi tutti: si cambiano se qualcuno «bara» o se il server vive di vocali, forum o reazioni.

8 comandi · Categoria: [Livelli, monete e clan](Comandi-Livelli-ed-economia.md) · Guida: [Livelli, monete e clan](Livelli-ed-economia.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Messaggi](#messaggi)**

- [`/admin-livelli-guadagno messaggi`](#admin-livelli-guadagno-messaggi): XP per messaggio: fisso o a parola, più il bonus per messaggi lunghi o con immagini.
- [`/admin-livelli-guadagno prefissi`](#admin-livelli-guadagno-prefissi): Prefissi di altri bot: i messaggi che iniziano così non danno XP.
- [`/admin-livelli-guadagno contesti`](#admin-livelli-guadagno-contesti): Se thread, post dei forum e chat dei canali vocali danno XP.
- [`/admin-livelli-guadagno canali`](#admin-livelli-guadagno-canali): Dà XP in tutti i canali tranne gli esclusi, oppure solo in quelli dell'elenco.

**[Vocale](#vocale)**

- [`/admin-livelli-guadagno vocale`](#admin-livelli-guadagno-vocale): XP in vocale: persone minime nel canale e controllo anti-farm.

**[Altri guadagni](#altri-guadagni)**

- [`/admin-livelli-guadagno reazioni`](#admin-livelli-guadagno-reazioni): XP per le reazioni messe e ricevute (di base spento).
- [`/admin-livelli-guadagno comandi`](#admin-livelli-guadagno-comandi): Accende o spegne l'XP per l'uso dei comandi slash (di base spento).

**[Curva dei livelli](#curva-dei-livelli)**

- [`/admin-livelli-guadagno formula`](#admin-livelli-guadagno-formula): Sceglie la curva dei livelli e ricalcola i livelli di tutti.

## Messaggi

### /admin-livelli-guadagno messaggi

**XP per messaggio: fisso o a parola, più il bonus per messaggi lunghi o con immagini.**

XP fisso per messaggio, oppure **a parola** (chi scrive di più guadagna di più, fino a un tetto). In più un bonus per messaggi lunghi o con immagini.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli-guadagno messaggi modo:A parola xp_parola:2 parole_max:20`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `modo` | no | Fisso per messaggio oppure a parola (testo) | scegli tra: Fisso per messaggio (di base), A parola |
| `xp_parola` | no | XP per ogni parola da 3 lettere in su (1-10) (numero intero) | da 1 a 10 |
| `parole_max` | no | Parole contate al massimo per messaggio (1-100) (numero intero) | da 1 a 100 |
| `bonus` | no | XP in più per un messaggio lungo o con immagine (0-50, 0 = spento) (numero intero) | da 0 a 50 |
| `caratteri` | no | Da quanti caratteri un messaggio è «lungo» (20-2000) (numero intero) | da 20 a 2000 |

### /admin-livelli-guadagno prefissi

**Prefissi di altri bot: i messaggi che iniziano così non danno XP.**

I messaggi che iniziano così non contano: serve per i comandi di altri bot.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli-guadagno prefissi azione:Aggiungi prefisso:!`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `azione` | sì | Cosa fare con l'elenco (al massimo 10 prefissi) (testo) | scegli tra: Aggiungi, Togli, Elenco, Togli tutti |
| `prefisso` | no | Il prefisso, per esempio ! oppure ? (testo) | da 1 a 8 caratteri |

### /admin-livelli-guadagno contesti

**Se thread, post dei forum e chat dei canali vocali danno XP.**

Se contano anche thread, post dei forum e chat dei canali vocali.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli-guadagno contesti thread:True forum:True chat_vocale:False`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `thread` | no | Sì = i messaggi nei thread danno XP (valgono le regole del canale padre) (sì o no) |  |
| `forum` | no | Sì = i messaggi nei post dei forum danno XP (sì o no) |  |
| `chat_vocale` | no | Sì = i messaggi scritti nella chat dei canali vocali danno XP (sì o no) |  |

### /admin-livelli-guadagno canali

**Dà XP in tutti i canali tranne gli esclusi, oppure solo in quelli dell'elenco.**

L'elenco di `/admin-livelli escludi` può funzionare al contrario: XP **solo** nei canali elencati.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli-guadagno canali modo:Solo i canali dell'elenco`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `modo` | sì | L'elenco è di canali esclusi (di base) oppure di soli canali che danno XP (testo) | scegli tra: Tutti tranne quelli esclusi (di base), Solo i canali dell'elenco |

## Vocale

### /admin-livelli-guadagno vocale

**XP in vocale: persone minime nel canale e controllo anti-farm.**

Quante persone servono nel canale, il controllo su chi sta da solo o senza audio, e quanti minuti al giorno contano.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli-guadagno vocale persone:2 anti_farm:True max_minuti:240`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `persone` | no | Persone nel canale (te compreso) perché si prenda XP: da 1 a 10 (numero intero) | da 1 a 10 |
| `anti_farm` | no | Sì = niente XP a chi è assordato e conta solo chi non è muto (di base sì) (sì o no) |  |
| `max_minuti` | no | Minuti al giorno in vocale che danno XP e monete (30-1440; di base 360) (numero intero) | da 30 a 1440 |

## Altri guadagni

### /admin-livelli-guadagno reazioni

**XP per le reazioni messe e ricevute (di base spento).**

XP a chi mette e a chi riceve una reazione. Spento di base.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli-guadagno reazioni messa:1 ricevuta:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `messa` | no | XP a chi mette una reazione (0-20, 0 = spento) (numero intero) | da 0 a 20 |
| `ricevuta` | no | XP a chi riceve una reazione sul suo messaggio (0-20, 0 = spento) (numero intero) | da 0 a 20 |
| `attesa` | no | Secondi tra due reazioni che danno XP, per persona (60-3600) (numero intero) | da 60 a 3600 |

### /admin-livelli-guadagno comandi

**Accende o spegne l'XP per l'uso dei comandi slash (di base spento).**

XP per l'uso dei comandi. Spento di base.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli-guadagno comandi attivo:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `attivo` | sì | Sì = un comando riuscito dà XP (con la stessa pausa dei messaggi) (sì o no) |  |

## Curva dei livelli

### /admin-livelli-guadagno formula

**Sceglie la curva dei livelli e ricalcola i livelli di tutti.**

Quanto diventa difficile salire: classica, lineare, esponenziale o costante. **Ricalcola il livello di tutti** partendo dagli XP, che non cambiano.

- **Chi:** chi ha il permesso «Gestire il server» o il ruolo admin del bot
- **Dove:** nel server
- **Esempio:** `/admin-livelli-guadagno formula formula:Lineare`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `formula` | sì | Classica, lineare, esponenziale o costante (testo) | scegli tra: Classica (di base), Lineare, Esponenziale, Costante |

**Quando dice di no, o avvisa:**

- Questo lo può fare solo il proprietario del server.
