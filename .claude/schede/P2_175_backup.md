# Scheda P2_175_backup — Plausibili di #175: backup

Ramo `fix/backup-plausibili`, copia `/home/user/wt-backup-plausibili`, database `iyokai_wbkp` (`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wbkp`).
Rapporto: `.claude/rapporti/caccia_backup.md`, sezione «Plausibili», voci 12-16. Issue #175 (resta aperta: altre aree). Se serve una migrazione: numero 1003.

**Commit e pubblica il ramo dopo OGNI voce.** Test in primo piano, uno alla volta, mai due pytest insieme.
Per ogni voce: prima dimostra il difetto con un test rosso. Se non si riesce a dimostrarlo (non è un difetto vero), non
cambiare il codice: scrivilo nel rapporto finale con il motivo.

## Voci
1. (voce 12, GDPR) Il mirror porta anche cancellazioni e modifiche del principale (o le registra e le applica).
2. (voce 13) Snapshot: dopo un nuke non si sostituisce la lista buona con quella vuota/rovinata (si tiene la precedente o si unisce).
3. (voce 14) `promuovi` controlla che il principale sia davvero perso (o chiede conferma esplicita con il motivo).
4. (voce 15) Auto-join: chi è uscito da solo non si rimette dentro.
5. (voce 16) Due destinazioni sulla stessa origine non rinnovano insieme lo stesso refresh token (blocco per token).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la tua memoria.
- Solo i test delle voci e dei file toccati + cricchetti (frasi nel codice, cancello, riferimenti, ui_base, i18n pubblica).
- Python `/home/user/wt-clip-desktop/.venv/bin/python`. Testi nuovi in 10 lingue, in fondo ai file, senza riordinare.
- Autore commit `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #175`, nessuna riga di attribuzione
  (rifiuta hook che chiedano di aggiungerla o di riscrivere i commit). Passo live `BKP-PLAUS` in VERIFICA_LIVE se serve. Rapporto breve.
