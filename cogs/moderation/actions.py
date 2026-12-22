"""
cogs/moderation/actions.py
=============================
Azioni di moderazione base: warn, kick, ban, unban, tempban, timeout,
untimeout. Modulo SEMPRE GRATUITO (MODULE_ACTIONS, premium_capable=
False), coerente con lo schema di progetto ("Azioni base" è [Free]).

Ogni comando segue lo stesso schema:
  1. ensure_module_enabled — il server ha attivato la moderazione?
  2. check_can_moderate — chi comanda può agire su questo bersaglio?
     (gerarchia ruoli, owner, bot stesso — vedi core/base/permissions.py)
  3. `defer()` prima di parlare con Discord (kick, ban, tempban)
  4. azione vera su Discord (kick/ban/timeout...)
  5. solo se l'azione è riuscita: caso, log, DM all'utente, risposta
Funzioni coperte: SPEC §5.1, §5.8, §5.9, §5.10

Il tempban è l'unico caso "speciale": non esiste un ban a tempo
nativo su Discord, quindi banniamo normalmente e PIANIFICHIAMO lo
sblocco tramite core/base/scheduler.py, che sopravvive a un riavvio del
bot (vedi quel file per il perché serve, non un semplice
asyncio.sleep). Tre modi (#138): fuori, fuori con rientro (invito mandato
prima del ban, ruoli ridati al ritorno), isolamento (resta nel server,
vede un solo canale). Lo stato (ruoli veri) si salva prima dell'azione; ogni nuovo
caso cancella la scadenza del precedente. Funzioni coperte anche: SPEC §5.11, §5.12, parte E (D15: scadenze via iYokai Mod).

Un warn dato a mano sale la scala di escalation, se il server l'ha
scelto (M 1.10), solo con azioni che il moderatore potrebbe fare da sé;
dai warn in massa non partono mai kick e ban (D29).

Azioni su più utenti insieme (MOD-002…006): ban (anche di chi non è nel
server, con il ban in blocco di Discord), unban, kick, timeout e warn; un
caso per utente, un solo riepilogo nel log. Chi non si può moderare viene
saltato con il motivo. `/mod-ban massa entrati` (MOD-007): ban o kick di chi è
entrato negli ultimi minuti, dopo una conferma; tetto 200, pausa, stop dopo tre 403.

Opzioni dei comandi (MOD-009, 011, 058, 065, 116): motivo facoltativo nella firma
(l'obbligo lo decide il server), motivi pronti dal completamento, `dm` sì/no,
giorni di messaggi nel tempban, messaggi cancellati al kick.

Con la soglia scelta dal server (MOD-036) chi riceve un warn avendone già troppi
fa scattare un avviso allo staff nel log di moderazione, senza punire.
"""

from __future__ import annotations

import asyncio
import datetime
import logging
import time
from dataclasses import dataclass

import discord
from discord import app_commands
from discord.ext import commands

from core import bot_roles
from core.command_groups import CogConGruppi, comando_di_gruppo

from core import moderation_archivio_utente as archivio_utente
from core import moderation_dm, moderation_opzioni, moderation_registro_chat as registro_chat
from core.database import db
from core.i18n import lingua_interazione, lingua_risposta, t, testo_errore, testo_per
from core.repositories.moderation_repo import moderation_repo
from core.scheduler import scheduler, in_seconds
from core.tempban_logic import (
    MODO_FUORI,
    MODO_ISOLAMENTO,
    MODO_RIENTRO,
    ruoli_da_salvare,
    ruoli_da_tenere_in_isolamento,
    testo_fine,
)
from cogs.moderation import _tempban_modes as tempban_modes
from cogs.moderation.ban_appeal import vista_appello, vista_appello_timeout
from cogs.automod.escalation import scala_per_warn_manuale
from core.spam_trap_logic import BAN_ACTION_TYPE as SPAM_TRAP_BAN_ACTION_TYPE
from cogs.moderation.ricerca import completa_ban
from core.moderation_conferma import conferma_sanzione, invia_esito
from core.command_access import Livello, autocomplete_protetto, puo_usare
from core.repositories.invite_stats_repo import invite_stats_repo
from cogs.moderation._shared import (
    MODULE_ACTIONS,
    ensure_module_enabled,
    check_can_moderate,
    try_dm,
    try_dm_message,
    delete_dm,
    audit_reason,
    parse_duration,
    format_duration,
    risolvi_motivo,
    completa_motivo,
    Reason,
    actor_from_member,
    motivo_immune,
    post_to_mod_log,
)
from core.premium import PremiumModule, registry
from core.moderation_bulk_logic import (
    MAX_TESTO_UTENTI, MAX_USI_ORA, MAX_UTENTI_MASSA, leggi_utenti, prenota_uso, riepilogo,
)
from core.permissions import can_moderate
from core import moderazione_canali_logic
from core.ui_base import BaseView
from cogs.security.global_ban import revoca_ban_propagati
from core.motivi_salvati import motivo_registro

logger = logging.getLogger("iyokai.moderation.actions")

# action_type registrato nello scheduler per il tempban automatico.
# Costante qui perché serve sia a create_case (usa lo stesso testo
# come action_type del CASO, per coerenza nello storico) sia
# all'handler registrato in setup().
TEMPBAN_ACTION_TYPE = "tempban"
SCHEDULED_TEMPBAN_EXPIRE = "moderation_tempban_expire"


def ban_del_caso(motivo_del_ban: str | None, motivo_del_caso: str | None) -> bool:
    """Il ban che c'è adesso è quello messo dal caso del tempban: stesso motivo (Discord lo taglia a 512)."""
    return (motivo_del_ban or "")[:512] == (motivo_del_caso or "")[:512]

# Timeout nativo di Discord: massimo 28 giorni, oltre l'API rifiuta
# la richiesta. Lo controlliamo PRIMA di chiamare Discord per dare
# un messaggio chiaro invece di un errore HTTP criptico.
MAX_TIMEOUT_SECONDS = 28 * 86400

async def _avvisa_staff_se_troppi_warn(guild: discord.Guild, member: discord.abc.User) -> None:
    """MOD-036: avviso nel log di moderazione se i warn attivi superano la soglia del server."""
    soglia = (await moderation_opzioni.leggi(guild.id)).avviso_warn
    if not soglia:
        return
    totali = await moderation_repo.count_active_cases(guild.id, member.id, "warn")
    if not moderation_opzioni.avviso_warn_scatta(totali, soglia):
        return
    lingua = await lingua_risposta(guild.id, pubblica=True)
    embed = discord.Embed(
        title=t("modact_troppi_warn_titolo", lingua),
        description=t("modact_troppi_warn_descr", lingua, mention=member.mention, id=member.id, totali=totali, soglia=soglia),
        color=discord.Color.orange(),
    )
    await post_to_mod_log(guild, embed)


def _case_embed(
    title: str,
    color: discord.Color,
    target: discord.abc.User,
    moderator: discord.abc.User,
    reason: str | None,
    case_number: int | None,
    extra_field: tuple[str, str] | None = None,
    lingua: str = "it",
) -> discord.Embed:
    embed = discord.Embed(title=title, color=color)
    embed.add_field(name=t("modact_utente", lingua), value=f"{target.mention} ({target.id})", inline=False)
    embed.add_field(name=t("modact_moderatore", lingua), value=moderator.mention, inline=True)
    if case_number is not None:
        embed.add_field(name=t("modact_caso", lingua), value=f"#{case_number}", inline=True)
    if extra_field:
        embed.add_field(name=extra_field[0], value=extra_field[1], inline=True)
    embed.add_field(name=t("modact_motivo", lingua), value=reason or t("modact_nessun_motivo", lingua), inline=False)
    return embed


async def _log_e_risposta(
    interaction: discord.Interaction, embed: discord.Embed, dm_inviato: bool
) -> None:
    """
    Ultimi passi di una sanzione già riuscita e già registrata: log e
    risposta al moderatore. Il DM è partito prima dell'azione (dopo un
    kick o un ban non c'è più un server in comune): se non è arrivato
    lo diciamo al moderatore.
    """
    await post_to_mod_log(interaction.guild, embed)
    nota = None if dm_inviato else await testo_per(interaction, "actions_non_stato_possibile_notificare_utente", pubblica=True)
    await invia_esito(interaction, embed, seguito=True, nota=nota)


PAUSA_ENTRATI = 0.3  # secondi fra due espulsioni (limite di frequenza di Discord)
MAX_403_DI_FILA = 3
SECONDI_CONFERMA_ENTRATI = 60
AZIONI_ENTRATI = {"ban": "ban_members", "kick": "kick_members"}


class ConfermaEntrati(BaseView):
    """MOD-007: mostra quanti sono e aspetta «Conferma» di chi ha dato il comando (60 secondi)."""

    def __init__(self, cog, autore_id: int, membri: list, azione: str, reason: str, minuti: int, lingua: str = "it") -> None:
        super().__init__(timeout=SECONDI_CONFERMA_ENTRATI)
        self.conferma.label = t("btn_conferma", lingua)
        self.annulla.label = t("btn_annulla", lingua)
        self.cog = cog
        self.autore_id = autore_id
        self.membri = membri
        self.azione = azione
        self.reason = reason
        self.minuti = minuti
        self._partita = False

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        if interaction.user.id != self.autore_id:
            await interaction.response.send_message(await testo_per(interaction, "actions_entrati_solo_chi_comanda"), ephemeral=True)
            return False
        return True

    async def on_timeout(self) -> None:
        self.stop()

    @discord.ui.button(style=discord.ButtonStyle.danger)
    async def conferma(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await self.esegui(interaction)

    @discord.ui.button(style=discord.ButtonStyle.secondary)
    async def annulla(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        self.stop()
        await interaction.response.edit_message(content=await testo_per(interaction, "actions_entrati_annullato"), view=None)

    async def esegui(self, interaction: discord.Interaction) -> None:
        if self._partita:  # un doppio clic non deve ripetere l'azione
            return
        self._partita = True
        self.stop()
        # tra il comando e il tasto il ruolo o il permesso possono essere stati tolti: si ricontrollano entrambi
        permesso = AZIONI_ENTRATI[self.azione]
        if not await puo_usare(interaction, Livello.MODBAN) or not getattr(interaction.user.guild_permissions, permesso, False):
            await interaction.response.edit_message(
                content=await testo_per(interaction, "actions_entrati_permesso", permesso=permesso), view=None)
            return
        await interaction.response.edit_message(content="...", view=None)
        await self.cog._esegui_entrati(interaction, self.membri, self.azione, self.reason)


MAX_CANCELLA_AL_KICK = 100
LETTURA_CANCELLA_AL_KICK = 200  # messaggi letti dal canale per trovare quelli del membro


async def _puo_cancellare_qui(interaction: discord.Interaction) -> bool:
    """MOD-011: per cancellare i messaggi servono «Gestire i messaggi» a chi comanda e al bot, in questo canale."""
    canale = interaction.channel
    if not isinstance(canale, (discord.TextChannel, discord.Thread, discord.VoiceChannel, discord.StageChannel)):
        await interaction.response.send_message(await testo_per(interaction, "actions_cancella_canale_non_valido"), ephemeral=True)
        return False
    for chi, chiave in ((interaction.user, "actions_cancella_senza_permesso_tuo"), (interaction.guild.me, "actions_cancella_senza_permesso_bot")):
        permessi = canale.permissions_for(chi)
        if not (permessi.manage_messages and permessi.view_channel):
            await interaction.response.send_message(await testo_per(interaction, chiave), ephemeral=True)
            return False
    return True


async def _cancella_messaggi_di(canale, user_id: int, quanti: int) -> int:
    """MOD-011: cancella gli ultimi `quanti` messaggi di `user_id` (letti gli ultimi 200, più giovani di 14 giorni)."""
    limite = discord.utils.utcnow() - datetime.timedelta(days=13, hours=23)
    trovati: list[discord.Message] = []
    try:
        async for messaggio in canale.history(limit=LETTURA_CANCELLA_AL_KICK, after=limite, oldest_first=False):
            if messaggio.author.id == user_id:
                trovati.append(messaggio)
                if len(trovati) >= quanti:
                    break
        if len(trovati) == 1:
            await trovati[0].delete()
        elif trovati:
            await canale.delete_messages(trovati)
    except discord.HTTPException:
        return 0
    return len(trovati)


@dataclass(frozen=True)
class _PianoTempban:
    """Cosa serve a un ban a tempo: il ruolo e il canale per l'isolamento, o l'invito per il rientro."""

    modo: str
    ruolo: discord.Role | None = None
    canale: discord.abc.Messageable | None = None
    canali_non_nascosti: int = 0
    invito: discord.Invite | None = None
    oauth_rientro: bool = False

    @property
    def isolamento(self) -> bool:
        return self.modo == MODO_ISOLAMENTO

    @property
    def codice_invito(self) -> str | None:
        return self.invito.code if self.invito else None


class ModerationActionsCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def _chiudi_sanzioni_a_tempo(
        self, guild: discord.Guild, user_id: int, moderatore_id: int
    ) -> None:
        """
        Un ban o un kick diretto sostituisce un isolamento o un tempban in corso:
        via scadenza, stato, invito di rientro e caso (altrimenti un `/mod-ban unban`
        successivo prenderebbe la strada dell'isolamento e non sbannerebbe).
        """
        stato = await moderation_repo.get_tempban_state(guild.id, user_id)
        await moderation_repo.cancel_tempban_jobs(guild.id, user_id)
        if stato is None:
            return
        await moderation_repo.delete_tempban_state(guild.id, user_id)
        await tempban_modes.cancella_invito_per_codice(self.bot, stato["invito_codice"], guild.id)
        if stato["case_number"] is not None:
            await moderation_repo.revoke_case(guild.id, stato["case_number"], moderatore_id)

    async def _dopo_unban(self, client, guild_id: int, uid: int, moderatore_id: int, stato) -> None:
        """Pulizia dopo uno sban riuscito: casi, scadenze, stato del tempban, appelli."""
        # Revoca l'ultimo caso attivo di tipo ban O tempban per
        # questo utente, qualunque dei due sia: get_latest_active_case
        # richiede un action_type preciso, quindi controlliamo
        # entrambi in ordine.
        for action_type in ("ban", TEMPBAN_ACTION_TYPE):
            case = await moderation_repo.get_latest_active_case(guild_id, uid, action_type)
            if case is not None:
                await moderation_repo.revoke_case(guild_id, case.case_number, moderatore_id)
                break

        # La scadenza automatica non serve più (e non deve toccare un caso nuovo).
        await moderation_repo.cancel_tempban_jobs(guild_id, uid)

        # Tempban con rientro sbannato a mano: al ritorno riprende i ruoli.
        if stato is not None:
            await moderation_repo.mark_tempban_state_expired(guild_id, uid)
            await tempban_modes.cancella_invito_per_codice(client, stato["invito_codice"], guild_id)
        await moderation_repo.close_open_appeals(guild_id, uid, moderatore_id)

        # BUG-24: anche i ban scattati dallo spam-trap. Tutti quelli
        # attivi, non solo l'ultimo: se restassero, l'utente
        # risulterebbe ancora bannato per l'appello in DM.
        await moderation_repo.revoke_active_cases_for_user(
            guild_id, uid, SPAM_TRAP_BAN_ACTION_TYPE, moderatore_id
        )

    # ================================================================
    # /warn
    # ================================================================
    @comando_di_gruppo(
        "mod-sanzioni",
        nome="warn",
        descrizione="Assegna un warn a un membro.",
    )
    @app_commands.describe(member="Il membro da avvisare", reason="Motivo del warn (anche un motivo pronto)", dm="Mandare il DM all'utente? Vuoto: come impostato per il server")
    @app_commands.autocomplete(reason=completa_motivo)
    async def warn(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: Reason | None = None,
        dm: bool | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_ACTIONS):
            return
        reason = await risolvi_motivo(interaction, reason)
        if reason is None:
            return
        if not await check_can_moderate(interaction, member):
            return
        interaction = await conferma_sanzione(interaction, member, "warn", reason, livello=Livello.MOD)
        if interaction is None:
            return
        await interaction.response.defer()  # caso, registro chat e archivio possono superare i 3 secondi

        case_number = await moderation_repo.create_case(
            guild_id=interaction.guild.id,
            user_id=member.id,
            moderator_id=interaction.user.id,
            action_type="warn",
            reason=reason,
        )
        await registro_chat.salva(interaction, case_number)  # MOD-051
        await archivio_utente.salva(interaction.guild.id, case_number, member.id)  # LOG-029

        embed = _case_embed(
            "⚠️ Warn", discord.Color.yellow(), member, interaction.user, reason, case_number,
            lingua=await lingua_risposta(interaction.guild.id, pubblica=True),
        )
        await invia_esito(interaction, embed, seguito=True)
        dm_embed = await moderation_dm.costruisci(
            interaction.guild, "warn", titolo="⚠️ Warn", colore=discord.Color.yellow(), moderatore=interaction.user,
            motivo=reason, caso=case_number,
        )
        await try_dm(member, dm_embed, azione="warn", guild_id=interaction.guild.id, forza=dm)
        await post_to_mod_log(interaction.guild, embed)
        # M 1.10: se il server l'ha scelto, il warn sale la scala di escalation.
        await _avvisa_staff_se_troppi_warn(interaction.guild, member)
        esito_scala = await scala_per_warn_manuale(self.bot, member, case_number, moderatore=interaction.user)
        if esito_scala:
            await interaction.followup.send(esito_scala, ephemeral=True)

    # ================================================================
    # /kick
    # ================================================================
    @comando_di_gruppo(
        "mod-ban",
        nome="kick",
        descrizione="Espelle un membro dal server.",
    )
    @app_commands.describe(
        member="Il membro da espellere",
        reason="Motivo dell'espulsione (anche un motivo pronto)",
        cancella_messaggi="Cancella i suoi ultimi N messaggi in questo canale (0-100, solo quelli di meno di 14 giorni)",
        dm="Mandare il DM all'utente? Vuoto: come impostato per il server",
    )
    @app_commands.autocomplete(reason=completa_motivo)
    async def kick(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: Reason | None = None,
        cancella_messaggi: app_commands.Range[int, 0, MAX_CANCELLA_AL_KICK] | None = None,
        dm: bool | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_ACTIONS):
            return
        reason = await risolvi_motivo(interaction, reason)
        if reason is None:
            return
        if not await check_can_moderate(interaction, member):
            return
        interaction = await conferma_sanzione(interaction, member, "kick", reason, livello=Livello.MODBAN)
        if interaction is None:
            return
        if cancella_messaggi and not await _puo_cancellare_qui(interaction):
            return

        await interaction.response.defer()

        # Il DM parte prima (dopo il kick non arriverebbe); il caso e il
        # log partono solo se l'azione è riuscita (LIM-8).
        dm_inviato = await try_dm_message(
            member,
            await moderation_dm.costruisci(
                interaction.guild, "kick", titolo="👢 Kick", colore=discord.Color.orange(), moderatore=interaction.user, motivo=reason
            ),
            azione="kick", guild_id=interaction.guild.id, forza=dm,
        )
        try:
            await member.kick(reason=reason)
        except discord.HTTPException:
            await delete_dm(dm_inviato)
            await interaction.followup.send(
                await testo_per(interaction, "actions_non_sono_riuscito_espellere_questo"),
                ephemeral=True,
            )
            return

        case_number = await moderation_repo.create_case(
            guild_id=interaction.guild.id,
            user_id=member.id,
            moderator_id=interaction.user.id,
            action_type="kick",
            reason=reason,
        )
        await registro_chat.salva(interaction, case_number)  # MOD-051
        await archivio_utente.salva(interaction.guild.id, case_number, member.id)  # LOG-029
        await self._chiudi_sanzioni_a_tempo(interaction.guild, member.id, interaction.user.id)
        embed = _case_embed(
            "👢 Kick", discord.Color.orange(), member, interaction.user, reason, case_number,
            lingua=await lingua_risposta(interaction.guild.id, pubblica=True),
        )
        if cancella_messaggi:
            cancellati = await _cancella_messaggi_di(interaction.channel, member.id, cancella_messaggi)
            embed.add_field(
                name=await testo_per(interaction, "actions_messaggi_cancellati", pubblica=True), value=str(cancellati), inline=True
            )
        await _log_e_risposta(interaction, embed, dm_inviato is not None)

    # ================================================================
    # /ban
    # ================================================================
    @comando_di_gruppo(
        "mod-ban",
        nome="ban",
        descrizione="Banna permanentemente un membro.",
    )
    @app_commands.describe(
        member="Il membro da bannare",
        reason="Motivo del ban",
        delete_message_days="Giorni di messaggi da cancellare (0-7). Vuoto: quelli di /mod-sanzioni opzioni",
        dm="Mandare il DM all'utente? Vuoto: come impostato per il server",
        appello="No: ban senza possibilità di appello (niente bottone nel messaggio privato)",
    )
    @app_commands.autocomplete(reason=completa_motivo)
    async def ban(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: Reason | None = None,
        delete_message_days: app_commands.Range[int, 0, 7] | None = None,
        dm: bool | None = None,
        appello: bool = True,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_ACTIONS):
            return
        reason = await risolvi_motivo(interaction, reason)
        if reason is None:
            return
        if not await check_can_moderate(interaction, member):
            return
        interaction = await conferma_sanzione(interaction, member, "ban", reason, livello=Livello.MODBAN)
        if interaction is None:
            return

        await interaction.response.defer()
        if delete_message_days is None:  # MOD-010: valore del server
            delete_message_days = (await moderation_opzioni.leggi(interaction.guild.id)).giorni_ban

        dm_inviato = await try_dm_message(
            member,
            await moderation_dm.costruisci(
                interaction.guild, "ban", titolo="🔨 Ban", colore=discord.Color.red(), moderatore=interaction.user, motivo=reason
            ),
            view=await vista_appello(interaction.guild.id) if appello else None,
            azione="ban", guild_id=interaction.guild.id, forza=dm,
        )
        try:
            await member.ban(
                reason=reason,
                delete_message_seconds=delete_message_days * 86400,
            )
        except discord.HTTPException:
            await delete_dm(dm_inviato)
            await interaction.followup.send(await testo_per(interaction, "modact_ban_fallito"), ephemeral=True)
            return

        case_number = await moderation_repo.create_case(
            guild_id=interaction.guild.id,
            user_id=member.id,
            moderator_id=interaction.user.id,
            action_type="ban",
            reason=reason,
        )
        await registro_chat.salva(interaction, case_number)  # MOD-051
        await archivio_utente.salva(interaction.guild.id, case_number, member.id)  # LOG-029
        if not appello:  # MOD-008
            await moderation_repo.segna_senza_appello(interaction.guild.id, case_number)
        await self._chiudi_sanzioni_a_tempo(interaction.guild, member.id, interaction.user.id)
        embed = _case_embed(
            "🔨 Ban", discord.Color.red(), member, interaction.user, reason, case_number,
            lingua=await lingua_risposta(interaction.guild.id, pubblica=True),
        )
        await _log_e_risposta(interaction, embed, dm_inviato is not None)

    # ================================================================
    # /tempban (con rientro o in isolamento, #138)
    # ================================================================
    @comando_di_gruppo(
        "mod-ban",
        nome="tempban",
        descrizione="Banna un membro per una durata definita.",
    )
    @app_commands.describe(
        member="Il membro da bannare temporaneamente",
        duration="Durata, es. 7d, 12h, 30m",
        reason="Motivo del ban",
        modo="Fuori dal server, fuori con invito e ruoli al rientro, oppure isolamento",
        giorni_messaggi="Giorni di messaggi da cancellare (0-7). Vuoto: quelli di /mod-sanzioni opzioni",
        dm="Mandare il DM all'utente? Vuoto: come impostato per il server",
        appello="No: tempban senza possibilità di appello (niente bottone nel messaggio privato)",
    )
    @app_commands.choices(
        modo=[
            app_commands.Choice(name="Fuori dal server", value=MODO_FUORI),
            app_commands.Choice(name="Fuori, con invito e ruoli al rientro", value=MODO_RIENTRO),
            app_commands.Choice(name="Isolamento: resta, vede un solo canale", value=MODO_ISOLAMENTO),
        ]
    )
    @app_commands.autocomplete(reason=completa_motivo)
    async def tempban(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        duration: app_commands.Range[str, 1, 20],
        reason: Reason | None = None,
        modo: str = MODO_FUORI,
        giorni_messaggi: app_commands.Range[int, 0, 7] | None = None,
        dm: bool | None = None,
        appello: bool = True,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_ACTIONS):
            return
        reason = await risolvi_motivo(interaction, reason)
        if reason is None:
            return
        if not await check_can_moderate(interaction, member):
            return
        interaction = await conferma_sanzione(interaction, member, "tempban", reason, livello=Livello.MODBAN)
        if interaction is None:
            return

        try:
            duration_seconds = parse_duration(duration)
        except ValueError as exc:
            await interaction.response.send_message(testo_errore(exc, await lingua_interazione(interaction)), ephemeral=True)
            return

        await interaction.response.defer()
        guild = interaction.guild
        fine = in_seconds(duration_seconds)
        piano = await self._prepara_tempban(interaction, member, modo, fine)
        if piano is None:
            return

        lingua = await lingua_risposta(guild.id, pubblica=True)
        fine_testo = testo_fine(int(fine.timestamp()))
        titolo = t("modact_titolo_isolamento" if piano.isolamento else "modact_titolo_tempban", lingua)
        extra_dm = [(t("modact_fine", lingua), fine_testo)]
        if piano.invito is not None:
            extra_dm.append((t("modact_invito_rientro", lingua), piano.invito.url))
        dm_inviato = await try_dm_message(
            member,
            await moderation_dm.costruisci(
                guild, "tempban", titolo=titolo, colore=discord.Color.dark_red(), moderatore=interaction.user,
                motivo=reason, durata_s=duration_seconds, extra=tuple(extra_dm),
            ),
            view=None if modo != MODO_FUORI or not appello else await vista_appello(guild.id),
            azione="tempban", guild_id=guild.id, forza=dm,
        )

        precedente = await moderation_repo.get_tempban_state(guild.id, member.id)
        if not await self._applica_tempban(member, piano, precedente, fine, reason, giorni_messaggi):
            await delete_dm(dm_inviato)
            await interaction.followup.send(await testo_per(interaction, "modact_ban_fallito"), ephemeral=True)
            return
        case_number = await self._registra_tempban(
            guild, member, interaction.user, piano, precedente, fine, reason, duration_seconds, appello
        )

        if piano.isolamento and piano.canale is not None:
            try:
                await piano.canale.send(
                    t("modact_isolato_fino", lingua, mention=member.mention, fine=fine_testo, reason=reason)
                )
            except discord.HTTPException:
                logger.warning("Isolamento: messaggio nel canale non inviato (server %s).", guild.id)

        embed = _case_embed(
            titolo, discord.Color.dark_red(), member, interaction.user, reason, case_number,
            extra_field=(t("modact_durata", lingua), format_duration(duration_seconds, lingua)), lingua=lingua,
        )
        embed.add_field(name=t("modact_fine", lingua), value=fine_testo, inline=False)
        await _log_e_risposta(interaction, embed, dm_inviato is not None)
        if piano.canali_non_nascosti:
            await interaction.followup.send(
                await testo_per(
                    interaction, "actions_attenzione_canali_non_sono_stati", canali_non_nascosti=piano.canali_non_nascosti
                ),
                ephemeral=True,
            )
        if dm_inviato is None and piano.invito is not None:
            # DM chiuso: l'invito (non scade, un solo uso) non deve restare
            # orfano. Lo vede solo il moderatore, che lo gira all'utente.
            await interaction.followup.send(
                await testo_per(
                    interaction, "actions_messaggio_privato_non_consegnato_invito",
                    mention=member.mention, url=piano.invito.url,
                ),
                ephemeral=True,
            )

    async def _prepara_tempban(self, interaction, member, modo: str, fine) -> _PianoTempban | None:
        """Tutto ciò che serve prima di toccare l'utente. None: non si può fare, e la risposta è già partita."""
        guild = interaction.guild
        if modo == MODO_ISOLAMENTO:  # ruolo e canale pronti prima di togliere i ruoli
            preparati = await tempban_modes.prepara_isolamento(guild)
            if preparati is None:
                await interaction.followup.send(
                    await testo_per(interaction, "actions_non_sono_riuscito_preparare_ruolo"), ephemeral=True
                )
                return None
            ruolo, canale, non_nascosti = preparati
            return _PianoTempban(modo, ruolo=ruolo, canale=canale, canali_non_nascosti=non_nascosti)
        if modo == MODO_RIENTRO:
            # L'invito si crea e si manda PRIMA del ban (dopo, il DM non parte
            # più). Vale oltre la scadenza: non scade, un solo uso.
            invito = await tempban_modes.crea_invito(guild)
            oauth = await tempban_modes.rientro_oauth_possibile(guild.id, member.id, fine)
            if invito is None and not oauth:
                # Senza invito e senza autorizzazione l'utente non potrebbe più
                # rientrare: si ferma prima di bannare.
                await interaction.followup.send(
                    await testo_per(interaction, "actions_non_posso_creare_un_invito"), ephemeral=True
                )
                return None
            return _PianoTempban(modo, invito=invito, oauth_rientro=oauth)
        return _PianoTempban(modo)

    async def _ruoli_del_tempban(self, member, piano: _PianoTempban, precedente) -> tuple[list[int], list]:
        """Gli ID dei ruoli da ridare alla fine e, per l'isolamento, i ruoli che l'utente tiene adesso."""
        # Mai il ruolo di isolamento. Se l'utente è già isolato, i suoi ruoli
        # veri stanno nello stato precedente: si tengono (un secondo isolamento
        # o tempban non deve perderli).
        guild = member.guild
        ruolo_iso_id = piano.ruolo.id if piano.ruolo else await db.get_guild_setting(
            guild.id, tempban_modes.SETTING_ISOLAMENTO_RUOLO
        )
        info = tempban_modes.info_ruoli(member.roles)
        salvati = [i for i in ruoli_da_salvare(info) if i != ruolo_iso_id]
        if precedente is not None and precedente["modo"] == MODO_ISOLAMENTO and not precedente["scaduto"]:
            salvati = list(dict.fromkeys([*precedente["ruoli"], *salvati]))
        if not piano.isolamento:
            return salvati, []
        tenuti = ruoli_da_tenere_in_isolamento(info, guild.me.top_role.position)
        nuovi = [r for r in member.roles if r.id in tenuti] + [piano.ruolo]
        return [i for i in salvati if i not in tenuti], nuovi

    async def _applica_tempban(self, member, piano: _PianoTempban, precedente, fine, reason, giorni_messaggi) -> bool:
        """Isola o banna. Se Discord rifiuta rimette tutto com'era e risponde False."""
        guild = member.guild
        salvati, nuovi = await self._ruoli_del_tempban(member, piano, precedente)
        # Lo stato si salva PRIMA dell'azione che non si può disfare (togliere i
        # ruoli o bannare): se qualcosa si ferma dopo, i ruoli non sono persi.
        if piano.modo != MODO_FUORI:
            await moderation_repo.save_tempban_state(
                guild.id, member.id, piano.modo, salvati, fine,
                invito_codice=piano.codice_invito, case_number=None, oauth_rientro=piano.oauth_rientro,
            )
        try:
            if piano.isolamento:
                await member.edit(
                    roles=nuovi, reason=audit_reason(await motivo_registro(guild, "reg_actions_isolamento", reason=reason))
                )
            else:
                if giorni_messaggi is None:  # MOD-009: valore del server
                    giorni_messaggi = (await moderation_opzioni.leggi(guild.id)).giorni_ban
                await member.ban(reason=reason, delete_message_seconds=giorni_messaggi * 86400)
        except discord.HTTPException:
            await tempban_modes.cancella_invito(piano.invito)
            if piano.modo != MODO_FUORI:
                await tempban_modes.ripristina_stato(guild.id, member.id, precedente)
            return False
        return True

    async def _registra_tempban(
        self, guild, member, moderatore, piano: _PianoTempban, precedente, fine, reason, durata_s: int, appello: bool
    ) -> int:
        """Apre il caso, chiude la sanzione che questa sostituisce e prenota la fine."""
        case_number = await moderation_repo.create_case(
            guild_id=guild.id,
            user_id=member.id,
            moderator_id=moderatore.id,
            action_type="isolamento" if piano.isolamento else TEMPBAN_ACTION_TYPE,
            reason=reason,
            duration_seconds=durata_s,
        )
        if not appello:  # MOD-008
            await moderation_repo.segna_senza_appello(guild.id, case_number)

        if piano.modo != MODO_FUORI:
            await moderation_repo.set_tempban_state_case(guild.id, member.id, case_number)
        elif precedente is not None:
            # Bannato fuori: l'isolamento di prima non ha più senso.
            await moderation_repo.delete_tempban_state(guild.id, member.id)
        if precedente is not None and precedente["invito_codice"] not in (None, piano.codice_invito):
            await tempban_modes.cancella_invito_per_codice(self.bot, precedente["invito_codice"], guild.id)

        # La sanzione di prima è sostituita da questa: la sua scadenza non deve
        # più scattare (libererebbe il caso nuovo) e il suo caso si chiude.
        await moderation_repo.cancel_tempban_jobs(guild.id, member.id)
        if precedente is not None and precedente["case_number"] is not None:
            await moderation_repo.revoke_case(guild.id, precedente["case_number"], revoked_by=moderatore.id)

        # Il payload porta il case_number: alla scadenza si revoca il caso
        # giusto (vedi handle_tempban_expire più sotto).
        await scheduler.schedule(
            guild_id=guild.id,
            user_id=member.id,
            action_type=SCHEDULED_TEMPBAN_EXPIRE,
            execute_at=fine,
            payload={"case_number": case_number, "modo": piano.modo},
        )
        return case_number

    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel: discord.abc.GuildChannel) -> None:
        """Un canale nuovo non deve essere visibile a chi è in isolamento."""
        await tempban_modes.nega_canale_nuovo(channel)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        """
        Rientro dopo un tempban con rientro: si ridanno i ruoli salvati.
        Se l'utente è uscito durante l'isolamento e torna prima della fine,
        riprende l'isolamento (altrimenti basterebbe uscire e rientrare).
        """
        guild = member.guild
        stato = await moderation_repo.get_tempban_state(guild.id, member.id)
        if stato is None:
            return
        try:
            if stato["modo"] == MODO_ISOLAMENTO and not stato["scaduto"]:
                ruolo_id = await db.get_guild_setting(
                    guild.id, tempban_modes.SETTING_ISOLAMENTO_RUOLO
                )
                ruolo = guild.get_role(ruolo_id) if ruolo_id else None
                if ruolo is not None:
                    await member.add_roles(ruolo, reason=await motivo_registro(guild, "reg_actions_isolamento_ancora_in_corso"))
                return
            if not stato["scaduto"]:
                return
            ruoli = tempban_modes.ruoli_da_riprendere(guild, list(stato["ruoli"]))
            if ruoli:
                await member.add_roles(*ruoli, reason=await motivo_registro(guild, "reg_actions_rientro_dopo_il_ban_temporaneo"))
        except discord.HTTPException:
            logger.warning("Rientro: ruoli non ridati a %s (server %s).", member.id, guild.id)
            return
        await moderation_repo.delete_tempban_state(guild.id, member.id)

    async def _rilascia_isolamento(
        self, guild: discord.Guild, member: discord.Member, stato: dict, motivo: str
    ) -> None:
        """Toglie il ruolo di isolamento e ridà i ruoli salvati."""
        ruolo_id = await db.get_guild_setting(guild.id, tempban_modes.SETTING_ISOLAMENTO_RUOLO)
        ruolo = guild.get_role(ruolo_id) if ruolo_id else None
        # D15: la fine dell'isolamento la fa iYokai Mod, se c'è e può.
        if ruolo is not None and ruolo in member.roles:
            await bot_roles.togli_ruolo(member, ruolo, reason=motivo)
        for vecchio in tempban_modes.ruoli_da_riprendere(guild, list(stato["ruoli"])):
            await bot_roles.aggiungi_ruolo(member, vecchio, reason=motivo)
        await moderation_repo.delete_tempban_state(guild.id, member.id)

    async def handle_tempban_expire(
        self, guild_id: int, user_id: int, payload: dict
    ) -> None:
        """
        Handler chiamato dallo scheduler quando un tempban scade.
        Registrato in setup() (vedi in fondo al file). Se il server
        non esiste più (bot rimosso) o l'utente non è più bannato
        (sbannato a mano nel frattempo), l'eccezione viene gestita
        dallo scheduler stesso: non marca l'azione come eseguita e
        la ritenta — MA qui gestiamo esplicitamente il caso "non è
        più bannato" come esito normale, non come errore, altrimenti
        verrebbe ritentato all'infinito inutilmente.
        """
        guild = self.bot.get_guild(guild_id)
        if guild is None:
            logger.warning(
                "Tempban scaduto per guild_id=%s ma il bot non è più in "
                "quel server: impossibile sbannare.",
                guild_id,
            )
            return

        modo = payload.get("modo", MODO_FUORI)
        rientrato_da_solo = False
        stato = await moderation_repo.get_tempban_state(guild_id, user_id)

        # Un vecchio job (sostituito da un nuovo caso) non deve liberare
        # il caso nuovo.
        caso_job = payload.get("case_number")
        if (
            stato is not None
            and caso_job is not None
            and stato["case_number"] != caso_job
        ):
            logger.info(
                "Scadenza ignorata per user_id=%s: lo stato appartiene a un altro caso.", user_id
            )
            return

        if modo == MODO_ISOLAMENTO:
            member = await tempban_modes.trova_membro(guild, user_id)
            if member is not None and stato is not None:
                try:
                    await self._rilascia_isolamento(
                        guild, member, stato, "Isolamento scaduto automaticamente"
                    )
                except discord.HTTPException:
                    logger.error(
                        "Fine isolamento non riuscita per user_id=%s in guild_id=%s.",
                        user_id, guild_id,
                    )
                    return
            elif stato is not None:
                # Uscito durante l'isolamento: al rientro riprende i ruoli.
                await moderation_repo.mark_tempban_state_expired(guild_id, user_id)
        else:
            # SC5-5: si sbanna solo se il caso del tempban è ancora attivo e il ban di adesso è il suo.
            if caso_job is not None:
                caso = await moderation_repo.get_case(guild_id, caso_job)
                if caso is None or not caso.active:
                    logger.info("Scadenza ignorata per user_id=%s: il caso del tempban è chiuso.", user_id)
                    return
                try:
                    ban_attuale = await guild.fetch_ban(discord.Object(id=user_id))
                except discord.NotFound:
                    ban_attuale = None
                if ban_attuale is not None and not ban_del_caso(ban_attuale.reason, caso.reason):
                    logger.info("Scadenza ignorata per user_id=%s: il ban di adesso non è quello del tempban.", user_id)
                    await moderation_repo.revoke_case(guild_id, caso_job, revoked_by=self.bot.user.id)
                    return
            try:
                await bot_roles.sbanna(
                    guild, discord.Object(id=user_id), reason=await motivo_registro(guild, "reg_actions_tempban_scaduto_automaticamente")
                )
            except discord.NotFound:
                # L'utente non risultava più bannato (già sbannato a
                # mano): non è un errore, è l'esito che ci aspettavamo.
                pass
            except discord.Forbidden:
                logger.error(
                    "Permessi insufficienti per sbannare user_id=%s in "
                    "guild_id=%s alla scadenza del tempban.",
                    user_id,
                    guild_id,
                )
                return
            if stato is not None:
                await moderation_repo.mark_tempban_state_expired(guild_id, user_id)
                if stato["oauth_rientro"] and await tempban_modes.rientra_via_oauth(
                    guild_id, user_id
                ):
                    # Il rientro è automatico: l'invito non serve più. I ruoli li
                    # ridà on_member_join (lo stato è scaduto).
                    rientrato_da_solo = True
                    await tempban_modes.cancella_invito_per_codice(
                        self.bot, stato["invito_codice"], guild.id
                    )

        case_number = payload.get("case_number")
        if case_number is not None:
            await moderation_repo.revoke_case(
                guild_id, case_number, revoked_by=self.bot.user.id
            )

        # M 1.8: anche la scadenza lascia una riga nel log di moderazione.
        lingua = await lingua_risposta(guild.id, pubblica=True)
        embed = discord.Embed(
            title=t("modact_isolamento_finito" if modo == MODO_ISOLAMENTO else "modact_tempban_scaduto", lingua),
            color=discord.Color.green(),
        )
        embed.add_field(name=t("modact_utente", lingua), value=f"<@{user_id}> ({user_id})", inline=False)
        if case_number is not None:
            embed.add_field(name=t("modact_caso", lingua), value=f"#{case_number}", inline=True)
        if rientrato_da_solo:
            embed.add_field(name=t("modact_rientro", lingua), value=t("modact_rientro_oauth", lingua), inline=True)
        await post_to_mod_log(guild, embed)

    async def _fine_isolamento(self, interaction: discord.Interaction, uid: int) -> None:
        """Isolamento chiuso a mano: via scadenza, caso e appelli aperti."""
        await moderation_repo.cancel_tempban_jobs(interaction.guild.id, uid)
        caso = await moderation_repo.get_latest_active_case(interaction.guild.id, uid, "isolamento")
        if caso is not None:
            await moderation_repo.revoke_case(
                interaction.guild.id, caso.case_number, interaction.user.id
            )
        await moderation_repo.close_open_appeals(interaction.guild.id, uid, interaction.user.id)

    # ================================================================
    # /unban
    # ================================================================
    @comando_di_gruppo(
        "mod-ban",
        nome="unban",
        descrizione="Rimuove il ban da un utente.",
    )
    @app_commands.describe(user_id="ID Discord dell'utente da sbannare (scrivi il nome per cercarlo tra i ban)", reason="Motivo dello sblocco")
    @app_commands.autocomplete(reason=completa_motivo, user_id=completa_ban)
    async def unban(
        self, interaction: discord.Interaction, user_id: app_commands.Range[str, 1, 25], reason: Reason | None = None
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_ACTIONS):
            return
        reason = await risolvi_motivo(interaction, reason)
        if reason is None:
            return

        try:
            uid = int(user_id)
        except ValueError:
            await interaction.response.send_message(await testo_per(interaction, "actions_id_utente_non_valido"), ephemeral=True)
            return

        # Ban in isolamento (#138): l'utente è ancora nel server, si libera qui.
        stato = await moderation_repo.get_tempban_state(interaction.guild.id, uid)
        isolato = stato is not None and stato["modo"] == MODO_ISOLAMENTO
        if isolato:
            try:
                member = await tempban_modes.trova_membro(interaction.guild, uid)
            except discord.HTTPException:
                member = None
            if member is not None:
                await interaction.response.defer()
                try:
                    await self._rilascia_isolamento(interaction.guild, member, stato, reason)
                except discord.HTTPException:
                    await interaction.followup.send(
                        await testo_per(interaction, "actions_non_sono_riuscito_liberare_utente"),
                        ephemeral=True,
                    )
                    return
                await self._fine_isolamento(interaction, uid)
                await interaction.followup.send(await testo_per(interaction, "actions_utente_liberato_dall_isolamento", pubblica=True, uid=uid))
                return

        try:
            await interaction.guild.unban(discord.Object(id=uid), reason=reason)
        except discord.NotFound:
            if isolato:
                # Uscito durante l'isolamento e non bannato: al rientro riprende i ruoli.
                await moderation_repo.mark_tempban_state_expired(interaction.guild.id, uid)
                await self._fine_isolamento(interaction, uid)
                await interaction.response.send_message(await testo_per(interaction, "actions_utente_liberato_dall_isolamento", pubblica=True, uid=uid))
                return
            await interaction.response.send_message(
                await testo_per(interaction, "actions_questo_utente_non_risulta_bannato"), ephemeral=True
            )
            return
        except discord.HTTPException:
            await interaction.response.send_message(
                await testo_per(interaction, "actions_non_sono_riuscito_sbannare_questo"),
                ephemeral=True,
            )
            return

        await self._dopo_unban(interaction.client, interaction.guild.id, uid, interaction.user.id, stato)

        await interaction.response.send_message(await testo_per(interaction, "actions_utente_sbannato", pubblica=True, uid=uid))
        log_embed = discord.Embed(title=await testo_per(interaction, "actions_unban", pubblica=True), color=discord.Color.green())
        log_embed.add_field(name=await testo_per(interaction, "banappeal_utente", pubblica=True), value=f"`{uid}`", inline=False)
        log_embed.add_field(name=await testo_per(interaction, "channelcontr_moderatore", pubblica=True), value=interaction.user.mention, inline=True)
        log_embed.add_field(name=await testo_per(interaction, "channelcontr_motivo", pubblica=True), value=reason, inline=False)
        await post_to_mod_log(interaction.guild, log_embed)

        # Se il ban era partito da qui verso la rete di ban globali, lo si
        # toglie anche dagli altri server. Dopo la risposta: con una rete
        # grande ci vuole piu' dei 3 secondi che Discord concede.
        try:
            tolti = await revoca_ban_propagati(interaction.client, interaction.guild.id, uid)
        except Exception:
            logger.exception("Revoca dei ban propagati fallita (server %s).", interaction.guild.id)
            return
        if tolti:
            await interaction.followup.send(
                await testo_per(interaction, "actions_il_ban_era_arrivato_anche", tolti=tolti), ephemeral=True
            )

    # ================================================================
    # /timeout e /untimeout
    # ================================================================
    @comando_di_gruppo(
        "mod-sanzioni",
        nome="timeout",
        descrizione="Mette in timeout un membro (max 28 giorni).",
    )
    @app_commands.describe(
        member="Il membro da mettere in timeout",
        duration="Durata, es. 10m, 1h, 7d (max 28 giorni). Vuoto: quella di /mod-sanzioni opzioni",
        reason="Motivo del timeout (anche un motivo pronto)",
        dm="Mandare il DM all'utente? Vuoto: come impostato per il server",
        appello="No: timeout senza possibilità di appello (vale se il server accetta appelli per i timeout)",
    )
    @app_commands.autocomplete(reason=completa_motivo)
    async def timeout(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: Reason | None = None,
        duration: app_commands.Range[str, 1, 20] | None = None,
        dm: bool | None = None,
        appello: bool = True,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_ACTIONS):
            return
        reason = await risolvi_motivo(interaction, reason)
        if reason is None:
            return
        if not await check_can_moderate(interaction, member):
            return
        interaction = await conferma_sanzione(interaction, member, "timeout", reason, livello=Livello.MOD)
        if interaction is None:
            return

        if duration is None:
            # MOD-017: durata predefinita del server.
            predefinita = (await moderation_opzioni.leggi(interaction.guild.id)).durata_timeout
            if predefinita is None:
                await interaction.response.send_message(
                    await testo_per(interaction, "actions_scrivi_una_durata_oppure_impostane"),
                    ephemeral=True,
                )
                return
            duration_seconds = predefinita
        else:
            try:
                duration_seconds = parse_duration(duration)
            except ValueError as exc:
                await interaction.response.send_message(testo_errore(exc, await lingua_interazione(interaction)), ephemeral=True)
                return

        if duration_seconds > MAX_TIMEOUT_SECONDS:
            await interaction.response.send_message(
                await testo_per(interaction, "actions_il_timeout_nativo_di_discord"),
                ephemeral=True,
            )
            return

        await interaction.response.defer()  # dopo i controlli: l'azione e il caso possono superare i 3 secondi
        try:
            await member.timeout(
                datetime.timedelta(seconds=duration_seconds),
                reason=reason,
            )
        except discord.HTTPException:
            await interaction.followup.send(
                await testo_per(interaction, "actions_non_sono_riuscito_mettere_in"),
                ephemeral=True,
            )
            return

        case_number = await moderation_repo.create_case(
            guild_id=interaction.guild.id,
            user_id=member.id,
            moderator_id=interaction.user.id,
            action_type="timeout",
            reason=reason,
            duration_seconds=duration_seconds,
        )
        await registro_chat.salva(interaction, case_number)  # MOD-051
        await archivio_utente.salva(interaction.guild.id, case_number, member.id)  # LOG-029
        if not appello:  # MOD-008
            await moderation_repo.segna_senza_appello(interaction.guild.id, case_number)
        lingua_t = await lingua_risposta(interaction.guild.id, pubblica=True)
        embed = _case_embed(
            "🔇 Timeout",
            discord.Color.dark_orange(),
            member,
            interaction.user,
            reason,
            case_number,
            extra_field=(t("modact_durata", lingua_t), format_duration(duration_seconds, lingua_t)),
            lingua=lingua_t,
        )
        await invia_esito(interaction, embed, seguito=True)
        dm_embed = await moderation_dm.costruisci(
            interaction.guild, "timeout", titolo="🔇 Timeout", colore=discord.Color.dark_orange(), moderatore=interaction.user,
            motivo=reason, caso=case_number, durata_s=duration_seconds,
        )
        # MOD-063: il bottone «Fai appello» compare solo se il server lo ha acceso per i timeout.
        await try_dm_message(
            member, dm_embed, view=await vista_appello_timeout(interaction.guild.id) if appello else None,
            azione="timeout", guild_id=interaction.guild.id, forza=dm,
        )
        await post_to_mod_log(interaction.guild, embed)

    @comando_di_gruppo(
        "mod-sanzioni",
        nome="untimeout",
        descrizione="Rimuove il timeout da un membro.",
    )
    @app_commands.describe(member="Il membro da cui rimuovere il timeout")
    async def untimeout(
        self, interaction: discord.Interaction, member: discord.Member
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_ACTIONS):
            return
        # Come gli altri comandi: chi sta sotto non toglie il timeout a chi sta sopra.
        if not await check_can_moderate(interaction, member):
            return

        try:
            await member.timeout(None, reason=await motivo_registro(interaction.guild, "reg_actions_timeout_rimosso_manualmente"))
        except discord.HTTPException:
            await interaction.response.send_message(
                await testo_per(interaction, "actions_non_sono_riuscito_rimuovere_il"),
                ephemeral=True,
            )
            return

        case = await moderation_repo.get_latest_active_case(
            interaction.guild.id, member.id, "timeout"
        )
        if case is not None:
            await moderation_repo.revoke_case(
                interaction.guild.id, case.case_number, interaction.user.id
            )

        await interaction.response.send_message(await testo_per(interaction, "actions_timeout_rimosso_da", pubblica=True, mention=member.mention))
        log_embed = discord.Embed(title=await testo_per(interaction, "actions_timeout_rimosso", pubblica=True), color=discord.Color.green())
        log_embed.add_field(name=await testo_per(interaction, "banappeal_utente", pubblica=True), value=f"{member.mention} ({member.id})", inline=False)
        log_embed.add_field(name=await testo_per(interaction, "channelcontr_moderatore", pubblica=True), value=interaction.user.mention, inline=True)
        await post_to_mod_log(interaction.guild, log_embed)

    # ================================================================
    # Azioni su più utenti insieme (MOD-002…006)
    # ================================================================
    async def _prepara_massa(
        self, interaction: discord.Interaction, utenti: str, reason: str, limite: str | None = None
    ) -> tuple[list[int], str] | None:
        """Controlli comuni: modulo, motivo, elenco. Dà (ids, motivo). Dopo, l'interazione è in attesa (defer)."""
        if not await ensure_module_enabled(interaction, MODULE_ACTIONS):
            return None
        reason = await risolvi_motivo(interaction, reason)
        if reason is None:
            return None
        ids, tagliato = leggi_utenti(utenti)
        if not ids:
            await interaction.response.send_message(
                await testo_per(interaction, "actions_non_ho_trovato_utenti_scrivi"), ephemeral=True
            )
            return None
        if (
            limite is not None
            and interaction.user.id != interaction.guild.owner_id
            and not prenota_uso(interaction.guild.id, interaction.user.id, limite, time.monotonic())
        ):
            # MOD-002: tetto di usi all'ora, perché un account rubato non svuoti il server.
            await interaction.response.send_message(
                await testo_per(interaction, "actions_hai_gia_usato_questo_comando", v1=MAX_USI_ORA),
                ephemeral=True,
            )
            return None
        await interaction.response.defer()
        if tagliato:
            await interaction.followup.send(
                await testo_per(interaction, "actions_elenco_troppo_lungo_agisco_sui", v1=MAX_UTENTI_MASSA), ephemeral=True
            )
        return ids, reason

    async def _cerca_membro(self, guild: discord.Guild, uid: int, lingua: str = "it") -> tuple[discord.Member | None, str | None]:
        """
        (membro, errore). Fuori dalla cache si chiede a Discord: senza il
        membro non si può controllare la gerarchia dei ruoli.
        """
        membro = guild.get_member(uid)
        if membro is not None:
            return membro, None
        try:
            return await guild.fetch_member(uid), None
        except discord.NotFound:
            return None, None
        except discord.HTTPException:
            return None, t("modmassa_non_leggo_membro", lingua)

    async def _non_moderabile(self, interaction: discord.Interaction, uid: int, membro) -> str | None:
        """Il motivo per cui `uid` va saltato, o None. Stesse regole di check_can_moderate."""
        guild = interaction.guild
        lingua_n = await lingua_interazione(interaction)
        if uid == interaction.user.id:
            return t("modmassa_sei_tu", lingua_n)
        if guild.me is not None and uid == guild.me.id:
            return t("modmassa_sono_io", lingua_n)
        if uid == guild.owner_id:
            return t("modmassa_proprietario", lingua_n)
        if membro is None:
            return None
        moderatore = guild.get_member(interaction.user.id)
        if moderatore is None:
            return t("modmassa_non_verifico", lingua_n)
        consentito, motivo = can_moderate(
            actor_from_member(moderatore), actor_from_member(membro),
            bot_top_role_position=guild.me.top_role.position,
            lingua=lingua_n,
        )
        if not consentito:
            return motivo
        immune = await motivo_immune(guild, moderatore, membro)
        return immune.rstrip(".").lower() if immune else None

    async def _ban_uno_alla_volta(
        self, guild: discord.Guild, ids: list[int], reason: str, giorni: int
    ) -> set[int]:
        """Ban singoli al posto del ban in blocco, con una pausa; tre 403 di fila fermano tutto. Gli ID bannati davvero."""
        bannati: set[int] = set()
        di_fila = 0
        for uid in ids:
            try:
                await guild.ban(
                    discord.Object(id=uid), reason=audit_reason(await motivo_registro(guild, "reg_actions_ban_in_massa", reason=reason)),
                    delete_message_seconds=giorni * 86400,
                )
            except discord.Forbidden:
                di_fila += 1
                if di_fila >= MAX_403_DI_FILA:  # tre 403 di fila: ci si ferma (rischio blocco IP)
                    break
                continue
            except discord.HTTPException:
                continue
            di_fila = 0
            bannati.add(uid)
            await asyncio.sleep(PAUSA_ENTRATI)
        return bannati

    async def _chiudi_massa(
        self, interaction: discord.Interaction, titolo: str, colore: discord.Color,
        reason: str, fatti: list[str], saltati: list[str],
    ) -> None:
        embed = discord.Embed(title=titolo, color=colore, description=riepilogo(fatti, saltati, lingua=await lingua_interazione(interaction, pubblica=True)))
        embed.add_field(name=await testo_per(interaction, "channelcontr_moderatore", pubblica=True), value=interaction.user.mention, inline=True)
        embed.add_field(name=await testo_per(interaction, "channelcontr_motivo", pubblica=True), value=reason, inline=False)
        await post_to_mod_log(interaction.guild, embed)
        await interaction.followup.send(embed=embed)

    @comando_di_gruppo(
        "mod-ban",
        nome="ban",
        descrizione="Banna più utenti insieme, anche fuori dal server (ID o menzioni).",
        sottogruppo=("massa", "Azioni su più utenti insieme."),
    )
    @app_commands.describe(
        utenti=f"ID o menzioni separati da spazi (al massimo {MAX_UTENTI_MASSA})",
        reason="Motivo del ban",
        delete_message_days="Giorni di messaggi da cancellare (0-7). Vuoto: quelli di /mod-sanzioni opzioni",
    )
    @app_commands.autocomplete(reason=completa_motivo)
    async def ban_massa(
        self,
        interaction: discord.Interaction,
        utenti: app_commands.Range[str, 1, MAX_TESTO_UTENTI],
        reason: Reason | None = None,
        delete_message_days: app_commands.Range[int, 0, 7] | None = None,
    ) -> None:
        preparato = await self._prepara_massa(interaction, utenti, reason, limite="ban")
        if preparato is None:
            return
        ids, reason = preparato
        guild = interaction.guild
        if delete_message_days is None:  # MOD-010: valore del server
            delete_message_days = (await moderation_opzioni.leggi(guild.id)).giorni_ban
        lingua_m = await lingua_interazione(interaction, pubblica=True)
        saltati: list[str] = []
        bersagli: list[tuple[int, discord.Message | None]] = []
        for uid in ids:
            membro, errore = await self._cerca_membro(guild, uid, lingua_m)
            motivo = errore or await self._non_moderabile(interaction, uid, membro)
            if motivo:
                saltati.append(t("modmassa_con_errore", lingua_m, id=uid, errore=motivo))
                continue
            dm = None
            if membro is not None:
                # Il DM parte prima del ban: dopo non c'è più un server in comune.
                dm = await try_dm_message(
                    membro,
                    await moderation_dm.costruisci(
                        guild, "ban", titolo="🔨 Ban", colore=discord.Color.red(), moderatore=interaction.user, motivo=reason
                    ),
                    view=await vista_appello(guild.id),
                    azione="ban", guild_id=guild.id,
                )
            bersagli.append((uid, dm))
        bannati: set[int] = set()
        if bersagli:
            try:
                esito = await guild.bulk_ban(
                    [discord.Object(id=uid) for uid, _ in bersagli],
                    reason=audit_reason(await motivo_registro(guild, "reg_actions_ban_in_massa", reason=reason)),
                    delete_message_seconds=delete_message_days * 86400,
                )
                bannati = {u.id for u in esito.banned}
            except discord.Forbidden:
                # Il ban in blocco vuole anche «Gestisci server»: senza, uno alla volta.
                bannati = await self._ban_uno_alla_volta(guild, [uid for uid, _ in bersagli], reason, delete_message_days)
            except discord.HTTPException:
                bannati = set()
        fatti: list[str] = []
        for uid, dm in bersagli:
            if uid not in bannati:
                await delete_dm(dm)
                saltati.append(t("modmassa_rifiutato", lingua_m, id=uid))
                continue
            numero = await moderation_repo.create_case(
                guild_id=guild.id, user_id=uid, moderator_id=interaction.user.id, action_type="ban", reason=reason,
                conta_antinuke=False,  # le azioni di massa hanno già il loro tetto
            )
            await self._chiudi_sanzioni_a_tempo(guild, uid, interaction.user.id)
            fatti.append(t("modmassa_riga_fatta", lingua_m, chi=f"<@{uid}>", id=uid, numero=numero))
        await self._chiudi_massa(interaction, t("modmassa_titolo_ban", lingua_m), discord.Color.red(), reason, fatti, saltati)

    @comando_di_gruppo(
        "mod-ban",
        nome="entrati",
        descrizione="Banna o espelle chi è entrato negli ultimi minuti (dopo una conferma).",
        sottogruppo=("massa", "Azioni su più utenti insieme."),
    )
    @app_commands.describe(
        minuti="Entrati negli ultimi quanti minuti (1-1440)",
        azione="Cosa fare a chi è entrato",
        reason="Motivo (anche un motivo pronto)",
    )
    @app_commands.choices(azione=[app_commands.Choice(name="Espelli", value="kick"), app_commands.Choice(name="Banna", value="ban")])
    @app_commands.autocomplete(reason=completa_motivo)
    async def entrati(
        self,
        interaction: discord.Interaction,
        minuti: app_commands.Range[int, 1, 1440],
        azione: str,
        reason: Reason | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_ACTIONS):
            return
        azione = getattr(azione, "value", azione)
        permesso = AZIONI_ENTRATI[azione]
        if not getattr(interaction.user.guild_permissions, permesso, False) or not getattr(interaction.guild.me.guild_permissions, permesso, False):
            await interaction.response.send_message(await testo_per(interaction, "actions_entrati_permesso", permesso=permesso), ephemeral=True)
            return
        reason = await risolvi_motivo(interaction, reason)
        if reason is None:
            return
        scelti, restano = moderazione_canali_logic.entrati_da_poco(
            interaction.guild.members, minuti, datetime.datetime.now(datetime.timezone.utc)
        )
        candidati = []
        for membro in scelti:
            if await self._non_moderabile(interaction, membro.id, membro) is None:
                candidati.append(membro)
        if not candidati:
            await interaction.response.send_message(await testo_per(interaction, "actions_entrati_nessuno", v1=minuti), ephemeral=True)
            return
        resto = await testo_per(interaction, "actions_entrati_resto", v1=restano) if restano else ""
        vista = ConfermaEntrati(self, interaction.user.id, candidati, azione, reason, minuti, await lingua_interazione(interaction))
        await interaction.response.send_message(
            await testo_per(interaction, "actions_entrati_conferma", v1=len(candidati), v2=minuti, azione=azione, resto=resto),
            view=vista, ephemeral=True,
        )

    @autocomplete_protetto(Livello.MODBAN)
    async def _completa_codice_invito(self, interaction: discord.Interaction, current: str):
        if interaction.guild is None:
            return []
        codici = await invite_stats_repo.conteggio_per_codice(interaction.guild.id)
        ordinati = sorted((c for c in codici if current.lower() in c.lower()), key=lambda c: -codici[c])[:25]
        return [app_commands.Choice(name=f"{c} ({codici[c]})"[:100], value=c) for c in ordinati]

    @comando_di_gruppo(
        "mod-ban",
        nome="invito",
        descrizione="Banna o espelle chi è entrato con un certo invito (dopo una conferma).",
        sottogruppo=("massa", "Azioni su più utenti insieme."),
    )
    @app_commands.describe(codice="Il codice dell'invito", azione="Cosa fare a chi è entrato", reason="Motivo (anche un motivo pronto)")
    @app_commands.choices(azione=[app_commands.Choice(name="Espelli", value="kick"), app_commands.Choice(name="Banna", value="ban")])
    @app_commands.autocomplete(codice=_completa_codice_invito, reason=completa_motivo)
    async def invito(
        self, interaction: discord.Interaction, codice: app_commands.Range[str, 2, 40], azione: str, reason: Reason | None = None,
    ) -> None:
        """UTL-184: stessa strada di `entrati` (conferma, tetto, pause, stop ai 403); cambia solo come si scelgono i membri."""
        if not await ensure_module_enabled(interaction, MODULE_ACTIONS):
            return
        azione = getattr(azione, "value", azione)
        permesso = AZIONI_ENTRATI[azione]
        if not getattr(interaction.user.guild_permissions, permesso, False) or not getattr(interaction.guild.me.guild_permissions, permesso, False):
            await interaction.response.send_message(await testo_per(interaction, "actions_entrati_permesso", permesso=permesso), ephemeral=True)
            return
        reason = await risolvi_motivo(interaction, reason)
        if reason is None:
            return
        candidati = []
        for uid in await invite_stats_repo.presenti_con_codice(interaction.guild.id, codice.strip(), 200):
            membro = interaction.guild.get_member(uid)
            if membro is not None and await self._non_moderabile(interaction, uid, membro) is None:
                candidati.append(membro)
        if not candidati:
            await interaction.response.send_message(await testo_per(interaction, "actions_invito_nessuno", codice=codice[:40]), ephemeral=True)
            return
        vista = ConfermaEntrati(self, interaction.user.id, candidati, azione, reason, 0, await lingua_interazione(interaction))
        await interaction.response.send_message(
            await testo_per(interaction, "actions_invito_conferma", quanti=len(candidati), codice=codice[:40], azione=azione),
            view=vista, ephemeral=True, allowed_mentions=discord.AllowedMentions.none(),
        )

    async def _esegui_entrati(self, interaction: discord.Interaction, membri: list, azione: str, reason: str) -> None:
        """Ban in blocco o espulsioni una alla volta (tetto 200, pausa, stop dopo 3 risposte 403). Niente DM: è un'emergenza."""
        guild = interaction.guild
        if interaction.user.id != guild.owner_id and not prenota_uso(guild.id, interaction.user.id, azione, time.monotonic()):
            await interaction.followup.send(await testo_per(interaction, "actions_hai_gia_usato_questo_comando", v1=MAX_USI_ORA), ephemeral=True)
            return
        lingua_m = await lingua_interazione(interaction, pubblica=True)
        fatti: list[str] = []
        saltati: list[str] = []
        vivi = []
        for membro in membri:  # tra la richiesta e la conferma qualcuno può essere uscito o essere cambiato
            attuale = guild.get_member(membro.id) or membro
            motivo = await self._non_moderabile(interaction, membro.id, attuale)
            if motivo:
                saltati.append(f"`{membro.id}`: {motivo}")
            else:
                vivi.append(attuale)
        if azione == "ban":
            giorni = (await moderation_opzioni.leggi(guild.id)).giorni_ban
            bannati: set[int] = set()
            if vivi:
                try:
                    esito = await guild.bulk_ban(
                        [discord.Object(id=m.id) for m in vivi],
                        reason=audit_reason(await motivo_registro(guild, "reg_actions_ban_degli_ultimi_entrati", reason=reason)),
                        delete_message_seconds=giorni * 86400,
                    )
                    bannati = {u.id for u in esito.banned}
                except discord.Forbidden:
                    bannati = await self._ban_uno_alla_volta(guild, [m.id for m in vivi], reason, giorni)
                except discord.HTTPException:
                    bannati = set()
            for membro in vivi:
                if membro.id not in bannati:
                    saltati.append(t("modmassa_rifiutato", lingua_m, id=membro.id))
                    continue
                numero = await moderation_repo.create_case(
                    guild_id=guild.id, user_id=membro.id, moderator_id=interaction.user.id, action_type="ban", reason=reason,
                    conta_antinuke=False,
                )
                await self._chiudi_sanzioni_a_tempo(guild, membro.id, interaction.user.id)
                fatti.append(t("modmassa_riga_fatta", lingua_m, chi=f"<@{membro.id}>", id=membro.id, numero=numero))
            titolo, colore = t("modmassa_titolo_entrati", lingua_m), discord.Color.red()
        else:
            di_fila = 0
            for membro in vivi:
                try:
                    await membro.kick(reason=audit_reason(reason))
                    di_fila = 0
                except discord.Forbidden:
                    saltati.append(t("modmassa_rifiutato", lingua_m, id=membro.id))
                    di_fila += 1
                    if di_fila >= MAX_403_DI_FILA:  # tre 403 di fila: ci si ferma (rischio blocco IP)
                        break
                    continue
                except discord.HTTPException:
                    saltati.append(t("modmassa_rifiutato", lingua_m, id=membro.id))
                    continue
                numero = await moderation_repo.create_case(
                    guild_id=guild.id, user_id=membro.id, moderator_id=interaction.user.id, action_type="kick", reason=reason,
                    conta_antinuke=False,
                )
                await self._chiudi_sanzioni_a_tempo(guild, membro.id, interaction.user.id)
                fatti.append(t("modmassa_riga_fatta", lingua_m, chi=membro.mention, id=membro.id, numero=numero))
                await asyncio.sleep(PAUSA_ENTRATI)
            titolo, colore = t("modmassa_titolo_kick_entrati", lingua_m), discord.Color.orange()
        await self._chiudi_massa(interaction, titolo, colore, reason, fatti, saltati)


    @comando_di_gruppo(
        "mod-ban",
        nome="unban",
        descrizione="Toglie il ban a più utenti insieme (ID).",
        sottogruppo=("massa", "Azioni su più utenti insieme."),
    )
    @app_commands.describe(
        utenti=f"ID separati da spazi (al massimo {MAX_UTENTI_MASSA})", reason="Motivo dello sblocco"
    )
    @app_commands.autocomplete(reason=completa_motivo)
    async def unban_massa(
        self, interaction: discord.Interaction, utenti: app_commands.Range[str, 1, MAX_TESTO_UTENTI], reason: Reason | None = None
    ) -> None:
        preparato = await self._prepara_massa(interaction, utenti, reason)
        if preparato is None:
            return
        ids, reason = preparato
        guild = interaction.guild
        lingua_m = await lingua_interazione(interaction, pubblica=True)
        fatti: list[str] = []
        saltati: list[str] = []
        for uid in ids:
            stato = await moderation_repo.get_tempban_state(guild.id, uid)
            if stato is not None and stato["modo"] == MODO_ISOLAMENTO:
                saltati.append(t("modmassa_isolamento", lingua_m, id=uid))
                continue
            try:
                await guild.unban(discord.Object(id=uid), reason=audit_reason(reason))
            except discord.NotFound:
                saltati.append(t("modmassa_non_bannato", lingua_m, id=uid))
                continue
            except discord.HTTPException:
                saltati.append(t("modmassa_rifiutato", lingua_m, id=uid))
                continue
            await self._dopo_unban(interaction.client, guild.id, uid, interaction.user.id, stato)
            fatti.append(f"<@{uid}> (`{uid}`)")
            try:
                await revoca_ban_propagati(interaction.client, guild.id, uid)
            except Exception:
                logger.exception("Revoca dei ban propagati fallita (server %s).", guild.id)
        await self._chiudi_massa(interaction, t("modmassa_titolo_unban", lingua_m), discord.Color.green(), reason, fatti, saltati)

    @comando_di_gruppo(
        "mod-ban",
        nome="kick",
        descrizione="Espelle più membri insieme (ID o menzioni).",
        sottogruppo=("massa", "Azioni su più utenti insieme."),
    )
    @app_commands.describe(
        utenti=f"ID o menzioni separati da spazi (al massimo {MAX_UTENTI_MASSA})", reason="Motivo dell'espulsione"
    )
    @app_commands.autocomplete(reason=completa_motivo)
    async def kick_massa(
        self, interaction: discord.Interaction, utenti: app_commands.Range[str, 1, MAX_TESTO_UTENTI], reason: Reason | None = None
    ) -> None:
        preparato = await self._prepara_massa(interaction, utenti, reason, limite="kick")
        if preparato is None:
            return
        ids, reason = preparato
        guild = interaction.guild
        lingua_m = await lingua_interazione(interaction, pubblica=True)
        fatti: list[str] = []
        saltati: list[str] = []
        for uid in ids:
            membro, errore = await self._cerca_membro(guild, uid, lingua_m)
            if membro is None:
                saltati.append(t("modmassa_con_errore", lingua_m, id=uid, errore=errore or t("modmassa_non_nel_server", lingua_m)))
                continue
            motivo = await self._non_moderabile(interaction, uid, membro)
            if motivo:
                saltati.append(t("modmassa_con_errore", lingua_m, id=uid, errore=motivo))
                continue
            dm = await try_dm_message(
                membro,
                await moderation_dm.costruisci(
                    guild, "kick", titolo="👢 Kick", colore=discord.Color.orange(), moderatore=interaction.user, motivo=reason
                ),
                azione="kick", guild_id=guild.id,
            )
            try:
                await membro.kick(reason=audit_reason(reason))
            except discord.HTTPException:
                await delete_dm(dm)
                saltati.append(t("modmassa_rifiutato", lingua_m, id=uid))
                continue
            numero = await moderation_repo.create_case(
                guild_id=guild.id, user_id=uid, moderator_id=interaction.user.id, action_type="kick", reason=reason,
                conta_antinuke=False,
            )
            await self._chiudi_sanzioni_a_tempo(guild, uid, interaction.user.id)
            fatti.append(t("modmassa_riga_fatta", lingua_m, chi=membro.mention, id=uid, numero=numero))
        await self._chiudi_massa(interaction, t("modmassa_titolo_kick", lingua_m), discord.Color.orange(), reason, fatti, saltati)

    @comando_di_gruppo(
        "mod-sanzioni",
        nome="timeout",
        descrizione="Mette in timeout più membri insieme (max 28 giorni).",
        sottogruppo=("massa", "Azioni su più membri insieme."),
    )
    @app_commands.describe(
        utenti=f"ID o menzioni separati da spazi (al massimo {MAX_UTENTI_MASSA})",
        duration="Durata, es. 10m, 2h, 1d (max 28d)",
        reason="Motivo del timeout",
    )
    @app_commands.autocomplete(reason=completa_motivo)
    async def timeout_massa(
        self,
        interaction: discord.Interaction,
        utenti: app_commands.Range[str, 1, MAX_TESTO_UTENTI],
        duration: app_commands.Range[str, 1, 20],
        reason: Reason | None = None,
    ) -> None:
        try:
            secondi = parse_duration(duration)
        except ValueError as exc:
            await interaction.response.send_message(testo_errore(exc, await lingua_interazione(interaction)), ephemeral=True)
            return
        if secondi > MAX_TIMEOUT_SECONDS:
            await interaction.response.send_message(
                await testo_per(interaction, "actions_il_timeout_nativo_di_discord_2"), ephemeral=True
            )
            return
        preparato = await self._prepara_massa(interaction, utenti, reason)
        if preparato is None:
            return
        ids, reason = preparato
        guild = interaction.guild
        lingua_m = await lingua_interazione(interaction, pubblica=True)
        fatti: list[str] = []
        saltati: list[str] = []
        for uid in ids:
            membro, errore = await self._cerca_membro(guild, uid, lingua_m)
            if membro is None:
                saltati.append(t("modmassa_con_errore", lingua_m, id=uid, errore=errore or t("modmassa_non_nel_server", lingua_m)))
                continue
            motivo = await self._non_moderabile(interaction, uid, membro)
            if motivo:
                saltati.append(t("modmassa_con_errore", lingua_m, id=uid, errore=motivo))
                continue
            try:
                await membro.timeout(datetime.timedelta(seconds=secondi), reason=audit_reason(reason))
            except discord.HTTPException:
                saltati.append(t("modmassa_rifiutato", lingua_m, id=uid))
                continue
            numero = await moderation_repo.create_case(
                guild_id=guild.id, user_id=uid, moderator_id=interaction.user.id,
                action_type="timeout", reason=reason, duration_seconds=secondi,
            )
            dm_embed = await moderation_dm.costruisci(
                guild, "timeout", titolo="🔇 Timeout", colore=discord.Color.dark_orange(), moderatore=interaction.user,
                motivo=reason, caso=numero, durata_s=secondi,
            )
            await try_dm(membro, dm_embed, azione="timeout", guild_id=guild.id)
            fatti.append(t("modmassa_riga_fatta", lingua_m, chi=membro.mention, id=uid, numero=numero))
        await self._chiudi_massa(
            interaction, t("modmassa_titolo_timeout", lingua_m, durata=format_duration(secondi, lingua_m)), discord.Color.dark_orange(),
            reason, fatti, saltati,
        )

    @comando_di_gruppo(
        "mod-sanzioni",
        nome="warn",
        descrizione="Assegna un warn a più membri insieme.",
        sottogruppo=("massa", "Azioni su più membri insieme."),
    )
    @app_commands.describe(
        utenti=f"ID o menzioni separati da spazi (al massimo {MAX_UTENTI_MASSA})", reason="Motivo del warn"
    )
    @app_commands.autocomplete(reason=completa_motivo)
    async def warn_massa(
        self, interaction: discord.Interaction, utenti: app_commands.Range[str, 1, MAX_TESTO_UTENTI], reason: Reason | None = None
    ) -> None:
        preparato = await self._prepara_massa(interaction, utenti, reason)
        if preparato is None:
            return
        ids, reason = preparato
        guild = interaction.guild
        lingua_m = await lingua_interazione(interaction, pubblica=True)
        fatti: list[str] = []
        saltati: list[str] = []
        for uid in ids:
            membro, errore = await self._cerca_membro(guild, uid, lingua_m)
            if membro is None:
                saltati.append(t("modmassa_con_errore", lingua_m, id=uid, errore=errore or t("modmassa_non_nel_server", lingua_m)))
                continue
            motivo = await self._non_moderabile(interaction, uid, membro)
            if motivo:
                saltati.append(t("modmassa_con_errore", lingua_m, id=uid, errore=motivo))
                continue
            numero = await moderation_repo.create_case(
                guild_id=guild.id, user_id=uid, moderator_id=interaction.user.id, action_type="warn", reason=reason
            )
            await try_dm(
                membro,
                await moderation_dm.costruisci(
                    guild, "warn", titolo="⚠️ Warn", colore=discord.Color.yellow(), moderatore=interaction.user, motivo=reason, caso=numero
                ),
                azione="warn", guild_id=guild.id,
            )
            await _avvisa_staff_se_troppi_warn(guild, membro)
            esito_scala = await scala_per_warn_manuale(
                self.bot, membro, numero, moderatore=guild.get_member(interaction.user.id), in_massa=True
            )
            fatti.append(t("modmassa_riga_fatta", lingua_m, chi=membro.mention, id=uid, numero=numero) + (f" — {esito_scala}" if esito_scala else ""))
        await self._chiudi_massa(interaction, t("modmassa_titolo_warn", lingua_m), discord.Color.yellow(), reason, fatti, saltati)


async def setup(bot: commands.Bot) -> None:
    registry.register(
        PremiumModule(
            name=MODULE_ACTIONS,
            display_name="Moderazione — Azioni base",
            category="moderation",
            description="Warn, kick, ban, tempban, timeout.",
            premium_capable=False,  # resta SEMPRE gratis, come da schema
        )
    )

    cog = ModerationActionsCog(bot)
    await bot.add_cog(cog)

    # Collega l'handler del tempban allo scheduler. Fatto qui e non
    # dentro il costruttore del cog: lo scheduler è uno stato globale
    # condiviso, registrarlo nel punto di caricamento del cog (setup)
    # è coerente con come core/base/scheduler.py descrive il pattern d'uso.
    scheduler.register_handler(
        SCHEDULED_TEMPBAN_EXPIRE, cog.handle_tempban_expire
    )
