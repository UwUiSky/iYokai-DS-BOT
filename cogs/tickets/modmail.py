"""
cogs/tickets/modmail.py
=======================
Ticket aperti in DM (ModMail): l'utente scrive in privato al bot e nasce un
canale per lo staff; lo staff risponde con `/ticket rispondi` (anche in forma
anonima) e chiude con `/ticket dm-chiudi`. I messaggi nel canale che NON
passano da `/ticket rispondi` restano interni: l'utente non li vede mai.

- Una sola conversazione aperta per utente in tutti i server (indice unico,
  migrazione 0101): un DM arriva sempre a un canale solo.
- Un utente presente in più server col ModMail acceso sceglie con un menu.
- Dopo un blocco della verifica o una limitazione per account rubato (D65, D67) il DM apre il ticket con
  quel server, col motivo; se i server sono più di uno sceglie da un menu, gli altri al messaggio dopo.
- Il transcript va solo al canale dei log (mai in DM: contiene le note interne).
- Il bot non salva il testo dei messaggi: restano nel canale Discord.
- Il testo degli utenti viene inoltrato senza menzioni attive.

Configurazione per server: tabella `modmail_config` (categoria dove nascono i
canali; non in `guild_config.settings` per non toccare lo schema di /admin-bot
config, che sta in cogs/utility). Il modulo `tickets` deve essere acceso.
Opzioni per server (`/admin-ticket modmail opzioni`): risposte anonime come predefinito (TKT-082), ogni
messaggio dello staff nel canale inoltrato all'utente, `//` all'inizio = nota interna (TKT-083), conferma
prima dell'invio quando c'è un solo server (TKT-084).
Comandi: `/admin-ticket modmail attiva`, `/admin-ticket modmail blocca`, `/admin-ticket modmail opzioni`,
`/ticket rispondi`, `/ticket dm-chiudi`.
Funzioni coperte: SPEC §23 (NF-33), §4.2 (D65), §6.20 (D67), TKT-082, TKT-083, TKT-084
"""

from __future__ import annotations

import asyncio
import io
import logging
import time
from datetime import datetime, timezone

import discord
from discord import app_commands
from discord.ext import commands

from cogs.logging.basic_logs import SETTING_LOG_CHANNEL
from cogs.moderation._shared import ensure_module_enabled
from cogs.tickets._chiusura import RITARDO_ELIMINAZIONE_SECONDI
from cogs.tickets._comune import MODULE_TICKETS, _is_ticket_staff, _membro_staff, _support_role_ids
from cogs.tickets._trascrizioni import MAX_TRANSCRIPT_FILE_BYTES
from core import modmail_servizio
from core import allegati_mostra, allegati_sicuri
from core import channel_router as router
from core import modmail_logic as logica
from core.channel_router import TIPO_EVENTI
from core import ticket_gestione_logic as gestione
from core.repositories.ticket_gestione_repo import ticket_gestione_repo
from core.command_groups import CogConGruppi, SOTTOGRUPPI, comando_di_gruppo
from core.database import db
from core.i18n import lingua_risposta, t, testo_guild, testo_per
from core.repositories.blacklist_repo import blacklist_repo
from core.repositories.moderation_repo import moderation_repo
from core.spam_trap_logic import BAN_ACTION_TYPE
from core.repositories.modmail_repo import ConversazioneGiaAperta, ModmailThread, modmail_repo
from core.repositories.verify_blocchi_repo import verify_blocchi_repo
from core.scheduler import in_seconds, scheduler
from core.ticket_logic import build_transcript_text, format_transcript_line, split_text_by_size
from core.ui_base import BaseView
from core.blocchi_deboli import BlocchiDeboli
from core.motivi_salvati import motivo_registro

logger = logging.getLogger("iyokai.modmail")

MODMAIL_DELETE_ACTION_TYPE = "modmail_delete_channel"

SENZA_MENZIONI = discord.AllowedMentions.none()
MAX_COPIE_TRANSCRIPT = 30  # allegati conservati 30 giorni per ogni conversazione (D74)
COLORE_UTENTE = discord.Color.green()
COLORE_STAFF = discord.Color.blurple()


def _autore_riga(m: discord.Message) -> str:
    """Nel canale ModMail chi scrive è sempre il bot: il nome vero sta nell'autore dell'embed."""
    if getattr(m.author, "bot", False) and m.embeds and m.embeds[0].author and m.embeds[0].author.name:
        return str(m.embeds[0].author.name)
    return str(m.author)


async def completa_articoli_modmail(interaction: discord.Interaction, corrente: str):
    """
    TKT-079: gli articoli della base di conoscenza; il valore è «a:<numero>» (mai il testo, che può superare 100
    caratteri). Li vede chi può usare `/ticket rispondi`: lo staff dei ticket.
    """
    if interaction.guild is None or not await _is_ticket_staff(interaction):
        return []
    articoli = await ticket_gestione_repo.cerca_articoli(interaction.guild.id, corrente, 25, solo_approvati=True)
    return [app_commands.Choice(name=f"{a.titolo}"[:100], value=gestione.valore_articolo(a.id)) for a in articoli]


async def testo_da_articolo(guild_id: int, testo: str) -> str | None:
    """Se `testo` è «a:<numero>» restituisce il testo di quell'articolo (None se non c'è); altrimenti il testo com'è."""
    numero = gestione.id_articolo(testo)
    if numero is None:
        return testo
    articolo = await ticket_gestione_repo.articolo(guild_id, numero)
    if articolo is None or not articolo.approvato:
        return None
    await ticket_gestione_repo.conta_uso(articolo.id)
    return articolo.testo[: logica.MAX_RISPOSTA]


class SceltaServerView(BaseView):
    """Menu a tendina nel DM: in quale server vuoi scrivere? Vive 2 minuti, non serve dopo un riavvio."""

    def __init__(self, cog: "ModMailCog", utente: discord.abc.User, messaggio: discord.Message, server: list[discord.Guild],
                 motivi: dict[int, str] | None = None, lingua: str = "it") -> None:
        super().__init__(timeout=120)
        self._cog = cog
        self._utente = utente
        self._messaggio = messaggio
        self._server = {str(g.id): g for g in server}
        self._motivi = motivi or {}  # blocchi recenti (D65, D67): il motivo va nel ticket di quel server
        select = discord.ui.Select(
            placeholder=t("modmail_scegli_il_server", lingua),
            options=[discord.SelectOption(label=g.name[:100], value=str(g.id)) for g in server[: logica.MAX_SERVER_NEL_MENU]],
        )
        select.callback = self._scelto
        self.add_item(select)

    async def on_timeout(self) -> None:
        # Senza questo l'utente resterebbe "in attesa del menu" fino al riavvio del bot.
        self._cog._menu_aperti.discard(self._utente.id)

    async def _scelto(self, interaction: discord.Interaction) -> None:
        guild = self._server.get(interaction.data["values"][0])
        if guild is None or interaction.user.id != self._utente.id:
            await interaction.response.send_message(await testo_per(interaction, "modmail_scelta_non_valida"), ephemeral=True)
            return
        self.stop()
        try:
            await interaction.response.edit_message(content=await testo_per(interaction, "modmail_ok_un_attimo", pubblica=True, name=guild.name), view=None)
        except discord.HTTPException:
            self._cog._menu_aperti.discard(self._utente.id)
            raise
        await self._cog.apri_da_menu(guild, self._utente, self._messaggio, motivo=self._motivi.get(guild.id))


class ConfermaInvioView(BaseView):
    """Con un solo server: il primo messaggio parte solo se l'utente lo conferma. Vive 2 minuti."""

    def __init__(self, cog: "ModMailCog", utente: discord.abc.User, messaggio: discord.Message, guild: discord.Guild, lingua: str = "it") -> None:
        super().__init__(timeout=120)
        self.invia.label = t("modmail_btn_invia_staff", lingua)
        self.annulla.label = t("btn_annulla", lingua)
        self._cog = cog
        self._utente = utente
        self._messaggio = messaggio
        self._guild = guild

    async def on_timeout(self) -> None:
        self._cog._menu_aperti.discard(self._utente.id)

    async def _solo_lui(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self._utente.id:
            await interaction.response.send_message(await testo_per(interaction, "modmail_scelta_non_valida"), ephemeral=True)
            return False
        return True

    @discord.ui.button(style=discord.ButtonStyle.success)
    async def invia(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        if not await self._solo_lui(interaction):
            return
        self.stop()
        try:
            await interaction.response.edit_message(content=await testo_per(interaction, "modmail_ok_invio_un_attimo", pubblica=True, name=self._guild.name), view=None)
        except discord.HTTPException:
            self._cog._menu_aperti.discard(self._utente.id)
            raise
        await self._cog.apri_da_menu(self._guild, self._utente, self._messaggio)

    @discord.ui.button(style=discord.ButtonStyle.secondary)
    async def annulla(self, interaction: discord.Interaction, _button: discord.ui.Button) -> None:
        if not await self._solo_lui(interaction):
            return
        self.stop()
        self._cog._menu_aperti.discard(self._utente.id)
        await interaction.response.edit_message(content=await testo_per(interaction, "modmail_annullato_il_messaggio_non_stato", pubblica=True), view=None)


class ModMailCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._limitatore = logica.LimitatoreDM()
        # un DM alla volta per utente: due messaggi insieme si inoltrano in ordine, senza perderne
        self._serrature = BlocchiDeboli()
        # utenti con un menu dei server ancora aperto (il loro messaggio aspetta la scelta)
        self._menu_aperti: set[int] = set()
        # canali ModMail di cui si sta leggendo la history per il transcript
        self._transcript_in_corso: set[int] = set()

    def _serratura(self, user_id: int) -> asyncio.Lock:
        return self._serrature.prendi(user_id)

    # ================================================================
    # DM in arrivo
    # ================================================================
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return
        if message.guild is not None:
            await self._dallo_staff(message)
            return
        if logica.messaggio_vuoto(message.content, len(message.attachments)):
            return
        if not self._limitatore.consenti(message.author.id, time.monotonic()):
            return
        # La serratura FIFO prima dei controlli: i messaggi si inoltrano nell'ordine di arrivo.
        async with self._serratura(message.author.id):
            # Un solo gestore per DM: chi ha un ban dello Spam Trap sta scrivendo un appello e lo
            # gestisce quel cog (risposta e destinazione sue); il ModMail non deve mai vederlo.
            if await self._ha_appello_aperto(message.author.id):
                return
            # Come per ogni altra funzione del bot, un utente in blacklist non apre canali.
            if await blacklist_repo.is_user_blacklisted(message.author.id):
                return
            await self._dm_in_arrivo(message)

    async def _dallo_staff(self, message: discord.Message) -> None:
        """TKT-083: con «inoltra tutto» acceso, il messaggio dello staff nel canale ModMail arriva all'utente."""
        canale = message.channel
        # Filtro a costo zero prima del database: i canali ModMail nascono con questo nome e questo argomento.
        if not (str(getattr(canale, "name", "")).startswith(logica.PREFISSO_CANALE)
                or str(getattr(canale, "topic", None) or "").startswith("ModMail ·")):
            return
        if message.type not in (discord.MessageType.default, discord.MessageType.reply):
            return
        if message.content.lstrip().startswith(logica.PREFISSO_NOTA) or logica.messaggio_vuoto(message.content, len(message.attachments)):
            return
        thread = await modmail_repo.aperta_del_canale(canale.id)
        if thread is None or thread.guild_id != message.guild.id:
            return
        opzioni = await modmail_repo.opzioni(message.guild.id)
        if not opzioni.inoltra_tutto:
            return
        # Chi scrive deve essere staff ADESSO: un utente aggiunto al canale a mano non parla a nome dello staff.
        if not isinstance(message.author, discord.Member) or not await _membro_staff(message.author, message.guild.id, None):
            return
        esito = await self._manda_all_utente(message, thread, opzioni.anonimo_predefinito)
        try:
            await message.add_reaction("✅" if esito else "❌")
        except discord.HTTPException:
            pass

    async def _manda_all_utente(self, message: discord.Message, thread: ModmailThread, anonimo: bool) -> bool:
        """Inoltra un messaggio dello staff come `/ticket rispondi`: testo troncato, allegati rifatti, mai menzioni."""
        guild = message.guild
        firma = logica.etichetta_firma(anonimo, message.author.display_name, guild.name, await lingua_risposta(guild.id, thread.user_id))
        embed = discord.Embed(
            description=logica.testo_inoltrato(message.content)[: logica.MAX_RISPOSTA] or None,
            color=COLORE_STAFF, timestamp=datetime.now(timezone.utc),
        )
        embed.set_author(name=firma)
        files: list[discord.File] = []
        if message.attachments:
            copie, righe = await allegati_mostra.prepara(message.attachments, guild.id, con_video=True)
            files, primo_png = allegati_mostra.file_da(copie)
            if primo_png:
                embed.set_image(url=f"attachment://{primo_png}")
            lingua = await lingua_risposta(guild.id, pubblica=True)
            righe = [t("modmail_copia_rifatta", lingua, nome=nome) for nome, _ in copie] + righe
            embed.add_field(name=await testo_guild(guild, "modmail_allegato"), value=logica.elenco_righe_allegati(righe), inline=False)
            if not copie and not message.content.strip():
                return False  # niente di inviabile: lo staff vede la ❌
        try:
            utente = guild.get_member(thread.user_id) or await self.bot.fetch_user(thread.user_id)
            await utente.send(embed=embed, files=files)
        except discord.HTTPException:
            return False
        return True

    async def _ha_appello_aperto(self, user_id: int) -> bool:
        casi = await moderation_repo.get_active_cases_for_user_across_guilds(user_id, BAN_ACTION_TYPE)
        return any(self.bot.get_guild(c.guild_id) is not None for c in casi)

    async def _server_ok(self, guild: discord.Guild, utente: discord.abc.User) -> bool:
        """Il server accetta ModMail da questo utente adesso (modulo acceso, categoria, nessun blocco)."""
        if guild.get_member(utente.id) is None:
            return False
        if not await db.is_module_active_for_guild(guild.id, MODULE_TICKETS):
            return False
        if await modmail_repo.categoria(guild.id) is None:
            return False
        return not await modmail_repo.bloccato(guild.id, utente.id)

    async def _server_candidati(self, utente: discord.abc.User) -> list[discord.Guild]:
        return [g for g in self.bot.guilds if await self._server_ok(g, utente)]

    async def _dm_in_arrivo(self, message: discord.Message, *, secondo_giro: bool = False) -> None:
        utente = message.author
        thread = await modmail_repo.aperta_dell_utente(utente.id)
        if thread is not None:
            if not await self._inoltra_allo_staff(thread, message) and not secondo_giro:
                # il canale era sparito: la conversazione è chiusa, il messaggio riparte da capo
                await self._dm_in_arrivo(message, secondo_giro=True)
            return
        if utente.id in self._menu_aperti:
            await self._rispondi_dm(message, "modmail_rispondi_prima_alla_domanda")
            return
        # D65, D67: chi scrive dopo un blocco della verifica, o dopo essere stato limitato, apre il ticket con quel
        # server; se i server sono più di uno sceglie da un menu (una conversazione alla volta).
        if await self._apri_dopo_blocco(utente, message):
            return
        candidati = await self._server_candidati(utente)
        decisione = logica.decidi_server([g.id for g in candidati])
        if decisione.esito is logica.Esito.NESSUN_SERVER:
            return
        if decisione.esito is logica.Esito.UN_SERVER:
            # Il primo messaggio va a persone vere solo se l'utente lo vuole: chi scrive al bot può non saperlo.
            guild = candidati[0]
            if not (await modmail_repo.opzioni(guild.id)).conferma_invio:
                # TKT-084: il server ha tolto la conferma. Siamo già sotto la serratura dell'utente: si apre qui.
                await self._apri_se_ancora_possibile(guild, utente, message)
                return
            lingua = await lingua_risposta(guild.id, utente.id)
            try:
                await message.channel.send(
                    t("modmail_vuoi_inviare_questo_messaggio_allo", lingua, server=guild.name),
                    view=ConfermaInvioView(self, utente, message, guild, lingua),
                )
                self._menu_aperti.add(utente.id)
            except discord.HTTPException:
                logger.info("Conferma non consegnata all'utente %s", utente.id)
            return
        scelta = [g for g in candidati if g.id in decisione.guild_ids]
        lingua = await lingua_risposta(None, utente.id)
        try:
            await message.channel.send(
                t("modmail_in_quale_server_vuoi_scrivere", lingua),
                view=SceltaServerView(self, utente, message, scelta, lingua=lingua),
            )
            self._menu_aperti.add(utente.id)
        except discord.HTTPException:
            logger.info("Menu dei server non consegnato all'utente %s", utente.id)

    async def _apri_dopo_blocco(self, utente: discord.abc.User, message: discord.Message) -> bool:
        """True se c'era un blocco recente: il ticket è aperto, o è partito il menu per scegliere il server."""
        blocchi = []
        for riga in await verify_blocchi_repo.recenti(utente.id):
            guild = self.bot.get_guild(riga["guild_id"])
            if guild is not None and await self._server_ok(guild, utente):
                blocchi.append((guild, riga["motivo"]))
        if not blocchi:
            return False
        if len(blocchi) == 1:
            guild, motivo = blocchi[0]
            await verify_blocchi_repo.cancella_del_server(utente.id, guild.id)
            await self._apri(guild, utente, message, motivo=motivo)
            return True
        lingua = await lingua_risposta(None, utente.id)
        testo = t("modmail_scegli_server_blocco", lingua)
        try:
            await message.channel.send(testo, view=SceltaServerView(
                self, utente, message, [g for g, _ in blocchi], motivi={g.id: m for g, m in blocchi}, lingua=lingua))
            self._menu_aperti.add(utente.id)
        except discord.HTTPException:
            logger.info("Menu dei server bloccati non consegnato all'utente %s", utente.id)
        return True

    async def apri_da_menu(
        self, guild: discord.Guild, utente: discord.abc.User, primo: discord.Message, motivo: str | None = None
    ) -> None:
        """Scelta dal menu: in coda dietro ai DM in corso e con tutti i controlli rifatti."""
        self._menu_aperti.discard(utente.id)
        async with self._serratura(utente.id):
            thread = await modmail_repo.aperta_dell_utente(utente.id)
            if thread is not None:
                await self._inoltra_allo_staff(thread, primo)
                return
            if await self._ha_appello_aperto(utente.id) or await blacklist_repo.is_user_blacklisted(utente.id):
                return
            await self._apri_se_ancora_possibile(guild, utente, primo, motivo)

    async def _apri_se_ancora_possibile(
        self, guild: discord.Guild, utente: discord.abc.User, primo: discord.Message, motivo: str | None = None
    ) -> None:
        if not await self._server_ok(guild, utente):
            await self._rispondi_dm(primo, "modmail_server_non_accetta", guild.id)
            return
        if motivo is not None:  # scelto fra i server del blocco: quel blocco ha aperto il suo ticket
            await verify_blocchi_repo.cancella_del_server(utente.id, guild.id)
        await self._apri(guild, utente, primo, motivo=motivo)

    # ================================================================
    # Apertura e inoltro
    # ================================================================
    async def _apri(
        self, guild: discord.Guild, utente: discord.abc.User, primo: discord.Message, motivo: str | None = None
    ) -> None:
        categoria_id = await modmail_repo.categoria(guild.id)
        categoria = guild.get_channel(categoria_id) if categoria_id else None
        if not isinstance(categoria, discord.CategoryChannel):
            await self._rispondi_dm(primo, "modmail_non_configurato", guild.id)
            return
        esistente = await modmail_repo.aperta_dell_utente(utente.id)
        if esistente is not None:
            await self._inoltra_allo_staff(esistente, primo)
            return

        sovrascritture = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True),
        }
        for ruolo_id in await _support_role_ids(guild.id):
            ruolo = guild.get_role(ruolo_id)
            if ruolo is not None:
                sovrascritture[ruolo] = discord.PermissionOverwrite(
                    view_channel=True, send_messages=True, read_message_history=True
                )
        try:
            canale = await categoria.create_text_channel(
                name=logica.nome_canale(getattr(utente, "name", ""), utente.id),
                topic=f"ModMail · {utente} · {utente.id}"[:1024],
                overwrites=sovrascritture,
                reason=await motivo_registro(guild, "reg_modmail_modmail_di", utente=utente),
            )
        except discord.HTTPException:
            logger.warning("Canale ModMail non creato nel server %s", guild.id)
            await self._rispondi_dm(primo, "modmail_non_riesco_ad_aprire", guild.id)
            return

        try:
            thread = await modmail_repo.crea(guild.id, utente.id, canale.id)
        except ConversazioneGiaAperta:
            try:
                await canale.delete(reason=await motivo_registro(guild, "reg_modmail_modmail_doppio"))
            except discord.HTTPException:
                logger.warning("Canale ModMail doppio %s non eliminato.", canale.id)
            esistente = await modmail_repo.aperta_dell_utente(utente.id)
            if esistente is not None:
                await self._inoltra_allo_staff(esistente, primo)
            return

        opzioni = await modmail_repo.opzioni(guild.id)
        lingua = await lingua_risposta(guild.id, pubblica=True)
        intestazione = discord.Embed(
            title=t("modmail_nuova_conversazione_modmail", lingua),
            description=(
                t("modmail_ha_scritto_in_privato", lingua, mention=utente.mention, id=utente.id, istruzioni=await testo_guild(guild, "modmail_intestazione_inoltra" if opzioni.inoltra_tutto else "modmail_intestazione"))
            ),
            color=COLORE_STAFF,
        )
        intestazione.add_field(name=t("app_profilo_creato", lingua), value=discord.utils.format_dt(utente.created_at, "R"))
        if motivo:  # D65, D67: il blocco della verifica o la limitazione (account rubato) che l'ha portato qui
            intestazione.add_field(name=t("modmail_blocco_o_limitazione", lingua), value=motivo[:1024], inline=False)
        membro = guild.get_member(utente.id)
        if membro is not None and membro.joined_at is not None:
            intestazione.add_field(name=t("modmail_nel_server_dal", lingua), value=discord.utils.format_dt(membro.joined_at, "R"))
        try:
            await canale.send(embed=intestazione, allowed_mentions=SENZA_MENZIONI)
        except discord.HTTPException:
            logger.warning("Intestazione ModMail non inviata in %s", canale.id)
        await self._inoltra_allo_staff(thread, primo, canale)
        await self._rispondi_dm(primo, "modmail_messaggio_ricevuto", guild.id, server=guild.name)

    async def _rispondi_dm(self, messaggio: discord.Message, chiave: str, guild_id: int | None = None, **valori) -> None:
        """Una risposta di servizio nel DM, nella lingua della persona (o del server, se lo conosciamo)."""
        try:
            lingua = await lingua_risposta(guild_id, messaggio.author.id)
            await messaggio.channel.send(t(chiave, lingua, **valori))
        except discord.HTTPException:
            logger.info("DM di servizio non consegnato (utente %s)", messaggio.author.id)

    async def _inoltra_allo_staff(self, thread: ModmailThread, message: discord.Message, canale=None) -> bool:
        """True se il messaggio è stato gestito; False se il canale non c'è più (thread chiuso, da riaprire)."""
        canale = canale or self.bot.get_channel(thread.channel_id)
        if canale is None:
            try:
                canale = await self.bot.fetch_channel(thread.channel_id)
            except discord.NotFound:
                await self._canale_sparito(thread)
                return False
        embed = discord.Embed(
            description=logica.testo_inoltrato(message.content) or None,
            color=COLORE_UTENTE,
            timestamp=datetime.now(timezone.utc),
        )
        embed.set_author(name=str(message.author)[:256], icon_url=message.author.display_avatar.url)
        files: list[discord.File] = []
        lingua = await lingua_risposta(thread.guild_id, pubblica=True)
        if message.attachments:
            # D74: mai il link all'originale. Immagini, PDF, audio, video e testo: copia rifatta dalla sandbox; il resto: riga di scheda o di avviso.
            copie, righe = await allegati_mostra.prepara(message.attachments, thread.guild_id, con_video=True)
            files, primo_png = allegati_mostra.file_da(copie)
            if primo_png:
                embed.set_image(url=f"attachment://{primo_png}")
            righe = [t("modmail_copia_rifatta", lingua, nome=nome) for nome, _ in copie] + righe
            embed.add_field(name=t("modmail_allegati", lingua), value=logica.elenco_righe_allegati(righe), inline=False)
        try:
            await canale.send(embed=embed, files=files, allowed_mentions=SENZA_MENZIONI)
        except discord.NotFound:
            await self._canale_sparito(thread)
            return False
        except discord.HTTPException:
            logger.warning("Inoltro ModMail non riuscito in %s", thread.channel_id)
            await self._rispondi_dm(message, "modmail_non_consegnato_allo_staff", thread.guild_id)
            return True
        try:
            await message.add_reaction("✅")
        except discord.HTTPException:
            pass
        return True

    async def _canale_sparito(self, thread: ModmailThread) -> None:
        """Il canale è stato cancellato a mano: la conversazione si chiude e l'utente può riscrivere."""
        if await modmail_repo.chiudi(thread.channel_id, None, "canale cancellato"):
            logger.info("ModMail %s chiuso: canale cancellato.", thread.channel_id)

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel: discord.abc.GuildChannel) -> None:
        if await modmail_repo.chiudi(channel.id, None, "canale cancellato"):
            logger.info("ModMail chiuso perché il canale %s è stato cancellato a mano.", channel.id)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member) -> None:
        thread = await modmail_repo.aperta_dell_utente_nel_server(member.guild.id, member.id)
        if thread is None:
            return
        canale = member.guild.get_channel(thread.channel_id)
        if canale is None:
            await self._canale_sparito(thread)
            return
        await self._chiudi(member.guild, canale, thread, member.guild.me.id, "l'utente ha lasciato il server", avvisa_utente=False)

    # ================================================================
    # Chiusura
    # ================================================================
    async def _transcript_al_log(self, guild: discord.Guild, canale, thread: ModmailThread) -> bool:
        """Solo nel canale dei log: contiene anche le note interne dello staff."""
        try:
            lingua_srv = await lingua_risposta(guild.id, pubblica=True)
            righe = []
            conservate = 0
            async for m in canale.history(limit=None, oldest_first=True):
                # D74: le copie sicure degli allegati restano 30 giorni come quelle dei log (`/privacy` le toglie).
                for indice, a in enumerate(m.attachments):
                    if indice >= allegati_sicuri.MAX_PER_MESSAGGIO or conservate >= MAX_COPIE_TRANSCRIPT:
                        break
                    conservate += 1
                    await allegati_sicuri.conserva(
                        a, guild.id, canale.id, m.id, thread.user_id, allegati_sicuri.ORIGINE_MODMAIL
                    )
                righe.append(
                    format_transcript_line(
                        m.created_at.strftime("%Y-%m-%d %H:%M"),
                        _autore_riga(m),
                        m.content or " / ".join(e.description or "" for e in m.embeds),
                        [a.filename for a in m.attachments],
                        lingua_srv,
                    )
                )
            testo = build_transcript_text(
                [
                    t("ticket_tr_modmail_titolo", lingua_srv, id=thread.id),
                    t("ticket_tr_modmail_utente", lingua_srv, id=thread.user_id),
                    t("ticket_tr_modmail_aperto", lingua_srv, data=thread.created_at.isoformat()),
                ],
                righe,
                lingua_srv,
            )
            predefinito = await db.get_guild_setting(guild.id, SETTING_LOG_CHANNEL)
            destinazione = await router.destinazione(guild, TIPO_EVENTI, predefinito)
            if destinazione is None:
                return False
            parti = split_text_by_size(testo, MAX_TRANSCRIPT_FILE_BYTES)
            for numero, parte in enumerate(parti, start=1):
                nome = f"modmail-{thread.id}" + (f"-parte-{numero}" if len(parti) > 1 else "") + ".txt"
                await router.invia_a(
                    destinazione, guild, TIPO_EVENTI,
                    content=await testo_guild(guild, "modmail_transcript_titolo", id=thread.id),
                    file=discord.File(io.BytesIO(parte.encode("utf-8")), filename=nome),
                )
            return True
        except discord.HTTPException:
            logger.warning("Transcript ModMail %s non consegnato.", thread.id)
        except Exception:  # noqa: BLE001 - mai bloccare la chiusura
            logger.exception("Transcript ModMail %s non riuscito", thread.id)
        return False

    async def _chiudi(
        self, guild: discord.Guild, canale, thread: ModmailThread, chiuso_da: int, motivo: str | None, *, avvisa_utente: bool, esito: dict | None = None
    ) -> bool:
        if not await modmail_repo.chiudi(thread.channel_id, chiuso_da, motivo):
            return False
        # Prima l'eliminazione nello scheduler (come i ticket): un riavvio non lascia il canale.
        try:
            await scheduler.schedule(
                guild.id, thread.user_id, MODMAIL_DELETE_ACTION_TYPE, in_seconds(RITARDO_ELIMINAZIONE_SECONDI),
                {"channel_id": thread.channel_id, "reason": await motivo_registro(guild, "reg_modmail_modmail_chiuso")},
            )
        except Exception:
            # Come per i ticket: chiusura e pianificazione sono un passo solo. Chi riprova trova tutto com'era.
            if not await modmail_repo.riapri_dopo_errore(thread.channel_id):
                logger.error("ModMail %s chiuso ma eliminazione non pianificata: canale da togliere a mano.", thread.channel_id)
            raise
        if avvisa_utente:
            try:
                utente = guild.get_member(thread.user_id) or await self.bot.fetch_user(thread.user_id)
                lingua = await lingua_risposta(guild.id, thread.user_id)
                if motivo:
                    testo = t("modmail_chiusa_utente_motivo", lingua, server=guild.name,
                              motivo=logica.taglia(motivo, logica.MAX_MOTIVO_CHIUSURA))
                else:
                    testo = t("modmail_chiusa_utente", lingua, server=guild.name)
                await utente.send(testo)
            except discord.HTTPException:
                logger.info("Avviso di chiusura ModMail non consegnato all'utente %s", thread.user_id)
        self._transcript_in_corso.add(thread.channel_id)
        try:
            consegnato = await self._transcript_al_log(guild, canale, thread)
        finally:
            self._transcript_in_corso.discard(thread.channel_id)
        if esito is not None:
            esito["transcript"] = consegnato
        return True

    async def handle_modmail_delete_channel(self, guild_id: int, user_id: int, payload: dict) -> None:
        """Handler dello scheduler. 404 = già eliminato; gli altri errori escono e lo scheduler riprova."""
        if payload["channel_id"] in self._transcript_in_corso:
            # il transcript sta ancora leggendo la history: si ripassa dopo
            await scheduler.schedule(
                guild_id, user_id, MODMAIL_DELETE_ACTION_TYPE, in_seconds(RITARDO_ELIMINAZIONE_SECONDI), payload
            )
            return
        try:
            canale = self.bot.get_channel(payload["channel_id"]) or await self.bot.fetch_channel(payload["channel_id"])
            await canale.delete(reason=payload.get("reason"))
        except discord.NotFound:
            return
        except discord.Forbidden:
            logger.warning("Permessi mancanti per eliminare il canale ModMail %s", payload["channel_id"])

    # ================================================================
    # Comandi
    # ================================================================
    @comando_di_gruppo(
        "admin-ticket",
        nome="attiva",
        descrizione="Accendi o spegni il ModMail (ticket in DM).",
        sottogruppo=SOTTOGRUPPI["admin-ticket modmail"],
    )
    @app_commands.describe(
        attivo="Acceso o spento",
        categoria="Categoria dei canali dello staff",
    )
    async def dm(
        self, interaction: discord.Interaction, attivo: bool, categoria: discord.CategoryChannel | None = None
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_TICKETS):
            return
        if attivo:
            if categoria is None:
                await interaction.response.send_message(
                    await testo_per(interaction, "modmail_per_accendere_il_modmail_scegli"), ephemeral=True
                )
                return
            await modmail_servizio.imposta_modmail(interaction.guild, categoria.id, interaction.user.id)
            await interaction.response.send_message(
                await testo_per(interaction, "modmail_modmail_acceso_messaggi_privati_al", name=categoria.name),
                ephemeral=True,
            )
            return
        await modmail_servizio.imposta_modmail(interaction.guild, None, interaction.user.id)
        await interaction.response.send_message(
            await testo_per(interaction, "modmail_modmail_spento_le_conversazioni_gia"), ephemeral=True
        )

    @comando_di_gruppo(
        "admin-ticket",
        nome="opzioni",
        descrizione="Opzioni del ModMail: risposte anonime, inoltro, conferma.",
        sottogruppo=SOTTOGRUPPI["admin-ticket modmail"],
    )
    @app_commands.describe(
        anonimo="Sì: le risposte dello staff non mostrano il nome (predefinito)",
        inoltra_tutto="Sì: ogni messaggio dello staff nel canale arriva all'utente (// = nota interna)",
        conferma="Sì: con un solo server l'utente conferma prima dell'invio",
    )
    async def dm_opzioni(
        self, interaction: discord.Interaction, anonimo: bool | None = None,
        inoltra_tutto: bool | None = None, conferma: bool | None = None,
    ) -> None:
        """TKT-082, TKT-083, TKT-084: opzioni del ModMail per server. Senza valori mostra quelle attuali."""
        if interaction.guild is None:
            return
        if not await ensure_module_enabled(interaction, MODULE_TICKETS):
            return
        scelte = {"anonimo_predefinito": anonimo, "inoltra_tutto": inoltra_tutto, "conferma_invio": conferma}
        valori = {k: v for k, v in scelte.items() if v is not None}
        if valori and not await modmail_repo.imposta_opzioni(interaction.guild.id, interaction.user.id, **valori):
            await interaction.response.send_message(await testo_per(interaction, "modmail_opzioni_spento"), ephemeral=True)
            return
        attuali = await modmail_repo.opzioni(interaction.guild.id)
        si, no = await testo_per(interaction, "opzioni_acceso"), await testo_per(interaction, "opzioni_spento")
        await interaction.response.send_message(
            await testo_per(
                interaction, "modmail_opzioni_attuali",
                anonimo=si if attuali.anonimo_predefinito else no,
                inoltra=si if attuali.inoltra_tutto else no,
                conferma=si if attuali.conferma_invio else no,
            ),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-ticket",
        nome="blocca",
        descrizione="Blocca o sblocca un utente dal ModMail.",
        sottogruppo=SOTTOGRUPPI["admin-ticket modmail"],
    )
    @app_commands.describe(utente="L'utente", bloccato="Sì per bloccarlo")
    async def dm_blocca(self, interaction: discord.Interaction, utente: discord.User, bloccato: bool = True) -> None:
        if interaction.guild is None:
            return
        if not bloccato:
            tolto = await modmail_repo.sblocca(interaction.guild.id, utente.id)
            await interaction.response.send_message(
                await testo_per(interaction, "modmail_puo_usare_di_nuovo_il", mention=utente.mention) if tolto else await testo_per(interaction, "modmail_non_era_bloccato", mention=utente.mention),
                ephemeral=True,
                allowed_mentions=SENZA_MENZIONI,
            )
            return
        await interaction.response.defer(ephemeral=True)
        await modmail_repo.blocca(interaction.guild.id, utente.id, interaction.user.id)
        chiusa = False
        thread = await modmail_repo.aperta_dell_utente_nel_server(interaction.guild.id, utente.id)
        if thread is not None:
            canale = interaction.guild.get_channel(thread.channel_id)
            if canale is not None:
                chiusa = await self._chiudi(
                    interaction.guild, canale, thread, interaction.user.id, "utente bloccato", avvisa_utente=False
                )
            else:
                await self._canale_sparito(thread)
        await interaction.followup.send(
            await testo_per(interaction, "modmail_non_puo_piu_usare_il", mention=utente.mention, chiusa=await testo_per(interaction, "modmail_conversazione_chiusa") if chiusa else ""),
            ephemeral=True,
            allowed_mentions=SENZA_MENZIONI,
        )

    async def _thread_per_staff(self, interaction: discord.Interaction) -> ModmailThread | None:
        if not await _is_ticket_staff(interaction):
            await interaction.response.send_message(
                await testo_per(interaction, "modmail_solo_lo_staff_permesso_manage"),
                ephemeral=True,
            )
            return None
        thread = await modmail_repo.aperta_del_canale(interaction.channel.id)
        if thread is None:
            await interaction.response.send_message(
                await testo_per(interaction, "modmail_questo_comando_funziona_solo_dentro"), ephemeral=True
            )
        return thread

    @comando_di_gruppo("ticket", nome="rispondi", descrizione="Rispondi all'utente di questa conversazione ModMail.")
    @app_commands.autocomplete(testo=completa_articoli_modmail)
    @app_commands.describe(
        testo="La risposta (l'utente la riceve in privato), o scegli un articolo",
        anonimo="Sì per non mostrare il tuo nome all'utente (vuoto: come impostato nel server)",
        allegato="Un file da inviare (facoltativo)",
    )
    async def rispondi(
        self,
        interaction: discord.Interaction,
        testo: app_commands.Range[str, 1, logica.MAX_RISPOSTA],
        anonimo: bool | None = None,
        allegato: discord.Attachment | None = None,
    ) -> None:
        thread = await self._thread_per_staff(interaction)
        if thread is None:
            return
        guild = interaction.guild
        if anonimo is None:  # TKT-082: senza scelta vale il predefinito del server
            anonimo = (await modmail_repo.opzioni(guild.id)).anonimo_predefinito
        testo = await testo_da_articolo(guild.id, testo)
        if testo is None:
            await interaction.response.send_message(await testo_per(interaction, "tickets_articolo_non_trovato"), ephemeral=True)
            return
        # fetch_user + invio del DM + risposta: più di una chiamata a Discord, quindi defer per primo.
        await interaction.response.defer()
        firma = logica.etichetta_firma(anonimo, interaction.user.display_name, guild.name, await lingua_risposta(guild.id, thread.user_id))
        embed = discord.Embed(description=testo, color=COLORE_STAFF, timestamp=datetime.now(timezone.utc))
        embed.set_author(name=firma)
        files: list[discord.File] = []
        if allegato is not None:
            # D74: all'utente arriva solo la copia rifatta dalla sandbox, mai il link all'originale.
            copie, righe = await allegati_mostra.prepara([allegato], guild.id, con_video=True)
            if not copie:
                motivo = righe[0] if righe else logica.taglia(allegato.filename, 60)
                await interaction.followup.send(
                    (await testo_per(interaction, "modmail_file_non_inviabile")).format(motivo=logica.taglia(motivo, 300)),
                    ephemeral=True,
                    allowed_mentions=SENZA_MENZIONI,
                )
                return
            files, primo_png = allegati_mostra.file_da(copie)
            if primo_png:
                embed.set_image(url=f"attachment://{primo_png}")
            else:
                embed.add_field(
                    name=await testo_per(interaction, "modmail_allegato", pubblica=True),
                    value=await testo_per(interaction, "modmail_copia_rifatta", pubblica=True, nome=logica.taglia(copie[0][0], 60)),
                )
        try:
            utente = guild.get_member(thread.user_id) or await self.bot.fetch_user(thread.user_id)
            await utente.send(embed=embed, files=files)
        except discord.NotFound:
            await interaction.followup.send(await testo_per(interaction, "modmail_questo_utente_non_esiste_piu"), ephemeral=True)
            return
        except discord.HTTPException:
            await interaction.followup.send(
                await testo_per(interaction, "modmail_non_riesco_scrivere_all_utente"),
                ephemeral=True,
            )
            return
        eco = discord.Embed(description=testo, color=COLORE_STAFF)
        eco.set_author(name=await testo_guild(interaction.guild, "modmail_utente", display_name=interaction.user.display_name, anonimo=await testo_guild(interaction.guild, "modmail_anonimo") if anonimo else ""))
        await interaction.followup.send(embed=eco, allowed_mentions=SENZA_MENZIONI)

    @comando_di_gruppo("ticket", nome="dm-chiudi", descrizione="Chiudi questa conversazione ModMail.")
    @app_commands.describe(motivo="Il motivo (l'utente lo legge)")
    async def dm_chiudi(
        self,
        interaction: discord.Interaction,
        motivo: app_commands.Range[str, 1, logica.MAX_MOTIVO_CHIUSURA] | None = None,
    ) -> None:
        thread = await self._thread_per_staff(interaction)
        if thread is None:
            return
        # Il transcript può richiedere più di 3 secondi: si risponde subito.
        await interaction.response.defer()
        esito: dict = {}
        if not await self._chiudi(
            interaction.guild, interaction.channel, thread, interaction.user.id, motivo, avvisa_utente=True, esito=esito
        ):
            await interaction.followup.send(await testo_per(interaction, "modmail_questa_conversazione_era_gia_stata"), ephemeral=True)
            return
        chiave = "modmail_chiusa_staff" if esito.get("transcript") else "modmail_chiusa_staff_senza_transcript"
        await interaction.followup.send(await testo_per(interaction, chiave, pubblica=True))


async def setup(bot: commands.Bot) -> None:
    cog = ModMailCog(bot)
    await bot.add_cog(cog)
    scheduler.register_handler(MODMAIL_DELETE_ACTION_TYPE, cog.handle_modmail_delete_channel)
