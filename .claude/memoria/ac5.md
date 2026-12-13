# Memoria di AC5 (AC immacolato, #179)

## Aggiornata
13/12/2026 · ramo `feat/ac-immacolato` · ultimo commit `e7e0b725`

## In corso
- Voce D187 (dopo voci 1-3): moduli rinnovati ogni poche ore + domande a sorpresa a tempo misurato.
- Poi: documenti (PROGETTO.md, VERIFICA_SICUREZZA.md, CONTRATTO_API_AC.md, FIRMA_DRIVER.md, COPERTURA_E_OVERLAY.md).

## Fatto
- ac_avvio.py: RIAVVIO forzato/rimanda, SESSIONE, OVERLAY, PULIZIA, pacchetto (`20b1cc27`).
- Server: migrazione 1075, ac_build_logic/servizio, ac_controllo.esito_manomissione, rotte pacchetto/sessione/pulizia, avviso 10 lingue (`2be56e17`).
- Servizio C: sessione.c, pulizia.c, riavvio forzato, via aiutante (inventario in desktop ac_overlay.inventario) (`f126cae8`).
- costruisci.py, riserva_driver.py, scripts/ac_costruttore.py, iyac_lotto.h (`e7e0b725`).

## Cose imparate
- DB di test iyokai_wac5: DATABASE_URL sempre davanti a pytest. Se cambia 1075: DROP tabelle nuove + DELETE schema_migrations 1075.
- Le fixture devono patchare S.build.repo e S.controllo.repo.
- contratto.corpo_funzione taglia funzioni lunghe: usare l'indice del testo.
- rilasci.PERCORSO_DOWNLOAD: al massimo 3 segmenti (ac/T-U/iyac-ac.zip).

## Aperto
- Workflow ac-driver-windows.yml (non toccato): togliere iyac_aiutante.vcxproj, rigenerare avviso, build per torneo.
- Owner: attestazione Partner Center dei lotti, chiave Ed25519 RILASCI_CHIAVE_PUBBLICA, avvocato per AVVISO_REVERSE.md.
