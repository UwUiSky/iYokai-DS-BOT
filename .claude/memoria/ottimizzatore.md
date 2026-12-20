# Memoria di ottimizzatore

## Aggiornata
20/12/2026 · ramo `fix/async-robustezza` (copia `/home/user/wt-r10a`, db `iyokai_wr10a`) · scheda R10a

## In corso
- Giro R10a (#150), previsione 4 voci: 1 I/O in thread (fatta), 2 attese attive (fatta), 3 variabili morte, 4 `raise … from`.
- Prossimo passo: voce 3, `embed` morta in `cogs/moderation/actions.py:1650`, poi `cogs/music/indovina.py:175`, `cogs/music/playlist.py:218`, `core/tornei_punteggi_servizio.py:184`: prima capire se è un bug.

## Fatto
- R10a voce 2: mirror dorme il tempo calcolato (`MirrorRateLimiter.attesa`); `attendi_bot_pronto` aspetta l'evento READY dopo il login.
- R10a voce 1: I/O bloccante in thread (clip, ripiego AC, sessioni tornei, sandbox, add-local radio) + `tests/support/spia_thread.py`.
- Punto di partenza: PERF-1…7 di `REVIEW.md` nel quaderno come "da misurare".

## Cose imparate
- Esistono già `core/bounded_cache.py` (cache con tetto) e
  `core/memory_guard.py`: si usano quelli, non se ne scrivono altri.
- Immagini: tetto di 16 MP in `core/safe_image.py`.
- La scheda video non è usata: l'AI passa da servizi esterni.
- `asyncio.to_thread` costa ~90 µs: per uno stat (<1 µs) non conviene; meglio togliere lo stat se l'operazione dopo dà già l'errore.
- aiohttp 3.14 legge un file passato come `data=` in un thread: basta spostare open/close.
- Test "è in un thread": `tests/support/spia_thread.spia_to_thread(monkeypatch)` registra i nomi delle funzioni mandate a `to_thread`.
- Attesa di una finestra a tempo: non serve un Event (nessuno lo imposta), si dorme il tempo che manca.
- `attendi_bot_pronto`: con un finto il cui `wait_until_ready` torna subito serve la pausa, se no il ciclo gira senza cedere.
- ruff ASYNC non vede `unlink` su un valore ritornato (es. `percorso(...).unlink()`): cercarli a mano.

## Aperto
- `core/tornei_sessione_servizio.py:264`: unlink dei pezzi scaduti nel ciclo (fuori scheda R10a).
- Misurare PERF-1…7 e trasformare in issue quelli confermati.
- La configurazione della verifica viene letta a ogni ingresso (#133).
