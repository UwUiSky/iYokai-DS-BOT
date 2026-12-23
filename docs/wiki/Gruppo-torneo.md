<!-- Pagina generata da scripts/genera_wiki_github.py: non si modifica a mano. -->

🇬🇧 [Read this page in English](Group-tournament.md)

# /torneo

Per chi **gioca** un torneo: iscriversi, mandare i risultati, decidere sull'anticheat. Il numero del torneo si vede in `elenco`.

11 comandi · Categoria: [Tornei](Comandi-Tornei.md) · Guida: [Tornei e anticheat](Tornei-e-anticheat.md) · [Come si leggono le schede](Come-si-leggono-i-comandi.md)

**[Partecipare](#partecipare)**

- [`/torneo elenco`](#torneo-elenco): I tornei aperti di questo server.
- [`/torneo iscriviti`](#torneo-iscriviti): Ti iscrivi a un torneo aperto.
- [`/torneo ritirati`](#torneo-ritirati): Ti ritiri da un torneo.
- [`/torneo classifica`](#torneo-classifica): La classifica di un torneo.

**[Risultati](#risultati)**

- [`/torneo risultato`](#torneo-risultato): Dichiari il risultato del tuo match con uno screenshot.
- [`/torneo conferma`](#torneo-conferma): Confermi il risultato dichiarato dal tuo avversario.
- [`/torneo contesta`](#torneo-contesta): Contesti un risultato: decidono i moderatori.

**[Anticheat e i tuoi dati](#anticheat-e-i-tuoi-dati)**

- [`/torneo consenso`](#torneo-consenso): Leggi cosa raccoglie iYokai AC e decidi se accettare.
- [`/torneo revoca`](#torneo-revoca): Revochi il consenso a iYokai AC per un torneo.
- [`/torneo dati`](#torneo-dati): Vedi cosa iYokai AC ha di te: consensi, verdetti e segnalazioni.
- [`/torneo cancella`](#torneo-cancella): Cancelli i tuoi verdetti e segnalazioni di iYokai AC.

## Partecipare

### /torneo elenco

**I tornei aperti di questo server.**

I tornei aperti adesso.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/torneo elenco`

### /torneo iscriviti

**Ti iscrivi a un torneo aperto.**

Ti iscrivi. Se il torneo ammette più piattaforme, dici da dove giochi.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/torneo iscriviti torneo:3 piattaforma:pc`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (lo vedi nell'elenco) (numero intero) | da 1 a 1000000000 |
| `piattaforma` | no | Da dove giochi (se il torneo ne ammette più di una) (testo) | scegli tra: pc, playstation, xbox, switch, mobile |

**Quando dice di no, o avvisa:**

- Iscritto da …. Da questa piattaforma non serve l'anticheat: non devi dare nessun consenso.

### /torneo ritirati

**Ti ritiri da un torneo.**

Lasci il torneo.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/torneo ritirati torneo:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (lo vedi nell'elenco) (numero intero) | da 1 a 1000000000 |

### /torneo classifica

**La classifica di un torneo.**

I punti di tutti.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/torneo classifica torneo:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (lo vedi nell'elenco) (numero intero) | da 1 a 1000000000 |

## Risultati

Uno dei due dichiara il punteggio, l'altro conferma. Finché non conferma, non vale.

### /torneo risultato

**Dichiari il risultato del tuo match con uno screenshot.**

Dichiari il punteggio con la foto della schermata finale.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/torneo risultato match:12 punti_tuoi:3 punti_avversario:1 screenshot:(file)`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `match` | sì | Il numero del match (numero intero) | da 1 a 1000000000 |
| `punti_tuoi` | sì | I tuoi punti (numero intero) | da 0 a 10000 |
| `punti_avversario` | sì | I punti del tuo avversario (numero intero) | da 0 a 10000 |
| `screenshot` | sì | Lo screenshot del punteggio finale (file) |  |

### /torneo conferma

**Confermi il risultato dichiarato dal tuo avversario.**

Il risultato scritto dall'avversario è giusto.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/torneo conferma match:12`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `match` | sì | Il numero del match (numero intero) | da 1 a 1000000000 |

### /torneo contesta

**Contesti un risultato: decidono i moderatori.**

Non è giusto: decidono i moderatori.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/torneo contesta match:12 motivo:il punteggio era 2 a 2`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `match` | sì | Il numero del match (numero intero) | da 1 a 1000000000 |
| `motivo` | sì | Perché lo contesti (testo) | da 1 a 500 caratteri |

## Anticheat e i tuoi dati

L'anticheat funziona solo **dopo il tuo sì** e solo per il torneo. Sul programma si vede sempre quando è acceso.

### /torneo consenso

**Leggi cosa raccoglie iYokai AC e decidi se accettare.**

Leggi che cosa raccoglie e scegli se accettare. Senza consenso non puoi giocare i tornei che lo richiedono.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/torneo consenso torneo:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (lo vedi nell'elenco) (numero intero) | da 1 a 1000000000 |

### /torneo revoca

**Revochi il consenso a iYokai AC per un torneo.**

Cambi idea: il consenso finisce.

- **Chi:** tutti
- **Dove:** nel server
- **Esempio:** `/torneo revoca torneo:3`

| Opzione | Serve? | Cosa ci va | Limiti |
|---|---|---|---|
| `torneo` | sì | Il numero del torneo (lo vedi nell'elenco) (numero intero) | da 1 a 1000000000 |

### /torneo dati

**Vedi cosa iYokai AC ha di te: consensi, verdetti e segnalazioni.**

Vedi i tuoi consensi, i verdetti e le segnalazioni.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/torneo dati`

### /torneo cancella

**Cancelli i tuoi verdetti e segnalazioni di iYokai AC.**

Chiedi di cancellare verdetti e segnalazioni, e togli i consensi ancora validi. Non si torna indietro.

- **Chi:** tutti
- **Dove:** nel server
- **Si scrive:** `/torneo cancella`
