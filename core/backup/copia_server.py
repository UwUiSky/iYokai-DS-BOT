"""
core/backup/copia_server.py
===========================
Il forum delle copie nel server dell'owner (MAIN_GUILD_ID): lo crea il bot, privato, con un post per ogni server (nome e ID). Ogni notte
alle 00:00 UTC ci carica due file cifrati: i dati del server nel database e il server Discord (ruoli, canali, emoji, ban, membri).
Sotto ogni copia i bottoni per ripristinare: solo l'owner del bot, con il secondo codice, anche su un server nuovo.
Funzioni coperte: D234
Dipende da: core/backup/copia_server_logic.py, core/backup/backup_struttura_logic.py, core/repositories/copie_server_repo.py
"""

from __future__ import annotations

import asyncio
import datetime as dt
import io
import logging
import os
from typing import Any

import asyncpg
import discord

from core import backup_struttura_logic as struttura
from core import copia_server_logic as logica
from core import owner_totp
from core.allegati_cancello import AllegatiSottoCarico, leggi_allegato
from core.avvisi_owner import avvisi_owner
from core.config import config
from core.copie_db_logic import MIN_CHIAVE, CopiaRotta
from core.database import db
from core.i18n import lingua_interazione, t, testo_per
from core.motivi_salvati import motivo_registro
from core.premium_cache import invalida_cache_premium
from core.repositories.backup_struttura_repo import backup_struttura_repo
from core.repositories.copie_server_repo import copie_server_repo
from core.ui_base import BaseModal, BaseView

logger = logging.getLogger("iyokai.copia_server")

NOME_FORUM = "copie-server"
IMPOSTAZIONE_FORUM = "copie_server_forum_id"
SERVIZIO = "copie dei server"
FILE_DATI, FILE_SERVER = "dati", "server"
TUTTO, SOLO_SERVER, SOLO_DATI = "tutto", "server", "dati"
MAX_FILE = 10                    # allegati di un messaggio: una copia sta sempre in un messaggio solo
MAX_PEZZO = 24 * 1024 * 1024     # sotto il tetto del cancello dei download (48 MiB): un pezzo più grande non si potrebbe rileggere
PAUSA_TRA_SERVER = 1.0
ERRORI = (CopiaRotta, discord.DiscordException, asyncpg.PostgresError, OSError)

_compiti: set[asyncio.Task] = set()
_in_corso: set[int] = set()      # server con un ripristino in corso


def _chiave() -> str:
    chiave = os.environ.get("COPIE_DB_CHIAVE", "").strip()
    if len(chiave) < MIN_CHIAVE:
        raise CopiaRotta("COPIE_DB_CHIAVE manca nel .env")
    return chiave


# ------------------------------------------------------------------ forum e post
async def forum_delle_copie(bot: Any) -> discord.ForumChannel:
    """Il forum nel server dell'owner; se manca lo crea. Lo vedono solo l'owner, il bot e gli amministratori di quel server."""
    casa = bot.get_guild(config.MAIN_GUILD_ID)
    if casa is None:
        raise CopiaRotta("il bot non è nel server dell'owner (MAIN_GUILD_ID)")
    forum = casa.get_channel(await db.get_guild_setting(casa.id, IMPOSTAZIONE_FORUM, 0) or 0)
    if isinstance(forum, discord.ForumChannel):
        return forum
    vede = discord.PermissionOverwrite(view_channel=True, read_message_history=True)
    permessi = {
        casa.default_role: discord.PermissionOverwrite(view_channel=False),
        casa.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, send_messages_in_threads=True, create_public_threads=True,
                                             manage_threads=True, attach_files=True, read_message_history=True),
    }
    owner = casa.get_member(config.OWNER_ID)
    if owner is not None:
        permessi[owner] = vede
    motivo = await motivo_registro(casa, "reg_copia_server_forum")
    try:
        forum = await casa.create_forum(NOME_FORUM, overwrites=permessi, default_auto_archive_duration=60, reason=motivo)
    except discord.HTTPException as errore:
        raise CopiaRotta("non riesco a creare il forum: servono «Gestire i canali» e la Comunità attiva nel server dell'owner") from errore
    await db.set_guild_setting(casa.id, IMPOSTAZIONE_FORUM, forum.id)
    return forum


async def _post(bot: Any, forum: discord.ForumChannel, thread_id: int) -> discord.Thread | None:
    """Il post, anche se archiviato. None se è stato cancellato."""
    try:
        return forum.get_thread(thread_id) or await bot.fetch_channel(thread_id)
    except discord.NotFound:
        return None


# ------------------------------------------------------------------ la copia
def nomi_del_server(guild: discord.Guild) -> dict[int, list]:
    """ID -> [tipo, nome] di ruoli e canali: serve a ritrovarli se verranno rifatti."""
    return {r.id: ["ruolo", r.name] for r in guild.roles} | {c.id: [str(c.type), c.name] for c in guild.channels}


async def _leggi_server(guild: discord.Guild) -> dict:
    dati = struttura.leggi_struttura(guild)
    dati["membri"] = struttura.leggi_membri(guild)
    if guild.me.guild_permissions.ban_members:
        dati["ban"] = await struttura.leggi_ban(guild)
    return dati


async def _file_della_copia(guild: discord.Guild, adesso: dt.datetime, misura: int) -> tuple[list[discord.File], int, dict]:
    server = await _leggi_server(guild)
    dati, righe = await logica.crea(db.pool, guild.id, _chiave(), adesso, nomi_del_server(guild))
    file = []
    for tipo, contenuto in ((FILE_SERVER, await asyncio.to_thread(logica.cifra_json, server, _chiave())), (FILE_DATI, dati)):
        nome = f"{tipo}_{guild.id}_{adesso:%Y-%m-%d_%H%M}.iycopia"
        file += [discord.File(io.BytesIO(contenuto[i:i + misura]), f"{nome}.{n:02d}") for n, i in enumerate(range(0, len(contenuto), misura), 1)]
    if len(file) > MAX_FILE:
        raise CopiaRotta("i dati del server sono troppi per un messaggio di Discord")
    return file, righe, server


async def copia(bot: Any, guild: discord.Guild, adesso: dt.datetime, thread_id: int | None) -> int:
    """Carica la copia di un server nel suo post (creandolo se manca) e torna l'ID del post. Si segna solo dopo l'invio."""
    forum = await forum_delle_copie(bot)
    file, righe, server = await _file_della_copia(guild, adesso, min(MAX_PEZZO, forum.guild.filesize_limit * 99 // 100))
    lingua = str(getattr(forum.guild, "preferred_locale", "it"))
    testo = t("copia_server_messaggio", lingua, quando=discord.utils.format_dt(adesso, "f"), righe=righe,
              ruoli=len(server["ruoli"]), canali=len(server["canali"]), membri=len(server["membri"]))
    titolo = f"{guild.name[:75]} · {guild.id}"
    comuni = {"files": file, "view": VistaCopia(lingua), "allowed_mentions": discord.AllowedMentions.none()}
    post = await _post(bot, forum, thread_id) if thread_id else None
    if post is None:
        post = (await forum.create_thread(name=titolo, content=testo, **comuni)).thread
    else:
        await post.send(testo, silent=True, **comuni)
        if post.name != titolo:
            await post.edit(name=titolo)
    await copie_server_repo.segna(guild.id, post.id, adesso)
    return post.id


async def tutti(bot: Any, adesso: dt.datetime) -> None:
    """Il giro della notte, un server alla volta: chi ha già la copia di oggi si salta. Un server che non va non ferma gli altri."""
    fatti = await copie_server_repo.tutti()
    rotti = 0
    try:
        forum = await forum_delle_copie(bot)
        for guild_id in [g for g, r in fatti.items() if r["da_togliere"]]:  # server i cui dati sono stati cancellati
            post = await _post(bot, forum, fatti.pop(guild_id)["thread_id"])
            if post is not None:
                await post.delete()
            await copie_server_repo.togli(guild_id)
    except ERRORI as errore:
        logger.error("%s: %s", SERVIZIO, errore)
        avvisi_owner.caduto(bot, SERVIZIO, str(errore))
        return
    for guild in list(bot.guilds):
        riga = fatti.get(guild.id)
        if guild.unavailable or (riga and riga["ultima_il"] and riga["ultima_il"].date() >= adesso.date()):
            continue
        try:
            await copia(bot, guild, adesso, riga["thread_id"] if riga else None)
        except ERRORI as errore:
            rotti += 1
            logger.warning("Copia non riuscita (server %s): %s", guild.id, errore)
        await asyncio.sleep(PAUSA_TRA_SERVER)
    if rotti:
        avvisi_owner.caduto(bot, SERVIZIO, f"{rotti} server senza la copia di oggi: riprovo tra un'ora")
    else:
        avvisi_owner.tornato(bot, SERVIZIO)


# ------------------------------------------------------------------ il ripristino
async def _allegati(messaggio: discord.Message, tipo: str) -> bytes:
    pezzi = sorted((a for a in messaggio.attachments if a.filename.startswith(f"{tipo}_")), key=lambda a: a.filename)
    if not pezzi:
        raise CopiaRotta("in questo messaggio non ci sono le copie")
    try:
        return b"".join([await leggi_allegato(a) for a in pezzi])
    except AllegatiSottoCarico as errore:
        raise CopiaRotta("il bot sta già scaricando troppi file: riprova tra un minuto") from errore


async def _rifai_server(guild: discord.Guild, dati: dict) -> struttura.RiepilogoCaricamento:
    """Ruoli, canali, impostazioni, emoji, ruoli dei membri e ban: riusa ciò che c'è, crea il resto, non cancella niente."""
    parti = set(struttura.parti_presenti(dati))
    numero = await backup_struttura_repo.avvia_caricamento(guild.id, config.OWNER_ID, "copia dell'owner", struttura.conta_passi(dati, parti))
    if numero is None:
        raise CopiaRotta("in quel server c'è già un caricamento in corso")

    async def avanza(passo: str, fatti: int, totale: int) -> bool:
        return await backup_struttura_repo.aggiorna_caricamento(numero, passo, fatti, totale)

    stato = "fallito"
    try:
        riepilogo = await struttura.Caricatore(
            guild, dati, parti, avanza=avanza, scarica=struttura.scarica_immagine, pericolosi_ok=True).esegui()
        stato = "annullato" if riepilogo.annullato else "finito"
    finally:
        await backup_struttura_repo.chiudi_caricamento(numero, stato)
    return riepilogo


async def ripristina(bot: Any, messaggio: discord.Message, guild: discord.Guild, cosa: str, lingua: str) -> str:
    """Prima salva com'è adesso, poi rifà il server e rimette i dati. Se la copia di adesso non riesce, non tocca niente."""
    copia_dati = await asyncio.to_thread(logica.apri, await _allegati(messaggio, FILE_DATI), _chiave())
    copia_del_server = await asyncio.to_thread(logica.apri_json, await _allegati(messaggio, FILE_SERVER), _chiave())
    if guild.id != copia_dati.origine and bot.get_guild(copia_dati.origine) is not None:
        raise CopiaRotta("il server della copia esiste ancora: i dati si possono spostare solo quando il bot non è più lì")
    riga = (await copie_server_repo.tutti()).get(guild.id)
    await copia(bot, guild, discord.utils.utcnow(), riga["thread_id"] if riga else None)
    righe = []
    if cosa != SOLO_DATI:
        righe.append((await _rifai_server(guild, copia_del_server)).testo(lingua))
    if cosa != SOLO_SERVER:
        mappa = logica.mappa_nuovi(copia_dati.nomi, nomi_del_server(guild))
        rimesse, totale = await logica.ripristina(db.pool, guild.id, copia_dati, mappa)
        db.dimentica_server(guild.id)
        invalida_cache_premium(guild.id)
        righe.append(t("copia_server_dati_rimessi", lingua, rimesse=rimesse, totale=totale))
    await backup_struttura_repo.registra(guild.id, config.OWNER_ID, "ripristino", f"copia dell'owner ({cosa}) del {copia_dati.creata:%d/%m/%Y}")
    logger.info("Server %s ripristinato dalla copia del %s (%s).", guild.id, copia_dati.creata, cosa)
    return "\n".join(righe)


async def _in_sottofondo(bot: Any, messaggio: discord.Message, guild: discord.Guild, cosa: str, lingua: str) -> None:
    """Un ripristino può durare più dei 15 minuti di un'interazione: l'esito si scrive nel post."""
    try:
        esito = t("copia_server_ripristinato", lingua, server=discord.utils.escape_markdown(guild.name)) + "\n"
        esito += await ripristina(bot, messaggio, guild, cosa, lingua)
    except ERRORI as errore:
        logger.warning("Ripristino non riuscito (server %s): %s", guild.id, errore)
        esito = t("copia_server_errore", lingua, motivo=str(errore)[:300])
    finally:
        _in_corso.discard(guild.id)
    await messaggio.channel.send(esito[:2000], allowed_mentions=discord.AllowedMentions.none())


class VistaCopia(BaseView):
    """I bottoni sotto ogni copia. Persistenti: funzionano anche dopo anni e dopo un riavvio. Solo l'owner del bot."""

    def __init__(self, lingua: str = "it") -> None:
        super().__init__(timeout=None)
        for cosa, stile in ((TUTTO, discord.ButtonStyle.danger), (SOLO_SERVER, discord.ButtonStyle.secondary), (SOLO_DATI, discord.ButtonStyle.secondary)):
            bottone = discord.ui.Button(label=t(f"copia_server_bottone_{cosa}", lingua), style=stile, custom_id=f"iyokai:copia_server:{cosa}")
            bottone.callback = self._apri(cosa)
            self.add_item(bottone)

    @staticmethod
    def _apri(cosa: str):
        async def premuto(interaction: discord.Interaction) -> None:
            if interaction.user.id != config.OWNER_ID:
                await interaction.response.send_message(await testo_per(interaction, "owner_solo_proprietario"), ephemeral=True)
                return
            origine = await copie_server_repo.server_del_post(interaction.channel.id)
            await interaction.response.send_modal(FinestraRipristino(cosa, origine, interaction.message, await lingua_interazione(interaction)))
        return premuto


class FinestraRipristino(BaseModal):
    """Dove ripristinare (di base lo stesso server) e il secondo codice dell'owner."""

    def __init__(self, cosa: str, origine: int | None, messaggio: discord.Message, lingua: str) -> None:
        super().__init__(title=t(f"copia_server_bottone_{cosa}", lingua))
        self.cosa, self.messaggio, self.lingua = cosa, messaggio, lingua
        self.server = discord.ui.TextInput(label=t("copia_server_campo_server", lingua), default=str(origine or ""), min_length=17, max_length=20)
        self.codice = discord.ui.TextInput(label=t("copia_server_campo_codice", lingua), min_length=6, max_length=6)
        self.add_item(self.server)
        self.add_item(self.codice)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        if not await owner_totp.richiedi(interaction, self.codice.value):
            return
        testo = self.server.value.strip()
        guild = interaction.client.get_guild(int(testo)) if testo.isdecimal() else None
        if guild is None or guild.id in _in_corso or self.messaggio.author.id != interaction.client.user.id:
            await interaction.response.send_message(t("copia_server_non_adesso", self.lingua), ephemeral=True)
            return
        _in_corso.add(guild.id)
        await interaction.response.send_message(t("copia_server_in_corso", self.lingua), ephemeral=True)
        compito = asyncio.create_task(_in_sottofondo(interaction.client, self.messaggio, guild, self.cosa, self.lingua))
        _compiti.add(compito)
        compito.add_done_callback(_compiti.discard)
