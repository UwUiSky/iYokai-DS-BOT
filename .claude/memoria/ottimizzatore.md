# Memoria di ottimizzatore

## Aggiornata
20/12/2026 · ramo `fix/async-robustezza` (copia `/home/user/wt-r10a`, db `iyokai_wr10a`) · scheda R10a

## In corso
- Giro R10a (#150), previsione 4 voci: 1 I/O in thread (fatta), 2 attese attive con Event, 3 variabili morte, 4 `raise … from`.
- Prossimo passo: voce 2, `core/backup_mirror_dispatch.py:148` e `core/bot_ready.py:22` → `asyncio.Event`, test che l'evento sveglia chi aspetta.

## Fatto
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
- ruff ASYNC non vede `unlink` su un valore ritornato (es. `percorso(...).unlink()`): cercarli a mano.

## Aperto
- `core/tornei_sessione_servizio.py:264`: unlink dei pezzi scaduti nel ciclo (fuori scheda R10a).
- Misurare PERF-1…7 e trasformare in issue quelli confermati.
- La configurazione della verifica viene letta a ogni ingresso (#133).
