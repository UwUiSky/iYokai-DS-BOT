# Caccia ai bug — iYokai Desktop (`desktop/`)

07/12/2026 · `main` 9d79925e · solo lettura. Prove in
`/tmp/claude-0/-home-user/b08e1c1f-65cb-58bd-a5aa-1e1344ae99a4/scratchpad/desktop/test_prova_*.py`
(lancio: `PYTHONPATH=. QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -p tests.conftest -c pytest.ini <file>`).

## Confermati

1. **Alta** · `tornei.py:248-260` (`conferma_torneo`) · cambiare torneo non spegne la registrazione: accettata per il torneo 5,
   passo al 6 (solo documenti del modulo Tornei) → `_segui` registra il match del 6 senza consenso alla registrazione per il 6
   (il servizio ha il consenso solo per il 5; anche `microfono_accettato` passa al nuovo torneo). Prova `test_prova_consenso.py` (1).
2. **Media** · `tornei.py:241` (`_consensi_server[modulo] = …`) · il consenso «tornei» del torneo vecchio viene sovrascritto e
   mai revocato: spegnendo si revoca solo il 6, il 5 resta acceso sul servizio fino a 8 ore. Prova `test_prova_consenso.py` (2).
3. **Media** · `gui/pagine/tornei.py:231` + `tornei.py:163-168` · spegnere un modulo (timer di 1 s nel filo grafico, bottone, uscita)
   chiama `registrazione_ferma` → `ffmpeg.wait(10 s)` + `invia_impronte` in rete in modo sincrono: finestra bloccata fino a 30 s
   per pezzo. Un errore del servizio (503 `bot_non_pronto`, 401) esce da `spegni`: in `_premuto` l'`esegui(revoca_pendenti)`
   non parte e `giro_registrazione` gira solo con moduli attivi → revoca mai mandata. Prova `test_prova_spegni_rete.py`.
4. **Media** · `impostazioni.py:146-148` (`_salva`/`_dati`) · leggi-poi-scrivi non atomico da più fili (ascolto avvisi,
   esecutore, filo grafico): un file letto a metà vale `{}` e la scrittura successiva cancella servizio, lingua, canale, tasti.
   Anche uno spegnimento durante `write_text` lascia il file vuoto (programma scollegato). Prova `test_prova_impostazioni_fili.py`.
5. **Media** · `impostazioni.py:295-302` + `aggiornamenti.py:116` · `ultima_versione_vista` è una sola per tutti i canali:
   prova 0.3.0 vista, torno a «stabile» 0.2.0 → `manifesto_vecchio` per sempre, la barra dice «firma non valida» ogni 6 ore.
   Stesso blocco se l'owner ritira un rilascio rotto. Prova `test_prova_canale.py`.
6. **Bassa** · `gui/aggiornamento.py:85,125-127` + `servizio.py:191` · «Più tardi» in modo `pronto` torna a `nascosta`; al
   controllo delle 6 ore lo scarico automatico riparte intero (il file pronto non si riusa): fino a 1 GB ogni 6 ore.
   Prove `test_prova_gui_piu_tardi.py`, `test_prova_riscarica.py`.
7. **Bassa** · `gui/pagine/tornei.py:234-237` · `giro_registrazione` (5 s) lancia `tick` in un filo nuovo senza guardia
   (`home.py` ha `_in_corso`): con la rete lenta i fili si accumulano e mandano due volte la stessa impronta; `Tornei` non è
   protetto tra fili (spegni nel filo grafico, tick/match nei fili). Prova `test_prova_tick_doppio.py`.
8. **Bassa** · `servizio.py:172,236` · `http.client.IncompleteRead`/`BadStatusLine` (risposta chunked troncata, proxy) non sono
   `OSError`: escono come errore generico invece di `rete_non_raggiungibile` (la barra aggiornamenti lo mostra all'avvio).
   Corpo d'errore JSON non dizionario (`null`, lista) → `AttributeError` in `_chiama:167`. Prova `test_prova_rete_tronca.py`.
9. **Bassa** · `lingue/*.json` · mancano `err_bot_non_pronto`, `err_troppe_connessioni`, `err_annullato`, `err_caricamento_in_corso`,
   `err_corpo_non_valido`, `err_tipo_non_valido`, `err_social_non_collegato`, `err_non_connesso`, `err_chiuso_da_discord`,
   `err_risposta_troppo_grande`, `err_anteprima_non_valida`: si vede «Qualcosa non ha funzionato (bot_non_pronto)». (grep)

## Plausibili

- `gui/ascolto.py:63` · 403 `account_bloccato`/`licenza_revocata` e 426 non fermano l'ascolto: richiesta ogni 30 s per sempre, in silenzio (bassa).
- `gui/pagine/impostazioni.py:192` · cambiare l'indirizzo del servizio tiene il codice: il Bearer va al nuovo host senza chiedere (bassa).
- `gui/pagine/dispositivi.py:93` · «Scollega» con l'elenco non caricato (rete giù) toglie solo il codice locale; sul servizio resta valido (bassa).
- `gui/pagine/tornei.py:228` · all'uscita `spegni_tutto` mette le revoche in coda ma nessuno le manda: consenso acceso sul servizio fino alla scadenza (media).
- `gui/lettore.py` · la QtWebView non limita la navigazione dopo il primo caricamento (bassa).

## Controllato e a posto

Firma Ed25519 del manifesto con canale e forma; mai versione più vecchia; SHA-256 e dimensione prima di `os.replace`; `.part`
con ripresa e 416; nessun reindirizzamento; codice mai mandato a `/scarica` né alle anteprime; installatore senza shell;
token nel deposito di sistema o file 0600 coperto prima di cancellarlo; esecutore che ignora finestre chiuse; nessun dato
personale nei log; anticheat spento e senza processi; testi dell'interfaccia tutti tradotti.
