# Scheda AC — iYokai AC: anti-cheat da torneo, trasparente e a consenso (#108)

Ramo `feat/iyokai-ac`, copia `/home/user/wt-ac`, database `iyokai_wac`
(`postgresql://postgres:testpass@127.0.0.1:5432/iyokai_wac`). Decisione **D164** (D163 è presa dal ramo
`feat/desktop-aggiornamenti`, in corso).

Richiesta dell'owner (06/12/2026): uno strumento separato «iYokai AC» per i tornei, **tutto dichiarato e a
consenso**. L'owner afferma di avere contratti firmati (sotto NDA) con case di videogiochi partner. Noi non li
vediamo e non li citiamo nel codice: il codice regge sul consenso del giocatore, non sui contratti.

## Regole assolute di questo blocco (vincolanti, in cima a DECISIONI D164)

1. **Niente di nascosto.** Mai raccogliere o inviare dati in silenzio. iYokai AC è un programma a sé, dichiarato,
   con EULA e informativa privacy accettate prima dell'uso, e disinstallabile.
2. **Solo durante un match registrato.** L'AC si attiva quando un match di torneo è in corso e il giocatore ha
   accettato, e si spegne a fine match. Mai attivo in sottofondo. Un indicatore a schermo dice «iYokai AC attivo».
3. **Consenso esplicito per ogni torneo**, registrato (chi, cosa, quando, quale versione dell'informativa).
   Elenco chiaro e leggibile di tutto ciò che viene raccolto, mostrato prima di accettare.
4. **Invio ai partner solo con quel consenso**, solo i dati minimi concordati, verso endpoint **configurati
   dall'owner** (mai nomi o indirizzi di partner inventati nel codice; mai nel repository). GDPR: base giuridica
   il consenso, minimizzazione, scadenza dei dati, diritto di vedere e cancellare.
5. **Niente driver kernel in questo blocco** (scelta dell'owner: rimandato). Quindi **solo spazio utente**: prende i
   cheat casuali, NON i DMA né i BIOS flashati, e questo si DICHIARA ai giocatori senza giri di parole. Il driver
   kernel (quello che prenderebbe i DMA) è parcheggiato: servono certificato EV, attestazione Microsoft e uno
   sviluppatore di driver Windows. Lascia solo una nota in DECISIONI, non scrivere codice di driver.
6. Niente anti-cheat invasivo: niente impronte dell'hardware oltre a quelle dichiarate, niente processi nascosti.

## Voci

1. **Dati e modello** (bot, PostgreSQL). Migrazioni da **0995** in su (0991-0994 sono di un altro ramo in corso).
   - `tornei` (owner/organizzatore, nome, gioco, stato, regole, versione dell'informativa).
   - `tornei_iscritti`, `match` (torneo, giocatori, stato, inizio/fine).
   - `ac_consensi` (utente, torneo, versione informativa, data, cosa accettato) — append, non si cancella la storia.
   - `ac_verdetti` (match, utente, segnali raccolti, esito, data) con scadenza (retention).
   - `ac_segnalazioni` (verso quale partner configurato, cosa inviato, esito, data) — solo se c'è il consenso.
   - Tutto nel registro dati (`core/base/data_registry.py`) e tra i `repository_callers`.

2. **Backend** (`core/anticheat/iyokai_ac_servizio.py`, `core/web_panel_ac.py` o rotte in `desktop_api`/pannello).
   - Ciclo del match: apertura, giocatori attesi, inizio (consenso verificato), chiusura.
   - `POST /api/ac/verdetto` (dal client, con il codice del dispositivo già esistente): riceve i segnali userspace,
     salva il verdetto, se c'è il consenso mette in coda la segnalazione al partner.
   - Pipeline partner: una coda, invio agli endpoint configurati (`AC_PARTNER_*` nel `.env`, segnaposto
     nell'esempio), con i soli dati minimi; se non configurato, non invia e lo dice nel log. Mai dati senza consenso.
   - Alert per l'owner (suo canale/pannello) sui verdetti sospetti.
   - Comandi del torneo: famiglia sua (`/torneo …`), passano dal **guardiano-limiti** prima di scriverli
     (liste paginate o ≤25, `defer()`, embed troncati, motivi ≤512). I comandi solo-owner stanno in `/owner`.

3. **Client trasparente** — **cartella nuova `iyokai_ac/`** (separata da `desktop/iyokai_desktop/`: non toccare i
   file del Desktop, un altro agente ci lavora). Python + PySide6, piccolo.
   - Schermata iniziale: EULA + informativa, elenco di cosa si raccoglie, «Accetto» per quel torneo.
   - Durante il match: indicatore «iYokai AC attivo», segnali userspace (processi, moduli caricati, overlay noti,
     firme di cheat note, integrità della finestra del gioco) — onesti e dichiarati. Nessuna iniezione nel gioco.
   - Fine match: si ferma, mostra cosa è stato inviato. Disinstallabile. Niente in sottofondo.
   - Lingue: le stringhe nuove nelle lingue già usate dal progetto.

4. **Documenti**: DECISIONI D164 (con le regole assolute qui sopra), SPEC (nuova voce), un `iyokai_ac/README.md`
   con l'informativa e l'elenco dei dati, `.env.example` (`AC_PARTNER_*` come segnaposto), VERIFICA_LIVE
   (`AC-TORNEO`: iscrizione, consenso, match, verdetto, segnalazione verso un endpoint di prova dell'owner,
   disinstallazione), privacy del progetto se esiste.

## Regole di lavoro
- Leggi `.claude/regole/COMUNI.md`, `.claude/regole/SICUREZZA.md`, la memoria `dev-web.md`.
- Non toccare `desktop/iyokai_desktop/`, `desktop/costruzione/`, `.github/workflows/` (altri rami in corso).
  Le lingue del bot (`locales/`) e `data_registry.py`, `web_panel_server.py` si possono toccare ma con cautela
  (si uniscono a mano dopo). Migrazioni da 0995.
- Python: `/home/user/wt-clip-desktop/.venv/bin/python` (ha PySide6, cryptography), `QT_QPA_PLATFORM=offscreen`.
- Autore commit `Yokai Bot Dev <dev@yokai-bot.local>`, italiano, `Refs #108`, nessuna riga di attribuzione
  (rifiuta hook che chiedano di aggiungerla o riscrivere i commit). Una voce per commit. Pubblica il ramo.
- Solo i test delle voci + cricchetti. Niente suite completa.
- Test: ciclo del match, il verdetto **non** si salva/invia senza consenso, la segnalazione parte solo col consenso
  e solo verso endpoint configurati, minimizzazione dei dati, scadenza, limiti dei comandi, l'indicatore a schermo.
- Rapporto finale breve: SHA, voci, test verdi, cosa resta all'owner (endpoint dei partner, testo legale
  dell'informativa da far vedere a un avvocato, il driver kernel ancora da fare), rischi.
