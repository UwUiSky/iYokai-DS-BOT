# CLAUDE.md — Istruzioni per chi lavora su questo repository

Bot Discord multi-server **iYokai** (Python 3.12-3.14, discord.py, PostgreSQL, Lavalink), con pannello web, app installabile
sull'utente, programma per PC (`desktop/`), app Android (`android/`) e anticheat per i tornei (`ac_driver/`). Owner: iYokai.

## Da dove si parte

1. `.claude/memoria/orchestratore.md` — dove siamo e cosa viene dopo.
2. `docs/LEGGIMI.md` — la mappa di tutta la documentazione.
3. `.claude/regole/SICUREZZA.md` — regole di sicurezza **vincolanti** per ogni riga di codice.
4. `docs/sviluppo/REGOLE_PROVE_DAL_VIVO.md` — segreti e prove dal vivo. Vincolante.
5. `docs/sviluppo/DECISIONI.md` — le scelte già fatte (se due si contraddicono vale la più recente).
6. `docs/sviluppo/LIMITI.md` — limiti di Discord e delle librerie, con la lista di controllo.

Il lavoro da fare sta in `docs/sviluppo/DA_FARE.md`; le issue di GitHub servono per i problemi nuovi.

## Come si lavora

- La sessione principale fa da **orchestratore** (`.claude/agents/orchestratore.md`): sceglie, rivede ogni diff e pubblica.
  Gli altri agenti (`.claude/agents/`) si lanciano solo se servono, al massimo 3 insieme. Regole per tutti:
  `.claude/regole/COMUNI.md`. Ogni agente ha una memoria con le trappole della sua area (`.claude/memoria/<nome>.md`).
- Ogni lavoro parallelo sta in una sua copia (`git worktree`) con un suo database di test. Mai due agenti sugli stessi file.
- **Niente arriva su `main` senza rilettura del diff, suite verde e CI verde.**
- Prima di scrivere un comando o un'interfaccia nuovi si passa la lista di controllo di `LIMITI.md` (Parte 4).

## Test

- **Mentre si lavora:** solo i test della voce. Prima il test che fallisce (per il motivo giusto), poi il codice.
- **Prima di unire:** la suite intera, `bash scripts/suite.sh` (circa 15 minuti, ~17.300 test su PostgreSQL vero), poi la CI.
- Database di test: `postgresql://postgres:testpass@127.0.0.1:5432/iyokai_test` (si cambia con `DATABASE_URL`). Se dà
  "connection refused": `service postgresql start`. Mai impostare `OWNER_ID` o `MAIN_GUILD_ID`: li mette `tests/conftest.py`.
- Oggetti finti: quelli fedeli di `tests/support/discord_fakes.py`. Dove un finto nasconderebbe il problema si usano oggetti veri.
- Albero comandi completo: `tests/support/full_tree.py`.
- Un test non prepara da solo i dati che dovrebbe scrivere il codice di produzione.
- Test "cricchetto" (`KNOWN_*`): quando sistemi un problema togli il nome dall'insieme. Non aggiungerne mai per far passare un test.
- Un test verde **non** è una verifica dal vivo: i passi da provare su Discord vanno in `docs/sviluppo/VERIFICA_LIVE.md`.

## Regole di fondo

- **Non omettere mai una funzione richiesta dall'owner** (D18). Se Discord la impedisce così com'è, si realizza l'alternativa più
  vicina e lo si dice chiaramente.
- **Ogni impostazione passa da un solo punto del codice**, usato sia dai comandi sia dal pannello web (D16).
- Una decisione nuova si scrive in `DECISIONI.md` con la data e si avvisa l'owner. Non si lascia una voce ferma.
- Si cambia solo ciò che serve. Codice semplice: nomi chiari, funzioni corte, niente astrazioni che non servono subito.

## Documentazione

- **Un comando cambia:** `scripts/generate_command_list.py`, `scripts/elenco_comandi_per_lingua.py` e `scripts/genera_wiki_github.py`
  rifanno gli elenchi e le pagine dei comandi. Non si scrivono a mano.
- **Cambia come si usa o si installa qualcosa:** si aggiorna la pagina di `docs/guide/` o `docs/wiki/`, nello stesso commit.
- Niente file di piano, schede, rapporti o diari nel repository: c'è la storia di git.
- Un'issue si chiude quando il fix è unito con i suoi test, con un commento che dice il commit.

## Lingua

Tutto in **italiano**: testi, docstring, commenti, commit, documentazione, issue. Frasi brevi e parole semplici. I testi per gli
utenti stanno in `locales/` in 10 lingue.

## Commit e push

- Autore: `Yokai Bot Dev <dev@yokai-bot.local>`. Messaggio in italiano, con `Refs #N` se c'è un'issue. Nessuna riga di
  attribuzione in fondo (regola dell'owner).
- Un argomento per commit. Dopo il push lo SHA locale e quello remoto devono coincidere.
- Non riscrivere la storia git senza richiesta esplicita dell'owner.

## Divieti

- Nessun segreto nel repository, nei commit, nelle issue o nei log (token, `DATABASE_URL`, password Lavalink, chiavi OAuth). Nei file di
  esempio solo segnaposto. Non committare `.env` né file in `logs/`.
- Gruppi di comandi (D56, D137): comandi di primo livello globali al massimo 100 (limite Discord), avviso a 90; 25 figli per gruppo,
  profondità 3. Peso: 8.000 caratteri per gruppo, calcolato con ogni traduzione più lunga del 30% della versione più lunga tra it ed en
  (o la traduzione vera se più lunga); avviso a 6.800. I comandi solo per l'owner del bot stanno in `/owner` e `/owner-radio` (solo nel
  server dell'owner), con controllo di `OWNER_ID`.
- iYokai **non addestra modelli**. I servizi AI che addestrano sui dati si usano solo come ripiego e mai sui server che lo vietano
  (D19, D55).
- Niente automazione di account utente (selfbot): viola le regole di Discord.
- Anticheat: dichiarato, a consenso, solo durante il torneo. Il driver non legge né scrive la memoria (D165). Gli indirizzi IP li vede
  solo l'owner, mai gli admin (D67, D183).

## Docstring in testa ai file

```
percorso/del/file.py
====================
A cosa serve (1–2 frasi).
Funzioni coperte: Dxxx, #issue (se ci sono)
Dipende da: … (solo se non ovvio)
```
Niente cronache di sessioni, niente nomi di altre AI. Nei file vecchi trovi codici come `SPEC §x`, `M x.y`, `NF-`, `LC-`, `BUG-`, `SEC-` o
`MUS-030`: vengono dai documenti di lavoro tolti il 23/12/2026 (`git show bf3c98a9:revisione/SPEC.md`). Non se ne aggiungono di nuovi.
