"""
cogs/tickets/_chiusura.py
=========================
Chiusura di un ticket: a mano, a richiesta, automatica, di massa; riapertura ed eliminazione del canale.
Funzioni coperte: SPEC §13
"""

# NF-13 (#84): pannelli multipli con modulo di domande, chiusura automatica
# per inattività (scheduler, azione `ticket_autoclose`) e voto a stelle in DM.
# Le regole pure stanno in core/ticket/ticket_form_logic.py, i dati in
# core/repositories/ticket_form_repo.py. I bottoni dei pannelli e del voto sono
# DynamicItem: rispondono anche dopo un riavvio (bot.add_dynamic_items in setup).

from __future__ import annotations

import io
import time
from datetime import datetime, timezone

import discord
from discord import app_commands

from core import motivi_salvati
from core.channel_rename import (
    RenameRateLimited,
    rename_channel,
)
from core.command_groups import comando_di_gruppo
from core.i18n import lingua_interazione, lingua_risposta, t, testo_guild, testo_per
from core.repositories.ticket_form_repo import ticket_form_repo
from core import ticket_form_logic as form
from core import ticket_opzioni_logic as opz_logic
from core.ticket_opzioni_logic import Opzioni
from core.repositories.ticket_repo import ticket_repo
from core.moderazione_traduci import traducibile
from core.scheduler import in_seconds, scheduler
from core.ui_base import BaseView
from core.motivi_salvati import motivo_registro
from cogs.tickets._bottoni_chiusura import BottoneRichiestaChiusura, ConfermaChiusura, vista_inizio, vista_ticket_chiuso, vista_voto
from cogs.tickets._comune import (
    MAX_MOTIVO_CHIUSURA,
    TICKET_AUTOCLOSE_ACTION_TYPE,
    TICKET_DELETE_ACTION_TYPE,
    TICKET_RICHIESTA_CHIUSURA_ACTION_TYPE,
    _is_ticket_admin,
    _is_ticket_staff,
    _limite_per_utente,
    _membro_staff,
    _opzioni_pannello,
    _ruoli_staff,
    logger,
    registra_azione,
)
RITARDO_ELIMINAZIONE_SECONDI = 10
# TKT-058: quanti ticket chiude in una volta /admin-ticket chiudi-tutti (ognuno ha il suo transcript).
MAX_CHIUSURA_DI_MASSA = 25
# Il token di un'interazione dura 15 minuti: oltre i 14 gli avvisi vanno nel canale (#175).
SCADENZA_TOKEN_SECONDI = 14 * 60


async def avviso_di_chiusura(guild, panel_id, chiave: str, *, canale_resta: bool | None = None, **valori) -> str:
    """
    L'avviso che il bot scrive nel ticket quando lo chiude da solo, nella lingua del server: il testo di `chiave`
    e, in fondo, cosa succede al canale (resta chiuso con la chiusura in due passi, altrimenti si elimina).
    `canale_resta=None`: lo decide il pannello.
    """
    lingua = await lingua_risposta(getattr(guild, "id", guild), pubblica=True)
    if canale_resta is None:
        canale_resta = (await _opzioni_pannello(panel_id)).chiusura_due_passi
    coda = t("tickets_canale_resta" if canale_resta else "tickets_canale_eliminato_presto", lingua)
    return f"{t(chiave, lingua, **valori)} {coda}"


class ChiusuraTicket:
    """Chiusura, riapertura ed eliminazione di un ticket."""

    @comando_di_gruppo("ticket", nome="chiedi-chiusura", descrizione="Chiedi all'utente se il ticket si può chiudere.")
    @app_commands.describe(ore="Senza risposta il ticket si chiude dopo queste ore")
    async def chiedi_chiusura(
        self,
        interaction: discord.Interaction,
        ore: app_commands.Range[int, 1, opz_logic.MAX_ORE_RICHIESTA_CHIUSURA] = 24,
    ) -> None:
        """TKT-055: Accetta chiude, Rifiuta annulla; senza risposta lo scheduler chiude."""
        ticket = await self._get_ticket_for_staff_or_reply(interaction)
        if ticket is None:
            return
        await interaction.response.defer()
        richiesta = await ticket_repo.richiedi_chiusura(interaction.channel.id)
        if richiesta is None:
            await interaction.followup.send(await testo_per(interaction, "tickets_questo_ticket_non_piu_aperto"), ephemeral=True)
            return
        await scheduler.schedule(
            interaction.guild.id, ticket.user_id, TICKET_RICHIESTA_CHIUSURA_ACTION_TYPE, in_seconds(ore * 3600),
            {"channel_id": interaction.channel.id, "richiesta": richiesta.isoformat()},
        )
        vista = BaseView(timeout=None)
        lingua = await lingua_interazione(interaction, pubblica=True)
        vista.add_item(BottoneRichiestaChiusura(ticket.id, "a", lingua))
        vista.add_item(BottoneRichiestaChiusura(ticket.id, "r", lingua))
        await interaction.followup.send(
            await testo_per(interaction, "tickets_chiede_se_il_tuo_problema", pubblica=True, user_id=ticket.user_id, mention=interaction.user.mention, ore=ore),
            view=vista_inizio(interaction.channel, vista, await lingua_interazione(interaction, pubblica=True)),
            allowed_mentions=discord.AllowedMentions(everyone=False, roles=False, users=[discord.Object(id=ticket.user_id)]),
        )

    async def handle_richiesta_chiusura(self, guild_id: int, user_id: int, payload: dict) -> None:
        """Handler dello scheduler: chiude se la stessa richiesta è ancora senza risposta."""
        channel_id = payload["channel_id"]
        ticket = await ticket_repo.get_ticket_by_channel(channel_id)
        if ticket is None or ticket.status != "open" or ticket.chiusura_richiesta_at is None:
            return
        if ticket.chiusura_richiesta_at.isoformat() != payload.get("richiesta"):
            return  # c'è stata una richiesta più nuova: decide il suo timer
        channel = self.bot.get_channel(channel_id)
        if channel is None:
            try:
                channel = await self.bot.fetch_channel(channel_id)
            except discord.NotFound:
                await ticket_repo.close_ticket_of_deleted_channel(channel_id)
                return
        await self._chiudi_da_sistema(
            channel.guild, channel, ticket,
            motivo=await testo_guild(channel.guild, "tickets_motivo_nessuna_risposta"),
            avviso=await avviso_di_chiusura(channel.guild, ticket.panel_id, "tickets_chiusura_senza_risposta"),
            chiedi_voto=True,
            ragione=await testo_guild(channel.guild, "tickets_motivo_nessuna_risposta"),
        )

    async def _fine_ticket(self, guild: discord.Guild, ticket, opzioni: Opzioni) -> None:
        """TKT-043: toglie i ruoli dati all'apertura; TKT-039: DM di chiusura scelto dal server."""
        membro = guild.get_member(ticket.user_id)
        if membro is None:
            return
        ruoli = [r for r in (guild.get_role(i) for i in ticket.ruoli_dati) if r is not None and r in membro.roles]
        if ruoli:
            try:
                await membro.remove_roles(*ruoli, reason=await motivo_registro(guild, "reg_tickets_ticket_chiuso"))
            except discord.HTTPException:
                logger.warning("Ruoli del ticket non tolti a %s nel server %s.", membro.id, guild.id)
        if opzioni.dm_chiusura:
            testo = opz_logic.riempi(
                opzioni.dm_chiusura, utente=membro.mention, server=guild.name, numero=ticket.ticket_number or 0
            )
            try:
                await membro.send(testo[:2000])
            except discord.HTTPException:
                logger.info("DM di chiusura non consegnato a %s (DM chiusi?).", membro.id)

    async def _elimina_canale(self, channel_id: int, motivo: str | None) -> None:
        """
        Elimina il canale del ticket. 404 = già eliminato, 403 = solo
        registrato (riprovare non serve). Gli altri errori di Discord
        (5xx) escono: chi chiama riprova più tardi.
        """
        try:
            channel = self.bot.get_channel(channel_id) or await self.bot.fetch_channel(channel_id)
            await channel.delete(reason=motivo)
            await registra_azione(
                getattr(channel, "guild", None), "eliminato", await ticket_repo.get_ticket_by_channel(channel_id), dettaglio=motivo
            )
        except discord.NotFound:
            return
        except discord.Forbidden:
            logger.warning("Permessi mancanti per eliminare il canale ticket %s", channel_id)

    async def _pianifica_eliminazione(
        self, interaction: discord.Interaction, motivo: str, ritardo: int
    ) -> None:
        """BUG-30: nello scheduler persistente, non in un task in memoria."""
        await self._pianifica_eliminazione_canale(
            interaction.guild.id, interaction.user.id, interaction.channel.id, motivo, ritardo
        )

    async def _pianifica_eliminazione_canale(
        self, guild_id: int, user_id: int, channel_id: int, motivo: str, ritardo: int
    ) -> None:
        await scheduler.schedule(
            guild_id,
            user_id,
            TICKET_DELETE_ACTION_TYPE,
            in_seconds(ritardo),
            {"channel_id": channel_id, "reason": motivo},
        )

    # ================================================================
    # NF-13 — voto alla chiusura e chiusura automatica
    # ================================================================
    async def _richiedi_voto(self, guild: discord.Guild, ticket) -> None:
        """Se il pannello del ticket ha il voto acceso, manda le 5 stelle in DM a chi lo ha aperto."""
        if ticket.panel_id is None:
            return
        lingua = await lingua_risposta(guild.id, ticket.user_id)
        try:
            panel = await ticket_form_repo.pannello_per_id(ticket.panel_id)
            if panel is None or not panel.rating_enabled:
                return
            utente = guild.get_member(ticket.user_id) or await self.bot.fetch_user(ticket.user_id)
            await utente.send(
                t("tickets_com_e_andato_il_tuo", lingua, numero=ticket.ticket_number, server=guild.name),
                view=vista_voto(ticket.id),
            )
        except discord.HTTPException:
            logger.info("Richiesta di voto non consegnata all'utente %s (DM chiusi?)", ticket.user_id)
        except Exception:  # noqa: BLE001 - il voto non deve mai bloccare una chiusura
            logger.exception("Richiesta di voto del ticket %s non riuscita", ticket.id)

    async def handle_ticket_autoclose(self, guild_id: int, user_id: int, payload: dict) -> None:
        """
        Handler dello scheduler: chiude il ticket se è fermo da almeno N minuti, altrimenti
        riprogramma il controllo per il momento in cui scadrebbe. Se solleva, lo scheduler riprova.
        """
        channel_id = payload["channel_id"]
        ticket = await ticket_repo.get_ticket_by_channel(channel_id)
        if ticket is None or ticket.status != "open" or ticket.panel_id is None:
            return
        panel = await ticket_form_repo.pannello_per_id(ticket.panel_id)
        if panel is None or not panel.autoclose_minutes:
            return
        ultima = ticket.last_activity_at or ticket.created_at
        if ticket.tieni_aperto:
            # TKT-062: escluso dalla chiusura. Si ricontrolla tra un intervallo: se lo staff lo rimette come gli altri, riparte.
            await scheduler.schedule(guild_id, user_id, TICKET_AUTOCLOSE_ACTION_TYPE, in_seconds(panel.autoclose_minutes * 60), payload)
            return
        prossimo = form.prossimo_controllo(ultima, datetime.now(timezone.utc), panel.autoclose_minutes)
        if prossimo is not None:
            await scheduler.schedule(guild_id, user_id, TICKET_AUTOCLOSE_ACTION_TYPE, prossimo, payload)
            return
        channel = self.bot.get_channel(channel_id)
        if channel is None:
            try:
                channel = await self.bot.fetch_channel(channel_id)
            except discord.NotFound:
                await ticket_repo.close_ticket_of_deleted_channel(channel_id)
                return
        await self._chiudi_da_sistema(
            channel.guild,
            channel,
            ticket,
            motivo=await testo_guild(channel.guild, "tickets_motivo_inattivita"),
            avviso=await avviso_di_chiusura(
                channel.guild, ticket.panel_id, "tickets_chiusura_automatica", minuti=panel.autoclose_minutes
            ),
            chiedi_voto=True,
            ragione=await testo_guild(channel.guild, "tickets_ragione_inattivita"),
        )

    async def _chiudi_e_pianifica(
        self, guild_id: int, channel_id: int, chiuso_da: int, ragione: str | None, user_id: int, motivo_log: str,
        *, scrivi_log: bool = True,
    ) -> bool:
        """
        Chiude il ticket e pianifica l'eliminazione del canale come un passo solo: se la
        pianificazione fallisce, il ticket torna aperto e chi riprova (scheduler, utente) trova
        tutto com'era. False se era già chiuso (due chiusure insieme: ne vince una).
        """
        prima = await ticket_repo.get_ticket_by_channel(channel_id)
        opzioni = await _opzioni_pannello(prima.panel_id) if prima is not None else Opzioni()
        if not await ticket_repo.close_ticket(channel_id, chiuso_da, reason=ragione):
            return False
        try:
            # TKT-051/063: con la chiusura in due passi il canale resta; si elimina dopo N ore, se scelto.
            ritardo = RITARDO_ELIMINAZIONE_SECONDI
            if opzioni.chiusura_due_passi:
                ritardo = opzioni.elimina_dopo_ore * 3600 if opzioni.elimina_dopo_ore else None
            if ritardo is not None:
                await self._pianifica_eliminazione_canale(guild_id, user_id, channel_id, motivo_log, ritardo)
        except Exception:
            await ticket_repo.riapri_dopo_errore(channel_id)
            raise
        if prima is not None and scrivi_log:  # con scrivi_log=False lo scrive chi chiama, dopo aver risposto
            try:  # il log non deve mai impedire una chiusura già fatta
                sistema = chiuso_da == getattr(getattr(self.bot, "user", None), "id", None)
                await registra_azione(
                    self.bot.get_guild(guild_id), "chiuso", prima, staff_id=None if sistema else chiuso_da, dettaglio=ragione
                )
            except Exception:  # noqa: BLE001
                logger.warning("Log di chiusura del ticket %s non scritto.", channel_id, exc_info=True)
        return True

    async def _chiudi_da_sistema(
        self,
        guild: discord.Guild,
        channel,
        ticket,
        *,
        motivo: str,
        avviso: str,
        chiedi_voto: bool,
        chiuso_da: int | None = None,
        ragione: str | None = None,
    ) -> bool:
        """
        Chiusura fatta dal bot (inattività, utente uscito) o per conto dello staff (chiusura di
        massa): stesso ordine di /ticket close. `ragione` è il motivo salvato col ticket.
        `avviso` è già scritto nella lingua del server, con la frase finale su cosa succede al canale
        (la compone `avviso_di_chiusura`).
        """
        if not await self._chiudi_e_pianifica(
            guild.id, channel.id, chiuso_da or guild.me.id, ragione, ticket.user_id, motivo
        ):
            return False
        ticket = await ticket_repo.get_ticket_by_channel(channel.id) or ticket
        try:
            await channel.send(avviso, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException:
            logger.warning("Avviso di chiusura non inviato nel ticket %s.", channel.id)
        await self._transcript_senza_bloccare(guild, channel, ticket)
        await self._stato_chiuso(guild, channel, ticket)
        if chiedi_voto:
            await self._richiedi_voto(guild, ticket)
        return True

    @comando_di_gruppo(
        "admin-ticket",
        nome="chiudi-tutti",
        descrizione="Chiudi i ticket aperti (fino a 25 alla volta).",
    )
    @app_commands.describe(motivo="Il motivo, salvato in ogni ticket")
    async def chiudi_tutti(
        self,
        interaction: discord.Interaction,
        motivo: app_commands.Range[str, 1, MAX_MOTIVO_CHIUSURA] | None = None,
    ) -> None:
        if interaction.guild is None:
            return
        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild
        inizio = time.monotonic()
        chiusi = 0
        falliti = 0

        async def avvisa(testo: str) -> None:
            # Col token finché vale; dopo, un messaggio normale nel canale (solo chi ha lanciato è citato).
            if time.monotonic() - inizio <= SCADENZA_TOKEN_SECONDI:
                await interaction.followup.send(testo, ephemeral=True)
            elif interaction.channel is not None:
                try:
                    await interaction.channel.send(
                        f"{interaction.user.mention} {testo}"[:2000],
                        allowed_mentions=discord.AllowedMentions(
                            everyone=False, roles=False, users=[interaction.user]
                        ),
                    )
                except discord.HTTPException:
                    logger.warning("Chiusura di massa: avviso non recapitato nel canale.")

        for ticket in await ticket_repo.list_open_tickets(guild.id, MAX_CHIUSURA_DI_MASSA):
            channel = guild.get_channel_or_thread(ticket.channel_id)
            if channel is None:
                await ticket_repo.close_ticket_of_deleted_channel(ticket.channel_id)
                continue
            try:
                fatto = await self._chiudi_da_sistema(
                    guild,
                    channel,
                    ticket,
                    motivo=await motivo_registro(interaction.guild, "reg_tickets_chiusura_di_massa_di", user=interaction.user),
                    avviso=await avviso_di_chiusura(
                        guild, ticket.panel_id,
                        "tickets_chiusura_di_massa_motivo" if motivo else "tickets_chiusura_di_massa",
                        mention=interaction.user.mention, motivo=motivo,
                    ),
                    chiedi_voto=True,
                    chiuso_da=interaction.user.id,
                    ragione=motivo or await motivi_salvati.testo_salvato(guild.id, "dati_chiusura_di_massa"),
                )
            except Exception:
                # Un ticket che non si chiude (scheduler giù, transcript) non ferma gli altri.
                logger.exception("Chiusura di massa: il ticket %s non si è chiuso.", ticket.channel_id)
                falliti += 1
                continue
            if fatto:
                chiusi += 1
                if chiusi % 5 == 0:
                    # Ogni transcript richiede tempo: un messaggio ogni 5 tiene informato chi ha lanciato il comando.
                    await avvisa(await testo_per(interaction, "tickets_chiusi_finora_ticket", pubblica=True, chiusi=chiusi))
        restanti = await ticket_repo.count_open_tickets(guild.id)
        # Dopo 14 minuti l'esito va nel canale: testi nella lingua del server.
        testo = await testo_per(interaction, "tickets_chiusi_n", pubblica=True, chiusi=chiusi)
        if falliti:
            testo += await testo_per(interaction, "tickets_chiusi_falliti", pubblica=True, falliti=falliti)
        if restanti:
            testo += await testo_per(interaction, "tickets_chiusi_restanti", pubblica=True, restanti=restanti)
        await avvisa(testo)

    # ================================================================
    # TKT-051/063/027/026 — chiusura in due passi
    # ================================================================
    @staticmethod
    async def _rinomina_con_prefisso(channel, prefisso: str | None, noti: tuple, motivo: str) -> None:
        """Prefisso davanti al nome (TKT-026). Il limite delle rinomine (2 ogni 10 minuti) non blocca nulla."""
        nuovo = opz_logic.nome_con_prefisso(channel.name, prefisso, noti)
        if nuovo == channel.name:
            return
        try:
            await rename_channel(channel, nuovo, reason=motivo)
        except RenameRateLimited:
            logger.info("Nome del ticket %s non cambiato: limite delle rinomine.", channel.id)
        except discord.HTTPException:
            logger.warning("Nome del ticket %s non cambiato.", channel.id)

    async def _stato_chiuso(self, guild: discord.Guild, channel, ticket) -> bool:
        """
        TKT-051: con la chiusura in due passi il canale resta. L'utente non lo vede più, il canale
        va nella categoria dei chiusi (TKT-027), cambia nome (TKT-026) e porta Riapri, Transcript
        ed Elimina. False se il pannello non usa i due passi. Un errore qui non rompe la chiusura.
        """
        opzioni = await _opzioni_pannello(ticket.panel_id)
        if not opzioni.chiusura_due_passi:
            return False
        aggiunti = await self._nascondi_ai_non_staff(guild, channel, ticket, opzioni)
        if opzioni.categoria_chiusi and not isinstance(channel, discord.Thread):
            categoria = guild.get_channel(opzioni.categoria_chiusi)
            if isinstance(categoria, discord.CategoryChannel) and len(categoria.channels) < opz_logic.MAX_CANALI_PER_CATEGORIA:
                try:
                    await channel.edit(category=categoria, sync_permissions=False, reason=await motivo_registro(guild, "reg_tickets_ticket_chiuso"))
                except discord.HTTPException:
                    logger.warning("Ticket %s non spostato nella categoria dei chiusi.", channel.id)
        if opzioni.prefisso_chiuso:
            await self._rinomina_con_prefisso(
                channel, opzioni.prefisso_chiuso, (opzioni.prefisso_preso, opzioni.prefisso_chiuso), "Ticket chiuso"
            )
        lingua = await lingua_risposta(guild.id, pubblica=True)
        scadenza = (
            t("tickets_canale_sparira_da_solo", lingua, ore=opzioni.elimina_dopo_ore) if opzioni.elimina_dopo_ore else ""
        )
        if aggiunti:
            scadenza += t("tickets_aggiunti_non_lo_vedono_piu", lingua)
        try:
            await channel.send(
                t("tickets_ticket_chiuso_il_canale_resta", lingua, scadenza=scadenza),
                view=vista_ticket_chiuso(ticket.id, lingua),
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except discord.HTTPException:
            logger.warning("Bottoni del ticket chiuso non inviati nel canale %s.", channel.id)
        return True

    async def _nascondi_ai_non_staff(self, guild: discord.Guild, channel, ticket, opzioni: Opzioni) -> int:
        """
        TKT-051: il ticket chiuso lo vede solo lo staff. Perdono la vista chi lo ha aperto e chi
        era stato aggiunto (utenti e ruoli fuori dallo staff). Restituisce quanti aggiunti.
        """
        if isinstance(channel, discord.Thread):
            # Thread privato: chi l'ha aperto esce dal thread (lo staff resta); il thread resta aperto per i bottoni.
            try:
                await channel.remove_user(discord.Object(id=ticket.user_id))
            except discord.HTTPException:
                logger.warning("Utente %s non tolto dal thread chiuso %s.", ticket.user_id, channel.id)
            return 0
        restano = set(await _ruoli_staff(guild.id, ticket.panel_id)) | set(opzioni.ruoli_osservatori)
        restano |= {guild.id, guild.me.id} | {r.id for r in getattr(guild.me, "roles", [])}
        aggiunti = []
        for bersaglio, ow in dict(channel.overwrites).items():
            if bersaglio.id in restano or bersaglio.id == ticket.user_id or ow.view_channel is not True:
                continue
            if isinstance(bersaglio, discord.Member) and await _membro_staff(bersaglio, guild.id, ticket.panel_id):
                continue
            aggiunti.append(bersaglio)
        utente = guild.get_member(ticket.user_id) or discord.Object(id=ticket.user_id, type=discord.Member)
        for bersaglio in (*aggiunti, utente):
            try:
                ow = channel.overwrites_for(bersaglio)
                ow.update(view_channel=False, send_messages=False)
                await channel.set_permissions(bersaglio, overwrite=ow, reason=await motivo_registro(guild, "reg_tickets_ticket_chiuso"))
            except discord.HTTPException:
                logger.warning("Accesso di %s al ticket chiuso %s non tolto.", bersaglio.id, channel.id)
        return len(aggiunti)

    async def _riapri(self, guild: discord.Guild, channel, ticket, da, lingua: str | None = None) -> tuple[bool, str]:
        """TKT-051: riapre un ticket chiuso. Restituisce (riaperto, messaggio per chi lo ha chiesto)."""
        lingua = lingua or await lingua_risposta(guild.id, pubblica=True)
        if ticket.status != "closed":
            return False, t("tickets_riapri_gia_aperto", lingua)
        limite = await _limite_per_utente(guild.id)
        if await ticket_repo.count_open_tickets_for_user(guild.id, ticket.user_id) >= limite:
            return False, t("tickets_riapri_massimo", lingua)
        if not await ticket_repo.riapri(channel.id):
            return False, t("tickets_riapri_gia_riaperto", lingua)
        # Un'eliminazione già pianificata resterebbe e, a una nuova chiusura, cancellerebbe prima del tempo.
        await scheduler.cancel_for_channel(guild.id, TICKET_DELETE_ACTION_TYPE, channel.id)
        opzioni = await _opzioni_pannello(ticket.panel_id)
        utente = guild.get_member(ticket.user_id) or discord.Object(id=ticket.user_id, type=discord.Member)
        try:
            if isinstance(channel, discord.Thread):
                await channel.add_user(utente)
            else:
                ow = channel.overwrites_for(utente)
                ow.update(**opz_logic.permessi_utente(opzioni.permessi_negati))
                await channel.set_permissions(utente, overwrite=ow, reason=await motivo_registro(guild, "reg_tickets_ticket_riaperto_da", da=da))
        except discord.HTTPException:
            logger.warning("Accesso dell'utente %s al ticket %s non ridato.", ticket.user_id, channel.id)
        if opzioni.categoria_chiusi and not isinstance(channel, discord.Thread) and channel.category_id == opzioni.categoria_chiusi:
            pannello = await ticket_form_repo.pannello_per_id(ticket.panel_id) if ticket.panel_id else None
            categoria = guild.get_channel(pannello.category_id) if pannello is not None else None
            if isinstance(categoria, discord.CategoryChannel) and len(categoria.channels) < opz_logic.MAX_CANALI_PER_CATEGORIA:
                try:
                    await channel.edit(category=categoria, sync_permissions=False, reason=await motivo_registro(guild, "reg_tickets_ticket_riaperto"))
                except discord.HTTPException:
                    logger.warning("Ticket %s non riportato nella sua categoria.", channel.id)
        if opzioni.prefisso_chiuso or opzioni.prefisso_preso:
            await self._rinomina_con_prefisso(
                channel,
                opzioni.prefisso_preso if ticket.claimed_by else None,
                (opzioni.prefisso_preso, opzioni.prefisso_chiuso),
                "Ticket riaperto",
            )
        lingua_server = await lingua_risposta(guild.id, pubblica=True)
        try:
            await channel.send(t("tickets_ticket_riaperto_da_puoi_scrivere", lingua_server, mention=da.mention, utente_id=ticket.user_id))
        except discord.HTTPException:
            logger.warning("Avviso di riapertura non inviato nel ticket %s.", channel.id)
        await registra_azione(guild, "riaperto", ticket, staff_id=getattr(da, "id", None))
        return True, t("tickets_riapri_fatto", lingua)

    async def azione_ticket_chiuso(self, interaction: discord.Interaction, ticket, azione: str) -> None:
        """I tre bottoni del ticket chiuso (solo staff, già controllato da chi chiama)."""
        if azione == "t":
            await interaction.response.defer(ephemeral=True)
            try:
                file_pronti = await self._file_transcript(interaction.guild, interaction.channel, ticket)
            except discord.HTTPException:
                await interaction.followup.send(await testo_per(interaction, "tickets_non_riesco_leggere_messaggi_del_2"), ephemeral=True)
                return
            for nome_file, contenuto in file_pronti:
                await interaction.followup.send(
                    file=discord.File(io.BytesIO(contenuto), filename=nome_file), ephemeral=True
                )
        elif azione == "r":
            await interaction.response.defer(ephemeral=True)
            riaperto, esito = await self._riapri(interaction.guild, interaction.channel, ticket, interaction.user, await lingua_interazione(interaction))
            await interaction.followup.send(esito, ephemeral=True)
            if riaperto and interaction.message is not None:
                try:
                    await interaction.message.edit(view=None)
                except discord.HTTPException:
                    pass
        else:
            await interaction.response.send_message(await testo_per(interaction, "tickets_elimino_il_canale"), ephemeral=True)
            try:
                await self._elimina_canale(interaction.channel.id, await motivo_registro(interaction.guild, "reg_tickets_ticket_eliminato_da", user=interaction.user))
            except discord.HTTPException:
                logger.warning("Eliminazione del ticket chiuso %s non riuscita.", interaction.channel.id)
                await self._pianifica_eliminazione(
                    interaction, await motivo_registro(interaction.guild, "reg_tickets_ticket_eliminato_da", user=interaction.user), RITARDO_ELIMINAZIONE_SECONDI
                )

    @comando_di_gruppo("ticket", nome="riapri", descrizione="Riapri questo ticket chiuso (se il pannello tiene il canale).")
    async def riapri(self, interaction: discord.Interaction) -> None:
        ticket = await ticket_repo.get_ticket_by_channel(interaction.channel.id)
        if ticket is None or ticket.status != "closed":
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_questo_comando_funziona_solo_in"), ephemeral=True
            )
            return
        if not await _is_ticket_staff(interaction, ticket):
            await interaction.response.send_message(await testo_per(interaction, "tickets_solo_lo_staff_dei_ticket_2"), ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        await interaction.followup.send(
            (await self._riapri(interaction.guild, interaction.channel, ticket, interaction.user, await lingua_interazione(interaction)))[1], ephemeral=True
        )

    async def handle_ticket_delete_channel(self, guild_id: int, user_id: int, payload: dict) -> None:
        """Handler dello scheduler. Se solleva, lo scheduler riprova più tardi."""
        channel_id = payload["channel_id"]
        ticket = await ticket_repo.get_ticket_by_channel(channel_id)
        if ticket is not None and ticket.status == "open":
            return  # riaperto dopo la chiusura (TKT-051): il canale resta
        if channel_id in self._transcript_in_corso:
            # Il transcript sta ancora leggendo i messaggi: si ripassa dopo.
            await scheduler.schedule(
                guild_id,
                user_id,
                TICKET_DELETE_ACTION_TYPE,
                in_seconds(RITARDO_ELIMINAZIONE_SECONDI),
                payload,
            )
            return
        await self._elimina_canale(channel_id, payload.get("reason"))

    @comando_di_gruppo("ticket", nome="close", descrizione="Chiudi questo ticket.")
    @app_commands.describe(motivo="Perché lo chiudi (si salva col ticket)")
    async def close(
        self,
        interaction: discord.Interaction,
        motivo: app_commands.Range[str, 1, MAX_MOTIVO_CHIUSURA] | None = None,
    ) -> None:
        # Una sola lettura: con due letture il ticket poteva chiudersi in mezzo e il secondo
        # /ticket close rispondeva «non è un ticket» invece di «già chiuso».
        ticket = await ticket_repo.get_ticket_by_channel(interaction.channel.id)
        if ticket is not None and ticket.status != "open":
            # Due /ticket close quasi insieme: il secondo trova il ticket già chiuso.
            await interaction.response.send_message(await testo_per(interaction, "tickets_questo_ticket_gia_stato_chiuso"), ephemeral=True)
            return
        if ticket is None:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_questo_comando_funziona_solo_dentro"), ephemeral=True
            )
            return
        opzioni = await _opzioni_pannello(ticket.panel_id)
        osservatore = bool(set(opzioni.ruoli_osservatori) & {r.id for r in getattr(interaction.user, "roles", [])})
        if (
            osservatore and interaction.user.id != ticket.user_id
            and not await _is_ticket_staff(interaction, ticket)
        ):
            # TKT-042: gli osservatori vedono e non scrivono; non chiudono il ticket degli altri.
            await interaction.response.send_message(await testo_per(interaction, "tickets_chi_osserva_il_ticket_non"), ephemeral=True)
            return
        if not opzioni.utente_chiude and interaction.user.id == ticket.user_id and not await _is_ticket_staff(interaction, ticket):
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_in_questo_pannello_ticket_li"), ephemeral=True
            )
            return
        if opzioni.conferma_chiusura:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_vuoi_davvero_chiudere_questo_ticket"), view=ConfermaChiusura(self, interaction.user.id, motivo, await lingua_interazione(interaction)),
                ephemeral=True,
            )
            return
        await self.esegui_close(interaction, ticket, motivo)

    async def esegui_close(self, interaction: discord.Interaction, ticket, motivo: str | None) -> None:
        """La chiusura vera di /ticket close (dopo l'eventuale conferma, TKT-054, o la richiesta accettata, TKT-055)."""
        if not await self._chiudi_e_pianifica(
            interaction.guild.id, interaction.channel.id, interaction.user.id, motivo, ticket.user_id,
            await motivo_registro(interaction.guild, "reg_tickets_ticket_chiuso_da", user=interaction.user), scrivi_log=False,
        ):
            await interaction.response.send_message(await testo_per(interaction, "tickets_questo_ticket_gia_stato_chiuso"), ephemeral=True)
            return
        prima = ticket
        ticket = await ticket_repo.get_ticket_by_channel(interaction.channel.id) or ticket
        due_passi = (await _opzioni_pannello(ticket.panel_id)).chiusura_due_passi
        esito = {
            "content": await testo_guild(
                interaction.guild, "tickets_ticket_chiuso_esito",
                canale=await testo_guild(interaction.guild, "tickets_canale_resta" if due_passi else "tickets_canale_eliminato_entro_un_minuto"),
                motivo=await testo_guild(interaction.guild, "tickets_motivo_riga", motivo=motivo) if motivo else "",
            ),
            "allowed_mentions": discord.AllowedMentions.none(),
        }
        if motivo:  # D176: il motivo di chiusura lo ha scritto una persona
            esito = await traducibile(interaction.guild, **esito)
        await interaction.response.send_message(**esito)
        # Il log nel canale dei log può essere lento (limiti di Discord): dopo la risposta, mai prima.
        try:
            await registra_azione(interaction.guild, "chiuso", prima, staff_id=interaction.user.id, dettaglio=motivo)
        except Exception:  # noqa: BLE001
            logger.warning("Log di chiusura del ticket %s non scritto.", interaction.channel.id, exc_info=True)
        await self._transcript_senza_bloccare(interaction.guild, interaction.channel, ticket)
        await self._stato_chiuso(interaction.guild, interaction.channel, ticket)
        await self._richiedi_voto(interaction.guild, ticket)

    @comando_di_gruppo(
        "ticket", nome="forceclose", descrizione="Chiudi immediatamente questo ticket, senza attesa."
    )
    @app_commands.describe(motivo="Perché lo chiudi (si salva col ticket)")
    async def forceclose(
        self,
        interaction: discord.Interaction,
        motivo: app_commands.Range[str, 1, MAX_MOTIVO_CHIUSURA] | None = None,
    ) -> None:
        """
        SPEC.md §13.9: a differenza di /ticket close (aperto a
        chiunque abbia accesso al canale, incluso chi ha aperto il
        ticket), questo è riservato allo staff ed elimina il canale
        SUBITO, senza attesa — pensato per i ticket da chiudere
        immediatamente (es. abuso, spam). Funziona anche su un ticket
        già chiuso il cui canale è rimasto (BUG-30).
        """
        if not await _is_ticket_staff(interaction):
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_solo_lo_staff_permesso_manage_2"),
                ephemeral=True,
            )
            return

        ticket = await ticket_repo.get_ticket_by_channel(interaction.channel.id)
        if ticket is None:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_questo_comando_funziona_solo_dentro_2"), ephemeral=True
            )
            return
        if not await _is_ticket_admin(interaction, ticket):
            # TKT-045: con dei ruoli admin, gli addetti non forzano la chiusura.
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_solo_admin_dei_ticket"), ephemeral=True
            )
            return

        # Su un ticket già chiuso non cambia nulla nel database.
        appena_chiuso = await ticket_repo.close_ticket(
            interaction.channel.id, interaction.user.id, force=True, reason=motivo
        )
        ticket = await ticket_repo.get_ticket_by_channel(interaction.channel.id) or ticket
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_ticket_chiuso_forzatamente_da_elimino", pubblica=True, mention=interaction.user.mention),
            allowed_mentions=discord.AllowedMentions.none(),
        )
        if appena_chiuso:
            await registra_azione(interaction.guild, "chiuso", ticket, staff_id=interaction.user.id, dettaglio=motivo)
            # Su un ticket già chiuso (BUG-30) transcript e voto li ha già fatti chi lo ha chiuso.
            await self._transcript_senza_bloccare(interaction.guild, interaction.channel, ticket)
            await self._richiedi_voto(interaction.guild, ticket)

        motivo = await motivo_registro(interaction.guild, "reg_tickets_ticket_forzatamente_chiuso_da", user=interaction.user)
        try:
            await self._elimina_canale(interaction.channel.id, motivo)
        except discord.HTTPException:
            logger.warning(
                "Eliminazione del canale ticket %s non riuscita: riprovo dallo scheduler.",
                interaction.channel.id,
            )
            await self._pianifica_eliminazione(interaction, motivo, RITARDO_ELIMINAZIONE_SECONDI)
