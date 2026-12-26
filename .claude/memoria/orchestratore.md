# Memoria dell'orchestratore

## Dove siamo (23/12/2026)
- Codice del bot, Desktop e Android completo. Restano solo cose che chiedono hardware, account o prove vere: `docs/sviluppo/DA_FARE.md`.
- Il bot è in **zero server**: tutte le prove di `docs/sviluppo/VERIFICA_LIVE.md` sono da fare con l'owner (`scripts/collaudo.py`).
- `core/` è divisa in 25 cartelle (D215, `core/LEGGIMI.md`); si importa ancora `core.<nome>`.
- Documentazione rifatta il 23/12: tolti analisi, piani, schede e rapporti; guide in `docs/guide/`, wiki in `docs/wiki/`, note tecniche in
  `docs/sviluppo/`, mappa in `docs/LEGGIMI.md`. La wiki di GitHub si riempie con `scripts/genera_wiki_github.py --copia <cartella della wiki>`.
- Copie (D234): database intero ogni notte sul server, 30 giorni; ogni server nel forum `copie-server` dell'owner; ripristina solo l'owner.
- Fuser dello schermo (D235, #187): EDID intero, struttura senza identità, DDC letto dal Desktop (`ac_schermi.py`, comando `SCHERMI`). Regole misurate su
  EDID veri; il DDC no: rivedere i pesi con i dati dei primi tornei. Disegno in `ac_driver/docs/FUSER_SCHERMO.md`.
- **Lato Windows in Rust (D237, D238, #188 servizio, #189 Desktop)**: `ac_driver/rust/servizio` è il servizio intero, accanto al C; stessa partita
  dei due in Wine con 0 differenze (`test_ac_servizio_rust.py`, banco in `servizi_finti.py`). Si distribuisce ancora il C: aspetta la prova dal
  vivo `AC-RUST`. Trappole: `then_some(Oggetto(h))` chiude anche ciò che non è nato (usare `then(||…)`); `format!` non si può usare senza
  libreria standard; `#[used]` non basta contro il linker; in Wine staccare il disco Z: prima della pulizia.
  **Desktop (#189)**: `desktop/rust` (`nucleo` regole, `windows` chiamate, `modulo` PyO3); `nativo.usa` in fondo a ogni file Python fa lo scambio.
  Fatti: sicurezza, anticheat, tornei, clip, impostazioni, avvisi e tutte le chiamate a Windows; si costruisce con `-Rust` e aspetta la prova
  `DSK-RUST`. Restano la rete (`servizio.py`, `ipc.py`) e i testi, poi il prototipo della finestra, che sceglie l'owner. Trappole: `cargo` va
  lanciato dentro `desktop/rust` (lì ci sono versione e opzioni); le prove vere si fanno con il Python di Windows dentro Wine.
- I cog più grandi rimasti: `role_menus.py`, `actions.py`, `backup.py`; tetto di complessità 26 in `ruff.toml` (può solo scendere).
  Nei test l'area divisa in più file si legge con `tests/support/area.py`.
- Prossimi passi proposti all'owner: requisiti del PC per torneo (TPM attestato, Secure Boot, IOMMU), poi il sito.
- La issue #143 è chiusa ma la sentinella ci scrive ancora: guardarla a inizio sessione.

## Regole imparate
- Mai impostare `OWNER_ID` o `MAIN_GUILD_ID` per i test: li mette `tests/conftest.py`.
- Un ramo unito non è verde finché non gira la suite intera: i cricchetti prendono errori lontani dal diff.
- Funzioni pesanti (Pillow, ffmpeg, disco) sempre in thread o nella sandbox: mai nel giro del bot.
- Wiki dei comandi: categoria (`Comandi-*.md`) → gruppo (`Gruppo-*.md`) → sottocategoria. Spiegazioni ed esempi si scrivono in
  `scripts/wiki_testi/<gruppo>.md`: un comando senza spiegazione, o un esempio che non si può scrivere, ferma il generatore.
- Wiki inglese: `scripts/wiki_testi/en/` (gruppi), `en/pagine/` (guide), `en/esempi.json` (parole degli esempi). I comandi e le pagine si citano con il
  nome italiano: il generatore li traduce. Una guida cambiata in `docs/wiki/` va cambiata anche in `en/pagine/`: i test confrontano comandi citati e
  tabelle. L'indice delle due lingue è in `scripts/wiki_testi/indice.json`.
- Una parola fissa che un'opzione di testo capisce («nessuno», «lun», «cuori») passa da `core/comandi/parole_scritte.py` (chiavi `parola_*` in
  `testi.json`, 10 lingue); se i valori sono pochi e fissi si usa un `Literal`. `tests/test_parole_scritte.py` prova gli esempi delle descrizioni.
- La wiki di GitHub si aggiorna da sola: `.github/workflows/wiki.yml` copia `docs/wiki` a ogni push su main (o a mano da Actions → wiki). Non si
  modifica dal sito: la copia dopo cancella la modifica.
- Dopo un comando nuovo: `scripts/elenco_comandi_per_lingua.py`, `scripts/genera_wiki_github.py`, traduzioni in 10 lingue. `tests/test_wiki_github.py`
  controlla che wiki, guide e README citino solo comandi e file veri.
- Peso dei gruppi vicino al limite di 8.000: `mod-sanzioni`, `admin-alert`, `giochi`. Le descrizioni nuove si scrivono corte.
- Il laboratorio AC: mai scrivere la flash o la FPGA della scheda in prestito. L'AC avvisa lo staff; da solo banna solo l'hardware di chi è già bannato (D232).
- Il codice deve andare su Python 3.12, 3.13 e 3.14: mai appoggiarsi a un limite interno di Python (RecursionError) come difesa;
  nei test `wait_closed()` si aspetta solo dopo aver chiuso i collegamenti, altrimenti da 3.12 resta fermo per sempre.

## Aspetta l'owner
- `OWNER_TOTP_SECRET` (senza, i comandi delicati di `/owner` si rifiutano), chiavi dei servizi, server Ubuntu, prove live.
- Su GitHub: avvisi Dependabot e blocco dei segreti nei push.
