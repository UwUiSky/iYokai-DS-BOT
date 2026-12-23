# Memoria dell'orchestratore

Il diario completo fino al 22/12/2026 è in `archivio/orchestratore_fino_al_22-12-2026.md`: si apre solo se serve.

## Dove siamo (22/12/2026)
- Codice del bot, Desktop e Android completo secondo la SPEC. Restano `[~]` solo voci che
  chiedono hardware o prove vere: driver AC (D.18), server AC (D.19), flusso torneo e Android (D.20).
- Il bot è in **zero server**: tutte le prove di `revisione/03-verifica/VERIFICA_LIVE.md` sono da fare con l'owner.
- `core/` è divisa in 25 cartelle (D215, `core/LEGGIMI.md`); si importa ancora `core.<nome>`.

## Fatto il 22/12
- «Rollout» dell'owner (CI, sicurezza, funzioni divise, fuzzer, prove nuove): D216-D225, `revisione/REGISTRO_RISOLTE.md`.
- Python 3.12-3.14 del sistema (D226), librerie aggiornate, limiti di Discord ricontrollati in tutte le lingue (0 errori).
- Ciò che resta sta in `revisione/DA_FARE.md`, non nelle issue (D227). La #143 è chiusa ma la sentinella ci scrive ancora.
- I cog più grandi rimasti: `role_menus.py`, `actions.py`, `backup.py`; tetto di complessità 26 in `ruff.toml` (può solo scendere).
  Nei test l'area divisa in più file si legge con `tests/support/area.py`.

## Fatto il 23/12
- Copie automatiche protette dopo un attacco (D228), secondo codice nelle pagine `/proprietario` (D229).
- Android: Kotlin 2.5.0, plugin 9.5.3, Gradle 9.9.4, Android 37.1.
- AC: tutti i pezzi del PC (D231), ban dell'hardware che segue la persona (D232), whitelist e persone di fiducia (D233), `core/anticheat/ac_ban*.py`. Manca la prova su Windows.
  Prossimo passo proposto: requisiti del PC per torneo (TPM attestato, Secure Boot, IOMMU).
- Copie (D234): intera `core/base/copie_db*.py` + `scripts/copia_db.py`; per server `core/backup/copia_server*.py`. Manca la prova sul server vero.
- App web per iPhone (D230): `/app` del pannello, notifiche Web Push. Manca la prova su un iPhone vero.

## Regole imparate
- Mai impostare `OWNER_ID` o `MAIN_GUILD_ID` per i test: li mette `tests/conftest.py`.
- Un ramo unito non è verde finché non gira la suite intera: i cricchetti prendono errori lontani dal diff.
- Funzioni pesanti (Pillow, ffmpeg, disco) sempre in thread o nella sandbox: mai nel giro del bot.
- Dopo un comando nuovo: `scripts/generate_command_list.py`, `scripts/elenco_comandi_per_lingua.py`, traduzioni in 10 lingue.
- Peso dei gruppi vicino al limite di 8.000: `mod-sanzioni`, `admin-alert`, `giochi`. Le descrizioni nuove si scrivono corte.
- Il laboratorio AC: mai scrivere la flash o la FPGA della scheda in prestito. L'AC avvisa lo staff; da solo banna solo l'hardware di chi è già bannato (D232).
- Il codice deve andare su Python 3.12, 3.13 e 3.14: mai appoggiarsi a un limite interno di Python (RecursionError) come difesa;
  nei test `wait_closed()` si aspetta solo dopo aver chiuso i collegamenti, altrimenti da 3.12 resta fermo per sempre.

## Aspetta l'owner
- `OWNER_TOTP_SECRET` (senza, i comandi delicati di `/owner` si rifiutano), chiavi dei servizi, server Ubuntu, prove live.
- Su GitHub: avvisi Dependabot e blocco dei segreti nei push.
