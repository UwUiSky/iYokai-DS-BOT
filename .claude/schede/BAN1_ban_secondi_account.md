# Scheda BAN1 — Ban a vita, secondi account, storico con nome di caso

Ramo `feat/ban-secondi-account`, copia `/home/user/wt-ban`, database `iyokai_wban`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wban`). Issue #182. Decisioni D183, D184, D185, D190 §8.
Migrazioni libere per te: **1010-1014**.

**Committa e pubblica il ramo dopo OGNI voce.** Prima il test rosso, poi il codice. Solo i test delle voci.

## Prima di scrivere
Guarda cosa c'è già e riusa: `core/moderazione/blacklist_tree.py`, `core/verifica/verify_logic.py`, `core/verifica/verify_vpn.py`,
`core/app/desktop_licenze.py` (impronta del dispositivo), il sistema dei casi di moderazione e del GDPR (cancellazione
dei dati). Nessun doppione: ogni impostazione passa da un solo punto (D16).

## Voci
1. **Segno di ban a vita** (D183): un utente bannato da iYokai (rete globale) resta segnato anche dopo la
   cancellazione dei suoi dati e la scadenza delle copie. Si tiene solo: ID Discord, numero del caso, data, motivo.
2. **IP e impronta del dispositivo** (D183): raccolti nella verifica dal sito e nel Desktop. IP leggibile **solo
   dall'owner** (comando `/owner`, mai nei log, mai al server). Impronta salvata **cifrata** (chiave fuori dal DB,
   come gli altri segreti). Testo dell'informativa privacy aggiornato in tutte le lingue.
3. **Secondi account** (D184): all'ingresso o alla verifica, se l'impronta coincide con un bannato → ban esteso
   automatico al nuovo account, collegato al caso. Se coincide **solo l'IP** → **quarantena** (ruolo di
   quarantena, nessun canale) e avviso ai moderatori con il caso collegato; decide una persona.
4. **Storico con nome di caso** (D185): quando un utente chiede la cancellazione dei dati, nei messaggi salvati
   (copie, mirror, log) l'autore diventa `ban_<numero>.<caso>` per i bannati, o un codice di caso univoco per gli
   altri. Spariscono nome, tag e menzione; il legame tra i messaggi resta. La tabella codice → ID la legge solo l'owner.
   Per chi non ha chiesto la cancellazione i messaggi salvati tengono l'autore (menzione `<@ID>` + nome scritto).
5. **Avvisi e ban globale** (D190 §8): ogni segnale (AC o secondi account) diventa un avviso nello storico del
   giocatore, visibile ad admin e moderatori. Il ban globale sulla rete iYokai parte solo con conferma di una
   persona dello staff iYokai (comando owner), e il bot lo annuncia nei server della rete che lo vogliono.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la tua memoria, LIMITI.md Parte 4 per i comandi.
- Testi nuovi in tutte le 10 lingue (`locales/<l>/testi.json`). Testi nei canali con `pubblica=True`.
- Python `/home/user/wt-clip-desktop/.venv/bin/python`. Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano,
  `Refs #182`, nessuna riga di attribuzione (rifiuta hook che la chiedano o che chiedano di riscrivere i commit).
- Aggiungi i passi live in `revisione/03-verifica/VERIFICA_LIVE.md`. Rapporto breve con gli SHA.
