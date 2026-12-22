# TKT-073 — Copia del transcript su Google Drive (costruito, TK2, #157)

Stato: costruito. Codice: `core/ticket/ticket_archivio_drive.py` (servizio unico per comando, pannello e chiusura), `core/ticket/ticket_drive_logic.py`,
`core/repositories/ticket_drive_repo.py`, `core/pannello/web_panel_ticket_drive.py`, migrazione 1084 (`ticket_drive`, `ticket_drive_stati`).
Differenze dal disegno: l'OAuth è quello di questa pagina (stato monouso legato alla sessione), il comando `/admin-ticket archivio
drive:stato|scollega` mostra lo stato e scollega (collegare richiede il browser), la chiave di cifratura è la stessa delle
trascrizioni. Prova live: VERIFICA_LIVE `TKT-073-DRIVE`.

## Scelte
- Ambito: **solo `https://www.googleapis.com/auth/drive.file`** (il bot vede solo i file che crea lui, mai il resto del Drive).
- Chi collega: un amministratore del server, dal pannello web (pagina «Ticket > Archivio»), con il consenso di Google.
  Nessun invito, nessuna chiave nel codice: `GOOGLE_CLIENT_ID` e `GOOGLE_CLIENT_SECRET` stanno nel `.env`
  (`repr=False`); senza, il collegamento a Drive è spento e la pagina lo dice.
- Token: `refresh_token` cifrato con `core/oauth_crypto` (AAD = `ticket-drive:<server>`), in una tabella `ticket_drive`
  (`guild_id` PK, `cifrato`, `cartella_id`, `attiva`, `collegata_da`, `collegata_il`). Il token d'accesso non si salva:
  si chiede a ogni caricamento. Voce nel `data_registry` (`colonne_attore=("collegata_da",)`).
- Cartella: il bot crea una cartella «iYokai ticket» al collegamento (`drive.file` la rende sua) e carica lì.
- Caricamento: alla chiusura, dopo la copia nel canale, `files.create` multipart con i file già pronti
  (`_file_transcript`); nome `ticket-0001-transcript.html`; tetto di byte e di tempo; `aiohttp` con timeout.
- Errori: 401/`invalid_grant` = si spegne e si avvisa lo staff una volta sola (come Bloxlink, TKT-088);
  qualunque altro errore = solo log, la chiusura del ticket va avanti.
- Scollegamento: dal pannello; revoca il token presso Google e cancella la riga. «Dimentica il server» la cancella.
- Privacy: i transcript contengono messaggi di altre persone; il pannello lo scrive chiaro prima del consenso.

## Da fare quando c'è l'OAuth del pannello
1. Migrazione `ticket_drive` e repo. 2. Rotte `/server/<id>/ticket/archivio/drive` (collega, scollega) con CSRF e Origin.
3. Servizio `core/ticket/ticket_archivio_drive.py` (stesso schema di `ticket_integrazioni_servizio`). 4. Gancio in `_deliver_transcript`.
5. Test con rete finta; prova live con un Drive vero.
