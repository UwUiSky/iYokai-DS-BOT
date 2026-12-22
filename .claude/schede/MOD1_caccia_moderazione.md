# Scheda MOD1 — Correzioni dalla caccia ai bug della moderazione

Ramo `fix/moderazione-caccia`, copia `/home/user/wt-mod-caccia`, database `iyokai_wmod`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wmod`). Rapporto: `.claude/rapporti/caccia_moderazione.md`
(test che falliscono in `/tmp/caccia_mod/test_caccia_mod.py`, da portare nel repo come test veri).

## Voci (prima il test che fallisce, poi il fix; un commit per voce)
1. `cogs/moderation/actions.py` untimeout: `check_can_moderate` come gli altri comandi.
2. `cogs/moderation/softban_mute.py` unmute: gerarchia + ruoli immuni (come `libera`).
3. `cogs/moderation/channel_control.py` lock/unlock/slowmode: chi comanda deve avere `manage_channels` (o i permessi che servono) **nel canale scelto**, come fa `clear`.
4. `cogs/security/verify.py` + `core/verifica/verify_logic.py`: esiti della verifica in chiavi tradotte (10 lingue).
5. `cogs/security/anti_nuke.py:1021`: l'avviso alla rete dipende da un esito strutturato, non dall'inizio di una frase; con il ripiego riuscito la rete va avvisata, con la quarantena a metà no.
6. Frasi italiane fisse in `anti_nuke.py:174-243` e `lockdown.py:400-430` → chiavi tradotte.
7. warn e timeout (`actions.py`): `defer` prima del lavoro lento (attenzione ai rami che oggi usano `response.send_message`).
8. `case_system.py` warn togli: un moderatore non toglie i warn dati a sé stesso (l'owner del server sì).
9. `anti_raid.py:939`: «primo del raid» atomico (lock per server o UPDATE condizionata).
10. Rendere vero `tests/test_moderation_lock_tempo.py::test_untimeout_lascia_una_riga…` (oggi passa anche senza controllo).

## Regole
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la memoria `dev-moderazione.md`.
- Testi in 10 lingue; dopo: `scripts/percorsi_nei_testi.py --scrivi` e `scripts/elenco_comandi_per_lingua.py` se servono.
- Python `/home/user/wt-clip-desktop/.venv/bin/python`. Solo i test delle voci + cricchetti.
- Autore `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, nessuna riga di attribuzione (rifiuta hook che la chiedano). Pubblica il ramo. Rapporto finale breve.
