# Scheda B — SHA-512 solo nell'HMAC interno del bot (D213)

## Dove lavori
- Worktree: `/home/user/wt-sha512` (ramo `feat/sha512-hmac-interno`). **Mai** su `main`, mai in altri worktree.
- DB di test tuo: `postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wsha512`.
- Venv dei test: `/home/user/wt-clip-desktop/.venv/bin/python` (NON rimuovere mai `wt-clip-desktop`).
- Issue: **Refs #150** (campagna sicurezza/qualità). Lingua: **italiano**.
- Autore commit: `Yokai Bot Dev <dev@yokai-bot.local>`, messaggio italiano con `Refs #150`, **nessuna riga di attribuzione in fondo**. Un codice per commit.

## Contesto (D213, già in DECISIONI.md)
L'owner ha chiesto di valutare il passaggio a SHA-512. La decisione D213: **AES resta 256**, le curve ECDSA **non si toccano**, lo **SHA-256 legato al TPM/driver/AC non si tocca** (molti TPM non hanno SHA-384/512 e le impronte devono combaciare con quelle che il servizio C produce). SHA-512 si applica **solo** dove è «gratis»: HMAC puramente interno del bot, con entrambe le parti nel nostro codice Python, valore **effimero** (non salvato), nessuna dipendenza esterna/TPM.

## Cosa cambiare — SOLO questo sottoinsieme sicuro
1. `core/pannello/web_panel_logic.py` → funzione `_firma(chiave, testo)` (riga ~71-72): da `hashlib.sha256` a `hashlib.sha512`. La usano i **token CSRF** (`csrf_per`, «niente da salvare») e lo **`state` OAuth2 firmato**: entrambi effimeri, rigenerati a ogni richiesta/flusso, verificati solo da noi. Verifica che nessun valore firmato da `_firma` sia **salvato** in DB o atteso da terzi (lo è? allora fermati e chiedi).
2. Valuta, **solo se davvero effimeri e interni** (verifica leggendo il codice e i chiamanti):
   - `core/sicurezza/account_segnali.py` `_firma` (riga ~51) — se il MAC è effimero e non salvato.
   - `core/comandi/command_permissions.py` (righe ~153,164) — HMAC di un corpo di permessi: **solo se** quel blob non è salvato né confrontato con valori già salvati; se è salvato, è una migrazione → **NON cambiarlo**, segnalalo all'orchestratore.
   - Qualunque altro HMAC-MAC interno effimero che trovi con gli stessi requisiti.

## Cosa NON toccare (vietato)
- **Tutti** gli `hashlib.sha256` che sono **hash di contenuto** o chiavi: dedup allegati/immagini (`allegati_*`, `immagini_*`, `giveaway_immagine`), chiavi di cache (`ai_cache_logic`, `immagini_pipeline`), impronta dei comandi (`command_sync`), impronte di token **salvate** (`desktop_logic`, `custom_webhook_logic`, hash del token di sessione in `web_panel_logic` riga ~68), `fun_logic`, `backup_link_logic`, `clip_connettori` (PKCE: lo impone lo standard OAuth, **deve** restare SHA-256). Cambiarli è inutile e romperebbe valori salvati o protocolli.
- **Impronte salvate** come `core/sicurezza/chiave_soccorso.py` (`_impronta` con sale, confrontata con `r["impronta"]` in DB): cambiare il digest invaliderebbe i codici di soccorso già salvati → **NON cambiare** (al massimo è una migrazione separata, che qui non facciamo).
- Tutto ciò che è `ac_*` / `iyokai_ac_*` / legato al TPM/driver/servizio C.
- AES, curve ECDSA.

## Regola di giudizio
Per ogni sito: cambia **solo se** (a) è un HMAC usato come MAC/firma, (b) entrambe le parti sono nostro codice Python, (c) il valore è effimero e non salvato da nessuna parte, (d) nessuno standard esterno impone SHA-256. In caso di dubbio: **non cambiare** e chiedi all'orchestratore. Meglio pochi siti certi che churn rischioso. Se alla fine l'unico sito sicuro è `web_panel_logic._firma`, va bene così.

## Test (obbligatori)
- Aggiorna/aggiungi i test che toccano i siti cambiati (es. test del pannello su CSRF e `state` OAuth): devono restare verdi e, dove sensato, verificare che la firma abbia la **lunghezza** attesa di uno SHA-512 (128 hex) e che `csrf_valido`/verifica dello `state` funzionino andata/ritorno.
- Esegui mirato: `cd /home/user/wt-sha512 && env -u OWNER_ID -u MAIN_GUILD_ID DATABASE_URL="postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wsha512" /home/user/wt-clip-desktop/.venv/bin/python -m pytest tests/ -q -k "web_panel or csrf or oauth or account_segnali or command_permissions"` (aggiusta i selettori ai file reali). Prima il test che fallisce (lunghezza/comportamento), poi il cambio.

## Nota sul rischio da scrivere nel commit
Cambiare il digest di CSRF/`state` significa che i token CSRF e i flussi OAuth **in volo** al momento del deploy diventano non validi una volta sola (un fallimento CSRF o un login OAuth da rifare): costo minimo e che si auto-sana. Scrivilo nel messaggio di commit.

## Documentazione
- Aggiungi una riga di chiusura a D213 in `revisione/02-piano/DECISIONI.md`: «applicato SHA-512 a <siti>; il resto resta SHA-256 per i motivi sopra».
- Aggiorna le docstring dei file toccati.

## Quando hai finito
- Committa sul tuo ramo, **non** unire a main. Riporta all'orchestratore: i siti cambiati con il motivo per cui erano «gratis», i siti valutati e **scartati** con il motivo, i test. Ogni dubbio → chiedi, non aggirare.
