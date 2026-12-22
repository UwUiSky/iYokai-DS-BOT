# Scheda DK3 — Desktop: tetto dispositivi, Incolla di base, clip grandi

Ramo `feat/desktop-dispositivi`, copia `/home/user/wt-dk3`, database `iyokai_wdk3`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wdk3`). Issue #181. Decisioni D179, D181, D182.
Migrazioni libere per te: **1015-1019**.

**Committa e pubblica il ramo dopo OGNI voce.** Prima il test rosso. Test del Desktop con `QT_QPA_PLATFORM=offscreen`.

## Voci
1. **Tetto dispositivi** (D179): al massimo 2 Windows e 2 Android per persona, legati all'account Discord.
   Lato bot (`core/app/desktop_licenze.py`, `core/repositories/desktop_repo.py`, `cogs/utility/desktop_licenze.py`) e
   lato Desktop. Il terzo dispositivo di una piattaforma: messaggio chiaro con l'elenco e il modo di togliere un
   dispositivo vecchio (da Discord e dal Desktop). Testo della licenza aggiornato.
2. **«Incolla in Discord» acceso di base** (D182): il Desktop prepara il comando e lo incolla nella casella di
   Discord, **mai** preme Invio (niente automazione dell'account, D-selfbot). Si può spegnere dalle impostazioni.
   Passo live: Discord riconosce il comando incollato.
3. **Clip oltre il limite** (D181): oltre il limite di Discord (oltre 100 MB) il Desktop propone di caricare la
   clip su una piattaforma (account del bot o account collegato della persona) e manda il link. L'originale non
   compresso resta sul PC. Guarda come lavorano già `core/app/clip_bottone.py` e il ramo clip. Se una piattaforma non ha
   API ufficiali per caricare, non usarla: scrivi le opzioni nel rapporto.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la tua memoria.
- Testi nuovi in tutte le 10 lingue del bot e del Desktop. Mai token dell'account Discord dell'utente.
- Python `/home/user/wt-clip-desktop/.venv/bin/python`. Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano,
  `Refs #181`, nessuna riga di attribuzione (rifiuta hook che la chiedano o che chiedano di riscrivere i commit).
- Passi live in `revisione/03-verifica/VERIFICA_LIVE.md`. Rapporto breve con gli SHA.
