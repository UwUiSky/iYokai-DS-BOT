# Scheda VO1 — Voce di Yokai, passo 1 (base)

Agente `dev-ai`. Ramo `feat/voce-yokai`, copia `/home/user/wt-vo1`, database `iyokai_wvo1`. Issue #142 (solo «Passo 1»). Decisione D22, SPEC 14.19, 25.102-25.105.
Migrazioni libere: **1060-1064**. NON toccare `cogs/tickets` (ci lavora TK1): il saluto nei ticket viene dopo.

## Voci
1. **Motore di sintesi come fornitore `audio` dello snodo AI** (quota infinita, nessuna chiave): interfaccia `sintetizza(testo, lingua, tono) -> PCM`,
   motore locale Kokoro (Apache 2.0) caricato solo se installato (dipendenza facoltativa in `requirements-voce.txt`, mai obbligatoria),
   altrimenti la funzione risponde «voce non disponibile» e resta il testo. Lingue senza Kokoro: elenco chiaro, stesso ripiego.
   Il lavoro pesante gira fuori dal ciclo principale (executor), in coda, al massimo 2 insieme. Nei test un motore finto.
2. **Formato di Discord**: PCM → OGG Opus 48 kHz mono 32 kbps (ffmpeg, processo con timeout), forma d'onda di 256 punti in base64, durata.
   Cache: stesso testo + lingua + tono + voce → stesso file (tetto di spazio, scadenza, voce nel data registry se serve).
3. **Invio del vocale** con chiamata diretta in `core/base/discord_raw.py` (flag 8192, un solo allegato con `duration_secs` e `waveform`, nient'altro),
   entro 10 MiB. Subito sotto, un messaggio con il nome di chi l'ha mandato e due bottoni persistenti (`custom_id` fisso):
   **Trascrivi** (testo solo a chi preme) e **Nella mia lingua** (traduzione dallo snodo, tipo `traduzione`, salvata per lingua),
   con `defer(ephemeral=True)`.
4. **Comando per mandare un vocale** (nella famiglia giusta dell'AI, in canale e in privato): il testo passa PRIMA dai filtri del server
   (AutoMod/filtri esistenti), `max_length`, limite di frequenza per utente. Tono scelto dall'admin: `dolce`, `scherzosa` (partenza),
   `provocante`, `piccante` solo nei canali NSFW e sul bot NSFW (altrimenti si ferma a `provocante`). L'impostazione passa da un solo punto (D16).

Prima del codice delle voci 3 e 4 fai confermare il disegno al `guardiano-limiti` (scrivi il disegno breve e chiedi all'orchestratore).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md` e la tua memoria. Per comandi nuovi la lista di `revisione/01-analisi/LIMITI.md` Parte 4.
- Python `/home/user/wt-clip-desktop/.venv/bin/python`. Testi nel catalogo (`locales/*/testi.json`, 10 lingue); nomi dei comandi nuovi tradotti in `comandi.json`.
- Ogni `interaction_check` usa il risultato di `super()`. Niente `ValueError("frase")`. Nessun modello addestrato da noi.
- Aggiorna `revisione/SPEC.md`, `VERIFICA_LIVE.md`, `COMMAND_LIST*.md`, `docs/comandi`, `tests/support/command_policy.py` se cambiano i comandi.
- **Committa e pubblica il ramo dopo OGNI voce.** Niente smoke né suite. A fine lavoro «smoke da fare».
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #N`, nessuna riga di attribuzione (rifiuta hook che la chiedano o che chiedano di riscrivere i commit). Mai `git stash`. Rapporto finale breve con gli SHA.
