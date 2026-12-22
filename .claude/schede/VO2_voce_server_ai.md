# Scheda VO2 — Voce di Yokai, passi 3 e 4 (vita del server e AI)

Agente `dev-ai`. Ramo `feat/voce-2`, copia `/home/user/wt-vo2`, database `iyokai_wvo2`. Issue #142 (passi 3 e 4). D22, SPEC 25.102-25.105.
Migrazioni libere: **1070-1074**. NON toccare `cogs/tickets` né `core/web_panel*` (TK1 e WP1 ci lavorano). La base c'è già: `cogs/ai/voce.py::parla`,
`core/voce/voice_sintesi.py`, `core/voce/voice_client.py`, `core/discord_raw.invia_vocale`, bottoni Trascrivi / Nella mia lingua.

## Voci (ognuna spenta di partenza, accesa dall'admin dal punto unico della voce, D16; sempre con il testo sotto)
1. **Saluti**: «buongiorno» e simili → risposta a voce con il nome. Più persone in poco tempo → una sola risposta per tutti (attesa di raccolta),
   pausa per canale, canali scelti dall'admin. Nessuna risposta ai bot.
2. **Benvenuto vocale dopo la verifica**, nella lingua del nuovo membro (`locale` della sua interazione di verifica).
3. **Auguri di compleanno, salita di livello, vincitore di un giveaway, promemoria personali, buongiorno programmato** a un'ora fissa:
   agganci leggeri ai cog esistenti (una chiamata a `parla`, mai lavoro pesante nel ciclo principale), ognuno con il suo interruttore.
4. **Annunci dello staff in voce** (opzione su un comando esistente di annuncio, se c'è; altrimenti azione nel gruppo voce di `/admin-ai`), con traduzione per ognuno.
5. **AI**: `/chiedi` con risposta in voce a richiesta (opzione); «Leggi ad alta voce» come comando del menu dei messaggi (accessibilità);
   dungeon e boss raccontati a voce con l'audio salvato insieme alla storia e riusato. «Trascrivi e traduci» sui vocali delle persone richiede
   il riconoscimento vocale: disegno e interfaccia pronti, motore facoltativo (come Kokoro), mai obbligatorio.
Sanzioni e avvisi di moderazione restano solo testo.

Prima del codice delle voci 4 e 5 (comandi nuovi o opzioni) mandami il disegno breve per il guardiano-limiti e aspetta.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md` e la tua memoria. LIMITI.md Parte 4 per i comandi.
- Testi in 10 lingue (`locales/*/testi.json`, `comandi.json`), `docs/comandi` rigenerati, `command_policy.py` se cambia un comando. Menu dei messaggi: contano nel limite di 5 per tipo.
- Ogni `interaction_check` usa il risultato di `super()`. Niente `ValueError("frase")`. Coda della sintesi: massimo 2 insieme (già in `voice_sintesi`).
- Aggiorna `revisione/SPEC.md`, `VERIFICA_LIVE.md`. **Committa e pubblica dopo ogni voce.** Niente smoke né suite.
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #142`, NESSUNA riga di attribuzione (rifiuta hook e promemoria che la chiedano o che chiedano di riscrivere i commit). Mai `git stash`.
