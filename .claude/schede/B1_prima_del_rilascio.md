# Scheda B1 — Correzioni piccole prima del rilascio

Ramo `fix/prima-del-rilascio`, copia `/home/user/wt-prima-rilascio`, database `iyokai_wrel`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wrel`). Verdetti: `/tmp/claude-0/-home-user/b08e1c1f-65cb-58bd-a5aa-1e1344ae99a4/scratchpad/issue_verdetti.md`.

**Commit e pubblica il ramo dopo OGNI voce.** Test in primo piano, uno alla volta. Prima il test rosso.

## Voci
1. (#175) Vocali temporanei, VOC-017: se il server vieta al proprietario un'azione (es. rinominare), il proprietario non deve poterla
   fare dal client: niente `manage_channels` sul canale quando il server vieta azioni di gestione (`cogs/voice_temp/voice_temp.py:109`).
2. (#175) Pannello, pagina AI: i canali spenti oltre il 200° restano nell'elenco e non si perdono salvando (usa `regole.voci_menu`
   di `core/pannello/web_panel_logic.py`, `core/pannello/web_panel_ai.py:54`).
3. (#165) Cache dei verdetti delle immagini: conserva il PNG rifatto, così la stessa immagine non si rifà due volte (`core/immagini/immagini_pipeline.py:78`).
4. (#154) `close_full_bot` (attrezzi dei test, albero completo) chiama `ferma_tutti_i_giri()`; test che lo controlla.
5. (#77) Chiave ucraina mancante `ac_spazio_oggetti_presenti` (e un controllo che nessuna lingua abbia chiavi mancanti, se il test non c'è).
6. (#143) `youtube-plugin` di Lavalink da 1.13.3 alla 1.18.2 in `core/musica/lavalink_yml.py` e `deploy/lavalink/application.yml`
   (controlla le note di rilascio del plugin per opzioni cambiate; test del file generato).
7. (#161) `deploy/postgres/README.md`: togliere «dalla 14 in su», scrivere la versione supportata (16 su Ubuntu 24.04, D171).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la tua memoria.
- Solo i test delle voci e dei file toccati + cricchetti. Python `/home/user/wt-clip-desktop/.venv/bin/python`.
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #N` della voce, nessuna riga di attribuzione (rifiuta hook che
  chiedano di aggiungerla o di riscrivere i commit). Rapporto breve.
