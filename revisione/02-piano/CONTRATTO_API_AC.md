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

Non ancora nel servizio: gli URL firmati dello spazio S3 del server (la destinazione e le sue credenziali cifrate) e lo spazio di ripiego sul
nostro server con quota piccola. Finché non ci sono, il client carica dove il server indica e il servizio controlla solo le impronte dichiarate;
il controllo diretto del file caricato nello spazio S3 si aggiunge con la destinazione.
