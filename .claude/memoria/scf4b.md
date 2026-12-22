# Memoria di SCF4b (sicurezza del servizio AC, Desktop e server, caccia SC4, D210)

## Aggiornata
20/12/2026 · ramo `fix/sicurezza-ac-servizio` · copia /home/user/wt-sc-acs · DB iyokai_wsic3

## In corso
- Previsione: 8 voci (scheda SCF4b + aggiunta dell'orchestratore), mi fermo dopo l'ultima o a contesto pieno.
- Aggiunta (prima della doc): bit del driver IYAC_PROBE_BAR_OUT_OF_RESOURCES 0x0200 -> segnale «bar_fuori_risorse»;
  IYAC_LOG_SYSTEM_VOLUME 0x10 assente -> segnale. Righe dell'intestazione SOLO uguali a origin/fix/sicurezza-ac-driver.
- Tutte le voci fatte e pubblicate. Ramo: «smoke da fare» dopo il merge (orchestratore). Prossimo: niente, aspetto revisione.

## Fatto
- Voce 1 W2+SC4-2+W6: torneo.c/torneo_analisi.c (P-256, sfida monouso), pipe.c, avvio.c, pcie.c; core/tornei/ac_torneo_logic.py,
  autorizza_torneo + POST /api/ac/torneo, segnale stato_torneo_diverso (una volta ogni 30 min); Desktop TORNEO sfida + collega().

- Voce 3 W4: elenco.c rifiuta l'elenco più vecchio (stato «vecchio», data in HKLM ElencoData); server AC_ELENCO_ULTIMO.
- Voce 5 SC4-5: pipe.c prima istanza FIRST, la prossima nasce prima di servire, max 2, IU senza FILE_APPEND_DATA;
  Desktop ac_pipe_win.py (CreateFileW SQOS IDENTIFICATION, PID del server = PID del servizio dallo SCM).
- Voce 4 W5: segnali risposta_lenta (>5 s), ek_condivisa (ac_tpm_attivazioni, indice 1093), hwid_cambiati_in_torneo
  (dalla prima build scaricata; EK, SMBIOS, MachineGuid, installazione; dischi e MAC no).
- Aggiunta driver: 3 righe di iyac_ioctl.h uguali a main; bar_fuori_risorse (40, avviso da solo),
  registro_senza_volume_sistema (20), campo registro.volume_sistema.
- Voce 2 W1: chiave del torneo non esportabile, certificata dalla AIK (chiave_attestata), quote su H(nonce||H(corpo));
  server chiave_attestata()/attestata, segnali tpm_chiave_non_attestata, tpm_quote_senza_corpo, tpm_non_attestato.
- Voce 7: MINACCE.md 3.3 e 3.4 (difese nuove, cosa copre il TPM, limiti), rischi residui 6 e 7.
- Voce 6 SC4-6: tornei_pacchetto.desktop_installato (solo %ProgramFiles%\iYokai\iYokai.exe) + controllo in installa.ps1.

## Cose imparate
- Le chiavi del servizio sono ECDSA P-256 (CNG): CNG non ha Ed25519 per firmare/verificare. Messaggio del torneo in P-256.
- Nessuno manda «SONDE accendi»: sonde accese di norma a torneo aperto firmato, spegnerle vuole l'autorizzazione.
- Test C del servizio: logica pura in *_analisi.c (gcc nativo), resto controllo di sintassi con mingw (compilatori.py).

- I 3 test `ffmpeg_mancante` di test_desktop_tornei_flusso non sono miei (SC3-8 su main): ignorarli.
- Fake del Desktop: PipeFinta risponde da sola a «TORNEO sfida» e stacca il messaggio firmato (`autorizzati`).

## Aperto
- W1: magia 'SDAK' e NCRYPTBUFFER_CLAIM_KEYATTESTATION_NONCE=49 da confermare su un PC vero (VERIFICA_LIVE punto 12).
- test_ac_avvisi: il rapporto di prova ora dice torneo aperto e sonde accese (dopo D210 il segnale di stato era giusto).
- test_desktop_caccia: `troppi_caricamenti` senza err_ in it.json già sulla base (core/app/desktop_api.py): non mio.
- Nessuno manda ELENCO al servizio (né Desktop né pacchetto): da decidere chi lo consegna. AC_ELENCO_ULTIMO nel .env.
- Server: AC_TORNEO_CHIAVE nel .env e chiave pubblica in torneo.c (owner, prima della build).
