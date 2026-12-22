# core/ — come è organizzata

I moduli di `core` sono divisi in **sottocartelle per argomento**. Ogni modulo però si importa
**come prima**: `core.<nome>`, senza la cartella.

```python
from core.database import Database      # il file è core/base/database.py
from core import ac_rischio_logic       # il file è core/anticheat/ac_rischio_logic.py
```

Funziona perché `core/__init__.py` aggiunge ogni sottocartella al percorso di ricerca del pacchetto
(`core.__path__`). Così gli import di tutto il bot non sono cambiati, e spostare un file da una
cartella all'altra non rompe nessun import.

## Le cartelle

| Cartella | Cosa c'è |
|---|---|
| `base/` | fondamenta usate da tutto: database, i18n, config, scheduler, cache, interfaccia, avvio del bot |
| `comandi/` | albero dei comandi, gruppi, permessi, traduzioni, alias, comandi personalizzati |
| `abbonamenti/` | premium e abbonamenti |
| `moderazione/` | warn, ban, casi, appelli, motivi, filtri dei nomi, odio, phishing, spam trap |
| `automod/` | AutoMod |
| `sicurezza/` | anti-raid, anti-nuke, lockdown, account rubati e doppi, rete di protezione |
| `verifica/` | verifica all'ingresso, captcha, età, VPN e paese |
| `musica/` | musica, radio, Lavalink |
| `voce/` | voce di Yokai e canali vocali temporanei |
| `log/` | log e allegati dei log |
| `ticket/` | ticket e ModMail |
| `backup/` | backup, ripristino, bot secondari |
| `economia/` | livelli, monete, negozio, clan, classifiche |
| `giochi/` | giochi, intrattenimento, GIF |
| `ai/` | motore AI e funzioni AI (dungeon e boss raccontati compresi) |
| `immagini/` | elaborazione delle immagini e sandbox |
| `ruoli/` | ruoli automatici, menu dei ruoli, ruoli collegati |
| `alert/` | avvisi di Twitch, YouTube, Kick, feed |
| `nsfw/` | bot NSFW |
| `anticheat/` | iYokai AC |
| `tornei/` | tornei |
| `pannello/` | pannello web (`web_panel_*`) |
| `app/` | iYokai Desktop, App utente, clip, hub degli streamer |
| `web/` | altri server web e integrazioni (webhook, Patreon, voto, wiki) |
| `utilita/` | comandi di utilità: sondaggi, benvenuto, contatori, giveaway, tag, inviti |
| `migrations/`, `repositories/` | sotto-librerie vere (hanno `__init__.py`): si importano col nome intero |

## Tre regole per chi aggiunge un modulo

1. **Il nome di una cartella non può essere il nome di un modulo.** Esiste `premium.py`: per questo la
   cartella si chiama `abbonamenti/` e non `premium/`. Una cartella `premium/` prenderebbe il posto del
   modulo e romperebbe ogni `from core.premium import ...`.
2. **I nomi dei moduli restano unici in tutto `core`**, in qualunque cartella stiano: due `x.py` in due
   cartelle sarebbero lo stesso `core.x`.
3. **I file di dati si trovano dalla radice del repository, non da `core/`.** Un modulo in una
   sottocartella sta due livelli sotto la radice: `Path(__file__).resolve().parent.parent.parent / "data"`.
   Una cartella nuova **senza** `__init__.py` diventa da sola una cartella d'ordine; con `__init__.py`
   diventa una sotto-libreria vera (nome d'import intero).

## Nei test e negli script

- Per scorrere tutti i moduli di `core` usa `tests.support.moduli_core.moduli_core()`: è lo stesso
  insieme del vecchio `core/*.py` (fuori `migrations/` e `repositories/`). Un `rglob("*.py")` su `core`
  prenderebbe anche quelle due e cambierebbe cosa controlla il test.
- `scripts/smoke.py` sa che `core/base/database.py` si importa come `core.database`.
