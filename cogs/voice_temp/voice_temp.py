"""
cogs/voice_temp/voice_temp.py
================================
Vocali temporanei: modalità automatica (entra nel canale generatore
-> il bot crea un canale e ti sposta dentro) e modalità manuale
(pannello con bottone, nessuno spostamento forzato). ENTRAMBE SEMPRE
VISIBILI a tutti gli utenti — decisione già presa in fase di
progettazione: i problemi di disconnessione su spostamento forzato
in vocale riguardano sia PlayStation sia mobile, quindi non ha senso
nascondere una modalità in base alla piattaforma dichiarata
dall'utente (che comunque non sappiamo con certezza).

Il bottone della modalità manuale è un altro pannello "a vita
lunga": stessa esigenza di persistenza già affrontata in
cogs/tickets/tickets.py — vedi TicketPanelView per il precedente,
qui si applica lo stesso pattern (timeout=None, custom_id esplicito,
bot.add_view() in setup()).

SPEC.md §12.4 + §12.5: alla creazione del canale (automatica o
manuale) viene inviato un messaggio nella chat testuale del canale
vocale stesso (un VoiceChannel è Messageable) con la notifica "il tuo
canale è pronto" e, SE il server ha configurato almeno un ruolo
piattaforma, dei bottoni PC/Console/Mobile — vedi PlatformRoleView.
Restano SOLO informativi (nessun filtro di visibilità), per la stessa
ragione già registrata sopra sulle due modalità sempre visibili.
Anche questi bottoni sono persistenti.

Gestione del canale (/vocali …): la rinomina rispetta il limite di
Discord di 2 ogni 10 minuti (core/utilita/channel_rename.py); /vocali transfer
sposta anche i permessi del canale; all'avvio i canali rimasti vuoti
mentre il bot era spento vengono cancellati.
Funzioni coperte: SPEC §12, §22 (claim, permit, deny, bitrate, nascondi, invita,
stato, opzioni, aspetto del pannello, copia del generatore e altri generatori di
/admin-vocali: catalogo #127; blocco salvato nel database, #144); VOC-017 (azioni per ruolo)

SPEC.md §12.8: il cap per categoria (/admin-vocali cap) è sempre
troncato al limite hard di Discord di 50 canali per categoria — vedi
core/voce/voice_temp_logic.py:effective_category_cap/is_category_full.
"""

from __future__ import annotations

import asyncio
import time
import dataclasses
import logging

import discord
from discord import app_commands
from discord.ext import commands

from core.moderation_shadowban import add_roles_se_libero
from core.channel_rename import (
    RenameRateLimited,
    rename_channel,
    rename_limit_message,
    rename_tracker,
)
from cogs.moderation._shared import actor_from_member
from core.command_groups import CogConGruppi, comando_di_gruppo
from core import voice_azioni_ruoli as azioni_ruoli
from core import voice_scorta as scorta_logic
from core.automod_parole_logic import trova
from core.automod_parole_opzioni import filtro_del_server
from core.bounded_cache import BoundedCache
from core.database import db
from core.i18n import lingua_interazione, lingua_risposta, t, testo_guild, testo_per
from core.nome_filtri_logic import contiene_invito
from core.permissions import can_moderate
from core.ruoli_extra_logic import pulisci_nome_ruolo
from core.repositories.blacklist_repo import blacklist_repo
from core.repositories.voice_temp_repo import voice_temp_repo
from core.scheduler import in_seconds, scheduler
from core.role_safety import check_role_assignable
from core.voice_temp_logic import (
    MAX_MODELLO_NOME,
    MAX_PANNELLO_TESTO,
    MAX_PANNELLO_TITOLO,
    colore_da_testo,
    impostazioni_da_generatore,
    can_manage_voice_channel,
    errore_modello_nome,
    is_category_full,
    is_generator_join,
    is_old_enough_for_startup_cleanup,
    nome_da_modello,
    primo_numero_libero,
    should_delete_after_leave,
)
from core.premium import PremiumModule, registry
from core.ui_base import BaseView
from cogs.voice_temp._pannello import PannelloVocaleView
from core.blocchi_deboli import BlocchiDeboli
from core.motivi_salvati import motivo_registro

_blocchi_scorta = BlocchiDeboli()  # VOC-014: una preparazione alla volta per server

logger = logging.getLogger("iyokai.voice_temp")

MODULE_VOICE_TEMP = "voice_temp"

# Sotto-gruppo dei comandi degli admin.
GESTIONE_VOICE = ("voice", "Vocali temporanei: generatore, pannello, limite, ruoli piattaforma")

CREATE_VOICE_CUSTOM_ID = "iyokai_voice_temp_create"

# Generatori in più oltre a quello principale (VOC-016).
GENERATORI_EXTRA_MAX = 5

# Il nome di un canale Discord va da 1 a 100 caratteri (LIM-3).
MAX_CHANNEL_NAME_LENGTH = 100

# I permessi che il proprietario ha sul suo canale. /vocali transfer li
# sposta al nuovo proprietario. Niente «sposta» e «silenzia»: dal client
# scollegherebbe anche i moderatori, che /vocali kick protegge.
OWNER_PERMISSIONS = {"manage_channels": True}


async def permessi_proprietario(membro: discord.Member) -> dict[str, bool | None]:
    """I permessi del proprietario sul suo canale (VOC-017). Se il server gli vieta qualche azione, niente
    «Gestisci canali»: dal client la farebbe lo stesso. Nel dubbio (impostazioni illeggibili) si chiude."""
    try:
        vietate = await azioni_ruoli.leggi(membro.guild.id)
        ruoli = {r.id for r in membro.roles}
    except Exception:
        logger.exception("Divieti per ruolo non letti: il proprietario non riceve «Gestisci canali».")
        return {"manage_channels": None}
    if azioni_ruoli.puo_gestire_dal_client(vietate, ruoli):
        return dict(OWNER_PERMISSIONS)
    return {"manage_channels": None}


# SPEC.md §12.5: selezione piattaforma, SOLO informativa (nessun
# filtro di visibilità — decisione già presa in fase di progettazione,
# vedi il docstring del modulo). I custom_id sono fissi e la view è
# persistente (LIM-26): un canale vive ore, i bottoni devono funzionare
# anche dopo 5 minuti e dopo un riavvio del bot.
PLATFORM_CHOICES = (
    ("pc", "PC", "🖥️"),
    ("console", "Console", "🎮"),
    ("mobile", "Mobile", "📱"),
)


def _platform_roles(config) -> dict[str, int | None]:
    """Chiave della piattaforma -> id del ruolo configurato (None se manca)."""
    return {
        "pc": config.role_pc_id,
        "console": config.role_console_id,
        "mobile": config.role_mobile_id,
    }


class PlatformRoleView(BaseView):
    """
    Bottoni PC/Console/Mobile mostrati insieme alla notifica di
    creazione del canale (SPEC.md §12.4 + §12.5 insieme: la notifica
    esiste comunque, i bottoni compaiono solo se il server ha
    configurato almeno un ruolo piattaforma). Selezionare una
    piattaforma assegna QUEL ruolo e rimuove gli altri due — è un
    indicatore mutuamente esclusivo ("sto giocando da..."), non un
    filtro su cosa il membro può vedere o fare.

    View PERSISTENTE (timeout=None, custom_id fissi, bot.add_view() in
    setup()): i ruoli non stanno nella view ma si leggono dalla
    configurazione del server a ogni clic, così il bottone di un
    messaggio vecchio funziona anche dopo un riavvio. Con `config` la
    view mostra solo le piattaforme configurate (è quella che va nel
    messaggio); senza, le ha tutte e tre (è quella registrata
    all'avvio, che riceve i clic di ogni messaggio).
    """

    def __init__(self, config=None) -> None:
        super().__init__(timeout=None)
        for key, label, emoji in PLATFORM_CHOICES:
            if config is not None and _platform_roles(config).get(key) is None:
                continue
            self.add_item(self._make_button(key, label, emoji))

    def _make_button(self, key: str, label: str, emoji: str) -> discord.ui.Button:
        button = discord.ui.Button(
            label=label, emoji=emoji, style=discord.ButtonStyle.secondary,
            custom_id=f"iyokai_voice_temp_platform_{key}",
        )

        async def callback(interaction: discord.Interaction) -> None:
            if not isinstance(interaction.user, discord.Member):
                return
            guild = interaction.guild
            if guild is None:
                return

            roles_by_key = _platform_roles(await voice_temp_repo.get_config(guild.id))
            if roles_by_key[key] is None:
                await interaction.response.send_message(
                    await testo_per(interaction, "voicetemp_questa_piattaforma_non_piu_configurata"),
                    ephemeral=True,
                )
                return

            ruolo_scelto = guild.get_role(roles_by_key[key])
            if ruolo_scelto is None:
                await interaction.response.send_message(
                    await testo_per(interaction, "voicetemp_il_ruolo_configurato_per_questa"),
                    ephemeral=True,
                )
                return

            # SEC-4/SEC-17: assegnazione self-service, ricontrolla il
            # ruolo scelto — può aver preso permessi pericolosi dopo
            # /admin-vocali piattaforme.
            motivo_rifiuto = check_role_assignable(guild, ruolo_scelto, guild.me, self_service=True)
            if motivo_rifiuto is not None:
                await interaction.response.send_message(motivo_rifiuto, ephemeral=True)
                return

            altri_ruoli_id = {
                rid for rid in roles_by_key.values() if rid is not None and rid != ruolo_scelto.id
            }
            da_rimuovere = [
                r for r in interaction.user.roles if r.id in altri_ruoli_id
            ]
            try:
                if da_rimuovere:
                    await interaction.user.remove_roles(*da_rimuovere, reason=await motivo_registro(guild, "reg_voice_temp_cambio_piattaforma_vocale_temporaneo"))
                if ruolo_scelto not in interaction.user.roles:
                    await add_roles_se_libero(interaction.user, ruolo_scelto, reason=await motivo_registro(guild, "reg_voice_temp_selezione_piattaforma_vocale_temporaneo"))
            except (discord.Forbidden, discord.HTTPException):
                await interaction.response.send_message(
                    await testo_per(interaction, "voicetemp_non_ho_permessi_per_assegnare"),
                    ephemeral=True,
                )
                return

            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_piattaforma_impostata", mention=ruolo_scelto.mention), ephemeral=True
            )

        button.callback = callback
        return button


async def _registra(guild: discord.Guild, testo: str, config=None) -> None:
    """VOC-018: una riga nel canale di registro dei vocali, se il server ne ha scelto uno."""
    if config is None:
        config = await voice_temp_repo.get_config(guild.id)
    if config.canale_registro_id is None:
        return
    canale = guild.get_channel(config.canale_registro_id)
    if not isinstance(canale, discord.TextChannel):
        return
    try:
        await canale.send(testo[:2000], allowed_mentions=discord.AllowedMentions.none())
    except discord.HTTPException:
        logger.warning("Registro dei vocali non scritto nel canale %s", canale.id)


# Un blocco per server: due canali creati insieme non prendono lo stesso
# numero (scelta del numero, creazione e registrazione in fila).
_blocchi_numero = BlocchiDeboli()
_blocchi_utente = BlocchiDeboli()  # un clic alla volta per persona (tetto di un canale dal bottone)

# Un vocale nato dal bottone che resta vuoto viene tolto dopo questa attesa (scheduler: sopravvive al riavvio).
VOCALE_VUOTO_ACTION_TYPE = "voice_temp_vuoto"
ATTESA_VOCALE_VUOTO_SECONDI = 180


async def _create_temp_channel(
    guild: discord.Guild,
    owner: discord.Member,
    category: discord.CategoryChannel,
    config,
    limite_utenti: int = 0,
    scorta: bool = False,
) -> discord.VoiceChannel | None:
    """
    Crea il canale vocale temporaneo, lo registra nel repository, e
    lo restituisce. None se la creazione fallisce (permessi mancanti,
    categoria al cap configurato, o limite hard Discord di 50 canali)
    — il chiamante decide come comunicarlo, dato che i due punti di
    ingresso (evento vocale automatico, bottone manuale) rispondono
    in modo diverso.
    """
    if is_category_full(len(category.channels), config.category_cap):
        logger.info(
            "Categoria %s piena (cap effettivo raggiunto), vocale temporaneo per %s non creato",
            category.id,
            owner.id,
        )
        return None

    # VOC-015: il canale può nascere bloccato (lo apre il proprietario
    # con /vocali unlock); il proprietario entra comunque.
    everyone = discord.PermissionOverwrite(connect=False) if config.nasce_bloccato else discord.PermissionOverwrite()
    proprietario = discord.PermissionOverwrite(**await permessi_proprietario(owner))
    if config.nasce_bloccato:
        proprietario.update(connect=True)
    overwrites = {guild.default_role: everyone, owner: proprietario}
    extra: dict = {}
    generatore = guild.get_channel(config.generator_channel_id) if config.generator_channel_id else None
    if config.clona_generatore and isinstance(generatore, discord.VoiceChannel):
        # VOC-013: permessi, limite e qualità del generatore; il blocco e il proprietario
        # restano quelli di sopra.
        overwrites = {**generatore.overwrites, **overwrites}
        if guild.default_role in generatore.overwrites:
            # Il @everyone del generatore resta (un generatore privato dà vocali privati);
            # se nascono bloccati, in più «Connetti» negato.
            tutti = discord.PermissionOverwrite.from_pair(*generatore.overwrites[guild.default_role].pair())
            if config.nasce_bloccato:
                tutti.update(connect=False)
            overwrites[guild.default_role] = tutti
        extra = impostazioni_da_generatore(generatore.bitrate, generatore.user_limit, int(guild.bitrate_limit))
    if limite_utenti:
        extra["user_limit"] = limite_utenti
    async with _blocchi_numero.prendi(guild.id):
        numero = primo_numero_libero(await voice_temp_repo.numeri_usati(guild.id))
        try:
            channel = await category.create_voice_channel(
                name=nome_da_modello(
                    config.nome_modello, scorta_logic.NOME_NEL_MODELLO if scorta else owner.display_name, numero,
                    await lingua_risposta(guild.id, pubblica=True),
                ),
                overwrites=overwrites,
                reason=await motivo_registro(guild, "reg_voice_temp_vocale_temporaneo_per", owner=owner),
                **extra,
            )
        except (discord.Forbidden, discord.HTTPException):
            logger.warning(
                "Impossibile creare il vocale temporaneo per %s nel server %s",
                owner.id,
                guild.id,
            )
            return None

        await voice_temp_repo.register_channel(channel.id, guild.id, owner.id, numero)
    if config.nasce_bloccato:
        # Prima del blocco «Connetti» era ereditato: unlock lo rimette così.
        await voice_temp_repo.segna_bloccato(channel.id, None)

    if scorta:  # VOC-014: la stanza di scorta non ha ancora un proprietario: niente messaggi finché non la prende qualcuno
        return channel
    await _annuncia_canale(guild, owner, channel, config)

    return channel


async def _annuncia_canale(guild: discord.Guild, owner: discord.Member, channel: discord.VoiceChannel, config) -> None:
    """Il messaggio e il pannello nel canale appena preso da `owner` (creato o di scorta)."""
    # SPEC.md §12.4: notifica personale alla creazione del canale —
    # richiesta esplicitamente perché la modalità automatica sposta
    # l'utente in totale silenzio. Un canale vocale è Messageable
    # (ha una sua chat testuale), quindi il messaggio va dritto lì.
    lingua = await lingua_risposta(guild.id, pubblica=True)
    embed = discord.Embed(
        title=t("voice_temp_canale_vocale_creato", lingua),
        description=t("voice_temp_il_tuo_canale_e_pronto", lingua, mention=owner.mention, canale=channel.name),
        color=discord.Color.blurple(),
    )
    view = PlatformRoleView(config)
    try:
        if view.children:
            await channel.send(embed=embed, view=view)
        else:
            await channel.send(embed=embed)
        pannello = PannelloVocaleView(lingua)
        await channel.send(t("voice_temp_pannello_del_canale_lo_usa", lingua), view=pannello)  # VOC-009
        pannello.stop()  # i clic li riceve la vista registrata all'avvio
    except discord.HTTPException:
        logger.warning("Impossibile inviare la notifica di creazione nel canale %s", channel.id)
    # I clic li riceve la view registrata all'avvio (stessi custom_id):
    # questa, legata al singolo messaggio, si ferma subito, altrimenti
    # ne resterebbe una in memoria per ogni canale creato.
    view.stop()
    await _registra(guild, t("voicetemp_log_creato", lingua, utente=owner.mention, canale=channel.mention), config)


class CreateVoiceView(BaseView):
    """Persistente — stesso motivo di TicketPanelView (vedi cogs/tickets/tickets.py)."""

    def __init__(self, lingua: str = "it") -> None:
        super().__init__(timeout=None)
        self.create_voice.label = t("voicetemp_btn_crea", lingua)

    @discord.ui.button(
        style=discord.ButtonStyle.primary,
        emoji="🔊",
        custom_id=CREATE_VOICE_CUSTOM_ID,
    )
    async def create_voice(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        guild = interaction.guild
        if guild is None or not isinstance(interaction.user, discord.Member):
            return

        if not await db.is_module_active_for_guild(guild.id, MODULE_VOICE_TEMP):
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_vocali_temporanei_non_sono_attivi"),
                ephemeral=True,
            )
            return

        config = await voice_temp_repo.get_config(guild.id)
        if config.category_id is None:
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_il_sistema_non_ancora_configurato"),
                ephemeral=True,
            )
            return

        category = guild.get_channel(config.category_id)
        if not isinstance(category, discord.CategoryChannel):
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_la_categoria_configurata_non_esiste"),
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True)
        # Un solo canale per persona: due clic insieme non ne creano due.
        async with _blocchi_utente.prendi((guild.id, interaction.user.id)):
            for gia_id in await voice_temp_repo.canali_di(guild.id, interaction.user.id):
                esistente = guild.get_channel(gia_id)
                if esistente is None:
                    await voice_temp_repo.unregister_channel(gia_id)
                    continue
                await interaction.followup.send(
                    await testo_per(interaction, "voicetemp_hai_gia_un_canale", mention=esistente.mention),
                    ephemeral=True,
                )
                return
            channel = await _create_temp_channel(guild, interaction.user, category, config)
        if channel is None:
            await interaction.followup.send(
                await testo_per(interaction, "voicetemp_non_sono_riuscito_creare_il"),
                ephemeral=True,
            )
            return
        try:
            await scheduler.schedule(
                guild.id,
                interaction.user.id,
                VOCALE_VUOTO_ACTION_TYPE,
                in_seconds(ATTESA_VOCALE_VUOTO_SECONDI),
                {"channel_id": channel.id},
            )
        except Exception:
            logger.exception("Pulizia del vocale %s non pianificata.", channel.id)

        # Modalità MANUALE: nessuno spostamento forzato, a differenza
        # della modalità automatica — è esattamente la differenza tra
        # le due modalità richiesta in fase di progettazione.
        await interaction.followup.send(
            await testo_per(interaction, "voicetemp_canale_creato_entra_quando_vuoi", mention=channel.mention),
            ephemeral=True,
        )


async def _completa_azione(interaction: discord.Interaction, scritto: str) -> list[app_commands.Choice[str]]:
    """VOC-017: le azioni del proprietario che si possono togliere a un ruolo."""
    return [app_commands.Choice(name=a, value=a) for a in azioni_ruoli.AZIONI if scritto.lower() in a][:25]


# SC5-6: pausa tra due creazioni dallo stesso generatore per la stessa persona (entra/esci in ciclo).
PAUSA_GENERATORE_SECONDI = 10


class VoiceTempCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._ultime_creazioni: BoundedCache[tuple[int, int], float] = BoundedCache(max_size=5_000)

    async def _crea_dal_generatore(self, guild, member, category, config, limite_utenti: int = 0) -> None:
        """
        Entrata in un generatore: crea il vocale e ci sposta la persona. Dentro la pausa non si crea niente: se la
        persona ha già un suo vocale ci va, altrimenti resta nel generatore.
        """
        chiave = (guild.id, member.id)
        ora = time.monotonic()
        ultima = self._ultime_creazioni.get(chiave)
        if ultima is not None and ora - ultima < PAUSA_GENERATORE_SECONDI:
            for canale_id in await voice_temp_repo.canali_di(guild.id, member.id):
                suo = guild.get_channel(canale_id)
                if isinstance(suo, discord.VoiceChannel):
                    try:
                        await member.move_to(suo, reason=await motivo_registro(member, "reg_voice_temp_vocale_temporaneo_automatico"))
                    except (discord.Forbidden, discord.HTTPException):
                        logger.warning("Impossibile riportare %s nel suo vocale temporaneo.", member.id)
                    return
            return
        self._ultime_creazioni.set(chiave, ora)
        channel = await _create_temp_channel(guild, member, category, config, limite_utenti)
        if channel is not None:
            await self._sposta(member, channel)

    # ================================================================
    # Configurazione
    # ================================================================
    @comando_di_gruppo(
        "admin-vocali",
        nome="setup",
        descrizione="Configura il canale generatore e la categoria dei vocali temporanei.",
    )
    @app_commands.describe(
        generator="Il canale vocale che, se raggiunto, crea un vocale temporaneo",
        category="La categoria dove verranno creati i vocali temporanei",
    )
    async def voicetemp_setup(
        self,
        interaction: discord.Interaction,
        generator: discord.VoiceChannel,
        category: discord.CategoryChannel,
    ) -> None:
        if interaction.guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"),
                ephemeral=True,
            )
            return

        await voice_temp_repo.set_config(interaction.guild.id, generator.id, category.id)
        await interaction.response.send_message(
            await testo_per(interaction, "voicetemp_configurato_entrando_in_verra_creato", mention=generator.mention, name=category.name),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-vocali",
        nome="crea",
        descrizione="Crea la categoria e il canale generatore e configura tutto in un colpo.",
    )
    @app_commands.describe(nome_categoria="Nome della categoria nuova", nome_generatore="Nome del canale generatore nuovo")
    async def voicetemp_crea(
        self,
        interaction: discord.Interaction,
        nome_categoria: app_commands.Range[str, 1, 100] | None = None,
        nome_generatore: app_commands.Range[str, 1, 100] | None = None,
    ) -> None:
        """VOC-019: come /admin-vocali setup, ma i canali li crea il bot (serve «Gestisci canali»)."""
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(await testo_per(interaction, "guild_only_command"), ephemeral=True)
            return
        me = guild.me
        if me is None or not me.guild_permissions.manage_channels:
            await interaction.response.send_message(await testo_per(interaction, "voicetemp_crea_manca_permesso"), ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        try:
            lingua_srv = await lingua_risposta(guild.id, pubblica=True)  # i nomi dei canali li leggono tutti
            nome_categoria = nome_categoria or t("voicetemp_nome_categoria", lingua_srv)
            nome_generatore = nome_generatore or t("voicetemp_nome_generatore", lingua_srv)
            categoria = await guild.create_category(nome_categoria, reason=await motivo_registro(guild, "reg_voice_temp_vocali_temporanei_avvio_guidato_di", user=interaction.user))
            generatore = await categoria.create_voice_channel(nome_generatore, reason=await motivo_registro(guild, "reg_voice_temp_vocali_temporanei_canale_generatore"))
        except discord.HTTPException:
            await interaction.followup.send(await testo_per(interaction, "voicetemp_errore_discord"), ephemeral=True)
            return
        await voice_temp_repo.set_config(guild.id, generatore.id, categoria.id)
        await interaction.followup.send(
            await testo_per(interaction, "voicetemp_configurato_entrando_in_verra_creato", mention=generatore.mention, name=categoria.name),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-vocali",
        nome="generatore",
        descrizione="Altri canali generatori con regole proprie.",
    )
    @app_commands.describe(
        azione="Cosa fare",
        canale="Il generatore",
        categoria="Dove nascono i canali",
        nome="Modello del nome ({utente}, {numero})",
        limite="Limite di utenti (0 = nessuno)",
    )
    @app_commands.choices(
        azione=[
            app_commands.Choice(name="Aggiungi", value="aggiungi"),
            app_commands.Choice(name="Togli", value="rimuovi"),
            app_commands.Choice(name="Elenco", value="elenco"),
        ]
    )
    async def voicetemp_generatore(
        self,
        interaction: discord.Interaction,
        azione: str,
        canale: discord.VoiceChannel | None = None,
        categoria: discord.CategoryChannel | None = None,
        nome: app_commands.Range[str, 1, MAX_MODELLO_NOME] | None = None,
        limite: app_commands.Range[int, 0, 99] = 0,
    ) -> None:
        """#127 VOC-016."""
        if interaction.guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return
        guild_id = interaction.guild.id
        if azione == "elenco":
            altri = await voice_temp_repo.lista_generatori(guild_id)
            righe = [
                f"<#{g.channel_id}> → <#{g.category_id}>"
                f" · nome: {discord.utils.escape_markdown(g.nome_modello or 'come il server')}"
                f" · limite: {g.limite_utenti or 'nessuno'}"
                for g in altri
            ]
            await interaction.response.send_message(
                "\n".join(righe) if righe else await testo_per(interaction, "voicetemp_nessun_generatore_in_piu_solo"),
                ephemeral=True,
            )
            return
        if canale is None:
            await interaction.response.send_message(await testo_per(interaction, "voicetemp_scegli_il_canale_generatore"), ephemeral=True)
            return
        if azione == "rimuovi":
            tolto = await voice_temp_repo.rimuovi_generatore(guild_id, canale.id)
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_generatore_tolto") if tolto else await testo_per(interaction, "voicetemp_quel_canale_non_era_un"), ephemeral=True
            )
            return
        config = await voice_temp_repo.get_config(guild_id)
        if config.category_id is None:
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_configura_prima_generatore_categoria_con"), ephemeral=True
            )
            return
        if categoria is None:
            await interaction.response.send_message(await testo_per(interaction, "voicetemp_scegli_la_categoria_dei_nuovi"), ephemeral=True)
            return
        if canale.id == config.generator_channel_id:
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_quello_gia_il_generatore_principale"), ephemeral=True
            )
            return
        if nome is not None and (errore := errore_modello_nome(nome, await lingua_interazione(interaction))):
            await interaction.response.send_message(errore, ephemeral=True)
            return
        if not await voice_temp_repo.aggiungi_generatore(
            guild_id, canale.id, categoria.id, nome, limite, GENERATORI_EXTRA_MAX
        ):
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_hai_gia_generatori_in_piu", v1=GENERATORI_EXTRA_MAX), ephemeral=True
            )
            return
        await interaction.response.send_message(
            await testo_per(interaction, "voicetemp_fatto_entrando_in_nasce_un", mention=canale.mention, name=categoria.name), ephemeral=True
        )

    @comando_di_gruppo(
        "admin-vocali",
        nome="panel",
        descrizione="Pubblica il pannello per la creazione manuale di un vocale.",
    )
    async def voicetemp_panel(self, interaction: discord.Interaction) -> None:
        if interaction.guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return
        config = await voice_temp_repo.get_config(interaction.guild.id)
        embed = discord.Embed(
            title=config.pannello_titolo or await testo_per(interaction, "voicetemp_pannello_titolo", pubblica=True),
            description=config.pannello_testo or await testo_per(interaction, "voicetemp_pannello_testo", pubblica=True),
            color=(
                discord.Color(config.pannello_colore)
                if config.pannello_colore is not None
                else discord.Color.blurple()
            ),
        )
        await interaction.response.send_message(embed=embed, view=CreateVoiceView(await lingua_interazione(interaction, pubblica=True)))

    @comando_di_gruppo(
        "admin-vocali",
        nome="cap",
        descrizione="Imposta il numero massimo di vocali temporanei per categoria.",
    )
    @app_commands.describe(
        cap="Canali massimi nella categoria (max 50, limite di Discord). Vuoto: nessun limite."
    )
    async def voicetemp_cap(
        self,
        interaction: discord.Interaction,
        cap: app_commands.Range[int, 1, 50] | None = None,
    ) -> None:
        if interaction.guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return

        config = await voice_temp_repo.get_config(interaction.guild.id)
        if config.category_id is None:
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_configura_prima_generatore_categoria_con"),
                ephemeral=True,
            )
            return

        await voice_temp_repo.set_category_cap(interaction.guild.id, cap)
        testo = (
            await testo_per(interaction, "voicetemp_cap_massimo", cap=cap) if cap is not None
            else await testo_per(interaction, "voicetemp_cap_nessun_limite")
        )
        await interaction.response.send_message(
            await testo_per(interaction, "voice_temp_cap_per_categoria_impostato", limite=testo), ephemeral=True
        )

    @comando_di_gruppo(
        "admin-vocali",
        nome="piattaforme",
        descrizione="Configura i ruoli informativi PC/Console/Mobile per i vocali temporanei.",
    )
    @app_commands.describe(
        pc="Ruolo per chi gioca da PC (facoltativo)",
        console="Ruolo per chi gioca da Console (facoltativo)",
        mobile="Ruolo per chi gioca da Mobile (facoltativo)",
    )
    async def voicetemp_platform_setup(
        self,
        interaction: discord.Interaction,
        pc: discord.Role | None = None,
        console: discord.Role | None = None,
        mobile: discord.Role | None = None,
    ) -> None:
        if interaction.guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return

        config = await voice_temp_repo.get_config(interaction.guild.id)
        if config.category_id is None:
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_configura_prima_generatore_categoria_con"),
                ephemeral=True,
            )
            return

        if not isinstance(interaction.user, discord.Member):
            return

        for ruolo in (pc, console, mobile):
            if ruolo is None:
                continue
            motivo_rifiuto = check_role_assignable(
                interaction.guild, ruolo, interaction.user, self_service=True
            )
            if motivo_rifiuto is not None:
                await interaction.response.send_message(motivo_rifiuto, ephemeral=True)
                return

        await voice_temp_repo.set_platform_roles(
            interaction.guild.id,
            role_pc_id=pc.id if pc else None,
            role_console_id=console.id if console else None,
            role_mobile_id=mobile.id if mobile else None,
        )
        await interaction.response.send_message(
            await testo_per(interaction, "voicetemp_ruoli_piattaforma_aggiornati_sono_purame"),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-vocali",
        nome="opzioni",
        descrizione="Nome dei nuovi canali, blocco, registro, copia, pannello.",
    )
    @app_commands.describe(
        nome="Modello del nome: {utente} e {numero} (es. Stanza {numero}). Vuoto: com'è ora",
        chiusi="I nuovi canali nascono bloccati: li apre il proprietario con /vocali unlock",
        registro="Canale dove scrivere le azioni sui vocali (creazione, blocco, espulsioni…)",
        predefiniti="Torna ai valori di partenza",
        copia_generatore="Copia permessi, limite e qualità del generatore",
        pannello_titolo="Titolo del pannello",
        pannello_testo="Testo del pannello",
        pannello_colore="Colore esadecimale (5865F2)",
        azione="Un'azione del proprietario da togliere o rendere a un ruolo (con «ruolo»)",
        ruolo="Il ruolo a cui togliere o rendere l'azione",
        consenti="Sì = il ruolo può di nuovo fare l'azione; No = non può (di base)",
        scorta="Sì = tiene sempre una stanza vuota pronta nella categoria (entro il tetto)",
    )
    @app_commands.autocomplete(azione=_completa_azione)
    async def voicetemp_opzioni(
        self,
        interaction: discord.Interaction,
        nome: app_commands.Range[str, 1, MAX_MODELLO_NOME] | None = None,
        chiusi: bool | None = None,
        registro: discord.TextChannel | None = None,
        predefiniti: bool = False,
        copia_generatore: bool | None = None,
        pannello_titolo: app_commands.Range[str, 1, MAX_PANNELLO_TITOLO] | None = None,
        pannello_testo: app_commands.Range[str, 1, MAX_PANNELLO_TESTO] | None = None,
        pannello_colore: app_commands.Range[str, 3, 7] | None = None,
        azione: app_commands.Range[str, 1, 20] | None = None,
        ruolo: discord.Role | None = None,
        consenti: bool = False,
        scorta: bool | None = None,
    ) -> None:
        """#127 VOC-010, 011, 012, 013, 015, 018, 017."""
        if interaction.guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return
        config = await voice_temp_repo.get_config(interaction.guild.id)
        if config.category_id is None:
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_configura_prima_generatore_categoria_con"),
                ephemeral=True,
            )
            return
        if azione is not None or ruolo is not None:  # VOC-017
            if azione is None or ruolo is None:
                await interaction.response.send_message(await testo_per(interaction, "voicetemp_azione_serve_ruolo"), ephemeral=True)
                return
            try:
                await azioni_ruoli.imposta(interaction.guild.id, azione, ruolo.id, consenti, interaction.user.id)
            except azioni_ruoli.AzioneNonValida as errore:
                await interaction.response.send_message(await testo_per(interaction, str(errore)), ephemeral=True)
                return
            await interaction.response.send_message(
                await testo_per(
                    interaction, "voicetemp_azione_ruolo_salvata", azione=azione, ruolo=ruolo.mention,
                    stato=await testo_per(interaction, "voicetemp_azione_puo" if consenti else "voicetemp_azione_non_puo"),
                ),
                ephemeral=True, allowed_mentions=discord.AllowedMentions.none(),
            )
            return
        if nome is not None and (errore := errore_modello_nome(nome, await lingua_interazione(interaction))):
            await interaction.response.send_message(errore, ephemeral=True)
            return
        colore = config.pannello_colore
        if pannello_colore is not None:
            colore = colore_da_testo(pannello_colore)
            if colore is None:
                await interaction.response.send_message(
                    await testo_per(interaction, "voicetemp_il_colore_va_scritto_in"), ephemeral=True
                )
                return
        modello = None if predefiniti else (nome or config.nome_modello)
        canale_registro = None if predefiniti else (registro.id if registro else config.canale_registro_id)
        bloccati = config.nasce_bloccato if chiusi is None else chiusi
        await voice_temp_repo.set_opzioni(interaction.guild.id, modello, bloccati, canale_registro)
        clona = config.clona_generatore if copia_generatore is None else copia_generatore
        titolo = pannello_titolo or config.pannello_titolo
        testo = pannello_testo or config.pannello_testo
        if predefiniti:
            clona, titolo, testo, colore = False, None, None, None
        await voice_temp_repo.set_aspetto(interaction.guild.id, titolo, testo, colore, clona)
        if scorta is not None:  # VOC-014
            await scorta_logic.imposta(db, interaction.guild.id, scorta, interaction.user.id)
            if scorta:
                await self._assicura_scorta(interaction.guild)
        await interaction.response.send_message(
            await testo_per(
                interaction, "voice_temp_nome_dei_nuovi_canali_nascono",
                nome=discord.utils.escape_markdown(modello or "Canale di {utente}"),
                bloccati=await testo_per(interaction, "voicetemp_si" if bloccati else "voicetemp_no"),
                clona=await testo_per(interaction, "voicetemp_si" if clona else "voicetemp_no"),
                registro=f"<#{canale_registro}>" if canale_registro else await testo_per(interaction, "voicetemp_nessuno"),
                pannello=await testo_per(
                    interaction, "voicetemp_pannello_personalizzato" if (titolo or testo or colore is not None) else "voicetemp_pannello_di_serie"
                ),
            ),
            ephemeral=True,
        )

    # ================================================================
    # Gestione del proprio canale
    # ================================================================
    async def _get_managed_channel_or_reply(
        self, interaction: discord.Interaction, azione: str | None = None
    ) -> discord.VoiceChannel | None:
        if not isinstance(interaction.user, discord.Member) or interaction.user.voice is None:
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_devi_essere_connesso_al_tuo"),
                ephemeral=True,
            )
            return None

        channel = interaction.user.voice.channel
        owner_id = await voice_temp_repo.get_owner(channel.id)
        if owner_id is None:
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_questo_non_un_canale_vocale"),
                ephemeral=True,
            )
            return None

        actor_has_manage_channels = interaction.user.guild_permissions.manage_channels
        if not can_manage_voice_channel(interaction.user.id, owner_id, actor_has_manage_channels):
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_solo_il_proprietario_del_canale"),
                ephemeral=True,
            )
            return None

        # VOC-017: il server può togliere certe azioni ad alcuni ruoli (mai a chi gestisce i canali).
        if azione is not None and not actor_has_manage_channels:
            vietate = await azioni_ruoli.leggi(interaction.guild.id)
            if not azioni_ruoli.azione_permessa(vietate, azione, {r.id for r in interaction.user.roles}):
                await interaction.response.send_message(
                    await testo_per(interaction, "voicetemp_azione_non_consentita"), ephemeral=True
                )
                return None

        return channel

    @comando_di_gruppo("vocali", nome="rename", descrizione="Rinomina il tuo canale vocale.")
    @app_commands.describe(name="Il nuovo nome del canale")
    async def rename(
        self,
        interaction: discord.Interaction,
        name: app_commands.Range[str, 1, MAX_CHANNEL_NAME_LENGTH],
    ) -> None:
        channel = await self._get_managed_channel_or_reply(interaction, "rename")
        if channel is None:
            return

        # SC5-6: il nome passa dal filtro delle parole vietate e degli inviti del server.
        pulito = pulisci_nome_ruolo(name)
        if pulito is None or contiene_invito(pulito) or trova(pulito, (await filtro_del_server(interaction.guild.id))[0]) is not None:
            await interaction.response.send_message(await testo_per(interaction, "voicetemp_nome_non_ammesso"), ephemeral=True)
            return
        name = pulito[:MAX_CHANNEL_NAME_LENGTH]

        # Discord permette 2 rinomine ogni 10 minuti per canale (LIM-3):
        # alla terza si risponde subito, senza restare in attesa.
        attesa = rename_tracker.seconds_until_allowed(channel.id)
        if attesa > 0:
            await interaction.response.send_message(
                rename_limit_message(attesa), ephemeral=True
            )
            return

        await interaction.response.defer()
        try:
            await rename_channel(
                channel, name, reason=await motivo_registro(interaction.guild, "reg_voice_temp_vocale_rinominato_da", user=interaction.user)
            )
        except RenameRateLimited as limite:
            await interaction.followup.send(
                rename_limit_message(limite.retry_after), ephemeral=True
            )
            return
        except discord.HTTPException:
            await interaction.followup.send(
                await testo_per(interaction, "voicetemp_non_sono_riuscito_rinominare_il"),
                ephemeral=True,
            )
            return

        await interaction.followup.send(
            await testo_per(interaction, "voicetemp_canale_rinominato_in", pubblica=True, name=name),
            allowed_mentions=discord.AllowedMentions.none(),
        )

    @comando_di_gruppo("vocali", nome="limit", descrizione="Imposta il limite di utenti del canale.")
    @app_commands.describe(limit="Numero massimo di utenti (0 per nessun limite)")
    async def limit(
        self, interaction: discord.Interaction, limit: app_commands.Range[int, 0, 99]
    ) -> None:
        channel = await self._get_managed_channel_or_reply(interaction, "limit")
        if channel is None:
            return
        try:
            await channel.edit(user_limit=limit)
        except discord.HTTPException:
            await interaction.response.send_message(await testo_per(interaction, "voicetemp_errore_discord"), ephemeral=True)
            return
        testo = (
            await testo_guild(interaction.guild, "voicetemp_nessun_limite") if limit == 0
            else await testo_guild(interaction.guild, "voicetemp_n_utenti", limit=limit)
        )
        await interaction.response.send_message(await testo_guild(interaction.guild, "voice_temp_limite_impostato", limite=testo))

    @comando_di_gruppo("vocali", nome="lock", descrizione="Blocca il canale (nessun nuovo ingresso).")
    async def lock(self, interaction: discord.Interaction) -> None:
        channel = await self._get_managed_channel_or_reply(interaction, "lock")
        if channel is None:
            return
        try:
            # Si cambia solo "Connetti": gli altri permessi di @everyone
            # su questo canale restano com'erano.
            overwrite = channel.overwrites_for(interaction.guild.default_role)
            # Il valore di prima va nel database (solo al primo lock):
            # unlock lo ripristina anche dopo un riavvio del bot.
            await voice_temp_repo.segna_bloccato(channel.id, overwrite.connect)
            overwrite.update(connect=False)
            await channel.set_permissions(
                interaction.guild.default_role, overwrite=overwrite
            )
        except discord.HTTPException:
            await interaction.response.send_message(await testo_per(interaction, "voicetemp_errore_discord"), ephemeral=True)
            return
        await interaction.response.send_message(await testo_per(interaction, "voicetemp_canale_bloccato", pubblica=True))
        await _registra(interaction.guild, await testo_guild(interaction.guild, "voicetemp_log_bloccato", utente=interaction.user.mention, canale=channel.mention))

    @comando_di_gruppo("vocali", nome="unlock", descrizione="Sblocca il canale.")
    async def unlock(self, interaction: discord.Interaction) -> None:
        channel = await self._get_managed_channel_or_reply(interaction, "unlock")
        if channel is None:
            return
        try:
            overwrite = channel.overwrites_for(interaction.guild.default_role)
            era_bloccato, prima = await voice_temp_repo.togli_blocco(channel.id)
            overwrite.update(connect=prima)
            await channel.set_permissions(
                interaction.guild.default_role,
                overwrite=None if overwrite.is_empty() else overwrite,
            )
        except discord.HTTPException:
            # Il canale resta com'era: se era bloccato si rimette il
            # ricordo di prima; se non lo era, non lo si segna bloccato
            # (un lock dopo deve salvare il valore vero).
            if era_bloccato:
                await voice_temp_repo.segna_bloccato(channel.id, prima)
            await interaction.response.send_message(await testo_per(interaction, "voicetemp_errore_discord"), ephemeral=True)
            return
        await interaction.response.send_message(await testo_per(interaction, "voicetemp_canale_sbloccato", pubblica=True))
        await _registra(interaction.guild, await testo_guild(interaction.guild, "voicetemp_log_sbloccato", utente=interaction.user.mention, canale=channel.mention))

    @staticmethod
    def _puo_espellere(
        interaction: discord.Interaction, member: discord.Member, lingua: str = "it"
    ) -> tuple[bool, str]:
        """
        Gerarchia dei ruoli (stessa regola della moderazione) più una
        protezione per amministratori e moderatori: chi non è staff non
        può espellerli dal proprio canale, qualunque sia il suo ruolo.
        """
        guild = interaction.guild
        autore = interaction.user
        permesso, motivo = can_moderate(
            actor_from_member(autore),
            actor_from_member(member),
            bot_top_role_position=guild.me.top_role.position,
            lingua=lingua,
        )
        if not permesso:
            return False, motivo
        e_staff = autore.guild_permissions.manage_channels
        perm = member.guild_permissions
        if not e_staff and (
            perm.administrator or perm.moderate_members or perm.kick_members or perm.ban_members
        ):
            return False, t("voicetemp_non_espellere_admin", lingua)
        return True, ""

    @comando_di_gruppo("vocali", nome="kick", descrizione="Espelli un utente dal tuo canale.")
    @app_commands.describe(member="L'utente da espellere dal canale")
    async def kick(self, interaction: discord.Interaction, member: discord.Member) -> None:
        channel = await self._get_managed_channel_or_reply(interaction, "kick")
        if channel is None:
            return
        if member.voice is None or member.voice.channel is None or member.voice.channel.id != channel.id:
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_non_nel_canale_non_nessuno", mention=member.mention),
                ephemeral=True,
            )
            return
        permesso, motivo = self._puo_espellere(interaction, member, await lingua_interazione(interaction))
        if not permesso:
            await interaction.response.send_message(motivo, ephemeral=True)
            return
        try:
            await member.move_to(None, reason=await motivo_registro(interaction.guild, "reg_voice_temp_espulso_dal_proprietario_del_canale"))
        except discord.HTTPException:
            await interaction.response.send_message(await testo_per(interaction, "voicetemp_errore_discord"), ephemeral=True)
            return
        await interaction.response.send_message(await testo_per(interaction, "voicetemp_espulso_dal_canale", pubblica=True, mention=member.mention))
        await _registra(
            interaction.guild,
            await testo_guild(interaction.guild, "voicetemp_log_espulso", utente=interaction.user.mention, membro=member.mention, canale=channel.mention),
        )

    async def _assegna_proprieta(
        self,
        interaction: discord.Interaction,
        channel: discord.VoiceChannel,
        member: discord.Member,
        vecchio_id: int | None,
    ) -> bool:
        """Passa la proprietà a `member`. False (dopo aver risposto) se Discord rifiuta."""
        # Prima il database, in modo atomico (due richieste insieme: vince una sola),
        # poi i permessi su Discord; se Discord rifiuta la proprietà torna com'era.
        if not await voice_temp_repo.cambia_proprietario(channel.id, vecchio_id, member.id):
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_il_canale_ha_gia_cambiato"), ephemeral=True
            )
            return False
        try:
            await channel.set_permissions(
                member, reason=await motivo_registro(interaction.guild, "reg_voice_temp_nuovo_proprietario_del_vocale_temporaneo"), **await permessi_proprietario(member)
            )
        except discord.HTTPException:
            await voice_temp_repo.cambia_proprietario(channel.id, member.id, vecchio_id)
            await interaction.response.send_message(await testo_per(interaction, "voicetemp_errore_discord"), ephemeral=True)
            return False

        # Al vecchio proprietario i permessi vanno tolti. Se è uscito
        # dal server non c'è più niente da togliere.
        vecchio = interaction.guild.get_member(vecchio_id)
        if vecchio is not None:
            try:
                await channel.set_permissions(
                    vecchio, overwrite=None, reason=await motivo_registro(interaction.guild, "reg_voice_temp_non_piu_il_proprietario_del")
                )
            except discord.HTTPException:
                logger.warning(
                    "Permessi del vecchio proprietario %s non tolti dal canale %s",
                    vecchio_id,
                    channel.id,
                )
        return True

    @comando_di_gruppo("vocali", nome="claim", descrizione="Prendi il canale se il proprietario non c'è più.")
    async def claim(self, interaction: discord.Interaction) -> None:
        """VOC-001: il proprietario è uscito ma il canale resta (altri dentro): si può rilevare."""
        if not isinstance(interaction.user, discord.Member) or interaction.user.voice is None:
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_devi_essere_connesso_un_canale"),
                ephemeral=True,
            )
            return
        channel = interaction.user.voice.channel
        vecchio_id = await voice_temp_repo.get_owner(channel.id)
        if vecchio_id is None:
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_questo_non_un_canale_vocale"), ephemeral=True
            )
            return
        if vecchio_id == interaction.user.id:
            await interaction.response.send_message(await testo_per(interaction, "voicetemp_sei_gia_il_proprietario_del"), ephemeral=True)
            return
        if any(m.id == vecchio_id for m in channel.members):
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_il_proprietario_ancora_nel_canale"),
                ephemeral=True,
            )
            return
        if not await self._assegna_proprieta(interaction, channel, interaction.user, vecchio_id):
            return
        await interaction.response.send_message(
            await testo_per(interaction, "voicetemp_il_nuovo_proprietario_del_canale", pubblica=True, mention=interaction.user.mention),
            allowed_mentions=discord.AllowedMentions.none(),
        )
        await _registra(interaction.guild, await testo_guild(interaction.guild, "voicetemp_log_preso", utente=interaction.user.mention, canale=channel.mention))

    @comando_di_gruppo("vocali", nome="permit", descrizione="Permetti a un utente o a un ruolo di entrare anche se il canale è bloccato.")
    @app_commands.describe(member="L'utente o il ruolo da ammettere")
    async def permit(self, interaction: discord.Interaction, member: discord.Member | discord.Role) -> None:
        # VOC-002: anche un ruolo intero (mai @everyone: per aprire a tutti c'è /vocali unlock).
        channel = await self._get_managed_channel_or_reply(interaction, "permit")
        if channel is None:
            return
        if isinstance(member, discord.Role) and member.is_default():
            await interaction.response.send_message(await testo_per(interaction, "voicetemp_ruolo_everyone"), ephemeral=True)
            return
        try:
            overwrite = channel.overwrites_for(member)
            overwrite.update(connect=True, view_channel=True)
            await channel.set_permissions(member, overwrite=overwrite, reason=await motivo_registro(interaction.guild, "reg_voice_temp_ammesso_dal_proprietario_del_vocale"))
        except discord.HTTPException:
            await interaction.response.send_message(await testo_per(interaction, "voicetemp_errore_discord"), ephemeral=True)
            return
        await interaction.response.send_message(
            await testo_per(interaction, "voicetemp_puo_entrare_nel_canale", pubblica=True, mention=member.mention), allowed_mentions=discord.AllowedMentions.none()
        )

    @staticmethod
    def _ruolo_vietabile(interaction: discord.Interaction, ruolo: discord.Role) -> bool:
        """VOC-003: un ruolo dello staff o più alto di quello di chi lo vieta non si può escludere (gerarchia)."""
        autore = interaction.user
        perm = ruolo.permissions
        if ruolo.is_default() or perm.administrator or perm.manage_channels or perm.move_members:
            return False
        return autore.id == interaction.guild.owner_id or ruolo < autore.top_role

    @comando_di_gruppo("vocali", nome="deny", descrizione="Vieta a un utente o a un ruolo di entrare nel canale.")
    @app_commands.describe(member="L'utente o il ruolo da escludere")
    async def deny(self, interaction: discord.Interaction, member: discord.Member | discord.Role) -> None:
        # VOC-003: nega «Connetti» (e scollega chi è dentro): chi è escluso non può rientrare.
        channel = await self._get_managed_channel_or_reply(interaction, "deny")
        if channel is None:
            return
        if isinstance(member, discord.Role):
            if not self._ruolo_vietabile(interaction, member):
                await interaction.response.send_message(await testo_per(interaction, "voicetemp_ruolo_non_vietabile"), ephemeral=True)
                return
        elif member.id == interaction.user.id or member.id == await voice_temp_repo.get_owner(channel.id):
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_non_puoi_vietare_accesso_al"), ephemeral=True
            )
            return
        else:
            permesso, motivo = self._puo_espellere(interaction, member, await lingua_interazione(interaction))
            if not permesso:
                await interaction.response.send_message(motivo, ephemeral=True)
                return
        await interaction.response.defer()  # uno spostamento per ogni membro del ruolo: può superare i 3 secondi
        lingua = await lingua_interazione(interaction)
        try:
            overwrite = channel.overwrites_for(member)
            overwrite.update(connect=False)
            await channel.set_permissions(member, overwrite=overwrite, reason=await motivo_registro(interaction.guild, "reg_voice_temp_escluso_dal_proprietario_del_vocale"))
            dentro = member.members if isinstance(member, discord.Role) else [member]
            for m in dentro:
                if m.voice is None or m.voice.channel is None or m.voice.channel.id != channel.id or m.id == interaction.user.id:
                    continue
                # Come /vocali kick: moderatori e admin del ruolo non si scollegano.
                if isinstance(member, discord.Role) and not self._puo_espellere(interaction, m, lingua)[0]:
                    continue
                await m.move_to(None, reason=await motivo_registro(interaction.guild, "reg_voice_temp_escluso_dal_proprietario_del_canale"))
        except discord.HTTPException:
            await interaction.followup.send(await testo_per(interaction, "voicetemp_errore_discord"), ephemeral=True)
            return
        await interaction.followup.send(
            await testo_per(interaction, "voicetemp_non_puo_piu_entrare_nel", pubblica=True, mention=member.mention), allowed_mentions=discord.AllowedMentions.none()
        )
        await _registra(
            interaction.guild,
            await testo_guild(interaction.guild, "voicetemp_log_escluso", utente=interaction.user.mention, membro=member.mention, canale=channel.mention),
        )

    @comando_di_gruppo("vocali", nome="bitrate", descrizione="Imposta la qualità audio del canale (kbps).")
    @app_commands.describe(kbps="Qualità in kbps (8-384, dipende dal livello del server)")
    async def bitrate(
        self, interaction: discord.Interaction, kbps: app_commands.Range[int, 8, 384]
    ) -> None:
        channel = await self._get_managed_channel_or_reply(interaction, "bitrate")
        if channel is None:
            return
        massimo = interaction.guild.bitrate_limit // 1000
        if kbps > massimo:
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_questo_server_arriva_al_massimo", v1=int(massimo)), ephemeral=True
            )
            return
        try:
            await channel.edit(bitrate=kbps * 1000)
        except discord.HTTPException:
            await interaction.response.send_message(await testo_per(interaction, "voicetemp_errore_discord"), ephemeral=True)
            return
        await interaction.response.send_message(await testo_per(interaction, "voicetemp_qualita_audio_impostata_kbps", pubblica=True, kbps=kbps))

    @comando_di_gruppo("vocali", nome="nascondi", descrizione="Nascondi o mostra il canale a chi non è dentro.")
    @app_commands.describe(nascosto="Sì per nasconderlo, no per mostrarlo di nuovo")
    async def nascondi(self, interaction: discord.Interaction, nascosto: bool) -> None:
        channel = await self._get_managed_channel_or_reply(interaction, "nascondi")
        if channel is None:
            return
        await interaction.response.defer()  # un set_permissions per ogni presente: più di 3 secondi
        try:
            if nascosto:
                # Chi deve continuare a vedere il canale riceve un permesso esplicito PRIMA
                # che @everyone lo perda: proprietario, chi è dentro e il bot (che deve poterlo eliminare).
                proprietario = interaction.guild.get_member(await voice_temp_repo.get_owner(channel.id) or 0)
                for chi in {m.id: m for m in [*channel.members, proprietario, interaction.guild.me] if m}.values():
                    ow = channel.overwrites_for(chi)
                    ow.update(view_channel=True, connect=True)
                    await channel.set_permissions(chi, overwrite=ow, reason=await motivo_registro(interaction.guild, "reg_voice_temp_vocale_nascosto"))
            overwrite = channel.overwrites_for(interaction.guild.default_role)
            overwrite.update(view_channel=False if nascosto else None)
            await channel.set_permissions(
                interaction.guild.default_role,
                overwrite=None if overwrite.is_empty() else overwrite,
            )
        except discord.HTTPException:
            await interaction.followup.send(await testo_per(interaction, "voicetemp_errore_discord"), ephemeral=True)
            return
        await interaction.followup.send(await testo_per(interaction, "voicetemp_canale_nascosto", pubblica=True) if nascosto else await testo_per(interaction, "voicetemp_canale_di_nuovo_visibile", pubblica=True))

    @comando_di_gruppo("vocali", nome="invita", descrizione="Manda a un utente un invito al tuo canale.")
    @app_commands.describe(member="L'utente da invitare (può entrare anche se il canale è bloccato)")
    async def invita(self, interaction: discord.Interaction, member: discord.Member) -> None:
        """VOC-007: invito monouso di un giorno, in DM; ammette anche l'utente come /vocali permit."""
        channel = await self._get_managed_channel_or_reply(interaction, "invita")
        if channel is None:
            return
        if member.bot:
            await interaction.response.send_message(await testo_per(interaction, "voicetemp_non_puoi_invitare_un_bot"), ephemeral=True)
            return
        # L'invito vale per il server: il bot lo crea solo per chi potrebbe
        # crearlo da sé, altrimenti aggirerebbe il permesso «Crea invito».
        if not channel.permissions_for(interaction.user).create_instant_invite:
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_non_hai_il_permesso_di"),
                ephemeral=True,
            )
            return
        await interaction.response.defer(ephemeral=True)  # permesso, invito e DM: tre chiamate
        try:
            overwrite = channel.overwrites_for(member)
            overwrite.update(connect=True, view_channel=True)
            await channel.set_permissions(member, overwrite=overwrite, reason=await motivo_registro(interaction.guild, "reg_voice_temp_invitato_dal_proprietario_del_vocale"))
            invito = await channel.create_invite(
                max_age=86_400, max_uses=1, unique=True, reason=await motivo_registro(interaction.guild, "reg_voice_temp_invito_al_vocale_temporaneo")
            )
        except discord.HTTPException:
            await interaction.followup.send(await testo_per(interaction, "voicetemp_errore_discord"), ephemeral=True)
            return
        try:
            await member.send(
                t(
                    "voicetemp_invito_dm", await lingua_risposta(interaction.guild.id, member.id),
                    nome=interaction.user.display_name, canale=channel.name, server=interaction.guild.name, url=invito.url,
                )[:2000]
            )
        except discord.HTTPException:
            await interaction.followup.send(
                await testo_per(interaction, "voicetemp_non_riceve_dm_mandagli_tu", mention=member.mention, url=invito.url),
                ephemeral=True,
                allowed_mentions=discord.AllowedMentions.none(),
            )
            return
        await interaction.followup.send(
            await testo_per(interaction, "voicetemp_invito_mandato_in_dm", mention=member.mention),
            ephemeral=True,
            allowed_mentions=discord.AllowedMentions.none(),
        )

    @comando_di_gruppo("vocali", nome="stato", descrizione="Scrivi cosa state facendo nel canale (vuoto: toglie).")
    @app_commands.describe(testo="Lo stato del canale, fino a 500 caratteri")
    async def stato(
        self,
        interaction: discord.Interaction,
        testo: app_commands.Range[str, 1, 500] | None = None,
    ) -> None:
        """VOC-008: lo stato del canale vocale di Discord (sotto il nome)."""
        channel = await self._get_managed_channel_or_reply(interaction, "stato")
        if channel is None:
            return
        try:
            await channel.edit(status=testo)
        except discord.HTTPException:
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_non_sono_riuscito_cambiare_lo"),
                ephemeral=True,
            )
            return
        await interaction.response.send_message(await testo_per(interaction, "voicetemp_stato_aggiornato") if testo else await testo_per(interaction, "voicetemp_stato_tolto"), ephemeral=True)

    @comando_di_gruppo("vocali", nome="transfer", descrizione="Trasferisci la proprietà del canale.")
    @app_commands.describe(member="Il nuovo proprietario del canale")
    async def transfer(self, interaction: discord.Interaction, member: discord.Member) -> None:
        channel = await self._get_managed_channel_or_reply(interaction, "transfer")
        if channel is None:
            return
        if member.bot:
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_non_puoi_trasferire_il_canale"), ephemeral=True
            )
            return
        if member.voice is None or member.voice.channel is None or member.voice.channel.id != channel.id:
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_non_nel_canale_puoi_trasferirlo", mention=member.mention),
                ephemeral=True,
            )
            return
        vecchio_id = await voice_temp_repo.get_owner(channel.id)
        if member.id == vecchio_id:
            await interaction.response.send_message(
                await testo_per(interaction, "voicetemp_gia_il_proprietario_del_canale", mention=member.mention), ephemeral=True
            )
            return

        if not await self._assegna_proprieta(interaction, channel, member, vecchio_id):
            return

        await interaction.response.send_message(
            await testo_per(interaction, "voicetemp_proprieta_del_canale_trasferita", pubblica=True, mention=member.mention)
        )
        await _registra(
            interaction.guild,
            await testo_guild(interaction.guild, "voicetemp_log_passato", utente=interaction.user.mention, canale=channel.mention, membro=member.mention),
        )

    # ================================================================
    # Pulizia all'avvio dei canali rimasti orfani
    # ================================================================
    @commands.Cog.listener()
    async def on_ready(self) -> None:
        """
        Un canale temporaneo si elimina quando esce l'ultima persona.
        Se succede mentre il bot è spento l'evento va perso e il canale
        resta per sempre: qui, a ogni avvio (e a ogni riconnessione),
        si cancellano i canali registrati rimasti vuoti e si tolgono
        dal registro quelli che non esistono più.
        """
        for tracked in await voice_temp_repo.list_channels():
            if not is_old_enough_for_startup_cleanup(tracked.age_seconds):
                continue
            guild = self.bot.get_guild(tracked.guild_id)
            if guild is None:
                # Server non raggiungibile adesso (o bot uscito): non
                # si decide niente, si riprova al prossimo avvio.
                continue
            try:
                await self._cleanup_tracked_channel(guild, tracked.channel_id)
            except Exception:
                logger.exception(
                    "Pulizia all'avvio non riuscita per il vocale temporaneo %s",
                    tracked.channel_id,
                )
        for guild in self.bot.guilds:  # VOC-014: la pulizia ha tolto le stanze di scorta vuote
            await self._assicura_scorta(guild)

    async def _assicura_scorta(self, guild: discord.Guild) -> None:
        """VOC-014: con la scorta accesa c'è sempre una stanza vuota pronta nella categoria (entro il tetto)."""
        try:
            if not await db.is_module_active_for_guild(guild.id, MODULE_VOICE_TEMP) or not await scorta_logic.attiva(db, guild.id):
                return
            config = await voice_temp_repo.get_config(guild.id)
            category = guild.get_channel(config.category_id) if config.category_id else None
            if not isinstance(category, discord.CategoryChannel) or guild.me is None:
                return
            async with _blocchi_scorta.prendi(guild.id):
                vuote = 0
                for canale_id in await voice_temp_repo.canali_di(guild.id, guild.me.id):
                    canale = guild.get_channel(canale_id)
                    if canale is None:
                        await voice_temp_repo.unregister_channel(canale_id)
                    elif not canale.members:
                        vuote += 1
                if scorta_logic.serve_nuova(vuote):
                    await _create_temp_channel(guild, guild.me, category, config, scorta=True)
        except Exception:
            logger.exception("Stanza di scorta non preparata (server %s).", guild.id)

    async def _prendi_scorta(self, member: discord.Member, channel: discord.VoiceChannel) -> bool:
        """VOC-014: chi entra in una stanza di scorta ne diventa il proprietario. Vero se l'ha presa."""
        guild = member.guild
        if guild.me is None or member.bot:
            return False
        if not await voice_temp_repo.cambia_proprietario(channel.id, guild.me.id, member.id):
            return False  # non è di scorta, o l'ha già presa un altro
        config = await voice_temp_repo.get_config(guild.id)
        try:
            await channel.set_permissions(member, reason=await motivo_registro(guild, "reg_voice_temp_ha_preso_la_stanza_di"), **await permessi_proprietario(member))
            numero = await voice_temp_repo.numero_di(channel.id)
            await channel.edit(
                name=nome_da_modello(config.nome_modello, member.display_name, numero or 1, await lingua_risposta(guild.id, pubblica=True)),
                reason=await motivo_registro(guild, "reg_voice_temp_stanza_di_scorta_presa"),
            )
        except discord.HTTPException:
            await voice_temp_repo.cambia_proprietario(channel.id, member.id, guild.me.id)  # torna di scorta
            logger.warning("Stanza di scorta %s non assegnata a %s.", channel.id, member.id)
            return False
        await _annuncia_canale(guild, member, channel, config)
        await _registra(guild, await testo_guild(guild, "voicetemp_log_scorta", utente=member.mention, canale=channel.mention), config)
        return True

    @staticmethod
    async def _cleanup_tracked_channel(guild: discord.Guild, channel_id: int) -> None:
        channel = guild.get_channel(channel_id)
        if channel is None:
            await voice_temp_repo.unregister_channel(channel_id)
            return
        if channel.members:
            return
        try:
            await channel.delete(reason=await motivo_registro(guild, "reg_voice_temp_vocale_temporaneo_rimasto_vuoto_pulizia"))
        except discord.NotFound:
            pass  # già cancellato: resta solo da toglierlo dal registro
        except discord.HTTPException:
            logger.warning(
                "Vocale temporaneo vuoto %s non cancellato: riprovo al prossimo avvio.",
                channel_id,
            )
            return
        await voice_temp_repo.unregister_channel(channel_id)

    @staticmethod
    async def _sposta(member: discord.Member, channel: discord.VoiceChannel) -> None:
        try:
            await member.move_to(channel, reason=await motivo_registro(member, "reg_voice_temp_vocale_temporaneo_automatico"))
        except (discord.Forbidden, discord.HTTPException):
            logger.warning("Canale temporaneo creato ma impossibile spostare %s", member.id)
            # Nessuno è dentro e nessuno ci entrerà: il canale appena creato si toglie (se è ancora vuoto).
            await VoiceTempCog._cleanup_tracked_channel(channel.guild, channel.id)

    async def handle_vocale_vuoto(self, guild_id: int, user_id: int, payload: dict) -> None:
        """Scheduler: toglie il vocale nato dal bottone se è ancora vuoto. Se solleva, lo scheduler riprova."""
        guild = self.bot.get_guild(guild_id)
        if guild is None:
            return
        await self._cleanup_tracked_channel(guild, payload["channel_id"])

    # ================================================================
    # Eventi vocali: creazione automatica + eliminazione a canale vuoto
    # ================================================================
    @commands.Cog.listener()
    async def on_voice_state_update(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState,
    ) -> None:
        before_channel_id = before.channel.id if before.channel else None
        after_channel_id = after.channel.id if after.channel else None

        if before_channel_id == after_channel_id:
            return  # non è un cambio di canale (es. solo mute/deafen)

        guild = member.guild

        # --- Modalità automatica: ingresso nel canale generatore ---
        if not await db.is_module_active_for_guild(guild.id, MODULE_VOICE_TEMP):
            pass  # non blocchiamo qui: il cleanup sotto deve comunque
            # girare anche se il modulo viene disattivato con canali
            # temporanei ancora aperti, altrimenti resterebbero orfani
        else:
            config = await voice_temp_repo.get_config(guild.id)
            # SEC-21: chi è in blacklist non ottiene un vocale
            # temporaneo (il cleanup più sotto gira comunque).
            if is_generator_join(
                after_channel_id, config.generator_channel_id
            ) and not await blacklist_repo.is_user_blacklisted(member.id):
                category = guild.get_channel(config.category_id) if config.category_id else None
                if isinstance(category, discord.CategoryChannel):
                    await self._crea_dal_generatore(guild, member, category, config)
            elif after_channel_id is not None and not await blacklist_repo.is_user_blacklisted(member.id):
                # VOC-016: un generatore in più, con le sue regole.
                altro = await voice_temp_repo.get_generatore(guild.id, after_channel_id)
                category = guild.get_channel(altro.category_id) if altro else None
                if altro is not None and isinstance(category, discord.CategoryChannel):
                    regole = dataclasses.replace(
                        config,
                        generator_channel_id=altro.channel_id,
                        nome_modello=altro.nome_modello or config.nome_modello,
                    )
                    await self._crea_dal_generatore(guild, member, category, regole, altro.limite_utenti)

        # --- VOC-014: ingresso in una stanza di scorta, o stanza di scorta da preparare ---
        if isinstance(after.channel, discord.VoiceChannel) and not await blacklist_repo.is_user_blacklisted(member.id):
            if await self._prendi_scorta(member, after.channel):
                await self._assicura_scorta(guild)

        # --- Cleanup: il canale lasciato è un temporaneo tracciato ed è vuoto? ---
        if before_channel_id is not None:
            owner_id = await voice_temp_repo.get_owner(before_channel_id)
            remaining = len(before.channel.members) if before.channel else 0
            if should_delete_after_leave(before_channel_id, owner_id is not None, remaining):
                try:
                    await before.channel.delete(reason=await motivo_registro(guild, "reg_voice_temp_vocale_temporaneo_rimasto_vuoto"))
                except discord.NotFound:
                    pass  # già cancellato: resta solo da toglierlo dal registro
                except discord.HTTPException:
                    # Resta registrato: lo ritrova la pulizia all'avvio.
                    logger.warning(
                        "Vocale temporaneo vuoto %s non cancellato.", before_channel_id
                    )
                    return
                await voice_temp_repo.unregister_channel(before_channel_id)
                await _registra(guild, await testo_guild(guild, "voicetemp_log_eliminato", nome=before.channel.name))
                await self._assicura_scorta(guild)


async def setup(bot: commands.Bot) -> None:
    registry.register(
        PremiumModule(
            name=MODULE_VOICE_TEMP,
            display_name="Vocali temporanei",
            category="voice",
            description="Creazione automatica e manuale di canali vocali personali.",
            premium_capable=False,
        )
    )
    cog = VoiceTempCog(bot)
    await bot.add_cog(cog)
    scheduler.register_handler(VOCALE_VUOTO_ACTION_TYPE, cog.handle_vocale_vuoto)
    bot.add_view(CreateVoiceView())
    # Senza configurazione: tutte e tre le piattaforme, per ricevere i
    # clic sui bottoni dei messaggi già mandati (vedi PlatformRoleView).
    bot.add_view(PlatformRoleView())
    bot.add_view(PannelloVocaleView())  # VOC-009
