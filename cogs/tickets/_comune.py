"""
cogs/tickets/_comune.py
=======================
Quello che serve a tutti i file dei ticket: costanti, chi è dello staff, limiti per utente, registro delle azioni.
Funzioni coperte: SPEC §13
"""

# NF-13 (#84): pannelli multipli con modulo di domande, chiusura automatica
# per inattività (scheduler, azione `ticket_autoclose`) e voto a stelle in DM.
# Le regole pure stanno in core/ticket/ticket_form_logic.py, i dati in
# core/repositories/ticket_form_repo.py. I bottoni dei pannelli e del voto sono
# DynamicItem: rispondono anche dopo un riavvio (bot.add_dynamic_items in setup).

from __future__ import annotations

import logging
from datetime import datetime, timezone

import discord

from core.database import db
from core.i18n import t, testo_guild
from core import ticket_opzioni_logic as opz_logic
from core.repositories.ticket_automazioni_repo import ticket_automazioni_repo
from core.repositories.ticket_log_repo import ticket_log_repo
from core import ticket_log_logic
from core.repositories.ticket_opzioni_repo import ticket_opzioni_repo
from core.ticket_opzioni_logic import Opzioni
from core.repositories.ticket_repo import ticket_repo
from core.ticket_logic import (
    e_admin_ticket,
    merge_support_role_ids,
)
from core.moderazione_traduci import traducibile
from cogs.logging.basic_logs import SETTING_LOG_CHANNEL
from core import channel_router as router

logger = logging.getLogger("iyokai.tickets")

MODULE_TICKETS = "tickets"

SETTING_CATEGORY = "ticket_category_id"
SETTING_SUPPORT_ROLE = "ticket_support_role_id"
SETTING_SUPPORT_ROLES = "ticket_support_role_ids"
SETTING_MAX_PER_UTENTE = "ticket_max_per_utente"
LIMITE_PER_UTENTE_MAX = 5

# Azione dello scheduler che elimina il canale di un ticket chiuso.
TICKET_DELETE_ACTION_TYPE = "ticket_delete_channel"

# TKT-056: motivo di chiusura salvato col ticket (compare anche nel transcript).
MAX_MOTIVO_CHIUSURA = 500

# NF-13: chiusura automatica per inattività (scheduler persistente).
TICKET_AUTOCLOSE_ACTION_TYPE = "ticket_autoclose"
# #139: sollecito se nessuno dello staff risponde entro N minuti (gestito da cogs/tickets/risposte.py).
TICKET_SOLLECITO_ACTION_TYPE = "ticket_sollecito"
# TKT-055: chiusura dopo N ore senza risposta alla richiesta di chiusura.
TICKET_RICHIESTA_CHIUSURA_ACTION_TYPE = "ticket_richiesta_chiusura"
# L'attività si scrive nel database al più una volta al minuto per canale.
_ATTIVITA_MAX_VOCI = 500
_ATTIVITA_OGNI_SECONDI = 60

def _messaggio_limite(limite: int, lingua: str = "it") -> str:
    """Il rifiuto per chi ha già troppi ticket aperti, nella lingua di chi legge."""
    if limite <= 1:
        return t("tickets_limite_uno", lingua)
    return t("tickets_limite_piu", lingua, limite=limite)


async def _limite_per_utente(guild_id: int) -> int:
    """NF-13: quanti ticket aperti può avere un utente (default 1, /admin-ticket limite)."""
    valore = await db.get_guild_setting(guild_id, SETTING_MAX_PER_UTENTE, default=1)
    try:
        return min(max(int(valore), 1), LIMITE_PER_UTENTE_MAX)
    except (TypeError, ValueError):
        return 1


async def _support_role_ids(guild_id: int) -> list[int]:
    """SPEC.md §13.13 — combina il ruolo legacy con la lista nuova."""
    legacy = await db.get_guild_setting(guild_id, SETTING_SUPPORT_ROLE)
    extra = await db.get_guild_setting(guild_id, SETTING_SUPPORT_ROLES, default=[])
    return merge_support_role_ids(legacy, extra)


async def _opzioni_pannello(panel_id: int | None) -> Opzioni:
    """Le opzioni del pannello (#120); un ticket senza pannello usa i valori predefiniti."""
    if panel_id is None:
        return Opzioni()
    return await ticket_opzioni_repo.opzioni(panel_id)


async def _ruoli_staff(guild_id: int, panel_id: int | None = None) -> list[int]:
    """TKT-044: la squadra del pannello, se ne ha una; altrimenti i ruoli di supporto del server."""
    opzioni = await _opzioni_pannello(panel_id)
    if opzioni.ruoli_staff:
        return list(opzioni.ruoli_staff)
    return await _support_role_ids(guild_id)


async def _membro_staff(member, guild_id: int, panel_id: int | None = None) -> bool:
    if not isinstance(member, discord.Member) or getattr(member, "bot", False) is True:
        return False
    if member.guild_permissions.manage_guild:
        return True
    return bool(set(await _ruoli_staff(guild_id, panel_id)) & {r.id for r in member.roles})


async def _ruoli_admin(guild_id: int) -> set[int]:
    """TKT-045: i ruoli dello staff con livello «admin»."""
    return set(await ticket_repo.ruoli_admin(guild_id))


async def _membro_admin(member, guild_id: int, panel_id: int | None = None) -> bool:
    """TKT-045: admin dei ticket (chiude, forza, usa «Solo admin»). Vedi core.ticket_logic.e_admin_ticket."""
    if not isinstance(member, discord.Member) or getattr(member, "bot", False) is True:
        return False
    return e_admin_ticket(
        member.guild_permissions.manage_guild,
        {r.id for r in member.roles},
        await _ruoli_staff(guild_id, panel_id),
        await _ruoli_admin(guild_id),
    )


async def _is_ticket_admin(interaction: discord.Interaction, ticket=None) -> bool:
    if interaction.guild is None:
        return False
    return await _membro_admin(interaction.user, interaction.guild.id, getattr(ticket, "panel_id", None))


async def _is_ticket_staff(interaction: discord.Interaction, ticket=None) -> bool:
    """
    SPEC.md §13.9: chi fa parte dello staff dei ticket — chi ha il
    permesso Discord Manage Server, oppure chi ha almeno uno dei
    ruoli di supporto configurati (§13.13), o della squadra del pannello
    del ticket (TKT-044). Allo staff sono riservati forceclose, claim,
    priority, add e remove; /ticket close resta aperto a chi ha aperto
    il ticket, se il pannello lo permette (TKT-057).
    """
    if interaction.guild is None:
        return False
    return await _membro_staff(
        interaction.user, interaction.guild.id, getattr(ticket, "panel_id", None)
    )


async def esito_apertura(guild: discord.Guild, member, panel_id: int | None) -> opz_logic.Esito:
    """TKT-017…024: lista nera, sospensione, regole, orari, tetto del pannello e pausa."""
    ruoli = [r.id for r in getattr(member, "roles", [])]
    staff = await _membro_staff(member, guild.id, panel_id)
    situazione = await ticket_opzioni_repo.situazione(guild.id, member.id, ruoli, panel_id)
    return opz_logic.decidi_apertura(
        opz_logic.Richiedente(member.id, frozenset(ruoli), staff), situazione, datetime.now(timezone.utc)
    )


async def registra_azione(guild, azione: str, ticket, *, staff_id: int | None = None, dettaglio: str | None = None) -> None:
    """
    TKT-076: scrive nel log dei ticket (tipo «ticket» del router) l'azione, se l'interruttore è acceso (predefinito:
    spenti). Mai un'eccezione verso chi chiama: un log che non parte non ferma un ticket. Le menzioni sono spente.
    """
    try:
        if guild is None or azione not in await ticket_log_repo.accese(guild.id):
            return
        predefinito = await db.get_guild_setting(guild.id, SETTING_LOG_CHANNEL)
        destinazione = await router.destinazione(guild, router.TIPO_TICKET, predefinito)
        if destinazione is None:
            return
        embed = discord.Embed(title=await testo_guild(guild, f"tickets_log_{azione}"), color=discord.Color.blurple())
        embed.add_field(name=await testo_guild(guild, "tickets_log_campo_ticket"), value=f"#{(ticket.ticket_number or 0):04d}")
        embed.add_field(name=await testo_guild(guild, "tickets_log_campo_utente"), value=f"<@{ticket.user_id}>")
        if staff_id:
            embed.add_field(name=await testo_guild(guild, "tickets_log_campo_staff"), value=f"<@{staff_id}>")
        pulito = ticket_log_logic.dettaglio_sicuro(dettaglio)
        if pulito:
            embed.add_field(name=await testo_guild(guild, "tickets_log_campo_dettaglio"), value=pulito, inline=False)
        invio = {"embed": embed, "allowed_mentions": discord.AllowedMentions.none()}
        if pulito:  # D176: un motivo o una risposta scritti da una persona hanno il bottone «Traduci»
            invio = await traducibile(guild, **invio)
        await router.invia_a(destinazione, guild, router.TIPO_TICKET, **invio)
    except Exception:  # noqa: BLE001
        logger.warning("Log dell'azione «%s» sul ticket non scritto.", azione, exc_info=True)


async def _elimina_canale_pronto(canale, motivo: str) -> None:
    """Un canale uscito dalla riserva senza diventare un ticket si elimina: non resta vuoto per sempre."""
    try:
        await canale.delete(reason=motivo)
    except discord.HTTPException:
        logger.warning("Canale di riserva %s non eliminato.", canale.id)


async def _svuota_riserva(guild, panel_id: int, motivo: str) -> None:
    """TKT-035: elimina tutti i canali pronti del pannello (riserva spenta o pannello eliminato)."""
    while (canale_id := await ticket_automazioni_repo.prendi_riserva(panel_id)) is not None:
        canale = guild.get_channel(canale_id)
        if canale is not None:
            await _elimina_canale_pronto(canale, motivo)
