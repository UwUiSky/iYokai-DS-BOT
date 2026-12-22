"""
core/utilita/channel_router.py
==============================
Un solo punto che decide dove scrive il bot: per ogni tipo di log un
canale di testo oppure un forum (nel forum, un post per tipo, D3).
Se il canale sparisce o il bot perde il permesso, il proprietario del
server riceve un solo avviso (si riarma al primo invio riuscito).
Scrive il bot scelto da core/base/bot_roles.py (iYokai Mod o il principale);
un messaggio con bottoni parte sempre dal principale, che li gestisce.
Funzioni coperte: SPEC §18 (NF-01), §8.17, §8.20 (LOG-016), parte E (D15)
Dipende da: core/repositories/output_channel_repo.py, core/base/bot_roles.py
"""

from __future__ import annotations

import asyncio
import logging

import discord

from core import bot_roles, log_webhook
from core.i18n import lingua_risposta, t, testo_guild
from core.bounded_cache import BoundedCache
from core.repositories.output_channel_repo import output_channel_repo
from core.blocchi_deboli import BlocchiDeboli

logger = logging.getLogger("iyokai.channel_router")

SETTING_LOG_CHANNEL = "log_channel_id"

TIPO_EVENTI = "eventi"
TIPO_MESSAGGI = "messaggi"
TIPO_VOCE = "voce"
TIPO_SERVER = "server"
TIPI_LOG = (TIPO_EVENTI, TIPO_MESSAGGI, TIPO_VOCE, TIPO_SERVER)
# Tipi di uscita che non sono log: non entrano in TIPI_LOG, quindi /admin-log crea-canali
# non crea canali per loro. Si scelgono dal comando della funzione che li usa.
TIPO_ALLARMI = "allarmi"  # allarmi dell'anti-nuke (#59 3.18)
TIPO_PHISHING = "phishing"  # log del filtro phishing (SIC-043)
TIPO_AI = "ai"  # segnalazioni dell'AI allo staff (§25.37)
TIPO_MODERAZIONE = "moderazione"  # casi del mod-log (§18.1)
TIPO_AUTOMOD = "automod"  # violazioni dell'AutoMod (§18.1)
TIPO_BENVENUTO = "benvenuto"  # messaggio di benvenuto (§18.1)
TIPO_TICKET = "ticket"  # azioni sui ticket (TKT-076)

# tipo -> chiave dei testi (la descrizione nella lingua di chi legge: `descrizione_tipo`)
DESCRIZIONE_TIPO = {
    TIPO_EVENTI: "log_tipo_eventi",
    TIPO_MESSAGGI: "log_tipo_messaggi",
    TIPO_VOCE: "log_tipo_voce",
    TIPO_SERVER: "log_tipo_server",
    TIPO_ALLARMI: "log_tipo_allarmi",
    TIPO_PHISHING: "log_tipo_phishing",
    TIPO_AI: "log_tipo_ai",
    TIPO_MODERAZIONE: "log_tipo_moderazione",
    TIPO_AUTOMOD: "log_tipo_automod",
    TIPO_BENVENUTO: "log_tipo_benvenuto",
    TIPO_TICKET: "log_tipo_ticket",
}
# tipo -> chiave dei testi del titolo del post nel forum
NOME_POST = {
    TIPO_EVENTI: "log_post_eventi",
    TIPO_MESSAGGI: "log_post_messaggi",
    TIPO_VOCE: "log_post_voce",
    TIPO_SERVER: "log_post_server",
    TIPO_ALLARMI: "log_post_allarmi",
    TIPO_PHISHING: "log_post_phishing",
    TIPO_AI: "log_post_ai",
    TIPO_MODERAZIONE: "log_post_moderazione",
    TIPO_AUTOMOD: "log_post_automod",
    TIPO_BENVENUTO: "log_post_benvenuto",
    TIPO_TICKET: "log_post_ticket",
}


def descrizione_tipo(tipo: str, lingua: str = "it") -> str:
    """La descrizione di un tipo di log nella lingua richiesta (un tipo sconosciuto resta com'è)."""
    chiave = DESCRIZIONE_TIPO.get(tipo)
    return t(chiave, lingua) if chiave else tipo


def nome_post(tipo: str, lingua: str = "it") -> str:
    """Il titolo del post nel forum per un tipo di log, nella lingua richiesta."""
    return t(NOME_POST[tipo], lingua)


# LIM-38: dal 16/11/2026 Discord mostra così i canali che il bot non vede.
NOME_CANALE_NASCOSTO = "___hidden___"

# (guild_id, tipo) con l'avviso già mandato: evita una query a ogni invio.
_avvisati: set[tuple[int, str]] = set()
# (guild_id, tipo) con un avviso in corso: due eventi insieme non mandano due DM.
_avvisando: set[tuple[int, str]] = set()
# Un blocco per (server, tipo): due invii insieme in un forum creano un solo post.
_blocchi = BlocchiDeboli()
# (guild_id, tipo, di_mod): il post visto da ciascun bot. Un thread porta con sé il
# client che lo ha in cache: quello di Mod non va usato quando scrive il principale.
_post_noti: BoundedCache[tuple[int, str, bool], discord.Thread] = BoundedCache(10_000)


def _blocco(chiave: tuple[int, str]) -> asyncio.Lock:
    return _blocchi.prendi(chiave)


def canale_nascosto(canale) -> bool:
    return getattr(canale, "name", None) == NOME_CANALE_NASCOSTO


def _riarma_file(kw: dict) -> None:
    """Un discord.File già letto da un invio fallito va riavvolto prima di riusarlo."""
    for file in [kw.get("file"), *(kw.get("files") or [])]:
        if file is not None:
            file.reset()


class PostForum:
    """Un forum visto come destinazione: ha `send`, il post si crea al primo invio."""

    def __init__(self, forum: discord.ForumChannel, tipo: str, post_id: int | None) -> None:
        self.forum = forum
        self.tipo = tipo
        self.post_id = post_id
        self.id = forum.id
        self.guild = forum.guild

    def _chiave_post(self) -> tuple[int, str, bool]:
        return (self.guild.id, self.tipo, bot_roles.e_di_mod(self.forum))

    async def _trova_post(self):
        """Il post del tipo, anche se archiviato (non è in cache): None se non c'è più."""
        chiave = self._chiave_post()
        noto = _post_noti.get(chiave)
        if noto is not None:
            if getattr(noto, "parent_id", None) == self.forum.id:
                return noto
            _post_noti.delete(chiave)  # il tipo ora scrive in un altro forum
        riga = await output_channel_repo.ottieni(self.guild.id, self.tipo)
        post_id = riga.post_id if riga and riga.channel_id == self.forum.id else None
        if post_id is None:
            return None
        post = self.guild.get_thread(post_id)
        if post is None:
            try:
                post = await self.guild.fetch_channel(post_id)
            except discord.HTTPException:
                return None
        return post

    async def send(self, **kw):
        # Il blocco è per (server, tipo), comune ai due bot: un solo post anche se scrivono insieme.
        chiave = self._chiave_post()
        async with _blocco((self.guild.id, self.tipo)):
            post = await self._trova_post()
            if post is not None:
                try:
                    inviato = await post.send(**kw)
                    _post_noti.set(chiave, post)
                    return inviato
                except discord.NotFound:
                    _post_noti.delete(chiave)
                    _riarma_file(kw)
            creato = await self.forum.create_thread(
                name=nome_post(self.tipo, await lingua_risposta(self.guild.id, pubblica=True)), **kw
            )
            self.post_id = creato.thread.id
            _post_noti.set(chiave, creato.thread)
            _post_noti.delete((*chiave[:2], not chiave[2]))  # l'altro bot ritrova il post nuovo dal database
            await output_channel_repo.salva_post(
                self.guild.id, self.tipo, self.forum.id, self.post_id
            )
            return creato.message


async def avvisa_proprietario(guild: discord.Guild, tipo: str, channel_id: int, motivo: str) -> None:
    """
    Un solo DM per (server, tipo, canale) finché l'invio non torna a funzionare.
    L'avviso si ricorda solo dopo che il DM è partito (o che i DM sono chiusi).
    """
    chiave = (guild.id, tipo)
    if chiave in _avvisando:
        return
    _avvisando.add(chiave)
    try:
        riga = await output_channel_repo.ottieni(guild.id, tipo)
        if riga is not None and riga.avvisato and riga.channel_id == channel_id:
            _avvisati.add(chiave)
            return
        proprietario = guild.get_member(guild.owner_id)
        if proprietario is None:
            return  # non in memoria adesso: si riprova al prossimo evento
        try:
            await proprietario.send(
                await testo_guild(
                    guild, "channel_router_non_riesco_a_scrivere_i_log",
                    tipo=descrizione_tipo(tipo, await lingua_risposta(guild.id, pubblica=True)), canale_id=channel_id, server=guild.name, motivo=t(motivo, await lingua_risposta(guild.id, pubblica=True)),
                )
            )
        except discord.Forbidden:
            logger.info("DM di avviso log non consegnato, DM chiusi (server %s)", guild.id)
        except discord.HTTPException:
            logger.info("DM di avviso log non consegnato (server %s)", guild.id)
            return
        await output_channel_repo.segna_avvisato(guild.id, tipo, channel_id)
        _avvisati.add(chiave)
    finally:
        _avvisando.discard(chiave)


async def destinazione(guild: discord.Guild, tipo: str, predefinito_id: int | None = None):
    """
    Canale (TextChannel o PostForum) dove scrivere il log `tipo`, oppure None.
    Prima la scelta esplicita fatta per quel tipo, poi il canale generale dei
    log. Le righe nate dal ripiego (post, avviso) valgono solo per il canale
    a cui si riferiscono.
    """
    riga = await output_channel_repo.ottieni(guild.id, tipo)
    if riga is not None and riga.esplicito:
        channel_id = riga.channel_id
    else:
        channel_id = predefinito_id
    if channel_id is None:
        return None
    if riga is not None and riga.channel_id != channel_id:
        riga = None  # riga di un canale che non è più quello in uso
    if riga is not None and riga.avvisato:
        _avvisati.add((guild.id, tipo))
    canale = guild.get_channel(channel_id)
    if canale is None:
        await avvisa_proprietario(guild, tipo, channel_id, "channel_router_motivo_canale_sparito")
        return None
    if canale_nascosto(canale):
        return None
    if isinstance(canale, discord.ForumChannel):
        permessi = (*bot_roles.PERMESSI_LOG, "send_messages_in_threads")
        return PostForum(bot_roles.canale(canale, permessi), tipo, riga.post_id if riga else None)
    if isinstance(canale, discord.TextChannel):
        return await log_webhook.avvolgi(bot_roles.canale(canale), await log_webhook.acceso(guild.id))
    return None


async def destinazione_rotta(guild: discord.Guild, channel_id: int):
    """
    LOG-016: il canale scelto per un singolo evento. Solo un canale di testo di QUESTO server (`guild.get_channel`
    non vede gli altri), mai un forum né un canale nascosto. None: si scrive dove scrive il gruppo.
    """
    canale = guild.get_channel(channel_id)
    if not isinstance(canale, discord.TextChannel) or canale_nascosto(canale):
        return None
    return await log_webhook.avvolgi(bot_roles.canale(canale), await log_webhook.acceso(guild.id))


def _sul_principale(dest, guild: discord.Guild):
    """La stessa destinazione vista dal bot principale, o None se lo è già."""
    if not bot_roles.e_di_mod(dest):
        return None
    canale = guild.get_channel(dest.id)
    if canale is None:
        return None
    if isinstance(dest, PostForum):
        return PostForum(canale, dest.tipo, dest.post_id)
    return canale


async def invia_a(dest, guild: discord.Guild, tipo: str, **kw) -> bool:
    """
    Scrive nella destinazione. Mai solleva: l'evento è già nel database.
    Se iYokai Mod non riesce (permesso tolto, rate limit lungo) riprova una
    volta il principale. I bottoni li gestisce il principale: scrive lui.
    """
    if kw.get("view") is not None:
        dest = _sul_principale(dest, guild) or dest
    try:
        await dest.send(**kw)
    except discord.RateLimited as errore:
        bot_roles.segna_fermo(errore.retry_after)
        altro = _sul_principale(dest, guild)
        if altro is None:
            return False
        _riarma_file(kw)
        return await invia_a(altro, guild, tipo, **kw)
    except (discord.Forbidden, discord.NotFound) as errore:
        altro = _sul_principale(dest, guild) if isinstance(errore, discord.Forbidden) else None
        if altro is not None:
            _riarma_file(kw)
            return await invia_a(altro, guild, tipo, **kw)
        await avvisa_proprietario(guild, tipo, dest.id, "channel_router_motivo_permesso")
        logger.warning("Log %s non inviato nel canale %s (server %s): %s", tipo, dest.id, guild.id, errore)
        return False
    except discord.HTTPException as errore:
        logger.warning("Log %s non inviato nel canale %s (server %s): %s", tipo, dest.id, guild.id, errore)
        return False
    if (guild.id, tipo) in _avvisati:
        _avvisati.discard((guild.id, tipo))
        await output_channel_repo.azzera_avviso(guild.id, tipo)
    return True
