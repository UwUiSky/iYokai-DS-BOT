"""
cogs/security/spam_trap.py
=============================
Spam Trap (SPEC.md §7.3): un canale trappola dove scrivere significa
ban istantaneo. Modulo CANDIDATO PREMIUM.

SEC-8b: prima di tutto il resto, _handle_trigger controlla se chi ha
scritto nella trappola è esente (permesso "Gestisci messaggi" o
"Amministratore", uno dei ruoli staff configurati con
/admin-sicurezza spamtrap, o un ruolo sopra quello del bot) — in quel caso non
scatta nessun ban né propagazione al global-ban. AppealActionsView
richiede "Bannare i membri" a chi preme i bottoni Unban/Reject/Reply.

Sequenza fissa (vedi PROGRESS.md § Decisioni prese — NON riordinare):
  1. Cattura contenuto del messaggio che ha scatenato la trappola
  2. Raccolta dati per il transcript (PRIMA di qualunque cancellazione)
  3. DM all'utente — PRIMA del ban (dopo, niente server in comune)
  4. Ban con delete_message_seconds (max 7 giorni nativi Discord)
  5. Creazione del case (riusa moderation_cases, action_type
     "spam_trap_ban" — non un proprio sistema di case duplicato)
  6. Purge supplementare (finestra 7-30 giorni, oltre quanto già
     coperto dal ban nativo)
  7. Cleanup webhook/inviti creati dall'utente (via audit log)
  8. Log completo in #spam-log

Nota sul contenuto dei messaggi: NON richiede il Message Content
Intent. Vedi la spiegazione completa in core/moderazione/spam_trap_logic.py —
il contenuto viene sempre recuperato via fetch REST esplicito
(channel.fetch_message), mai letto dall'evento gateway in tempo
reale. Assunzione sul comportamento reale dell'API Discord, da
verificare sul server di test.

I bottoni dell'appello (Unban, Reject, Reply) sono persistenti: il
loro custom_id porta server, caso e utente, e setup() li registra con
`bot.add_dynamic_items`. Rispondono anche dopo un riavvio del bot.

Punizione a scelta (SIC-040, `/admin-sicurezza spamtrap punizione:`): il ban è
la sequenza qui sopra; kick, timeout, solo cancellazione o «decide lo
staff» cancellano il messaggio e fanno solo quello, senza ban globale né
purge. Con «decide lo staff» il caso va nei log con i bottoni Ban e Kick,
persistenti come quelli dell'appello.

Più canali trappola (SIC-039): oltre a quello principale fino a 4 in più
(`canale_extra_aggiungi` e `canale_extra_togli` di `/admin-sicurezza spamtrap`),
salvati nelle impostazioni del server. Scrivere in uno qualunque è la trappola.

Funzioni coperte: SPEC §7.3, SIC-039/040, §23 (NF-30: un DM di chi ha un ban manuale riceve il bottone di appello)
"""

from __future__ import annotations

import asyncio
import io
import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands

from cogs.moderation.ban_appeal import offri_appello_in_dm
from core.allegati_cancello import AllegatiSottoCarico, leggi_allegato
from core.allegati_tipo_logic import nome_pulito
from core import bot_roles
from core.i18n import lingua_interazione, lingua_risposta, t, testo_per
from core.command_groups import CogConGruppi, comando_di_gruppo

from cogs.security.global_ban import propagate_ban, revoca_ban_propagati
from core.bounded_cache import BoundedCache
from core.database import db
from core.image_thumbnail import generate_thumbnail
from core.immagini_byte_logic import PULITA
from core.immagini_pipeline import analizza_immagine
from core.image_thumbnail_logic import (
    bytes_to_data_uri,
    is_image_attachment,
    is_within_size_limit,
)
from core.safe_image import run_spam_trap_image_task
from core.invite_tracker import invite_tracker
from core.premium import PremiumModule, registry, requires_module
from core.repositories.moderation_repo import ModerationCase, moderation_repo
from core.repositories.spam_trap_repo import spam_trap_repo
from core.security_access import SETTING_STAFF_ROLES, is_staff_exempt, modifica_ruoli_staff, premium_sbloccato
from core.permissions import can_moderate
from cogs.moderation._shared import actor_from_member, delete_dm, motivo_immune, try_dm_message
from core.spam_trap_logic import (
    BAN_ACTION_TYPE,
    KICK_ACTION_TYPE,
    PUNIZIONE_PREDEFINITA,
    PUNIZIONI,
    SETTING_CANALI_EXTRA,
    SETTING_PUNIZIONE,
    canali_trappola,
    controlla_canale_extra,
    TIMEOUT_ACTION_TYPE,
    TIMEOUT_TRAPPOLA_SECONDI,
    DM_APPEAL_PROCESSING_COOLDOWN_SECONDS,
    can_appeal,
    format_deleted_channels,
    latest_case_per_guild,
    partition_messages_for_deletion,
    purge_window,
)
from core.spam_trap_rate_tracker import limite_dm_appello
from core.spam_trap_transcript import TranscriptEntry, build_transcript_html
from core.ui_base import BaseModal, BaseView
from core.motivi_salvati import motivo_registro

logger = logging.getLogger("iyokai.spam_trap")

MODULE_SPAM_TRAP = "spam_trap"

TRAP_CHANNEL_DEFAULT_NAME = "spam-trap"
LOG_CHANNEL_DEFAULT_NAME = "spam-log"

# Peso massimo del transcript allegato a un appello. discord.py accetta
# file fino a 10 MiB (LIMITI.md, LIM-55): si resta sotto con margine, e
# sotto il limite del server se è più basso.
MAX_TRANSCRIPT_BYTES = 8 * 1024 * 1024

# Quanti messaggi dell'utente entrano nel transcript. Ognuno costa una
# chiamata a Discord PRIMA del ban: senza un tetto, un account che ha scritto
# per giorni in cento canali farebbe aspettare il ban per minuti.
MAX_MESSAGGI_TRANSCRIPT = 40

# Dopo un ban un secondo messaggio nella trappola (l'utente ne scrive
# cinque di fila) non deve far ripartire tutta la sequenza.
SECONDI_IGNORA_STESSO_UTENTE = 60

# Il testo dell'appello finisce nella descrizione di un embed (4096).
MAX_TESTO_APPELLO = 3500

# Il testo degli embed dei canali (trappola e log) sta nei file delle lingue: `traplog_embed_trappola` e `traplog_embed_log`.


# L'esenzione dello staff sta in core/sicurezza/security_access.py: la usa anche il ban
# globale nei server di destinazione.
_is_staff_exempt = is_staff_exempt


def _permessi_mancanti(
    guild: discord.Guild, trap_channel: discord.TextChannel, log_channel: discord.TextChannel, lingua: str = "it"
) -> list[str]:
    """Cosa manca al bot perché la trappola e gli appelli funzionino davvero."""
    avvisi = []
    permessi = guild.me.guild_permissions
    if not (permessi.ban_members or permessi.administrator):
        avvisi.append(t("traplog_manca_ban", lingua))
    nel_log = log_channel.permissions_for(guild.me)
    if not (nel_log.administrator or (nel_log.view_channel and nel_log.send_messages and nel_log.embed_links)):
        avvisi.append(t("traplog_manca_log", lingua, canale=log_channel.mention))
    elif not (nel_log.administrator or (nel_log.create_private_threads and nel_log.send_messages_in_threads)):
        avvisi.append(t("traplog_manca_thread", lingua, canale=log_channel.mention))
    nella_trappola = trap_channel.permissions_for(guild.me)
    if not (nella_trappola.administrator or (nella_trappola.view_channel and nella_trappola.read_message_history)):
        avvisi.append(t("traplog_manca_trappola", lingua, canale=trap_channel.mention))
    return avvisi


def _saved_text_channel(
    guild: discord.Guild, channel_id: int | None
) -> discord.TextChannel | None:
    """Il canale testuale salvato in config, se esiste ancora nel server."""
    if channel_id is None:
        return None
    canale = guild.get_channel(channel_id)
    return canale if isinstance(canale, discord.TextChannel) else None


def _ban_dm_description(guild_name: str, lingua: str = "it") -> str:
    return t("traplog_ban_dm", lingua, guild_name=guild_name)


# custom_id dei bottoni dell'appello: dentro ci sono l'azione, il
# server, il numero del caso e l'utente. Così il bottone si spiega da
# solo e funziona anche dopo un riavvio del bot, senza tenere niente
# in memoria (al massimo 74 caratteri sui 100 ammessi).
MODELLO_ID_APPELLO = (
    r"spamtrap_appeal:(?P<azione>unban|reject|reply)"
    r":(?P<guild_id>\d+):(?P<case_number>\d+):(?P<user_id>\d+)"
)

_BOTTONI_APPELLO = {
    "unban": ("traplog_btn_unban", discord.ButtonStyle.success),
    "reject": ("traplog_btn_reject", discord.ButtonStyle.danger),
    "reply": ("traplog_btn_reply", discord.ButtonStyle.secondary),
}


class AppealButton(discord.ui.DynamicItem[discord.ui.Button], template=MODELLO_ID_APPELLO):
    """
    Un bottone dell'appello. discord.py lo ricostruisce dal custom_id a
    ogni clic (`bot.add_dynamic_items` in setup()): per questo risponde
    anche su messaggi mandati prima dell'ultimo riavvio. Controlli ed
    esecuzione sono quelli di AppealActionsView.
    """

    def __init__(
        self, azione: str, guild_id: int, case_number: int, user_id: int, *, disabled: bool = False,
        lingua: str = "it",
    ) -> None:
        chiave_etichetta, stile = _BOTTONI_APPELLO[azione]
        super().__init__(
            discord.ui.Button(
                label=t(chiave_etichetta, lingua),
                style=stile,
                disabled=disabled,
                custom_id=f"spamtrap_appeal:{azione}:{guild_id}:{case_number}:{user_id}",
            )
        )
        self.azione = azione
        self.guild_id = guild_id
        self.case_number = case_number
        self.user_id = user_id

    @classmethod
    async def from_custom_id(
        cls, interaction: discord.Interaction, item: discord.ui.Button, match
    ) -> "AppealButton":
        return cls(
            match["azione"],
            int(match["guild_id"]),
            int(match["case_number"]),
            int(match["user_id"]),
        )

    def _vista(self) -> "AppealActionsView":
        return AppealActionsView(self.guild_id, self.case_number, self.user_id)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        # Blacklist (SEC-10) e permesso di bannare: i controlli sono
        # quelli della vista, gli stessi di prima del riavvio.
        return await self._vista().interaction_check(interaction)

    async def callback(self, interaction: discord.Interaction) -> None:
        vista = self._vista()
        try:
            await getattr(vista, self.azione)(interaction)
        except Exception as errore:
            await vista.on_error(interaction, errore, self)


# SIC-040, punizione «decide lo staff»: bottoni Ban e Kick nel canale dei log.
MODELLO_ID_STAFF = r"spamtrap_staff:(?P<azione>ban|kick):(?P<guild_id>\d+):(?P<user_id>\d+)"
_BOTTONI_STAFF = {
    "ban": ("Ban", discord.ButtonStyle.danger, "ban_members"),  # «Ban» e «Kick» sono termini uguali in ogni lingua
    "kick": ("Kick", discord.ButtonStyle.secondary, "kick_members"),
}
# Decisioni in corso (server, utente): due moderatori che premono insieme
# non fanno due azioni e due casi.
_DECISIONI_IN_CORSO: set[tuple[int, int]] = set()
# Azioni che chiudono già il caso della trappola, se arrivano dopo l'avviso.
_AZIONI_CHE_CHIUDONO = ("ban", "kick", "tempban", "softban", BAN_ACTION_TYPE)


class StaffDecisionButton(discord.ui.DynamicItem[discord.ui.Button], template=MODELLO_ID_STAFF):
    """Bottone Ban o Kick sul caso di chi ha scritto nella trappola. Vive oltre il riavvio."""

    def __init__(self, azione: str, guild_id: int, user_id: int, *, disabled: bool = False) -> None:
        etichetta, stile, _ = _BOTTONI_STAFF[azione]
        super().__init__(
            discord.ui.Button(
                label=etichetta, style=stile, disabled=disabled,
                custom_id=f"spamtrap_staff:{azione}:{guild_id}:{user_id}",
            )
        )
        self.azione = azione
        self.guild_id = guild_id
        self.user_id = user_id

    @classmethod
    async def from_custom_id(cls, interaction: discord.Interaction, item: discord.ui.Button, match):
        return cls(match["azione"], int(match["guild_id"]), int(match["user_id"]))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        return await StaffDecisionView(self.guild_id, self.user_id).interaction_check(interaction)

    async def callback(self, interaction: discord.Interaction) -> None:
        await StaffDecisionView(self.guild_id, self.user_id).decidi(interaction, self.azione)


class StaffDecisionView(BaseView):
    """I due bottoni della decisione. Persistente (timeout=None, custom_id fissi)."""

    def __init__(self, guild_id: int, user_id: int, *, disabled: bool = False, lingua: str = "it") -> None:
        super().__init__(timeout=None)
        self.guild_id = guild_id
        self.user_id = user_id
        for azione in _BOTTONI_STAFF:
            self.add_item(StaffDecisionButton(azione, guild_id, user_id, disabled=disabled))

    async def decidi(self, interaction: discord.Interaction, azione: str) -> None:
        guild = interaction.guild
        permesso = _BOTTONI_STAFF[azione][2]
        if (
            guild is None
            or guild.id != self.guild_id
            or not isinstance(interaction.user, discord.Member)
            or not getattr(interaction.user.guild_permissions, permesso)
        ):
            await interaction.response.send_message(
                await testo_per(interaction, "spamtrap_non_hai_il_permesso_per"), ephemeral=True
            )
            return
        chiave = (self.guild_id, self.user_id)
        if chiave in _DECISIONI_IN_CORSO:
            await interaction.response.send_message(
                await testo_per(interaction, "spamtrap_un_altro_moderatore_sta_gia"), ephemeral=True
            )
            return
        _DECISIONI_IN_CORSO.add(chiave)
        try:
            await self._decidi(interaction, guild, azione)
        finally:
            _DECISIONI_IN_CORSO.discard(chiave)

    async def _gia_deciso(self, interaction: discord.Interaction) -> ModerationCase | None:
        """Un ban o kick arrivato dopo l'avviso (da questi bottoni o a mano): il caso è chiuso."""
        avviso = getattr(interaction.message, "created_at", None)
        if not isinstance(avviso, datetime):
            return None
        for caso in await moderation_repo.list_cases_for_user(self.guild_id, self.user_id, limit=25):
            if caso.action_type in _AZIONI_CHE_CHIUDONO and caso.created_at >= avviso:
                return caso
        return None

    async def _decidi(self, interaction: discord.Interaction, guild: discord.Guild, azione: str) -> None:
        await interaction.response.defer()
        deciso = await self._gia_deciso(interaction)
        if deciso is not None:
            await interaction.followup.send(
                await testo_per(interaction, "spamtrap_gia_deciso_caso", action_type=deciso.action_type, case_number=deciso.case_number), ephemeral=True
            )
            try:
                await interaction.edit_original_response(
                    view=StaffDecisionView(self.guild_id, self.user_id, disabled=True)
                )
            except discord.HTTPException:
                pass
            return
        membro = guild.get_member(self.user_id)
        if membro is not None:
            consentito, motivo = can_moderate(
                actor_from_member(interaction.user), actor_from_member(membro),
                bot_top_role_position=guild.me.top_role.position,
                lingua=await lingua_interazione(interaction),
            )
            if consentito:
                # MOD-068: anche questa è moderazione a mano.
                motivo = await motivo_immune(guild, interaction.user, membro)
                consentito = motivo is None
            if not consentito:
                await interaction.followup.send(motivo, ephemeral=True)
                return
        elif azione == "kick":
            await interaction.followup.send(await testo_per(interaction, "spamtrap_utente_non_piu_nel_server"), ephemeral=True)
            return
        try:
            if azione == "ban":
                await bot_roles.banna(
                    guild, membro or discord.Object(id=self.user_id),
                    reason=await motivo_registro(guild, "reg_spam_trap_decisione_dello_staff"), delete_message_seconds=86400,
                )
            else:
                await bot_roles.espelli(membro, reason=await motivo_registro(guild, "reg_spam_trap_decisione_dello_staff"))
        except discord.HTTPException:
            await interaction.followup.send(
                await testo_per(interaction, "spamtrap_non_ci_sono_riuscito_controlla"),
                ephemeral=True,
            )
            return
        numero = await moderation_repo.create_case(
            guild_id=guild.id, user_id=self.user_id, moderator_id=interaction.user.id,
            action_type="ban" if azione == "ban" else "kick", reason=await motivo_registro(guild, "reg_spam_trap_decisione_dello_staff"),
        )
        try:
            await interaction.edit_original_response(
                content=await testo_per(interaction, "spamtrap_deciso_da_caso", pubblica=True, mention=interaction.user.mention, azione=azione, numero=numero),
                view=StaffDecisionView(self.guild_id, self.user_id, disabled=True),
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except discord.HTTPException:
            pass


class AppealActionsView(BaseView):
    """
    Bottoni per la gestione dell'appeal, mostrati nel thread privato
    in #spam-log. Persistente: nessuna scadenza, e ogni bottone porta
    nel custom_id il caso a cui si riferisce (vedi AppealButton).
    """

    def __init__(
        self, guild_id: int, case_number: int, user_id: int, *, disabled: bool = False, lingua: str = "it"
    ) -> None:
        super().__init__(timeout=None)
        self.guild_id = guild_id
        self.case_number = case_number
        self.user_id = user_id
        for azione in _BOTTONI_APPELLO:
            self.add_item(AppealButton(azione, guild_id, case_number, user_id, disabled=disabled, lingua=lingua))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # SEC-10: blacklist PRIMA di tutto (BaseView) — se rifiuta
        # qui, non serve nemmeno guardare i permessi.
        if not await super().interaction_check(interaction):
            return False

        # SEC-8b: il thread è in un canale che dovrebbe già essere
        # visibile solo allo staff, ma i bottoni stessi non
        # controllavano chi li premeva — chiunque potesse vedere il
        # thread poteva sbannare. Stesso permesso richiesto dal ban
        # nativo di Discord.
        if (
            not isinstance(interaction.user, discord.Member)
            or not interaction.user.guild_permissions.ban_members
        ):
            await interaction.response.send_message(
                await testo_per(interaction, "spamtrap_solo_chi_ha_il_permesso"),
                ephemeral=True,
            )
            return False
        return True

    async def _disable_and_update(
        self, interaction: discord.Interaction, content: str
    ) -> None:
        """Dopo il `defer`: spegne i bottoni e scrive l'esito sul messaggio."""
        spenta = AppealActionsView(
            self.guild_id, self.case_number, self.user_id, disabled=True,
            lingua=await lingua_risposta(self.guild_id, pubblica=True),
        )
        try:
            await interaction.edit_original_response(content=content, view=spenta)
        except discord.HTTPException:
            logger.warning(
                "Impossibile aggiornare il messaggio dell'appello (caso %s, server %s).",
                self.case_number,
                self.guild_id,
            )

    async def unban(self, interaction: discord.Interaction) -> None:
        # Si risponde subito: unban, database e DM possono superare i
        # 3 secondi che Discord concede per la prima risposta.
        await interaction.response.defer()

        guild = interaction.client.get_guild(self.guild_id)
        if guild is None:
            await interaction.followup.send(await testo_per(interaction, "spamtrap_no_longer_in_that_server"), ephemeral=True)
            return

        try:
            await guild.unban(
                discord.Object(id=self.user_id),
                reason=await motivo_registro(guild, "reg_spam_trap_spam_trap_appeal_approved_by", user=interaction.user),
            )
        except discord.NotFound:
            pass  # già sbannato, procediamo comunque
        except discord.Forbidden:
            await interaction.followup.send(await testo_per(interaction, "trap_unban_permessi"), ephemeral=True)
            return
        except discord.HTTPException:
            await interaction.followup.send(await testo_per(interaction, "trap_unban_rifiutato"), ephemeral=True)
            return

        # BUG-24: tutti i casi spam-trap attivi dell'utente in questo
        # server, non solo quello dell'appello — un caso più vecchio
        # rimasto attivo farebbe risultare l'utente ancora bannato.
        await moderation_repo.revoke_active_cases_for_user(
            self.guild_id, self.user_id, BAN_ACTION_TYPE, interaction.user.id
        )
        # Il ban era arrivato anche agli altri server della rete: l'appello
        # accolto lo toglie anche da li' (best-effort, non blocca la risposta).
        try:
            await revoca_ban_propagati(interaction.client, self.guild_id, self.user_id)
        except Exception:
            logger.exception("Revoca dei ban propagati fallita (caso %s).", self.case_number)

        try:
            user = await interaction.client.fetch_user(self.user_id)
            await user.send(t("trap_appello_approvato", await lingua_risposta(None, self.user_id), server=guild.name))
        except discord.HTTPException:
            pass

        await self._disable_and_update(interaction, t("traplog_sbannato_ok", await lingua_risposta(self.guild_id, pubblica=True)))

    async def reject(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()

        guild = interaction.client.get_guild(self.guild_id)
        try:
            user = await interaction.client.fetch_user(self.user_id)
            lingua = await lingua_risposta(None, self.user_id)
            guild_name = guild.name if guild else t("trap_il_server", lingua)
            await user.send(t("trap_appello_respinto", lingua, server=guild_name))
        except discord.HTTPException:
            pass

        await self._disable_and_update(interaction, t("traplog_appello_respinto", await lingua_risposta(self.guild_id, pubblica=True)))

    async def reply(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_modal(StaffReplyModal(self.user_id, await lingua_interazione(interaction)))


class StaffReplyModal(BaseModal):
    # discord.ui.Label che avvolge il TextInput è il pattern corretto
    # e non deprecato (TextInput.label= è deprecato a favore di
    # questo — verificato con discord.py 2.7.1 prima di scrivere
    # questo file: TextInput.label produce un DeprecationWarning
    # reale, non solo teorico). Il valore digitato si legge da
    # message_label.component.value in on_submit, non da un
    # attributo TextInput separato.
    def __init__(self, user_id: int, lingua: str = "it") -> None:
        super().__init__(title=t("traplog_modulo_titolo", lingua)[:45])
        self.message_label = discord.ui.Label(
            text=t("traplog_modulo_messaggio", lingua)[:45],
            component=discord.ui.TextInput(style=discord.TextStyle.paragraph, max_length=1500),
        )
        self.add_item(self.message_label)
        self.user_id = user_id

    async def on_submit(self, interaction: discord.Interaction) -> None:
        # Risposta subito, poi il DM (che può essere lento).
        await interaction.response.defer(ephemeral=True)
        try:
            user = await interaction.client.fetch_user(self.user_id)
            await user.send(t("trap_risposta_staff", await lingua_risposta(None, self.user_id), testo=self.message_label.component.value))
        except discord.HTTPException:
            await interaction.followup.send(await testo_per(interaction, "trap_dm_non_consegnato"), ephemeral=True)
            return
        await interaction.followup.send(await testo_per(interaction, "spamtrap_message_sent"), ephemeral=True)


class SpamTrapCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        # (server, utente) con la sequenza di ban in corso o appena finita.
        self._in_corso: set[tuple[int, int]] = set()
        self._banditi_da_poco: BoundedCache[tuple[int, int], datetime] = BoundedCache(max_size=2000)

    # ================================================================
    # Setup
    # ================================================================
    async def imposta_canali_extra(
        self, guild, trap_channel, log_channel, da_aggiungere, da_togliere, chi: int, lingua: str = "it"
    ) -> str:
        """SIC-039: aggiunge o toglie un canale trappola in più. Il testo da accodare alla risposta."""
        salvati = list(await db.get_guild_setting(guild.id, SETTING_CANALI_EXTRA) or [])
        # Un canale cancellato non si può più togliere a mano: libera il suo posto.
        extra = [c for c in salvati if guild.get_channel(c) is not None]
        note = ""
        if da_togliere is not None and da_togliere.id in extra:
            extra.remove(da_togliere.id)
        if da_aggiungere is not None:
            errore = controlla_canale_extra(extra, da_aggiungere.id, trap_channel.id, log_channel.id, lingua)
            if errore is not None:
                note += f"\n⚠️ {errore}"
            else:
                extra.append(da_aggiungere.id)
                try:
                    await self._send_trap_embed(da_aggiungere)
                except discord.HTTPException:
                    note += "\n⚠️ " + t("traplog_extra_non_scritto", lingua, canale=da_aggiungere.mention)
                for avviso in _permessi_mancanti(guild, da_aggiungere, log_channel, lingua):
                    note += f"\n⚠️ {avviso}"
        if extra != salvati:
            await db.set_guild_setting(guild.id, SETTING_CANALI_EXTRA, extra, changed_by=chi)
        if extra:
            note += "\n" + t("traplog_altre_trappole", lingua, elenco=", ".join(f"<#{c}>" for c in extra))
        return note

    @comando_di_gruppo(
        "admin-sicurezza",
        nome="spamtrap",
        descrizione="Configura i canali trappola e log dello Spam Trap.",
    )
    @app_commands.describe(
        trap_channel="Canale trappola (se non scelto: quello già configurato, o uno nuovo)",
        log_channel="Canale dei log (se non scelto: quello già configurato, o uno nuovo)",
        staff_role_add="SEC-8b: ruolo da esentare dal ban della trappola (aggiunto alla lista)",
        staff_role_remove="SEC-8b: ruolo da togliere dalla lista dei ruoli esentati",
        punizione="Cosa fare a chi scrive nella trappola (vuoto: resta com'è; di base ban)",
        canale_extra_aggiungi="SIC-039: un altro canale trappola (fino a 5 in tutto)",
        canale_extra_togli="SIC-039: toglie un canale trappola in più",
    )
    @app_commands.choices(
        punizione=[
            app_commands.Choice(name="Ban (sequenza completa)", value="ban"),
            app_commands.Choice(name="Kick", value="kick"),
            app_commands.Choice(name="Timeout di un giorno", value="timeout"),
            app_commands.Choice(name="Solo cancellare il messaggio", value="cancella"),
            app_commands.Choice(name="Decide lo staff (bottoni nei log)", value="staff"),
        ]
    )
    @requires_module(MODULE_SPAM_TRAP)
    async def spamtrap_setup(
        self,
        interaction: discord.Interaction,
        trap_channel: discord.TextChannel | None = None,
        log_channel: discord.TextChannel | None = None,
        staff_role_add: discord.Role | None = None,
        staff_role_remove: discord.Role | None = None,
        punizione: app_commands.Choice[str] | None = None,
        canale_extra_aggiungi: discord.TextChannel | None = None,
        canale_extra_togli: discord.TextChannel | None = None,
    ) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"),
                ephemeral=True,
            )
            return

        if trap_channel is not None and log_channel is not None and trap_channel.id == log_channel.id:
            await interaction.response.send_message(
                await testo_per(interaction, "spamtrap_il_canale_trappola_il_canale"),
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True)

        # BUG-25: un canale non indicato vuol dire "tieni quello già
        # salvato" (es. si sta solo aggiungendo un ruolo staff). Si
        # crea un canale solo se non ce n'è uno salvato o non esiste più.
        config = await spam_trap_repo.get_config(guild.id)
        if trap_channel is None:
            trap_channel = _saved_text_channel(guild, config.trap_channel_id)
        if log_channel is None:
            log_channel = _saved_text_channel(guild, config.log_channel_id)

        created_trap = trap_channel is None
        created_log = log_channel is None
        if (
            trap_channel is not None and log_channel is not None
            and trap_channel.id == log_channel.id
        ):
            # Salvati vecchi con lo stesso canale: se ne fa uno nuovo per i log.
            log_channel = None
            created_log = True

        try:
            if trap_channel is None:
                trap_channel = await self._create_trap_channel(guild)
            if log_channel is None:
                log_channel = await self._create_log_channel(guild)
        except discord.HTTPException as errore:
            # Un canale creato a metà non resta in giro: senza l'altro
            # la configurazione non si salva.
            if created_trap and trap_channel is not None:
                try:
                    await trap_channel.delete(reason=await motivo_registro(guild, "reg_spam_trap_iyokai_spam_trap_setup_non"))
                except discord.HTTPException:
                    pass
            await interaction.followup.send(
                await testo_per(interaction, "spamtrap_non_sono_riuscito_creare_canali", v1=str(errore)[:300]),
                ephemeral=True,
            )
            return

        await spam_trap_repo.set_config(guild.id, trap_channel.id, log_channel.id)
        # Gli inviti si leggono solo dove servono: da adesso servono qui.
        await invite_tracker.refresh_guild(guild)

        try:
            if created_trap:
                await self._send_trap_embed(trap_channel)
            if created_log:
                await self._send_log_embed(log_channel)
        except discord.HTTPException:
            logger.warning(
                "Impossibile scrivere il messaggio iniziale nei canali Spam Trap del server %s.",
                guild.id,
            )

        ruoli_staff = await modifica_ruoli_staff(
            guild.id, aggiungi=staff_role_add.id if staff_role_add is not None else None,
            togli=staff_role_remove.id if staff_role_remove is not None else None, changed_by=interaction.user.id,
        )

        if punizione is not None:
            await db.set_guild_setting(
                guild.id, SETTING_PUNIZIONE, punizione.value, changed_by=interaction.user.id
            )
        extra_note = await self.imposta_canali_extra(
            guild, trap_channel, log_channel, canale_extra_aggiungi, canale_extra_togli, interaction.user.id,
            await lingua_interazione(interaction),
        )
        scelta = await self._punizione(guild.id)
        lingua = await lingua_interazione(interaction)
        messaggio = t("traplog_configurato", lingua, trappola=trap_channel.mention, log=log_channel.mention, scelta=scelta)
        for avviso in _permessi_mancanti(guild, trap_channel, log_channel, lingua):
            messaggio += f"\n⚠️ {avviso}"
        messaggio += extra_note
        if ruoli_staff:
            menzioni = ", ".join(f"<@&{role_id}>" for role_id in ruoli_staff)
            messaggio += "\n" + t("traplog_ruoli_esentati", lingua, menzioni=menzioni)
        await interaction.followup.send(messaggio, ephemeral=True)

    async def _create_trap_channel(self, guild: discord.Guild) -> discord.TextChannel:
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(
                create_instant_invite=False,
                manage_webhooks=False,
            )
        }
        return await guild.create_text_channel(
            TRAP_CHANNEL_DEFAULT_NAME,
            overwrites=overwrites,
            reason=await motivo_registro(guild, "reg_spam_trap_iyokai_spam_trap_setup"),
        )

    async def _create_log_channel(self, guild: discord.Guild) -> discord.TextChannel:
        # Il bot deve poter scrivere e aprire gli appelli anche se il suo ruolo
        # non ha questi permessi: il canale e' nascosto a tutti tranne a lui.
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            guild.me: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, embed_links=True, attach_files=True,
                create_private_threads=True, send_messages_in_threads=True, manage_threads=True,
            ),
        }
        return await guild.create_text_channel(
            LOG_CHANNEL_DEFAULT_NAME,
            overwrites=overwrites,
            reason=await motivo_registro(guild, "reg_spam_trap_iyokai_spam_trap_setup"),
        )

    async def _send_trap_embed(self, channel: discord.TextChannel) -> None:
        embed = discord.Embed(
            description=t("traplog_embed_trappola", await lingua_risposta(channel.guild.id, pubblica=True)),
            color=discord.Color.from_rgb(255, 45, 0),
        )
        await channel.send(embed=embed)

    async def _send_log_embed(self, channel: discord.TextChannel) -> None:
        embed = discord.Embed(
            description=t("traplog_embed_log", await lingua_risposta(channel.guild.id, pubblica=True)),
            color=discord.Color.from_rgb(59, 165, 93),
        )
        await channel.send(embed=embed)

    # ================================================================
    # Indicizzazione + trigger
    # ================================================================
    async def _modulo_utilizzabile(self, guild_id: int) -> bool:
        """Modulo attivo nel server e, se è premium, sbloccato."""
        if not await db.is_module_active_for_guild(guild_id, MODULE_SPAM_TRAP):
            return False
        return await premium_sbloccato(guild_id, MODULE_SPAM_TRAP, self.bot)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return

        if message.guild is None:
            await self._handle_possible_appeal(message)
            return

        if not await self._modulo_utilizzabile(message.guild.id):
            return

        if isinstance(message.channel, discord.TextChannel):
            await spam_trap_repo.index_message(
                message.id,
                message.guild.id,
                message.channel.id,
                message.author.id,
                message.created_at,
            )

        config = await spam_trap_repo.get_config(message.guild.id)
        if config.trap_channel_id is None:
            return
        extra = await db.get_guild_setting(message.guild.id, SETTING_CANALI_EXTRA) or []
        if message.channel.id in canali_trappola(config.trap_channel_id, extra):
            await self._handle_trigger(message)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        if not await self._modulo_utilizzabile(member.guild.id):
            return
        # resolve_join_invite(), non find_used_invite() direttamente:
        # da quando anche il Logging Avanzato (SPEC.md §8.8) risolve
        # l'invito usato per lo stesso on_member_join, chiamare la
        # versione mutante da due punti indipendenti causerebbe una
        # "corsa" — vedi la nota architetturale in core/utilita/invite_tracker.py.
        risultato = await invite_tracker.resolve_join_invite(member.guild, member.id)
        code, creator_id = risultato if risultato else (None, None)
        await spam_trap_repo.record_join_invite(member.guild.id, member.id, code, creator_id)

    # ================================================================
    # Sequenza di ban
    # ================================================================
    async def _staff_role_ids(self, guild_id: int) -> list[int]:
        return await db.get_guild_setting(guild_id, SETTING_STAFF_ROLES, default=[])

    async def _punizione(self, guild_id: int) -> str:
        valore = await db.get_guild_setting(guild_id, SETTING_PUNIZIONE, PUNIZIONE_PREDEFINITA)
        return valore if valore in PUNIZIONI else PUNIZIONE_PREDEFINITA

    async def _handle_trigger(self, message: discord.Message) -> None:
        """
        Un solo giro per utente: chi scrive cinque messaggi di fila nella
        trappola non deve avere cinque DM, cinque casi e cinque propagazioni
        della rete di ban.
        """
        chiave = (message.guild.id, message.author.id)
        adesso = datetime.now(timezone.utc)
        recente = self._banditi_da_poco.get(chiave)
        if chiave in self._in_corso or (
            recente is not None and (adesso - recente).total_seconds() < SECONDI_IGNORA_STESSO_UTENTE
        ):
            # Chi resta nel server e riscrive: il messaggio sparisce, senza un secondo caso.
            if await self._punizione(message.guild.id) in ("cancella", "staff"):
                await self._cancella_trigger(message)
            return
        self._in_corso.add(chiave)
        try:
            await self._esegui_sequenza_ban(message)
        finally:
            self._in_corso.discard(chiave)

    async def _esegui_sequenza_ban(self, message: discord.Message) -> None:
        guild = message.guild
        user = message.author

        # SEC-8b: controllo PRIMA di ogni altra cosa — nessun fetch
        # del contenuto, nessun transcript, nessun DM per chi è
        # esentato: la trappola non deve mai bannare lo staff, e in
        # quel caso non c'è nemmeno da propagare al global-ban.
        if isinstance(user, discord.Member):
            ruoli_staff = set(await self._staff_role_ids(guild.id))
            if _is_staff_exempt(user, guild, ruoli_staff):
                logger.info(
                    "Messaggio nella trappola di %s ignorato: %s è staff/esentato.",
                    guild.id,
                    user.id,
                )
                return

        punizione = await self._punizione(guild.id)
        if punizione != "ban" and isinstance(user, discord.Member):
            await self._punizione_leggera(message, punizione)
            return

        now = datetime.now(timezone.utc)

        # 1. Contenuto del messaggio trigger — via fetch REST (vedi
        #    nota architetturale in cima al file).
        trigger_content = ""
        try:
            fetched = await message.channel.fetch_message(message.id)
            trigger_content = fetched.content or ""
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            logger.warning(
                "Impossibile recuperare il contenuto del messaggio trigger "
                "(id=%s) nel server %s.",
                message.id,
                guild.id,
            )

        # 2. Transcript — PRIMA di qualunque cancellazione.
        transcript_entries = await self._gather_transcript_entries(guild, user)
        avatar_data_uri = await self._build_author_avatar(user, guild.id)
        transcript_html = build_transcript_html(
            transcript_entries,
            title=f"Spam Trap — {user} — {guild.name}",
            generated_at=now,
            author_avatar_data_uri=avatar_data_uri,
        )

        # 3. DM PRIMA del ban. Anche la data di ingresso va letta
        #    adesso: dopo il ban il membro non è più nel server.
        dm_sent = await self._send_ban_dm(guild, user)
        joined_at = getattr(user, "joined_at", None)

        # 4. Ban.
        try:
            await bot_roles.banna(
                guild,
                user,
                reason=await motivo_registro(guild, "reg_spam_trap_spam_trap_triggered"),
                delete_message_seconds=7 * 86400,
            )
        except discord.Forbidden:
            logger.error(
                "Permessi insufficienti per bannare %s nel server %s "
                "(Spam Trap).",
                user.id,
                guild.id,
            )
            return
        except discord.HTTPException:
            logger.exception("Errore HTTP bannando %s (Spam Trap).", user.id)
            return
        banned_at = discord.utils.utcnow()
        self._banditi_da_poco.set((guild.id, user.id), datetime.now(timezone.utc))

        # 4.1 Ban globale (SPEC.md §7.3) — propagazione best-effort
        #     verso ogni altro server aderente alla rete (vedi
        #     cogs/security/global_ban.py). Non blocca la sequenza:
        #     se il server non ha aderito, la funzione stessa
        #     restituisce una lista vuota senza fare nulla.
        #     Gira in parallelo ai passi seguenti (caso, purge, pulizia): con
        #     una rete grande ci vuole del tempo, e quei passi non ne dipendono.
        propagazione = asyncio.create_task(
            propagate_ban(
                self.bot, guild, user.id,
                "Spam trap: ha scritto nel canale trappola",
                con_prova=True,  # il caso del ban viene scritto subito dopo, qui sotto
            )
        )

        try:
            # 5. Case (riusa il case system di Moderation).
            case_number = await moderation_repo.create_case(
                guild_id=guild.id,
                user_id=user.id,
                moderator_id=self.bot.user.id,
                action_type=BAN_ACTION_TYPE,
                reason=await motivo_registro(guild, "reg_spam_trap_triggered_the_spam_trap_channel"),
            )

            # 6. Purge supplementare (7-30 giorni).
            deleted_by_channel = await self._purge_supplementary(guild, user, now)

            # 7. Cleanup webhook/inviti.
            await self._cleanup_user_artifacts(guild, user)

            # 8. Invito usato al join.
            join_invite = await spam_trap_repo.get_latest_join_invite(guild.id, user.id)
            invite_code, invite_creator_id = join_invite if join_invite else (None, None)

            # 9. Incidente (contesto + transcript).
            await spam_trap_repo.create_incident(
                guild.id,
                case_number,
                trigger_content,
                invite_code,
                invite_creator_id,
                deleted_by_channel,
                transcript_html,
            )

            try:
                propagated_guild_ids = await propagazione
            except Exception:
                logger.exception("Propagazione del ban globale fallita (server %s).", guild.id)
                propagated_guild_ids = []
        except BaseException:
            # La sequenza e' saltata a meta': la propagazione non resta un
            # lavoro orfano che banna in giro senza che nessuno ne sappia niente.
            propagazione.cancel()
            await asyncio.gather(propagazione, return_exceptions=True)
            raise

        # 10. Log.
        await self._send_ban_log(
            guild, user, case_number, trigger_content,
            invite_code, invite_creator_id, deleted_by_channel, dm_sent,
            propagated_guild_ids,
            joined_at=joined_at,
            banned_at=banned_at,
        )

    async def _cancella_trigger(self, message: discord.Message) -> None:
        try:
            await bot_roles.cancella_messaggio(message)
        except discord.HTTPException:
            logger.warning("Spam Trap: non riesco a cancellare il messaggio %s.", message.id)

    async def _punizione_leggera(self, message: discord.Message, punizione: str) -> None:
        """
        SIC-040: kick, timeout, solo cancellazione o decisione dello staff.
        Il testo si legge prima di cancellare; il DM del kick parte prima
        del kick e si cancella se il kick fallisce.
        """
        guild, membro = message.guild, message.author
        testo = message.content or ""
        await self._cancella_trigger(message)
        numero = None
        try:
            if punizione == "kick":
                dm = await try_dm_message(
                    membro,
                    discord.Embed(
                        description=t("traplog_kick_dm", await lingua_risposta(guild.id, pubblica=True), name=guild.name),
                        color=discord.Color.orange(),
                    ),
                )
                try:
                    await bot_roles.espelli(membro, reason=await motivo_registro(membro, "reg_spam_trap_spam_trap_triggered"))
                except discord.HTTPException:
                    await delete_dm(dm)
                    raise
            elif punizione == "timeout":
                await bot_roles.isola(
                    membro, timedelta(seconds=TIMEOUT_TRAPPOLA_SECONDI), reason=await motivo_registro(membro, "reg_spam_trap_spam_trap_triggered")
                )
        except discord.HTTPException:
            logger.warning("Spam Trap: %s di %s non riuscito nel server %s.", punizione, membro.id, guild.id)
            punizione = t("traplog_non_riuscito", await lingua_risposta(guild.id, pubblica=True), punizione=punizione)
        else:
            if punizione in ("kick", "timeout"):
                numero = await moderation_repo.create_case(
                    guild_id=guild.id, user_id=membro.id, moderator_id=self.bot.user.id,
                    action_type=KICK_ACTION_TYPE if punizione == "kick" else TIMEOUT_ACTION_TYPE,
                    reason=await motivo_registro(guild, "reg_spam_trap_triggered_the_spam_trap_channel"),
                    duration_seconds=TIMEOUT_TRAPPOLA_SECONDI if punizione == "timeout" else None,
                )
        self._banditi_da_poco.set((guild.id, membro.id), datetime.now(timezone.utc))
        await self._send_light_log(guild, membro, punizione, testo, numero)

    async def _send_light_log(
        self, guild: discord.Guild, user: discord.abc.User, punizione: str, testo: str, numero: int | None
    ) -> None:
        config = await spam_trap_repo.get_config(guild.id)
        canale = guild.get_channel(config.log_channel_id) if config.log_channel_id else None
        if not isinstance(canale, discord.TextChannel):
            return
        lingua = await lingua_risposta(guild.id, pubblica=True)
        embed = discord.Embed(title=t("traplog_titolo", lingua), color=discord.Color.orange())
        embed.add_field(name=t("traplog_utente", lingua), value=f"{user.mention} ({user.id})", inline=False)
        embed.add_field(name=t("traplog_azione", lingua), value=punizione[:1024], inline=True)
        if numero is not None:
            embed.add_field(name=t("traplog_caso", lingua), value=f"#{numero}", inline=True)
        embed.add_field(name=t("traplog_messaggio", lingua), value=(testo or t("traplog_nessun_testo", lingua))[:1024], inline=False)
        vista = StaffDecisionView(guild.id, user.id, lingua=lingua) if punizione == "staff" else None
        try:
            if vista is not None:
                await canale.send(embed=embed, view=vista, allowed_mentions=discord.AllowedMentions.none())
            else:
                await canale.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            logger.warning("Spam Trap: log non inviato nel server %s.", guild.id)

    async def _send_ban_dm(self, guild: discord.Guild, user: discord.abc.User) -> bool:
        lingua = await lingua_risposta(guild.id, pubblica=True)
        embed = discord.Embed(
            title=t("traplog_ban_titolo", lingua),
            description=_ban_dm_description(guild.name, lingua),
            color=discord.Color.red(),
        )
        try:
            await user.send(embed=embed)
            return True
        except (discord.Forbidden, discord.HTTPException):
            return False

    async def _build_author_avatar(self, user: discord.abc.User, guild_id: int = 0) -> str | None:
        """
        Scarica l'avatar dell'utente bannato UNA SOLA VOLTA per
        l'intero report (non per ogni messaggio — vedi la nota in
        core/moderazione/spam_trap_transcript.py sul perché ha senso farlo così).
        Restituisce None se il download o l'elaborazione falliscono:
        il transcript deve generarsi comunque, senza avatar, non
        fallire per questo dettaglio accessorio.
        """
        try:
            avatar_bytes = await user.display_avatar.read()
        except discord.HTTPException:
            return None

        thumbnail_bytes = await self._miniatura_sicura(avatar_bytes, "avatar", None, guild_id)
        if thumbnail_bytes is None:
            return None
        return bytes_to_data_uri(thumbnail_bytes)

    @staticmethod
    async def _miniatura_sicura(dati: bytes, nome: str, content_type: str | None, guild_id: int) -> bytes | None:
        """
        D61/D62: i byte di un utente non si decodificano mai nel processo del bot. Li apre il processo a parte
        (sandbox, con limiti di memoria, tempo e pixel) che li ricodifica in PNG; qui si ridimensiona solo
        quella copia, fatta da noi. Sospetta, non analizzata o troppo grande: nessuna miniatura.
        """
        try:
            esito = await analizza_immagine(dati, nome, content_type, guild_id)
        except Exception:  # noqa: BLE001 - il transcript esce comunque, senza miniatura
            logger.warning("Miniatura non fatta: analisi in errore", exc_info=True)
            return None
        if esito.verdetto != PULITA or esito.non_analizzata is not None or not esito.png:
            return None
        return await run_spam_trap_image_task(generate_thumbnail, esito.png)

    async def _build_thumbnails(self, attachments: list[discord.Attachment], guild_id: int = 0) -> list[str]:
        """
        Scarica e rigenera come thumbnail ogni allegato immagine,
        restituendo le data URI pronte per il transcript. Pillow è
        sincrono/CPU-bound: l'elaborazione vera gira in un thread
        separato (core.safe_image.run_spam_trap_image_task: una
        corsia riservata allo spam-trap, che non aspetta dietro i
        comandi /fun — SEC-11, SEC-20) per non bloccare
        l'event loop del bot mentre elabora un'immagine — bloccarlo
        anche solo per una frazione di secondo può causare timeout
        dell'heartbeat verso Discord su un bot con molti server
        attivi insieme. Il canale trappola riceve messaggi da
        chiunque, quindi anche un'immagine "bomba" può arrivare qui
        (vedi core/immagini/safe_image.py).
        """
        data_uris: list[str] = []
        for attachment in attachments:
            if not is_image_attachment(attachment.filename, attachment.content_type):
                continue
            if not is_within_size_limit(attachment.size):
                logger.info(
                    "Allegato immagine troppo grande (%d byte) per la "
                    "thumbnail, saltato: %s",
                    attachment.size,
                    attachment.filename,
                )
                continue
            try:
                image_bytes = await leggi_allegato(attachment)
            except (discord.HTTPException, AllegatiSottoCarico):
                continue  # cancello pieno: niente miniatura di questo allegato

            thumbnail_bytes = await self._miniatura_sicura(
                image_bytes, attachment.filename, attachment.content_type, guild_id
            )
            if thumbnail_bytes is not None:
                data_uris.append(bytes_to_data_uri(thumbnail_bytes))
        return data_uris

    async def _gather_transcript_entries(
        self, guild: discord.Guild, user: discord.abc.User
    ) -> list[TranscriptEntry]:
        lingua_t = await lingua_risposta(guild.id, pubblica=True)
        indexed = await spam_trap_repo.get_all_user_messages(guild.id, user.id)
        entries: list[TranscriptEntry] = []

        # Solo gli ultimi messaggi (ognuno e' una chiamata a Discord prima del
        # ban); i piu' vecchi si dichiarano nel transcript invece di tacerli.
        omessi = max(len(indexed) - MAX_MESSAGGI_TRANSCRIPT, 0)
        if omessi:
            indexed = indexed[-MAX_MESSAGGI_TRANSCRIPT:]
            entries.append(
                TranscriptEntry(
                    timestamp=indexed[0].created_at,
                    author_display_name="iYokai",
                    author_tag="transcript",
                    content=t("traplog_transcript_omessi", lingua_t, n=omessi),
                    is_deleted_source=True,
                )
            )

        for record in indexed:
            channel = guild.get_channel(record.channel_id)
            if channel is None:
                continue
            try:
                fetched = await channel.fetch_message(record.message_id)
                thumbnails = await self._build_thumbnails(fetched.attachments, guild.id)
                entries.append(
                    TranscriptEntry(
                        timestamp=record.created_at,
                        author_display_name=fetched.author.display_name,
                        author_tag=str(fetched.author),
                        content=fetched.content or "",
                        attachment_filenames=[nome_pulito(a.filename) for a in fetched.attachments],
                        attachment_thumbnail_data_uris=thumbnails,
                        is_deleted_source=False,
                    )
                )
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                # Il messaggio non è più recuperabile: lo segnaliamo
                # comunque nel transcript (posizione temporale nota
                # dall'indice), ma senza contenuto.
                entries.append(
                    TranscriptEntry(
                        timestamp=record.created_at,
                        author_display_name=str(user),
                        author_tag=str(user),
                        content="",
                        attachment_filenames=[],
                        is_deleted_source=True,
                    )
                )

        return entries

    async def _purge_supplementary(
        self, guild: discord.Guild, user: discord.abc.User, now: datetime
    ) -> dict[str, int]:
        start, end = purge_window(now)
        indexed = await spam_trap_repo.get_user_messages_in_window(
            guild.id, user.id, start, end
        )
        records = [(m.message_id, m.created_at) for m in indexed]
        bulk_ids, individual_ids = partition_messages_for_deletion(records, now)

        by_channel_bulk: dict[int, list[int]] = defaultdict(list)
        message_channel = {m.message_id: m.channel_id for m in indexed}
        for mid in bulk_ids:
            by_channel_bulk[message_channel[mid]].append(mid)

        deleted_by_channel_name: dict[str, int] = {}

        for channel_id, ids in by_channel_bulk.items():
            channel = guild.get_channel(channel_id)
            if channel is None:
                continue
            for i in range(0, len(ids), 100):
                chunk = ids[i : i + 100]
                try:
                    await bot_roles.cancella_messaggi(
                        channel, [discord.Object(id=mid) for mid in chunk]
                    )
                    deleted_by_channel_name[channel.name] = (
                        deleted_by_channel_name.get(channel.name, 0) + len(chunk)
                    )
                except discord.HTTPException:
                    logger.warning(
                        "Purge bulk fallita per il canale %s (Spam Trap).", channel_id
                    )

        for mid in individual_ids:
            channel_id = message_channel.get(mid)
            if channel_id is None:
                continue
            channel = guild.get_channel(channel_id)
            if channel is None:
                continue
            try:
                msg = await channel.fetch_message(mid)
                await bot_roles.cancella_messaggio(msg)
                deleted_by_channel_name[channel.name] = (
                    deleted_by_channel_name.get(channel.name, 0) + 1
                )
            except (discord.NotFound, discord.HTTPException):
                pass

        await spam_trap_repo.delete_indexed_messages(bulk_ids + individual_ids)
        return deleted_by_channel_name

    async def _cleanup_user_artifacts(
        self, guild: discord.Guild, user: discord.abc.User
    ) -> None:
        try:
            async for entry in guild.audit_logs(
                action=discord.AuditLogAction.webhook_create, user=user, limit=20
            ):
                if isinstance(entry.target, discord.Webhook):
                    try:
                        await entry.target.delete(reason=await motivo_registro(guild, "reg_spam_trap_cleanup_after_spam_trap_ban"))
                    except discord.HTTPException:
                        pass
        except discord.HTTPException:
            logger.warning(
                "Impossibile leggere l'audit log (webhook) nel "
                "server %s.",
                guild.id,
            )

        try:
            async for entry in guild.audit_logs(
                action=discord.AuditLogAction.invite_create, user=user, limit=20
            ):
                if isinstance(entry.target, discord.Invite):
                    try:
                        await entry.target.delete(reason=await motivo_registro(guild, "reg_spam_trap_cleanup_after_spam_trap_ban"))
                    except discord.HTTPException:
                        pass
        except discord.HTTPException:
            logger.warning(
                "Impossibile leggere l'audit log (inviti) nel "
                "server %s.",
                guild.id,
            )

    async def _send_ban_log(
        self,
        guild: discord.Guild,
        user: discord.abc.User,
        case_number: int,
        trigger_content: str,
        invite_code: str | None,
        invite_creator_id: int | None,
        deleted_by_channel: dict[str, int],
        dm_sent: bool,
        propagated_guild_ids: list[int] | None = None,
        *,
        joined_at: datetime | None = None,
        banned_at: datetime | None = None,
    ) -> None:
        config = await spam_trap_repo.get_config(guild.id)
        if config.log_channel_id is None:
            return
        log_channel = guild.get_channel(config.log_channel_id)
        if not isinstance(log_channel, discord.TextChannel):
            return

        lingua = await lingua_risposta(guild.id, pubblica=True)
        embed = discord.Embed(title=t("traplog_titolo", lingua), color=discord.Color.red())
        embed.add_field(name=t("traplog_utente", lingua), value=f"{user.mention} ({user.id})", inline=False)
        embed.add_field(
            name=t("traplog_account_creato", lingua),
            value=discord.utils.format_dt(user.created_at, style="F"),
            inline=True,
        )
        embed.add_field(
            name=t("traplog_entrato", lingua),
            value=discord.utils.format_dt(joined_at, style="F") if joined_at else t("traplog_sconosciuto", lingua),
            inline=True,
        )
        if banned_at is not None:
            embed.add_field(
                name=t("traplog_bannato", lingua), value=discord.utils.format_dt(banned_at, style="F"), inline=True
            )
        embed.add_field(name=t("traplog_caso", lingua), value=f"#{case_number}", inline=True)

        if invite_code is not None:
            creator_mention = f"<@{invite_creator_id}>" if invite_creator_id else t("traplog_sconosciuto_min", lingua)
            embed.add_field(
                name=t("traplog_invito_usato", lingua),
                value=t("traplog_invito_valore", lingua, codice=invite_code, creatore=creator_mention),
                inline=False,
            )
        else:
            embed.add_field(name=t("traplog_invito_usato", lingua), value=t("traplog_invito_ignoto", lingua), inline=False)

        embed.add_field(
            name=t("traplog_contenuto", lingua),
            value=trigger_content[:1000] if trigger_content else t("traplog_contenuto_vuoto", lingua),
            inline=False,
        )

        if deleted_by_channel:
            # Tagliato: un campo tiene 1024 caratteri (LIM-20).
            testo_canali = format_deleted_channels(deleted_by_channel)
        else:
            testo_canali = t("traplog_nessun_cancellato", lingua)
        embed.add_field(name=t("traplog_cancellati", lingua), value=testo_canali, inline=False)

        embed.add_field(
            name=t("traplog_dm", lingua),
            value=t("traplog_dm_inviato" if dm_sent else "traplog_dm_fallito", lingua),
            inline=True,
        )

        if propagated_guild_ids:
            embed.add_field(
                name=t("traplog_ban_globale", lingua),
                value=t("traplog_propagato", lingua, n=len(propagated_guild_ids)),
                inline=True,
            )

        try:
            await bot_roles.scrivi(log_channel, embed=embed)
        except discord.HTTPException:
            logger.warning(
                "Impossibile scrivere il log del ban (caso %s) nel server %s.",
                case_number,
                guild.id,
            )

    # ================================================================
    # Ban appeal
    # ================================================================
    async def _handle_possible_appeal(self, message: discord.Message) -> None:
        user = message.author

        # SEC-12: al massimo un DM elaborato ogni 30 secondi per
        # utente — senza questo, chiunque può inondare il bot di DM e
        # fargli ripetere la query sui casi attivi (e il resto del
        # flusso) ad ogni singolo messaggio.
        # BUG-22: i DM scartati qui NON vengono registrati, quindi
        # l'attesa parte sempre dall'ultimo DM elaborato.
        if not limite_dm_appello.puo_elaborare(
            user.id, datetime.now(timezone.utc), DM_APPEAL_PROCESSING_COOLDOWN_SECONDS
        ):
            return

        # SEC-12: UNA query su tutti i server insieme (indice
        # dedicato in moderation_repo), non un giro su ognuno di
        # quelli con cui il bot condivide una guild — con migliaia di
        # server sarebbe una query per ogni singolo DM ricevuto.
        # action_type=BAN_ACTION_TYPE ("spam_trap_ban") esclude già i
        # ban normali (/ban usa action_type="ban"): solo i ban
        # scattati dalla trappola contano come appello qui.
        casi_attivi = await moderation_repo.get_active_cases_for_user_across_guilds(
            user.id, BAN_ACTION_TYPE
        )
        # BUG-24: un server conta una volta sola, col suo caso più
        # recente — due casi attivi nello stesso server non sono "ban
        # su più server".
        candidati: list[tuple[discord.Guild, object]] = []
        for case in latest_case_per_guild(casi_attivi):
            guild = self.bot.get_guild(case.guild_id)
            if guild is not None:
                candidati.append((guild, case))

        if not candidati:
            # NF-30: forse è un ban manuale con gli appelli accesi; altrimenti il DM si ignora.
            await offri_appello_in_dm(self.bot, user, message.channel)
            return

        if len(candidati) > 1:
            corrispondenti = [
                gc for gc in candidati if gc[0].name.lower() in (message.content or "").lower()
            ]
            if len(corrispondenti) == 1:
                candidati = corrispondenti
            else:
                nomi = ", ".join(g.name for g, _ in candidati)
                await message.channel.send(t("trap_appello_server_multipli", await lingua_risposta(None, message.author.id), nomi=nomi))
                # Il bot ha appena fatto una domanda: la risposta non
                # deve essere scartata dal limite dei 30 secondi.
                limite_dm_appello.dimentica(user.id)
                return

        guild, case = candidati[0]

        last_appeal = await spam_trap_repo.get_last_appeal(guild.id, user.id)
        if not can_appeal(last_appeal):
            await message.channel.send(t("trap_appello_limite", await lingua_risposta(None, user.id)))
            return

        config = await spam_trap_repo.get_config(guild.id)
        log_channel = guild.get_channel(config.log_channel_id) if config.log_channel_id else None
        if not isinstance(log_channel, discord.TextChannel):
            await message.channel.send(t("trap_appello_staff_irraggiungibile", await lingua_risposta(None, user.id)))
            return

        incident = await spam_trap_repo.get_incident_by_case(guild.id, case.case_number)

        try:
            thread = await log_channel.create_thread(
                name=f"appeal-case-{case.case_number}",
                type=discord.ChannelType.private_thread,
                reason=await motivo_registro(guild, "reg_spam_trap_ban_appeal_from", user=user),
            )
        except discord.HTTPException:
            await message.channel.send(t("trap_appello_thread", await lingua_risposta(None, user.id)))
            return

        lingua_staff = await lingua_risposta(guild.id, pubblica=True)
        testo_appello = (message.content or t("traplog_nessun_testo", lingua_staff))[:MAX_TESTO_APPELLO]
        descrizione = t("traplog_appello_descr", lingua_staff, mention=user.mention, id=user.id, testo=testo_appello)

        files = []
        if incident is not None and incident.transcript_html:
            contenuto = incident.transcript_html.encode("utf-8")
            limite = min(MAX_TRANSCRIPT_BYTES, guild.filesize_limit)
            if len(contenuto) <= limite:
                files.append(
                    discord.File(
                        io.BytesIO(contenuto),
                        filename=f"transcript-case-{case.case_number}.html",
                    )
                )
            else:
                descrizione += t("traplog_transcript_grande", lingua_staff, mb=f"{len(contenuto) / 1024 / 1024:.1f}")

        appeal_embed = discord.Embed(
            title=t("traplog_appello_titolo", lingua_staff, case_number=case.case_number),
            description=descrizione,
            color=discord.Color.gold(),
        )
        view = AppealActionsView(guild.id, case.case_number, user.id, lingua=lingua_staff)

        try:
            await thread.send(embed=appeal_embed, view=view, files=files)
        except discord.HTTPException:
            # L'appello non è arrivato allo staff: niente blocco di 24
            # ore, l'utente può riprovare. Il thread vuoto si toglie.
            logger.warning(
                "Invio dell'appello fallito (caso %s, server %s).", case.case_number, guild.id
            )
            try:
                await thread.delete()
            except discord.HTTPException:
                pass
            await message.channel.send(t("trap_appello_non_consegnato", await lingua_risposta(None, user.id)))
            return

        # Solo ora che lo staff ha ricevuto l'appello parte il blocco
        # di 24 ore.
        await spam_trap_repo.set_last_appeal(guild.id, user.id, datetime.now(timezone.utc))

        await message.channel.send(t("trap_appello_inviato", await lingua_risposta(None, user.id)))


async def setup(bot: commands.Bot) -> None:
    registry.register(
        PremiumModule(
            name=MODULE_SPAM_TRAP,
            display_name="Spam Trap",
            category="security",
            description="Canale trappola con ban istantaneo, purge e appeal.",
            premium_capable=True,
        )
    )
    await bot.add_cog(SpamTrapCog(bot))
    # I bottoni degli appelli già aperti devono rispondere anche dopo
    # un riavvio: va registrato a ogni avvio.
    bot.add_dynamic_items(AppealButton, StaffDecisionButton)
