"""
core/backup/copia_server.py
===========================
Il canale `database-server`: privato, creato dal setup, con la copia cifrata dei dati di quel server ogni notte in cui è cambiato
qualcosa. Lo vedono solo fondatore e amministratori. Il bot non cancella mai niente lì. Sotto ogni copia due bottoni: «Ripristina»
(solo il fondatore, con conferma e una copia di com'è adesso) e «Copia adesso» (amministratori, una volta all'ora).
Funzioni coperte: SPEC D.22 (D234)
Dipende da: core/backup/copia_server_logic.py, core/repositories/copie_server_repo.py
"""

from __future__ import annotations

import asyncio
import datetime as dt
import io
import logging
import os
import time
from typing import Any

import asyncpg
import discord

from core import copia_server_logic as logica
from core.database import db
from core.i18n import lingua_interazione, lingua_server, t, testo_per
from core.premium_cache import invalida_cache_premium
from core.repositories.copie_server_repo import copie_server_repo
from core.ui_base import BaseView

logger = logging.getLogger("iyokai.copia_server")

NOME_CANALE = "database-server"
ID_RIPRISTINA, ID_ADESSO = "iyokai:copia_server:ripristina", "iyokai:copia_server:adesso"
MAX_FILE = 10                    # allegati di un messaggio: una copia sta sempre in un messaggio solo
PAUSA_TRA_SERVER = 1.0
PAUSA_A_MANO = 3600
NESSUNA_MENZIONE = discord.AllowedMentions.none()

_in_corso: set[int] = set()      # server con una copia o un ripristino in corso
_a_mano: dict[int, float] = {}   # server -> quando un admin ha chiesto l'ultima copia
_compiti: set[asyncio.Task] = set()


def _chiave() -> str:
    return os.environ.get("COPIE_DB_CHIAVE", "").strip()


def _permessi(guild: discord.Guild) -> dict:
    """Nascosto a tutti. Fondatore e amministratori lo vedono comunque: è Discord a deciderlo."""
    return {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, attach_files=True, read_message_history=True),
    }


async def assicura_canale(guild: discord.Guild) -> discord.TextChannel | None:
    """Il canale delle copie; se manca lo crea. None se il bot non può (permessi, troppi canali): si riprova al prossimo setup."""
    dati = await copie_server_repo.leggi(guild.id)
    canale = guild.get_channel(dati["channel_id"]) if dati else None
    if isinstance(canale, discord.TextChannel):
        return canale
    if not guild.me.guild_permissions.manage_channels:
        return None
    lingua = await lingua_server(guild.id)
    try:
        canale = await guild.create_text_channel(
            NOME_CANALE, overwrites=_permessi(guild), topic=t("copia_server_argomento", lingua), reason=t("copia_server_motivo", lingua))
    except discord.HTTPException as errore:
        logger.warning("Canale delle copie non creato (server %s): %s", guild.id, errore)
        return None
    await copie_server_repo.imposta_canale(guild.id, canale.id)
    return canale


def dopo_il_setup(guild: discord.Guild) -> None:
    """Da chiamare quando un setup finisce: canale e prima copia si fanno a parte, il setup non aspetta."""
    compito = asyncio.get_running_loop().create_task(prima_copia(guild), name=f"prima copia: {guild.id}")
    _compiti.add(compito)
    compito.add_done_callback(_compiti.discard)


async def prima_copia(guild: discord.Guild) -> None:
    """Canale (se manca) e copia. Un errore qui si scrive nel log e basta."""
    if len(_chiave()) < logica.MIN_CHIAVE:
        return
    try:
        if await assicura_canale(guild) is not None:
            await copia(guild, discord.utils.utcnow())
    except Exception:  # noqa: BLE001
        logger.warning("Prima copia dei dati non riuscita (server %s).", guild.id, exc_info=True)


async def copia(guild: discord.Guild, adesso: dt.datetime, *, sempre: bool = False) -> bool:
    """Manda la copia nel canale, se è cambiato qualcosa (o `sempre`). Il segno si scrive solo dopo l'invio."""
    dati = await copie_server_repo.leggi(guild.id)
    canale = guild.get_channel(dati["channel_id"]) if dati else None
    if not isinstance(canale, discord.TextChannel):
        return False
    fatta = await logica.crea(db.pool, guild.id, _chiave(), adesso, "" if sempre else dati["impronta"])
    if fatta is None:
        await copie_server_repo.segna(guild.id, dati["impronta"], adesso)
        return False
    misura = guild.filesize_limit * 99 // 100
    pezzi = [fatta.dati[i:i + misura] for i in range(0, len(fatta.dati), misura)]
    if len(pezzi) > MAX_FILE:
        raise logica.CopiaRotta("i dati del server sono troppi per un messaggio di Discord")
    lingua = await lingua_server(guild.id)
    nome = f"{NOME_CANALE}_{adesso:%Y-%m-%d_%H%M}.iycopia"
    await canale.send(
        t("copia_server_messaggio", lingua, quando=discord.utils.format_dt(adesso, "f"), righe=fatta.righe),
        files=[discord.File(io.BytesIO(p), f"{nome}.{n}" if len(pezzi) > 1 else nome) for n, p in enumerate(pezzi, 1)],
        view=VistaCopia(lingua), allowed_mentions=NESSUNA_MENZIONE, silent=True)
    await copie_server_repo.segna(guild.id, fatta.impronta, adesso)
    return True


async def tutti(bot: Any, adesso: dt.datetime) -> None:
    """Il giro della notte, un server alla volta. Un server che non va non ferma gli altri."""
    fatti = await copie_server_repo.fatti_il(adesso.date())
    configurati = await copie_server_repo.configurati_senza_canale()
    for guild in list(bot.guilds):
        if guild.id in fatti or guild.id in _in_corso or guild.unavailable:
            continue
        try:
            if guild.id in configurati:       # configurato prima che il canale esistesse
                await assicura_canale(guild)
            if await copia(guild, adesso):
                await asyncio.sleep(PAUSA_TRA_SERVER)
        except (logica.CopiaRotta, discord.DiscordException) as errore:
            logger.warning("Copia dei dati non riuscita (server %s): %s", guild.id, errore)


class VistaCopia(BaseView):
    """I bottoni sotto ogni copia. Persistente: funzionano anche dopo anni e dopo un riavvio."""

    def __init__(self, lingua: str = "it") -> None:
        super().__init__(timeout=None)
        self.ripristina.label = t("copia_server_bottone_ripristina", lingua)
        self.adesso.label = t("copia_server_bottone_adesso", lingua)

    @discord.ui.button(custom_id=ID_RIPRISTINA, style=discord.ButtonStyle.danger)
    async def ripristina(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        if interaction.user.id != interaction.guild.owner_id:
            await interaction.response.send_message(await testo_per(interaction, "copia_server_solo_fondatore"), ephemeral=True)
            return
        lingua = await lingua_interazione(interaction)
        quando = discord.utils.format_dt(interaction.message.created_at, "f")
        await interaction.response.send_message(
            t("copia_server_conferma", lingua, quando=quando), view=VistaConferma(interaction.message, lingua), ephemeral=True)

    @discord.ui.button(custom_id=ID_ADESSO, style=discord.ButtonStyle.secondary)
    async def adesso(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        guild = interaction.guild
        if not interaction.permissions.administrator:
            await interaction.response.send_message(await testo_per(interaction, "copia_server_solo_admin"), ephemeral=True)
            return
        if guild.id in _in_corso or time.monotonic() - _a_mano.get(guild.id, -PAUSA_A_MANO) < PAUSA_A_MANO:
            await interaction.response.send_message(await testo_per(interaction, "copia_server_aspetta"), ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        _in_corso.add(guild.id)
        try:
            fatta = await copia(guild, discord.utils.utcnow())
            _a_mano[guild.id] = time.monotonic()
            chiave = "copia_server_fatta" if fatta else "copia_server_uguale"
        except (logica.CopiaRotta, discord.DiscordException) as errore:
            logger.warning("Copia a mano non riuscita (server %s): %s", guild.id, errore)
            chiave = "copia_server_errore"
        finally:
            _in_corso.discard(guild.id)
        await interaction.followup.send(await testo_per(interaction, chiave), ephemeral=True)


class VistaConferma(BaseView):
    """L'ultima domanda prima del ripristino. La vede e la preme solo chi ha premuto il bottone (messaggio privato)."""

    def __init__(self, messaggio: discord.Message, lingua: str) -> None:
        super().__init__(timeout=120)
        self.messaggio = messaggio
        self.conferma.label = t("copia_server_bottone_conferma", lingua)

    @discord.ui.button(style=discord.ButtonStyle.danger)
    async def conferma(self, interaction: discord.Interaction, _: discord.ui.Button) -> None:
        self.stop()
        await interaction.response.edit_message(content=await testo_per(interaction, "copia_server_in_corso"), view=None)
        await interaction.edit_original_response(content=await esegui_ripristino(interaction, self.messaggio))


async def esegui_ripristino(interaction: discord.Interaction, messaggio: discord.Message) -> str:
    """Il fondatore ha confermato. Prima si salva com'è adesso: se quella copia non riesce, non si tocca niente."""
    guild, lingua = interaction.guild, await lingua_interazione(interaction)
    if interaction.user.id != guild.owner_id:  # il server può aver cambiato fondatore mentre la domanda era aperta
        return t("copia_server_solo_fondatore", lingua)
    if messaggio.author.id != interaction.client.user.id or guild.id in _in_corso:
        return t("copia_server_aspetta", lingua)
    _in_corso.add(guild.id)
    try:
        dati = b"".join([await a.read() for a in messaggio.attachments[:MAX_FILE]])
        await asyncio.to_thread(logica.apri, dati, guild.id, _chiave())
        if not await copia(guild, discord.utils.utcnow(), sempre=True):
            return t("copia_server_errore", lingua)
        _, rimesse, totale = await logica.ripristina(db.pool, guild.id, dati, _chiave())
    except (logica.CopiaRotta, discord.DiscordException, asyncpg.PostgresError) as errore:
        logger.warning("Ripristino dei dati non riuscito (server %s): %s", guild.id, errore)
        return t("copia_server_errore", lingua)
    finally:
        _in_corso.discard(guild.id)
        db.dimentica_server(guild.id)
        invalida_cache_premium(guild.id)
    logger.info("Dati del server %s ripristinati da %s (%d righe su %d).", guild.id, interaction.user.id, rimesse, totale)
    return t("copia_server_ripristinata", lingua, rimesse=rimesse, totale=totale)
