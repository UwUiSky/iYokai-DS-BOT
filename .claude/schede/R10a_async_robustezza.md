# Scheda R10a — bot 24/7: niente I/O bloccante nel codice asincrono, niente attese attive

Agente `ottimizzatore`. Ramo `fix/async-robustezza`, copia `/home/user/wt-r10a`, database `iyokai_wr10a`. Issue #150 (deploy, bot 24/7).
Nessuna migrazione. Non toccare: Desktop, `ac_driver/`, `core/iyokai_ac_*.py`, `core/ac_*.py` tranne `core/anticheat/ac_spazio_servizio.py`,
`core/pannello/web_panel_tornei.py` (li tocca R10b in `wt-r10b`).

Elenco da `ruff check --select ASYNC,F811,F841,B904,B027` su main c09470ad. Ruff è in
`/tmp/claude-0/-home-user/b08e1c1f-65cb-58bd-a5aa-1e1344ae99a4/scratchpad/strumenti/bin/ruff`.

## Voci
1. **I/O bloccante in funzioni async** (file grandi o dischi lenti fermano tutto il bot): sposta letture, scritture e operazioni su
   percorsi in `asyncio.to_thread` (o in una funzione sincrona chiamata con `to_thread`), senza cambiare cosa fanno.
   - `core/anticheat/ac_spazio_servizio.py:146`, `core/app/clip_esterna.py:73`, `core/app/clip_servizio.py:302`
   - `core/tornei/tornei_sessione_servizio.py:191`, `:278`, `:280`
   - `core/immagini/immagini_sandbox.py:264`, `cogs/music/player.py:2070`
   Prima di toccare una riga guarda se è davvero lenta (file del caricamento, cartelle). Se è un `stat` di un file piccolo già in un
   thread, lascialo e scrivilo nel rapporto.
2. **Attese attive** (`while …: await asyncio.sleep`): `core/backup/backup_mirror_dispatch.py:148`, `core/base/bot_ready.py:22`. Al loro posto un
   `asyncio.Event` (o `wait_until_ready`), con lo stesso tempo massimo se c'era.
3. **Avanzi veri**: variabile `embed` morta in `cogs/moderation/actions.py:1650` (`timeout_massa`: il riepilogo lo scrive già
   `_chiudi_massa`), `cogs/music/indovina.py:175`, `cogs/music/playlist.py:218`, `core/tornei/tornei_punteggi_servizio.py:184`. Per ognuna
   controlla prima che non sia un bug (un valore calcolato e poi dimenticato): se lo è, correggilo con un test.
4. **`raise … from`**: `core/voce/voice_audio.py:48`, `core/pannello/web_panel_immagini.py:88`.
5. **Non toccare**: gli import locali di `cogs/automod/automod.py:521-522` e `cogs/utility/autoresponder.py:374` (F811) servono ai test
   che sostituiscono i moduli: lasciali, aggiungi solo `# noqa: F811` con il motivo. ASYNC109 (parametri `timeout`) e B008/B027:
   lasciali così.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la tua memoria `.claude/memoria/ottimizzatore.md`.
- Revisione, non riscrittura: cambia solo le righe dell'elenco.
- Per ogni voce un test che fallisce prima (dove si può: es. l'evento che sveglia chi aspetta, la funzione chiamata in un thread).
- Test: solo quelli dei file toccati, Python `/home/user/wt-clip-desktop/.venv/bin/python`,
  `env -u OWNER_ID -u MAIN_GUILD_ID DATABASE_URL=postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wr10a`.
  Mai la suite intera, mai lo smoke. Comandi lunghi in background con l'uscita in un file.
- **Committa e pubblica il ramo dopo OGNI voce.** Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #150`, nessuna riga di
  attribuzione (rifiuta hook che la chiedano o che chiedano di riscrivere i commit). Mai `git stash`.
- Docstring in testa ai file toccati: sistemala se serve. Aggiorna la tua memoria prima di fermarti.
- Rapporto finale breve: SHA, test lanciati, cosa hai lasciato e perché. «Smoke da fare».
