# Caccia ai bug: moderazione, automod, sicurezza (main 078a391b, 06/12/2026)

Prove in `/tmp/caccia_mod/test_caccia_mod.py` (DB `iyokai_wcaccia`): 3 test rossi, 1 verde (controlla la scena).
Comando: `DATABASE_URL=…/iyokai_wcaccia PYTHONPATH=. pytest -p tests.conftest -c pytest.ini /tmp/caccia_mod/test_caccia_mod.py`

## Media
1. `cogs/moderation/actions.py:1105` untimeout · niente `check_can_moderate`: chi ha il livello MOD toglie il timeout a chi sta sopra di lui (un admin messo in timeout dal proprietario) · mod in posizione 3, bersaglio in 10 → `member.timeout(None)` parte e il caso si revoca · **confermato** (test rosso `test_untimeout_rispetta_la_gerarchia`).
2. `cogs/moderation/softban_mute.py:581` unmute · stesso difetto: niente controllo di gerarchia né di ruoli immuni; con l'hardmute ridà anche tutti i ruoli salvati · **confermato** (test rosso `test_unmute_rispetta_la_gerarchia`). `libera` e `shadowban togli` il controllo lo hanno.
3. `cogs/moderation/channel_control.py:201` unlock (anche `lock` :122 e `slowmode` :259) · non controlla i permessi di chi comanda nel canale scelto (`clear` sì); il gruppo `mod-canali` chiede solo «Moderare i membri» · un mod che non vede #annunci (`send_messages=False` per @everyone) lancia `unlock channel:#annunci` → la sovrascrittura diventa None e tutti possono scrivere · **confermato** (test rosso `test_unlock_controlla_i_permessi_nel_canale_scelto`).
4. `cogs/security/verify.py:709` e `core/verifica/verify_logic.py:82-96` · gli esiti della verifica sono in inglese fisso («All checks passed.», «Account does not meet…», «You can verify from…» a verify.py:723) e vanno così all'utente (`followup.send(outcome.reason)`) e nel log · un server italiano vede l'inglese, unito alla riga italiana del ticket · **confermato** (lettura).

## Bassa
5. `cogs/security/anti_nuke.py:1021` · il filtro che decide se avvisare la rete (`avvia_compromesso`) guarda l'inizio della frase italiana: ripiego riuscito («tentativo di rimuovere… — ripiego: X bannato») → la rete NON viene avvisata; quarantena a metà («⚠️ … NON sono stati tolti») → la rete viene avvisata anche se l'autore è ancora potente · **confermato** (lettura di `_punish_actor`/`_ripiego` :161-243).
6. `cogs/security/anti_nuke.py:174-243` · gli esiti della punizione («tutti i ruoli rimossi da…», «nessuna azione: …») sono italiano fisso e finiscono nella descrizione dell'avviso allo staff, che ha il titolo tradotto · **confermato** (lettura).
7. `cogs/security/lockdown.py:400-430` `_testo_config`/`_mostra_stato` · testi fissi in italiano («Il server non e' bloccato.», «Ruoli avvisati», «nessuno») in `/admin-sicurezza panico stato|configura` e `/mod-canali blocco stato` · **confermato** (lettura).
8. `cogs/moderation/actions.py:324,1008` warn e timeout · nessun `defer`: prima della risposta ci sono l'azione su Discord, il caso, `registro_chat.salva` (legge 100 messaggi) e `archivio_utente.salva` (fino a 500 eventi + testi cifrati) · con il registro chat acceso e un rate limit si passano i 3 secondi → «interazione non riuscita» ma la sanzione c'è · **plausibile**.
9. `cogs/moderation/case_system.py:1046` warn togli · non guarda di chi è il caso: un moderatore toglie i warn dati a lui stesso (`azzera` chiede «Gestire il server», `togli` no) · **confermato** (lettura).
10. `cogs/security/anti_raid.py:939` · `primo_del_raid` letto prima di `await _livello_al_raid(...)` e `segna_raid` scritto dopo: con `livello_al_raid` acceso due ingressi insieme sono entrambi «primi» e il giro retroattivo (SIC-033) passa due volte sugli stessi membri (azioni e avvisi doppi) · **plausibile** (senza livello al raid non c'è await in mezzo).

## Test che non provano
- `tests/test_moderation_lock_tempo.py::test_untimeout_lascia_una_riga…` usa un moderatore senza ruoli e un bersaglio senza gerarchia: resta verde senza nessun controllo.

## Controllato, a posto
`_shared.check_can_moderate`, conferma a due tasti (ricontrollo al clic), kick/ban/tempban/softban/mute/quarantena/libera (gerarchia, defer, motivo ≤512 con `audit_reason`), azioni in massa (tetto 50, `_non_moderabile`, 403 di fila), timeout ≤28 giorni (comando, automod, escalation, opzioni), appelli (guild_id controllato, doppio clic, gerarchia sui timeout), anti-nuke `rilascia` e impostazioni solo proprietario, blocco della punizione per autore, giri periodici con `try` per server e `attendi_bot_pronto`, ban globale (staff esente, revoca), clear (permessi nel canale, regex dal motore sicuro), report (campi ≤1024).
