"""
cogs/moderation/ban_appeal.py
=============================
Appello contro i ban manuali (ban e tempban). Se il server ha scelto un
canale per gli appelli (`/mod-ban appelli canale`), il messaggio privato
mandato PRIMA del ban porta il bottone «Fai appello»: l'utente scrive il
testo in un modulo (un appello ogni 24 ore), lo staff lo trova nel canale
con i bottoni Accetta e Rifiuta. Accettare toglie il ban (prima di segnare «accettato», solo quello contestato)
e avvisa l'utente; se il ban non si toglie l'appello resta aperto.
Solo chi può bannare decide. I bottoni sono persistenti (DynamicItem).
Chi ha perso il messaggio (o aveva i DM chiusi) scrive al bot in privato:
come per lo spam-trap, riceve un bottone «Fai appello» per ogni server
dove ha un ban manuale attivo e gli appelli sono accesi. Uno sban fatto
fuori dal bot (da Discord) chiude i casi e gli appelli aperti.
Funzioni coperte: SPEC §23 (NF-30, issue #101), MOD-008 (ban senza appello), MOD-061, MOD-062, MOD-063 (appello per i timeout)
Dipende da: core/moderazione/ban_appeal_logic.py
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone

import discord
from discord import app_commands
from discord.ext import commands

from core.ban_appeal_logic import (
    ATTESA_TRA_APPELLI,
    CASI_CON_APPELLO,
    CASO_TIMEOUT,
    MAX_TESTO_APPELLO,
    MIN_TESTO_APPELLO,
    STATO_ACCETTATO,
    STATO_APERTO,
    STATO_RIFIUTATO,
    attesa_rimasta,
    attesa_a_parole,
    lunghezza_valida,
    tipi_con_appello,
)
from core.moderazione_traduci import bottone_traduci
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.bounded_cache import BoundedCache
from core.database import db
from core.i18n import lingua_interazione, lingua_risposta, t, testo_per
from core.repositories.modmail_repo import modmail_repo
from core.ui_base import BaseModal, BaseView
from core.repositories.moderation_repo import moderation_repo
from cogs.moderation._tempban_modes import cancella_invito_per_codice
from cogs.moderation._shared import MODULE_ACTIONS, ensure_module_enabled, post_to_mod_log, truncate_text
from core.motivi_salvati import motivo_registro

logger = logging.getLogger("iyokai.moderation.ban_appeal")

SETTING_CANALE_APPELLI = "appelli_channel_id"
SETTING_APPELLI_TIMEOUT = "appelli_timeout"  # MOD-063


async def timeout_contestabile(guild_id: int) -> bool:
    return bool(await db.get_guild_setting(guild_id, SETTING_APPELLI_TIMEOUT))


async def vista_appello_timeout(guild_id: int) -> BaseView | None:
    """MOD-063: il bottone per un timeout, solo se il server ha acceso gli appelli anche per i timeout."""
    if not await timeout_contestabile(guild_id):
        return None
    return await vista_appello(guild_id)


async def vista_appello(guild_id: int) -> BaseView | None:
    """Il bottone da mettere nel DM del ban; None se il server non ha il canale appelli."""
    if await db.get_guild_setting(guild_id, SETTING_CANALE_APPELLI) is None:
        return None
    vista = BaseView(timeout=None)
    vista.add_item(BottoneApriAppello(guild_id, lingua=await lingua_risposta(guild_id, pubblica=True)))
    return vista


class ModuloAppello(BaseModal):
    """Finestra dell'appello: titolo e domanda nella lingua di chi la apre."""

    def __init__(self, guild_id: int, lingua: str = "it") -> None:
        super().__init__(title=t("banappeal_modulo_titolo", lingua)[:45])
        self.guild_id = guild_id
        self.testo = discord.ui.TextInput(
            label=t("banappeal_modulo_etichetta", lingua)[:45],
            style=discord.TextStyle.paragraph,
            min_length=MIN_TESTO_APPELLO,
            max_length=MAX_TESTO_APPELLO,
        )
        self.add_item(self.testo)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        esito = await invia_appello(
            interaction.client, self.guild_id, interaction.user, str(self.testo),
            lingua=await lingua_interazione(interaction),
        )
        await interaction.followup.send(esito, ephemeral=True)


async def invia_appello(
    bot: discord.Client, guild_id: int, utente: discord.abc.User, testo: str, adesso: datetime | None = None,
    lingua: str = "it",
) -> str:
    """Registra l'appello e lo manda allo staff. Restituisce il messaggio per l'utente."""
    adesso = adesso or datetime.now(timezone.utc)
    if not lunghezza_valida(testo):
        return t("banappeal_testo_lunghezza", lingua)
    guild = bot.get_guild(guild_id)
    canale_id = await db.get_guild_setting(guild_id, SETTING_CANALE_APPELLI)
    canale = guild.get_channel(canale_id) if guild and canale_id else None
    if canale is None:
        return t("banappeal_non_accetta", lingua)
    caso = None
    for tipo in tipi_con_appello(await timeout_contestabile(guild_id)):
        trovato = await moderation_repo.get_latest_active_case(guild_id, utente.id, tipo)
        if trovato is not None and await moderation_repo.caso_senza_appello(guild_id, trovato.case_number):
            return t("banappeal_senza_appello", lingua)  # MOD-008
        if trovato is not None:
            caso = trovato
            break
    if caso is None:
        return t("banappeal_nessun_ban", lingua)
    # Controllo delle 24 ore e scrittura nello stesso blocco: tre invii insieme valgono uno.
    appello_id, ultimo = await moderation_repo.create_appeal_if_allowed(
        guild_id, utente.id, caso.case_number, testo.strip(), ATTESA_TRA_APPELLI
    )
    if appello_id is None:
        mancano = attesa_rimasta(ultimo, adesso)
        if mancano is None:  # l'orologio del test/del bot differisce da quello del database
            mancano = ATTESA_TRA_APPELLI
        return t("banappeal_gia_fatto", lingua, attesa=attesa_a_parole(mancano, lingua))
    lingua_staff = await lingua_risposta(guild_id, pubblica=True)
    embed = discord.Embed(
        title=t("banappeal_embed_titolo", lingua_staff, appello_id=appello_id, case_number=caso.case_number),
        description=truncate_text(testo.strip(), 3500),
        color=discord.Color.orange(),
    )
    embed.add_field(name=t("banappeal_utente", lingua_staff), value=f"<@{utente.id}> ({utente.id})", inline=False)
    embed.add_field(name=t("banappeal_motivo", lingua_staff), value=truncate_text(caso.reason or t("banappeal_nessun_motivo", lingua_staff), 1000), inline=False)
    vista = BaseView(timeout=None)
    vista.add_item(BottoneEsitoAppello(appello_id, True, lingua_staff))
    vista.add_item(BottoneEsitoAppello(appello_id, False, lingua_staff))
    vista.add_item(bottone_traduci(t("modtrad_bottone", lingua_staff)))  # D176: l'appello è scritto in qualsiasi lingua
    try:
        await canale.send(embed=embed, view=vista)
    except discord.HTTPException:
        # Non è arrivato: non deve bloccare il prossimo tentativo per 24 ore.
        await moderation_repo.delete_appeal(appello_id)
        return t("banappeal_consegna_fallita", lingua)
    return t("banappeal_inviato", lingua)


class BottoneApriAppello(
    discord.ui.DynamicItem[discord.ui.Button], template=r"appello:apri:(?P<g>[0-9]+)"
):
    def __init__(self, guild_id: int, etichetta: str | None = None, lingua: str = "it") -> None:
        super().__init__(
            discord.ui.Button(
                label=(etichetta or t("banappeal_bottone_apri", lingua))[:80], style=discord.ButtonStyle.primary, custom_id=f"appello:apri:{guild_id}"
            )
        )
        self.guild_id = guild_id

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["g"]))

    async def callback(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_modal(ModuloAppello(self.guild_id, await lingua_interazione(interaction)))


class BottoneEsitoAppello(
    discord.ui.DynamicItem[discord.ui.Button],
    template=r"appello:esito:(?P<id>[0-9]+):(?P<s>si|no)",
):
    def __init__(self, appello_id: int, accetta: bool, lingua: str = "it") -> None:
        super().__init__(
            discord.ui.Button(
                label=t("banappeal_accetta" if accetta else "banappeal_rifiuta", lingua),
                style=discord.ButtonStyle.success if accetta else discord.ButtonStyle.danger,
                custom_id=f"appello:esito:{appello_id}:{'si' if accetta else 'no'}",
            )
        )
        self.appello_id = appello_id
        self.accetta = accetta

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["id"]), match["s"] == "si")

    async def callback(self, interaction: discord.Interaction) -> None:
        await decidi_appello(interaction, self.appello_id, self.accetta)


# Un messaggio tiene 25 bottoni (5 righe da 5).
MAX_SERVER_IN_DM = 25
# Il bottone in DM si offre al massimo una volta ogni 10 minuti per persona:
# il limite dei DM dello spam-trap (30 s) farebbe rispondere a quasi ogni messaggio.
OFFERTA_DM_OGNI_SECONDI = 600
_offerte_dm: BoundedCache[int, float] = BoundedCache(50_000)


async def offri_appello_in_dm(bot: discord.Client, utente: discord.abc.User, canale_dm) -> bool:
    """
    Chi scrive al bot in privato e ha un ban manuale attivo riceve un bottone
    «Fai appello» per ogni server con gli appelli accesi. True se ha risposto.
    Il limite di un appello ogni 24 ore resta quello del modulo.
    """
    ultima = _offerte_dm.get(utente.id)
    if ultima is not None and time.monotonic() - ultima < OFFERTA_DM_OGNI_SECONDI:
        return False
    # Chi ha una conversazione ModMail aperta scrive allo staff: il DM è del ModMail.
    if await modmail_repo.aperta_dell_utente(utente.id) is not None:
        return False
    casi = []
    for tipo in CASI_CON_APPELLO + (CASO_TIMEOUT,):
        casi += await moderation_repo.get_active_cases_for_user_across_guilds(utente.id, tipo)
    contestabili = []
    for c in casi:
        if c.action_type == CASO_TIMEOUT and not await timeout_contestabile(c.guild_id):
            continue
        if await moderation_repo.caso_senza_appello(c.guild_id, c.case_number):  # MOD-008
            continue
        contestabili.append(c)
    server: list[discord.Guild] = []
    for guild_id in dict.fromkeys(c.guild_id for c in contestabili):
        guild = bot.get_guild(guild_id)
        if guild is None or await db.get_guild_setting(guild_id, SETTING_CANALE_APPELLI) is None:
            continue
        server.append(guild)
        if len(server) == MAX_SERVER_IN_DM:
            break
    if not server:
        return False
    vista = BaseView(timeout=None)
    lingua = await lingua_risposta(None, utente.id)
    for guild in server:
        vista.add_item(BottoneApriAppello(
            guild.id, t("banappeal_bottone_apri_server", lingua, server=guild.name) if len(server) > 1 else None, lingua,
        ))
    nomi = ", ".join(f"**{g.name}**" for g in server)
    try:
        await canale_dm.send(truncate_text(t("banappeal_dm_sanzione", lingua, nomi=nomi), 1900), view=vista)
    except discord.HTTPException:
        return False
    _offerte_dm.set(utente.id, time.monotonic())
    return True


async def chiudi_casi_dopo_sban(guild: discord.Guild, utente: discord.abc.User, bot_id: int) -> None:
    """
    Sban fatto da Discord o da un altro bot: i casi ban/tempban attivi si
    chiudono, così il DM non offre più un appello per un ban che non c'è.
    Prima si controlla che il ban manchi davvero (un nuovo ban subito dopo
    resta); se non si può controllare non si tocca niente.
    """
    try:
        await guild.fetch_ban(discord.Object(id=utente.id))
        return
    except discord.NotFound:
        pass
    except discord.HTTPException:
        return
    for tipo in CASI_CON_APPELLO:
        await moderation_repo.revoke_active_cases_for_user(guild.id, utente.id, tipo, bot_id)
    await moderation_repo.close_open_appeals(guild.id, utente.id, bot_id)
    # SC5-5: la scadenza del tempban non deve più scattare, o toglierebbe un ban messo dopo.
    await moderation_repo.cancel_tempban_jobs(guild.id, utente.id)


# Appelli che qualcuno sta decidendo in questo momento (due clic insieme).
_APPELLI_IN_CORSO: set[int] = set()


async def _accetta(
    guild: discord.Guild,
    appello: dict,
    moderatore_id: int,
    client: discord.Client | None = None,
    moderatore: discord.Member | None = None,
    lingua: str = "it",
    lingua_dm: str = "it",
) -> tuple[str | None, str | None]:
    """
    Toglie il ban contestato PRIMA di segnare l'appello come accettato.
    Restituisce (errore, testo per l'utente). Con un errore l'appello resta aperto.
    Se il caso contestato non è più attivo (ban già tolto, caso eliminato o
    sostituito) non si sbanna: l'appello si chiude e l'utente riceve il testo giusto.
    Tocca solo il caso dell'appello: un ban più recente non viene revocato.
    """
    uid = appello["user_id"]
    numero = appello["case_number"]
    caso = await moderation_repo.get_case(guild.id, numero) if numero is not None else None
    if caso is None or not caso.active:
        altro = None
        for tipo in tipi_con_appello(await timeout_contestabile(guild.id)):
            altro = altro or await moderation_repo.get_latest_active_case(guild.id, uid, tipo)
        if altro is not None:
            return None, t("banappeal_ban_non_in_vigore", lingua_dm, server=guild.name)
        return None, t("banappeal_ban_gia_tolto", lingua_dm, server=guild.name)
    if caso.action_type == CASO_TIMEOUT:
        return await _accetta_timeout(guild, appello, caso, moderatore_id, moderatore, lingua, lingua_dm)
    try:
        await guild.unban(discord.Object(id=uid), reason=await motivo_registro(guild, "reg_ban_appeal_appello_accettato", valore=appello['id']))
    except discord.NotFound:
        pass
    except discord.HTTPException:
        return t("banappeal_unban_fallito", lingua), None
    await moderation_repo.revoke_case(guild.id, numero, moderatore_id)
    # La scadenza automatica di un tempban non serve più.
    await moderation_repo.cancel_tempban_jobs(guild.id, uid)
    stato_tempban = await moderation_repo.get_tempban_state(guild.id, uid)
    if stato_tempban is not None:
        await moderation_repo.mark_tempban_state_expired(guild.id, uid)
        await cancella_invito_per_codice(client, stato_tempban["invito_codice"], guild.id)
    return None, None


async def _accetta_timeout(
    guild: discord.Guild, appello: dict, caso, moderatore_id: int, moderatore: discord.Member | None,
    lingua: str = "it", lingua_dm: str = "it",
) -> tuple[str | None, str | None]:
    """MOD-063: accettare l'appello di un timeout lo toglie. Chi decide deve stare sopra l'utente (o essere il proprietario)."""
    membro = guild.get_member(appello["user_id"])
    if membro is not None and moderatore is not None and moderatore.id != guild.owner_id:
        if membro.top_role >= moderatore.top_role:
            return t("banappeal_ruolo_alto", lingua), None
    if membro is not None and membro.is_timed_out():
        try:
            await membro.timeout(None, reason=await motivo_registro(guild, "reg_ban_appeal_appello_accettato", valore=appello['id']))
        except discord.HTTPException:
            return t("banappeal_timeout_fallito", lingua), None
    await moderation_repo.revoke_case(guild.id, caso.case_number, moderatore_id)
    return None, t("banappeal_timeout_tolto", lingua_dm, server=guild.name)


async def decidi_appello(interaction: discord.Interaction, appello_id: int, accetta: bool) -> None:
    """Lo staff decide: solo chi può bannare; due click insieme valgono uno."""
    guild = interaction.guild
    permessi = interaction.user.guild_permissions if guild is not None else None
    if guild is None or not (permessi.ban_members or permessi.moderate_members):
        await interaction.response.send_message(
            await testo_per(interaction, "banappeal_solo_chi_puo_bannare_membri"), ephemeral=True
        )
        return
    appello = await moderation_repo.get_appeal(appello_id)
    if appello is None or appello["guild_id"] != guild.id:
        await interaction.response.send_message(await testo_per(interaction, "banappeal_appello_non_trovato"), ephemeral=True)
        return
    # MOD-063: chi ha solo «Moderare i membri» decide solo gli appelli dei timeout; i ban restano di chi può bannare.
    caso_contestato = await moderation_repo.get_case(guild.id, appello["case_number"]) if appello["case_number"] is not None else None
    if not permessi.ban_members and (caso_contestato is None or caso_contestato.action_type != CASO_TIMEOUT):
        await interaction.response.send_message(
            await testo_per(interaction, "banappeal_solo_chi_puo_bannare_membri"), ephemeral=True
        )
        return
    stato = STATO_ACCETTATO if accetta else STATO_RIFIUTATO
    lingua_staff = await lingua_interazione(interaction, pubblica=True)
    lingua_dm = await lingua_risposta(guild.id, pubblica=True)
    if appello["stato"] != STATO_APERTO or appello_id in _APPELLI_IN_CORSO:
        await interaction.response.send_message(await testo_per(interaction, "banappeal_questo_appello_gia_stato_deciso"), ephemeral=True)
        return
    # Subito, senza await in mezzo: due clic insieme non passano entrambi.
    _APPELLI_IN_CORSO.add(appello_id)
    uid = appello["user_id"]
    avviso = ""
    testo_utente = None
    try:
        await interaction.response.defer()
        if accetta:
            esito, testo_utente = await _accetta(
                guild, appello, interaction.user.id, interaction.client, interaction.user, lingua_staff, lingua_dm
            )
            if esito is not None:
                # Il ban non è stato tolto: l'appello resta aperto, si può riprovare.
                await interaction.followup.send(esito, ephemeral=True)
                return
        if not await moderation_repo.decide_appeal(appello_id, stato, interaction.user.id):
            await interaction.followup.send(await testo_per(interaction, "banappeal_questo_appello_gia_stato_deciso"), ephemeral=True)
            return
    finally:
        _APPELLI_IN_CORSO.discard(appello_id)
    messaggio = testo_utente or t("banappeal_dm_accettato" if accetta else "banappeal_dm_rifiutato", lingua_dm, server=guild.name)
    try:
        utente = await interaction.client.fetch_user(uid)
        await utente.send(messaggio)
    except discord.HTTPException:
        avviso += t("banappeal_dm_non_scritto", lingua_staff)
    embed = interaction.message.embeds[0] if interaction.message and interaction.message.embeds else discord.Embed()
    embed.color = discord.Color.green() if accetta else discord.Color.red()
    embed.set_footer(text=await testo_per(interaction, "banappeal_da", v1=(await testo_per(interaction, "banappeal_accettato", pubblica=True)) if accetta else (await testo_per(interaction, "banappeal_rifiutato", pubblica=True)), display_name=interaction.user.display_name, pubblica=True))
    await interaction.edit_original_response(embed=embed, view=None)
    log = discord.Embed(
        title=t("banappeal_log_accettato" if accetta else "banappeal_log_rifiutato", lingua_dm, appello_id=appello_id), color=embed.color,
    )
    log.add_field(name=await testo_per(interaction, "banappeal_utente", pubblica=True), value=f"<@{uid}>", inline=True)
    log.add_field(name=await testo_per(interaction, "channelcontr_moderatore", pubblica=True), value=interaction.user.mention, inline=True)
    await post_to_mod_log(guild, log)
    if avviso:
        await interaction.followup.send(avviso.strip(), ephemeral=True)


class ModerationBanAppealCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_unban(self, guild: discord.Guild, user: discord.User) -> None:
        await chiudi_casi_dopo_sban(guild, user, self.bot.user.id)

    @comando_di_gruppo(
        "mod-ban",
        nome="canale",
        descrizione="Sceglie il canale staff per gli appelli (vuoto per spegnerli).",
        sottogruppo=("appelli", "Appelli contro i ban."),
    )
    @app_commands.describe(channel="Il canale dove arrivano gli appelli; vuoto = appelli spenti")
    async def canale(
        self, interaction: discord.Interaction, channel: discord.TextChannel | None = None
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_ACTIONS):
            return
        await db.set_guild_setting(
            interaction.guild.id, SETTING_CANALE_APPELLI, channel.id if channel else None,
            changed_by=interaction.user.id,
        )
        testo = (
            await testo_per(interaction, "banappeal_canale_impostato", canale=channel.mention)
            if channel
            else await testo_per(interaction, "banappeal_spenti")
        )
        await interaction.response.send_message(testo, ephemeral=True)

    @comando_di_gruppo(
        "mod-ban",
        nome="timeout",
        descrizione="Accende o spegne gli appelli anche per i timeout.",
        sottogruppo=("appelli", "Appelli contro i ban."),
    )
    @app_commands.describe(attivo="Sì: il messaggio privato di un timeout porta il bottone «Fai appello»")
    async def timeout_appelli(self, interaction: discord.Interaction, attivo: bool) -> None:
        """MOD-063. Serve anche il canale degli appelli (`/mod-ban appelli canale`)."""
        if not await ensure_module_enabled(interaction, MODULE_ACTIONS):
            return
        await db.set_guild_setting(
            interaction.guild.id, SETTING_APPELLI_TIMEOUT, bool(attivo), changed_by=interaction.user.id
        )
        chiave = "banappeal_timeout_acceso" if attivo else "banappeal_timeout_spento"
        await interaction.response.send_message(await testo_per(interaction, chiave), ephemeral=True)

    @comando_di_gruppo(
        "mod-ban",
        nome="elenco",
        descrizione="Mostra gli ultimi appelli del server.",
        sottogruppo=("appelli", "Appelli contro i ban."),
    )
    @app_commands.describe(stato="Solo gli appelli in questo stato")
    @app_commands.choices(
        stato=[
            app_commands.Choice(name="Aperti", value=STATO_APERTO),
            app_commands.Choice(name="Accettati", value=STATO_ACCETTATO),
            app_commands.Choice(name="Rifiutati", value=STATO_RIFIUTATO),
        ]
    )
    async def elenco(
        self, interaction: discord.Interaction, stato: app_commands.Choice[str] | None = None
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_ACTIONS):
            return
        appelli = await moderation_repo.list_appeals(interaction.guild.id, stato.value if stato else None)
        if not appelli:
            await interaction.response.send_message(await testo_per(interaction, "banappeal_nessun_appello"), ephemeral=True)
            return
        lingua = await lingua_interazione(interaction)
        righe = [
            t("banappeal_riga_elenco", lingua, id=a["id"], utente=a["user_id"],
              stato=t(f"banappeal_stato_{a['stato']}", lingua), caso=a["case_number"])
            for a in appelli
        ]
        embed = discord.Embed(title=await testo_per(interaction, "banappeal_appelli"), description="\n".join(righe)[:4000], color=discord.Color.blurple())
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    bot.add_dynamic_items(BottoneApriAppello, BottoneEsitoAppello)
    await bot.add_cog(ModerationBanAppealCog(bot))
