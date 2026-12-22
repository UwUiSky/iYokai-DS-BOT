"""
core/nsfw/nsfw_servizio.py
==========================
Il punto unico (D16) per le scelte dell'istanza NSFW (attiva, lista
permessa, pubblicazione automatica) e per scegliere, pubblicare e
segnalare un contenuto. Lo usano i comandi, il lavoro periodico e il
futuro pannello web.
Funzioni coperte: SPEC §16.10 (NF-23)
Dipende da: core/nsfw/nsfw_filter_logic.py, core/nsfw/nsfw_fonti.py, core/repositories/nsfw_repo.py
"""

from __future__ import annotations

import io
import logging
import random
from dataclasses import dataclass

import discord

from core.nsfw_filter_logic import (
    FONTI,
    MAX_TAG_PERMESSI,
    ElementoFonte,
    canale_ammesso,
    filtra,
    impronta,
    motivo_vietato,
    valida_tag,
)
from core.nsfw_fonti import fonti_nsfw
from core.repositories.nsfw_repo import NsfwAutopost, NsfwConfig, NsfwInvio, nsfw_repo
from core.i18n import t

logger = logging.getLogger("iyokai.nsfw")

MAX_AUTOPOST_PER_SERVER = 5
MINUTI_AUTOPOST = (30, 24 * 60)
# Quanti candidati si scaricano al massimo per una pubblicazione.
MAX_TENTATIVI = 6
# Blocchi in tutti i server che un server può causare in 24 ore («Segnala» usato come arma).
MAX_BLOCCHI_SERVER_GIORNO = 10
CANALE_NON_AMMESSO = "nsfw_servizio_canale_non_ammesso"  # chiave del testo: si traduce con `t(CANALE_NON_AMMESSO, lingua)`


@dataclass(frozen=True)
class Scelta:
    elemento: ElementoFonte
    impronta: str
    dati: bytes


# ---- scelte del server ----
async def leggi(guild_id: int) -> NsfwConfig:
    return await nsfw_repo.get_config(guild_id) or NsfwConfig(guild_id, False, ())


async def imposta_attivo(guild_id: int, attivo: bool, da: int) -> None:
    """Accende o spegne l'istanza nel server. Spenta: si fermano anche le pubblicazioni automatiche."""
    await nsfw_repo.imposta_attivo(guild_id, attivo, da)
    if not attivo:
        await nsfw_repo.togli_autopost(guild_id)


async def aggiungi_tag(guild_id: int, testo: str, lingua: str = "it") -> tuple[bool, str]:
    tag, errore = valida_tag(testo)
    if tag is None:
        return False, errore
    attuali = list((await leggi(guild_id)).tag_permessi)
    if tag in attuali:
        return False, t("nsfw_servizio_e_gia_nella_lista_permessa", lingua, tag=tag)
    if len(attuali) >= MAX_TAG_PERMESSI:
        return False, t("nsfw_servizio_la_lista_permessa_ha_gia_tag", lingua, max_tag_permessi=MAX_TAG_PERMESSI)
    await nsfw_repo.imposta_tag(guild_id, [*attuali, tag])
    return True, t("nsfw_servizio_aggiunto_alla_lista_permessa", lingua, tag=tag)


async def togli_tag(guild_id: int, testo: str, lingua: str = "it") -> tuple[bool, str]:
    tag = " ".join(testo.lower().split())
    attuali = list((await leggi(guild_id)).tag_permessi)
    if tag not in attuali:
        return False, t("nsfw_servizio_non_e_nella_lista_permessa", lingua, tag=tag[:32])
    await nsfw_repo.imposta_tag(guild_id, [t for t in attuali if t != tag])
    return True, t("nsfw_servizio_tolto_dalla_lista_permessa_le", lingua, tag=tag)


async def imposta_autopost(guild_id: int, canale: object, tag: str, minuti: int, da: int, lingua: str = "it") -> tuple[bool, str]:
    config = await leggi(guild_id)
    if not config.attivo:
        return False, t("nsfw_servizio_l_istanza_nsfw_non_e_attiva_in_2", lingua)
    if not canale_ammesso(canale):
        return False, t(CANALE_NON_AMMESSO, lingua)
    tag = " ".join((tag or "").lower().split())
    if tag and tag not in config.tag_permessi:
        return False, t("nsfw_servizio_il_tag_deve_essere_nella_lista", lingua)
    minimo, massimo = MINUTI_AUTOPOST
    if not minimo <= minuti <= massimo:
        return False, t("nsfw_servizio_l_intervallo_va_da_a_minuti", lingua, minimo=minimo, massimo=massimo)
    esistenti = await nsfw_repo.elenco_autopost(guild_id)
    if len(esistenti) >= MAX_AUTOPOST_PER_SERVER and all(a.channel_id != canale.id for a in esistenti):
        return False, t("nsfw_servizio_al_massimo_canali_con_la", lingua, max_autopost_per_server=MAX_AUTOPOST_PER_SERVER)
    await nsfw_repo.salva_autopost(guild_id, canale.id, tag, minuti, da)
    cosa = f"`{tag}`" if tag else t("nsfw_servizio_un_tag_a_caso_della_lista_permessa", lingua)
    return True, t("nsfw_servizio_pubblicazione_automatica_in_ogni", lingua, mention=canale.mention, cosa=cosa, minuti=minuti)


async def ferma_autopost(guild_id: int, channel_id: int | None) -> int:
    return await nsfw_repo.togli_autopost(guild_id, channel_id)


async def elenco_autopost(guild_id: int) -> list[NsfwAutopost]:
    return await nsfw_repo.elenco_autopost(guild_id)


# ---- scelta, pubblicazione, segnalazione ----
async def scegli(guild_id: int, tag: str, rng: random.Random | None = None, lingua: str = "it") -> Scelta | str:
    """
    Un contenuto che passa tutti i filtri e non è mai uscito nel server; altrimenti il motivo.
    `tag` vuoto: un tag a caso della lista permessa.
    """
    rng = rng or random.SystemRandom()
    config = await leggi(guild_id)
    if not config.attivo:
        return t("nsfw_servizio_l_istanza_nsfw_non_e_attiva_in", lingua)
    tag = " ".join(tag.lower().split())
    if not tag and config.tag_permessi:
        tag = rng.choice(config.tag_permessi)
    if tag not in config.tag_permessi or motivo_vietato(tag) is not None:
        return t("nsfw_servizio_questo_tag_non_e_nella_lista", lingua)
    elementi = await fonti_nsfw.cerca(tag)
    if elementi is None:
        return t("nsfw_servizio_la_fonte_non_risponde_riprova_tra", lingua)
    candidati = filtra(elementi, set(config.tag_permessi))
    rng.shuffle(candidati)
    for elemento in candidati[:MAX_TENTATIVI]:
        if await nsfw_repo.e_bloccato(elemento.fonte, elemento.id_fonte):
            continue
        dati = await fonti_nsfw.scarica_anteprima(elemento)
        if dati is None:
            continue
        hash_ = impronta(dati)
        if await nsfw_repo.e_bloccato(elemento.fonte, elemento.id_fonte, hash_):
            continue
        if await nsfw_repo.gia_inviato(guild_id, hash_):
            continue
        return Scelta(elemento, hash_, dati)
    return t("nsfw_servizio_nessun_contenuto_nuovo_che_passi_i", lingua)


def _embed(scelta: Scelta, lingua: str = "it") -> discord.Embed:
    fonte = FONTI[scelta.elemento.fonte]
    embed = discord.Embed(title=t("nsfw_servizio_apri_su", lingua, nome=fonte.nome), url=scelta.elemento.url_pagina, color=discord.Color.dark_red())
    embed.set_image(url="attachment://anteprima.jpg")
    embed.set_footer(text=t("nsfw_servizio_qualcosa_non_va_usa_segnala", lingua, dichiarazione=fonte.dichiarazione[:200]))
    return embed


async def pubblica(canale: object, scelta: Scelta, vista: discord.ui.View | None, lingua: str = "it") -> discord.Message | str:
    """Invia nel canale. Il canale si ricontrolla QUI, subito prima dell'invio."""
    if not canale_ammesso(canale):
        return t(CANALE_NON_AMMESSO, lingua)
    try:
        messaggio = await canale.send(
            embed=_embed(scelta, lingua),
            file=discord.File(io.BytesIO(scelta.dati), filename="anteprima.jpg", spoiler=True),
            view=vista,
            allowed_mentions=discord.AllowedMentions.none(),
        )
    except discord.HTTPException as exc:
        logger.warning("Invio NSFW fallito nel canale %s: %s", getattr(canale, "id", "?"), exc.status)
        return t("nsfw_servizio_non_riesco_a_scrivere_in_questo", lingua)
    e = scelta.elemento
    await nsfw_repo.registra_invio(canale.guild.id, canale.id, messaggio.id, e.fonte, e.id_fonte, scelta.impronta)
    return messaggio


async def segnala(message_id: int, da: int) -> tuple[NsfwInvio, bool] | None:
    """
    Blocca in tutti i server il contenuto di questo messaggio: (invio, bloccato ovunque).
    Oltre MAX_BLOCCHI_SERVER_GIORNO blocchi in 24 ore dallo stesso server il blocco resta solo
    lì (il registro non lo ripubblica): un server non può svuotare la fonte per tutti.
    None se il messaggio non è nel registro.
    """
    invio = await nsfw_repo.invio_del_messaggio(message_id)
    if invio is None:
        return None
    ovunque = await nsfw_repo.blocca(
        invio.impronta, invio.fonte, invio.id_fonte, "segnalato da un utente", invio.guild_id, da,
        tetto_server=MAX_BLOCCHI_SERVER_GIORNO,
    )
    if ovunque:
        logger.warning("Contenuto NSFW segnalato e bloccato: %s/%s.", invio.fonte, invio.id_fonte)
    else:
        logger.warning("Server %s oltre il tetto delle segnalazioni NSFW: blocco solo locale.", invio.guild_id)
    return invio, ovunque
