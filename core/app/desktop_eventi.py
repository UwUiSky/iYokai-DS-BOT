"""
core/app/desktop_eventi.py
==========================
Chi produce un avviso per iYokai Desktop, Android e l'app web (promemoria, risposte dell'assistenza, giveaway vinti, allarmi e
segnalazioni per lo staff) lo registra da qui: si salva solo se la persona ha collegato il programma, così la tabella non si riempie per nessuno.
Qui c'è anche il controllo «la persona vede questo canale», comune agli avvisi e all'interfaccia del programma.
Funzioni coperte: SPEC D.5 (#108)
Dipende da: core/repositories/desktop_repo.py, core/app/web_push.py
"""

from __future__ import annotations

import logging
import time

import discord

from core import web_push
from core.bounded_cache import BoundedCache
from core.desktop_logic import TIPI_EVENTO, testo_breve
from core.i18n import lingua_risposta, t
from core.repositories.desktop_repo import desktop_repo

logger = logging.getLogger("iyokai.desktop")

PAUSA_STESSO_AVVISO = 60  # secondi: un attacco ripete lo stesso allarme molte volte
_detti: BoundedCache[tuple[int, str], float] = BoundedCache(2000)


def vede_il_canale(canale, membro) -> bool:
    """
    Il membro vede il canale. Un thread ha i permessi del canale padre: se è privato lo vede solo chi ne fa
    parte, chi l'ha aperto o chi gestisce i thread.
    """
    permessi = canale.permissions_for(membro)
    if not permessi.view_channel:
        return False
    if isinstance(canale, discord.Thread) and canale.is_private():
        return (
            canale.owner_id == membro.id
            or bool(getattr(permessi, "manage_threads", False))
            or canale.get_member(membro.id) is not None
        )
    return True


def evento_visibile(bot, user_id: int, riga) -> bool:
    """Un avviso si mostra solo se la persona è ancora nel server e vede ancora il canale."""
    if riga["guild_id"] is None:
        return True
    guild = bot.get_guild(riga["guild_id"])
    membro = guild.get_member(user_id) if guild else None
    if membro is None:
        return False
    canale = guild.get_channel_or_thread(riga["channel_id"]) if riga["channel_id"] else None
    return canale is None or vede_il_canale(canale, membro)


async def registra(user_id: int, tipo: str, **campi) -> None:
    """Salva l'avviso (lo leggono programma e telefono Android) e lo manda come notifica a chi usa l'app web."""
    await desktop_repo.aggiungi_evento(user_id, tipo, **campi)
    web_push.manda(user_id, autore=campi.get("autore_nome"), canale=campi.get("canale_nome"), testo=campi.get("testo"))


async def avvisa_utente(user_id: int, tipo: str, testo: str, guild_id: int | None = None) -> bool:
    """True se l'avviso è stato messo in coda per il programma. Non solleva mai: un avviso perso non ferma nulla."""
    if tipo not in TIPI_EVENTO:
        raise ValueError(f"tipo di avviso sconosciuto: {tipo}")
    try:
        if not await desktop_repo.riceve_avvisi(user_id):
            return False
        await registra(user_id, tipo, guild_id=guild_id, testo=testo_breve(testo))
        return True
    except Exception:  # noqa: BLE001 - database fermo: l'avviso si perde, il resto continua
        logger.warning("Avviso per iYokai Desktop non registrato (%s, utente %s).", tipo, user_id, exc_info=True)
        return False


async def avvisa_staff(guild: discord.Guild, testo: str | None, canale=None) -> int:
    """
    Un allarme o una segnalazione nell'app di chi è nello staff: chi gestisce il server o, con `canale`, chi modera e
    vede quel canale. Lo stesso testo al massimo una volta al minuto. Dà il numero di avvisi in coda; non solleva mai.
    """
    adesso = time.monotonic()
    chiave = (guild.id, testo or "")
    if not testo or adesso - (_detti.get(chiave) or -PAUSA_STESSO_AVVISO) < PAUSA_STESSO_AVVISO:
        return 0
    _detti.set(chiave, adesso)
    try:
        collegati = await desktop_repo.tutti_i_collegati()
        destinatari = [m for m in map(guild.get_member, collegati) if m is not None and _e_staff(m, canale)]
        riga = t("app_avviso_staff", await lingua_risposta(guild.id, pubblica=True), server=guild.name, testo=testo) if destinatari else ""
        return sum([await avvisa_utente(m.id, "staff", riga, guild.id) for m in destinatari])
    except Exception:  # noqa: BLE001 - l'allarme vero è già partito su Discord
        logger.warning("Avviso allo staff nell'app non registrato (server %s).", guild.id, exc_info=True)
        return 0


def _e_staff(membro: discord.Member, canale) -> bool:
    permessi = membro.guild_permissions
    if canale is None:
        return permessi.manage_guild
    return (permessi.manage_guild or permessi.moderate_members) and vede_il_canale(canale, membro)
