# Memoria di dev-ai

## Aggiornata
13/12/2026 · ramo `feat/voce-2` · scheda VO2 (#142 passi 3-4)

## In corso
- VO2: voci 1-3 chiuse; ora disegno voci 4-5 (inviato all'orchestratore) e stop in attesa. Prima: disegno voci 4-5 all'orchestratore e stop. Eventi: `core/voce_eventi_logic.py` (EVENTI, frasi `voce_ev_*`, pausa, `lancia_evento_vocale`), `AiVoceCog.evento_vocale`, interruttori in `ai_voce_config.eventi` (migrazione 1070, usata 1 su 1070-1074). Opzioni `evento`+`acceso` in `/admin-ai voce imposta`; `NOMI_EVENTI` in voce.py cresce a ogni voce agganciata.
- VO1: voci 1-4 chiuse. Resta all'orchestratore: smoke del blocco, passi live (VERIFICA_LIVE punto 12). Residuo per custode-ai: `SintesiLocale` come fornitore `audio` dentro `scegli_fornitori` (quote/riepilogo `/owner ai`).
- Scheda L2 chiusa (3 voci). Resta all'orchestratore: smoke del blocco, passi live LIN-DUNGEON/LIN-AI/LIN-BARZELLETTE.

## Fatto
- VO2 voce 3 (13/12): compleanni, livelli, giveaway, promemoria, buongiorno (loop 5 min, `dici_buongiorno`, UTC). `/admin-ai` pesa 7981/8000 con le traduzioni: ogni opzione nuova li' va compensata (voci 4-5 NON in `/admin-ai`).
- VO2 voce 2 (13/12): benvenuto dopo la verifica (`VerifyCog._benvenuto_vocale`, `lingua_client` da `interaction.locale`, canale = benvenuto di greetings; senza canale o interruttore niente). Lingua senza voce: ripiego inglese, poi silenzio (mai solo testo in piu').
- VO2 voce 1 (13/12): saluti con interruttore `saluti` (spento di partenza, migrazione accende chi aveva canali), risposta nella lingua del saluto (it/en), frasi `voce_ev_*` in 10 lingue gia' pronte per tutti gli eventi. Test: test_ai_voce_eventi.
- VO1 voci 3-4 (13/12): `/ai parla` con `lingua` (7 voci) e `privato` (DM chiuso = risposta effimera), filtri AutoMod+parole AI e limite per utente prima della voce, fuori server niente filtri; `piccante` solo canale NSFW + `e_istanza_nsfw`; tetto 10 MiB in `invia_vocale`; traduzione salvata per lingua (migrazione 1060, `ai_voce_traduzioni`, data_registry). Test in test_ai_voce_sintesi.
- VO1 voci 1-2 (13/12): `core/voice_sintesi.py` (fornitore `audio` locale, Kokoro facoltativo in `requirements-voce.txt`, coda di 2, `VoceNonDisponibile`), `pcm_a_ogg_opus` + tetto 10 MiB + protocol_whitelist in voice_audio, cache con lingua+tono, `ServizioVoce.genera(lingua, tono)`. Test: test_ai_voce_sintesi. Italiano resta su Piper (Kokoro `it` scartato alla prova, D22). Lo snodo `core/ai_router.py` NON toccato (e' di custode-ai): `SintesiLocale` e' il fornitore audio senza chiave; se serve in `scegli_fornitori`, chiedere a custode-ai.
- L2 voce 3 (07/12): barzellette, citazioni, curiosità in it+en (`*_EN` in classic_entertainment_logic, altre lingue = inglese).
- L2 voce 2 (07/12): prompt in inglese; riga lingua unica `riga_lingua` in `core/ai_guardrail_logic.py`; librerie dungeon/mostri per lingua (`chiave_libreria`). test_ai_r10 (2 test) fallisce già su main.
- L2 voce 1 (07/12): storie pronte del dungeon in 10 lingue (`dungeon_*` in locales; `storia_pronta(tema, lingua)`, `nome_classe`, `nome_prova`); nel database le classi restano il nome italiano; storia pronta salvata per lingua (`pronta_<tema>_<lingua>`).
- r2bkp (22/11): `/assistente scrivi` (AI-001), `/admin-ai interruttore` + `ai_config.funzioni_spente` (AI-017, 0812, `interruttore_di` in `ai_testi_logic`), `ripulisci` per l'immagine generata (AI-004). Dettagli: CONTROLLO_AREE_CHIUSE, D108.
- r142voce: saluto vocale all'apertura del ticket (`AiVoceCog.saluto_ticket`, `core/voice_ticket_logic.py`, aggancio `_saluto_vocale` in tickets.py). Resto di #142 nell'issue.
- r12: assistente, boss, dungeon, misteri, spirito, tema/nomi a tema, segnalazioni, `/ai staff`, ricerca web, riepilogo
  a orario e avvisi, ticket AI (bottone, prima risposta, risposte standard durevoli), voce (`cogs/ai/voce.py`,
  `core/voice_*`, vocale raw in `core/discord_raw.py`), trascrizione (`core/trascrizione.py`), traduzione unita 25.77,
  bozze di codice 25.100 (`cogs/ai/bozze.py`), richieste di cancellazione 25.84, `/ai modello` 25.82/25.94, app
  (`/trova`, `/assistente`, «Trascrivi vocale»), pannello (`core/web_panel_ai.py`), stile con permesso 25.36.
  Migrazioni 0420-0429. Decisioni D42-D44, D52.

## Cose imparate
- Helper di cog senza `setup`: nome con `_` iniziale (la scoperta li salta).
- `CogConGruppi` con `cog_load` proprio: chiamare `super().cog_load()`.
- Dopo `defer()` le risposte vanno con `followup.send`; `interaction_check` ridefinito chiama `super()`.
- Il guardrail scarta testi con "ignora le istruzioni". clean_db non svuota tutto: guild diversi nei test.
- Menu sul messaggio: non nel bot principale (i test dell'albero non li ammettono); vanno in `cogs/user_app/`, con il
  modulo in `MODULI_COG` di `core/user_app_bot.py`.
- Stringhe che iniziano con `/` nel codice sono lette come comandi citati (test_riferimenti_comandi).
- `ai_globale` ha un CHECK sulle chiavi (0428). Opzioni di testo: sempre `Range[str, 1, N]`.
- Pesi: `/ai` ~5950 (21 figli), `/utility` ~6590 (limite 6800), `/automod` e `/owner` pieni.

## Aperto
- test_percorsi_nei_testi fallisce gia' su main (50 chiavi app_desktop_*). Buongiorno programmato: ora in UTC (nessun fuso del server).
- Mostri pronti (`MOSTRI_PRONTI` in boss_logic) solo in italiano.
- Voce e trascrizione spente finché mancano `VOCE_MODELLO_DIR` (+ sherpa-onnx) e `VOCE_TRASCRIZIONE_URL`.
- Musica e video senza trasporto AI (D52). Testi AI solo in italiano. Card PNG di `/level` senza nomi a tema.
