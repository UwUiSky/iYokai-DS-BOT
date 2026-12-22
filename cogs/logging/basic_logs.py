"""
cogs/logging/basic_logs.py
=============================
Logging semplificato: join, leave, ban, unban, creazione/eliminazione
ruoli, cambi di ruolo e nickname sui membri. Modulo SEMPRE GRATUITO
(MODULE_LOGGING). Comandi /admin-log canale (anche per messaggi, voce e server,
con canale di testo o forum) e /admin-log stato. Dove scrive lo decide
core/utilita/channel_router.py.
Funzioni coperte: SPEC §8.1-§8.5, §8.17, §8.18 (catalogo log: regex RE2, canali per tipo), §18

Ogni evento, oltre a mandare l'embed live nel canale configurato
(come sempre), viene ora anche salvato nel log eventi unificato
(core/repositories/event_log_repo.py, BACKLOG.md §3) — un embed su
Discord sparisce se il canale viene cancellato o il log scrolla via;
la riga nel DB resta, consultabile da /admin-log cerca utente e /admin-log cerca canale
(cogs/logging/logs_query.py), esportabile, e soggetta a retention
configurabile. Le due cose convivono, non si sostituiscono: l'embed
per la visibilità in tempo reale, il DB per la storia. Se l'invio
dell'embed fallisce l'evento resta nel DB e il listener non solleva.

Punto tecnico verificato prima di scrivere questo file: discord.py
NON registra un listener di un Cog per la sola convenzione del nome
`on_xxx` — serve il decorator esplicito `@commands.Cog.listener()`
su ognuno, altrimenti il metodo resta un normale metodo Python che
Discord non chiama mai. Verificato empiricamente (non assunto) prima
di scrivere tutti i listener sottostanti.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from datetime import datetime

import discord
from discord import app_commands
from discord.ext import commands

from cogs.moderation._shared import MODULE_ACTIONS, SETTING_MOD_LOG_CHANNEL, ensure_module_enabled
from core import channel_router as router
from core import log_personalizza
from core.channel_router import (
    descrizione_tipo,
    SETTING_LOG_CHANNEL,
    TIPI_LOG,
    TIPO_EVENTI,
)
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.database import db
from core.i18n import lingua_interazione, lingua_risposta, t, testo_per
from core.log_ignora_filtro import evento_da_ignorare
from core.log_eventi_logic import etichetta_interruttore
from core.repositories.log_eventi_repo import log_eventi_repo
from core.repositories.log_personalizza_repo import log_personalizza_repo
from core.repositories.event_log_repo import event_log_repo

logger = logging.getLogger("iyokai.logging.basic")

MODULE_LOGGING = "logging_basic"
MAX_CARATTERI_ELENCO_RUOLI = 1000
TIPO_LOG_EVENTI = TIPO_EVENTI
TIPO_LOG_SANZIONI = "sanzioni"


def diff_roles(
    before_role_ids: set[int], after_role_ids: set[int]
) -> tuple[set[int], set[int]]:
    """
    Calcola quali ruoli sono stati aggiunti e quali rimossi tra due
    istantanee di ruoli di un membro. Logica pura (solo insiemi di
    interi), testata separatamente da qualunque evento Discord reale.
    """
    added = after_role_ids - before_role_ids
    removed = before_role_ids - after_role_ids
    return added, removed


def nickname_changed(before_nick: str | None, after_nick: str | None) -> bool:
    """
    True se il nickname è cambiato. Logica pura a sé (non solo un
    `!=` inline nel listener) per lo stesso motivo di diff_roles:
    resta testabile senza un evento Discord reale, e il caso limite
    "nickname rimosso" (torna None, cioè il nome utente base) è
    comunque un cambiamento — non va confuso con "nessun cambiamento".
    """
    return before_nick != after_nick


def timeout_cambio(prima, dopo, adesso) -> tuple[str, object] | None:
    """
    LOG-009: cosa è successo al timeout di un membro, comunque sia stato dato (comando del bot
    o menu di Discord). ("dato" | "tolto" | "cambiato", fino a quando) oppure None.
    Un timeout scaduto da solo non manda nessun evento e qui non conta come attivo.
    """
    attivo_prima = isinstance(prima, datetime) and prima > adesso
    attivo_dopo = isinstance(dopo, datetime) and dopo > adesso
    if not attivo_prima and attivo_dopo:
        return "dato", dopo
    if attivo_prima and not attivo_dopo:
        return "tolto", None
    if attivo_prima and attivo_dopo and prima != dopo:
        return "cambiato", dopo
    return None


def cambi_utente(prima, dopo) -> list[tuple[str, str | None, str | None]]:
    """
    LOG-007 e LOG-008: cambi del profilo di un utente (non del server): nome utente, nome visualizzato,
    avatar. [(tipo, prima, dopo)]; per l'avatar i valori sono None (l'immagine nuova si mostra a parte).
    """
    cambi: list[tuple[str, str | None, str | None]] = []
    if prima.name != dopo.name:
        cambi.append(("username", prima.name, dopo.name))
    if getattr(prima, "global_name", None) != getattr(dopo, "global_name", None):
        cambi.append(("display_name", getattr(prima, "global_name", None), getattr(dopo, "global_name", None)))
    chiave_prima = prima.avatar.key if getattr(prima, "avatar", None) else None
    chiave_dopo = dopo.avatar.key if getattr(dopo, "avatar", None) else None
    if chiave_prima != chiave_dopo:
        cambi.append(("avatar", None, None))
    return cambi


def elenco_ruoli(role_ids: Iterable[int]) -> str:
    """
    Menzioni dei ruoli separate da virgola, tagliate a 1000 caratteri
    (un campo di embed ne tiene 1024). Se qualcuno resta fuori lo dice
    con "+N altri".
    """
    menzioni = [f"<@&{role_id}>" for role_id in role_ids]
    mostrate: list[str] = []
    lunghezza = 0
    for menzione in menzioni:
        lunghezza += len(menzione) + 2  # 2 = ", "
        if lunghezza > MAX_CARATTERI_ELENCO_RUOLI:
            break
        mostrate.append(menzione)

    testo = ", ".join(mostrate)
    esclusi = len(menzioni) - len(mostrate)
    if esclusi:
        testo += f" +{esclusi} altri"
    return testo


async def _send_log(channel, embed: discord.Embed, evento: str, tipo: str = TIPO_EVENTI) -> None:
    """
    Manda l'embed nella destinazione dei log, se l'evento non è spento
    (LOG-017). Se Discord lo rifiuta (permesso tolto, canale cancellato,
    errore del servizio) il router scrive una riga nel log del bot e, per
    permesso o canale mancante, avvisa il proprietario una volta sola:
    l'evento è già nel database.
    """
    if not await log_eventi_repo.evento_acceso(channel.guild.id, evento):
        return
    channel, tipo = await log_personalizza.personalizza(channel.guild, tipo, evento, channel, embed)  # LOG-016, LOG-026
    await router.invia_a(channel, channel.guild, tipo, embed=embed)


async def _get_log_channel(guild: discord.Guild, tipo: str = TIPO_EVENTI):
    """
    Destinazione dei log di `tipo` (canale di testo o post di un forum)
    solo se il modulo è attivo E un canale è stato scelto E esiste
    ancora. In ogni altro caso None: i listener non fanno nulla, senza
    mai sollevare un errore (un evento non ha nessuno a cui rispondere).
    """
    if not await db.is_module_active_for_guild(guild.id, MODULE_LOGGING):
        return None
    predefinito = await db.get_guild_setting(guild.id, SETTING_LOG_CHANNEL)
    return await router.destinazione(guild, tipo, predefinito)


class BasicLogsCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # ================================================================
    # Comandi di configurazione
    # ================================================================
    @comando_di_gruppo(
        "admin-log", nome="canale", descrizione="Imposta il canale (o il forum) dei log del server."
    )
    @app_commands.describe(
        channel="Canale di testo o forum dove verranno inviati i log",
        tipo="Che cosa inviare nel canale (default: eventi del server)",
    )
    @app_commands.choices(
        tipo=[
            app_commands.Choice(name="Eventi del server", value=TIPO_LOG_EVENTI),
            app_commands.Choice(name="Messaggi cancellati e modificati", value="messaggi"),
            app_commands.Choice(name="Entrate e uscite dai vocali", value="voce"),
            app_commands.Choice(name="Canali, inviti e impostazioni del server", value="server"),
            app_commands.Choice(name="Sanzioni di moderazione", value=TIPO_LOG_SANZIONI),
        ]
    )
    async def logs_setup(  # LOG-014: un canale per ogni gruppo di eventi (messaggi, membri, voce, server)
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel | discord.ForumChannel,
        tipo: str = TIPO_LOG_EVENTI,
    ) -> None:
        if interaction.guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"),
                ephemeral=True,
            )
            return

        if tipo == TIPO_LOG_SANZIONI:
            if isinstance(channel, discord.ForumChannel):
                await interaction.response.send_message(
                    await testo_per(interaction, "basiclogs_le_sanzioni_vanno_in_un"),
                    ephemeral=True,
                )
                return
            if not await ensure_module_enabled(interaction, MODULE_ACTIONS):
                return
            await db.set_guild_setting(interaction.guild.id, SETTING_MOD_LOG_CHANNEL, channel.id)
            await interaction.response.send_message(
                await testo_per(interaction, "basiclogs_le_sanzioni_verranno_registrate_anche", mention=channel.mention),
                ephemeral=True,
            )
            return

        permessi = channel.permissions_for(interaction.guild.me)
        servono = permessi.view_channel and permessi.send_messages and permessi.embed_links
        if isinstance(channel, discord.ForumChannel):
            # Il primo log crea un post, i successivi scrivono dentro il post.
            servono = servono and permessi.create_public_threads and permessi.send_messages_in_threads
        if not servono:
            await interaction.response.send_message(
                await testo_per(interaction, "basiclogs_mi_mancano_permessi_in_servono", mention=channel.mention),
                ephemeral=True,
            )
            return

        if tipo == TIPO_LOG_EVENTI:
            # Il canale degli eventi è anche quello di riserva degli altri tipi.
            await db.set_guild_setting(interaction.guild.id, SETTING_LOG_CHANNEL, channel.id)
        await router.output_channel_repo.imposta(interaction.guild.id, tipo, channel.id)
        chiave = (
            "basic_logs_log_inviati_nel_forum" if isinstance(channel, discord.ForumChannel)
            else "basic_logs_log_inviati_nel_canale"
        )
        await interaction.response.send_message(
            await testo_per(interaction, chiave, tipo=descrizione_tipo(tipo, await lingua_interazione(interaction)), canale=channel.mention),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-log", nome="stato", descrizione="Mostra dove vanno i log del server."
    )
    async def logs_status(self, interaction: discord.Interaction) -> None:
        if interaction.guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"),
                ephemeral=True,
            )
            return

        guild = interaction.guild
        generale = await db.get_guild_setting(guild.id, SETTING_LOG_CHANNEL)
        if generale is None and not await router.output_channel_repo.elenco(guild.id):
            await interaction.response.send_message(
                await testo_per(interaction, "basiclogs_nessun_canale_di_log_configurato"),
                ephemeral=True,
            )
            return

        scelte = {r.tipo: r for r in await router.output_channel_repo.elenco(guild.id)}
        lingua = await lingua_interazione(interaction)
        righe = []
        for tipo in TIPI_LOG:
            riga = scelte.get(tipo)
            if riga is not None and not riga.esplicito and riga.channel_id != generale:
                riga = None  # riga di ripiego di un canale che non è più il generale
            esplicito = riga is not None and riga.esplicito
            channel_id = riga.channel_id if esplicito else generale
            if channel_id is None:
                righe.append(f"**{descrizione_tipo(tipo, lingua)}**: {t('log_basic_non_impostato', lingua)}")
                continue
            canale = guild.get_channel(channel_id)
            testo = canale.mention if canale is not None else t("log_basic_canale_eliminato", lingua, id=channel_id)
            extra = "" if esplicito else t("log_basic_riserva", lingua)
            if riga is not None and riga.avvisato:
                extra = t("log_basic_non_riesco", lingua)
            righe.append(f"**{descrizione_tipo(tipo, lingua)}**: {testo}{extra}")
        scelte_evento = await log_personalizza_repo.carica(guild.id)  # LOG-016, LOG-026
        for chiave, canale_id in sorted(scelte_evento.rotte.items()):
            nome_evento = etichetta_interruttore(chiave, lingua)
            canale = guild.get_channel(canale_id)
            righe.append(f"**{nome_evento}**: {canale.mention if canale is not None else t('log_basic_canale_eliminato', lingua, id=canale_id)}")
        if scelte_evento.formati:
            righe.append(t("log_basic_testo_tuo", lingua, eventi=", ".join(etichetta_interruttore(c, lingua) for c in sorted(scelte_evento.formati))))
        await interaction.response.send_message("\n".join(righe)[:2000], ephemeral=True)

    # ================================================================
    # Membri
    # ================================================================
    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        if not await db.is_module_active_for_guild(member.guild.id, MODULE_LOGGING):
            return

        await event_log_repo.log_event(
            member.guild.id, "member_join", target_user_id=member.id
        )

        channel = await _get_log_channel(member.guild)
        if channel is None:
            return

        lingua = await lingua_risposta(member.guild.id, pubblica=True)
        embed = discord.Embed(
            title=t("basic_logs_membro_entrato", lingua),
            color=discord.Color.green(),
            timestamp=discord.utils.utcnow(),
        )
        embed.add_field(name=t("banappeal_utente", lingua), value=f"{member.mention} ({member.id})", inline=False)
        embed.add_field(
            name=t("basic_logs_account_creato_il", lingua),
            value=discord.utils.format_dt(member.created_at, style="F"),
            inline=False,
        )
        embed.set_thumbnail(url=member.display_avatar.url)
        await _send_log(channel, embed, "member_join")

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member) -> None:
        """
        Copre sia chi esce volontariamente sia chi viene espulso: a
        livello di evento Discord non fornisce questa distinzione qui
        (serve interrogare l'audit log con una query separata, che
        aggiungerebbe un'altra chiamata API per ogni singola uscita —
        non ne vale la pena per un log "semplificato"). Un kick fatto
        con /mod-ban kick di iYokai risulta già loggato con motivo e
        moderatore nel case system di Moderation: questo evento resta
        un log generico di presenza, non sostituisce quello.
        """
        if not await db.is_module_active_for_guild(member.guild.id, MODULE_LOGGING):
            return

        await event_log_repo.log_event(
            member.guild.id, "member_remove", target_user_id=member.id
        )

        channel = await _get_log_channel(member.guild)
        if channel is None:
            return

        lingua = await lingua_risposta(member.guild.id, pubblica=True)
        embed = discord.Embed(
            title=t("basic_logs_membro_uscito", lingua),
            color=discord.Color.orange(),
            timestamp=discord.utils.utcnow(),
        )
        embed.add_field(name=t("banappeal_utente", lingua), value=f"{member} ({member.id})", inline=False)
        if member.joined_at is not None:
            embed.add_field(
                name=t("basic_logs_era_nel_server_dal", lingua),
                value=discord.utils.format_dt(member.joined_at, style="F"),
                inline=False,
            )
        await _send_log(channel, embed, "member_remove")

    @commands.Cog.listener()
    async def on_member_ban(self, guild: discord.Guild, user: discord.User) -> None:
        if not await db.is_module_active_for_guild(guild.id, MODULE_LOGGING):
            return

        await event_log_repo.log_event(guild.id, "member_ban", target_user_id=user.id)

        channel = await _get_log_channel(guild)
        if channel is None:
            return

        lingua = await lingua_risposta(guild.id, pubblica=True)
        embed = discord.Embed(
            title=t("basic_logs_utente_bannato", lingua),
            color=discord.Color.red(),
            timestamp=discord.utils.utcnow(),
        )
        embed.add_field(name=t("banappeal_utente", lingua), value=f"{user} ({user.id})", inline=False)
        await _send_log(channel, embed, "member_ban")

    @commands.Cog.listener()
    async def on_member_unban(self, guild: discord.Guild, user: discord.User) -> None:
        if not await db.is_module_active_for_guild(guild.id, MODULE_LOGGING):
            return

        await event_log_repo.log_event(guild.id, "member_unban", target_user_id=user.id)

        channel = await _get_log_channel(guild)
        if channel is None:
            return

        lingua = await lingua_risposta(guild.id, pubblica=True)
        embed = discord.Embed(
            title=t("basic_logs_utente_sbannato", lingua),
            color=discord.Color.green(),
            timestamp=discord.utils.utcnow(),
        )
        embed.add_field(name=t("banappeal_utente", lingua), value=f"{user} ({user.id})", inline=False)
        await _send_log(channel, embed, "member_unban")

    @commands.Cog.listener()
    async def on_member_update(
        self, before: discord.Member, after: discord.Member
    ) -> None:
        before_role_ids = {role.id for role in before.roles}
        after_role_ids = {role.id for role in after.roles}
        added_ids, removed_ids = diff_roles(before_role_ids, after_role_ids)
        roles_changed = bool(added_ids or removed_ids)
        nick_changed = nickname_changed(before.nick, after.nick)
        timeout = timeout_cambio(
            getattr(before, "timed_out_until", None),
            getattr(after, "timed_out_until", None),
            discord.utils.utcnow(),
        )

        if not roles_changed and not nick_changed and timeout is None:
            return

        if not await db.is_module_active_for_guild(after.guild.id, MODULE_LOGGING):
            return

        if nick_changed and await evento_da_ignorare(after.guild, membro=after):
            # D34: di un membro ignorato sparisce solo il soprannome; ruoli e timeout restano.
            nick_changed = False
            if not roles_changed and timeout is None:
                return

        if roles_changed:
            await event_log_repo.log_event(
                after.guild.id,
                "role_update",
                target_user_id=after.id,
                # set non è serializzabile in JSON: list() esplicito,
                # non lasciato implicito a json.dumps che solleverebbe.
                details={"added": list(added_ids), "removed": list(removed_ids)},
            )
        if nick_changed:
            await event_log_repo.log_event(
                after.guild.id,
                "nickname_update",
                target_user_id=after.id,
                details={"before": before.nick, "after": after.nick},
            )

        if timeout is not None:
            await event_log_repo.log_event(
                after.guild.id,
                "timeout_update",
                target_user_id=after.id,
                details={"azione": timeout[0], "fino_a": timeout[1].isoformat() if timeout[1] else None},
            )

        channel = await _get_log_channel(after.guild)
        if channel is None:
            return

        lingua = await lingua_risposta(after.guild.id, pubblica=True)
        if timeout is not None:
            azione, fino_a = timeout
            titoli = {
                "dato": "basic_logs_timeout_dato", "tolto": "basic_logs_timeout_tolto",
                "cambiato": "basic_logs_timeout_modificato",
            }
            embed = discord.Embed(
                title=t(titoli[azione], lingua),
                color=discord.Color.green() if azione == "tolto" else discord.Color.orange(),
                timestamp=discord.utils.utcnow(),
            )
            embed.add_field(name=t("banappeal_utente", lingua), value=f"{after.mention} ({after.id})", inline=False)
            if fino_a is not None:
                embed.add_field(name=t("basic_logs_fino_a", lingua), value=discord.utils.format_dt(fino_a, "f"), inline=False)
            await _send_log(channel, embed, "timeout_update")

        if roles_changed:
            embed = discord.Embed(
                title=t("basic_logs_ruoli_aggiornati", lingua),
                color=discord.Color.blurple(),
                timestamp=discord.utils.utcnow(),
            )
            embed.add_field(
                name=t("banappeal_utente", lingua), value=f"{after.mention} ({after.id})", inline=False
            )
            if added_ids:
                embed.add_field(
                    name=t("basic_logs_aggiunti", lingua),
                    value=elenco_ruoli(added_ids),
                    inline=False,
                )
            if removed_ids:
                embed.add_field(
                    name=t("basic_logs_rimossi", lingua),
                    value=elenco_ruoli(removed_ids),
                    inline=False,
                )
            await _send_log(channel, embed, "role_update")

        if nick_changed:
            embed = discord.Embed(
                title=t("basic_logs_nickname_aggiornato", lingua),
                color=discord.Color.blurple(),
                timestamp=discord.utils.utcnow(),
            )
            embed.add_field(
                name=t("banappeal_utente", lingua), value=f"{after.mention} ({after.id})", inline=False
            )
            embed.add_field(
                name=t("snipe_prima", lingua), value=before.nick or t("log_nessuno", lingua), inline=True
            )
            embed.add_field(
                name=t("snipe_dopo", lingua), value=after.nick or t("log_nessuno", lingua), inline=True
            )
            await _send_log(channel, embed, "nickname_update")

    @commands.Cog.listener()
    async def on_user_update(self, before: discord.User, after: discord.User) -> None:
        """LOG-007 e LOG-008: nome utente, nome visualizzato e avatar, in ogni server in cui è presente."""
        cambi = cambi_utente(before, after)
        if not cambi:
            return
        titoli = {
            "username": "basic_logs_nome_utente_cambiato",
            "display_name": "basic_logs_nome_visualizzato_cambiato",
            "avatar": "basic_logs_avatar_cambiato",
        }
        for guild in getattr(after, "mutual_guilds", None) or []:
            if not await db.is_module_active_for_guild(guild.id, MODULE_LOGGING):
                continue
            for tipo, prima, dopo in cambi:
                await event_log_repo.log_event(
                    guild.id,
                    f"{tipo}_update",
                    target_user_id=after.id,
                    details={"before": prima, "after": dopo},
                )
            channel = await _get_log_channel(guild)
            if channel is None:
                continue
            lingua = await lingua_risposta(guild.id, pubblica=True)
            for tipo, prima, dopo in cambi:
                embed = discord.Embed(title=t(titoli[tipo], lingua), color=discord.Color.blurple(), timestamp=discord.utils.utcnow())
                embed.add_field(name=t("banappeal_utente", lingua), value=f"<@{after.id}> ({after.id})", inline=False)
                if tipo == "avatar":
                    embed.set_thumbnail(url=after.display_avatar.url)
                else:
                    embed.add_field(name=t("snipe_prima", lingua), value=(prima or t("basic_logs_nessuno", lingua))[:1024], inline=True)
                    embed.add_field(name=t("snipe_dopo", lingua), value=(dopo or t("basic_logs_nessuno", lingua))[:1024], inline=True)
                await _send_log(channel, embed, f"{tipo}_update")

    # ================================================================
    # Ruoli del server (creazione/eliminazione, non assegnazione)
    # ================================================================
    @commands.Cog.listener()
    async def on_guild_role_create(self, role: discord.Role) -> None:
        if not await db.is_module_active_for_guild(role.guild.id, MODULE_LOGGING):
            return

        await event_log_repo.log_event(
            role.guild.id, "role_create", role_id=role.id, details={"name": role.name}
        )

        channel = await _get_log_channel(role.guild)
        if channel is None:
            return

        lingua = await lingua_risposta(role.guild.id, pubblica=True)
        embed = discord.Embed(
            title=t("basic_logs_ruolo_creato", lingua),
            description=f"{role.mention} (`{role.name}`)",
            color=discord.Color.green(),
            timestamp=discord.utils.utcnow(),
        )
        await _send_log(channel, embed, "role_create")

    @commands.Cog.listener()
    async def on_guild_role_delete(self, role: discord.Role) -> None:
        if not await db.is_module_active_for_guild(role.guild.id, MODULE_LOGGING):
            return

        # role_id resta salvato anche se il ruolo non esiste più: non
        # c'è una foreign key reale verso i ruoli Discord, è solo un
        # riferimento per l'indice — interrogare "tutto ciò che è
        # successo al ruolo X" deve includere anche la sua stessa
        # eliminazione, non fermarsi appena il ruolo sparisce.
        await event_log_repo.log_event(
            role.guild.id, "role_delete", role_id=role.id, details={"name": role.name}
        )

        channel = await _get_log_channel(role.guild)
        if channel is None:
            return

        lingua = await lingua_risposta(role.guild.id, pubblica=True)
        embed = discord.Embed(
            title=t("basic_logs_ruolo_eliminato", lingua),
            description=f"`{role.name}`",
            color=discord.Color.red(),
            timestamp=discord.utils.utcnow(),
        )
        await _send_log(channel, embed, "role_delete")


async def setup(bot: commands.Bot) -> None:
    from core.premium import PremiumModule, registry

    registry.register(
        PremiumModule(
            name=MODULE_LOGGING,
            display_name="Logging semplificato",
            category="logging",
            description="Log di join/leave/ban/unban e modifiche ai ruoli.",
            premium_capable=False,
        )
    )
    await bot.add_cog(BasicLogsCog(bot))
