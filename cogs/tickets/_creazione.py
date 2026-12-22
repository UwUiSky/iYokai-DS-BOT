"""
cogs/tickets/_creazione.py
==========================
Nascita di un ticket: controlli, canale o thread, benvenuto, avvisi, risposta dell'assistente.
Funzioni coperte: SPEC §13.2; TKT-008, TKT-017…024, TKT-030, TKT-035…043
"""

# NF-13 (#84): pannelli multipli con modulo di domande, chiusura automatica
# per inattività (scheduler, azione `ticket_autoclose`) e voto a stelle in DM.
# Le regole pure stanno in core/ticket/ticket_form_logic.py, i dati in
# core/repositories/ticket_form_repo.py. I bottoni dei pannelli e del voto sono
# DynamicItem: rispondono anche dopo un riavvio (bot.add_dynamic_items in setup).

from __future__ import annotations

from dataclasses import dataclass, field

import asyncio
from dataclasses import replace

import discord
from discord.ext import commands

from core.moderation_shadowban import add_roles_se_libero
from core.channel_rename import rename_tracker
from core.database import db
from core.i18n import lingua_interazione, lingua_risposta, t, testo_guild, testo_per
from core import ticket_roblox
from core.repositories.ticket_form_repo import PannelloTicket
from core import embed_builder_logic as embed_builder
from core import ticket_form_logic as form
from core.repositories.saved_embed_repo import saved_embed_repo
from core import ticket_opzioni_logic as opz_logic
from core.repositories.ticket_automazioni_repo import ticket_automazioni_repo
from core.repositories.ticket_opzioni_repo import ticket_opzioni_repo
from core.ticket_opzioni_logic import Opzioni
from core.repositories.ticket_repo import (
    PannelloPienoError,
    TicketAlreadyOpenError,
    ticket_repo,
)
from core.ticket_logic import (
    ruoli_con_accesso,
    truncate_label,
)
from core import ticket_gestione_logic as gestione
from core import ticket_thread_logic as thread_logic
from core.moderazione_traduci import bottone_traduci
from core.repositories.ticket_gestione_repo import ticket_gestione_repo
from core.role_safety import motivo_ruolo_automatico_non_assegnabile
from core.scheduler import in_seconds, scheduler
from core.ui_base import BaseView
from cogs.logging.basic_logs import SETTING_LOG_CHANNEL
from core import channel_router as router
from core.motivi_salvati import motivo_registro
from cogs.tickets._comune import (
    TICKET_AUTOCLOSE_ACTION_TYPE,
    TICKET_SOLLECITO_ACTION_TYPE,
    _elimina_canale_pronto,
    _limite_per_utente,
    _messaggio_limite,
    _opzioni_pannello,
    _ruoli_admin,
    _ruoli_staff,
    esito_apertura,
    logger,
    registra_azione,
)
from cogs.tickets._gestione import BottoneEntra, MenuGestisci, _etichette_gestisci

# Chi sta aprendo un ticket in questo momento: (id server, id utente).
# Ferma il doppio clic prima che nasca un secondo canale. La garanzia
# vera resta il controllo sotto blocco in ticket_repo.create_ticket.
_aperture_in_corso: set[tuple[int, int]] = set()


async def _embed_apertura_salvato(guild_id: int, nome: str, valori: dict[str, str]) -> discord.Embed | None:
    """
    TKT-036: l'embed salvato col costruttore, con i segnaposto sostituiti in titolo, testo, campi e piede.
    None se non c'è più o non è valido (si usa allora il benvenuto normale: il ticket nasce comunque).
    """
    salvato = await saved_embed_repo.get(guild_id, nome)
    if salvato is None:
        return None
    try:
        dati = embed_builder.da_json(salvato.data)
        sostituisci = lambda testo, massimo: form.testo_benvenuto(testo, valori, massimo) if testo else testo  # noqa: E731
        dati = replace(
            dati,
            title=sostituisci(dati.title, embed_builder.MAX_TITOLO),
            description=sostituisci(dati.description, embed_builder.MAX_DESCRIZIONE),
            footer=sostituisci(dati.footer, embed_builder.MAX_PIEDE),
            fields=tuple(
                (sostituisci(n, embed_builder.MAX_NOME_CAMPO), sostituisci(v, embed_builder.MAX_VALORE_CAMPO), i)
                for n, v, i in dati.fields
            ),
        )
        if embed_builder.valida(dati):
            return None
        return embed_builder.costruisci(dati)
    except (ValueError, TypeError, KeyError):
        return None


async def _open_ticket_channel(
    interaction: discord.Interaction,
    guild: discord.Guild,
    category: discord.CategoryChannel,
    category_label: str | None,
    *,
    panel: PannelloTicket | None = None,
    campi: list[tuple[str, str]] | None = None,
    utente: discord.Member | None = None,
    motivo: str | None = None,
    citato: discord.Message | None = None,
):
    """
    Logica di apertura di un ticket condivisa dal bottone unico
    (nessuna categoria configurata), dal select menu categorie
    (SPEC.md §13.2), dai pannelli, da `/ticket apri` e dal menu sul
    messaggio — l'interazione arriva già deferred, quindi qui si usa
    sempre .followup. `utente` è per chi si apre il ticket (TKT-008:
    lo staff a nome di un utente). Restituisce il canale, o None.
    """
    utente = utente or interaction.user
    chiave = (guild.id, utente.id)
    if chiave in _aperture_in_corso:
        await interaction.followup.send(
            await testo_per(interaction, "tickets_sto_gia_aprendo_il_tuo"), ephemeral=True
        )
        return None
    _aperture_in_corso.add(chiave)
    try:
        return await _crea_ticket(
            interaction, guild, category, category_label, panel=panel, campi=campi,
            utente=utente, motivo=motivo, citato=citato,
        )
    finally:
        _aperture_in_corso.discard(chiave)


def _categoria_con_posto(
    guild: discord.Guild, category: discord.CategoryChannel, opzioni: Opzioni
) -> discord.CategoryChannel | None:
    """TKT-030: la categoria principale, o la prima di riserva sotto i 50 canali."""
    candidate = [category]
    for categoria_id in opzioni.categorie_riserva:
        riserva = guild.get_channel(categoria_id)
        if isinstance(riserva, discord.CategoryChannel):
            candidate.append(riserva)
    scelta = opz_logic.prima_con_posto([(c.id, len(c.channels)) for c in candidate])
    return next((c for c in candidate if c.id == scelta), None)


def _overwrites_del_ticket(
    guild: discord.Guild, utente, opzioni: Opzioni, ruoli_staff: list[int], reperibili: list
) -> dict:
    """Chi vede il canale: l'utente (con i permessi scelti, TKT-041), lo staff, gli osservatori (TKT-042), i reperibili."""
    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        utente: discord.PermissionOverwrite(**opz_logic.permessi_utente(opzioni.permessi_negati)),
        guild.me: discord.PermissionOverwrite(
            view_channel=True, send_messages=True, manage_channels=True
        ),
    }
    for role_id in opzioni.ruoli_osservatori:
        role = guild.get_role(role_id)
        if role is not None and role_id != guild.id:
            overwrites[role] = discord.PermissionOverwrite(
                view_channel=True, read_message_history=True, send_messages=False, add_reactions=False
            )
    for role_id in ruoli_staff:
        role = guild.get_role(role_id)
        if role is not None and role_id != guild.id:
            overwrites[role] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True
            )
    for membro in reperibili:
        overwrites[membro] = discord.PermissionOverwrite(
            view_channel=True, send_messages=True, read_message_history=True
        )
    return overwrites


async def _dai_ruoli_durante(guild: discord.Guild, utente, channel_id: int, opzioni: Opzioni) -> None:
    """TKT-043: ruoli dati all'apertura e salvati col ticket, per toglierli alla chiusura."""
    ruoli = []
    for role_id in opzioni.ruoli_durante:
        # Rivisto a ogni apertura: il ruolo può aver preso permessi forti dopo la configurazione.
        if motivo_ruolo_automatico_non_assegnabile(guild, role_id):
            continue
        ruoli.append(guild.get_role(role_id))
    if not ruoli or not isinstance(utente, discord.Member):
        return
    try:
        await add_roles_se_libero(utente, *ruoli, reason=await motivo_registro(guild, "reg_tickets_ticket_aperto"))
    except discord.HTTPException:
        logger.warning("Ruoli del ticket non dati a %s nel server %s.", utente.id, guild.id)
        return
    await ticket_repo.set_ruoli_dati(channel_id, [r.id for r in ruoli])


async def _avvisi_di_apertura(
    channel, guild: discord.Guild, utente, opzioni: Opzioni, reperibili: list, numero: int
) -> None:
    """TKT-037 ping (ruoli, @here, reperibili; poi cancellati se scelto) e TKT-039 DM all'utente."""
    ruoli = [r for r in opzioni.ping_ruoli if r != guild.id and guild.get_role(r) is not None]
    parti = [f"<@&{r}>" for r in ruoli] + [m.mention for m in reperibili]
    if opzioni.ping_here:
        parti.insert(0, "@here")
    if parti:
        try:
            ping = await channel.send(
                " ".join(parti)[:2000],
                allowed_mentions=discord.AllowedMentions(
                    everyone=opzioni.ping_here,
                    roles=[discord.Object(id=r) for r in ruoli],
                    users=[discord.Object(id=m.id) for m in reperibili],
                ),
            )
            if opzioni.ping_cancella:
                await ping.delete()
        except discord.HTTPException:
            logger.warning("Avviso di apertura non inviato nel ticket %s.", channel.id)
    if opzioni.dm_apertura:
        testo = opz_logic.riempi(
            opzioni.dm_apertura, utente=utente.mention, server=guild.name, numero=numero
        )
        try:
            await utente.send(f"{testo}\n{channel.jump_url}"[:2000])
        except discord.HTTPException:
            logger.info("DM di apertura non consegnato a %s (DM chiusi?).", utente.id)


async def _vista_assistente(guild_id: int):
    """Il bottone «Chiedi all'assistente» (§25.65), solo dove l'admin ha acceso l'AI. Non blocca mai l'apertura."""
    try:
        from cogs.ai.ticket_ai import AssistenteTicketView
        from core.repositories.ai_repo import ai_repo

        return AssistenteTicketView(await lingua_risposta(guild_id, pubblica=True)) if (await ai_repo.get_config(guild_id)).attivo else None
    except Exception:  # noqa: BLE001
        logger.warning("Bottone dell'assistente non aggiunto al ticket.", exc_info=True)
        return None


async def _profilo_roblox(channel, guild, utente) -> None:
    """TKT-088: il profilo Roblox di chi apre il ticket, se il server lo vuole e ha messo la chiave di Bloxlink. Mai blocca il ticket."""
    lingua = await lingua_risposta(guild.id, pubblica=True)
    try:
        if not await db.get_guild_setting(guild.id, ticket_roblox.SETTING_ACCESO, False) or not await ticket_roblox.disponibile(guild.id):
            return
        trovato = await ticket_roblox.profilo(guild.id, utente.id)
        if trovato is None:
            return
        await channel.send(
            embed=discord.Embed(title=t("tickets_profilo_roblox", lingua), description=ticket_roblox.come_testo(trovato, lingua), color=discord.Color.blurple()),
            allowed_mentions=discord.AllowedMentions.none(),
        )
    except ticket_roblox.ChiaveRifiutata:
        await _avvisa_chiave_rifiutata(channel, guild, lingua)
    except Exception:  # noqa: BLE001 - il ticket esiste già
        logger.warning("Profilo Roblox non mostrato nel ticket %s.", getattr(channel, "id", None), exc_info=True)


async def _avvisa_chiave_rifiutata(channel, guild, lingua: str) -> None:
    """TKT-088: Bloxlink ha rifiutato la chiave del server, l'integrazione si è spenta: lo staff lo sa (una volta sola).
    Va nel log dei ticket, se c'è; altrimenti nel ticket appena aperto. Mai la chiave. Non solleva."""
    try:
        embed = discord.Embed(
            title=t("tickets_bloxlink_rifiutata_titolo", lingua), description=t("tickets_bloxlink_rifiutata", lingua),
            color=discord.Color.orange(),
        )
        predefinito = await db.get_guild_setting(guild.id, SETTING_LOG_CHANNEL)
        destinazione = await router.destinazione(guild, router.TIPO_TICKET, predefinito)
        if destinazione is not None:
            await router.invia_a(destinazione, guild, router.TIPO_TICKET, embed=embed, allowed_mentions=discord.AllowedMentions.none())
        else:
            await channel.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
    except Exception:  # noqa: BLE001
        logger.warning("Avviso della chiave Bloxlink rifiutata non inviato (server %s).", getattr(guild, "id", None), exc_info=True)


async def _vista_benvenuto(interaction, vista_ai, ticket):
    """Il messaggio di benvenuto: bottone dell'assistente (se c'è), «Traduci» (D176: motivo e risposte sono scritti in
    qualsiasi lingua) e menu «Gestisci» dello staff (una riga in più)."""
    vista = vista_ai if vista_ai is not None else BaseView(timeout=None)
    vista.add_item(bottone_traduci(await testo_guild(interaction.guild, "modtrad_bottone")))
    if ticket is not None:
        vista.add_item(MenuGestisci(ticket.id, await _etichette_gestisci(interaction)))
    return vista


_COMPITI_AI: set[asyncio.Task] = set()  # riferimenti tenuti finché il compito non finisce


async def _prima_risposta_ai(client, channel, user_id: int, guild_id: int, panel_id, motivo, campi) -> None:
    """Prima risposta automatica (§25.66) se in apertura c'è già un testo della persona. Parte in un compito a parte:
    l'apertura del ticket non aspetta l'AI."""
    cog = client.get_cog("AiTicketCog")
    contenuto = "\n".join([motivo or "", *(v for _, v in (campi or []))]).strip()
    if cog is None or panel_id is None or not contenuto:
        return

    async def lavoro() -> None:
        try:
            await cog.dopo_apertura(channel, user_id, guild_id, panel_id, contenuto)
        except Exception:  # noqa: BLE001
            logger.warning("Prima risposta automatica non riuscita all'apertura.", exc_info=True)

    compito = asyncio.create_task(lavoro())
    _COMPITI_AI.add(compito)
    compito.add_done_callback(_COMPITI_AI.discard)


async def _saluto_vocale(client, channel, utente, guild_id: int) -> None:
    """Saluto vocale di Yokai all'apertura (§14.19), se la voce è accesa nel server. Compito a parte: l'apertura non aspetta."""
    cog = client.get_cog("AiVoceCog")
    if not isinstance(cog, commands.Cog):
        return
    compito = asyncio.create_task(cog.saluto_ticket(channel, guild_id, utente))
    _COMPITI_AI.add(compito)
    compito.add_done_callback(_COMPITI_AI.discard)


def _dati_errore_thread(guild, opzioni, lingua: str = "it") -> dict:
    padre = guild.get_channel(opzioni.canale_padre_id) if opzioni.canale_padre_id else None
    mancanti = thread_logic.permessi_mancanti(padre.permissions_for(guild.me), lingua) if isinstance(padre, discord.TextChannel) else []
    return {"canale": padre.mention if padre is not None else "", "permessi": ", ".join(mancanti)}


async def _crea_thread_privato(guild, opzioni, nome: str, motivo: str, *, utente=None):
    """
    TKT-031: il ticket nasce come thread privato nel canale padre del pannello. Restituisce (thread, None)
    oppure (None, chiave del testo d'errore). Prima si controllano i permessi del bot, che chi apre veda
    il canale padre (altrimenti non vede il thread) e il tetto di 1.000 thread attivi di Discord.
    """
    padre = guild.get_channel(opzioni.canale_padre_id)
    if not isinstance(padre, discord.TextChannel):
        return None, "tickets_thread_padre_mancante"
    if thread_logic.tetto_raggiunto(len(getattr(guild, "threads", ()))):
        return None, "tickets_thread_troppi"
    if thread_logic.permessi_mancanti(padre.permissions_for(guild.me)):
        return None, "tickets_thread_permessi"
    if utente is not None:
        suoi = padre.permissions_for(utente)
        if not (suoi.view_channel and suoi.send_messages_in_threads):
            return None, "tickets_thread_utente_non_vede"
    thread = await padre.create_thread(
        name=thread_logic.nome_thread(nome), type=discord.ChannelType.private_thread, invitable=False,
        auto_archive_duration=thread_logic.ARCHIVIO_MINUTI, reason=motivo,
    )
    return thread, None


async def _entrano_nel_thread(thread, user_ids: list[int]) -> None:
    """Chi ha aperto il ticket e i reperibili entrano subito; uno che non entra non ferma gli altri."""
    for uid in thread_logic.chi_aggiungere(user_ids[0], user_ids[1:]):
        try:
            await thread.add_user(discord.Object(id=uid))
        except discord.HTTPException:
            logger.warning("Utente %s non aggiunto al thread del ticket %s.", uid, thread.id)


async def _avviso_thread_allo_staff(guild, thread, opzioni, utente, numero: int) -> None:
    """
    TKT-032: avviso con il bottone «Entra» nel canale degli avvisi dello staff. Mai nel canale padre:
    lo vede chiunque possa aprire un ticket. Senza canale degli avvisi lo staff entra dalla menzione del ruolo.
    """
    dove = guild.get_channel(opzioni.canale_avvisi_id or 0)
    if dove is None:
        return
    embed = discord.Embed(
        title=(await testo_guild(guild, "tickets_thread_avviso_titolo", numero=numero))[:256],
        description=(await testo_guild(guild, "tickets_thread_avviso_testo", utente=utente.mention, thread=thread.mention))[:4000],
        color=discord.Color.blurple(),
    )
    try:
        vista = BaseView(timeout=None)
        vista.add_item(BottoneEntra(thread.id, await testo_guild(guild, "tickets_thread_entra")))
        await dove.send(embed=embed, view=vista, allowed_mentions=discord.AllowedMentions.none())
    except discord.HTTPException:
        logger.warning("Avviso del thread %s non inviato allo staff.", thread.id)


async def _canale_dalla_riserva(guild, category, panel_id, nome, overwrites, motivo):
    """TKT-035: usa un canale vuoto già pronto del pannello (stessa categoria), se c'è. Una sola modifica."""
    if panel_id is None:
        return None
    for _ in range(3):
        canale_id = await ticket_automazioni_repo.prendi_riserva(panel_id)
        if canale_id is None:
            return None
        canale = guild.get_channel(canale_id)
        if not isinstance(canale, discord.TextChannel):
            continue  # cancellato a mano
        if canale.category_id != category.id:
            await _elimina_canale_pronto(canale, await motivo_registro(canale, "reg_tickets_riserva_la_categoria_del_pannello"))
            continue
        try:
            await canale.edit(name=nome, overwrites=overwrites, reason=motivo)
        except discord.HTTPException:
            await _elimina_canale_pronto(canale, await motivo_registro(canale, "reg_tickets_riserva_canale_non_modificabile"))
            continue
        rename_tracker.record(canale.id)
        return canale
    return None


@dataclass
class _Apertura:
    """Un ticket che sta nascendo: chi, dove, con quali impostazioni."""

    interaction: discord.Interaction
    guild: discord.Guild
    utente: discord.Member
    panel: PannelloTicket | None
    category: discord.CategoryChannel | None
    category_label: str | None
    campi: list[tuple[str, str]] | None
    motivo: str | None
    citato: discord.Message | None
    opzioni: Opzioni = None
    limite: int = 0
    tetto_pannello: int | None = None
    fuori_orario: bool = False
    ruoli_nel_canale: list[int] = field(default_factory=list)
    reperibili: list = field(default_factory=list)
    numero: int = 0

    @property
    def per_conto(self) -> bool:
        return self.utente.id != self.interaction.user.id

    @property
    def panel_id(self) -> int | None:
        return self.panel.id if self.panel is not None else None

    @property
    def come_thread(self) -> bool:
        return self.opzioni.tipo == "thread" and self.opzioni.canale_padre_id is not None

    async def rispondi(self, testo: str) -> None:
        await self.interaction.followup.send(testo[:2000], ephemeral=True)

    async def rispondi_con(self, chiave: str, **dati) -> None:
        await self.rispondi(await testo_per(self.interaction, chiave, **dati))


async def _apertura_permessa(a: _Apertura) -> bool:
    """Orari, blocchi e tetti (TKT-017…024). Se non si può, l'utente è già stato avvisato."""
    if not a.per_conto:  # per lo staff che apre a nome di un utente decide lo staff
        esito = await esito_apertura(a.guild, a.utente, a.panel_id)
        if not esito.permesso:
            await a.rispondi(esito.testo(await lingua_interazione(a.interaction)))
            return False
        a.fuori_orario, a.tetto_pannello = esito.fuori_orario, esito.tetto_pannello
    a.opzioni = await _opzioni_pannello(a.panel_id)
    a.limite = await _limite_per_utente(a.guild.id)
    if await ticket_repo.count_open_tickets_for_user(a.guild.id, a.utente.id) < a.limite:
        return True
    if a.per_conto:
        await a.rispondi_con("tickets_ha_gia_il_massimo_di", mention=a.utente.mention)
    else:
        await a.rispondi(_messaggio_limite(a.limite, await lingua_interazione(a.interaction)))
    return False


async def _chi_segue(a: _Apertura) -> None:
    """Ruoli e reperibili che vedono il ticket. TKT-046: con «solo admin» entrano solo i ruoli admin."""
    a.ruoli_nel_canale = ruoli_con_accesso(
        await _ruoli_staff(a.guild.id, a.panel_id), await _ruoli_admin(a.guild.id), a.opzioni.solo_admin
    )
    # Si ricontrolla a ogni apertura: chi ha perso il ruolo dello staff non vede più i ticket nuovi.
    a.reperibili = [
        m for m in (a.guild.get_member(uid) for uid in await ticket_opzioni_repo.reperibili(a.guild.id))
        if m is not None and m.id != a.utente.id and not m.bot
        and (m.guild_permissions.manage_guild or set(a.ruoli_nel_canale) & {r.id for r in m.roles})
    ]


async def _canale_nuovo(a: _Apertura, categoria_libera: discord.CategoryChannel | None):
    """Il thread, il canale pronto (TKT-035) o un canale nuovo. None se non c'è posto (utente già avvisato)."""
    # Il numero si riserva prima, così il canale nasce già con il nome giusto: rinominarlo dopo spenderebbe una
    # delle 2 rinomine che Discord concede ogni 10 minuti (LIM-3).
    a.numero = await ticket_repo.reserve_ticket_number(a.guild.id)
    nome = opz_logic.nome_canale(
        a.opzioni.nome_modello, a.numero, str(a.utente.name), str(getattr(a.utente, "display_name", "") or "")
    )
    motivo = await motivo_registro(a.guild, "reg_tickets_ticket_aperto_da", user=a.interaction.user)
    if a.come_thread:
        canale, errore = await _crea_thread_privato(a.guild, a.opzioni, nome, motivo, utente=a.utente)
        if canale is None:
            await a.rispondi_con(errore, **_dati_errore_thread(a.guild, a.opzioni, await lingua_interazione(a.interaction)))
        return canale
    permessi = _overwrites_del_ticket(a.guild, a.utente, a.opzioni, a.ruoli_nel_canale, a.reperibili)
    canale = await _canale_dalla_riserva(a.guild, a.category, a.panel_id, nome, permessi, motivo)
    if canale is None and categoria_libera is None:
        await a.rispondi_con("tickets_le_categorie_dei_ticket_sono")
        return None
    return canale or await categoria_libera.create_text_channel(name=nome, overwrites=permessi, reason=motivo)


async def _crea_canale(a: _Apertura):
    """
    Il canale si crea PRIMA di registrare il ticket: se la creazione fallisce (permessi, categoria piena) non resta
    un ticket senza canale. None se non è nato (utente già avvisato).
    """
    categoria_libera = None
    if not a.come_thread:
        categoria_libera = _categoria_con_posto(a.guild, a.category, a.opzioni)
        # I canali pronti (TKT-035) ci sono già: non serve posto.
        if categoria_libera is None and not await ticket_automazioni_repo.ha_riserva(a.panel_id):
            await a.rispondi_con("tickets_le_categorie_dei_ticket_sono")
            return None
    await _chi_segue(a)
    try:
        return await _canale_nuovo(a, categoria_libera)
    except discord.Forbidden:
        await a.rispondi_con("tickets_non_ho_permessi_per_creare")
    except discord.HTTPException:
        await a.rispondi_con("tickets_impossibile_creare_il_canale_del")
    return None


async def _registra_ticket(a: _Apertura, channel) -> bool:
    """Salva il ticket. False (canale tolto, utente avvisato) se nel frattempo ne è nato un altro."""
    try:
        await ticket_repo.create_ticket(
            a.guild.id, a.utente.id, channel.id, category_label=a.category_label, ticket_number=a.numero,
            panel_id=a.panel_id, max_aperti=a.limite, max_nel_pannello=a.tetto_pannello,
        )
    except TicketAlreadyOpenError as errore:
        try:
            await channel.delete(reason=await motivo_registro(a.guild, "reg_tickets_ticket_doppio_utente_ne_ha"))
        except discord.HTTPException:
            logger.warning("Canale del ticket doppio %s non eliminato.", channel.id)
        if isinstance(errore, PannelloPienoError):
            await a.rispondi_con("tickets_questo_pannello_ha_gia_il")
        else:
            await a.rispondi(_messaggio_limite(a.limite, await lingua_interazione(a.interaction)))
        return False
    await _dai_ruoli_durante(a.guild, a.utente, channel.id, a.opzioni)
    if a.come_thread:
        await ticket_repo.set_e_thread(channel.id, True)
        await _entrano_nel_thread(channel, [a.utente.id, *(m.id for m in a.reperibili)])
    elif a.opzioni.solo_admin:
        await ticket_repo.set_solo_admin(channel.id, True)
    return True


async def _embed_benvenuto(a: _Apertura) -> discord.Embed:
    """
    TKT-036: l'embed salvato del pannello, o il testo di benvenuto, con i segnaposto {utente} {nome} {server} {numero}
    {pannello}; poi i campi del ticket e le risposte del modulo.
    """
    panel = a.panel
    valori = {
        "utente": a.utente.mention, "nome": form.nome_sicuro(a.utente.display_name),
        "server": form.nome_sicuro(a.guild.name, 100), "numero": f"{a.numero:04d}",
        "pannello": form.nome_sicuro(panel.name, 50) if panel is not None else "",
    }
    embed = await _embed_apertura_salvato(a.guild.id, panel.embed_apertura, valori) if panel is not None and panel.embed_apertura else None
    if embed is None:
        if panel is not None and panel.welcome_text:
            descrizione = form.testo_benvenuto(panel.welcome_text, valori)
        else:
            descrizione = await testo_per(a.interaction, "tickets_benvenuto_predefinito", pubblica=True, mention=a.utente.mention)
        embed = discord.Embed(
            title=await testo_per(a.interaction, "tickets_ticket", ticket_number=a.numero, pubblica=True),
            description=descrizione, color=discord.Color.blurple(),
        )
    descrizione = embed.description or ""
    for nome, valore, in_linea in await _campi_benvenuto(a):
        embed.add_field(name=nome, value=valore, inline=in_linea)
    for nome, valore in (a.campi or [])[: 25 - len(embed.fields)]:
        embed.add_field(name=nome, value=valore, inline=False)
    # Discord rifiuta un embed oltre 6000 caratteri: senza benvenuto il ticket nascerebbe vuoto e
    # le risposte del modulo andrebbero perse. Si accorcia il testo di benvenuto, mai le risposte.
    eccesso = len(embed) - 6000
    if eccesso > 0:
        embed.description = descrizione[: max(0, len(descrizione) - eccesso - 1)] + "…"
    return embed


async def _campi_benvenuto(a: _Apertura) -> list[tuple[str, str, bool]]:
    """I campi (nome, valore, in linea) sotto il benvenuto: categoria, chi ha aperto, motivo, messaggio citato, orari."""
    async def testo(chiave: str, **dati) -> str:
        return await testo_per(a.interaction, chiave, pubblica=True, **dati)

    campi = []
    if a.category_label is not None:
        campi.append((await testo("antinuke_categoria"), truncate_label(a.category_label), True))
    if a.per_conto:
        campi.append((await testo("tickets_aperto_dallo_staff"), a.interaction.user.mention, True))
    if a.motivo:
        campi.append((await testo("channelcontr_motivo"), a.motivo[:1024], False))
    if a.citato is not None:
        citato = (a.citato.content or await testo("tickets_apertura_senza_testo"))[:900]
        campi.append((
            (await testo("tickets_apertura_messaggio_di", autore=a.citato.author))[:256],
            (await testo("tickets_apertura_vai_al_messaggio", testo=citato, url=a.citato.jump_url))[:1024], False,
        ))
    if a.fuori_orario:
        orari = a.opzioni.fuori_orario_testo or await testo("tickets_staff_negli_orari", orari=opz_logic.orari_come_testo(
            a.opzioni.orari, a.opzioni.fuso, await lingua_interazione(a.interaction, pubblica=True)
        ))
        campi.append((await testo("tickets_fuori_orario"), orari[:1024], False))
    return campi


async def _manda_benvenuto(a: _Apertura, channel, embed: discord.Embed) -> None:
    try:
        vista_ai = await _vista_assistente(a.guild.id)
        nuovo = await ticket_repo.get_ticket_by_channel(channel.id)
        vista = await _vista_benvenuto(a.interaction, vista_ai, nuovo)
        chiamati = [r for r in a.ruoli_nel_canale if a.come_thread and r != a.guild.id and a.guild.get_role(r) is not None]
        primo = await channel.send(
            content=" ".join([a.utente.mention, *(f"<@&{r}>" for r in chiamati)])[:2000], embed=embed,
            allowed_mentions=discord.AllowedMentions(everyone=False, users=[a.utente], roles=[discord.Object(id=r) for r in chiamati]),
            **({"view": vista} if vista else {}),
        )
        if a.opzioni.fissa_primo:
            await primo.pin(reason=await motivo_registro(a.guild, "reg_tickets_primo_messaggio_del_ticket"))
    except discord.HTTPException:
        logger.warning("Messaggio di benvenuto non inviato (o non fissato) nel ticket %s.", channel.id)


async def _dopo_benvenuto(a: _Apertura, channel) -> None:
    """Profilo Roblox (TKT-088), avvisi allo staff, saluto vocale, prima risposta dell'assistente, articolo suggerito."""
    client, gid, uid = a.interaction.client, a.guild.id, a.utente.id
    await _profilo_roblox(channel, a.guild, a.utente)
    await _avvisi_di_apertura(channel, a.guild, a.utente, a.opzioni, a.reperibili, a.numero)
    if a.come_thread:
        await _avviso_thread_allo_staff(a.guild, channel, a.opzioni, a.utente, a.numero)
    await _saluto_vocale(client, channel, a.utente, gid)
    await _prima_risposta_ai(client, channel, uid, gid, a.panel_id, a.motivo, a.campi)
    try:
        await suggerisci_articolo(channel, gid, a.motivo, a.campi)
    except Exception:  # noqa: BLE001 - il ticket esiste già: il suggerimento non lo blocca
        logger.warning("Articolo suggerito non riuscito nel ticket %s.", channel.id, exc_info=True)


async def _pianifica_promemoria(a: _Apertura, channel_id: int) -> None:
    """Chiusura automatica e sollecito del pannello. Il ticket esiste già: un guasto qui non lo blocca."""
    if a.panel is None:
        return
    for azione, minuti in (
        (TICKET_AUTOCLOSE_ACTION_TYPE, a.panel.autoclose_minutes), (TICKET_SOLLECITO_ACTION_TYPE, a.panel.sollecito_minuti),
    ):
        if not minuti:
            continue
        try:
            await scheduler.schedule(a.guild.id, a.utente.id, azione, in_seconds(minuti * 60), {"channel_id": channel_id})
        except Exception:  # noqa: BLE001
            logger.exception("%s del ticket %s non pianificato.", azione, channel_id)


async def _crea_ticket(
    interaction: discord.Interaction,
    guild: discord.Guild,
    category: discord.CategoryChannel,
    category_label: str | None,
    *,
    panel: PannelloTicket | None = None,
    campi: list[tuple[str, str]] | None = None,
    utente: discord.Member | None = None,
    motivo: str | None = None,
    citato: discord.Message | None = None,
):
    a = _Apertura(
        interaction, guild, utente or interaction.user, panel=panel, category=category, category_label=category_label,
        campi=campi, motivo=motivo, citato=citato,
    )
    if not await _apertura_permessa(a):
        return None
    channel = await _crea_canale(a)
    if channel is None or not await _registra_ticket(a, channel):
        return None
    await _manda_benvenuto(a, channel, await _embed_benvenuto(a))
    await _dopo_benvenuto(a, channel)
    await _pianifica_promemoria(a, channel.id)
    await a.rispondi_con("tickets_ticket_creato", mention=channel.mention)
    staff_id = interaction.user.id if a.per_conto else None
    await registra_azione(guild, "creato", await ticket_repo.get_ticket_by_channel(channel.id), staff_id=staff_id)
    return channel


async def suggerisci_articolo(channel, guild_id: int, motivo: str | None, campi) -> None:
    """TKT-079: se la richiesta somiglia a un articolo approvato, lo propone nel ticket (parole chiave, senza AI)."""
    testo = "\n".join([motivo or "", *(v for _, v in (campi or []))]).strip()
    if not testo:
        return
    articoli = await ticket_gestione_repo.tutti_gli_approvati(guild_id)
    scelto = gestione.scegli_articolo(articoli, testo) if articoli else None
    if scelto is None:
        return
    try:
        await channel.send(
            embed=discord.Embed(title=truncate_label(scelto.titolo, 256), description=scelto.testo[:4000], color=discord.Color.green()),
            allowed_mentions=discord.AllowedMentions.none(),
        )
        await ticket_gestione_repo.conta_uso(scelto.id)
    except discord.HTTPException:
        logger.warning("Articolo suggerito non inviato nel ticket %s.", channel.id)
