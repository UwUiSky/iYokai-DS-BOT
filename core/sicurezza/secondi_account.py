"""
core/sicurezza/secondi_account.py
=================================
D184, D216: all'ingresso e alla verifica si confrontano IP, impronta del dispositivo e del browser di un account con quelli
dei bannati dalla rete iYokai. Stessa impronta del dispositivo = ban esteso al nuovo account, collegato al ban di prima. Solo l'IP uguale =
quarantena (un'IP può essere di una famiglia o di una scuola) e avviso ai moderatori con il ban collegato: decide una
persona. La sola impronta del browser (uguale per due telefoni dello stesso modello, e mandata dal client) = solo avviso.
Il messaggio privato parte prima del ban e si cancella se il ban fallisce.
Funzioni coperte: D184, D216 (#182)
Dipende da: core/sicurezza/account_segnali.py, core/moderazione/ban_vita.py, core/sicurezza/security_quarantine.py, core/base/bot_roles.py
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import discord

from core import ban_vita
from core.i18n import lingua_risposta, t

logger = logging.getLogger("iyokai.secondi_account")

AZIONE_BAN = "ban"
AZIONE_BAN_FALLITO = "ban_fallito"
AZIONE_QUARANTENA = "quarantena"
AZIONE_AVVISO = "avviso"


@dataclass(frozen=True)
class Esito:
    azione: str | None = None
    altro_user_id: int | None = None
    numero: int | None = None


def decidi(corrispondenze) -> Esito:
    """
    Il dispositivo (identificativo della macchina dal Desktop) vince e dà il ban; la stessa rete (IP) la quarantena;
    l'impronta del browser da sola dà solo un avviso allo staff (D216). A parità il ban più vecchio.
    """
    for tipo, azione in (("dispositivo", AZIONE_BAN), ("ip", AZIONE_QUARANTENA), ("browser", AZIONE_AVVISO)):
        trovate = sorted((c for c in corrispondenze if c["tipo"] == tipo), key=lambda c: c["numero"])
        if trovate:
            return Esito(azione, trovate[0]["altro"], trovate[0]["numero"])
    return Esito()


async def _canale_avvisi(guild: discord.Guild):
    """Il canale del log della verifica; None se non c'è o non è di testo."""
    from core.repositories.verify_repo import verify_repo

    config = await verify_repo.get_config(guild.id)
    canale = guild.get_channel(config.log_channel_id) if config.log_channel_id else None
    return canale if isinstance(canale, discord.TextChannel) else None


async def _avvisa(guild: discord.Guild, membro: discord.Member, esito: Esito, lingua: str) -> None:
    chiave = {AZIONE_BAN: "secacc_avviso_ban", AZIONE_AVVISO: "secacc_avviso_browser"}.get(esito.azione, "secacc_avviso_quarantena")
    testo = t(chiave, lingua, mention=membro.mention, id=membro.id, altro=esito.altro_user_id, numero=esito.numero)
    from core import avvisi_giocatore

    try:  # D190 §8: il segnale resta nello storico del giocatore, per admin e moderatori
        await avvisi_giocatore.registra(guild.id, membro.id, avvisi_giocatore.FONTE_SECONDO_ACCOUNT, testo, bot_id=guild.me.id, lingua=lingua)
    except Exception as errore:
        logger.warning("Avviso nello storico non scritto nel server %s (%s).", guild.id, type(errore).__name__)
    canale = await _canale_avvisi(guild)
    if canale is None:
        return
    embed = discord.Embed(
        title=t("secacc_titolo", lingua),
        description=testo[:4096],
        color=discord.Color.red() if esito.azione == AZIONE_BAN else discord.Color.orange(),
    )
    try:
        await canale.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
    except discord.HTTPException:
        logger.warning("Avviso dei secondi account non inviato nel server %s.", guild.id)


async def _ban_esteso(guild: discord.Guild, membro: discord.Member, esito: Esito, lingua: str) -> Esito:
    from core import bot_roles
    from core.repositories.moderation_repo import moderation_repo

    motivo = t("secacc_motivo_ban", lingua, numero=esito.numero)[:512]
    messaggio = None
    try:  # prima il messaggio privato: dopo il ban non c'è più un server in comune
        messaggio = await membro.send(content=t("secacc_dm_ban", lingua, server=guild.name, numero=esito.numero)[:2000])
    except (discord.Forbidden, discord.HTTPException):
        messaggio = None
    try:
        await bot_roles.banna(guild, membro, reason=motivo)
    except discord.HTTPException:
        if messaggio is not None:
            try:
                await messaggio.delete()
            except (discord.Forbidden, discord.HTTPException):
                pass
        return Esito(AZIONE_BAN_FALLITO, esito.altro_user_id, esito.numero)
    await ban_vita.segna(membro.id, motivo, collegato_a=esito.altro_user_id)
    await moderation_repo.create_case(guild.id, membro.id, guild.me.id, "ban", motivo, origine="automod")
    await _avvisa(guild, membro, esito, lingua)
    return esito


async def _quarantena(guild: discord.Guild, membro: discord.Member, esito: Esito, lingua: str) -> Esito:
    from core import security_quarantine

    motivo = t("secacc_motivo_quarantena", lingua, numero=esito.numero)[:512]
    risultato = await security_quarantine.metti_in_quarantena(membro, motivo, togli_ruoli=True)
    if not risultato.in_quarantena:
        logger.warning("Quarantena non riuscita nel server %s.", guild.id)
    await _avvisa(guild, membro, esito, lingua)
    return esito


async def controlla(guild: discord.Guild, membro: discord.Member) -> Esito:
    """
    Confronta l'account con i bannati dalla rete e agisce. Non tocca il proprietario del server, il bot, chi è già
    segnato a vita né i bannati stessi. Un errore qui non ferma mai l'ingresso o la verifica.
    """
    if membro.bot or membro.id == guild.owner_id or membro.id == guild.me.id:
        return Esito()
    try:
        if await ban_vita.segno_di(membro.id) is not None:
            return Esito()
        from core.repositories import account_segnali_repo as modulo

        esito = decidi(await modulo.account_segnali_repo.corrispondenze(membro.id))
        if esito.azione is None:
            return esito
        lingua = await lingua_risposta(guild.id, pubblica=True)
        if esito.azione == AZIONE_BAN:
            return await _ban_esteso(guild, membro, esito, lingua)
        if esito.azione == AZIONE_QUARANTENA:
            return await _quarantena(guild, membro, esito, lingua)
        await _avvisa(guild, membro, esito, lingua)
        return esito
    except Exception as errore:  # i log non dicono mai l'IP: solo il tipo
        logger.warning("Controllo dei secondi account non riuscito (%s).", type(errore).__name__)
        return Esito()
