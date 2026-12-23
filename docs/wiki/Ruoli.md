🇬🇧 [Read this page in English](Roles.md)

# Ruoli

Tutti i comandi: [Comandi dei ruoli](Comandi-Ruoli.md). Quali ruoli il bot accetta di dare: [Ruoli e permessi](Ruoli-e-permessi.md).

**Prima di tutto:** il ruolo del bot deve stare **sopra** quelli che deve dare. Se qualcosa non va, `/admin-ruoli diagnosi`.

## Menu dei ruoli

Un messaggio dove ognuno si prende i ruoli da solo.

La strada facile: `/admin-ruoli-menu guidata`. Chiede tipo, testo, canale, ruoli ed emoji.

A mano:

1. `/admin-ruoli-menu canale`: crea un canale in sola lettura (facoltativo).
2. `/admin-ruoli-menu crea`: titolo e tipo, cioè reazioni, bottoni o menu a tendina.
3. `/admin-ruoli-menu aggiungi`: una volta per ogni ruolo. Con `/admin-ruoli-menu aggiungi-molti` più ruoli insieme.
4. `/admin-ruoli-menu elenco`: i menu con il loro numero.

| Comportamento | Cosa fa |
|---|---|
| normal | si prende e si lascia |
| unique | uno solo alla volta |
| verify | si prende e non si lascia più |
| drop | si può solo togliere |
| reversed | cliccare toglie, togliere il clic dà |
| binding | il primo scelto resta per sempre |
| temp | il ruolo dura un tempo scelto |
| lock | il menu è fermo |

Altre cose: `/admin-ruoli-menu modello` (verifica, notifiche, colori, interessi già pronti), `/admin-ruoli-menu gruppo` (un solo ruolo tra più menu), `/admin-ruoli-menu accesso` (chi può usarlo), `/admin-ruoli-menu ripara` (rimette le reazioni tolte).

## Ruoli automatici

- `/admin-ruoli auto aggiungi`: a chi entra, subito o dopo un po'.
- `/admin-ruoli auto ricorda`: ridà i ruoli a chi esce e rientra entro 30 giorni.
- `/admin-ruoli auto sincronizza`: li dà anche a chi c'è già.

Con la [verifica](Sicurezza.md) accesa, dai i ruoli lì e non all'ingresso.

## Altri modi di dare ruoli

| Modo | Dove |
|---|---|
| Al raggiungimento di un livello | `/admin-livelli premi aggiungi` |
| Comprandolo | `/admin-economia shop-add` |
| A chi è in un vocale | `/admin-ruoli vocale` |
| A chi è attivo | `/admin-moduli statistiche ruolo-aggiungi` |
| A chi è in diretta | `/admin-alert ruolo-live aggiungi` |
| Il giorno del compleanno | `/admin-moduli compleanni ruolo` |
| Scelti con un comando | `/admin-ruoli scelta`, poi `/utility ruolo` |
| Un ruolo personale con nome e colore | `/admin-ruoli-menu personale`, poi `/utility identita ruolo-mio` |

## A mano

- `/admin-ruoli dai`, `/admin-ruoli togli`: fino a tre ruoli, anche a tempo.
- `/admin-ruoli massa`: a molti membri con filtri. Prima mostra quanti sono e chiede conferma; `/admin-ruoli massa-ferma` lo ferma.
- `/admin-ruoli crea`, `/admin-ruoli modifica`.

## Cosa non fa

- Non dà ruoli sopra al suo, né quelli delle integrazioni (per esempio il ruolo dei booster).
- Non dà da solo ruoli con permessi forti.
- In un server grande un'operazione di massa richiede tempo: Discord limita la velocità.
