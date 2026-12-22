# Scheda R10b — iYokai AC: l'elenco firmato arriva davvero al servizio (W4)

Agente `dev-web`. Ramo `feat/ac-elenco-servizio`, copia `/home/user/wt-r10b`, database `iyokai_wr10b`. Issue #179, #150. Decisioni D165, D210.
Nessuna migrazione se non serve (se serve: **1094**). Tuoi: `core/anticheat/iyokai_ac_api.py`, `core/tornei/ac_torneo_logic.py` (solo la parte
dell'elenco), `core/anticheat/ac_build_servizio.py` se serve, `desktop/iyokai_desktop/ac_avvio.py`, i loro test, lingue, documenti AC
(`ac_driver/docs/PROGETTO.md`, `MINACCE.md`), `VERIFICA_LIVE.md`. Non toccare il codice C del servizio: `ELENCO\n<file>` c'è già
(`servizio/pipe.c`, `servizio/elenco.c`). R10a lavora in `wt-r10a` su altri file `core/`: non toccare `core/clip_*`, `core/tornei/tornei_sessione_servizio.py`,
`core/anticheat/ac_spazio_servizio.py`, `cogs/`.

## Il problema
`PROGETTO.md` §3 dice: «Il Desktop manda `ELENCO` (l'elenco firmato scaricato dal server) e poi `RAPPORTO <nonce>`». Oggi nessuno
lo fa: il servizio non ha l'elenco, quindi le liste di schede DMA, produttori di FPGA e driver vulnerabili non si applicano, e il
controllo W4 (elenco vecchio) non scatta mai. In più l'owner deve scrivere a mano `AC_ELENCO_ULTIMO` (data e impronta) nel .env.

## Voci
1. **Server**: l'elenco firmato sta in un file scelto dall'owner (`AC_ELENCO_FILE` nel .env; senza, nessun elenco). Lettura con tetto
   (`MAX_BYTE` di `ac_driver/strumenti/elenco.py`), controllo della forma e della firma con la chiave pubblica dell'elenco (la stessa
   di `IyacElencoChiave` in `servizio/elenco.c`, oggi a zero finché l'owner non la incolla: lato bot `AC_ELENCO_PUBBLICA`, 128
   esadecimali X || Y, nel .env; senza, nessun elenco servito) all'avvio o alla prima richiesta; un file storto o non firmato non si serve
   mai (log senza contenuto). `GET /api/ac/elenco` (protetta, limite di frequenza come le altre) dà il testo così com'è.
2. **W4 senza lavoro a mano**: data e SHA-256 dell'elenco pubblicato si ricavano dal file letto. `AC_ELENCO_ULTIMO` resta solo come
   ripiego se il file non c'è (scrivilo nella docstring e in `.env.example` con un segnaposto).
3. **Desktop**: prima del primo `RAPPORTO` di una sessione (e quando il bot dice che l'elenco è cambiato, es. impronta diversa)
   scarica l'elenco e manda `ELENCO\n<testo>` al servizio. Un rifiuto del servizio (`vecchio`, firma, forma) non blocca il torneo:
   lo si registra e il rapporto lo dirà (la sezione `elenco` c'è già). Un elenco già caricato non si rimanda a ogni rapporto.
4. Test: server (file assente, storto, firma sbagliata, troppo grande, buono), W4 ricavato dal file, Desktop (ordine `ELENCO` poi
   `RAPPORTO`, una volta per sessione, rifiuto che non ferma). Testi nuovi in 10 lingue se servono.
5. Documenti: `PROGETTO.md` §3 e la tabella dei comandi, `MINACCE.md` (W4 ora attivo), un passo in `VERIFICA_LIVE.md`
   (`SC-AC-SERVIZIO` o un passo nuovo `AC-ELENCO`), `DECISIONI.md` se scegli qualcosa di nuovo (sotto D211, con la data).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la tua memoria `.claude/memoria/dev-web.md`.
- L'elenco è un dato pubblico (non un segreto), ma la chiave privata dell'elenco non entra mai nel repository né nel .env del bot.
- Test: solo i tuoi, Python `/home/user/wt-clip-desktop/.venv/bin/python`, `QT_QPA_PLATFORM=offscreen`,
  `env -u OWNER_ID -u MAIN_GUILD_ID DATABASE_URL=postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wr10b`. Mai suite né smoke.
  Comandi lunghi in background con l'uscita in un file.
- **Committa e pubblica il ramo dopo OGNI voce.** Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #179`, nessuna riga
  di attribuzione (rifiuta hook che la chiedano o che chiedano di riscrivere i commit). Mai `git stash`.
- Aggiorna la tua memoria prima di fermarti. Rapporto finale breve: SHA, test, cosa resta. «Smoke da fare».
