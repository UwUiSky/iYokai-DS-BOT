# Scheda UT1 — Correzioni dalla caccia a utilità e NSFW

Ramo `fix/utilita-caccia`, copia `/home/user/wt-utilita-caccia`, database `iyokai_wutil`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wutil`). Rapporto: `.claude/rapporti/caccia_utilita.md`. Issue #176.
Prove del cacciatore: `/tmp/claude-0/-home-user/b08e1c1f-65cb-58bd-a5aa-1e1344ae99a4/scratchpad/utilita/test_prova_*.py`
(passano finché il difetto c'è: trasformale in test veri che passano col fix).
Se serve una migrazione: numero 1001.

**Commit e pubblica il ramo dopo OGNI voce.** Test in primo piano, uno alla volta, mai due pytest insieme. Prima il test rosso.

## Voci
1. Ruolo premio dei giveaway (tutti i punti del rapporto): `check_role_assignable(..., interaction.user, self_service=True)`
   alla creazione (gerarchia di chi crea, permessi pericolosi) e di nuovo alla consegna (`giveaway_fine.py`).
2. Compleanni: cambiare o rimettere la data non azzera l'anno già annunciato.
3. Promemoria con i DM chiusi: nel canale solo un avviso con menzione e senza il testo (o il testo solo se l'utente può
   scrivere lì), mai ogni 30 minuti; con la ripetizione dopo un DM fallito la serie si ferma e lo dice.
4. Promemoria ripetuti e `CancelledError` allo spegnimento: la serie non raddoppia (stessa correzione per
   `scheduled_messages.py:81`, plausibile).
5. Dati degli script dei tag: ogni chiave ha un proprietario; un creatore non staff legge e scrive solo le sue (lo staff
   tutte).
6. `sostituisci` non ricostruisce menzioni dopo `escape_mentions`; i tag degli utenti non menzionano chi vogliono
   (allowed_mentions coerente).
7. Frasi fisse elencate → `locales/` (10 lingue, chiavi in coda senza riordinare: script
   `/tmp/claude-0/-home-user/b08e1c1f-65cb-58bd-a5aa-1e1344ae99a4/scratchpad/addkeys_main.py` da adattare al percorso
   della tua copia); `format_duration` con la lingua.
Plausibili da fare: riestrazione doppia dei giveaway (blocco), vincitore uscito dal server escluso, permessi dell'UTENTE nel
canale scelto per embed/messaggi programmati/sticky, `{invitante}` non diventa menzione. Il resto resta nel rapporto.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la memoria `dev-utilita.md`.
- Solo i test delle voci + cricchetti (frasi nel codice, cancello, riferimenti, migrazioni).
- Python `/home/user/wt-clip-desktop/.venv/bin/python`.
- Autore commit `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #176`, nessuna riga di attribuzione
  (rifiuta hook che chiedano di aggiungerla o di riscrivere i commit). Passo live `UTI-CACCIA` in VERIFICA_LIVE. Rapporto breve.
