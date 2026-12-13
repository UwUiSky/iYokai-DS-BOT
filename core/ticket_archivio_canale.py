"""
core/ticket_archivio_canale.py
==============================
L'archivio dei transcript in un canale scelto dal server (TKT-073, D66): alla chiusura del ticket la copia del transcript
(gli stessi file del log) va nel canale di archivio. Qui il controllo del canale scelto (testo, il bot ci vede e scrive e
allega file) e l'invio, senza menzioni e file per file: un file troppo grande o un errore di Discord non fermano gli altri
né la chiusura del ticket. L'archivio interno cifrato resta in `core/ticket_trascrizioni_servizio.py`; Google Drive è solo
un disegno (`revisione/02-piano/TKT-073_google_drive.md`), niente chiavi nel codice.
Funzioni coperte: SPEC §13.22 (TKT-073)
Dipende da: core/repositories/ticket_trascrizioni_repo.py
"""

from __future__ import annotations

import io
import logging

import discord

from core.repositories.ticket_trascrizioni_repo import ticket_trascrizioni_repo as repo

logger = logging.getLogger("iyokai.ticket_archivio_canale")
MAX_FILE = 50  # tetto di sicurezza: un file per messaggio


def permessi_mancanti(canale, bot_member) -> list[str]:
    """I permessi che al bot mancano nel canale (vuota = va bene). Chiave = nome del permesso di Discord."""
    permessi = canale.permissions_for(bot_member)
    richiesti = ("view_channel", "send_messages", "attach_files")
    return [nome for nome in richiesti if not getattr(permessi, nome, False)]


def canale_valido(canale) -> bool:
    """Un canale di testo del server (anche un thread): non un forum, non una categoria, non un vocale."""
    return isinstance(canale, (discord.TextChannel, discord.Thread))


async def imposta(guild_id: int, canale_id: int | None) -> None:
    await repo.imposta_canale_archivio(guild_id, canale_id)


async def canale_scelto(guild_id: int) -> int | None:
    return (await repo.opzioni(guild_id)).canale_archivio_id


async def invia(guild: discord.Guild, ticket, file_pronti: list[tuple[str, bytes]], testo: str) -> int:
    """Manda i file nel canale di archivio del server. Quanti ne sono arrivati. Mai solleva."""
    inviati = 0
    try:
        canale_id = await canale_scelto(guild.id)
        if canale_id is None or not file_pronti:
            return 0
        canale = guild.get_channel_or_thread(canale_id)
        if canale is None or not canale_valido(canale):
            logger.info("Canale dell'archivio ticket %s del server %s non c'è più.", canale_id, guild.id)
            return 0
        if guild.me is not None and permessi_mancanti(canale, guild.me):
            logger.info("Canale dell'archivio ticket %s: al bot mancano dei permessi.", canale_id)
            return 0
        limite = int(getattr(guild, "filesize_limit", 0) or 0)
        for nome, contenuto in file_pronti[:MAX_FILE]:
            if limite and len(contenuto) > limite:
                logger.info("File dell'archivio ticket %s oltre il limite del server: saltato.", nome)
                continue
            try:
                await canale.send(
                    content=testo[:2000], file=discord.File(io.BytesIO(contenuto), filename=nome),
                    allowed_mentions=discord.AllowedMentions.none(),
                )
                inviati += 1
            except discord.HTTPException as exc:
                logger.warning("File dell'archivio ticket non inviato (%s): %s", nome, type(exc).__name__)
    except Exception:  # noqa: BLE001 - la chiusura del ticket va avanti
        logger.warning("Archivio del ticket %s in canale non riuscito.", getattr(ticket, "id", "?"), exc_info=True)
    return inviati
