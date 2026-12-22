"""
core/base/config.py
===================
Punto UNICO da cui tutto il resto del bot legge la configurazione.

Perché questo file esiste
--------------------------
Invece di sparpagliare `os.getenv("QUALCOSA")` in giro per tutti i cog,
ogni valore passa da qui. Vantaggi concreti:

1. Se manca una variabile obbligatoria, il bot si rifiuta di PARTIRE,
   con un messaggio che dice esattamente quale variabile manca —
   invece di crashare in modo criptico dopo 20 minuti di uptime
   quando finalmente qualcuno prova a usare quella feature.
2. Se in futuro cambi il nome di una variabile d'ambiente, tocchi
   un solo file, non 40 cog diversi.
3. I tipi sono già convertiti (int, bool, ecc.): il resto del codice
   non deve mai fare `int(os.getenv(...))` in giro.

Come si usa altrove nel progetto
----------------------------------
    from core.config import config

    bot_token = config.YOKAI_BOT_TOKEN
    if config.is_production:
        ...
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field

from dotenv import load_dotenv

# Carica il file .env nella cartella del progetto.
# Se .env non esiste, load_dotenv non fa nulla di male: semplicemente
# le variabili non vengono trovate e la validazione qui sotto le segnala.
load_dotenv()


def _require(name: str) -> str:
    """
    Legge una variabile d'ambiente OBBLIGATORIA.
    Se manca o è vuota, interrompe l'avvio del bot con un messaggio
    chiaro invece di lasciare che il valore mancante causi un errore
    più avanti, magari dentro un comando usato da un utente.
    """
    value = os.getenv(name, "").strip()
    if not value:
        print(
            f"\n[CONFIG] ERRORE: la variabile d'ambiente '{name}' è "
            f"obbligatoria e non è impostata (o è vuota).\n"
            f"Controlla il tuo file .env — puoi partire da .env.example "
            f"come modello.\n",
            file=sys.stderr,
        )
        sys.exit(1)
    return value


def _require_int(name: str) -> int:
    """
    Legge una variabile d'ambiente OBBLIGATORIA che deve essere un
    numero intero (gli ID di Discord). Un valore non numerico ferma
    l'avvio con un messaggio che nomina la variabile.
    """
    value = _require(name)
    try:
        return int(value)
    except ValueError:
        print(
            f"\n[CONFIG] ERRORE: la variabile d'ambiente '{name}' deve essere "
            f"un numero intero (un ID di Discord, solo cifre), trovato: "
            f"'{value}'.\nControlla il tuo file .env.\n",
            file=sys.stderr,
        )
        sys.exit(1)


def _optional(name: str, default: str = "") -> str:
    """Legge una variabile d'ambiente opzionale, con un default."""
    return os.getenv(name, default).strip()


def _proxy_fidati_da_ambiente() -> str:
    """
    `WEB_PANEL_TRUSTED_PROXY`: non impostata = 127.0.0.1 e ::1; «nessuno» = nessun proxy (vuoto). Con l'ascolto solo
    in locale e nessun proxy fidato il bot rifiuta di partire: dietro il proxy tutti avrebbero lo stesso IP.
    """
    grezzo = os.getenv("WEB_PANEL_TRUSTED_PROXY", "").strip()
    if not grezzo:
        return "127.0.0.1,::1"
    valore = "" if grezzo.lower() == "nessuno" else grezzo
    host = os.getenv("WEB_BIND_HOST", "127.0.0.1").strip()
    if not valore and host in ("127.0.0.1", "::1", "localhost"):
        print(
            "[CONFIG] ERRORE: WEB_BIND_HOST è locale ma WEB_PANEL_TRUSTED_PROXY è «nessuno»: dietro il reverse proxy "
            "tutti avrebbero l'IP 127.0.0.1. Lascia il valore di base (127.0.0.1,::1) o scrivi l'IP del proxy.",
            file=sys.stderr,
        )
        sys.exit(1)
    return valore


def _optional_int(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        print(
            f"[CONFIG] ERRORE: '{name}' deve essere un numero intero, "
            f"trovato: '{raw}'",
            file=sys.stderr,
        )
        sys.exit(1)


def _optional_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name, "").strip().lower()
    if not raw:
        return default
    if raw in ("1", "true", "yes", "on"):
        return True
    if raw in ("0", "false", "no", "off"):
        return False
    print(
        f"[CONFIG] ERRORE: '{name}' deve essere true/false (o 1/0, yes/no, "
        f"on/off), trovato: '{raw}'",
        file=sys.stderr,
    )
    sys.exit(1)


def _optional_versione(name: str) -> str:
    """Una versione «1.2.3», o vuoto. Scritta storta = il bot non parte: un blocco creduto acceso non deve restare spento."""
    valore = _optional(name)
    if valore and not re.fullmatch(r"\d{1,4}\.\d{1,4}\.\d{1,4}", valore):
        print(f"[CONFIG] ERRORE: '{name}' deve essere come 1.2.3, trovato: '{valore}'", file=sys.stderr)
        sys.exit(1)
    return valore


AMBIENTI_AMMESSI = ("development", "production")


def _require_environment() -> str:
    """
    ENVIRONMENT decide i default di ENABLE_EVAL e PREMIUM_ALPHA_UNLOCK_ALL
    (spenti solo in produzione). Un valore sconosciuto ("prod", "live")
    o assente li accenderebbe in silenzio: meglio non partire.
    Maiuscole e spazi intorno non contano.
    """
    valore = os.getenv("ENVIRONMENT", "").strip().lower()
    if valore not in AMBIENTI_AMMESSI:
        print(
            f"\n[CONFIG] ERRORE: la variabile d'ambiente 'ENVIRONMENT' deve valere "
            f"{' oppure '.join(AMBIENTI_AMMESSI)}, trovato: '{valore}'.\n"
            f"Impostala nel file .env (vedi .env.example).\n",
            file=sys.stderr,
        )
        sys.exit(1)
    return valore


@dataclass(frozen=True)
class Config:
    """
    Contenitore immutabile (frozen=True) di tutta la configurazione.
    Immutabile apposta: nessun cog dovrebbe MAI modificare questi
    valori a runtime — se serve un valore che cambia, appartiene al
    database (guild_config), non a questa classe.
    """

    # --- Discord: token -------------------------------------------
    # SEC-16: repr=False su tutti i campi segreti di questa classe —
    # un `logger.info(config)` o un `print(config)` di debug lasciato
    # per sbaglio non deve stampare token/password/chiavi in chiaro
    # nei log. I valori restano normalmente leggibili accedendo al
    # campo per nome (config.YOKAI_BOT_TOKEN), cambia solo cosa mostra
    # repr()/str() dell'intero oggetto.
    YOKAI_BOT_TOKEN: str = field(repr=False)
    YOKAI_CREATOR_TOKEN: str = field(repr=False)
    MUSIC_TOKENS: list[str] = field(repr=False)  # istanze music (da 5 a 20), in ordine

    # --- Discord: ID di controllo -----------------------------------
    OWNER_ID: int
    MAIN_GUILD_ID: int

    # --- Database -----------------------------------------------------
    # repr=False: la password è dentro l'URL (postgresql://utente:PASSWORD@host/db).
    DATABASE_URL: str = field(repr=False)
    DB_POOL_MIN: int
    DB_POOL_MAX: int

    # --- Ambiente ----------------------------------------------------
    ENVIRONMENT: str
    LOG_LEVEL: str

    # --- Lavalink ------------------------------------------------------
    LAVALINK_HOST: str
    LAVALINK_PORT: int
    LAVALINK_PASSWORD: str = field(repr=False)
    # Nodi pubblici multipli in fallback (SPEC.md §9), invece di
    # self-hostare Lavalink sulla stessa VM del bot (peserebbe
    # centinaia di MB extra — vedi PROGRESS.md, decisione presa con
    # l'utente). Formato: "uri1|password1,uri2|password2,...", vuoto
    # di default — se vuoto, il cog Music usa i tre campi sopra
    # (LAVALINK_HOST/PORT/PASSWORD, comportamento originale invariato
    # per chi preferisce comunque self-hostare un singolo nodo).
    LAVALINK_NODES: str = field(default="", repr=False)
    # Fonti musicali accese dall'owner (elenco con virgole); vuota = quelle di base.
    # Le chiavi (SPOTIFY_*, APPLE_*) NON stanno qui: il bot sa solo se ci sono.
    MUSIC_SOURCES_ENABLED: str = field(default="")
    # M 8.4: radice delle tracce locali COME LA VEDE il nodo Lavalink (con
    # Docker è il punto di montaggio, es. /audio/local). Vuota = la stessa
    # cartella del bot (MAIN_RADIO_LOCAL_FOLDER).
    LAVALINK_LOCAL_ROOT: str = field(default="")
    # MUS-069: file di log del Lavalink locale (es. deploy/lavalink/logs/spring.log), letto da `/owner-radio log`.
    LAVALINK_LOG_FILE: str = field(default="")

    # Token dell'istanza NSFW (NF-23, core/nsfw/nsfw_bot.py): facoltativo.
    # Vuoto = l'istanza non parte. Ha un default, quindi sta dopo i
    # campi obbligatori.
    NSFW_TOKEN: str = field(default="", repr=False)

    # Token di iYokai Mod (D15): facoltativo. Vuoto = log e sicurezza
    # restano sul bot principale, come prima.
    YOKAI_MOD_TOKEN: str = field(default="", repr=False)

    # Token di iYokai App (NF-36, core/app/user_app_bot.py): applicazione che
    # l'utente installa su di sé. Facoltativo: vuoto = l'app non parte.
    YOKAI_APP_TOKEN: str = field(default="", repr=False)

    # Twitch (SPEC.md §10.1/10.2) — opzionali: vuoti finché l'utente
    # non registra un'app su dev.twitch.tv. Il watcher (core/twitch_
    # watcher.py) resta semplicemente inattivo finché non sono
    # compilati, non fa fallire l'avvio del bot.
    TWITCH_CLIENT_ID: str = field(default="")
    TWITCH_CLIENT_SECRET: str = field(default="", repr=False)

    # YouTube Data API (SPEC.md §10.4) — opzionale, stesso principio
    # di TWITCH_CLIENT_ID/SECRET sopra: vuota finché l'utente non crea
    # una API key sulla Google Cloud Console. Il watcher (core/
    # youtube_watcher.py) resta inattivo finché non è compilata, non
    # fa fallire l'avvio del bot. Lo stato LIVE si legge dal
    # feed RSS del canale (nessuna quota) più una `videos.list` per
    # gruppo di 50 ID (1 unità di quota, D5): serve la chiave, per
    # questo è un metodo di sblocco separato e opzionale, non
    # abilitato di default.
    YOUTUBE_API_KEY: str = field(default="", repr=False)
    # Clip di iYokai Desktop (CL2, D159): canale «archivio clip» nel server del bot, dove il bot carica i video.
    # 0 = la funzione è spenta. Il server deve avere il livello 3 di boost per i file da 100 MB.
    CLIP_ARCHIVIO_CHANNEL_ID: int = field(default=0)

    # Pixabay (SPEC.md §16.9, ricerca immagini SFW) — opzionale, vuota
    # finché l'utente non crea una API key gratuita su pixabay.com/
    # api/docs/. `/immagini search-image` (cogs/fun/entertainment.py)
    # risponde con un messaggio che spiega come attivarla finché è
    # vuota, invece di fallire in modo criptico. Pixabay applica il
    # proprio filtro SFW lato server (`safesearch=true`, impostato
    # sempre da core/immagini/image_search_fetcher.py) — non è compito di
    # questo bot rifiltrare i risultati.
    PIXABAY_API_KEY: str = field(default="", repr=False)

    # Controllo dei link (AMD-030, D111): servizi esterni facoltativi. Ognuno si spegne da solo se la chiave manca.
    # Mai nei log; chi li usa legge solo da qui (core/moderazione/controllo_link_servizi.py).
    GOOGLE_SAFE_BROWSING_KEY: str = field(default="", repr=False)
    CLOUDFLARE_API_TOKEN: str = field(default="", repr=False)
    CLOUDFLARE_ACCOUNT_ID: str = field(default="", repr=False)
    VIRUSTOTAL_API_KEY: str = field(default="", repr=False)

    # Prezzi cripto di /utility-web prezzo (CoinGecko, piano Demo, D69). Vuota = il comando risponde che non è attivo.
    COINGECKO_API_KEY: str = field(default="", repr=False)

    # Radio condivisa del bot principale (SPEC.md §9.11) — cartella
    # locale per gli inediti dell'utente, letta SOLO dal nodo
    # Lavalink locale/self-hostato (i nodi pubblici non hanno accesso
    # al filesystem di questa macchina — verificato prima di
    # progettare questa feature). Vuota di default: gli inediti
    # restano semplicemente non disponibili finché non è impostata.
    MAIN_RADIO_LOCAL_FOLDER: str = field(default="")
    # MUS-018 (D111): cartella di brani dell'owner (anteprime di brani non ancora pubblicati). Vuota = si usa
    # MAIN_RADIO_LOCAL_FOLDER; se anche quella e' vuota la funzione e' spenta.
    MUSICA_CARTELLA_OWNER: str = field(default="")

    # --- Memory Guard --------------------------------------------------
    # Soglia oltre la quale il Memory Guard forza una garbage
    # collection e, se il consumo resta alto, avvisa il proprietario
    # in DM (con cooldown — vedi core/base/memory_guard_logic.py). Ha un
    # default (opzionale), quindi va DOPO tutti i campi obbligatori
    # della dataclass — un default seguito da un campo senza default
    # fa fallire la definizione della classe stessa (regola di
    # dataclass, non specifica di questo progetto).
    MEMORY_ALERT_THRESHOLD_MB: int = field(default=512)

    # --- Server web (SEC-14) ---------------------------------------------
    # Indirizzo su cui ascoltano TUTTI i piccoli server web del progetto
    # (callback OAuth2 del restore, webhook custom in ricezione — sotto).
    # Default "127.0.0.1": solo localhost, non tutte le interfacce di
    # rete. Chi vuole esporli davvero mette un reverse proxy con HTTPS
    # davanti e lo fa puntare a questo indirizzo/porta, invece di
    # cambiare questo valore in "0.0.0.0" (che li espone in HTTP semplice
    # su tutta la rete).
    WEB_BIND_HOST: str = field(default="127.0.0.1")

    # --- Web panel (opzionali finché quel modulo non è attivo) -----------
    OAUTH2_CLIENT_ID: str = field(default="")
    OAUTH2_CLIENT_SECRET: str = field(default="", repr=False)
    OAUTH2_REDIRECT_URI: str = field(default="")
    WEB_PANEL_SECRET_KEY: str = field(default="", repr=False)
    # Indirizzo pubblico del pannello (https, dietro un reverse proxy), senza barra
    # finale. Il redirect OAuth2 del pannello è questo + "/callback".
    WEB_PANEL_PUBLIC_URL: str = field(default="")
    WEB_ALLEGATI_PUBLIC_URL: str = field(default="")
    # Versione minima dell'app Android (es. "1.2.0"): le più vecchie ricevono 426. Vuoto = nessun blocco.
    ANDROID_VERSIONE_MINIMA: str = field(default="")
    # Verifica dell'età con selfie per il bot NSFW (D204): vuoto = spenta, resta l'età dichiarata.
    NSFW_ETA_FORNITORE: str = field(default="")
    NSFW_ETA_VERIFICA_RICHIESTA: bool = field(default=False)
    DIDIT_API_KEY: str = field(default="", repr=False)
    DIDIT_WORKFLOW_ID: str = field(default="")
    DIDIT_WEBHOOK_SECRET: str = field(default="", repr=False)
    # Porta locale del pannello (indirizzo: WEB_BIND_HOST).
    WEB_PANEL_PORT: int = field(default=8422)
    # IP dei reverse proxy fidati, separati da virgola: solo da questi si legge
    # X-Forwarded-For (limite di frequenza per IP). Di base 127.0.0.1 e ::1 (il reverse
    # proxy sulla stessa macchina). «nessuno» = nessun proxy: con l'ascolto solo in locale
    # il bot non parte (tutti avrebbero l'IP 127.0.0.1 e si bloccherebbero a vicenda).
    WEB_PANEL_TRUSTED_PROXY: str = field(default="127.0.0.1,::1")

    # --- Restore utenti via OAuth2 (SPEC.md §11.11) ---------------------
    # Chiave di cifratura (AES-256-GCM) dei token OAuth altrui salvati
    # per il restore massivo — MAI in chiaro nel DB (core/oauth_crypto.
    # py). Va generata una volta con Fernet.generate_key() o 32 byte
    # casuali in base64 e non deve MAI cambiare senza prima decifrare
    # e ricifrare tutti i token esistenti (altrimenti diventano
    # illeggibili per sempre). Vuota finché il modulo non è configurato
    # — in quel caso il restore via OAuth resta disattivato (nessun
    # crash, il chiamante lo controlla esplicitamente).
    OAUTH_ENCRYPTION_KEY: str = field(default="", repr=False)
    # D67: chiave (AES-256, base64 di 32 byte) che cifra gli IP della verifica web (`core/verifica/verify_ip.py`).
    # Vuota: gli IP non si salvano affatto (mai in chiaro). Cambiarla rende illeggibili gli IP già salvati.
    VERIFY_IP_ENCRYPTION_KEY: str = field(default="", repr=False)
    # TKT-072 (D111): chiave (AES-256, base64 di 32 byte) che cifra le trascrizioni dei ticket conservate per il
    # pannello. Vuota: si usa OAUTH_ENCRYPTION_KEY; se manca anche quella, le trascrizioni NON si conservano.
    TICKET_TRASCRIZIONI_KEY: str = field(default="", repr=False)
    # Chiave del testo dei messaggi dei log (LOG-029, D122). Vuota: si usa TICKET_TRASCRIZIONI_KEY; senza nessuna chiave il testo non si salva.
    LOG_TESTI_KEY: str = field(default="", repr=False)
    # Porta su cui core/backup/restore_web_server.py ascolta le callback
    # OAuth2 di Discord dopo che un utente autorizza il restore
    # (indirizzo: WEB_BIND_HOST, condiviso con il server webhook sotto).
    RESTORE_WEB_PORT: int = field(default=8420)
    # Controllo di salute `/salute` (indirizzo: WEB_BIND_HOST, di base solo locale). 0 = spento.
    SALUTE_PORT: int = field(default=8424)

    # --- Voto al bot su un sito di elenchi (D119, D120) ----------------
    # Segreto che il sito (es. top.gg) manda con ogni voto, e porta del piccolo server che lo riceve
    # (indirizzo: WEB_BIND_HOST). Senza segreto il modulo «voto» resta spento e non apre nessuna porta.
    VOTO_SEGRETO: str = field(default="", repr=False)
    VOTO_PORT: int = field(default=8425)

    # --- Piani e Patreon (D59, CFG-036, CFG-040) -------------------------
    # Altri server dell'owner il cui boost dà il Premium (si somma a MAIN_GUILD_ID), ID separati da virgola.
    PREMIUM_BOOST_GUILD_IDS: str = field(default="")
    # Patreon: senza queste chiavi il modulo resta spento (nessuna rotta, nessun errore).
    PATREON_CLIENT_ID: str = field(default="")
    PATREON_CLIENT_SECRET: str = field(default="", repr=False)
    PATREON_WEBHOOK_SECRET: str = field(default="", repr=False)
    PATREON_PORT: int = field(default=8423)
    # TKT-073 (#157): Google Drive come archivio dei transcript dei ticket. Senza queste due chiavi il collegamento a Drive è spento.
    GOOGLE_CLIENT_ID: str = field(default="")
    GOOGLE_CLIENT_SECRET: str = field(default="", repr=False)

    # --- Webhook custom in ricezione (SPEC.md §10.8) --------------------
    # Porta su cui core/web/custom_webhook_server.py ascolta i webhook PUSH
    # di servizi terzi — a differenza del server restore sopra, questo
    # parte solo se esiste già almeno un webhook configurato (SEC-14):
    # niente motivo di tenere una porta in ascolto per una funzione mai
    # usata. Porta di default diversa da RESTORE_WEB_PORT apposta, così
    # i due server possono girare insieme senza scontrarsi.
    ALERTS_WEBHOOK_PORT: int = field(default=8421)
    # URL pubblico base (dominio/reverse proxy dell'utente, es.
    # "https://webhooks.miobot.tld") usato per costruire il link da dare
    # a servizi terzi — core.custom_webhook_logic.build_webhook_url.
    # Vuota finché l'utente non configura un dominio/reverse proxy
    # davanti a questa porta: il comando di creazione webhook lo dice
    # esplicitamente invece di mostrare un URL http://0.0.0.0 inutile.
    ALERTS_WEBHOOK_PUBLIC_BASE_URL: str = field(default="")

    # --- Wiki dei comandi (issue #147) --------------------------------
    # Indirizzo della wiki del sito (es. "https://yokai.example/wiki"):
    # se impostato, cerca-comando mostra il bottone "Apri nella wiki".
    WIKI_BASE_URL: str = field(default="")

    # SKU dell'abbonamento premium venduto dentro Discord (NF-22). 0 = vale qualsiasi SKU dell'applicazione.
    PREMIUM_SKU_ID: int = field(default=0)

    # Invito al server di supporto, mostrato da `/utility info` (vuoto = non si mostra).
    SUPPORT_SERVER_URL: str = field(default="")
    # Canale di testo riservato allo staff di iYokai dove arrivano le richieste di assistenza e le segnalazioni
    # di iYokai App (B.9, B.2): ognuna apre un thread. 0 = spento; l'app rimanda al server di supporto.
    SUPPORT_CHANNEL_ID: int = field(default=0)
    # Indirizzo https del flusso audio della radio, per l'Activity «radio iYokai» (B.8). Vuoto = solo il brano in onda.
    RADIO_STREAM_URL: str = field(default="")
    # Chiave pubblica (base64, 32 byte) con cui si controllano i rilasci di iYokai Desktop (AG, D163). La privata non sta mai qui.
    RILASCI_CHIAVE_PUBBLICA: str = field(default="")

    # --- Aggiornamento a caldo (#141, D21) ---------------------------
    # Spento se non c'è ENABLE_HOT_PATCH=1. `HOT_PATCH_REPO` è "proprietario/repository"; il token serve solo se il
    # repository è privato (permesso di sola lettura sul contenuto).
    ENABLE_HOT_PATCH: bool = field(default=False)
    # Segreto TOTP (base32) del secondo fattore di eval, shell, cog load e aggiornamento a caldo
    # (core/base/secondo_fattore.py). Vuoto = quei comandi si rifiutano: si fanno solo da console.
    OWNER_TOTP_SECRET: str = field(default="", repr=False)
    HOT_PATCH_REPO: str = field(default="UwUiSky/iYokai-DS-BOT")
    HOT_PATCH_GITHUB_TOKEN: str = field(default="", repr=False)

    # --- Premium (SPEC.md §3) ---------------------------------------
    # Override temporaneo di fase ALPHA: quando True, `core.premium.
    # guild_has_premium_access` restituisce sempre True per QUALUNQUE
    # server e modulo, a prescindere da whitelist/boost/abbonamento —
    # richiesto esplicitamente dall'utente ("tutte le feature premium
    # sbloccate per tutti" durante l'alpha). #41: default calcolato da
    # ENVIRONMENT in _load_config() (non qui: un default statico non
    # potrebbe dipendere da un'altra variabile, stesso motivo di
    # ENABLE_EVAL/SEC-13) — False in produzione (l'alpha va accesa
    # esplicitamente lì, non lasciata accesa per dimenticanza), True
    # altrove (comodo in sviluppo/test). Sempre sovrascrivibile con
    # PREMIUM_ALPHA_UNLOCK_ALL=true/false in .env; se resta true
    # all'avvio, main.py logga un WARNING (non solo un INFO).
    PREMIUM_ALPHA_UNLOCK_ALL: bool = field(default=True)

    # --- Sicurezza (SEC-13, decisione owner D7) ----------------------
    # /owner eval, /owner shell e /owner cog-load eseguono codice
    # arbitrario sulla macchina che ospita il bot — chi compromette
    # l'account Discord dell'owner compromette anche il server.
    # Spento di default in produzione (default calcolato da
    # ENVIRONMENT in _load_config, non qui: un default statico non
    # potrebbe dipendere da un'altra variabile), acceso di default
    # altrove (comodo in sviluppo/test). L'owner può comunque forzare
    # il valore con ENABLE_EVAL=true/false in .env.
    ENABLE_EVAL: bool = field(default=True)

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"

    @property
    def is_development(self) -> bool:
        return not self.is_production


MUSIC_WORKER_MIN = 5
MUSIC_WORKER_MAX = 20


def _leggi_token_music() -> list[str]:
    """
    Token delle istanze music: 1..5 obbligatori, 6..20 facoltativi, in
    fila. L'avvio si ferma se dopo un vuoto ce n'è un altro (sarebbe
    ignorato) o se un token dal 6 in poi ripete un'istanza o il bot
    principale (lo stesso bot in due posti). Tetto: MUSIC_WORKER_MAX.
    """
    token = [_require(f"MUSIC_TOKEN_{i}") for i in range(1, MUSIC_WORKER_MIN + 1)]
    gia_usati = set(token) | {os.getenv("YOKAI_BOT_TOKEN", "").strip()}
    vuoto = None
    for i in range(MUSIC_WORKER_MIN + 1, MUSIC_WORKER_MAX + 1):
        valore = os.getenv(f"MUSIC_TOKEN_{i}", "").strip()
        if not valore:
            vuoto = vuoto or i
            continue
        if vuoto is not None:
            _ferma(f"'MUSIC_TOKEN_{i}' è impostato ma 'MUSIC_TOKEN_{vuoto}' è vuoto: i token vanno in fila.")
        if valore in gia_usati:
            _ferma(f"'MUSIC_TOKEN_{i}' ripete un altro token (istanza music o bot principale).")
        gia_usati.add(valore)
        token.append(valore)
    return token


def _ferma(messaggio: str) -> None:
    """Interrompe l'avvio con un errore di configurazione (mai il valore del token)."""
    print(f"\n[CONFIG] ERRORE: {messaggio}\nControlla il tuo file .env.\n", file=sys.stderr)
    sys.exit(1)


def _load_config() -> Config:
    """
    Costruisce la configurazione leggendo e validando l'ambiente.
    Viene chiamata UNA volta sola, all'importazione del modulo
    (vedi `config = _load_config()` in fondo al file).
    """

    # I 5 token music sono tutti obbligatori: se ne manca anche solo
    # uno, meglio saperlo subito che scoprirlo quando la quinta
    # istanza music non parte in un momento a caso.
    music_tokens = _leggi_token_music()

    # Letto PRIMA del resto: ENABLE_EVAL (SEC-13/D7) e
    # PREMIUM_ALPHA_UNLOCK_ALL (#41) ne calcolano il default — entrambi
    # spenti di default in produzione, accesi in sviluppo.
    environment = _require_environment()
    in_sviluppo = environment == "development"

    return Config(
        YOKAI_BOT_TOKEN=_require("YOKAI_BOT_TOKEN"),
        YOKAI_CREATOR_TOKEN=_require("YOKAI_CREATOR_TOKEN"),
        MUSIC_TOKENS=music_tokens,
        NSFW_TOKEN=_optional("NSFW_TOKEN", ""),
        YOKAI_MOD_TOKEN=_optional("YOKAI_MOD_TOKEN", ""),
        YOKAI_APP_TOKEN=_optional("YOKAI_APP_TOKEN", ""),
        OWNER_ID=_require_int("OWNER_ID"),
        MAIN_GUILD_ID=_require_int("MAIN_GUILD_ID"),
        DATABASE_URL=_require("DATABASE_URL"),
        # LIM-50 (M 14.6): PostgreSQL locale, 100 connessioni di base condivise da tutti i processi.
        DB_POOL_MIN=_optional_int("DB_POOL_MIN", 2 if in_sviluppo else 5),
        DB_POOL_MAX=_optional_int("DB_POOL_MAX", 5 if in_sviluppo else 10),
        ENVIRONMENT=environment,
        LOG_LEVEL=_optional("LOG_LEVEL", "INFO"),
        LAVALINK_HOST=_optional("LAVALINK_HOST", "127.0.0.1"),
        LAVALINK_PORT=_optional_int("LAVALINK_PORT", 2333),
        LAVALINK_PASSWORD=_optional("LAVALINK_PASSWORD", ""),
        LAVALINK_NODES=_optional("LAVALINK_NODES", ""),
        MUSIC_SOURCES_ENABLED=_optional("MUSIC_SOURCES_ENABLED", ""),
        LAVALINK_LOCAL_ROOT=_optional("LAVALINK_LOCAL_ROOT", ""),
        LAVALINK_LOG_FILE=_optional("LAVALINK_LOG_FILE", ""),
        TWITCH_CLIENT_ID=_optional("TWITCH_CLIENT_ID", ""),
        TWITCH_CLIENT_SECRET=_optional("TWITCH_CLIENT_SECRET", ""),
        YOUTUBE_API_KEY=_optional("YOUTUBE_API_KEY", ""),
        CLIP_ARCHIVIO_CHANNEL_ID=_optional_int("CLIP_ARCHIVIO_CHANNEL_ID", 0),
        PIXABAY_API_KEY=_optional("PIXABAY_API_KEY", ""),
        COINGECKO_API_KEY=_optional("COINGECKO_API_KEY", ""),
        GOOGLE_SAFE_BROWSING_KEY=_optional("GOOGLE_SAFE_BROWSING_KEY", ""),
        CLOUDFLARE_API_TOKEN=_optional("CLOUDFLARE_API_TOKEN", ""),
        CLOUDFLARE_ACCOUNT_ID=_optional("CLOUDFLARE_ACCOUNT_ID", ""),
        VIRUSTOTAL_API_KEY=_optional("VIRUSTOTAL_API_KEY", ""),
        MAIN_RADIO_LOCAL_FOLDER=_optional("MAIN_RADIO_LOCAL_FOLDER", ""),
        MUSICA_CARTELLA_OWNER=_optional("MUSICA_CARTELLA_OWNER", ""),
        MEMORY_ALERT_THRESHOLD_MB=_optional_int("MEMORY_ALERT_THRESHOLD_MB", 512),
        WEB_BIND_HOST=_optional("WEB_BIND_HOST", "127.0.0.1"),
        OAUTH2_CLIENT_ID=_optional("OAUTH2_CLIENT_ID"),
        OAUTH2_CLIENT_SECRET=_optional("OAUTH2_CLIENT_SECRET"),
        OAUTH2_REDIRECT_URI=_optional("OAUTH2_REDIRECT_URI"),
        WEB_PANEL_SECRET_KEY=_optional("WEB_PANEL_SECRET_KEY"),
        WEB_PANEL_PUBLIC_URL=_optional("WEB_PANEL_PUBLIC_URL", ""),
        WEB_ALLEGATI_PUBLIC_URL=_optional("WEB_ALLEGATI_PUBLIC_URL", ""),
        NSFW_ETA_FORNITORE=_optional("NSFW_ETA_FORNITORE", "").strip().lower(),
        NSFW_ETA_VERIFICA_RICHIESTA=_optional_bool("NSFW_ETA_VERIFICA_RICHIESTA", False),
        DIDIT_API_KEY=_optional("DIDIT_API_KEY", ""),
        DIDIT_WORKFLOW_ID=_optional("DIDIT_WORKFLOW_ID", ""),
        DIDIT_WEBHOOK_SECRET=_optional("DIDIT_WEBHOOK_SECRET", ""),
        WEB_PANEL_PORT=_optional_int("WEB_PANEL_PORT", 8422),
        WEB_PANEL_TRUSTED_PROXY=_proxy_fidati_da_ambiente(),
        OAUTH_ENCRYPTION_KEY=_optional("OAUTH_ENCRYPTION_KEY", ""),
        VERIFY_IP_ENCRYPTION_KEY=_optional("VERIFY_IP_ENCRYPTION_KEY", ""),
        TICKET_TRASCRIZIONI_KEY=_optional("TICKET_TRASCRIZIONI_KEY", ""),
        LOG_TESTI_KEY=_optional("LOG_TESTI_KEY", ""),
        VOTO_SEGRETO=_optional("VOTO_SEGRETO", ""),
        VOTO_PORT=_optional_int("VOTO_PORT", 8425),
        PREMIUM_BOOST_GUILD_IDS=_optional("PREMIUM_BOOST_GUILD_IDS", ""),
        PATREON_CLIENT_ID=_optional("PATREON_CLIENT_ID", ""),
        PATREON_CLIENT_SECRET=_optional("PATREON_CLIENT_SECRET", ""),
        PATREON_WEBHOOK_SECRET=_optional("PATREON_WEBHOOK_SECRET", ""),
        ANDROID_VERSIONE_MINIMA=_optional_versione("ANDROID_VERSIONE_MINIMA"),
        PATREON_PORT=_optional_int("PATREON_PORT", 8423),
        GOOGLE_CLIENT_ID=_optional("GOOGLE_CLIENT_ID", ""),
        GOOGLE_CLIENT_SECRET=_optional("GOOGLE_CLIENT_SECRET", ""),
        RESTORE_WEB_PORT=_optional_int("RESTORE_WEB_PORT", 8420),
        SALUTE_PORT=_optional_int("SALUTE_PORT", 8424),
        ALERTS_WEBHOOK_PORT=_optional_int("ALERTS_WEBHOOK_PORT", 8421),
        ALERTS_WEBHOOK_PUBLIC_BASE_URL=_optional("ALERTS_WEBHOOK_PUBLIC_BASE_URL", ""),
        WIKI_BASE_URL=_optional("WIKI_BASE_URL", ""),
        PREMIUM_SKU_ID=_optional_int("PREMIUM_SKU_ID", 0),
        SUPPORT_SERVER_URL=_optional("SUPPORT_SERVER_URL", ""),
        SUPPORT_CHANNEL_ID=_optional_int("SUPPORT_CHANNEL_ID", 0),
        RADIO_STREAM_URL=_optional("RADIO_STREAM_URL", ""),
        RILASCI_CHIAVE_PUBBLICA=_optional("RILASCI_CHIAVE_PUBBLICA", ""),
        ENABLE_HOT_PATCH=_optional_bool("ENABLE_HOT_PATCH", False),
        OWNER_TOTP_SECRET=_optional("OWNER_TOTP_SECRET", ""),
        HOT_PATCH_REPO=_optional("HOT_PATCH_REPO", "UwUiSky/iYokai-DS-BOT"),
        HOT_PATCH_GITHUB_TOKEN=_optional("HOT_PATCH_GITHUB_TOKEN", ""),
        PREMIUM_ALPHA_UNLOCK_ALL=_optional_bool("PREMIUM_ALPHA_UNLOCK_ALL", in_sviluppo),
        ENABLE_EVAL=_optional_bool("ENABLE_EVAL", in_sviluppo),
    )


# Istanza unica, condivisa da tutto il progetto.
# Import "from core.config import config" e usala direttamente.
config = _load_config()
