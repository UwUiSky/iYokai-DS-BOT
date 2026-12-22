"""
core/automod/automod_file_service.py
====================================
Guarda tutti gli allegati di un messaggio (anche inoltrati) e i link al deposito di Discord: prima il nome, poi
solo se serve il contenuto, con tetti di byte e di scarichi per utente e per server. Ciò che non si può guardare
si dice allo staff, non si tace.
Funzioni coperte: SPEC §6 (file pericolosi); SICUREZZA.md §2 e §7
Dipende da: core/automod/automod_file_logic.py, core/log/allegati_cancello.py
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

import discord

from core import channel_router as router
from core import safe_http
from core.allegati_cancello import AllegatiSottoCarico, cancello, leggi_allegato
from core.allegati_tipo_logic import nome_pulito
from core.automod_file_logic import inizio_basta, motivo_byte, motivo_nome, nomi_dai_link
from core.automod_rate_tracker import AutomodRateTracker
from core.bounded_cache import BoundedCache
from core.i18n import lingua_risposta, t

logger = logging.getLogger("iyokai.automod")

MAX_BYTE = 8 * 1024 * 1024  # fin qui si legge il file intero
BYTE_INIZIO = 64 * 1024  # oltre, solo l'inizio dal link dell'allegato
FINESTRA_S = 60
MAX_SCARICHI_UTENTE = 30
MAX_SCARICHI_SERVER = 200
MAX_AVVISI_SERVER = 10  # avvisi «non analizzato» al minuto
MAX_RIGHE = 10

TROPPO_GRANDE, LIMITE, LETTURA = "troppo_grande", "limite", "lettura"

_scarichi = AutomodRateTracker()
_gia_detti: BoundedCache[tuple[int, str], bool] = BoundedCache(5000)


@dataclass
class EsitoFile:
    pericolosi: list[tuple[str, str]] = field(default_factory=list)  # (nome, motivo)
    non_analizzati: list[tuple[str, str]] = field(default_factory=list)  # (nome, perché)


def azzera() -> None:
    """Per i test."""
    global _scarichi
    _scarichi = AutomodRateTracker()
    _gia_detti.clear()


def allegati_del_messaggio(message) -> list:
    """Gli allegati scritti e quelli dentro i messaggi inoltrati."""
    fuori = list(getattr(message, "attachments", None) or [])
    for inoltro in getattr(message, "message_snapshots", None) or []:
        fuori += list(getattr(inoltro, "attachments", None) or [])
    return fuori


def nome_di(allegato) -> str:
    nome = getattr(allegato, "filename", "")
    return nome if isinstance(nome, str) else ""


def _puo_scaricare(message) -> bool:
    adesso = discord.utils.utcnow()
    guild_id = message.guild.id
    utente = _scarichi.record_and_count(guild_id, message.author.id, "file", adesso, FINESTRA_S)
    if utente > MAX_SCARICHI_UTENTE:
        return False
    return _scarichi.record_and_count(guild_id, 0, "file_server", adesso, FINESTRA_S) <= MAX_SCARICHI_SERVER


async def _leggi(allegato, grande: bool) -> bytes | None:
    """Il file intero, o il solo inizio se è grande. None se non si riesce a leggerlo."""
    if grande:
        url = getattr(allegato, "url", None)
        if not isinstance(url, str):
            return None
        async with cancello.posto(BYTE_INIZIO) as posto:  # stesso tetto di scarichi insieme di tutto il bot
            return await safe_http.safe_inizio(url, max_bytes=BYTE_INIZIO) if posto else None
    try:
        dati = await leggi_allegato(allegato)
    except (discord.HTTPException, AllegatiSottoCarico, AttributeError, TypeError):
        return None
    return dati if isinstance(dati, bytes) else None


async def _guarda(message, allegato, esito: EsitoFile) -> None:
    nome = nome_di(allegato)
    dimensione = getattr(allegato, "size", 0)
    grande = isinstance(dimensione, int) and dimensione > MAX_BYTE
    if not _puo_scaricare(message):
        esito.non_analizzati.append((nome, LIMITE))
        return
    dati = await _leggi(allegato, grande)
    if dati is None:
        esito.non_analizzati.append((nome, LETTURA))
        return
    motivo = motivo_byte(dati, nome)
    if motivo:
        esito.pericolosi.append((nome, motivo))
    elif grande and not inizio_basta(dati, nome):
        esito.non_analizzati.append((nome, TROPPO_GRANDE))


async def analizza(message, testo_link: str = "", scarica: bool = True) -> EsitoFile:
    """Nome di ogni allegato e di ogni link al deposito; il contenuto solo se nessun nome ha già deciso."""
    esito = EsitoFile()
    allegati = allegati_del_messaggio(message)
    nomi = [nome_di(a) for a in allegati]
    for nome in (*nomi, *nomi_dai_link(f"{message.content or ''}\n{testo_link}")):
        motivo = motivo_nome(nome)
        if motivo:
            esito.pericolosi.append((nome, motivo))
    if scarica and not esito.pericolosi:  # il messaggio si toglie comunque: niente scarichi inutili
        for allegato in allegati:
            await _guarda(message, allegato, esito)
    return esito


def righe(elenco, lingua: str, prefisso: str) -> str:
    """«`nome`: motivo», una per riga, con i nomi puliti e un tetto."""
    fuori = [f"`{nome_pulito(n)}`: {t(prefisso + motivo, lingua)}" for n, motivo in elenco[:MAX_RIGHE]]
    if len(elenco) > MAX_RIGHE:
        fuori.append(f"+{len(elenco) - MAX_RIGHE}")
    return "\n".join(fuori)[:1024]


async def segnala_non_analizzati(message, elenco: list[tuple[str, str]], canale_log_id: int | None) -> None:
    """Allo staff: quali file non sono stati guardati e perché. Una volta per file, con un tetto al minuto."""
    nuovi = [(n, p) for n, p in elenco if (message.id, n) not in _gia_detti]
    if not nuovi:
        return
    for nome, _ in nuovi:
        _gia_detti.set((message.id, nome), True)
    guild = message.guild
    if _scarichi.record_and_count(guild.id, 0, "avvisi", discord.utils.utcnow(), FINESTRA_S) > MAX_AVVISI_SERVER:
        return
    try:
        lingua = await lingua_risposta(guild.id, pubblica=True)
        canale = await router.destinazione(guild, router.TIPO_AUTOMOD, canale_log_id)
        if canale is None:
            return
        embed = discord.Embed(title=t("amfile_non_analizzati_titolo", lingua), color=discord.Color.gold())
        embed.description = f"<@{message.author.id}> · <#{message.channel.id}>"
        embed.add_field(name=t("amfile_campo_file", lingua), value=righe(nuovi, lingua, "amfile_na_"), inline=False)
        await canale.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
    except Exception:  # noqa: BLE001  # un avviso mancato non ferma l'AutoMod
        logger.warning("Avviso «file non analizzato» non mandato (server %s).", guild.id, exc_info=True)
