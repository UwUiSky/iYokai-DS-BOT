"""
cogs/automod/_segnali.py
========================
Cosa si misura di un messaggio prima di giudicarlo: testo, anteprime e inoltri, emoji, menzioni, ripetizioni, inviti per adulti.
Funzioni coperte: SPEC §6.3-§6.10 (AMD-001, 004, 006, 007, 019, 020), SIC-042
"""

from __future__ import annotations

import re
from collections import OrderedDict

import discord

from cogs.automod._comune import (
    MAX_FINESTRA_SECONDI, MAX_MODIFICHE_UTENTE, MAX_MODIFICHE_SERVER, _modifiche, MAX_INVITI_IN_MEMORIA,
    _inviti_adulti,
)
from core import automod_file_service as file_service
from core.automod_advanced_logic import AutomodAdvancedConfig, MessageSignals, RateFilterConfig, extract_domains
from core.automod_file_logic import nomi_dai_link
from core.automod_link_fonti import testo_dei_link
from core.automod_rate_tracker import rate_tracker
from core.phishing_logic import server_per_adulti


# AMD-006/007: link e menzioni contati al massimo per questo numero in un messaggio
# (la coda in memoria di ogni utente non cresce oltre il tetto per messaggio).
MAX_EVENTI_PER_MESSAGGIO = 50

# Regex di riconoscimento emoji per §6.5 (anti-spam emoji): emoji
# custom di Discord (`<a?:nome:id>`) + un intervallo unicode ampio
# che copre la stragrande maggioranza delle emoji standard. Non usa
# la libreria `emoji` (non una dipendenza del progetto): un
# sotto-conteggio occasionale su emoji unicode rare è accettabile,
# le custom (le più usate per lo spam vero, tipo emoji server-specific
# ripetute) sono coperte al 100%.
_CUSTOM_EMOJI_RE = re.compile(r"<a?:\w+:\d+>")
_UNICODE_EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF]"
)

# AMD-001: ultimo testo e quante volte di fila, per (server, utente). Tetto in memoria.
MAX_TESTI_IN_MEMORIA = 20_000
_ultimi_testi: "OrderedDict[tuple[int, int], tuple[str, int]]" = OrderedDict()


def _conta_ripetuti(guild_id: int, user_id: int, testo: str) -> int:
    """Quante volte di fila (questa compresa) l'utente ha mandato lo stesso testo."""
    chiave = (guild_id, user_id)
    pulito = " ".join(testo.lower().split())
    if not pulito:
        _ultimi_testi.pop(chiave, None)
        return 1
    prima, volte = _ultimi_testi.get(chiave, ("", 0))
    volte = volte + 1 if prima == pulito else 1
    _ultimi_testi[chiave] = (pulito, volte)
    _ultimi_testi.move_to_end(chiave)
    while len(_ultimi_testi) > MAX_TESTI_IN_MEMORIA:
        _ultimi_testi.popitem(last=False)
    return volte


def _testo_embed(embeds) -> str:
    """Titolo, descrizione e campi degli embed, uniti (AMD-019)."""
    pezzi = []
    for embed in embeds or []:
        pezzi += [embed.title or "", embed.description or ""]
        pezzi += [f"{campo.name} {campo.value}" for campo in embed.fields]
    return "\n".join(p for p in pezzi if p)


def _testo_da_controllare(message: discord.Message, config: AutomodAdvancedConfig) -> tuple[str, str]:
    """
    (testo, testo degli embed). Il testo comprende gli inoltri (AMD-020) se
    scelti; gli embed (AMD-019) restano a parte: valgono solo per i link.
    """
    pezzi = [message.content or ""]
    embed = [_testo_embed(message.embeds)] if config.controlla_embed else []
    if config.controlla_inoltrati:
        for snap in getattr(message, "message_snapshots", None) or []:
            pezzi.append(getattr(snap, "content", "") or "")
            if config.controlla_embed:
                embed.append(_testo_embed(getattr(snap, "embeds", None)))
    return "\n".join(p for p in pezzi if p), "\n".join(p for p in embed if p)


def _media_inoltrati(message: discord.Message) -> int:
    """Allegati ed embed dentro gli inoltri: un'immagine inoltrata conta come media (AMD-023)."""
    return sum(
        len(getattr(snap, "attachments", None) or []) + len(getattr(snap, "embeds", None) or [])
        for snap in getattr(message, "message_snapshots", None) or []
    )


def _modifica_da_controllare(guild_id: int, user_id: int) -> bool:
    adesso = discord.utils.utcnow()
    if _modifiche.record_and_count(guild_id, user_id, "modifiche", adesso, 60) > MAX_MODIFICHE_UTENTE:
        return False
    return _modifiche.record_and_count(guild_id, 0, "modifiche_server", adesso, 60) <= MAX_MODIFICHE_SERVER


async def _invito_per_adulti(bot, codice: str, guild_id: int) -> bool:
    """Chiede a Discord il server dell'invito (una volta per codice). Invito non valido o del server stesso: no."""
    if codice in _inviti_adulti:
        _inviti_adulti.move_to_end(codice)
        return _inviti_adulti[codice]
    try:
        invito = await bot.fetch_invite(codice, with_counts=False)
    except (discord.NotFound, discord.Forbidden):
        esito = False
    except discord.HTTPException:
        return False  # errore passeggero: non si ricorda
    else:
        server = getattr(invito, "guild", None)
        esito = (
            server is not None
            and getattr(server, "id", None) != guild_id
            and server_per_adulti(getattr(getattr(server, "nsfw_level", None), "name", ""), getattr(server, "name", ""))
        )
    _inviti_adulti[codice] = esito
    while len(_inviti_adulti) > MAX_INVITI_IN_MEMORIA:
        _inviti_adulti.popitem(last=False)
    return esito


def _count_emoji(content: str) -> int:
    return len(_CUSTOM_EMOJI_RE.findall(content)) + len(_UNICODE_EMOJI_RE.findall(content))


def _mention_count(message: discord.Message) -> int:
    # @everyone/@here contano come "molte menzioni insieme" per far
    # scattare comunque anti-mass-mention anche senza un numero
    # esplicito di utenti — scelta per inferenza, nessun dettaglio
    # più fine specificato.
    extra = 999 if message.mention_everyone else 0
    return len(message.mentions) + len(message.role_mentions) + extra


def _finestra(filtro: RateFilterConfig) -> int:
    """La finestra salvata per il filtro, tenuta tra 1 secondo e il massimo."""
    return max(1, min(filtro.window_seconds, MAX_FINESTRA_SECONDI))


def build_message_signals(
    message: discord.Message, config: AutomodAdvancedConfig, conta_nel_tempo: bool = True,
    solo_embed: bool = False,
) -> MessageSignals:
    """
    Estrae dal messaggio REALE tutto quello che serve alla logica
    pura (core/automod/automod_advanced_logic.py) — i conteggi "nel tempo"
    (rate) passano dal tracker in memoria, mai persistiti (vedi
    core/automod/automod_rate_tracker.py). Ogni conteggio usa la finestra in
    secondi salvata dall'admin per quel filtro.

    `solo_embed`: modifica che aggiunge solo embed (anteprima di un link
    arrivata dopo): si guarda solo il testo degli embed.
    """
    now = discord.utils.utcnow()
    guild_id = message.guild.id
    user_id = message.author.id
    testo, testo_embed = _testo_da_controllare(message, config)
    if solo_embed:
        return MessageSignals(content="", testo_embed=testo_embed, testo_link=testo_dei_link(message), channel_id=message.channel.id)
    nomi_allegati = (
        *(file_service.nome_di(a) for a in file_service.allegati_del_messaggio(message)),
        *nomi_dai_link(f"{testo}\n{testo_dei_link(message)}"),
    )

    if not conta_nel_tempo:
        # Messaggio modificato (AMD-021): vale per il testo, non ai conteggi
        # nel tempo. Una modifica non è un messaggio in più.
        return MessageSignals(
            content=testo,
            testo_embed=testo_embed,
            testo_link=testo_dei_link(message),
            media_inoltrati=_media_inoltrati(message),
            mention_count=_mention_count(message),
            emoji_count=_count_emoji(message.content or ""),
            attachment_count=len(message.attachments),
            sticker_count=len(message.stickers),
            recent_message_count=0,
            recent_attachment_count=0,
            recent_sticker_count=0,
            nomi_allegati=nomi_allegati,
            channel_id=message.channel.id,
        )

    recent_messages = rate_tracker.record_and_count(
        guild_id, user_id, "messages", now, window_seconds=_finestra(config.anti_spam_messages)
    )
    recent_attachments = 0
    if message.attachments:
        recent_attachments = rate_tracker.record_and_count(
            guild_id, user_id, "attachments", now,
            window_seconds=_finestra(config.anti_attachment_spam),
        )
    recent_stickers = 0
    if message.stickers:
        recent_stickers = rate_tracker.record_and_count(
            guild_id, user_id, "stickers", now,
            window_seconds=_finestra(config.anti_spam_sticker),
        )

    ripetuti = _conta_ripetuti(guild_id, user_id, message.content or "") if config.max_ripetuti else 1
    recent_links = 0
    if config.link_nel_tempo.enabled:
        for _ in extract_domains(f"{testo}\n{testo_embed}")[:MAX_EVENTI_PER_MESSAGGIO]:  # tetto come per le menzioni
            recent_links = rate_tracker.record_and_count(
                guild_id, user_id, "links", now, window_seconds=_finestra(config.link_nel_tempo)
            )
    menzioni = _mention_count(message)
    recent_mentions = 0
    if config.menzioni_nel_tempo.enabled:
        for _ in range(min(menzioni, MAX_EVENTI_PER_MESSAGGIO)):  # @everyone vale 999: tetto al conteggio
            recent_mentions = rate_tracker.record_and_count(
                guild_id, user_id, "mentions", now, window_seconds=_finestra(config.menzioni_nel_tempo)
            )

    return MessageSignals(
        content=testo,
        testo_embed=testo_embed,
        testo_link=testo_dei_link(message),
        media_inoltrati=_media_inoltrati(message),
        mention_count=menzioni,
        emoji_count=_count_emoji(message.content or ""),
        attachment_count=len(message.attachments),
        sticker_count=len(message.stickers),
        recent_message_count=recent_messages,
        recent_attachment_count=recent_attachments,
        recent_sticker_count=recent_stickers,
        ripetuti=ripetuti,
        recent_link_count=recent_links,
        recent_mention_count=recent_mentions,
        nomi_allegati=nomi_allegati,
        channel_id=message.channel.id,
    )
