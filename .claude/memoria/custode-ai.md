# Memoria di custode-ai

## Aggiornata
20/12/2026 · ramo `fix/sicurezza-ai` (SCF1, #150)

## In corso
- In attesa dell'elenco dei servizi AI dall'owner.
- Prossimo passo che non dipende dall'elenco: la logica pura dello
  snodo in `core/ai/ai_router.py` (scelta per tipo, fascia e quota), con
  `tests/test_ai_router.py` e servizi finti.

## Fatto
- 20/12 SCF1 (#150): SC2-1 cache solo per server/persona + niente cache con caratteri Cf/Co/tag (mig. 1089); SC2-2 `pulisci_link`; SC2-3 `RispostaAI.frase_vietata`;
  SC2-4 tetto 100/giorno fuori dai server (`QUOTE_FUORI_SERVER`); SC2-5 `contesto_ai_app` + `solo_non_addestranti`; SC2-7 `libreria_comune` (niente lore libera);
  SC2-8 `per_github`; SC2-9 ruolo mod di base nel ticket. Test: `tests/test_sicurezza_ai_sc2.py`. Passo live `SC-AI`.
- 01/11 D55: fornitori che addestrano ammessi come ripiego (`Fornitore.addestra`, `senza_addestranti` nel router,
  `AI_AMMETTI_ADDESTRANO`); file `config/ai_fornitori.env.example` (31 servizi, 8 accesi) e `docs/servizi_ai.md`.
- Solo gli scheletri: `core/ai/ai_router.py`, `ai_cache_logic.py`,
  `ai_cost_logic.py`, `ai_guardrail_logic.py`.
- Disegno dello snodo scritto in `.claude/agents/custode-ai.md`
  (AI-R-101, 102, 103; D19).

## Cose imparate
- iYokai usa servizi esistenti, non addestra (D19).
- I messaggi degli utenti vanno solo ai servizi segnati "può ricevere
  messaggi".
- Le chiavi stanno solo nel `.env` dell'owner.
- Voce (D22): scelta finale dell'owner **Piper, voce Paola**, con
  filtro e profili per contesto, locale e dentro il bot. Dettaglio in
  `revisione/02-piano/VOCE_YOKAI.md`; prototipo in
  `scripts/prova_voce.py`. Per lo snodo è un fornitore di tipo
  `audio`, senza quota e senza chiave.
- Scartati alla prova: Kokoro (R moscia), Dii (non commerciale),
  Qwen3-TTS e Chatterbox (server senza scheda video: 2 OCPU, 12 GB).
- Da fare prima della produzione: controllare la licenza di Paola.

- Libreria comune (ambito 0 della cache) solo con `RichiestaAI.libreria_comune=True`; ogni altra domanda sta nel server o in `-user_id` (solo memoria).
- Le frasi vietate bloccano solo le richieste di persone (`conta_utente` e tipo non `giudizio`); i lavori del server proseguono e chi chiama segnala.
- `pulisci_uscita` (in `ai_servizio`) toglie link mascherati e URL fuori da `DOMINI_AMMESSI` + siti in config: ogni uscita AI ne è coperta.

## Aperto
- Righe `ai_mostri`/`ai_storie` con tema `…#<server>` (lore libera) restano dopo l'uscita del server (registry `conserva`): da valutare.
- Nomi dei modelli NVIDIA/Pollinations/Cloudflare da confermare con chiavi vere; trasporto audio ed embedding mancanti.
- Elenco dei servizi e delle chiavi (nomi delle variabili) dall'owner.
- Issue: #95 (snodo), #50, #139, #140.
