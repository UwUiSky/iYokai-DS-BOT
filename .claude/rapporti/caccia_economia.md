# Caccia economia, XP, clan, giochi — 06/12/2026

`main` 02ed2e2d. Solo lettura. Prove: `scratchpad/economia/test_prove_economia.py`
(5 test, tutti verdi = difetto presente), DB `iyokai_weco`.

## Confermati

1. **Monete dal nulla: offerta lampo + rivendita** · alta
   `core/repositories/inventario_repo.py:134-150` (vendi usa `shop_items.price` pieno) con
   `core/repositories/shop_repo.py:511-525` (acquisto scontato fino al 90%).
   Scenario: oggetto 1000, offerta 50% senza `usi_max`, tasso del giorno 58% → compri a 500,
   rivendi a 580. 20 giri: saldo da 500 a 2100. Senza scorte, all'infinito.
   Correzione: rivendere al prezzo davvero pagato (salvarlo nell'inventario) o al
   minimo tra prezzo di oggi scontato e prezzo base; o vietare la rivendita degli
   oggetti comprati in offerta.

2. **`/admin-economia azzera` e «cancella all'uscita» non toccano banca e deposito** · media
   `core/repositories/economia_repo.py:149-165` e `:167-178`.
   Scenario: 1000 monete, 900 in banca, 300 bloccate nel deposito → dopo l'azzeramento
   banca 600 e deposito 300 restano; chi esce e rientra tiene la banca. Il reset si
   aggira con un deposito. Restano anche partite aperte e offerte del mercato (tornano dopo).
   Correzione: azzerare anche `banca_total`, `economia_depositi`, `economia_partite_aperte`
   (senza rimborso) e le offerte in custodia, nella stessa transazione.

3. **Evento di monete bloccato per sempre se il tetto non è multiplo** · media
   `core/repositories/economia_repo.py:281-297`.
   Scenario: 300 a messaggio, tetto 1000 → 300, 300, 300, poi 0; l'evento resta `attivo`
   (900 distribuiti) e `/avvia` risponde «c'è già un evento» finché lo staff non chiude.
   Correzione: `attivo = (distribuito + 2*per_messaggio <= tetto)`, oppure dare l'ultimo
   resto (`LEAST(per_messaggio, tetto - distribuito)`).

4. **Partite lunghe rimborsate a metà: chi perde non perde, chi vince non incassa** · media
   `core/repositories/partite_repo.py:19` (900 s) e `:175-187`; giri in `blackjack.py:164`,
   `sala.py:633`, `battaglia.py:241`, `auto.py:217`.
   Scenario: tris/forza 4 (`tavolo.py`, 120 s a mossa, il timeout si rinnova), combattimento
   (fino a 20 giri × 6 giocatori × 30 s). Dopo 15 minuti il giro rimborsa tutti;
   `chiudi`/`chiudi_gruppo` trovano niente. Chi sta perdendo può temporeggiare apposta.
   Correzione: scadenza legata al gioco (o rinnovata a ogni mossa: `UPDATE … scade_at`),
   oppure rimborsare solo le partite senza un processo vivo (id di avvio nella riga).

5. **Frasi fisse in italiano mostrate agli utenti** · bassa
   `core/economia/leveling_logic.py:835-837` (puntata min/max, in tutti i giochi);
   `core/economia/coin_games_logic.py:52,68,149,172,190,216` (esiti); `cogs/fun/blackjack.py:61`
   («Banco/Tu/Puntata»); `cogs/fun/giochi_passi.py:128,181` e `:231` (la lingua non viene
   passata: bottoni sempre in italiano); `cogs/fun/tavolo.py:52,77-78,175-176,186`
   («Accetta», «Rifiuta», «contro», «posta», «Vince», «Pareggio», «tempo scaduto»).
   Correzione: chiavi in `locales/`.

## Plausibili

6. **Rimborso di un solo giocatore = monete create** · bassa · `cogs/fun/tavolo.py:108-115` e `:164-172`.
   Le due puntate si aprono in due transazioni: `scade_at` diverse di pochi ms. Se il giro
   passa tra le due scadenze, chi perde riceve il rimborso e chi vince incassa il doppio
   (provato a livello di repository: +500). Correzione: `apri_gruppo` anche qui.

7. **Riffa oltre 15 minuti: vincitore pagato ma mai annunciato** · bassa
   `cogs/leveling/riffa.py:80` (`edit_original_response`) con `minuti` fino a 60 (`:99`).
   Il token dell'interazione dura 15 minuti: errore ingoiato, il bottone resta visibile.
   Correzione: salvare il messaggio (`original_response()`) e usare `message.edit`.

8. **Deposito vincolato senza tetto** · bassa · `core/repositories/rischio_repo.py:122-145`.
   10% a settimana su fino a 1e9, fuori dal decadimento settimanale e dal tetto al saldo:
   la banca cresce senza limite. Correzione: tetto all'importo o al saldo in banca.

9. **Blackjack: «Raddoppia/Arrenditi» spenti solo in italiano** · bassa
   `cogs/fun/blackjack.py:151` confronta l'etichetta tradotta. Innocuo (il controllo
   `len(...) != 2` regge), ma i bottoni restano attivi in inglese.

## Test che non provano il fix
- Nessun test copre `azzera_economia` con banca/deposito, l'evento con tetto non multiplo,
  né la rivendita di un oggetto comprato in offerta.

## Controllato e a posto
Saldo: `spend_coins_in`, `gioca`, `transfer_coins` (righe in ordine), daily/work, premi
periodici, saldo iniziale una volta sola. Shop: acquisto e rimborso in una transazione,
scorte e righe con `SKIP LOCKED`. Tesoreria: dona, sblocco canale con `expected_unlocked`,
boost, trasferimento con blocco ordinato. Mercato: annuncio bloccato `FOR UPDATE`.
Rischio: furto/colpo con pausa condizionata. Lotteria con advisory lock. XP testo con
`FOR UPDATE`. Bottoni dei giochi con `interaction_check` sul giocatore. Immagini dei
profili in `run_image_task`.
