# Memoria di ottimizzatore

Le trappole dell'area che valgono anche domani. Il lavoro fatto sta nella storia di git.

- Esistono già `core/base/bounded_cache.py` (cache con tetto) e
  `core/base/memory_guard.py`: si usano quelli, non se ne scrivono altri.
- Immagini: tetto di 16 MP in `core/immagini/safe_image.py`.
- La scheda video non è usata: l'AI passa da servizi esterni.
- `asyncio.to_thread` costa ~90 µs: per uno stat (<1 µs) non conviene; meglio togliere lo stat se l'operazione dopo dà già l'errore.
- aiohttp 3.14 legge un file passato come `data=` in un thread: basta spostare open/close.
- Test "è in un thread": `tests/support/spia_thread.spia_to_thread(monkeypatch)` registra i nomi delle funzioni mandate a `to_thread`.
- Attesa di una finestra a tempo: non serve un Event (nessuno lo imposta), si dorme il tempo che manca.
- `attendi_bot_pronto`: con un finto il cui `wait_until_ready` torna subito serve la pausa, se no il ciclo gira senza cedere.
- Una variabile morta che riceve il ritorno di un UPSERT con WHERE o di un `save` → bool spesso nasconde un bug: controllare.
- ruff ASYNC non vede `unlink` su un valore ritornato (es. `percorso(...).unlink()`): cercarli a mano.
