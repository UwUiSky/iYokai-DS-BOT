<div align="center">

# iYokai

**Un solo bot Discord per tutto il server: moderazione, sicurezza, ticket, livelli, musica, giochi, avvisi, backup, tornei.**

Oltre 1.200 comandi · 10 lingue · pannello web · programma per PC · app Android

[Wiki](docs/wiki/Home.md) · [Wiki in English](docs/wiki/Home-EN.md) · [Installarlo](docs/guide/LEGGIMI.md) · [Tutti i comandi](docs/comandi/it.md) · [Segnala un problema](https://github.com/UwUiSky/iYokai-DS-BOT/issues)

*Fase di prova: il codice è completo e controllato in automatico, mancano le prove dal vivo su Discord.*

</div>

---

## Chi è iYokai

Gli *yōkai* sono gli spiriti dei racconti giapponesi: quasi invisibili, un po' dispettosi, sempre presenti. iYokai è quello che abita il tuo server. Sta zitto finché va tutto bene, tiene lontano chi vuole fare danni, si ricorda di tutti e la sera mette la musica.

In pratica: **sostituisce una decina di bot diversi**. Ogni funzione è un modulo che si accende e si spegne. Si configura con i comandi o dal browser, e parla la lingua di chi scrive.

## Cosa sa fare

| | |
|---|---|
| **Protegge** | anti-raid, anti-nuke, canale trappola, filtri dei messaggi, verifica all'ingresso, lista di ban condivisa → [Sicurezza](docs/wiki/Sicurezza.md), [AutoMod](docs/wiki/AutoMod.md) |
| **Modera** | avvisi, silenzi, ban, casi numerati, note, ricorsi, log di tutto → [Moderazione](docs/wiki/Moderazione.md), [Log](docs/wiki/Log.md) |
| **Aiuta** | ticket con trascrizioni, benvenuti, ruoli, messaggi programmati, promemoria, sondaggi → [Ticket](docs/wiki/Ticket.md), [Messaggi](docs/wiki/Messaggi-e-automazioni.md) |
| **Diverte** | livelli, monete, clan, negozio, sala giochi, drop, animali → [Livelli ed economia](docs/wiki/Livelli-ed-economia.md), [Giochi](docs/wiki/Giochi.md) |
| **Suona** | cinque bot musicali insieme, uno per canale, più la radio → [Musica](docs/wiki/Musica.md) |
| **Avvisa** | Twitch, YouTube, Kick, feed, webhook → [Avvisi](docs/wiki/Avvisi.md) |
| **Ricorda** | copia di ogni server ogni notte, e ripristino → [Backup](docs/wiki/Backup.md) |
| **Organizza** | tornei con tabelloni, arbitri e anticheat dichiarato → [Tornei](docs/wiki/Tornei-e-anticheat.md) |
| **Risponde** | assistente AI, solo dove l'admin lo accende → [Intelligenza artificiale](docs/wiki/Intelligenza-artificiale.md) |

## La squadra

iYokai è fatto di più applicazioni, così un problema in una non ferma le altre.

| Nome | Compito |
|---|---|
| **iYokai** | i comandi e la configurazione |
| **iYokai Music** 1-5 | la musica, un canale vocale ciascuno |
| **iYokai Creator** | i server di riserva |
| **iYokai Mod** (facoltativo) | log e sicurezza, separati dal principale |
| **iYokai NSFW** (facoltativo) | contenuti per adulti, solo nei canali giusti |
| **iYokai App** (facoltativo) | comandi sul tuo account, anche dove il bot non c'è |
| **Pannello web** | tutto dal browser, anche dal telefono |
| **iYokai Desktop** | stato personalizzato, clip, notifiche sul PC |
| **iYokai per Android** | il pannello e le notifiche in tasca |
| **iYokai AC** | anticheat per i tornei, con il consenso di chi gioca |

## Installarlo

Su un server Debian 13 o Ubuntu 24.04:

```bash
git clone https://github.com/UwUiSky/iYokai-DS-BOT.git /opt/iyokai
cd /opt/iyokai
sudo scripts/installa.sh
```

Prima servono i bot creati su Discord: la [guida passo passo](docs/guide/LEGGIMI.md) parte da lì, da zero.

## Documenti

| Cerchi | Vai a |
|---|---|
| come si usa e si configura | [Wiki](docs/wiki/Home.md) |
| come si installa, si compila, si aggiorna | [Guide](docs/guide/LEGGIMI.md) |
| l'elenco dei comandi, in 10 lingue | [Comandi](docs/comandi/it.md) |
| tutto il resto, per chi sviluppa | [Mappa dei documenti](docs/LEGGIMI.md) |

## Privacy e sicurezza

- Ogni dato raccolto è elencato nella pagina [Privacy](docs/wiki/Privacy.md). Ognuno può scaricare o cancellare i suoi.
- iYokai **non addestra modelli** con i messaggi e non automatizza account di persone.
- Token e chiavi stanno solo nel file `.env`, mai qui.
- Trovata una falla? Scrivila **in privato** al proprietario, non in un'issue pubblica.

Paese nella verifica web: *IP to Country Lite* di [DB-IP.com](https://db-ip.com), licenza [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
