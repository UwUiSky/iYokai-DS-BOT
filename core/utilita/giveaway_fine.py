"""
core/utilita/giveaway_fine.py
=============================
Fine di un giveaway: annuncio dei vincitori (con il bottone «Riepilogo»), ruolo premio, messaggio privato
e avviso nell'app ai vincitori, e riga nel canale di log. Lo usano il worker alla scadenza e il menu «Riestrai giveaway».
Funzioni coperte: SPEC §15.5 (NF-28), catalogo UTL-116, 120, 131, 132, 133
"""

from __future__ import annotations

import asyncio
import logging

import discord

from core.moderation_shadowban import add_roles_se_libero
from core.desktop_eventi import avvisa_utente
from core.giveaway_logic import pick_winners_pesati, riempi
from core.i18n import t
from core.voce_eventi_logic import lancia_evento_vocale
from core.role_safety import check_role_assignable
from core.motivi_salvati import motivo_registro

logger = logging.getLogger("iyokai.giveaway_fine")

PAUSA_TRA_MESSAGGI_PRIVATI = 0.5  # secondi: i vincitori sono al massimo 50


def testo_annuncio(giveaway, vincitori: list[int], lingua: str, *, riestrazione: bool = False) -> str:
    """Il messaggio finale. Il premio è testo libero: i ping li decide `allowed_mentions` (solo i vincitori)."""
    if not vincitori:
        return t("giveaway_fine_nessuno", lingua, premio=giveaway.prize)
    menzioni = ", ".join(f"<@{uid}>" for uid in vincitori)
    if riestrazione:
        return t("giveaway_riestratto", lingua, menzioni=menzioni, premio=giveaway.prize)
    return t("giveaway_fine_vincitori", lingua, menzioni=menzioni, premio=giveaway.prize)


async def _membro(guild, user_id: int):
    membro = guild.get_member(user_id)
    if membro is not None:
        return membro
    try:
        return await guild.fetch_member(user_id)
    except discord.HTTPException:
        return None


async def estrai_tra_i_presenti(guild, partecipanti: list[tuple[int, int]], quanti: int, rng) -> list[int]:
    """Estrae i vincitori ma salta chi è uscito dal server (le iscrizioni restano): chi manca si sostituisce
    con un'altra estrazione. Un errore di rete non esclude nessuno."""
    urna = list(partecipanti)
    vincitori: list[int] = []
    while urna and len(vincitori) < quanti:
        for uid in pick_winners_pesati(urna, quanti - len(vincitori), rng):
            urna = [(u, b) for u, b in urna if u != uid]
            try:
                presente = guild is None or guild.get_member(uid) is not None or await guild.fetch_member(uid) is not None
            except discord.NotFound:
                presente = False
            except discord.HTTPException:
                presente = True
            if presente:
                vincitori.append(uid)
    return vincitori


async def dai_ruolo_premio(guild, giveaway, vincitori: list[int]) -> tuple[int, int]:
    """Dà il ruolo premio ai vincitori. Ritorna (riusciti, falliti); il ruolo che non c'è più non è un errore."""
    if giveaway.ruolo_premio is None or not vincitori:
        return 0, 0
    ruolo = guild.get_role(giveaway.ruolo_premio)
    if ruolo is None:
        return 0, len(vincitori)
    if check_role_assignable(guild, ruolo, guild.me, self_service=True) is not None:
        return 0, len(vincitori)  # il ruolo è cambiato dopo la creazione: sopra il bot o con permessi pericolosi
    riusciti = falliti = 0
    for uid in vincitori:
        membro = await _membro(guild, uid)
        try:
            if membro is None:
                raise discord.NotFound(_RispostaFinta(), "membro uscito")
            await add_roles_se_libero(membro, ruolo, reason=await motivo_registro(guild, "reg_giveaway_fine_premio_del_giveaway", id=giveaway.id))
            riusciti += 1
        except discord.HTTPException:
            falliti += 1
    return riusciti, falliti


class _RispostaFinta:
    status = 404
    reason = "membro uscito"


async def avvisa_vincitori(guild, giveaway, vincitori: list[int], testo_admin: str | None, lingua: str) -> int:
    """Messaggio privato ai vincitori (solo se il server ha scritto il testo). Ritorna quanti l'hanno ricevuto."""
    if not testo_admin or not vincitori:
        return 0
    testo = riempi(testo_admin, premio=giveaway.prize, server=getattr(guild, "name", ""))[:1000]
    inviati = 0
    for uid in vincitori:
        membro = await _membro(guild, uid)
        if membro is not None:
            try:
                await membro.send(testo, allowed_mentions=discord.AllowedMentions.none())
                inviati += 1
            except discord.HTTPException:
                pass  # messaggi privati chiusi: non è un errore
        await asyncio.sleep(PAUSA_TRA_MESSAGGI_PRIVATI)
    return inviati


async def scrivi_nel_log(guild, canale_log_id: int | None, giveaway, vincitori: list[int], lingua: str,
                         *, premio_dato: tuple[int, int], riestrazione: bool) -> None:
    if canale_log_id is None:
        return
    canale = guild.get_channel(canale_log_id)
    if not isinstance(canale, discord.abc.Messageable):
        return
    righe = [
        t("giveaway_log_vincitori", lingua, vincitori=", ".join(f"<@{u}>" for u in vincitori) or "-"),
    ]
    if giveaway.ruolo_premio is not None:
        righe.append(t("giveaway_log_ruolo", lingua, riusciti=premio_dato[0], falliti=premio_dato[1]))
    embed = discord.Embed(
        title=t("giveaway_log_titolo_riestrazione" if riestrazione else "giveaway_log_titolo", lingua, id=giveaway.id),
        description=f"**{giveaway.prize[:200]}**\n" + "\n".join(righe), color=0x5865F2,
    )
    try:
        await canale.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
    except discord.HTTPException:
        logger.warning("Giveaway %s: log nel canale %s non scritto", giveaway.id, canale_log_id)


async def concludi(
    canale, guild, giveaway, vincitori: list[int], opzioni, lingua: str, *, vista=None, riestrazione: bool = False,
    solleva_se_discord_non_risponde: bool = False,
) -> None:
    """
    Annuncia i vincitori e poi fa il resto (ruolo, messaggi privati, log). Ogni passo che fallisce non ferma gli altri.
    Con `solleva_se_discord_non_risponde` (il worker) un errore temporaneo dell'annuncio (Discord giù, limite di
    richieste) esce PRIMA del resto: il chiamante riprova tutto al giro dopo. Un canale chiuso o sparito (403, 404)
    non si riprova: si va avanti come prima.
    """
    try:
        # Si avvisano solo i vincitori: il premio è testo libero (@everyone, ruoli).
        await canale.send(
            testo_annuncio(giveaway, vincitori, lingua, riestrazione=riestrazione),
            allowed_mentions=discord.AllowedMentions(
                users=[discord.Object(id=uid) for uid in vincitori], roles=False, everyone=False
            ),
            **({"view": vista} if vista is not None else {}),
        )
    except discord.HTTPException as errore:
        logger.warning(
            "Impossibile annunciare la fine del giveaway %s nel canale %s.", giveaway.id, giveaway.channel_id
        )
        if solleva_se_discord_non_risponde and not isinstance(errore, (discord.Forbidden, discord.NotFound)):
            raise
    if guild is not None and vincitori and hasattr(guild, "get_member"):
        try:  # voce facoltativa: parte da sola e solo se il server l'ha accesa; mai un errore per il giveaway
            nomi = [getattr(m, "display_name", "") for m in (guild.get_member(u) for u in vincitori) if m is not None]
            lancia_evento_vocale(guild.id, "giveaway", canale, nomi)
        except Exception:  # noqa: BLE001
            logger.warning("Voce del giveaway %s non avviata.", giveaway.id, exc_info=True)
    if guild is None or not hasattr(guild, "get_role"):
        return
    premio = await dai_ruolo_premio(guild, giveaway, vincitori)
    await avvisa_vincitori(guild, giveaway, vincitori, opzioni.msg_dm, lingua)
    for uid in vincitori:  # nell'app, a chi l'ha collegata: anche se il server non manda messaggi privati
        await avvisa_utente(uid, "giveaway", t("app_avviso_giveaway", lingua, premio=giveaway.prize, server=getattr(guild, "name", "")), guild.id)
    await scrivi_nel_log(guild, opzioni.canale_log, giveaway, vincitori, lingua, premio_dato=premio, riestrazione=riestrazione)
