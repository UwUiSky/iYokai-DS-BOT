# Memoria di dev-ai

Le trappole dell'area che valgono anche domani. Il lavoro fatto sta nella storia di git.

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
