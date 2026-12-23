# Contratto delle rotte `/api/ac/` (iYokai AC, D164, #108)

Per chi scrive il client (modulo di iYokai Desktop). Tutte le rotte usano `Authorization: Bearer <token del dispositivo>` (come le rotte
`/api/desktop/`): senza token `401`. Chi manda è sempre la persona del token. Corpo JSON al massimo 8 KB (`413` oltre). Troppe richieste: `429`
`{"errore": "troppe_richieste"}`. Ogni errore è `{"errore": "<chiave>"}`; la chiave è anche una chiave dei testi delle lingue.
Il client è trasparente: indicatore a schermo, solo durante un match registrato, solo con il consenso valido; **nessun driver kernel**
(i cheat DMA, i BIOS flashati e quelli nel kernel non si vedono: il client lo dice a ogni giocatore).

## Torneo e consenso
| Rotta | Corpo | Risposta |
|---|---|---|
| `GET /api/ac/tornei` | | tornei della persona: `id, nome, gioco, regole, consenso{modulo: {stato, scade_il}}, match_attivo, dichiarazione` |
| `POST /api/ac/codice` | `{codice}` | iscrive e dà `torneo{id,nome,gioco,privato}` + `dichiarazione`. Codice sbagliato, scaduto o torneo chiuso: stessa `404`; troppi tentativi `429` |
| `POST /api/ac/consenso` | `{torneo, versione, invio_partner, modulo, durata_minuti}` | `{cosa, scade_il}`. `modulo`: `tornei` (di base, se manca), `registrazione`, `anticheat`; durata 10-480 minuti. `anticheat` finché l'owner non lo rende disponibile (`AC_MODULO_DISPONIBILE=1`) risponde `409 ac_modulo_non_disponibile`. `versione` deve essere quella della dichiarazione, altrimenti `409 ac_informativa_cambiata` |
| `DELETE /api/ac/consenso/{torneo}?modulo=` | | `{revocato}`: spegne subito; senza `modulo` è `tornei` |
| `POST /api/ac/verdetto` | `{match, versione_client, segnali[]}` | `{esito, segnalato}`. `409` se il match non è in corso o il consenso `anticheat` non vale. Il match parte col consenso `tornei` di ogni giocatore |
| `GET /api/ac/nonce` | 12 al minuto | `{nonce, scade_tra, elenco?}`: 64 esadecimali minuscoli, monouso, 10 minuti, al massimo 10 aperti per persona. Il programma lo dà al servizio con `RAPPORTO <nonce>` |
| `GET /api/ac/elenco` | 6 al minuto | L'elenco firmato di iYokai AC, testo ASCII (`text/plain`) così com'è, intestazione `X-Elenco-Sha256`. 404 `ac_elenco_assente` se il bot non ne serve. Il programma lo manda al servizio con `ELENCO\n<testo>` prima del primo `RAPPORTO` (`elenco` del nonce = impronta dell'elenco servito) |
| `POST /api/ac/rapporto` | `{match, versione_client, risposta}` fino a 1 MB, 6 al minuto. `risposta` è il testo di `RAPPORTO` tale e quale (4 righe: rapporto, `FIRMA`, `CHIAVE`, `FORNITORE`): la firma ECDSA P-256 vale sul testo grezzo della prima riga | `{esito, abi, mancanti[], scartati}`. Senza firma valida, con nonce scaduto, già usato o non dato dal server, o con la chiave di un altro PC: `{esito: "non_firmato", motivo: formato\|firma\|nonce\|chiave}`; il rapporto NON entra nel punteggio e lo staff riceve un avviso (una volta per match). Chiave: quella del torneo registrata con `POST /api/ac/sessione` (D197, niente più fiducia al primo uso). Il vecchio invio `rapporto{}` (JSON già letto) vale come non firmato. Stesse regole del verdetto. Il rapporto è quello ABI 1 o 2 del servizio: campi sconosciuti scartati, `400 ac_rapporto_non_valido` se un campo noto ha il tipo sbagliato o supera i tetti | Se il torneo ha varianti registrate, `rapporto.driver.variante` (SHA-256 dei file) deve essere in elenco e valida: `409 ac_variante_sconosciuta` o `ac_variante_scaduta` (il Desktop scarica di nuovo il programma).

## Build per torneo, chiave del torneo, domande e pulizia (D197, D187)
| Rotta | Corpo | Risposta |
|---|---|---|
| `GET /api/ac/pacchetto?torneo=N` | 6 al minuto | `{manifesto, firma, nonce, scade_tra, rinnova_tra}`. Solo con il consenso `anticheat` e iscritti a un torneo con l'AC non chiuso. Il manifesto (`tipo: iyac-build`, schema 1) è firmato Ed25519 dall'owner con la chiave dei rilasci **quando la build si fa**: porta `torneo`, `utente`, `driver`, `servizio`, `variante`, `build`, `segreto` (impronta), `chiave_build`, `installati{iyac.sys, iyac_servizio.exe: sha256}`, `file[]` (un solo `iyac-ac.zip` con `iyac.sys`, `iyac_servizio.exe`, `dati/`, `AVVISO.txt`, `installa.ps1`). **Non** porta il `nonce` (è della risposta: serve per `SESSIONE`). Le impronte da dare alla pulizia sono i valori di `installati`. Ogni download dà una build nuova, una volta sola. Errori: `409 ac_build_non_pronta` (in coda: riprovare tra 30 s), `ac_build_non_ammessa`, `ac_consenso_mancante`, `ac_riserva_vuota` |
| `POST /api/ac/sessione` | `{torneo, sfida, chiave, fornitore, build, firma_build}` (dalla risposta di `SESSIONE`; `sfida` è il `nonce`) | `{sessione: "registrata", rinnova_tra}`. Sfida usata o scaduta: `400 ac_sessione_non_valida`. Build di un altro torneo, di un altro giocatore, sconosciuta o firma sbagliata: `409 ac_manomissione`. Build della stessa persona e dello stesso torneo superata dal ricambio: `409 ac_build_scaduta` (scaricare di nuovo; nessuna esclusione) Driver ritirato: `409 ac_variante_ritirata` (scaricare di nuovo) |
| `POST /api/ac/pc` | `{torneo, risposta}` (le 4 righe di `RAPPORTO`), subito dopo la sessione, fino a 1 MB | `{pc: "ammesso"}`. `409 ac_hardware_bannato`: non può giocare e il motivo non si spiega (D232). Se dopo 10 minuti dalla sessione non è arrivato, lo staff riceve un segnale |
| `GET /api/ac/domanda?torneo=N` | una volta al minuto | `{domanda: {id, sfida, entro_ms}}` oppure `{domanda: null, tra}`. Senza sessione: `409 ac_sessione_assente` |
| `POST /api/ac/domanda` | `{id, firma}` (firma di `DOMANDA <torneo> <sfida>`) | `{esito: giusta\|tardiva, ms}`. Tardiva: segnale allo staff (quante e quando), mai esclusione. Firma sbagliata: `409 ac_manomissione` |
| `POST /api/ac/pulizia` | `{torneo, risposta}` (le 4 righe di `PULIZIA`) | `{pulizia: "registrata", copie_trovate}`. Vale anche a torneo chiuso. La sezione `pulizia` porta `copie_trovate` (cancellate) e `copie_non_tolte` (in uso, lasciate: il servizio non programma cancellazioni fuori dalle sue cartelle). Con copie: avviso allo staff (`copia_trovata`, nessuna esclusione) |

Rapporti: oltre alla firma, `driver.variante` deve essere quella della build della sessione. Build di un altro torneo, di un altro
giocatore o sconosciuta: `409 ac_manomissione`. Build della stessa persona superata dal ricambio, o non ricambiata da più di 5 ore:
`409 ac_build_scaduta` (scaricare e reinstallare; segnale allo staff ogni 5 volte, mai esclusione). L'esclusione parte solo per una
manomissione certa (cause: `altro_torneo`, `altro_giocatore`, `file_alterato`, `firma_non_valida`). Manomissione: `core/ac_controllo.esito_manomissione`
registra la prova e chiama il gancio `al_manomissione` (il flusso tornei esclude giocatore e squadra, motivo «tentata manomissione
dell'anticheat», non un ban). Build e riserva lato server: `scripts/ac_costruttore.py` (nessuna rotta pubblica).

## Punteggi e classifiche
| Rotta | Corpo | Risposta |
|---|---|---|
| `POST /api/ac/risultato` | `{match, fonte: "ufficiale", nome_fonte, payload, squadre}` oppure `{match, fonte: "capitano", punteggi, screenshot}` | `{stato, fonte}`. Due rapporti `ufficiale` uguali (uno per giocatore) confermano da soli; `capitano` vuole uno screenshot (allegato Discord) e la conferma dell'avversario |
| `POST /api/ac/risultato/{match}/conferma` | | `{ok}` |
| `POST /api/ac/risultato/{match}/contesta` | `{motivo}` | `{ok}`: decidono i moderatori |
| `GET /api/ac/classifica/{torneo}` | | classifica (solo iscritti e organizzatori; per gli altri `404`) |
| `GET /api/ac/classifica/{torneo}/diretta` | | SSE: un evento a ogni risultato valido, battito ogni 25 secondi |

## Registrazione integrale della partita (D164, punto 7)
Il video **resta sul PC del giocatore**. Il servizio non lo riceve durante la partita.

1. **Durante il match** (modulo `registrazione` con consenso valido): a ogni pezzo chiuso il client manda
   `POST /api/ac/registrazione/impronta` `{match, numero, sha256}` (`numero` 0-5000, `sha256` 64 caratteri esadecimali minuscoli del file del pezzo)
   -> `{esito: "nuova" | "uguale"}`. Un pezzo già presente con un'altra impronta: `409 ac_impronta_diversa` (non si riscrive). Fino a 30 al minuto.
   Match non in corso, persona non nel match o consenso mancante: `409`.
2. **Richiesta**: un moderatore (organizzatore del torneo o chi nel server può gestire il server o moderare i membri) chiede la registrazione di
   un giocatore: `POST /api/ac/registrazione/richiesta` `{match, giocatore, motivo}` (motivo obbligatorio, resta nel registro) -> `{stato, scade_il}`.
   Per chi non è moderatore la risposta è la stessa `404 ac_match_sconosciuto`. Una richiesta per giocatore e match. La scadenza è
   `registrazione_giorni` del torneo (di base 7, al massimo 30).
   **Regolamento**: `POST /api/ac/registrazione/regola` `{torneo, da_turno | null, giorni}` (solo moderatori): da quel turno in poi, a fine match,
   la richiesta si crea da sola per ogni giocatore (motivo «regolamento»). `null` = mai.
3. **Stato**: `GET /api/ac/registrazione/richiesta/{match}` (solo la propria; `404 ac_nessuna_richiesta`) ->
   `{match, stato: in_attesa|completata|segnalata, problema: ""|diverso|scaduta|mancanti, scade_il, motivo, pezzi_attesi, pezzi_caricati, pezzi_diversi[], pezzi_mancanti[]}`.
   Il client lo legge a fine match e, se c'è una richiesta, chiede al giocatore (consenso nuovo del modulo `registrazione`) di caricare.
4. **Caricamento**: il giocatore carica ogni pezzo nello spazio S3 del server che ospita con URL firmati; poi il client dichiara
   `POST /api/ac/registrazione/caricamento` `{match, numero, sha256}` (stessa impronta del file caricato) -> `{esito: "in_corso" | "completata" | "diverso"}`.
   Il servizio confronta con l'impronta ricevuta in partita. `diverso` o `409 ac_richiesta_scaduta` (oltre la scadenza) = segnalazione ai moderatori
   (messaggio privato all'organizzatore, una sola volta); lo stesso se alla scadenza mancano pezzi. **Decidono i moderatori: il sistema non
   prende nessuna decisione sulla persona.** Senza consenso valido `409 ac_consenso_mancante`; richiesta chiusa `409 ac_richiesta_chiusa`.

## Destinazione dei pezzi, spazio S3, ripiego (D167)
- `POST /api/ac/registrazione/destinazione` `{match, pezzi: [{numero, byte, sha256}]}` -> `{match, dove: "s3"|"ripiego", scade_il, pezzi: [{numero, url, metodo: "PUT", intestazioni}]}`.
  Solo con una richiesta aperta per QUEL giocatore e match, consenso `registrazione` valido, e pezzi di cui il servizio ha già l'impronta di partita
  (uguale a quella dichiarata: `409 ac_impronta_diversa`). Scadenza 15 minuti. Con lo spazio S3 del server (SigV4, `Content-Length` e
  `x-amz-checksum-sha256` legati alla firma se lo spazio li regge) il client fa `PUT` all'`url` con le `intestazioni` `x-amz-*` date e **niente
  Bearer**. Senza spazio e con quota (`AC_RIPIEGO_MB`, di base 200 per torneo, 0 = spento) l'`url` è relativo
  (`/api/ac/registrazione/deposito/<token>`): il client lo completa con l'indirizzo del servizio. Errori: `409 ac_destinazione_assente`,
  `409 ac_quota_ripiego`, `409 ac_pezzo_gia_verificato`, `409 ac_nessuna_richiesta`, `409 ac_richiesta_scaduta`, `409 ac_consenso_mancante`.
- `PUT|GET /api/ac/registrazione/deposito/{token}` (senza Bearer: l'unica credenziale è il token firmato, 15 minuti, azione `put` o `get`). Il pezzo
  arriva in streaming con peso e SHA-256 esatti; token falso o scaduto: `404`.
- `POST /api/ac/registrazione/caricamento` ora **verifica l'oggetto vero**: `HEAD` (peso e `x-amz-checksum-sha256`), altrimenti scarica in
  streaming con tetto e calcola lo SHA. `diverso` se non coincide con l'impronta di partita. Spazio che non risponde: `503 ac_verifica_non_riuscita`
  (si riprova, niente è deciso).
- `POST /api/ac/registrazione/visione` `{match, giocatore}` (moderatori, altrimenti `404`) -> `{pezzi: [{numero, url}]}` con URL di lettura a tempo.
- Credenziali dello spazio: impostate da `/admin-torneo spazio` e dalla pagina `/server/<id>/tornei` del pannello, cifrate (AAD legato al server),
  mai rimandate. `/admin-torneo spazio togli` è **rifiutato** (`ac_spazio_oggetti_presenti`) finché nello spazio restano oggetti non cancellati:
  senza le credenziali il bot non potrebbe più toglierli. Il giro orario cancella gli oggetti a fine finestra di revisione.

## Dettagli del match, classifica con nomi e in diretta (D167)
- `GET /api/ac/match/{match}` (chi gioca, organizzatori e moderatori; altrimenti `404 ac_match_sconosciuto`) ->
  `{match, nome, stato, turno, torneo{id,nome,gioco}, previsto_il, avversari[{id,nome}], squadre[{numero,giocatori[]}], microfono: richiesto|vietato|facoltativo,
  revisione{giorni, fine, definitiva}}`. Con le squadre, gli `avversari` sono solo quelli di un'altra squadra; senza, tutti gli altri.
  `revisione.fine` a torneo chiuso è la data vera (chiusura + giorni, `definitiva: true`); prima scorre in avanti: il client tiene i pezzi almeno fin lì.
- `GET /api/ac/tornei` dà anche `microfono` e `revisione_giorni`. Il microfono: solo se la persona lo spunta (consenso) e l'ha scelto nelle clip; `vietato` lo spegne sempre; con `richiesto` e senza la spunta si registra senza microfono e decidono i moderatori.
- `GET /api/ac/classifica/{torneo}` ha `nome` su ogni riga (nome visibile del server, poi nome utente, poi `#` e 4 cifre) e `etag`; con `If-None-Match` uguale `304`.
- `GET /api/ac/classifica/{torneo}/diretta` (SSE): evento con `id: <etag>`; `Last-Event-ID` uguale all'ultimo non rimanda la stessa classifica;
  battito ogni 25 secondi; al massimo 3 connessioni per persona (`429 troppe_connessioni`). Il client ripiega sul polling con ETag ogni 30 secondi e riprova la diretta dopo un minuto.
