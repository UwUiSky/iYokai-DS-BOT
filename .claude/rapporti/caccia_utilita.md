# Caccia ai bug: utilità e NSFW (06/12/2026, `main` 0e4a4c23)

Solo lettura. Prove nella scratchpad, cartella `utilita/` (`test_prova_*.py`), database `iyokai_wutil`.

## Confermati

1. **Ruolo premio del giveaway senza controlli di sicurezza** · alta
   `core/utilita/giveaway_logic.py:167` (usato in `cogs/leveling/leveling.py:4597`, `4824`, `cogs/utility/conteggio.py:299`, `368`) e `core/utilita/giveaway_fine.py:45`.
   Il controllo guarda solo il bot: non guarda chi crea il giveaway né i permessi pericolosi (`ban_members`, `manage_roles`…), e non lo rifà quando consegna il ruolo.
   Scenario: chi ha il ruolo admin del bot ma non «Gestisci ruoli» crea un giveaway con premio «Moderatore», partecipa da solo e vince. Ora ha un ruolo sopra il suo.
   Correzione: usare `check_role_assignable(guild, ruolo, interaction.user, self_service=True)` alla creazione e `motivo_ruolo_automatico_non_assegnabile` in `dai_ruolo_premio`.

2. **Auguri di compleanno ripetuti senza fine** · media
   `core/repositories/birthday_repo.py:46` (`set_birthday`): se la data cambia, `last_announced_year` torna NULL. Anche togliere la data e rimetterla lo azzera.
   Scenario: oggi è il mio compleanno. Ricevo auguri e ruolo, cambio la data e poi la rimetto: al giro dopo (30 min) arrivano di nuovo ping nel canale e ruolo. Si può ripetere all'infinito. Prova: `test_prova_compleanno.py`.
   Correzione: tenere `last_announced_year` anche quando la data cambia (o annunciare al massimo una volta all'anno per utente). Mettere una pausa sul cambio della data.

3. **Promemoria pubblicato in un canale dove l'utente non può scrivere** · media
   `cogs/utility/reminders.py:122-147` (ripiego) e `:205` (controllo solo con `nel_canale`).
   Scenario: ho i DM chiusi e lancio `/utility reminder set` in #annunci (i comandi slash sono permessi, scrivere no). Il bot pubblica il mio testo (1.800 caratteri, link compresi) in #annunci. Con `ripeti` lo rifà ogni 30 minuti. Prova: `test_prova_promemoria.py`.
   Correzione: salvare `channel_id` solo se l'utente può scrivere lì, e ricontrollare il permesso alla consegna. Passare il testo da `togli_link_pericolosi`.

4. **Un promemoria che si ripete raddoppia dopo uno spegnimento** · media
   `cogs/utility/reminders.py:100-104` + `core/base/scheduler.py:329-334`. L'handler riprogramma il giro dopo PRIMA di consegnare. Se arriva `CancelledError` (spegnimento) mentre manda il DM, lo scheduler libera la prenotazione e rifà l'azione.
   Risultato: due serie, e ogni ora arrivano due promemoria. Prova: `test_prova_ripetuto.py` (2 righe in sospeso).
   Correzione: riprogrammare con una chiave fissa (es. `serie` + `execute_at` del giro, con un vincolo unico) oppure segnare l'azione come eseguita insieme al nuovo giro nella stessa transazione.

5. **Dati degli script dei tag senza proprietario** · media
   `core/repositories/tag_script_repo.py:68-88`. `get`, `set` e `del` lavorano su tutte le chiavi del server.
   Scenario: un membro con il ruolo «creatori» (non staff) crea un tag con `{dati:set|premio_settimana|niente}` o `{dati:del|…}`. Così riscrive o cancella i dati dei tag dello staff, e li legge pure. Prova: `test_prova_tagdati.py`.
   Correzione: i tag dei non staff scrivono e cancellano solo le chiavi con il loro `autore`, oppure usano un prefisso che li separa.

6. **Il tag di un utente può menzionare chiunque** · bassa
   `cogs/utility/tag_gestione.py:127` (`escape_mentions`) + `core/utilita/tag_script_logic.py:415` (`sostituisci`) + `cogs/utility/custom_commands.py:172` (`users=True`).
   Scenario: `{sostituisci:<#ID>|#|@}` rifà `<@ID>`, e a ogni uso (pausa di 5 s) il tag menziona la vittima. Prova: `test_prova_menzione.py`.
   Correzione: per i tag con `created_by` non staff usare `AllowedMentions(users=False)` (lasciando solo il bersaglio esplicito).

7. **Frasi fisse in italiano** · bassa
   `cogs/nsfw/ricerca.py:140` («Istanza NSFW accesa.»), `:195` («nessuno»). `cogs/utility/starboard.py:392` e `giveaway_extra.py:284` («sì»/«no»). `reminders.py:247,250` e `scheduled_messages.py:264` (`format_duration` senza lingua, anche nel messaggio pubblico).

## Plausibili

8. **Messaggi programmati ripetuti doppi dopo uno spegnimento** · media
   `cogs/utility/scheduled_messages.py:81-85`: stesso schema del punto 4. Il commento «non rilancia mai» non vale per `CancelledError`.
9. **Riestrazione del giveaway in corsa** · bassa
   `cogs/utility/giveaway_extra.py:486-497`: legge i candidati, poi scrive con `await` in mezzo. Due «Riestrai» insieme danno due annunci, e i primi vincitori prendono ruolo e DM ma restano segnati come «scartati».
   Correzione: blocco per giveaway, oppure `segna_vincitori` condizionato sui vincitori letti.
10. **Vincitori usciti dal server** · bassa
    `core/repositories/giveaway_repo.py:348`: le iscrizioni restano anche dopo l'uscita. Chi è uscito può vincere, e il premio va perso.
11. **Pubblicare a nome del server dove non si può scrivere** · bassa
    `embed_builder.py:331`, `scheduled_messages.py:226`, `sticky_messages.py:157`: si controllano solo i permessi del bot nel canale scelto. `poll.py:192` e `sondaggi_bottoni.py:468` controllano anche quelli dell'utente. Conta quando `/admin-messaggi` è dato a ruoli più bassi.
12. **Messaggi programmati dopo l'uscita dell'autore** · bassa
    `scheduled_messages.py:69`: la serie continua, con il permesso di ping letto alla creazione. I promemoria invece si fermano.
13. **`{displayname}` sostituito prima di `{invitante}`** · bassa
    `core/utilita/greetings_logic.py:128-135`: un nome visibile «{invitante}» diventa la menzione di chi ha invitato.

## Controllato, a posto
- Menu dei ruoli: `_applica` ricontrolla ogni ruolo (bot e permessi pericolosi). La configurazione usa chi lo crea come attore.
- Ruoli automatici e memoria dei ruoli (`motivo_ruolo_automatico_non_assegnabile`, shadowban, tetto «ridai»). Ruolo del compleanno e dei moduli.
- Feed: `safe_http` (resolver contro il DNS rebinding, IP scritti per esteso, redirect seguiti a mano, 2 MB, timeout). XML con expat (niente entità esterne). Primo giro senza storico, avanzamento dopo un invio riuscito, ETag. Tetto di 25 feed per server.
- Avvisi live: lo stato avanza solo dopo l'invio, `everyone=False`, ruolo solo se `ping_allowed`.
- Giveaway: un'iscrizione sola (`ON CONFLICT`), estrazione e fase nella stessa transazione, fine a stati, `allowed_mentions` solo per i vincitori.
- Sondaggi a bottoni: voto con advisory lock. Starboard: blocco per messaggio, `claim_post`, niente bot né autore.
- Motore degli script: tetti su passi, profondità, uscita, regex re2 con memoria limitata, `calcola` senza eval.
- NSFW: canale controllato al comando, prima dell'invio e nel worker dell'autopost. Tetto per server sulle segnalazioni.
- Promemoria: tetto di 25, ripetizione di almeno 30 minuti, menzioni solo per l'autore e gli iscritti.
