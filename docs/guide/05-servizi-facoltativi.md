# 5. Servizi facoltativi

Il bot funziona anche senza. Ogni servizio si accende da solo quando scrivi la sua chiave nel `.env` e riavvii.

Dopo ogni modifica: `sudo systemctl restart iyokai-bot` (sul PC: `Ctrl+C` e `./avvia.sh`).

## Avvisi delle dirette

| Servizio | Dove si prende | Righe nel `.env` |
|---|---|---|
| **Twitch** | <https://dev.twitch.tv/console> → **Register Your Application**. Redirect: `http://localhost`, categoria «Chat Bot». Poi **Manage** → **New Secret**. Serve l'autenticazione a due fattori sull'account Twitch. | `TWITCH_CLIENT_ID`, `TWITCH_CLIENT_SECRET` |
| **Kick** | <https://kick.com/settings/developer> → crea un'app | `KICK_CLIENT_ID`, `KICK_CLIENT_SECRET` |
| **YouTube** | <https://console.cloud.google.com> → nuovo progetto → **API e servizi** → **Libreria** → «YouTube Data API v3» → **Abilita** → **Credenziali** → **Crea chiave API** | `YOUTUBE_API_KEY` |

La quota gratuita di YouTube basta: il bot fa una sola richiesta ogni 50 video da controllare.

## Intelligenza artificiale

1. Copia il file già pronto:

   ```bash
   cp config/ai_fornitori.env.example config/ai_fornitori.env
   ```

   Sul server: `sudo cp …`, poi `sudo chown iyokai:iyokai config/ai_fornitori.env && sudo chmod 600 config/ai_fornitori.env`.
2. Prendi le chiavi gratuite che vuoi e incollale **solo** dopo `AI_KEY_…=`. Chi resta senza chiave viene saltato.

| Servizio | Dove |
|---|---|
| Google Gemini | <https://aistudio.google.com/apikey> |
| Groq | <https://console.groq.com/keys> |
| Mistral | <https://console.mistral.ai/api-keys> |
| OpenRouter | <https://openrouter.ai/keys> |
| Cloudflare | <https://dash.cloudflare.com/profile/api-tokens>, permesso «Workers AI» |
| NVIDIA | <https://build.nvidia.com> (chiede il telefono) |
| Pollinations | <https://pollinations.ai>, per le immagini |

Con due o tre il bot ha già riserve sufficienti. Limiti e condizioni: [servizi_ai.md](../sviluppo/servizi_ai.md). Alcuni, nella versione gratuita, possono usare i testi per migliorare i loro modelli: per escluderli tutti, `AI_AMMETTI_ADDESTRANO=no`.

Poi, in ogni server: `/admin-ai attiva`.

## Musica

| Cosa | Dove | Righe |
|---|---|---|
| **Spotify** (leggere i titoli) | <https://developer.spotify.com/dashboard> → **Create app** | `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET` |
| Brani tuoi | una cartella sul server | `MUSICA_CARTELLA_OWNER`, `LAVALINK_LOCAL_ROOT=/audio/local` |

Per Spotify va anche messo `spotify: true` in `deploy/lavalink/application.yml`. Dettagli: [deploy/lavalink](../../deploy/lavalink/README.md).

## Sicurezza

| Cosa | Come |
|---|---|
| **Paese e VPN** nella verifica web | `python3 scripts/aggiorna_geoip.py` e `python3 scripts/aggiorna_vpn.py`; poi i percorsi stampati in `GEOIP_PAESI_MMDB` e `GEOIP_ASN_MMDB`. Rilanciali una volta al mese. [Dettagli](../sviluppo/verifica_vpn.md) |
| **Google Safe Browsing** (siti pericolosi) | stesso progetto Google di YouTube: abilita «Safe Browsing API» → `GOOGLE_SAFE_BROWSING_KEY` |
| **VirusTotal** | <https://www.virustotal.com> → profilo → **API key** → `VIRUSTOTAL_API_KEY` |
| **Cloudflare** (reputazione dei siti) | token con «Account → Intelligence → Read» → `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID` |

Sul server gli script si lanciano come l'utente del bot: `sudo -u iyokai .venv/bin/python scripts/aggiorna_geoip.py`.

## Altri

| Cosa | Dove | Righe |
|---|---|---|
| Ricerca immagini | <https://pixabay.com/api/docs/> | `PIXABAY_API_KEY` |
| Prezzi delle criptovalute | <https://www.coingecko.com/en/developers/dashboard>, piano Demo | `COINGECKO_API_KEY` |
| Archivio dei ticket su Google Drive | Google Cloud → ID client OAuth «Applicazione web», redirect `<indirizzo del pannello>/ticket/drive/callback` | `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` |
| Patreon | <https://www.patreon.com/portal/registration/register-clients>, callback `<indirizzo del pannello>/patreon/callback` | `PATREON_CLIENT_ID`, `PATREON_CLIENT_SECRET`, `PATREON_WEBHOOK_SECRET` |
| Voto su top.gg e simili | il segreto del webhook lo scegli tu | `VOTO_SEGRETO` |
| Età nel bot NSFW | <https://business.didit.me> | `NSFW_ETA_FORNITORE=didit`, `DIDIT_…` |
| Link al server di supporto | un invito senza scadenza | `SUPPORT_SERVER_URL` |

Il significato di ogni riga è scritto accanto, in `.env.example`.
