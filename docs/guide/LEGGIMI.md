# Guide passo passo

Da zero a tutto acceso. Ogni guida dice cosa serve, cosa scrivere e come capire se ha funzionato.

**Se parti da zero, segui queste tre in ordine:**

1. [Account e chiavi](01-account-e-chiavi.md): creare i bot su Discord e segnarsi i codici. Circa un'ora, la prima volta.
2. Installare il bot, in uno di questi due modi:
   - [Su un server](02-bot-sul-server.md): sempre acceso. È quello vero.
   - [Sul tuo PC](03-bot-sul-tuo-pc.md): per provare (Windows, Linux, macOS).
3. [Pannello web](04-pannello-web.md): il sito di gestione. Serve anche a Desktop, Android e verifica dalla pagina web.

**Poi, solo se ti servono:**

| Guida | A cosa serve |
|---|---|
| [Servizi facoltativi](05-servizi-facoltativi.md) | Twitch, YouTube, AI, Spotify, meteo, VPN… con dove si prende ogni chiave |
| [iYokai Desktop](06-desktop.md) | avviare e compilare il programma per PC |
| [App Android](07-android.md) | compilare e firmare l'APK |
| [Anticheat](08-anticheat.md) | compilare driver e servizio di Windows |
| [Il sito](09-sito.md) | avviare e compilare il sito |
| [Aggiornare e fare copie](10-aggiornare-e-copie.md) | versioni nuove, copie di ogni notte, ripristino |
| [Se qualcosa non va](11-problemi.md) | gli errori più comuni |
| [Provare le modifiche](12-prove.md) | per chi cambia il codice |

Come si **usa** il bot su Discord è nella [wiki](../wiki/Home.md).

## Cosa si compila dove

| Parte | Windows | Linux | macOS |
|---|---|---|---|
| Bot e pannello (non si compila: si avvia) | sì | sì | sì |
| Desktop, dal sorgente | sì | sì, senza clip | sì, senza clip |
| Desktop, programma `.exe` | **sì** | no | no |
| App Android | sì | sì | sì |
| Anticheat | **sì** | no | no |
| Sito | sì | sì | sì |

Le parti «solo Windows» le costruisce anche GitHub da solo a ogni modifica: si scaricano dalla scheda **Actions**, senza avere un PC Windows pronto.

## Quattro regole

1. Il file `.env` contiene le chiavi di tutto. **Non si manda a nessuno**, non si carica su GitHub, non si fotografa.
2. Tieni una copia del `.env` fuori dal server, in un gestore di password. Senza, le copie del database non si aprono.
3. Un token finito nel posto sbagliato si cambia subito: Developer Portal → **Bot** → **Reset Token**.
4. Prova le novità su un bot di prova, non su quello vero.
