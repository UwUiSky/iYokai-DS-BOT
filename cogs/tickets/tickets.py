"""
cogs/tickets/tickets.py
==========================
Il cog dei ticket. Qui restano avvio ed eventi (chi esce, canale cancellato a mano, primo messaggio dello staff); il resto
sta in: `_apertura.py` (pannelli e moduli), `_creazione.py` (canale o thread e benvenuto), `_gestione.py` (menu «Gestisci»),
`_lavoro.py` (`/ticket`), `_configurazione.py` (`/admin-ticket`), `_trascrizioni.py`, `_chiusura.py`,
`_bottoni_chiusura.py`; `_comune.py` ha ciò che serve a tutti.

Impostazioni per server (`guild_config.settings`): `ticket_category_id`, `ticket_support_role_id` (un ruolo solo, vecchia) e
`ticket_support_role_ids` (lista), unite da `core.ticket_logic.merge_support_role_ids`; `ticket_max_per_utente` (1–5).
I permessi della categoria li decide l'admin su Discord: il bot aggiunge solo quelli del singolo ticket.
Tutto ciò che deve sopravvivere a un riavvio (eliminazione del canale, chiusura automatica, solleciti) passa dallo
scheduler; i bottoni sono DynamicItem. La trascrizione si legge PRIMA di cancellare il canale.
Funzioni coperte: SPEC §13.2–§13.20, §22.9–§22.12, §8.18
"""

from __future__ import annotations

import time
from datetime import datetime, timezone

import discord
from discord.ext import commands

from core.command_groups import CogConGruppi
from core.i18n import lingua_risposta, testo_guild
from core.repositories.ticket_automazioni_repo import ticket_automazioni_repo
from core.repositories.ticket_repo import ticket_repo
from core.ticket_logic import is_first_response
from core.premium import PremiumModule, registry
from core.scheduler import scheduler
from core.motivi_salvati import motivo_registro
from cogs.tickets._apertura import BottonePannello, TicketPanelView
from cogs.tickets._bottoni_chiusura import BottoneChiuso, BottoneRichiestaChiusura, BottoneVoto, vista_inizio
from cogs.tickets._chiusura import avviso_di_chiusura
from cogs.tickets._comune import (
    MODULE_TICKETS,
    TICKET_AUTOCLOSE_ACTION_TYPE,
    TICKET_DELETE_ACTION_TYPE,
    TICKET_RICHIESTA_CHIUSURA_ACTION_TYPE,
    _ATTIVITA_MAX_VOCI,
    _ATTIVITA_OGNI_SECONDI,
    _membro_staff,
    _opzioni_pannello,
    logger,
)
from cogs.tickets._gestione import BottoneEntra, MenuGestisci
from cogs.tickets._configurazione import ComandiConfigurazione
from cogs.tickets._lavoro import ComandiLavoro
from cogs.tickets._trascrizioni import Trascrizioni
from cogs.tickets._chiusura import ChiusuraTicket


class TicketsCog(ComandiConfigurazione, ComandiLavoro, Trascrizioni, ChiusuraTicket, CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        # Canali di cui si sta ancora leggendo la history per il
        # transcript: lo scheduler non li elimina finché non ha finito.
        self._transcript_in_corso: set[int] = set()
        # canale -> ultimo istante (monotonic) in cui l'attività è finita nel database
        self._attivita_scritta: dict[int, float] = {}
        # (canale, scritto dall'utente?) -> istante dell'ultima scrittura in database
        self._chi_scrive: dict[tuple[int, bool], float] = {}

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member) -> None:
        """NF-13: chi esce dal server non può più rispondere: il suo ticket aperto si chiude."""
        for ticket in await ticket_repo.list_open_tickets_for_user(member.guild.id, member.id):
            channel = member.guild.get_channel_or_thread(ticket.channel_id)
            if channel is None:
                continue
            try:  # un ticket che non si chiude (scheduler giù) non ferma gli altri dello stesso utente
                await self._chiudi_da_sistema(
                    member.guild,
                    channel,
                    ticket,
                    motivo=await testo_guild(member.guild, "tickets_motivo_utente_uscito"),
                    avviso=await avviso_di_chiusura(member.guild, ticket.panel_id, "tickets_chiusura_utente_uscito", utente=member),
                    chiedi_voto=False,
                    ragione=await testo_guild(member.guild, "tickets_ragione_utente_uscito"),
                )
            except Exception:
                logger.exception("Chiusura del ticket %s dopo l'uscita dell'utente non riuscita.", ticket.channel_id)

    # ================================================================
    # Canale di un ticket cancellato a mano
    # ================================================================
    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel: discord.abc.GuildChannel) -> None:
        """
        Se qualcuno cancella a mano il canale di un ticket aperto, il
        ticket va chiuso: altrimenti l'utente resta con "hai già un
        ticket aperto" per sempre. Dopo /ticket close o forceclose il
        ticket è già chiuso e qui non cambia nulla.
        """
        self._attivita_scritta.pop(channel.id, None)
        await ticket_automazioni_repo.togli_riserva(channel.id)  # TKT-035: un canale pronto cancellato a mano
        if await ticket_repo.close_ticket_of_deleted_channel(channel.id):
            logger.info(
                "Ticket chiuso perché il suo canale %s è stato cancellato a mano.", channel.id
            )

    @commands.Cog.listener()
    async def on_raw_thread_delete(self, payload: discord.RawThreadDeleteEvent) -> None:
        """TKT-031: per i thread Discord non manda on_guild_channel_delete; un ticket a thread cancellato si chiude."""
        self._attivita_scritta.pop(payload.thread_id, None)
        if await ticket_repo.close_ticket_of_deleted_channel(payload.thread_id):
            logger.info("Ticket chiuso perché il suo thread %s è stato cancellato.", payload.thread_id)

    # ================================================================
    # SPEC.md §13.12 — traccia la prima risposta nel canale ticket
    # ================================================================
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.guild is None:
            return

        ticket = await ticket_repo.get_ticket_by_channel(message.channel.id)
        if ticket is None or ticket.status != "open":
            return

        # NF-13: l'ultimo messaggio di una persona tiene vivo il ticket (chiusura automatica).
        if not message.author.bot and ticket.panel_id is not None:
            await self._segna_attivita(message.channel.id)
            await self._segna_chi_scrive(message.channel.id, message.author.id == ticket.user_id)

        # TKT-055: l'utente che scrive ha risposto alla richiesta di chiusura: il timer non chiude più.
        if ticket.chiusura_richiesta_at is not None and message.author.id == ticket.user_id and not message.author.bot:
            await ticket_repo.annulla_richiesta_chiusura(message.channel.id)

        # #139: risposta standard e sollecito (cog a parte, senza AI).
        if message.author.id == ticket.user_id and not message.author.bot:
            risposte = self._cog_risposte()
            if risposte is not None:
                await risposte.su_messaggio_dell_utente(message, ticket)

        if (
            ticket.claimed_by is None and ticket.panel_id is not None
            and not message.author.bot and message.author.id != ticket.user_id
        ):
            await self._assegna_al_primo(message, ticket)

        if ticket.first_response_at is not None:
            return

        if not is_first_response(message.author.id, ticket.user_id, message.author.bot):
            return

        await ticket_repo.record_first_response(message.channel.id, datetime.now(timezone.utc))

    @commands.Cog.listener()
    async def on_thread_update(self, prima: discord.Thread, dopo: discord.Thread) -> None:
        """TKT-031: Discord archivia da solo un thread fermo; se il ticket è aperto il thread si riapre."""
        if not dopo.archived or prima.archived or dopo.locked:
            return
        ticket = await ticket_repo.get_ticket_by_channel(dopo.id)
        if ticket is None or ticket.status != "open" or not ticket.e_thread:
            return
        try:
            await dopo.edit(archived=False, reason=await motivo_registro(dopo, "reg_tickets_ticket_ancora_aperto"))
        except discord.HTTPException:
            logger.warning("Thread del ticket %s non riaperto dopo l'archiviazione.", dopo.id)

    async def _assegna_al_primo(self, message: discord.Message, ticket) -> None:
        """TKT-052: il primo dello staff che scrive prende in carico il ticket (vince uno solo)."""
        opzioni = await _opzioni_pannello(ticket.panel_id)
        if not opzioni.assegna_auto or not await _membro_staff(message.author, message.guild.id, ticket.panel_id):
            return
        if not await ticket_repo.claim_ticket(message.channel.id, message.author.id, solo_se_libero=True):
            return
        testo = await self._dopo_presa(message.guild, message.channel, ticket, message.author)
        try:
            await message.channel.send(testo, view=vista_inizio(message.channel, lingua=await lingua_risposta(message.guild.id, pubblica=True)))
        except discord.HTTPException:
            logger.warning("Avviso di presa automatica non inviato nel ticket %s.", message.channel.id)

    def _cog_risposte(self):
        """Il cog delle risposte standard (#139), se caricato."""
        return self.bot.get_cog("RisposteStandardCog") if self.bot is not None else None

    async def _segna_chi_scrive(self, channel_id: int, da_utente: bool) -> None:
        """TKT-029 / TKT-064: ultimo messaggio dell'utente o dello staff, al più una scrittura al minuto."""
        adesso = time.monotonic()
        chiave = (channel_id, da_utente)
        ultima = self._chi_scrive.get(chiave)
        if ultima is not None and adesso - ultima < _ATTIVITA_OGNI_SECONDI:
            return
        if len(self._chi_scrive) >= _ATTIVITA_MAX_VOCI:
            self._chi_scrive = {c: t for c, t in self._chi_scrive.items() if adesso - t < _ATTIVITA_OGNI_SECONDI}
        self._chi_scrive[chiave] = adesso
        await ticket_automazioni_repo.segna_scritto(channel_id, da_utente, datetime.now(timezone.utc))

    async def _segna_attivita(self, channel_id: int) -> None:
        """Scrive l'attività nel database al più una volta al minuto per canale."""
        adesso = time.monotonic()
        ultima = self._attivita_scritta.get(channel_id)
        if ultima is not None and adesso - ultima < _ATTIVITA_OGNI_SECONDI:
            return
        if len(self._attivita_scritta) >= _ATTIVITA_MAX_VOCI:
            # Tiene solo i canali scritti da meno di un minuto: gli altri verrebbero riscritti comunque.
            self._attivita_scritta = {
                c: t for c, t in self._attivita_scritta.items() if adesso - t < _ATTIVITA_OGNI_SECONDI
            }
        self._attivita_scritta[channel_id] = adesso
        await ticket_repo.touch_activity(channel_id, datetime.now(timezone.utc))


async def setup(bot: commands.Bot) -> None:
    registry.register(
        PremiumModule(
            name=MODULE_TICKETS,
            display_name="Ticket System",
            category="tickets",
            description="Pannello di apertura ticket, claim, gestione, priorità.",
            premium_capable=False,
        )
    )
    cog = TicketsCog(bot)
    await bot.add_cog(cog)
    scheduler.register_handler(TICKET_DELETE_ACTION_TYPE, cog.handle_ticket_delete_channel)
    scheduler.register_handler(TICKET_AUTOCLOSE_ACTION_TYPE, cog.handle_ticket_autoclose)
    scheduler.register_handler(TICKET_RICHIESTA_CHIUSURA_ACTION_TYPE, cog.handle_richiesta_chiusura)

    # Registrazione della view persistente: DEVE avvenire ad ogni
    # avvio del bot, non solo quando il pannello viene pubblicato per
    # la prima volta — è quello che permette ai bottoni dei pannelli
    # già esistenti nei server (pubblicati prima di un riavvio) di
    # continuare a funzionare.
    bot.add_view(TicketPanelView())
    bot.add_dynamic_items(BottonePannello, BottoneVoto, BottoneRichiestaChiusura, BottoneChiuso, MenuGestisci, BottoneEntra)
