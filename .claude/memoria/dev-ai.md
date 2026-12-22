# Memoria di dev-ai

## Aggiornata
14/12/2026 · ramo `feat/voce-ticket-vocale` · scheda VO3 (#142 passi 2 e 5)

## In corso
- VO3: voci 2 e 5 chiuse (ticket e radio). Resta all'orchestratore: smoke, passi live VOCE-TICKET e VOCE-RADIO. Migrazione 1085 usata. Interruttori `ticket` e `radio` in `ai_voce_config.eventi` (`PROPRI` in voce_eventi_logic: niente frasi da `frase_evento`). Tutto #142 e' fatto salvo: annuncio vocale del brano nei player normali (solo radio, vedi Aperto) e `SintesiLocale` nello snodo (custode-ai).
- VO2: voci 1-5 chiuse (disegno approvato). Resta all'orchestratore: smoke, passi live VOCE-EVENTI e VOCE-AI. Prima: disegno voci 4-5 all'orchestratore e stop. Eventi: `core/voce/voce_eventi_logic.py` (EVENTI, frasi `voce_ev_*`, pausa, `lancia_evento_vocale`), `AiVoceCog.evento_vocale`, interruttori in `ai_voce_config.eventi` (migrazione 1070, usata 1 su 1070-1074). Opzioni `evento`+`acceso` in `/admin-ai voce imposta`; `NOMI_EVENTI` in voce.py cresce a ogni voce agganciata.
- VO1: voci 1-4 chiuse. Resta all'orchestratore: smoke del blocco, passi live (VERIFICA_LIVE punto 12). Residuo per custode-ai: `SintesiLocale` come fornitore `audio` dentro `scegli_fornitori` (quote/riepilogo `/owner ai`).
- Scheda L2 chiusa (3 voci). Resta all'orchestratore: smoke del blocco, passi live LIN-DUNGEON/LIN-AI/LIN-BARZELLETTE.

## Fatto
- VO3 passo 5 (14/12): radio a voce via Lavalink, nessun nuovo client: `core/musica/voce_radio.py` + `voce_radio_logic.py`, clip OGG in `<MAIN_RADIO_LOCAL_FOLDER>/.voce/` (nascosta alla scansione inediti) letti come `local:` dal nodo locale, messi in coda in `_avvia_radio_interna` (annuncio prima di ogni brano, sigla ogni 4), budget 3 sintesi all'avvio e il resto in background. Test: test_ai_voce_radio.
- VO3 passo 2 (14/12): `vocale_ticket` (sollecito e risposta standard dopo il testo, `solo_voce` in `parla`), saluto dietro interruttore `ticket` (migrazione 1085 lo accende a chi aveva la voce), `_manda_standard`/`_dillo_a_voce` in risposte.py. Test: test_ai_voce_ticket, test_ticket_standard.
- VO2 voce 5 (13/12): `a_voce` su `/ai scrivi` e `/assistente`, menu «Leggi ad alta voce» (voce_app.py), eventi narrati `dungeon`/`boss` (`NARRATI`, audio fisso in cache). Voce 4 = `/admin-ai voce parla` + VocaleView (test). `/admin-ai` portato a 6587 (<6800) accorciando 51 descrizioni in 10 lingue; test `test_admin_ai_resta_sotto_la_soglia_di_6800_caratteri`.
- VO2 voce 3 (13/12): compleanni, livelli, giveaway, promemoria, buongiorno (loop 5 min, `dici_buongiorno`, UTC). `/admin-ai` pesa 6587 (tetto test 6800): ogni scelta o opzione nuova li' costa.
- VO2 voce 2 (13/12): benvenuto dopo la verifica (`VerifyCog._benvenuto_vocale`, `lingua_client` da `interaction.locale`, canale = benvenuto di greetings; senza canale o interruttore niente). Lingua senza voce: ripiego inglese, poi silenzio (mai solo testo in piu').
- VO2 voce 1 (13/12): saluti con interruttore `saluti` (spento di partenza, migrazione accende chi aveva canali), risposta nella lingua del saluto (it/en), frasi `voce_ev_*` in 10 lingue gia' pronte per tutti gli eventi. Test: test_ai_voce_eventi.
- VO1 voci 3-4 (13/12): `/ai parla` con `lingua` (7 voci) e `privato` (DM chiuso = risposta effimera), filtri AutoMod+parole AI e limite per utente prima della voce, fuori server niente filtri; `piccante` solo canale NSFW + `e_istanza_nsfw`; tetto 10 MiB in `invia_vocale`; traduzione salvata per lingua (migrazione 1060, `ai_voce_traduzioni`, data_registry). Test in test_ai_voce_sintesi.
- VO1 voci 1-2 (13/12): `core/voce/voice_sintesi.py` (fornitore `audio` locale, Kokoro facoltativo in `requirements-voce.txt`, coda di 2, `VoceNonDisponibile`), `pcm_a_ogg_opus` + tetto 10 MiB + protocol_whitelist in voice_audio, cache con lingua+tono, `ServizioVoce.genera(lingua, tono)`. Test: test_ai_voce_sintesi. Italiano resta su Piper (Kokoro `it` scartato alla prova, D22). Lo snodo `core/ai/ai_router.py` NON toccato (e' di custode-ai): `SintesiLocale` e' il fornitore audio senza chiave; se serve in `scegli_fornitori`, chiedere a custode-ai.
- L2 voce 3 (07/12): barzellette, citazioni, curiosità in it+en (`*_EN` in classic_entertainment_logic, altre lingue = inglese).
- L2 voce 2 (07/12): prompt in inglese; riga lingua unica `riga_lingua` in `core/ai/ai_guardrail_logic.py`; librerie dungeon/mostri per lingua (`chiave_libreria`). test_ai_r10 (2 test) fallisce già su main.
- L2 voce 1 (07/12): storie pronte del dungeon in 10 lingue (`dungeon_*` in locales; `storia_pronta(tema, lingua)`, `nome_classe`, `nome_prova`); nel database le classi restano il nome italiano; storia pronta salvata per lingua (`pronta_<tema>_<lingua>`).
- r2bkp (22/11): `/assistente scrivi` (AI-001), `/admin-ai interruttore` + `ai_config.funzioni_spente` (AI-017, 0812, `interruttore_di` in `ai_testi_logic`), `ripulisci` per l'immagine generata (AI-004). Dettagli: CONTROLLO_AREE_CHIUSE, D108.
- r142voce: saluto vocale all'apertura del ticket (`AiVoceCog.saluto_ticket`, `core/voce/voice_ticket_logic.py`, aggancio `_saluto_vocale` in tickets.py). Resto di #142 nell'issue.
- r12: assistente, boss, dungeon, misteri, spirito, tema/nomi a tema, segnalazioni, `/ai staff`, ricerca web, riepilogo
  a orario e avvisi, ticket AI (bottone, prima risposta, risposte standard durevoli), voce (`cogs/ai/voce.py`,
  `core/voice_*`, vocale raw in `core/base/discord_raw.py`), trascrizione (`core/voce/trascrizione.py`), traduzione unita 25.77,
  bozze di codice 25.100 (`cogs/ai/bozze.py`), richieste di cancellazione 25.84, `/ai modello` 25.82/25.94, app
  (`/trova`, `/assistente`, «Trascrivi vocale»), pannello (`core/pannello/web_panel_ai.py`), stile con permesso 25.36.
  Migrazioni 0420-0429. Decisioni D42-D44, D52.

## Cose imparate
- Helper di cog senza `setup`: nome con `_` iniziale (la scoperta li salta).
- `CogConGruppi` con `cog_load` proprio: chiamare `super().cog_load()`.
- Dopo `defer()` le risposte vanno con `followup.send`; `interaction_check` ridefinito chiama `super()`.
- Il guardrail scarta testi con "ignora le istruzioni". clean_db non svuota tutto: guild diversi nei test.
- Menu sul messaggio: non nel bot principale (i test dell'albero non li ammettono); vanno in `cogs/user_app/`, con il
  modulo in `MODULI_COG` di `core/app/user_app_bot.py`.
- Stringhe che iniziano con `/` nel codice sono lette come comandi citati (test_riferimenti_comandi).
- `ai_globale` ha un CHECK sulle chiavi (0428). Opzioni di testo: sempre `Range[str, 1, N]`.
- Voce nei ticket/radio: lingua dal testo con `riconosci_lingua(testo, "")` (senza indizi niente voce); i clip della radio solo sul nodo locale.
- Pesi: `/ai` ~5950 (21 figli), `/utility` ~6590 (limite 6800), `/automod` e `/owner` pieni.

## Aperto
- Voce nei player musicali normali non fatta: mettere un clip in coda sporcherebbe /coda, coda salvata e salto (79 punti leggono `player.queue`); l'annuncio resta in testo. Da decidere con dev-musica/owner. La radio con la voce non e' sincronizzata al secondo tra server (i clip sono per server).
- test_command_translator::nessuna_voce_inglese_resta_senza_comando fallisce gia' su main ('correggi' orfano dopo /owner nsfw).
- test_percorsi_nei_testi fallisce gia' su main (50 chiavi app_desktop_*). Buongiorno programmato: ora in UTC (nessun fuso del server).
- Mostri pronti (`MOSTRI_PRONTI` in boss_logic) solo in italiano.
- Voce e trascrizione spente finché mancano `VOCE_MODELLO_DIR` (+ sherpa-onnx) e `VOCE_TRASCRIZIONE_URL`.
- Musica e video senza trasporto AI (D52). Testi AI solo in italiano. Card PNG di `/level` senza nomi a tema.
