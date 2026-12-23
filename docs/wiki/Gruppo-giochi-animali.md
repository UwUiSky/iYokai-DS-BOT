<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-games-pets.md)

# /giochi-animali

Compra un animale, tienilo in salute, fallo giocare e lottare. E la pesca, con specie da scoprire. Ogni animale ha un numero (ID): si vede con `lista`.

21 comandi · Categoria: [Giochi e divertimento](Comandi-Giochi.md) · Guida: [Giochi](Giochi.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Il tuo animale](#il-tuo-animale)**

- [`/giochi-animali compra`](#giochi-animali-compra): Compra un animale da accudire.
- [`/giochi-animali lista`](#giochi-animali-lista): I tuoi animali: fame, pulizia, gioco e livello.
- [`/giochi-animali cura`](#giochi-animali-cura): Dai da mangiare, pulisci o gioca con un animale (una volta all'ora per tipo).
- [`/giochi-animali attivita`](#giochi-animali-attivita): Un'attività con un tuo animale in salute: ti porta qualche moneta (ogni 2 ore).
- [`/giochi-animali sitter`](#giochi-animali-sitter): Paga un pet sitter: i bisogni dell'animale restano pieni per i giorni scelti.
- [`/giochi-animali posto`](#giochi-animali-posto): Compra un posto in più per un altro animale (massimo 2 in più).

**[Con gli altri](#con-gli-altri)**

- [`/giochi-animali incontro`](#giochi-animali-incontro): Fai incontrare due animali: giocano insieme e può nascere un cucciolo.
- [`/giochi-animali lotta`](#giochi-animali-lotta): Fai lottare il tuo animale con quello di un altro membro (senza puntata).
- [`/giochi-animali adozioni`](#giochi-animali-adozioni): Gli animali in attesa di una famiglia.
- [`/giochi-animali adotta`](#giochi-animali-adotta): Adotta un animale della coda (serve un posto libero).
- [`/giochi-animali abbandona`](#giochi-animali-abbandona): Lascia un tuo animale nella coda di adozione del server.

**[Pesca](#pesca)**

- [`/giochi-animali pesca lancia`](#giochi-animali-pesca-lancia): Getta la lenza in un luogo (ogni 15 minuti).
- [`/giochi-animali pesca vendi`](#giochi-animali-pesca-vendi): Vendi tutti i pesci del deposito.
- [`/giochi-animali pesca guida`](#giochi-animali-pesca-guida): Il tuo deposito di pesci e le specie che hai già trovato.
- [`/giochi-animali pesca acquario`](#giochi-animali-pesca-acquario): Il tuo acquario: le specie trovate e quanti ne hai.
- [`/giochi-animali pesca attrezzi`](#giochi-animali-pesca-attrezzi): Il negozio di attrezzi: si pagano con le perle che trovi pescando.
- [`/giochi-animali pesca rete`](#giochi-animali-pesca-rete): Raccogli i pesci che la tua rete ha preso mentre eri via (un lancio all'ora).
- [`/giochi-animali pesca abilita`](#giochi-animali-pesca-abilita): Le abilità di pesca: si sbloccano con i punti delle sfide.
- [`/giochi-animali pesca stagione`](#giochi-animali-pesca-stagione): Il pass del mese: ogni 100 punti di pesca un premio (traccia gratuita).
- [`/giochi-animali pesca classifica`](#giochi-animali-pesca-classifica): I migliori pescatori di oggi.
- [`/giochi-animali pesca storico`](#giochi-animali-pesca-storico): Gli ultimi pesci presi e le ultime vendite (30 giorni).

## Il tuo animale

### /giochi-animali compra

**Compra un animale da accudire.**

Gatto, volpe, civetta o rana, con il nome che vuoi.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-animali compra specie:Volpe (800) nome:Kitsu`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `specie` | sì | Che animale (testo) | scegli tra: Gatto (300), Volpe (800), Civetta (500), Rana (200) |
| `nome` | sì | Come lo chiami (massimo 20 caratteri) (testo) | da 1 a 20 caratteri |

### /giochi-animali lista

**I tuoi animali: fame, pulizia, gioco e livello.**

Fame, pulizia, gioco e livello di tutti i tuoi animali.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi-animali lista`

**Quando dice di no, o avvisa:**

- Non hai animali: `/giochi-animali compra`.

### /giochi-animali cura

**Dai da mangiare, pulisci o gioca con un animale (una volta all'ora per tipo).**

Dai da mangiare, pulisci o gioca: una volta all'ora per ogni cosa. Se lo trascuri, non può fare attività.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-animali cura animale:3 cosa:Gioca`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `animale` | sì | ID dell'animale (vedi /giochi-animali lista) (numero intero) | da 1 a 9007199254740991 |
| `cosa` | sì | Cosa fai (testo) | scegli tra: Dai da mangiare (5 monete), Pulisci, Gioca |

### /giochi-animali attivita

**Un'attività con un tuo animale in salute: ti porta qualche moneta (ogni 2 ore).**

Se sta bene, riporta monete: riporto, nuoto o canto, ogni 2 ore.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-animali attivita animale:3 tipo:Riporto`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `animale` | sì | ID dell'animale (numero intero) | da 1 a 9007199254740991 |
| `tipo` | sì | Che attività (testo) | scegli tra: Riporto, Nuoto, Canto |

**Quando dice di no, o avvisa:**

- Questo animale non è tuo.
- Non ora: l'animale deve stare bene (almeno 30 di salute) e le attività si fanno ogni ….

### /giochi-animali sitter

**Paga un pet sitter: i bisogni dell'animale restano pieni per i giorni scelti.**

Parti? Qualcuno se ne occupa per te, a 40 monete al giorno.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-animali sitter animale:3 giorni:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `animale` | sì | ID dell'animale (numero intero) | da 1 a 9007199254740991 |
| `giorni` | sì | Giorni (1-7), 40 monete al giorno (numero intero) | da 1 a 7 |

### /giochi-animali posto

**Compra un posto in più per un altro animale (massimo 2 in più).**

Compra spazio per un altro animale, fino a 2 posti in più.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi-animali posto`

## Con gli altri

### /giochi-animali incontro

**Fai incontrare due animali: giocano insieme e può nascere un cucciolo.**

I vostri animali giocano insieme, e può nascere un cucciolo. L'altro deve accettare.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-animali incontro animale:3 membro:@Sara suo_animale:8`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `animale` | sì | Il tuo animale (numero intero) | da 1 a 9007199254740991 |
| `membro` | sì | L'altro padrone (membro) |  |
| `suo_animale` | sì | ID del suo animale (numero intero) | da 1 a 9007199254740991 |

**Quando dice di no, o avvisa:**

- Quell'animale non è tuo.
- Non puoi sfidare te stesso né un bot.
- Questa persona non accetta niente da te.

### /giochi-animali lotta

**Fai lottare il tuo animale con quello di un altro membro (senza puntata).**

Una lotta amichevole, senza puntata: esperienza a tutti e due.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-animali lotta animale:3 membro:@Sara suo_animale:8`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `animale` | sì | Il tuo animale (numero intero) | da 1 a 9007199254740991 |
| `membro` | sì | L'avversario (membro) |  |
| `suo_animale` | sì | ID dell'animale dell'avversario (numero intero) | da 1 a 9007199254740991 |

**Quando dice di no, o avvisa:**

- Quell'animale non è tuo.
- Non puoi sfidare te stesso né un bot.
- Questa persona non accetta niente da te.

### /giochi-animali adozioni

**Gli animali in attesa di una famiglia.**

Gli animali che aspettano una famiglia.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi-animali adozioni`

### /giochi-animali adotta

**Adotta un animale della coda (serve un posto libero).**

Ne prendi uno, se hai un posto libero.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-animali adotta animale:12`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `animale` | sì | ID dell'animale (vedi /giochi-animali adozioni) (numero intero) | da 1 a 9007199254740991 |

### /giochi-animali abbandona

**Lascia un tuo animale nella coda di adozione del server.**

Lasci il tuo in adozione: qualcun altro potrà prenderlo.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-animali abbandona animale:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `animale` | sì | ID dell'animale (numero intero) | da 1 a 9007199254740991 |

## Pesca

### /giochi-animali pesca lancia

**Getta la lenza in un luogo (ogni 15 minuti).**

Getta la lenza in uno stagno, un fiume o nel mare, ogni 15 minuti. Ogni posto ha i suoi pesci.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-animali pesca lancia luogo:Mare`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `luogo` | sì | Dove peschi (testo) | scegli tra: Stagno, Fiume, Mare |

**Quando dice di no, o avvisa:**

- In … non abbocca niente.

### /giochi-animali pesca vendi

**Vendi tutti i pesci del deposito.**

Vende tutti i pesci che hai in deposito.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi-animali pesca vendi`

**Quando dice di no, o avvisa:**

- Il deposito è vuoto.

### /giochi-animali pesca guida

**Il tuo deposito di pesci e le specie che hai già trovato.**

Il deposito e le specie già scoperte.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi-animali pesca guida`

### /giochi-animali pesca acquario

**Il tuo acquario: le specie trovate e quanti ne hai.**

La tua collezione: quali specie e quante.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi-animali pesca acquario`

### /giochi-animali pesca attrezzi

**Il negozio di attrezzi: si pagano con le perle che trovi pescando.**

Esche per la fortuna, una rete che pesca da sola, una canna più veloce. Si pagano in **perle**, che si trovano pescando.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-animali pesca attrezzi compra:rete`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `compra` | no | Cosa comprare (senza scelta vedi i prezzi) (testo) | scegli tra: esca, rete, canna |

### /giochi-animali pesca rete

**Raccogli i pesci che la tua rete ha preso mentre eri via (un lancio all'ora).**

Raccoglie quello che la rete ha preso mentre eri via.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi-animali pesca rete`

**Quando dice di no, o avvisa:**

- Non hai la rete (`/giochi-animali pesca attrezzi`) o non è ancora passata un'ora.

### /giochi-animali pesca abilita

**Le abilità di pesca: si sbloccano con i punti delle sfide.**

Le abilità, da sbloccare con i punti delle sfide.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-animali pesca abilita sblocca:pazienza`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `sblocca` | no | L'abilità da sbloccare (senza scelta vedi l'elenco) (testo) | scegli tra: occhio, pazienza, capiente, mercante |

### /giochi-animali pesca stagione

**Il pass del mese: ogni 100 punti di pesca un premio (traccia gratuita).**

Il pass del mese: ogni 100 punti un premio. È gratis.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/giochi-animali pesca stagione riscuoti:True`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `riscuoti` | no | Riscuoti il prossimo livello pronto (sì o no) |  |

**Quando dice di no, o avvisa:**

- Premio del pass: … …!
- Nessun livello da riscuotere: pesca ancora.

### /giochi-animali pesca classifica

**I migliori pescatori di oggi.**

I migliori pescatori di oggi.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi-animali pesca classifica`

**Quando dice di no, o avvisa:**

- Oggi nessuno ha ancora pescato.

### /giochi-animali pesca storico

**Gli ultimi pesci presi e le ultime vendite (30 giorni).**

Le tue ultime catture e vendite, per 30 giorni.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/giochi-animali pesca storico`
