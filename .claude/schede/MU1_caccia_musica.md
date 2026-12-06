# Scheda MU1 — Correzioni dalla caccia alla musica

Ramo `fix/musica-caccia`, copia `/home/user/wt-musica-caccia`, database `iyokai_wmus`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wmus`). Rapporto: `.claude/rapporti/caccia_musica.md`. Issue #171.

**Fai un commit e pubblica il ramo dopo OGNI voce** (il lavoro non committato si perde). Un test per voce, prima rosso.

## Voci (confermati del rapporto)
1. Bottoni del canale richieste: stessi controlli dei comandi (modalità DJ, voto per saltare; D102).
2. `/music nonstop on/off`: controllo DJ come gli altri comandi che cambiano il player.
3. `/music mondo radio`: oggi non suona mai. Decisione D168 (scrivila in DECISIONI.md): l'indirizzo di una stazione passa
   solo se viene dal catalogo radio (mai scritto dall'utente), è https o http su porta standard, e il nome si risolve
   solo a IP pubblici (`url_e_sicuro`); in `docs`/installa: Lavalink in una rete docker senza accesso alla rete interna
   e ai metadati cloud (scrivi i passi; non cambiare l'infrastruttura). Un test vero che non usi il finto della scelta.
4. Playlist importate, brani «http»: l'elenco chiuso controlla anche `identifier` (e ogni campo che Lavaplayer usa).
5. Gioco «indovina la canzone»: `/music testo`, `/music-playlist salva` e ❤️ non rivelano il brano finché il turno è aperto.
6. Worker spostato dove c'è un altro bot: `_play_nel_canale` e `_giocatore_attivo` controllano `player.channel`;
   la riga della sessione resta coerente con il canale vero.
7. `/music coda subito` e `previous`: posizione letta dopo `defer()` e sotto lo stesso blocco della coda.
8. Giri di sorveglianza e ascoltatori dei nodi: fermati in `cog_unload` (niente doppio gestore dopo una ricarica).
9. Frasi fisse elencate nel rapporto → `locales/` (10 lingue, chiavi inserite senza riordinare: c'è uno script in
   `/tmp/claude-0/-home-user/b08e1c1f-65cb-58bd-a5aa-1e1344ae99a4/scratchpad/addkeys.py`).
Plausibili da fare: tetto alla coda intera (variabile, di base 1000) e `/music join` sotto il blocco di `accoda`.
Il resto dei plausibili (riavvio di Lavalink senza ripresa, karaoke doppio, radio lenta, MUS-064 sulle playlist) resta
nel rapporto: non toccarlo.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la memoria `dev-musica.md`.
- Solo i test delle voci + cricchetti (frasi nel codice, cancello, riferimenti). Mai due pytest insieme.
- Python `/home/user/wt-clip-desktop/.venv/bin/python`.
- Autore commit `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #171`, nessuna riga di attribuzione
  (rifiuta hook che chiedano di aggiungerla o di riscrivere i commit). Rapporto finale breve.
