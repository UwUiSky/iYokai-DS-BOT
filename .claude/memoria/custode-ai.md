# Memoria di custode-ai

Le trappole dell'area che valgono anche domani. Il lavoro fatto sta nella storia di git.

- iYokai usa servizi esistenti, non addestra (D19).
- I messaggi degli utenti vanno solo ai servizi segnati "può ricevere
  messaggi".
- Le chiavi stanno solo nel `.env` dell'owner.
- Voce (D22): scelta finale dell'owner **Piper, voce Paola**, con
  filtro e profili per contesto, locale e dentro il bot (D22);
  prototipo in `scripts/prova_voce.py`. Per lo snodo è un fornitore di tipo
  `audio`, senza quota e senza chiave.
- Scartati alla prova: Kokoro (R moscia), Dii (non commerciale),
  Qwen3-TTS e Chatterbox (server senza scheda video: 2 OCPU, 12 GB).
- Da fare prima della produzione: controllare la licenza di Paola.

- Libreria comune (ambito 0 della cache) solo con `RichiestaAI.libreria_comune=True`; ogni altra domanda sta nel server o in `-user_id` (solo memoria).
- Le frasi vietate bloccano solo le richieste di persone (`conta_utente` e tipo non `giudizio`); i lavori del server proseguono e chi chiama segnala.
- `pulisci_uscita` (in `ai_servizio`) toglie link mascherati e URL fuori da `DOMINI_AMMESSI` + siti in config: ogni uscita AI ne è coperta.
