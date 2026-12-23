"""
main.py
========
Punto di avvio di iYokai Main — include anche le 5 istanze Music
worker (SPEC.md §9.1), avviate come task concorrenti nello STESSO
processo (non 6 processi separati — vedi la nota nel corpo di
main() per il perché). Nello stesso processo girano anche il Creator,
iYokai Mod e, se ci sono i loro token, l'istanza NSFW (NF-23) e iYokai App
(NF-36).

Ordine di avvio, e perché è in questo ordine:
  1. Logging — così anche gli errori dei passi successivi si vedono
  2. Config — già validata all'import di core.config (vedi quel file:
     se manca qualcosa, il processo termina qui, PRIMA di provare
     a connettersi a Discord o al database)
  3. Database — deve essere pronto prima che arrivino eventi Discord
     che lo interrogano (es. on_guild_join chiama ensure_guild_exists)
  4. Cog — caricati dopo che bot e database esistono, perché molti
     cog li usano già nel loro setup()
  5. Connessione a Discord — per ultima, perché tutto il resto deve
     essere pronto PRIMA che arrivino eventi dal gateway
Funzioni coperte: SPEC §9.1, §11.1, REVIEW.md BUG-7 (avvio isolato dei
bot e spegnimento ordinato, vedi core/base/bot_supervisor.py).
"""

# DA FARE (issue #70, fase F1): correzioni aperte per questo file in
#   revisione/02-piano/MODIFICHE_ESISTENTE.md §14 (Core).

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path

import discord
from discord.ext import commands

from core.collaudo_avviso import messaggio_collaudo
from core.command_groups import GRUPPI_SOLO_OWNER, registra_owner
from core.command_translator import TraduttoreYokai
from core.command_sync import StatoSyncDatabase, sincronizza_all_avvio
from core.config import config
from core.i18n import lingua_iniziale_del_server
from core.repositories.music_session_repo import music_session_repo
from core.bot_supervisor import (
    VoceBot,
    esegui_bot_isolati,
    ignora_altri_segnali,
    installa_gestori_segnali,
    spegni_ordinatamente,
)
from core.image_search_fetcher import image_search_fetcher
from core.animal_fetcher import animal_fetcher
from core.database import db
from core.log_coda import avvia_log_in_coda, ferma_log_in_coda
from core.salute import avvia_misure as salute_avvia_misure
from core.salute import build_app as salute_build_app
from core.salute import start_server as salute_start_server
from core.pool_db import CORSIA_EVENTI, corsia_db
from core.avvio_sicuro import avvia_ripresa_avvio, avvio_incompleto, avvisa_avvio_incompleto
from core import copie_db
from core.avvisi_owner import collega_ai_giri
from core.cog_manager import load_all_cogs
from core.automod_eventi import chiede_intent_presenze
from core.premium import reload_premium_flags_from_database
from core.scheduler import scheduler
from core.memory_guard import memory_guard
from core.event_log_retention import event_log_retention
from core.cartelle import crea_cartelle
from core.clip_servizio import avvia_preparazione as avvia_archivio_clip
from core.retention_worker import retention_worker
from core.repositories.guild_presence_repo import guild_presence_repo
from core.feed_watcher import feed_watcher
from core.kick_watcher import kick_watcher
from core.twitch_watcher import twitch_watcher
from core.youtube_watcher import youtube_watcher
from core import economia_autolavoro, economia_registro
from core.monthly_winners_announcer import monthly_winners_announcer
from core.clan_leaderboard_announcer import clan_leaderboard_announcer
from core.giveaway_worker import giveaway_worker
from core.guild_clan_voice_worker import guild_clan_voice_worker
from core.guild_clan_treasury_decay_worker import guild_clan_treasury_decay_worker
from core.guild_clan_expiry_worker import guild_clan_expiry_worker
from core.weekly_personal_decay_worker import weekly_personal_decay_worker
from core.repositories.giveaway_repo import giveaway_repo
from cogs.leveling.leveling import LevelingCog
from core.music_fleet import MusicFleet, handle_inactive_player
from core.backup_orchestrator import finalize_backup_job
from core.repositories.backup_repo import backup_repo
from core.backup_creator_bot import BackupCreatorBot
from core import bot_roles
from core.mod_bot import ModBot
from core.nsfw_autopost_worker import nsfw_autopost_worker
from core import bot_identita
from core.nsfw_bot import NsfwBot
from core.nsfw_fonti import fonti_nsfw
from core.user_app_bot import UserAppBot
from core.backup_queue_worker import backup_queue_worker
from core.backup_snapshot_worker import backup_snapshot_worker
from core.repositories.restore_oauth_repo import restore_oauth_repo
from core.repositories.verify_repo import verify_repo
from core.restore_orchestrator import restore_orchestrator
from core.restore_web_server import build_app as restore_web_build_app
from core.restore_web_server import start_server as restore_web_start_server
from core.custom_webhook_server import build_app as custom_webhook_build_app
from core.custom_webhook_server import start_server as custom_webhook_start_server
from core.web_panel_logic import pannello_configurato, proxy_fidati
from core.web_panel_server import build_app as web_panel_build_app
from core.web_panel_server import start_server as web_panel_start_server
from core.repositories.web_panel_session_repo import web_panel_session_repo
from core.repositories.custom_webhook_repo import custom_webhook_repo
from core.music_worker_bot import MusicWorkerBot
from core.blacklist_exit import esci_da_server_in_blacklist
from core.command_access import registra_dopo_imposta_ruolo
from core.repositories.command_permission_token_repo import command_permission_token_repo
from core.command_permissions import sincronizza_dal_bot as sincronizza_permessi_comandi
from core.blacklist_tree import BlacklistAwareCommandTree
from core.repositories.blacklist_repo import blacklist_repo
from core.premium import handle_app_command_error
from core.error_handler_logic import should_alert_owner
from core.json_log_formatter import JSONFormatter
from core.welcome_logic import choose_welcome_target


def setup_logging() -> None:
    """
    Due destinazioni contemporanee per ogni riga di log, non una in
    sostituzione dell'altra:
    - stdout, formato testuale leggibile — quello che `journalctl`
      cattura se il bot gira sotto systemd, comodo per un controllo
      rapido dal terminale
    - `logs/iyokai.log`, formato JSON strutturato con rotazione
      (`core/log/json_log_formatter.py`) — interrogabile da strumenti
      (grep su un campo specifico, un futuro dashboard), con la
      dimensione tenuta sotto controllo dalla rotazione invece di
      crescere all'infinito
    """
    level = getattr(logging, config.LOG_LEVEL.upper(), logging.INFO)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(
        logging.Formatter(
            fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )

    log_dir = Path(__file__).parent / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    file_handler = RotatingFileHandler(
        log_dir / "iyokai.log",
        maxBytes=10 * 1024 * 1024,  # 10 MB per file
        backupCount=5,               # fino a 5 file precedenti conservati
        encoding="utf-8",
    )
    file_handler.setFormatter(JSONFormatter())

    # Console e file stanno dietro una coda: la scrittura su disco avviene in un thread a parte e non
    # ferma il ciclo asyncio quando il disco è lento (core/log/log_coda.py).
    avvia_log_in_coda([console_handler, file_handler], level)


logger = logging.getLogger("iyokai.main")


def _elenco_intent_attivi(client: discord.Client) -> str:
    """
    #36 (parte R0): elenco leggibile degli intent VERAMENTE attivi per
    un client (non l'elenco fisso definito nel codice — se in futuro
    un intent viene passato ma poi disattivato in un ramo condizionale,
    questo mostra comunque lo stato reale). discord.Intents è
    iterabile: produce coppie (nome, bool) per ogni flag.
    """
    return ", ".join(sorted(nome for nome, attivo in client.intents if attivo))


# Il nome della classe usa la "i" minuscola di proposito (branding
# "iYokai", stesso stile di "iPhone"): è una deviazione intenzionale
# dalla convenzione PEP8 (le classi normalmente iniziano maiuscole),
# non un refuso — non "correggerla" in futuro.
class iYokaiBot(commands.AutoShardedBot):
    """
    AutoShardedBot invece di Bot: anche se oggi (pochi server) non
    servono più shard di uno, usare fin da subito la classe
    "sharded" significa che il giorno in cui Discord assegnerà più
    shard (superata la soglia interna, circa 2500 server) il codice
    non cambia — discord.py gestisce lo sharding in modo trasparente.
    Iniziare con la classe "normale" e migrare dopo è molto più
    lavoro che partire già con quella giusta.
    """

    def __init__(self) -> None:
        # Intents: si richiede SOLO quello che serve davvero.
        # members e message_content sono "privileged" e vanno
        # abilitati anche nel Developer Portal, non solo qui.
        intents = discord.Intents.default()
        intents.members = True          # necessario per verify, log join/leave
        # Necessario per: filtri AutoMod avanzati, trascrizioni dei
        # ticket e dello spam-trap, mirror del backup, filtro allegati
        # di /clear, log dei messaggi cancellati/modificati, snipe.
        # Senza, Discord consegna i messaggi con il testo vuoto e
        # queste funzioni sembrano attive ma non fanno nulla.
        # Va acceso anche nel Developer Portal ("Message Content
        # Intent"), altrimenti il bot non riesce a collegarsi.
        intents.message_content = True
        # Presenze (privilegiato): solo con AUTOMOD_STATO_ATTIVO=1, per le regole AutoMod sullo stato
        # personalizzato (AMD-018, D63). Spento di base: il bot non lo chiede. Va acceso anche nel portale.
        intents.presences = chiede_intent_presenze()

        super().__init__(
            command_prefix=commands.when_mentioned,  # niente prefisso testuale
            intents=intents,
            # CommandTree personalizzata (SPEC.md §17.4/17.5): blocca
            # globalmente le interazioni di utenti/server in
            # blacklist prima che qualunque comando venga eseguito —
            # vedi core/moderazione/blacklist_tree.py per il perché va passata
            # qui e non assegnata dopo (CommandTree.__init__ solleva
            # se il client ha già un tree associato).
            tree_cls=BlacklistAwareCommandTree,
            # SEC-7: testo esterno non fidato (titoli RSS/webhook,
            # nome di un server, un template personalizzato) può
            # contenere "@everyone" o il testo di un ping di ruolo —
            # senza questo, il bot lo eseguirebbe davvero. I ping ai
            # singoli utenti restano permessi (conferme, DM); se in
            # futuro servirà un ping di ruolo voluto (es. ruolo
            # supporto ticket), va passato allowed_mentions esplicito
            # in quella singola send, non qui.
            allowed_mentions=discord.AllowedMentions(
                everyone=False, roles=False, users=True, replied_user=False
            ),
        )

        # Error handler globale per i comandi slash: gestisce in
        # particolare gli errori sollevati da @requires_module
        # (core/abbonamenti/premium.py), rispondendo con un messaggio coerente
        # invece di lasciare che l'eccezione sparisca in silenzio.
        # Registrato qui nel costruttore, non in setup_hook, perché
        # non dipende dal caricamento dei cog.
        self.tree.error(handle_app_command_error)

        # Cooldown per gli alert DM di on_error, UNO per ogni
        # event_method distinto (es. "on_message", "on_member_join")
        # — così un errore ripetuto in un evento non silenzia gli
        # alert per un errore diverso in un altro. Dizionario semplice,
        # non BoundedCache: il numero di event_method possibili è
        # fisso e piccolo (poche decine al massimo), non cresce con
        # server/utenti.
        self._last_error_alert_at: dict[str, datetime] = {}

        # Riferimento al client Creator (SPEC.md §11.1) — impostato
        # da main() dopo la costruzione, resta None se il Backup
        # System non è in uso. on_guild_join lo consulta per capire
        # se un server appena raggiunto è il backup atteso di un job
        # in corso.
        self.backup_creator_client: discord.Client | None = None

    async def setup_hook(self) -> None:
        """
        Chiamato automaticamente da discord.py una volta sola,
        dopo il login ma PRIMA che il bot inizi a ricevere eventi.
        È il posto corretto per caricare i cog e sincronizzare gli
        slash command.
        """
        cog_falliti = await load_all_cogs(self)

        # NF-06: nomi e descrizioni dei comandi in inglese per chi ha Discord in inglese.
        await self.tree.set_translator(TraduttoreYokai())

        # Ricarica lo stato premium per-modulo dal DB (SPEC.md §3.3):
        # va fatto SOLO dopo load_all_cogs(), perché ogni modulo deve
        # essere già registrato nel registry — vedi il docstring di
        # reload_premium_flags_from_database().
        await reload_premium_flags_from_database()

        # Avvia il loop dello scheduler (tempban, unmute automatico,
        # ecc.) SOLO dopo che i cog hanno avuto modo di registrare i
        # propri handler nel loro setup(). Se lo start() avvenisse
        # prima, il primo giro del loop (che parte comunque solo
        # dopo wait_until_ready) troverebbe comunque gli handler già
        # registrati — l'ordine qui è per chiarezza, non per un bug
        # reale da evitare.
        scheduler.start(self)

        # #148: quando l'admin sceglie un ruolo del bot, i permessi dei gruppi di comandi
        # si scrivono su Discord (solo se il server ha autorizzato il bot via OAuth2).
        async def _permessi_comandi(guild, tipo, vecchio, nuovo):
            await sincronizza_permessi_comandi(self, guild, tipo, vecchio, nuovo)

        registra_dopo_imposta_ruolo(_permessi_comandi)

        # Memory Guard: monitoraggio RAM, GC forzato, alert DM,
        # pulizia VoiceClient inattivi. Stesso pattern dello
        # scheduler — un servizio bot-wide, non legato a un cog.
        memory_guard.start(self)

        # Retention del log eventi unificato (BACKLOG.md §3): pulizia
        # una volta al giorno, soglia diversa per server in base allo
        # stato Free/Premium. Stesso pattern di Memory Guard.
        event_log_retention.start(self)

        # Privacy (NF-04, D6): ogni giorno cancella i dati dei server in cui il
        # bot non c'è più da 90 giorni e le righe scadute delle tabelle che
        # crescono. Parte dopo attendi_bot_pronto, come gli altri.
        retention_worker.start(self)

        # Canale archivio delle clip: se il .env non lo dà, lo trova o lo crea il bot (AU, D161).
        avvia_archivio_clip(self)

        # Feed watcher (SPEC.md §10.3/10.7/10.8): polling ogni 5
        # minuti dei feed RSS/Atom sottoscritti (YouTube, Reddit,
        # RSS qualsiasi) — stesso pattern di Memory Guard/Retention.
        feed_watcher.start(self)

        # Twitch live/offline (SPEC.md §10.1/10.2): resta inattivo
        # finché TWITCH_CLIENT_ID/SECRET non sono configurati.
        twitch_watcher.start(self)

        # Kick (SPEC.md §10.13, NF-32): inattivo senza KICK_CLIENT_ID/KICK_CLIENT_SECRET.
        kick_watcher.start(self)

        # YouTube live (SPEC.md §10.4): resta inattivo finché
        # YOUTUBE_API_KEY non è configurata (quota a consumo).
        youtube_watcher.start(self)

        # Annuncio automatico dei vincitori a fine mese (SPEC.md
        # §15.11): tick orario, idempotente tramite database.
        monthly_winners_announcer.start(self)
        economia_autolavoro.start(self)  # ECO-050
        economia_registro.start(self)  # ECO-006: un riepilogo al minuto, solo per i server che lo accendono

        # Giveaway (SPEC.md §15.5): ri-registra le view persistenti
        # per ogni giveaway ancora attivo - altrimenti i pulsanti
        # "Partecipa" dei messaggi già inviati smetterebbero di
        # rispondere dopo un riavvio del bot.
        for giveaway in await giveaway_repo.get_active_giveaways():
            if giveaway.message_id is not None:
                self.add_view(
                    LevelingCog.GiveawayEnterView(giveaway.id), message_id=giveaway.message_id
                )
        giveaway_worker.start(self)
        guild_clan_voice_worker.start(self)
        guild_clan_treasury_decay_worker.start(self)
        guild_clan_expiry_worker.start(self)
        weekly_personal_decay_worker.start(self)

        # Bacheca clan (SPEC.md §15.10): annuncio automatico della top
        # 3 gilde a fine mese, tick orario, idempotente tramite
        # database — stesso pattern di monthly_winners_announcer sopra.
        clan_leaderboard_announcer.start(self)

        # Avvisi all'owner quando un giro cade o torna (core/base/avvisi_owner.py).
        collega_ai_giri(self)
        # Ritardo del ciclo asyncio e metriche di salute nei log ogni 5 minuti.
        salute_avvia_misure(self, lambda: db._pool)
        # Copia cifrata del database ogni notte, qui e nel canale dell'owner (D234).
        copie_db.avvia(self)

        # Se un cog non si è caricato, o la sync non si può verificare, NON si sincronizza
        # (toglierebbe comandi a tutti i server): DM all'owner e si riprova da soli.
        esiti = await self._sincronizza_comandi(cog_falliti)
        if avvio_incompleto(cog_falliti, esiti):
            await avvisa_avvio_incompleto(self, cog_falliti, esiti)
            avvia_ripresa_avvio(self, cog_falliti, self._sincronizza_comandi)

    async def _sincronizza_comandi(self, cog_falliti: list[str]) -> dict[str, str]:
        """
        Sincronizza gli slash command con Discord. In sviluppo, sincronizzare su una
        singola guild è istantaneo; la sync globale può richiedere fino a un'ora per
        propagarsi. `/owner` non è mai globale (mappa F7 §5): va solo nel server
        dell'owner. Si toglie dall'albero globale PRIMA di copy_global_to, così in
        sviluppo non compare due volte. Si può richiamare più volte (riprova
        dell'avvio): ogni passo è idempotente.
        """
        for nome_owner in GRUPPI_SOLO_OWNER:
            self.tree.remove_command(nome_owner)
        owner_nel_server = bool(config.MAIN_GUILD_ID) and registra_owner(
            self.tree, config.MAIN_GUILD_ID
        )
        # I comandi dei server (tag pubblicati) entrano nell'albero PRIMA di
        # ogni sync: la sync è una sovrascrittura in blocco.
        try:
            from cogs.utility.slash_server import monta_per_avvio

            await monta_per_avvio(self)
        except Exception:
            logger.warning("Comandi dei server non montati prima della sync.", exc_info=True)
        # Si sincronizza solo se l'albero è cambiato (impronta salvata nel
        # database): la sync è una sovrascrittura in blocco e ha un tetto
        # giornaliero (mappa F7 §6). Un errore non ferma l'avvio: si riprova.
        return await sincronizza_all_avvio(
            self.tree,
            guild_sviluppo_id=config.MAIN_GUILD_ID if config.is_development else None,
            guild_owner_id=config.MAIN_GUILD_ID if owner_nel_server else None,
            stato=StatoSyncDatabase(db.pool),
            cog_falliti=cog_falliti,
        )

    async def on_ready(self) -> None:
        logger.info(
            "iYokai Main online come %s (ID: %s) — %d server, %d shard",
            self.user,
            self.user.id if self.user else "?",
            len(self.guilds),
            self.shard_count or 1,
        )
        # ID dei comandi per le menzioni cliccabili nei testi (core/comandi/percorsi_comandi.py): al primo collegamento.
        if not getattr(self, "_id_comandi_letti", False):
            self._id_comandi_letti = True
            from core.percorsi_comandi import carica_id_comandi

            await carica_id_comandi(self, config.MAIN_GUILD_ID if config.is_development else None)

    async def _run_event(self, coro, event_name: str, *args, **kwargs) -> None:
        """Ogni evento del bot usa la corsia «eventi» del pool: non può prendersi tutte le connessioni."""
        corsia_db.set(CORSIA_EVENTI)
        await super()._run_event(coro, event_name, *args, **kwargs)

    async def on_error(self, event_method: str, /, *args, **kwargs) -> None:
        """
        Handler globale per le eccezioni non catturate nei LISTENER
        di eventi (on_message, on_member_join, ecc. — diverso
        dall'error handler dei comandi slash, già gestito da
        handle_app_command_error). discord.py 2.x logga già di
        default tramite il proprio logger interno (non solo su
        stderr come nelle versioni precedenti) — il processo NON
        crasha già oggi. Quello che mancava: passare dal logger di
        QUESTO progetto (stesso formato/gestione delle altre righe di
        log) e avvisare l'owner in DM, con un cooldown per non
        spammarlo se lo stesso evento fallisce ripetutamente in poco
        tempo (es. durante un raid, on_message potrebbe fallire
        decine di volte al minuto).

        logger.exception() va chiamato da QUI (non passando l'errore
        come parametro) perché discord.py chiama on_error dall'interno
        del blocco except che ha catturato l'eccezione originale:
        sys.exc_info() resta valido attraverso la chiamata, esattamente
        come fa l'implementazione di default della libreria stessa.
        """
        logger.exception("Errore non gestito nell'evento '%s'", event_method)

        now = datetime.now(timezone.utc)
        last_alert = self._last_error_alert_at.get(event_method)
        if not should_alert_owner(last_alert, now):
            return

        self._last_error_alert_at[event_method] = now
        try:
            owner = await self.fetch_user(config.OWNER_ID)
            await owner.send(
                f"⚠️ Unhandled error in event `{event_method}`. "
                f"Check the server logs for the full traceback."
            )
        except discord.HTTPException:
            logger.warning("Impossibile avvisare l'owner in DM dell'errore non gestito.")

    async def on_guild_join(self, guild: discord.Guild) -> None:
        """
        Assicura che ogni nuovo server abbia una riga di
        configurazione, PRIMA che qualsiasi comando venga usato lì,
        e prova a mandare un messaggio di benvenuto con la catena di
        fallback decisa in core/utilita/welcome_logic.py: canale di sistema
        → primo canale scrivibile → DM al proprietario.

        Un server in blacklist (SPEC.md §17.5) viene lasciato SUBITO,
        prima di ensure_guild_exists e del messaggio di benvenuto —
        non ha senso configurare o dare il benvenuto a un server che
        il bot deve comunque abbandonare.

        Un server di backup collegato o con una copia in corso (SPEC.md
        §11.1) passa dagli stessi controlli (blacklist, configurazione,
        presenza) ma non riceve il messaggio di benvenuto.
        """
        if await blacklist_repo.is_guild_blacklisted(guild.id):
            logger.info(
                "Server %s (ID: %s) è in blacklist — esco immediatamente.",
                guild.name,
                guild.id,
            )
            await esci_da_server_in_blacklist(self, guild.id, guild)
            return

        await db.ensure_guild_exists(guild.id, language=lingua_iniziale_del_server(guild))  # CFG-029
        await guild_presence_repo.segna_entrato(guild.id)  # NF-04: un rientro azzera i 90 giorni
        if self.backup_creator_client is not None and await finalize_backup_job(
            guild, self.backup_creator_client, backup_repo
        ):
            # Un server di backup passa da blacklist, configurazione e presenza come tutti,
            # ma non riceve il messaggio di benvenuto.
            logger.info("Server %s (ID: %s) è un backup collegato: niente benvenuto.", guild.name, guild.id)
            return
        logger.info("Nuovo server: %s (ID: %s)", guild.name, guild.id)
        await self._send_welcome_message(guild)

    async def on_guild_remove(self, guild: discord.Guild) -> None:
        """
        NF-04 (#19, D6): il bot non è più nel server. I dati non si cancellano
        subito: parte il conto dei 90 giorni (core/backup/retention_worker.py). Se il
        bot rientra prima, non si perde niente.
        """
        try:
            await guild_presence_repo.segna_uscito(guild.id)
        except Exception:
            logger.exception("Uscita dal server %s non registrata.", guild.id)
            return
        # #148: il token OAuth2 dell'admin non serve più (il bot non scrive permessi in un server
        # che non ha): via subito, non dopo i 90 giorni.
        try:
            await command_permission_token_repo.cancella(guild.id)
        except Exception:
            logger.exception("Token dei permessi del server %s non cancellato.", guild.id)
        logger.info("Uscito dal server %s: i dati restano 90 giorni.", guild.id)

    async def _send_welcome_message(self, guild: discord.Guild) -> None:
        embed = discord.Embed(
            title="👋 Thanks for adding iYokai!",
            description=(
                "Run `/admin-bot setup attiva` to choose which modules you want active on "
                "this server. Everything starts disabled until you turn it on. "
                "To give the AI texts a theme, use `/admin-ai lore`."
            ),
            color=discord.Color.blurple(),
        )
        await self._send_embed_with_fallback(guild, embed, contesto="messaggio di benvenuto")

    async def _send_embed_with_fallback(
        self, guild: discord.Guild, embed: discord.Embed, contesto: str = "messaggio"
    ) -> bool:
        """
        Catena di fallback GENERICA (estratta da _send_welcome_message
        quando è servita una seconda volta, per /owner system announce —
        SPEC.md §17.7): system_channel → primo canale scrivibile → DM
        al proprietario. `contesto` è solo per i log, non cambia il
        comportamento — permette di distinguere nei log "benvenuto
        fallito" da "annuncio fallito" senza duplicare la logica.

        Restituisce True se l'invio è riuscito con QUALCHE metodo,
        False se tutti e tre hanno fallito — /owner system announce lo usa
        per contare quanti server ha effettivamente raggiunto.
        """
        can_send_system = (
            guild.system_channel is not None
            and guild.system_channel.permissions_for(guild.me).send_messages
        )

        # Cerchiamo comunque il primo canale scrivibile anche se il
        # system_channel va bene, così choose_welcome_target riceve
        # entrambe le informazioni indipendentemente da quale delle
        # due verrà usata — la decisione resta nella funzione pura,
        # non sparsa qui con degli if impliciti.
        #
        # ESCLUDIAMO ESPLICITAMENTE guild.system_channel da questa
        # ricerca: se non lo facessimo, e l'invio sul system_channel
        # fallisse più sotto, il fallback "primo canale scrivibile"
        # potrebbe ritrovare ESATTAMENTE LO STESSO CANALE (il
        # system_channel è quasi sempre incluso in guild.text_channels)
        # e ritentarlo inutilmente invece di passare a uno
        # genuinamente diverso — bug reale, trovato scrivendo il test
        # di questo stesso file (non ipotizzato a tavolino).
        first_writable = next(
            (
                channel
                for channel in guild.text_channels
                if channel != guild.system_channel
                and channel.permissions_for(guild.me).send_messages
            ),
            None,
        )

        target = choose_welcome_target(
            can_send_in_system_channel=can_send_system,
            has_any_writable_channel=first_writable is not None,
        )

        if target == "system_channel":
            try:
                await guild.system_channel.send(embed=embed)
                return True
            except discord.HTTPException:
                logger.warning(
                    "Invio del %s fallito sul system_channel del "
                    "server %s nonostante i permessi risultassero ok — "
                    "provo il canale scrivibile.",
                    contesto,
                    guild.id,
                )
                # Non torniamo subito: proviamo comunque il prossimo
                # anello della catena invece di arrenderci qui.
                target = "first_writable_channel" if first_writable else "dm_owner"

        if target == "first_writable_channel" and first_writable is not None:
            try:
                await first_writable.send(embed=embed)
                return True
            except discord.HTTPException:
                logger.warning(
                    "Invio del %s fallito anche sul primo canale "
                    "scrivibile del server %s — provo il DM al proprietario.",
                    contesto,
                    guild.id,
                )

        # Ultima risorsa: DM al proprietario. guild.owner può essere
        # None se non ancora in cache — in quel caso lo recuperiamo
        # esplicitamente prima di arrenderci.
        owner = guild.owner
        if owner is None:
            try:
                owner = await guild.fetch_member(guild.owner_id)
            except discord.HTTPException:
                owner = None

        if owner is not None:
            try:
                await owner.send(embed=embed)
                return True
            except discord.HTTPException:
                pass

        logger.warning(
            "Impossibile inviare il %s nel server %s "
            "con nessuno dei tre metodi (system_channel, canale "
            "scrivibile, DM proprietario).",
            contesto,
            guild.id,
        )
        return False


def _servizi_periodici() -> list:
    """I servizi di core/ con un tasks.loop: vanno fermati prima di chiudere il database."""
    return [
        scheduler,
        memory_guard,
        event_log_retention,
        retention_worker,
        feed_watcher,
        twitch_watcher,
        kick_watcher,
        youtube_watcher,
        monthly_winners_announcer,
        economia_registro,
        economia_autolavoro,
        giveaway_worker,
        guild_clan_voice_worker,
        guild_clan_treasury_decay_worker,
        guild_clan_expiry_worker,
        weekly_personal_decay_worker,
        clan_leaderboard_announcer,
        backup_queue_worker,
        backup_snapshot_worker,
        nsfw_autopost_worker,
    ]


def avvisa_opzioni_rischiose() -> None:
    """WARNING all'avvio per le opzioni che in produzione vanno tenute spente."""
    # #41: sblocca TUTTE le feature premium per TUTTI i server.
    if config.PREMIUM_ALPHA_UNLOCK_ALL:
        logger.warning(
            "PREMIUM_ALPHA_UNLOCK_ALL è attivo: tutte le feature premium sono "
            "sbloccate per TUTTI i server, a prescindere da whitelist/boost/"
            "abbonamento. Normale solo durante la fase alpha — imposta "
            "PREMIUM_ALPHA_UNLOCK_ALL=false in .env quando finisce."
        )
    # SEC-13: /owner system eval, /owner system shell e /owner cog load eseguono codice
    # arbitrario sulla macchina che ospita il bot.
    if config.ENABLE_EVAL:
        logger.warning(
            "ENABLE_EVAL è attivo: /owner system eval, /owner system shell e /owner cog load "
            "possono eseguire codice arbitrario su questa macchina. Normale solo "
            "in sviluppo — imposta ENABLE_EVAL=false in .env (o "
            "ENVIRONMENT=production) sul server vero."
        )


async def _callback_permessi_comandi(code: str, raw_state: str):
    """#148: ritorno dell'OAuth2 dei permessi dei comandi (stessa callback del restore)."""
    import aiohttp

    from core.command_permissions import ClientPermessi, gestisci_callback
    from core.repositories.command_permission_token_repo import command_permission_token_repo

    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as sessione:
        client = ClientPermessi(
            sessione, config.OAUTH2_CLIENT_ID, config.OAUTH2_CLIENT_SECRET, config.OAUTH2_REDIRECT_URI
        )
        return await gestisci_callback(
            code, raw_state, config.OAUTH_ENCRYPTION_KEY, client=client, repo=command_permission_token_repo
        )


async def main() -> None:
    crea_cartelle(Path(__file__).parent)  # logs/, data/ e le altre cartelle di lavoro (AU, D161)
    setup_logging()
    logger.info("Avvio iYokai Main in modalità: %s", config.ENVIRONMENT)

    avvisa_opzioni_rischiose()
    avviso_collaudo = messaggio_collaudo()
    if avviso_collaudo:
        logger.info(avviso_collaudo)

    # Il database va connesso PRIMA del bot, perché setup_hook()
    # (chiamato durante bot.start()) già presuppone che db.pool
    # esista.
    await db.connect()
    await db.run_migrations()
    logger.info("Database connesso e migrazioni applicate.")

    # BUG-9: i worker musicali ripartono da zero ad ogni avvio — le
    # assegnazioni rimaste dal processo precedente li terrebbero
    # "occupati" per sempre.
    await music_session_repo.clear_all()

    bot = iYokaiBot()

    # Le 5 istanze Music worker (SPEC.md §9.1) girano nello STESSO
    # processo del bot principale, come task asyncio concorrenti —
    # non 6 processi separati. Decisione presa per due motivi: (1)
    # il bot principale deve poter instradare /music play verso il worker
    # giusto con una semplice chiamata Python (self.bot.music_fleet),
    # non con una comunicazione tra processi che aggiungerebbe
    # latenza; (2) 6 processi separati moltiplicherebbero 6 volte
    # l'overhead di interprete Python su una VM già misurata con
    # cura (scripts/load_simulation.py). Restano applicazioni Discord
    # DISTINTE (5 token separati, 5 bot visti come entità diverse
    # dagli utenti) — solo il processo che le ospita è condiviso.
    worker_bots = [MusicWorkerBot(worker_index=i) for i in range(1, len(config.MUSIC_TOKENS) + 1)]
    fleet = MusicFleet(worker_bots)
    bot.music_fleet = fleet

    # Auto-leave su canale vuoto (SPEC.md §9.9): lo stesso gestore su
    # TUTTI e 6 i bot (main + 5 worker) — un player inattivo può
    # appartenere a qualunque dei 6 client, ognuno con la propria
    # connessione voce indipendente. I worker non caricano cog (core/
    # music_worker_bot.py), quindi il listener va agganciato qui
    # direttamente, non tramite un Cog.listener().
    async def _on_wavelink_inactive_player(player) -> None:
        await handle_inactive_player(player, fleet)

    for client in (bot, *worker_bots):
        client.add_listener(_on_wavelink_inactive_player, "on_wavelink_inactive_player")

    # iYokai Creator (SPEC.md §11.1): applicazione Discord separata,
    # resta SEMPRE sotto il limite di 10 server (crea senza mai
    # restare — core/backup/backup_orchestrator.py la fa uscire subito dopo
    # ogni backup completato). bot.backup_creator_client resta None
    # finché setup_hook() non è passato per bot (impostato qui
    # PRIMA di start(), non dopo — on_guild_join potrebbe scattare
    # subito dopo la connessione).
    creator = BackupCreatorBot()
    bot.backup_creator_client = creator

    # iYokai Mod (D15): facoltativo. Registrato prima dell'avvio; finché
    # non è collegato, core/base/bot_roles.py fa lavorare il principale.
    mod = ModBot() if config.YOKAI_MOD_TOKEN else None
    bot_roles.registra_mod(mod)

    # iYokai NSFW (NF-23): facoltativo. Senza NSFW_TOKEN non esiste e nulla cambia.
    nsfw = NsfwBot() if config.NSFW_TOKEN else None
    # iYokai App (NF-36): facoltativa. Senza YOKAI_APP_TOKEN non esiste e nulla cambia.
    app = UserAppBot(bot_principale=bot) if config.YOKAI_APP_TOKEN else None
    # MUS-090: i bot secondari di cui il server sceglie nome e logo (i bot musicali non si registrano mai).
    for chiave_identita, client_identita in (("mod", mod), ("creator", creator), ("nsfw", nsfw), ("app", app)):
        bot_identita.registra(chiave_identita, client_identita)

    # #36 (parte R0): un intent privileged (members, message_content)
    # va abilitato anche nel Developer Portal di Discord, non solo nel
    # codice — un log ben visibile all'avvio aiuta a notare subito un
    # disallineamento tra i due, invece di scoprirlo da un errore di
    # connessione criptico più tardi.
    logger.info("Intent attivi — iYokai Main: %s", _elenco_intent_attivi(bot))
    logger.info("Intent attivi — iYokai Creator: %s", _elenco_intent_attivi(creator))
    for worker in worker_bots:
        logger.info(
            "Intent attivi — Music worker %s: %s",
            worker.worker_index,
            _elenco_intent_attivi(worker),
        )

    # Permessi richiesti a iYokai Main quando entra in un backup
    # appena creato — Administrator, dato che un server di backup
    # esiste apposta per essere gestito completamente dal bot (non è
    # un server comunità normale con i suoi equilibri di permessi).
    backup_main_permissions = discord.Permissions(administrator=True)
    backup_queue_worker.start(creator, bot, backup_main_permissions)

    # Snapshot settimanale utenti (SPEC.md §11.10).
    backup_snapshot_worker.start(bot)

    # Server web che riceve la callback OAuth2 del restore utenti
    # (SPEC.md §11.11) — attivo solo se l'utente ha configurato le
    # credenziali OAuth2; altrimenti resta disattivato senza bloccare
    # l'avvio (il modulo restore resta semplicemente inutilizzabile
    # finché non viene configurato).
    restore_web_runner = None
    if (
        config.OAUTH2_CLIENT_ID
        and config.OAUTH2_CLIENT_SECRET
        and config.OAUTH2_REDIRECT_URI
        and config.OAUTH_ENCRYPTION_KEY
    ):
        restore_app = restore_web_build_app(
            orchestrator=restore_orchestrator,
            oauth_repo=restore_oauth_repo,
            verify_repo_=verify_repo,
            client_id=config.OAUTH2_CLIENT_ID,
            client_secret=config.OAUTH2_CLIENT_SECRET,
            redirect_uri=config.OAUTH2_REDIRECT_URI,
            bot_token=config.YOKAI_BOT_TOKEN,
            oauth_encryption_key=config.OAUTH_ENCRYPTION_KEY,
            get_guild=bot.get_guild,
            permessi_callback=_callback_permessi_comandi,
        )
        restore_web_runner = await restore_web_start_server(
            restore_app, config.WEB_BIND_HOST, config.RESTORE_WEB_PORT
        )
    else:
        # SEC-14: WARNING (non INFO) — senza questa chiave un utente
        # può comunque avviare il flusso di autorizzazione (il comando
        # /restore lo mostra) e arrivare a un errore solo alla fine,
        # quindi vale la pena che l'owner lo noti subito nei log.
        logger.warning(
            "OAUTH2_CLIENT_ID/SECRET/REDIRECT_URI/OAUTH_ENCRYPTION_KEY non "
            "tutti configurati: server callback restore utenti disattivato."
        )

    # Server web che riceve i webhook custom in ricezione (SPEC.md
    # §10.8) — a differenza del server restore sopra non richiede
    # credenziali esterne, ma parte solo se esiste già almeno un
    # webhook configurato (SEC-14): nessun motivo di tenere una porta
    # in ascolto per una funzione che nessun server usa. Se il primo
    # webhook viene creato dopo l'avvio, il server parte al riavvio
    # successivo — /admin-alert piattaforme webhook lo segnala nella risposta.
    custom_webhook_runner = None
    if await custom_webhook_repo.has_any_webhook():
        custom_webhook_app = custom_webhook_build_app(
            webhook_repo=custom_webhook_repo,
            get_channel=bot.get_channel,
        )
        custom_webhook_runner = await custom_webhook_start_server(
            custom_webhook_app, config.WEB_BIND_HOST, config.ALERTS_WEBHOOK_PORT
        )
        if not config.ALERTS_WEBHOOK_PUBLIC_BASE_URL:
            logger.info(
                "ALERTS_WEBHOOK_PUBLIC_BASE_URL non configurata: /admin-alert piattaforme webhook "
                "mostrerà solo il token, non un URL completo, finché non viene impostata."
            )
    else:
        logger.info(
            "Nessun webhook custom configurato: server webhook disattivato "
            "(si avvia da solo al prossimo riavvio, dopo il primo /admin-alert piattaforme webhook)."
        )
    bot.custom_webhook_server_running = custom_webhook_runner is not None

    # Pannello web (SPEC §24, #91): spento finché mancano le variabili del .env.
    web_panel_runner = None
    if pannello_configurato(
        config.OAUTH2_CLIENT_ID, config.OAUTH2_CLIENT_SECRET, config.WEB_PANEL_SECRET_KEY, config.WEB_PANEL_PUBLIC_URL
    ):
        web_panel_app = web_panel_build_app(
            bot=bot,
            sessioni=web_panel_session_repo,
            oauth=restore_orchestrator,
            client_id=config.OAUTH2_CLIENT_ID,
            client_secret=config.OAUTH2_CLIENT_SECRET,
            url_pubblico=config.WEB_PANEL_PUBLIC_URL,
            chiave=config.WEB_PANEL_SECRET_KEY,
            proxy_fidati=proxy_fidati(config.WEB_PANEL_TRUSTED_PROXY),
            radio_flusso=config.RADIO_STREAM_URL,
            allegati_url=config.WEB_ALLEGATI_PUBLIC_URL,
            restore_redirect_uri=config.OAUTH2_REDIRECT_URI,
            chiave_ripristino=config.OAUTH_ENCRYPTION_KEY,
            giro_ruoli_collegati=True,
        )
        web_panel_runner = await web_panel_start_server(web_panel_app, config.WEB_BIND_HOST, config.WEB_PANEL_PORT)
    else:
        logger.info(
            "Pannello web spento: servono OAUTH2_CLIENT_ID, OAUTH2_CLIENT_SECRET, "
            "WEB_PANEL_SECRET_KEY (32+ caratteri) e WEB_PANEL_PUBLIC_URL."
        )

    # Controllo di salute (/salute) e misura del ritardo del ciclo. Locale: serve a systemd e ai monitor.
    salute_runner = None
    if config.SALUTE_PORT:
        salute_runner = await salute_start_server(
            salute_build_app(bot, lambda: db._pool), config.WEB_BIND_HOST, config.SALUTE_PORT
        )

    async def _avvisa_owner(messaggio: str) -> None:
        owner = await bot.fetch_user(config.OWNER_ID)
        await owner.send(messaggio)

    # BUG-7: ogni bot parte in un task isolato. Un token musicale
    # sbagliato (o il Creator che cade) viene registrato e segnalato
    # all'owner senza fermare gli altri; se cade il principale il
    # processo esce con un errore.
    voci = [
        VoceBot("iYokai Main", lambda: bot.start(config.YOKAI_BOT_TOKEN), critico=True),
        VoceBot("iYokai Creator", lambda: creator.start(config.YOKAI_CREATOR_TOKEN)),
        *([VoceBot("iYokai Mod", lambda: mod.start(config.YOKAI_MOD_TOKEN))] if mod else []),
        *([VoceBot("iYokai NSFW", lambda: nsfw.start(config.NSFW_TOKEN))] if nsfw else []),
        *([VoceBot("iYokai App", lambda: app.start(config.YOKAI_APP_TOKEN))] if app else []),
        *[
            VoceBot(f"Music worker {worker.worker_index}", lambda w=worker, t=token: w.start(t))
            for worker, token in zip(worker_bots, config.MUSIC_TOKENS)
        ],
    ]
    installa_gestori_segnali(asyncio.current_task())
    try:
        await esegui_bot_isolati(voci, notifica=_avvisa_owner, notifica_ripresa=_avvisa_owner)
    except asyncio.CancelledError:
        logger.info("Arresto richiesto (SIGTERM/SIGINT): chiusura ordinata.")
    finally:
        # Un secondo SIGTERM/SIGINT non deve interrompere la chiusura.
        ignora_altri_segnali()
        # Ordine: web server, servizi periodici di core/, bot (fermano i
        # loop dei cog), sessioni HTTP condivise, database.
        if restore_web_runner is not None:
            await restore_web_runner.cleanup()
        if custom_webhook_runner is not None:
            await custom_webhook_runner.cleanup()
        if web_panel_runner is not None:
            await web_panel_runner.cleanup()
        if salute_runner is not None:
            await salute_runner.cleanup()
        await spegni_ordinatamente(
            [bot, creator, *([mod] if mod else []), *([nsfw] if nsfw else []), *([app] if app else []), *worker_bots],
            [
                image_search_fetcher.close,
                animal_fetcher.close,
                youtube_watcher.close,
                twitch_watcher.close,
                kick_watcher.close,
                feed_watcher.close,
                restore_orchestrator.close,
                fonti_nsfw.close,
            ],
            db.close,
            servizi=_servizi_periodici(),
            termina_database=db.terminate,
        )
        logger.info("Database disconnesso. Arresto completato.")
        ferma_log_in_coda()  # scrive gli ultimi messaggi rimasti in coda


if __name__ == "__main__":
    asyncio.run(main())
