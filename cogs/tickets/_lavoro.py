"""
cogs/tickets/_lavoro.py
=======================
Lavoro dello staff su un ticket aperto: presa in carico, membri, passaggio, note, nome, priorità.
Funzioni coperte: SPEC §13
"""

# NF-13 (#84): pannelli multipli con modulo di domande, chiusura automatica
# per inattività (scheduler, azione `ticket_autoclose`) e voto a stelle in DM.
# Le regole pure stanno in core/ticket/ticket_form_logic.py, i dati in
# core/repositories/ticket_form_repo.py. I bottoni dei pannelli e del voto sono
# DynamicItem: rispondono anche dopo un riavvio (bot.add_dynamic_items in setup).

from __future__ import annotations

import discord
from discord import app_commands

from core.channel_rename import (
    RenameRateLimited,
    rename_channel,
    rename_limit_message,
    rename_tracker,
)
from core.command_groups import comando_di_gruppo
from core.i18n import lingua_interazione, testo_guild, testo_per
from core import ticket_opzioni_logic as opz_logic
from core.repositories.ticket_repo import (
    VALID_PRIORITIES,
    ticket_repo,
)
from core.ticket_logic import ruoli_con_accesso
from core.motivi_salvati import motivo_registro
from cogs.tickets._apertura import _puo_scavalcare
from cogs.tickets._bottoni_chiusura import vista_inizio
from cogs.tickets._comune import (
    _is_ticket_staff,
    _membro_staff,
    _opzioni_pannello,
    _ruoli_admin,
    _ruoli_staff,
    _support_role_ids,
    logger,
    registra_azione,
)

PRIORITY_EMOJI = {"normal": "🟢", "high": "🟠", "urgent": "🔴"}

# Il nome di un canale Discord va da 1 a 100 caratteri (LIM-3).
MAX_CHANNEL_NAME_LENGTH = 100


class ComandiLavoro:
    """I comandi `/ticket` dello staff mentre il ticket è aperto."""

    async def _get_ticket_or_reply(self, interaction: discord.Interaction):
        ticket = await ticket_repo.get_ticket_by_channel(interaction.channel.id)
        if ticket is None or ticket.status != "open":
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_questo_comando_funziona_solo_dentro"),
                ephemeral=True,
            )
            return None
        return ticket

    async def _get_ticket_for_staff_or_reply(self, interaction: discord.Interaction):
        """Come _get_ticket_or_reply, ma solo per lo staff dei ticket (anche la squadra del pannello, TKT-044)."""
        if not await _is_ticket_staff(interaction, await ticket_repo.get_ticket_by_channel(interaction.channel.id)):
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_solo_lo_staff_permesso_manage"),
                ephemeral=True,
            )
            return None
        return await self._get_ticket_or_reply(interaction)

    @comando_di_gruppo("ticket", nome="claim", descrizione="Prendi in carico questo ticket.")
    async def claim(self, interaction: discord.Interaction) -> None:
        ticket = await self._get_ticket_for_staff_or_reply(interaction)
        if ticket is None:
            return

        opzioni = await _opzioni_pannello(ticket.panel_id)
        esclusiva = opzioni.claim_esclusivo != "no"
        if esclusiva and ticket.claimed_by not in (None, interaction.user.id) and not _puo_scavalcare(interaction.user):
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_il_ticket_gia_di_deve", claimed_by=ticket.claimed_by),
                ephemeral=True,
                allowed_mentions=discord.AllowedMentions.none(),
            )
            return
        await interaction.response.defer()
        # Con l'esclusiva vince uno solo anche se due lo prendono insieme (chi scavalca no).
        solo_se_libero = esclusiva and ticket.claimed_by is None
        if not await ticket_repo.claim_ticket(interaction.channel.id, interaction.user.id, solo_se_libero=solo_se_libero):
            await interaction.followup.send(await testo_per(interaction, "tickets_un_altro_dello_staff_ha"), ephemeral=True)
            return
        testo = await self._dopo_presa(
            interaction.guild, interaction.channel, ticket, interaction.user, precedente=ticket.claimed_by
        )
        await registra_azione(interaction.guild, "preso", ticket, staff_id=interaction.user.id)
        await interaction.followup.send(testo, view=vista_inizio(interaction.channel, lingua=await lingua_interazione(interaction, pubblica=True)))

    async def _dopo_presa(self, guild: discord.Guild, channel, ticket, staff, *, precedente: int | None = None) -> str:
        """
        TKT-028 categoria dei presi, TKT-050 esclusiva, TKT-053 testo. Restituisce il messaggio da
        mostrare. `precedente` è chi aveva il ticket prima: con l'esclusiva perde i suoi permessi.
        """
        opzioni = await _opzioni_pannello(ticket.panel_id)
        e_thread = isinstance(channel, discord.Thread)
        if opzioni.categoria_presi and not e_thread:
            categoria = guild.get_channel(opzioni.categoria_presi)
            if isinstance(categoria, discord.CategoryChannel) and len(categoria.channels) < opz_logic.MAX_CANALI_PER_CATEGORIA:
                try:
                    await channel.edit(category=categoria, sync_permissions=False, reason=await motivo_registro(guild, "reg_tickets_ticket_preso_in_carico"))
                except discord.HTTPException:
                    logger.warning("Ticket %s non spostato nella categoria dei presi.", channel.id)
        if opzioni.prefisso_preso:
            await self._rinomina_con_prefisso(
                channel, opzioni.prefisso_preso, (opzioni.prefisso_preso, opzioni.prefisso_chiuso), "Ticket preso in carico"
            )
        if opzioni.claim_esclusivo != "no" and not e_thread:
            await self._permessi_staff(
                guild, channel, ticket.panel_id, esclusiva=opzioni.claim_esclusivo, titolare=staff,
                solo_admin=ticket.solo_admin,
            )
            if precedente is not None and precedente not in (staff.id, ticket.user_id):
                await self._togli_permessi_personali(guild, channel, precedente)
        if opzioni.testo_presa:
            return opz_logic.riempi(
                opzioni.testo_presa, utente=f"<@{ticket.user_id}>", server=guild.name,
                numero=ticket.ticket_number or 0, staff=staff.mention,
            )
        return await testo_guild(guild, "tickets_preso_in_carico_da", mention=staff.mention)

    @staticmethod
    async def _togli_permessi_personali(guild: discord.Guild, channel, user_id: int) -> None:
        """TKT-050: chi lascia (o perde) il ticket esclusivo torna ai permessi del suo ruolo."""
        membro = guild.get_member(user_id) or discord.Object(id=user_id)
        try:
            await channel.set_permissions(membro, overwrite=None, reason=await motivo_registro(guild, "reg_tickets_presa_in_carico_passata_ad"))
        except discord.HTTPException:
            logger.warning("Permessi di %s non tolti dal ticket %s.", user_id, channel.id)

    async def _permessi_staff(
        self, guild: discord.Guild, channel, panel_id, *, esclusiva: str, titolare=None, solo_admin: bool = False
    ) -> None:
        """
        TKT-050: con la presa esclusiva i ruoli dello staff non scrivono ("scrivere") o non vedono
        ("vedere"); chi ha il ticket scrive sempre. esclusiva="no" rimette i ruoli come all'apertura.
        Si cambia un permesso solo: overwrites_for + update + overwrite=.
        TKT-046: in un ticket «solo admin» i ruoli degli addetti non si toccano (restano fuori).
        """
        ruoli = ruoli_con_accesso(await _ruoli_staff(guild.id, panel_id), await _ruoli_admin(guild.id), solo_admin)
        for role_id in ruoli:
            role = guild.get_role(role_id)
            if role is None or role_id == guild.id:
                continue
            ow = channel.overwrites_for(role)
            if esclusiva == "vedere":
                ow.update(view_channel=False)
            elif esclusiva == "scrivere":
                ow.update(view_channel=True, send_messages=False)
            else:
                ow.update(view_channel=True, send_messages=True, read_message_history=True)
            try:
                await channel.set_permissions(role, overwrite=ow, reason=await motivo_registro(guild, "reg_tickets_presa_in_carico_del_ticket"))
            except discord.HTTPException:
                logger.warning("Permessi dello staff non cambiati nel ticket %s.", channel.id)
        if titolare is not None:
            ow = channel.overwrites_for(titolare)
            ow.update(view_channel=True, send_messages=True, read_message_history=True)
            try:
                await channel.set_permissions(titolare, overwrite=ow)
            except discord.HTTPException:
                logger.warning("Permessi di chi ha il ticket %s non dati.", channel.id)

    @staticmethod
    async def _bersaglio_o_risposta(interaction: discord.Interaction, member, ruolo):
        """TKT-047: un utente oppure un ruolo intero (mai @everyone). None dopo aver risposto."""
        if (member is None) == (ruolo is None):
            await interaction.response.send_message(await testo_per(interaction, "tickets_scegli_un_utente_oppure_un"), ephemeral=True)
            return None
        bersaglio = member or ruolo
        if ruolo is not None and ruolo.id == interaction.guild.id:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_everyone_non_si_puo_aggiungere"), ephemeral=True
            )
            return None
        return bersaglio

    @comando_di_gruppo("ticket", nome="add", descrizione="Aggiungi un utente o un ruolo a questo ticket.")
    @app_commands.describe(member="L'utente da aggiungere", ruolo="Oppure un ruolo intero")
    async def add(
        self,
        interaction: discord.Interaction,
        member: discord.Member | None = None,
        ruolo: discord.Role | None = None,
    ) -> None:
        ticket = await self._get_ticket_for_staff_or_reply(interaction)
        if ticket is None:
            return
        bersaglio = await self._bersaglio_o_risposta(interaction, member, ruolo)
        if bersaglio is None:
            return

        try:
            if isinstance(interaction.channel, discord.Thread):
                if not isinstance(bersaglio, discord.Member):
                    await interaction.response.send_message(await testo_per(interaction, "tickets_thread_non_disponibile"), ephemeral=True)
                    return
                await interaction.channel.add_user(bersaglio)
            else:
                await interaction.channel.set_permissions(
                    bersaglio, view_channel=True, send_messages=True, read_message_history=True
                )
        except discord.HTTPException:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_non_sono_riuscito_ad_aggiungere"),
                ephemeral=True,
            )
            return
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_aggiunto_al_ticket", pubblica=True, mention=bersaglio.mention), allowed_mentions=discord.AllowedMentions.none()
        )

    @comando_di_gruppo("ticket", nome="remove", descrizione="Rimuovi un utente o un ruolo da questo ticket.")
    @app_commands.describe(member="L'utente da rimuovere", ruolo="Oppure un ruolo intero")
    async def remove(
        self,
        interaction: discord.Interaction,
        member: discord.Member | None = None,
        ruolo: discord.Role | None = None,
    ) -> None:
        ticket = await self._get_ticket_for_staff_or_reply(interaction)
        if ticket is None:
            return
        bersaglio = await self._bersaglio_o_risposta(interaction, member, ruolo)
        if bersaglio is None:
            return
        if member is not None and member.id == getattr(interaction.guild.me, "id", None):
            # Senza la sua sovrascrittura il bot non vede più il canale: transcript ed eliminazione non vanno.
            await interaction.response.send_message(await testo_per(interaction, "tickets_non_puoi_rimuovere_il_bot"), ephemeral=True)
            return
        if ruolo is not None and (
            ruolo.managed
            or ruolo in getattr(interaction.guild.me, "roles", [])
            or ruolo.id in await _support_role_ids(interaction.guild.id)
        ):
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_questo_ruolo_dello_staff_dei"),
                ephemeral=True,
            )
            return

        try:
            if isinstance(interaction.channel, discord.Thread):
                if not isinstance(bersaglio, discord.Member):
                    await interaction.response.send_message(await testo_per(interaction, "tickets_thread_non_disponibile"), ephemeral=True)
                    return
                await interaction.channel.remove_user(bersaglio)
            else:
                await interaction.channel.set_permissions(bersaglio, overwrite=None)
        except discord.HTTPException:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_non_sono_riuscito_rimuovere_il"),
                ephemeral=True,
            )
            return
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_rimosso_dal_ticket", pubblica=True, mention=bersaglio.mention), allowed_mentions=discord.AllowedMentions.none()
        )

    @comando_di_gruppo("ticket", nome="rilascia", descrizione="Lascia la presa in carico di questo ticket.")
    async def rilascia(self, interaction: discord.Interaction) -> None:
        ticket = await self._get_ticket_for_staff_or_reply(interaction)
        if ticket is None:
            return
        if ticket.claimed_by is None:
            await interaction.response.send_message(await testo_per(interaction, "tickets_nessuno_ha_preso_in_carico"), ephemeral=True)
            return
        if ticket.claimed_by != interaction.user.id and not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_solo_chi_lo_ha_preso"), ephemeral=True
            )
            return
        await interaction.response.defer()
        await ticket_repo.release_ticket(interaction.channel.id)
        opzioni = await _opzioni_pannello(ticket.panel_id)
        if opzioni.claim_esclusivo != "no":
            await self._permessi_staff(
                interaction.guild, interaction.channel, ticket.panel_id, esclusiva="no", solo_admin=ticket.solo_admin
            )
            if ticket.claimed_by != ticket.user_id:
                await self._togli_permessi_personali(interaction.guild, interaction.channel, ticket.claimed_by)
        testo = (
            opz_logic.riempi(
                opzioni.testo_rilascio, utente=f"<@{ticket.user_id}>", server=interaction.guild.name,
                numero=ticket.ticket_number or 0, staff=interaction.user.mention,
            )
            if opzioni.testo_rilascio
            else await testo_guild(interaction.guild, "tickets_rilasciato_da", mention=interaction.user.mention)
        )
        await interaction.followup.send(testo, allowed_mentions=discord.AllowedMentions.none())

    @comando_di_gruppo("ticket", nome="passa", descrizione="Passa la presa in carico a un collega.")
    @app_commands.describe(collega="Il collega dello staff")
    async def passa(self, interaction: discord.Interaction, collega: discord.Member) -> None:
        ticket = await self._get_ticket_for_staff_or_reply(interaction)
        if ticket is None:
            return
        if collega.bot or not await _membro_staff(collega, interaction.guild.id, ticket.panel_id):
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_non_fa_parte_dello_staff", mention=collega.mention),
                ephemeral=True,
                allowed_mentions=discord.AllowedMentions.none(),
            )
            return
        opzioni = await _opzioni_pannello(ticket.panel_id)
        if (
            opzioni.claim_esclusivo != "no" and ticket.claimed_by not in (None, interaction.user.id)
            and not _puo_scavalcare(interaction.user)
        ):
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_il_ticket_di_lo_passa", claimed_by=ticket.claimed_by),
                ephemeral=True,
                allowed_mentions=discord.AllowedMentions.none(),
            )
            return
        await interaction.response.defer()
        await ticket_repo.claim_ticket(interaction.channel.id, collega.id)
        testo = await self._dopo_presa(
            interaction.guild, interaction.channel, ticket, collega, precedente=ticket.claimed_by
        )
        await registra_azione(
            interaction.guild, "passato", ticket, staff_id=interaction.user.id, dettaglio=f"{collega.display_name} ({collega.id})"
        )
        await interaction.followup.send(f"{await testo_per(interaction, 'tickets_passato_a', pubblica=True, mention=collega.mention)}\n{testo}"[:2000])

    @comando_di_gruppo("ticket", nome="note", descrizione="Thread privato dello staff per parlare del ticket.")
    async def note(self, interaction: discord.Interaction) -> None:
        """TKT-034: un thread privato attaccato al ticket; l'utente non lo vede."""
        ticket = await self._get_ticket_for_staff_or_reply(interaction)
        if ticket is None:
            return
        await interaction.response.defer(ephemeral=True)
        thread = await self._thread_delle_note(interaction.guild, ticket.note_thread_id)
        if thread is None:
            try:
                thread = await interaction.channel.create_thread(
                    name=f"note-{ticket.ticket_number or 0:04d}",
                    type=discord.ChannelType.private_thread,
                    invitable=False,
                    reason=await motivo_registro(interaction.guild, "reg_tickets_note_dello_staff_ticket", valore=ticket.ticket_number or 0),
                )
            except discord.HTTPException:
                await interaction.followup.send(
                    await testo_per(interaction, "tickets_non_riesco_creare_il_thread"), ephemeral=True
                )
                return
            await ticket_repo.imposta_note_thread(interaction.channel.id, thread.id)
        try:
            await thread.add_user(interaction.user)
        except discord.HTTPException:
            logger.warning("Staff %s non aggiunto al thread delle note %s.", interaction.user.id, thread.id)
        await interaction.followup.send(await testo_per(interaction, "tickets_note_dello_staff", mention=thread.mention), ephemeral=True)

    async def _thread_delle_note(self, guild: discord.Guild, thread_id: int | None):
        """
        TKT-034: il thread delle note già creato. Uno archiviato non sta nella cache
        (`get_thread`): si chiede a Discord e lo si riapre, invece di crearne un altro.
        """
        if not thread_id:
            return None
        thread = guild.get_thread(thread_id)
        if thread is None:
            try:
                thread = await guild.fetch_channel(thread_id)
            except discord.HTTPException:
                return None  # cancellato (o non più leggibile): se ne crea uno nuovo
        if not isinstance(thread, discord.Thread):
            return None
        if thread.archived:
            try:
                await thread.edit(archived=False)
            except discord.HTTPException:
                logger.warning("Thread delle note %s non riaperto.", thread_id)
        return thread

    @comando_di_gruppo("ticket", nome="rename", descrizione="Rinomina questo ticket.")
    @app_commands.describe(name="Il nuovo nome del canale")
    async def rename(
        self,
        interaction: discord.Interaction,
        name: app_commands.Range[str, 1, MAX_CHANNEL_NAME_LENGTH],
    ) -> None:
        ticket = await self._get_ticket_or_reply(interaction)
        if ticket is None:
            return

        # Discord permette 2 rinomine ogni 10 minuti per canale (LIM-3):
        # alla terza si risponde subito, senza restare in attesa.
        attesa = rename_tracker.seconds_until_allowed(interaction.channel.id)
        if attesa > 0:
            await interaction.response.send_message(
                rename_limit_message(attesa), ephemeral=True
            )
            return

        await interaction.response.defer()
        try:
            await rename_channel(
                interaction.channel, name, reason=await motivo_registro(interaction.guild, "reg_tickets_ticket_rinominato_da", user=interaction.user)
            )
        except RenameRateLimited as limite:
            await interaction.followup.send(
                rename_limit_message(limite.retry_after), ephemeral=True
            )
            return
        except discord.HTTPException:
            await interaction.followup.send(
                await testo_per(interaction, "tickets_non_sono_riuscito_rinominare_il"),
                ephemeral=True,
            )
            return

        await registra_azione(interaction.guild, "rinominato", ticket, staff_id=interaction.user.id, dettaglio=name)
        await interaction.followup.send(
            await testo_per(interaction, "tickets_ticket_rinominato_in", pubblica=True, name=name),
            allowed_mentions=discord.AllowedMentions.none(),
        )

    @comando_di_gruppo("ticket", nome="priority", descrizione="Imposta la priorità di questo ticket.")
    @app_commands.describe(level="Livello di priorità")
    @app_commands.choices(
        level=[app_commands.Choice(name=p, value=p) for p in VALID_PRIORITIES]
    )
    async def priority(
        self, interaction: discord.Interaction, level: app_commands.Choice[str]
    ) -> None:
        ticket = await self._get_ticket_for_staff_or_reply(interaction)
        if ticket is None:
            return

        await ticket_repo.set_priority(interaction.channel.id, level.value)
        await registra_azione(interaction.guild, "priorita", ticket, staff_id=interaction.user.id, dettaglio=level.value)
        emoji = PRIORITY_EMOJI.get(level.value, "")
        await interaction.response.send_message(
            await testo_guild(interaction.guild, "tickets_priorita_impostata_su", emoji=emoji, livello=level.value)
        )

    @comando_di_gruppo("ticket", nome="tieni-aperto", descrizione="Escludi questo ticket dalla chiusura automatica (o rimettilo).")
    @app_commands.describe(attivo="Sì: il ticket non si chiude da solo; no: torna come gli altri")
    async def tieni_aperto(self, interaction: discord.Interaction, attivo: bool = True) -> None:
        """TKT-062: esclude il ticket dalla chiusura automatica. Vale per la chiusura del pannello e per le regole che chiudono o eliminano."""
        ticket = await self._get_ticket_for_staff_or_reply(interaction)
        if ticket is None:
            return
        if ticket.status != "open" or not await ticket_repo.set_tieni_aperto(interaction.channel.id, attivo):
            await interaction.response.send_message(await testo_per(interaction, "tickets_tieni_aperto_solo_aperti"), ephemeral=True)
            return
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_tieni_aperto_si" if attivo else "tickets_tieni_aperto_no", pubblica=True),
            allowed_mentions=discord.AllowedMentions.none(),
        )
