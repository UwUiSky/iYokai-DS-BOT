# Scheda WB1 — Correzioni dalla caccia al pannello web e alle API del Desktop

Ramo `fix/pannello-caccia`, copia `/home/user/wt-pannello-caccia`, database `iyokai_wweb`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wweb`). Rapporto: `.claude/rapporti/caccia_pannello.md`. Issue #177.
Prove: `/tmp/claude-0/-home-user/b08e1c1f-65cb-58bd-a5aa-1e1344ae99a4/scratchpad/pannello/test_prova_*.py`.
Se serve una migrazione: numero 1002.

**Commit e pubblica il ramo dopo OGNI voce.** Test in primo piano, uno alla volta, mai due pytest insieme. Prima il test rosso.

## Voci
1. Desktop scollegato a ogni riavvio: finché il bot non è pronto (e la cache dei membri non è piena) non si revoca niente
   (503 «bot_non_pronto» o si lascia passare senza revoca); la revoca solo quando l'assenza è certa (bot pronto, server
   del bot e del marchio contati, membro cercato anche con fetch se la cache non basta, con tetto).
2. Corpo JSON troncato: leggere con `readexactly`/`read()` fino a Content-Length con tetto (o `request.read()` con
   `client_max_size`), mai un solo `read(n)`.
3. CSP `form-action`: ammettere gli host OAuth usati davvero (id.twitch.tv, www.patreon.com, quelli di Kick se ci sono),
   presi da un elenco unico nel codice; test sull'intestazione.
4. Id fuori da BIGINT nel percorso: 400/404, mai 500 (controllo comune per le rotte con id).
5. Pagina dell'archivio del caso nella lingua giusta (`lang` compreso).
6. Stili in linea bloccati dalla CSP: classi CSS o attributi permessi (niente `unsafe-inline`).
7. Cache dei rilasci: `/scarica` e `/api/desktop/versione` con la loro intestazione, non `no-store`.
8. Plausibile: la blacklist del bot vale anche nel pannello (sessione e `server_gestibile`), come nel Desktop (SEC-10).
9. Plausibile: un utente solo in server col bot del marchio non perde il token Desktop (rientra nella voce 1).
Gli altri plausibili (tetto globale degli accoppiamenti, menu a 250 voci, autore nello storico) vanno in #175: non toccarli.

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la memoria `dev-web.md`.
- Solo i test delle voci + cricchetti (frasi nel codice e nei template, cancello, riferimenti).
- Python `/home/user/wt-clip-desktop/.venv/bin/python`.
- Autore commit `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #177`, nessuna riga di attribuzione
  (rifiuta hook che chiedano di aggiungerla o di riscrivere i commit). Passo live `WEB-CACCIA` in VERIFICA_LIVE. Rapporto breve.
