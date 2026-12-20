"""
cogs/moderation/softban_mute.py
===================================
Softban e mute via ruolo (SPEC.md §5.1 — due foglie mancanti,
coincidenti con la proposta indipendente di Gemini in BACKLOG.md §5).
File separato da actions.py solo per non far crescere ulteriormente
un file già di ~530 righe — stesso modulo MODULE_ACTIONS, stesso
tier gratuito, stesso pattern a quattro passi.

Softban: ban + unban immediato, per cancellare i messaggi recenti
dell'utente senza allontanarlo permanentemente (a differenza del
kick, che non cancella nulla).

Mute via ruolo: alternativa al timeout nativo di Discord — utile per
mute più lunghi dei 28 giorni massimi del timeout, o semplicemente
come preferenza di alcuni admin. Il ruolo "Muted" viene creato
automaticamente al primo utilizzo, con i permessi negati (scrivere,
anche nei thread, aprire thread, reagire, entrare e parlare in vocale)
su ogni canale di ogni tipo. I canali creati dopo ricevono lo stesso
blocco da on_guild_channel_create. Il mute può avere una fine (lo toglie lo
scheduler, anche dopo un riavvio), può essere un hardmute (toglie anche gli
altri ruoli e li ridà alla fine) e resta se l'utente esce e rientra.
Funzioni coperte: SPEC §5.1, §5.10 (MOD-014, 015, 016, 018, 019, 020, 021, 026)
"""

from __future__ import annotations

import asyncio
import logging
from typing import Literal
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands

from core.command_groups import CogConGruppi, comando_di_gruppo

from core.database import db
from core.i18n import lingua_interazione, lingua_risposta, t, testo_errore, testo_per
from core import moderation_dm, moderation_quarantena
from core.moderazione_vocale_logic import scelta_mute_valida
from core.moderation_mute_logic import (
    MAX_MUTE_SECONDI,
    mute_finito,
    ruoli_dopo_nuovo_mute,
    ruoli_hardmute,
)
from core.scheduler import in_seconds, scheduler
from core.repositories.moderation_repo import moderation_repo
from core.moderation_conferma import conferma_sanzione, invia_esito
from core.command_access import Livello
from cogs.moderation._shared import (
    MODULE_ACTIONS,
    ensure_module_enabled,
    check_can_moderate,
    try_dm,
    try_dm_message,
    delete_dm,
    risolvi_motivo,
    completa_motivo,
    Reason,
    audit_reason,
    format_duration,
    parse_duration,
    post_to_mod_log,
)
from cogs.moderation._tempban_modes import info_ruoli, ruoli_da_riprendere, trova_membro
from core.motivi_salvati import motivo_registro

logger = logging.getLogger("iyokai.moderation.softban_mute")

MUTE_ROLE_ACTION_TYPE = "mute_role"
# Fine di un mute a tempo. Nella riga dello scheduler `user_id` è l'utente
# silenziato; il payload porta il numero del caso, per ignorare le attese vecchie.
SCHEDULED_MUTE_EXPIRE = "moderation_mute_expire"

# Chiave in guild_config.settings per il ruolo mute — stesso
# meccanismo generico già usato da report.py e dal canale mod-log.
SETTING_MUTE_ROLE_ID = "mute_role_id"

# Cosa non può fare chi ha il ruolo Muted (LIM-30). Lo stesso blocco
# vale per ogni tipo di canale: testo, forum, vocale (che ha anche una
# chat), palco e categoria. I thread seguono il canale che li contiene.
MUTE_OVERWRITE = {
    "send_messages": False,
    "send_messages_in_threads": False,
    "create_public_threads": False,
    "create_private_threads": False,
    "add_reactions": False,
    "speak": False,
    "connect": False,
}


async def _apply_mute_overwrite(channel: discord.abc.GuildChannel, role: discord.Role) -> bool:
    """
    Mette il blocco del ruolo Muted su un canale. Completa solo i
    permessi non ancora impostati: quelli che un admin ha scelto a mano
    per il ruolo in quel canale restano (es. un canale "appelli" dove i
    silenziati possono scrivere). Un canale che fallisce (permessi
    mancanti, canale appena cancellato) non deve fermare gli altri: lo
    scriviamo nel log e basta.
    """
    overwrite = channel.overwrites_for(role)
    overwrite.update(
        **{name: False for name in MUTE_OVERWRITE if getattr(overwrite, name) is None}
    )
    try:
        await channel.set_permissions(role, overwrite=overwrite, reason=await motivo_registro(channel, "reg_softban_mute_setup_ruolo_mute"))
    except discord.HTTPException:
        logger.warning(
            "Impossibile impostare il blocco mute sul canale %s (server %s).",
            channel.id,
            channel.guild.id,
        )
        return False
    return True


# MOD-019: tetto di canali per comando e pausa ogni gruppo (limiti di Discord sui permessi dei canali).
MAX_CANALI_AGGIORNA = 500
GRUPPO_AGGIORNA = 8
PAUSA_AGGIORNA = 0.4


async def aggiorna_ruolo_muto(guild: discord.Guild, role: discord.Role) -> tuple[int, int]:
    """
    MOD-019: rimette il blocco del ruolo mute sui canali che non l'hanno (creati dopo, o con
    un permesso lasciato vuoto). Al massimo 500 canali, a gruppi con una pausa; un canale che
    rifiuta non ferma gli altri. Restituisce (canali sistemati, canali falliti).
    """
    da_fare = [c for c in guild.channels if not _has_mute_overwrite(c, role)][:MAX_CANALI_AGGIORNA]
    fatti = falliti = 0
    for inizio in range(0, len(da_fare), GRUPPO_AGGIORNA):
        gruppo = da_fare[inizio : inizio + GRUPPO_AGGIORNA]
        esiti = await asyncio.gather(*(_apply_mute_overwrite(c, role) for c in gruppo))
        fatti += sum(esiti)
        falliti += len(esiti) - sum(esiti)
        if inizio + GRUPPO_AGGIORNA < len(da_fare):
            await asyncio.sleep(PAUSA_AGGIORNA)
    return fatti, falliti


def _case_embed(
    title: str,
    color: discord.Color,
    target: discord.abc.User,
    moderator: discord.abc.User,
    reason: str,
    case_number: int | None,
    lingua: str = "it",
) -> discord.Embed:
    embed = discord.Embed(title=title, color=color)
    embed.add_field(name=t("modact_utente", lingua), value=f"{target.mention} ({target.id})", inline=False)
    embed.add_field(name=t("modact_moderatore", lingua), value=moderator.mention, inline=True)
    if case_number is not None:
        embed.add_field(name=t("modact_caso", lingua), value=f"#{case_number}", inline=True)
    embed.add_field(name=t("modact_motivo", lingua), value=reason, inline=False)
    return embed


def _has_mute_overwrite(channel: discord.abc.GuildChannel, role: discord.Role) -> bool:
    """True se nel canale ogni permesso del blocco è già stato deciso (negato o no)."""
    current = channel.overwrites_for(role)
    return all(getattr(current, name) is not None for name in MUTE_OVERWRITE)


async def _cover_all_channels(guild: discord.Guild, role: discord.Role) -> None:
    """
    Mette il blocco sui canali che non l'hanno ancora: tutti per un
    ruolo appena creato, solo quelli scoperti (canali nati mentre il
    bot era spento, ruolo creato da una versione vecchia) negli altri
    casi. Legge dalla cache: se è tutto a posto non chiama Discord.
    """
    for channel in guild.channels:
        if not _has_mute_overwrite(channel, role):
            await _apply_mute_overwrite(channel, role)


async def _get_or_create_mute_role(guild: discord.Guild) -> discord.Role | None:
    """
    Restituisce il ruolo mute configurato per questo server,
    creandolo se non esiste ancora. In entrambi i casi controlla che
    ogni canale abbia il blocco. None se Discord rifiuta la creazione
    (permessi mancanti, oppure il server ha già 250 ruoli).
    """
    role_id = await db.get_guild_setting(guild.id, SETTING_MUTE_ROLE_ID)
    if role_id is not None:
        role = guild.get_role(role_id)
        if role is not None:
            await _cover_all_channels(guild, role)
            return role
        # L'ID salvato non corrisponde più a nessun ruolo esistente
        # (es. eliminato manualmente da un admin) — ne creiamo uno
        # nuovo sotto, invece di fallire silenziosamente.

    try:
        role = await guild.create_role(
            name="Muted", reason=await motivo_registro(guild, "reg_softban_mute_ruolo_mute_creato_automaticamente_da")
        )
    except discord.HTTPException:
        return None

    await _cover_all_channels(guild, role)
    await db.set_guild_setting(guild.id, SETTING_MUTE_ROLE_ID, role.id)
    return role



async def _voce_del_mute_ok(interaction: discord.Interaction, vocale: str, canale) -> bool:
    """MOD-026: prima del mute si controlla che scollegare o spostare sia possibile (permessi, canale scelto)."""
    if vocale == "niente":
        return True
    if not scelta_mute_valida(vocale, canale.id if canale else None):
        await interaction.response.send_message(await testo_per(interaction, "softbanmute_vocale_serve_canale"), ephemeral=True)
        return False
    if not interaction.user.guild_permissions.move_members or not interaction.guild.me.guild_permissions.move_members:
        await interaction.response.send_message(await testo_per(interaction, "softbanmute_vocale_senza_permesso"), ephemeral=True)
        return False
    return True


async def _togli_dal_vocale(interaction: discord.Interaction, member: discord.Member, vocale: str, canale) -> None:
    """MOD-026: a mute fatto, scollega o sposta chi è in vocale. Un errore qui non annulla il mute."""
    if vocale == "niente" or getattr(getattr(member, "voice", None), "channel", None) is None:
        return
    try:
        await member.move_to(canale if vocale == "sposta" else None, reason=audit_reason(await motivo_registro(interaction.guild, "reg_softban_mute_mute")))
    except discord.HTTPException:
        await interaction.followup.send(await testo_per(interaction, "softbanmute_vocale_non_riuscito"), ephemeral=True)


class ModerationSoftbanMuteCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel: discord.abc.GuildChannel) -> None:
        """
        Un canale nuovo non ha il blocco del ruolo Muted: lo mettiamo
        subito, altrimenti chi è silenziato potrebbe scriverci. Se lo
        ha già preso dalla sua categoria non serve nessuna chiamata.
        """
        role_id = await db.get_guild_setting(channel.guild.id, SETTING_MUTE_ROLE_ID)
        if role_id is None:
            return
        role = channel.guild.get_role(role_id)
        if role is None:
            return
        if not _has_mute_overwrite(channel, role):
            await _apply_mute_overwrite(channel, role)

    # ================================================================
    # /softban
    # ================================================================
    @comando_di_gruppo(
        "mod-ban",
        nome="softban",
        descrizione="Banna e sbanna subito un membro, per cancellarne i messaggi recenti.",
    )
    @app_commands.describe(
        member="Il membro da softban",
        reason="Motivo del softban",
        delete_message_days="Giorni di messaggi da cancellare (1-7, default 1)",
        dm="Mandare il DM all'utente? Vuoto: come impostato per il server",
    )
    @app_commands.autocomplete(reason=completa_motivo)
    async def softban(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: Reason | None = None,
        delete_message_days: app_commands.Range[int, 1, 7] = 1,
        dm: bool | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_ACTIONS):
            return
        reason = await risolvi_motivo(interaction, reason)
        if reason is None:
            return
        if not await check_can_moderate(interaction, member):
            return
        interaction = await conferma_sanzione(interaction, member, "softban", reason, livello=Livello.MODBAN)
        if interaction is None:
            return

        await interaction.response.defer()

        # Il DM parte prima (dopo il ban non arriverebbe); il caso e il
        # log partono solo se l'azione è riuscita (LIM-8).
        dm_inviato = await try_dm_message(
            member,
            await moderation_dm.costruisci(
                interaction.guild, "softban", titolo="🧹 Softban", colore=discord.Color.dark_orange(),
                moderatore=interaction.user, motivo=reason,
            ),
            azione="softban", guild_id=interaction.guild.id, forza=dm,
        )
        try:
            await member.ban(
                reason=audit_reason(await motivo_registro(interaction.guild, "reg_softban_mute_softban", reason=reason)),
                delete_message_seconds=delete_message_days * 86400,
            )
        except discord.HTTPException:
            await delete_dm(dm_inviato)
            await interaction.followup.send(
                await testo_per(interaction, "softbanmute_non_sono_riuscito_fare_il"),
                ephemeral=True,
            )
            return

        sbloccato = True
        try:
            await interaction.guild.unban(
                discord.Object(id=member.id), reason=await motivo_registro(interaction.guild, "reg_softban_mute_softban_sblocco_automatico")
            )
        except discord.HTTPException:
            sbloccato = False
            logger.warning(
                "Softban: ban riuscito ma sblocco automatico fallito per "
                "l'utente %s nel server %s — richiede intervento manuale.",
                member.id,
                interaction.guild.id,
            )

        case_number = await moderation_repo.create_case(
            guild_id=interaction.guild.id,
            user_id=member.id,
            moderator_id=interaction.user.id,
            action_type="softban",
            reason=reason,
        )
        lingua = await lingua_risposta(interaction.guild.id, pubblica=True)
        embed = _case_embed(
            t("softbanmute_titolo_softban", lingua), discord.Color.dark_orange(), member, interaction.user, reason,
            case_number, lingua,
        )
        await post_to_mod_log(interaction.guild, embed)

        avvisi = []
        if not sbloccato:
            avvisi.append(await testo_per(interaction, "softbanmute_sblocco_fallito", pubblica=True))
        if dm_inviato is None:
            avvisi.append(await testo_per(interaction, "softbanmute_dm_non_inviato", pubblica=True))
        await invia_esito(interaction, embed, seguito=True, nota=" ".join(avvisi) or None)

    # ================================================================
    # Fine del mute, rientro, ripristino ruoli
    # ================================================================
    async def _rilascia_mute(
        self,
        guild: discord.Guild,
        member: discord.Member | None,
        stato: dict | None,
        motivo: str,
        revocato_da: int,
    ) -> bool:
        """
        Toglie il ruolo mute, ridà i ruoli di un hardmute, chiude il caso e cancella
        lo stato. Se il membro non è nel server lo stato resta (lo chiude il rientro).
        False se Discord ha rifiutato una modifica dei ruoli.
        """
        user_id = member.id if member is not None else (stato or {}).get("user_id")
        if member is not None:
            role_id = await db.get_guild_setting(guild.id, SETTING_MUTE_ROLE_ID)
            ruolo = guild.get_role(role_id) if role_id else None
            try:
                if ruolo is not None and ruolo in member.roles:
                    await member.remove_roles(ruolo, reason=audit_reason(motivo))
                if stato and stato["hard"]:
                    ridare = [r for r in ruoli_da_riprendere(guild, list(stato["ruoli"])) if r not in member.roles]
                    if ridare:
                        await member.add_roles(*ridare, reason=audit_reason(motivo))
            except discord.HTTPException:
                logger.warning("Fine mute: ruoli non sistemati per %s (server %s).", member.id, guild.id)
                return False
        if user_id is not None:
            await scheduler.cancel_for_user(guild.id, user_id, SCHEDULED_MUTE_EXPIRE)
            await moderation_repo.revoke_active_cases_for_user(
                guild.id, user_id, MUTE_ROLE_ACTION_TYPE, revocato_da
            )
            if member is not None:
                await moderation_repo.delete_mute_state(guild.id, user_id)
        return True

    async def handle_mute_expire(self, guild_id: int, user_id: int, payload: dict) -> None:
        """Lo scheduler: il mute a tempo è finito."""
        stato = await moderation_repo.get_mute_state(guild_id, user_id)
        if stato is None or stato["case_number"] != payload.get("caso"):
            return  # tolto prima, oppure sostituito da un mute più nuovo
        guild = self.bot.get_guild(guild_id)
        if guild is None:
            return
        member = await trova_membro(guild, user_id)  # anche a cache fredda
        if member is None:
            # Fuori dal server: il rientro vedrà che è finito e chiuderà tutto.
            await moderation_repo.revoke_active_cases_for_user(
                guild_id, user_id, MUTE_ROLE_ACTION_TYPE, self.bot.user.id
            )
            return
        if not await self._rilascia_mute(guild, member, stato, "Mute scaduto", self.bot.user.id):
            raise RuntimeError("ruoli del mute non sistemati")  # lo scheduler riprova
        lingua = await lingua_risposta(guild.id, pubblica=True)
        embed = discord.Embed(title=t("softbanmute_mute_scaduto", lingua), color=discord.Color.green())
        embed.add_field(name=t("modact_utente", lingua), value=f"{member.mention} ({member.id})", inline=False)
        await post_to_mod_log(guild, embed)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        """MOD-021: chi è silenziato e rientra resta silenziato, finché il mute non finisce."""
        stato = await moderation_repo.get_mute_state(member.guild.id, member.id)
        if stato is None:
            return
        if mute_finito(stato["finisce_il"], datetime.now(timezone.utc)):
            await self._rilascia_mute(member.guild, member, stato, "Mute scaduto", self.bot.user.id)
            return
        role_id = await db.get_guild_setting(member.guild.id, SETTING_MUTE_ROLE_ID)
        ruolo = member.guild.get_role(role_id) if role_id else None
        if ruolo is None:
            return
        try:
            await member.add_roles(ruolo, reason=await motivo_registro(member, "reg_softban_mute_mute_ancora_in_corso"))
        except discord.HTTPException:
            logger.warning("Rientro: ruolo mute non rimesso a %s (server %s).", member.id, member.guild.id)

    # ================================================================
    # /mute-role e /unmute-role
    # ================================================================
    @comando_di_gruppo(
        "mod-sanzioni",
        nome="mute",
        descrizione="Silenzia un membro con un ruolo dedicato (alternativa al timeout).",
    )
    @app_commands.describe(
        member="Il membro da silenziare",
        reason="Motivo del mute",
        durata="Per quanto tempo (es. 2h, 3d). Vuoto: finché non lo togli (max 1 anno)",
        hardmute="Toglie anche tutti gli altri ruoli e li ridà alla fine del mute",
        vocale="Se è in vocale: lascialo, scollegalo o spostalo (default: niente)",
        canale_vocale="Il vocale dove spostarlo (serve con «sposta»)",
        dm="Mandare il DM all'utente? Vuoto: come impostato per il server",
    )
    @app_commands.autocomplete(reason=completa_motivo)
    async def mute_role(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: Reason | None = None,
        durata: app_commands.Range[str, 1, 20] | None = None,
        hardmute: bool = False,
        vocale: Literal["niente", "scollega", "sposta"] = "niente",
        canale_vocale: discord.VoiceChannel | discord.StageChannel | None = None,
        dm: bool | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_ACTIONS):
            return
        reason = await risolvi_motivo(interaction, reason)
        if reason is None:
            return
        if not await check_can_moderate(interaction, member):
            return
        interaction = await conferma_sanzione(interaction, member, "mute", reason, livello=Livello.MOD)
        if interaction is None:
            return
        if not await _voce_del_mute_ok(interaction, vocale, canale_vocale):
            return

        secondi = None
        if durata is not None:
            try:
                secondi = parse_duration(durata)
            except ValueError as exc:
                await interaction.response.send_message(testo_errore(exc, await lingua_interazione(interaction)), ephemeral=True)
                return
            if secondi > MAX_MUTE_SECONDI:
                await interaction.response.send_message(
                    await testo_per(interaction, "softbanmute_un_mute_tempo_dura_al"),
                    ephemeral=True,
                )
                return

        await interaction.response.defer()
        guild = interaction.guild

        role = await _get_or_create_mute_role(guild)
        if role is None:
            await interaction.followup.send(
                await testo_per(interaction, "softbanmute_non_sono_riuscito_creare_il"),
                ephemeral=True,
            )
            return

        # Lo stato si scrive PRIMA di togliere i ruoli: se il bot si ferma a metà,
        # i ruoli tolti si ricordano comunque.
        precedente = await moderation_repo.get_mute_state(guild.id, member.id)
        ruoli_ora = ruoli_hardmute(info_ruoli(member.roles), guild.me.top_role.position, role.id) if hardmute else []
        ruoli = ruoli_dopo_nuovo_mute(
            bool(precedente and precedente["hard"]), list(precedente["ruoli"]) if precedente else [],
            ruoli_ora, hardmute,
        )
        fine = in_seconds(secondi) if secondi is not None else None
        hard = hardmute or bool(precedente and precedente["hard"])
        if hard:
            await moderation_repo.save_mute_state(guild.id, member.id, True, ruoli, None, fine)

        try:
            if ruoli_ora:
                da_togliere = [r for r in member.roles if r.id in set(ruoli_ora)]
                await member.remove_roles(*da_togliere, reason=audit_reason(await motivo_registro(guild, "reg_softban_mute_hardmute", reason=reason)))
            await member.add_roles(role, reason=audit_reason(reason))
        except discord.HTTPException:
            if ruoli_ora:  # a metà: si rimette quello che si è già tolto
                try:
                    await member.add_roles(*ruoli_da_riprendere(guild, ruoli_ora), reason=await motivo_registro(guild, "reg_softban_mute_hardmute_fallito"))
                except discord.HTTPException:
                    logger.warning("Hardmute fallito a metà per %s (server %s).", member.id, guild.id)
            if precedente is None:
                await moderation_repo.delete_mute_state(guild.id, member.id)
            else:
                await moderation_repo.save_mute_state(
                    guild.id, member.id, precedente["hard"], list(precedente["ruoli"]),
                    precedente["case_number"], precedente["finisce_il"],
                )
            await interaction.followup.send(
                await testo_per(interaction, "softbanmute_non_sono_riuscito_ad_assegnare"),
                ephemeral=True,
            )
            return

        # Un mute nuovo sostituisce quello di prima (e la sua scadenza).
        await scheduler.cancel_for_user(guild.id, member.id, SCHEDULED_MUTE_EXPIRE)
        await moderation_repo.revoke_active_cases_for_user(
            guild.id, member.id, MUTE_ROLE_ACTION_TYPE, interaction.user.id
        )
        case_number = await moderation_repo.create_case(
            guild_id=guild.id,
            user_id=member.id,
            moderator_id=interaction.user.id,
            action_type=MUTE_ROLE_ACTION_TYPE,
            reason=reason,
            duration_seconds=secondi,
        )
        # Lo stato serve sempre: fa restare il mute al rientro e porta la fine.
        await moderation_repo.save_mute_state(guild.id, member.id, hard, ruoli, case_number, fine)
        if fine is not None:
            await scheduler.schedule(
                guild_id=guild.id,
                user_id=member.id,
                action_type=SCHEDULED_MUTE_EXPIRE,
                execute_at=fine,
                payload={"caso": case_number},
            )

        lingua = await lingua_risposta(guild.id, pubblica=True)
        titolo = t("softbanmute_titolo_hardmute" if hardmute else "softbanmute_titolo_mute", lingua)
        embed = _case_embed(titolo, discord.Color.dark_grey(), member, interaction.user, reason, case_number, lingua)
        if fine is not None:
            embed.add_field(
                name=await testo_per(interaction, "softbanmute_fine", pubblica=True),
                value=f"{discord.utils.format_dt(fine, 'R')} ({format_duration(secondi, lingua)})",
                inline=True,
            )
        if hardmute:
            embed.add_field(name=await testo_per(interaction, "softbanmute_ruoli_tolti", pubblica=True), value=str(len(ruoli_ora)), inline=True)
        await post_to_mod_log(guild, embed)
        dm_embed = await moderation_dm.costruisci(
            guild, "mute", titolo=titolo, colore=discord.Color.dark_grey(), moderatore=interaction.user,
            motivo=reason, caso=case_number, durata_s=secondi if fine is not None else None,
        )
        await try_dm(member, dm_embed, azione="mute", guild_id=guild.id, forza=dm)
        await invia_esito(interaction, embed, seguito=True)
        await _togli_dal_vocale(interaction, member, vocale, canale_vocale)

    @comando_di_gruppo(
        "mod-sanzioni",
        nome="unmute",
        descrizione="Rimuove il ruolo mute da un membro.",
    )
    @app_commands.describe(member="Il membro da cui rimuovere il mute", reason="Motivo")
    @app_commands.autocomplete(reason=completa_motivo)
    async def unmute_role(
        self, interaction: discord.Interaction, member: discord.Member, reason: Reason | None = None
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_ACTIONS):
            return
        reason = await risolvi_motivo(interaction, reason)
        if reason is None:
            return

        # Gerarchia e ruoli immuni, come per mute e libera: chi sta sotto non libera chi sta sopra.
        if not await check_can_moderate(interaction, member):
            return

        role_id = await db.get_guild_setting(interaction.guild.id, SETTING_MUTE_ROLE_ID)
        if role_id is None:
            await interaction.response.send_message(
                await testo_per(interaction, "softbanmute_nessun_ruolo_mute_configurato_su"), ephemeral=True
            )
            return

        role = interaction.guild.get_role(role_id)
        stato = await moderation_repo.get_mute_state(interaction.guild.id, member.id)
        if (role is None or role not in member.roles) and stato is None:
            await interaction.response.send_message(
                await testo_per(interaction, "softbanmute_non_ha_il_ruolo_mute", mention=member.mention), ephemeral=True
            )
            return

        await interaction.response.defer()
        if not await self._rilascia_mute(interaction.guild, member, stato, reason, interaction.user.id):
            await interaction.followup.send(
                await testo_per(interaction, "softbanmute_non_sono_riuscito_sistemare_ruoli"),
                ephemeral=True,
            )
            return

        await interaction.followup.send(await testo_per(interaction, "softbanmute_ruolo_mute_rimosso_da", pubblica=True, mention=member.mention))
        log_embed = discord.Embed(title=await testo_per(interaction, "softbanmute_mute_ruolo_tolto", pubblica=True), color=discord.Color.green())
        log_embed.add_field(name=await testo_per(interaction, "banappeal_utente", pubblica=True), value=f"{member.mention} ({member.id})", inline=False)
        log_embed.add_field(name=await testo_per(interaction, "channelcontr_moderatore", pubblica=True), value=interaction.user.mention, inline=True)
        log_embed.add_field(name=await testo_per(interaction, "channelcontr_motivo", pubblica=True), value=reason, inline=False)
        await post_to_mod_log(interaction.guild, log_embed)


    # ================================================================
    # Quarantena a mano (MOD-016)
    # ================================================================
    async def handle_quarantena_fine(self, guild_id: int, user_id: int, payload: dict) -> None:
        """Lo scheduler: la quarantena a tempo è finita."""
        stato = await moderation_repo.get_quarantena(guild_id, user_id)
        if stato is None or stato["case_number"] != payload.get("caso"):
            return  # tolta prima, oppure sostituita da una più nuova
        guild = self.bot.get_guild(guild_id)
        if guild is None:
            return
        member = await trova_membro(guild, user_id)
        if member is None:  # fuori dal server: niente da ridare, si chiude lo stato e il caso
            await moderation_repo.revoke_case(guild_id, stato["case_number"], self.bot.user.id)
            await moderation_repo.elimina_quarantena(guild_id, user_id)
            return
        if await moderation_quarantena.libera(guild, member, "Quarantena scaduta", self.bot.user.id) is False:
            raise RuntimeError("ruoli della quarantena non sistemati")  # lo scheduler riprova

    @comando_di_gruppo(
        "mod-sanzioni",
        nome="quarantena",
        descrizione="Toglie i ruoli a un membro e gli dà il ruolo di quarantena (anche a tempo).",
    )
    @app_commands.describe(
        member="Il membro da mettere in quarantena",
        reason="Motivo della quarantena",
        durata="Per quanto tempo (es. 2h, 3d). Vuoto: finché non lo liberi (max 1 anno)",
    )
    @app_commands.autocomplete(reason=completa_motivo)
    async def quarantena(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        reason: Reason | None = None,
        durata: app_commands.Range[str, 1, 20] | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_ACTIONS):
            return
        reason = await risolvi_motivo(interaction, reason)
        if reason is None:
            return
        if not await check_can_moderate(interaction, member):
            return
        guild = interaction.guild
        if not guild.me.guild_permissions.manage_roles:
            await interaction.response.send_message(await testo_per(interaction, "quarantena_bot_senza_permesso"), ephemeral=True)
            return
        fine = None
        if durata is not None:
            try:
                secondi = parse_duration(durata)
            except ValueError as exc:
                await interaction.response.send_message(testo_errore(exc, await lingua_interazione(interaction)), ephemeral=True)
                return
            if not 60 <= secondi <= moderation_quarantena.MAX_DURATA_SECONDI:
                await interaction.response.send_message(await testo_per(interaction, "quarantena_durata_non_valida"), ephemeral=True)
                return
            fine = discord.utils.utcnow() + timedelta(seconds=secondi)
        interaction = await conferma_sanzione(interaction, member, "quarantena", reason, livello=Livello.MOD)
        if interaction is None:
            return
        await interaction.response.defer()
        await scheduler.cancel_for_user(guild.id, member.id, moderation_quarantena.SCHEDULED_QUARANTENA_FINE)
        riuscita, caso, non_tolti = await moderation_quarantena.metti(member, audit_reason(await motivo_registro(guild, "reg_softban_mute_quarantena", reason=reason)), interaction.user.id, fine)
        if not riuscita:
            await interaction.followup.send(await testo_per(interaction, "quarantena_non_riuscita"), ephemeral=True)
            return
        if fine is not None:
            await scheduler.schedule(
                guild.id, member.id, moderation_quarantena.SCHEDULED_QUARANTENA_FINE, fine, payload={"caso": caso}
            )
        lingua = await lingua_risposta(guild.id, pubblica=True)
        embed = _case_embed(
            t("softbanmute_titolo_quarantena", lingua), discord.Color.dark_orange(), member, interaction.user, reason, caso, lingua
        )
        if fine is not None:
            embed.add_field(name=await testo_per(interaction, "softbanmute_fine", pubblica=True), value=discord.utils.format_dt(fine, "R"), inline=True)
        if non_tolti:
            embed.set_footer(text=await testo_per(interaction, "quarantena_ruoli_non_tolti", pubblica=True))
        await invia_esito(interaction, embed, seguito=True)
        await post_to_mod_log(guild, embed)

    @comando_di_gruppo(
        "mod-sanzioni",
        nome="libera",
        descrizione="Toglie la quarantena a un membro e gli ridà i ruoli di prima.",
    )
    @app_commands.describe(member="Il membro da liberare", reason="Motivo")
    @app_commands.autocomplete(reason=completa_motivo)
    async def libera(
        self, interaction: discord.Interaction, member: discord.Member, reason: Reason | None = None
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_ACTIONS):
            return
        reason = await risolvi_motivo(interaction, reason)
        if reason is None:
            return
        if not await check_can_moderate(interaction, member):
            return
        await interaction.response.defer()
        await scheduler.cancel_for_user(interaction.guild.id, member.id, moderation_quarantena.SCHEDULED_QUARANTENA_FINE)
        esito = await moderation_quarantena.libera(interaction.guild, member, audit_reason(await motivo_registro(interaction.guild, "reg_softban_mute_quarantena_tolta", reason=reason)), interaction.user.id)
        if esito is None:
            await interaction.followup.send(await testo_per(interaction, "quarantena_non_in_quarantena", mention=member.mention), ephemeral=True)
            return
        if esito is False:
            await interaction.followup.send(await testo_per(interaction, "softbanmute_non_sono_riuscito_sistemare_ruoli"), ephemeral=True)
            return
        lingua = await lingua_risposta(interaction.guild.id, pubblica=True)
        embed = discord.Embed(title=t("softbanmute_quarantena_tolta", lingua), color=discord.Color.green())
        embed.add_field(name=t("modact_utente", lingua), value=f"{member.mention} ({member.id})", inline=False)
        embed.add_field(name=t("modact_moderatore", lingua), value=interaction.user.mention, inline=True)
        embed.add_field(name=t("modact_motivo", lingua), value=reason, inline=False)
        await interaction.followup.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
        await post_to_mod_log(interaction.guild, embed)


async def setup(bot: commands.Bot) -> None:
    cog = ModerationSoftbanMuteCog(bot)
    await bot.add_cog(cog)
    scheduler.register_handler(moderation_quarantena.SCHEDULED_QUARANTENA_FINE, cog.handle_quarantena_fine)
    scheduler.register_handler(SCHEDULED_MUTE_EXPIRE, cog.handle_mute_expire)
