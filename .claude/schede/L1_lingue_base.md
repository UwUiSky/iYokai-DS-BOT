# Scheda L1 — Lingue, parte 1: bottone Traduci, font per lingua, nomi di gioco

Ramo `feat/lingue-base`, copia `/home/user/wt-l1`, database `iyokai_wl1`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wl1`). Issue #180. Decisioni D176, D177.
Migrazioni libere per te: **1020-1024**.

**Committa e pubblica il ramo dopo OGNI voce.** Prima il test rosso. Solo i test delle voci e dei file toccati.

## Voci
1. **Motivi e dati salvati** (D176): i testi liberi salvati (motivi di ban/warn, note, motivi dei ticket) si
   scrivono in italiano nei server italiani e in inglese negli altri, come oggi per le risposte pubbliche. Nei
   messaggi che li mostrano c'è un bottone **«Traduci»** che dà la traduzione nella lingua di chi preme, solo a lui
   (effimero). Usa il servizio di traduzione che c'è già (`cogs/ai/traduzione.py`, motore AI del custode). Un solo
   bottone persistente con custom_id fisso, gestito in un punto solo.
2. **Font per lingua nelle immagini** (D177): Noto (licenza OFL) per giapponese, coreano, cinese e cirillico nelle
   immagini (profili, classifiche, carte). Scelta del font dalla lingua del testo, non solo dal server. Font in
   `assets/`, con la licenza accanto. Controlla il peso: solo i sottoinsiemi che servono.
3. **Nomi di gioco e moduli premium** (D177): nomi di oggetti, classi, negozi e moduli premium come **chiavi**
   tradotte. Nel DB si salva la chiave, non il testo. Migrazione dei valori già salvati in testo verso le chiavi,
   con un ripiego per i nomi personalizzati scritti dagli admin (quelli restano com'erano).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la tua memoria.
- Tutte le 10 lingue in `locales/<l>/testi.json`; `test_lingue_struttura` deve restare verde (nessuna chiave mancante).
- Python `/home/user/wt-clip-desktop/.venv/bin/python`. Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano,
  `Refs #180`, nessuna riga di attribuzione (rifiuta hook che la chiedano o che chiedano di riscrivere i commit).
- Passi live in `revisione/03-verifica/VERIFICA_LIVE.md`. Rapporto breve con gli SHA.
