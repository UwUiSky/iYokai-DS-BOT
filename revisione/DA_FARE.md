# DA_FARE.md — Tutto ciò che resta

Dal 22/12/2026 ciò che resta si tiene **qui**, non nelle issue (D227). Una issue si apre solo per un
problema nuovo e si chiude quando il codice è unito. Le prove, passo per passo, sono in
`03-verifica/VERIFICA_LIVE.md`: qui c'è solo il codice della prova.

## 1. Prima di accendere il bot in un server vero

- [ ] `ENVIRONMENT=production`; `ENABLE_EVAL` vuoto; `ENABLE_HOT_PATCH=0`; `PREMIUM_ALPHA_UNLOCK_ALL` spento.
- [ ] `WEB_BIND_HOST=127.0.0.1`, davanti nginx in https che **riscrive** `X-Forwarded-For`; `WEB_PANEL_TRUSTED_PROXY=127.0.0.1`.
- [ ] `OWNER_TOTP_SECRET` impostato: senza, i comandi owner delicati si rifiutano.
- [ ] Segreti lunghi e diversi tra loro (li crea `scripts/installa.sh`); `COPIE_DB_CHIAVE` impostata e il `.env` salvato anche fuori dal server (D234).
- [ ] **Una copia di tutto il `.env` fuori dal server**: senza, le copie del database non si aprono.
- [ ] Portale di Discord: indirizzi di ritorno esatti, solo gli intent usati (`docs/INTENT_PRIVILEGIATI.md`), app NSFW fuori da App Discovery.
- [ ] Bot iYokai Mod sempre acceso: log e sicurezza non devono dipendere dal bot principale.
- [ ] GitHub: avvisi Dependabot e blocco dei segreti nei push.
- [ ] Se si sospetta una fuga di un token: cambiarlo subito nel portale e nel `.env`, poi riavviare.

## 2. Cose che può fare solo l'owner

| Cosa | Per cosa serve | Venuta da |
|---|---|---|
| Account Didit (chiave, workflow, segreto del webhook) e controllo che non addestri sui selfie | Verifica dell'età con selfie del bot NSFW; senza vale l'età dichiarata | #94, D204 |
| App YouTube e X approvate (OAuth) | Caricare le clip oltre 100 MB; il codice c'è, è spento | #181, D181 |
| Certificato EV in HSM e account Partner Center | Firma del driver e del programma | #179, D172 |
| Chiave dell'elenco AC (`servizio/elenco.c` e `.env`), `AC_CONFRONTI_CHIAVE` | iYokai AC in produzione | #179, D212 |
| Chiave di rilascio Android | Firmare l'APK | #183 |

## 3. Prove dal vivo ancora da fare

| Area | Prove in VERIFICA_LIVE.md | Venuta da |
|---|---|---|
| Sicurezza | `SC-INIEZIONI`, `SC-AI`, `SC-WEB`, `SC-LACUNE`, `SIC-*` | #150 |
| Anticheat | `SC-AC-DRIVER` (macchina virtuale con Driver Verifier), `SC-AC-SERVIZIO` (Windows con TPM 2.0), `AC-*` | #179 |
| Desktop | `DSK-DISPOSITIVI`, `DSK-INCOLLA`, `DSK-CLIP-GRANDI` e le altre `DSK-*` | #181, #108 |
| Android | `AND-*` | #183 |
| Voce di Yokai | `VOCE-EVENTI`, `VOCE-AI`, `VOCE-TICKET`, `VOCE-RADIO`, `MUS-ANNUNCIO` | #142 |
| Bot NSFW | «Istanza NSFW» (r9), «Età dichiarata» (NS1) | #94 |

## 4. Codice ancora da scrivere

- [ ] **Riepilogo del giorno in un vocale di un minuto** (#142, passo 4): il riepilogo scritto c'è, manca a voce.
- [ ] **Android:** notifiche push e APK scaricabile dal sito. Dal 2027 Google chiede agli autori di registrarsi anche per le
      app fuori dal Play Store: conto completo 25 dollari, oppure gratuito fino a 50 dispositivi. Senza, chi installa deve
      attivare a mano la «procedura avanzata» (un giorno di attesa).
- [ ] **iPhone:** c'è l'app web (`/app` del pannello, D230). L'app vera aspetta l'account Apple a pagamento: senza, non si può
      dare a nessuno, nemmeno dal sito.
- [ ] **AC:** varianti del driver attestate da Microsoft per ogni torneo; servono prima certificato e account (parte 2).
- [ ] **Chiavi nell'indirizzo** (Pixabay, GIPHY, Tenor, proxycheck): lo vogliono quei servizi; non devono mai finire nei log.
- [ ] **File ancora grandi:** `role_menus`, `actions`, `backup`.

## 5. Registro degli aggiornamenti

La issue #143 è chiusa ma resta il registro: la sentinella (1° e 15 del mese) ci scrive lo stesso i commenti e la tabella.
Una falla di sicurezza nuova apre comunque una issue a parte.
