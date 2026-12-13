# Memoria di AC5 (AC immacolato, #179)

## Aggiornata
13/12/2026 · ramo `feat/ac-immacolato` · smoke da fare

## In corso
- Niente: tutte le voci fatte. Resta l'unione con TR1 (feat/torneo-flusso) e lo smoke dopo il merge.

## Fatto
- ac_avvio.py: RIAVVIO forzato/rimanda, SESSIONE, OVERLAY, PULIZIA, pacchetto, DOMANDA (`20b1cc27`, `cc2a3cd8`).
- Server: migrazione 1075 (build, sessioni, pulizie, manomissioni, riserva, domande), ac_build_*, ac_controllo (`2be56e17`).
- Servizio C: sessione.c (SESSIONE, DOMANDA), pulizia.c, riavvio forzato, via aiutante (`f126cae8`).
- costruisci.py, riserva_driver.py, scripts/ac_costruttore.py, iyac_lotto.h (`e7e0b725`).
- D187 ricambio 4 ore + domande a sorpresa; ganci a TR1 in iyokai_ac_api (`cc2a3cd8`). Documenti (`9224295d`).
- pulizia.c a handle unico, niente riavvio fuori dalle nostre cartelle, ACL di installa.ps1 (`638e29b3`).
- Correzioni server: build vecchia della stessa persona = `ac_build_scaduta` (segnale allo staff ogni 5, colonna sessioni.scadute),
  risposte tardive = segnale allo staff (gancio `al_segnale`), mai esclusione; ValueError(causa) per il cricchetto (ultimo commit).

## Cose imparate
- DB di test iyokai_wac5: DATABASE_URL sempre davanti a pytest. Se cambia 1075: DROP tabelle nuove + DELETE schema_migrations 1075.
- Le fixture devono patchare S.build.repo e S.controllo.repo.
- contratto.corpo_funzione taglia funzioni lunghe: usare l'indice del testo.
- rilasci.PERCORSO_DOWNLOAD: al massimo 3 segmenti (ac/T-U/iyac-ac.zip).
- test_desktop_gui_finestra: 2 test rotti già prima del ramo (97f618fe).

## Aperto
- TR1: tornei_pacchetto vuole manifesto.nonce (il manifesto non lo ha), usa gli SHA di file[] (servono quelli di installati),
  installa il primo file come installatore (è uno zip con installa.ps1); controlla_manomissione chiama esito_manomissione(rapporto)
  con firma sbagliata: va tolto (l'esclusione arriva dal gancio in iyokai_ac_api). Due inventari: ac_overlay.inventario e ac_finestre.
- Workflow ac-driver-windows.yml: togliere iyac_aiutante.vcxproj, aggiungere sessione.c/pulizia.c (già nel vcxproj), avviso.
- Owner: lotti attestati (Partner Center), RILASCI_CHIAVE_PUBBLICA, avvocato per AVVISO_REVERSE.md.
