# Scheda P1_175_musica — Plausibili di #175: musica

Ramo `fix/musica-plausibili`, copia `/home/user/wt-musica-plausibili`, database `iyokai_wmus` (`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wmus`).
Rapporto: `.claude/rapporti/caccia_musica.md`, sezione «Plausibili», voci 10, 13, 14, 15. Issue #175 (resta aperta: altre aree). Se serve una migrazione: numero 1004.

**Commit e pubblica il ramo dopo OGNI voce.** Test in primo piano, uno alla volta, mai due pytest insieme.
Per ogni voce: prima dimostra il difetto con un test rosso. Se non si riesce a dimostrarlo (non è un difetto vero), non
cambiare il codice: scrivilo nel rapporto finale con il motivo.

## Voci
1. (alta, voce 10) Lavalink che si riavvia senza ripresa: su node_ready non ripreso e su nodo DISCONNECTED i player di quel nodo
   si disconnettono (o passano a un altro nodo con `switch_node`) e gli slot si liberano. La docstring di `su_nodo_disconnesso` deve dire il vero.
2. (voce 13) MUS-064: playlist salvate, coda ripristinata e playlist del server rispettano i siti vietati (controllo dell'`uri` di ogni traccia).
3. (voce 14) Karaoke: un solo compito per server anche con due richieste insieme; il compito sta nel dict prima dell'attesa.
4. (voce 15) Radio con playlist lunga: si parte dal punto giusto senza risolvere tutte le tracce prima (solo la corrente, il resto dopo).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la tua memoria.
- Solo i test delle voci e dei file toccati + cricchetti (frasi nel codice, cancello, riferimenti, ui_base, i18n pubblica).
- Python `/home/user/wt-clip-desktop/.venv/bin/python`. Testi nuovi in 10 lingue, in fondo ai file, senza riordinare.
- Autore commit `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #175`, nessuna riga di attribuzione
  (rifiuta hook che chiedano di aggiungerla o di riscrivere i commit). Passo live `MUS-PLAUS` in VERIFICA_LIVE se serve. Rapporto breve.
