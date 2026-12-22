"""
cogs/logging/message_logs.py
============================
Log dei messaggi cancellati, modificati e cancellati in blocco, e degli
inviti Discord scritti nei messaggi. Scrive nella destinazione «messaggi»
del router (canale di testo o forum) e, per ogni evento, una riga nel log
eventi senza il testo. Serve il Message Content Intent; un messaggio
uscito dalla memoria di discord.py si segnala senza contenuto. I messaggi
cancellati restano in memoria un'ora per l'archivio di un canale, solo se
l'evento «messaggi cancellati» è acceso. Le immagini vere dei messaggi si copiano
senza aprirle (`core/log/allegati_sicuri.py`, D61): nel log del cancellato vanno i link di
download firmati e al massimo 3 anteprime PNG ricodificate, mai l'originale. Ogni altro
file (PDF, audio, video, Office, archivi) resta una scheda con nome, tipo, peso e impronta;
travestito, eseguibile o sconosciuto lascia solo un avviso (D74). Il TESTO dei messaggi dei canali registrati si salva solo
cifrato, 7 giorni, a lotti (LOG-029, D122: `core/log/log_testi_servizio.py`). Fa parte
del Logging Avanzato. Ogni evento si può spegnere (LOG-017).
Funzioni coperte: SPEC §8.16 (NF-02: LOG-001 cancellati, LOG-002 modificati, LOG-003 in blocco, LOG-004 allegati
ed embed), §8.18 (LOG-005, LOG-027, LOG-029), D61, D74 (#152, #160)
Dipende da: core/utilita/channel_router.py, core/repositories/log_ignora_repo.py,
core/repositories/log_eventi_repo.py
"""

from __future__ import annotations

import io
import logging

import discord
from discord.ext import commands

from cogs.logging.advanced_logs import logging_avanzato_attivo
from core import allegati_sicuri, log_testi_servizio
from core import channel_router as router
from core import log_personalizza
from core import log_webhook
from core.allegati_cancello import cancello
from core.config import config
from core.channel_router import SETTING_LOG_CHANNEL, TIPO_MESSAGGI
from core.database import db
from core.i18n import lingua_risposta, t, testo_guild
from core.message_log_logic import (
    cancellati_recenti,
    MessaggioArchiviato,
    da_ignorare,
    file_blocco,
    riepilogo_blocco,
    senza_accento_grave,
    testo_allegati,
    testo_embed,
)
from core.repositories.event_log_repo import event_log_repo
from core.phishing_logic import codici_invito
from core.repositories.log_eventi_repo import log_eventi_repo
from core.repositories.log_ignora_repo import log_ignora_repo
from core.testo_limiti import CAMPO_MAX, DESCRIZIONE_MAX, tronca
from core.giro_periodico import giro_periodico

logger = logging.getLogger("iyokai.logging.messaggi")

def archiviato(m: discord.Message) -> MessaggioArchiviato:
    allegati = testo_allegati([a.filename for a in m.attachments])
    return MessaggioArchiviato(
        message_id=m.id,
        author_id=m.author.id,
        author_nome=str(m.author),
        testo=m.content + (f" 📎 {allegati}" if allegati else ""),
        quando=m.created_at.strftime("%Y-%m-%d %H:%M:%S"),
    )


def _scartato(ignorati, canale, message: discord.Message | None, channel_id: int) -> bool:
    """Canale, utente, ruolo, prefisso ed espressione ignorati; messaggi dei bot."""
    if message is not None and message.author.bot:
        return True
    return da_ignorare(
        ignorati,
        channel_id=channel_id,
        author_id=message.author.id if message is not None else None,
        testo=message.content if message is not None else None,
        category_id=getattr(canale, "category_id", None),
        thread_parent_id=getattr(canale, "parent_id", None),
        ruoli_autore=[r.id for r in getattr(message.author, "roles", [])] if message is not None else (),
    )


EMBED_TOTALE_SICURO = 5900
MAX_ANTEPRIME_LOG = 3
MAX_BYTE_ANTEPRIME_LOG = 8 * 1024 * 1024  # LIM-55: un invio non supera i 10 MiB


async def copie_per_il_log(guild_id: int, message_id: int) -> tuple[str, list[discord.File]]:
    """
    D61/D62: le copie salvate di un messaggio per il log: elenco con link firmati (se il sotto-dominio e'
    configurato) e al massimo 3 anteprime PNG ricodificate. Mai l'originale nel canale. Non solleva.
    """
    try:
        copie = await allegati_sicuri.del_messaggio(guild_id, message_id)
    except Exception:  # noqa: BLE001 - il log del messaggio esce comunque
        logger.warning("Copie degli allegati non lette", exc_info=True)
        return "", []
    righe, file, peso = [], [], 0
    for c in copie:
        nome = senza_accento_grave(c.nome_file)
        if c.stato == allegati_sicuri.STATO_BLOCCATA:
            righe.append(await testo_guild(guild_id, "allegato_riga_bloccata", nome=nome))
            continue
        if c.stato == allegati_sicuri.STATO_RIFIUTATA:  # D74: travestito, eseguibile o sconosciuto
            righe.append(await testo_guild(guild_id, "allegato_riga_avviso", nome=nome, motivi=c.tipo))
            continue
        if c.stato == allegati_sicuri.STATO_SCHEDA:  # D74: nessun file, solo la scheda
            righe.append(await testo_guild(
                guild_id, "allegato_riga_scheda", nome=nome, tipo=c.tipo, kib=c.dimensione // 1024, sha=c.sha256[:12] or "n/d",
            ))
            continue
        link = allegati_sicuri.url_download(config.WEB_ALLEGATI_PUBLIC_URL, config.WEB_PANEL_SECRET_KEY, c.id)
        righe.append(f"`{nome}` ({c.dimensione // 1024} KiB)" + (f" [scarica]({link})" if link else ""))
        if c.anteprima and len(file) < MAX_ANTEPRIME_LOG:
            letta = await allegati_sicuri.leggi(c.id, anteprima=True)
            if letta is not None and peso + len(letta[1]) <= MAX_BYTE_ANTEPRIME_LOG:
                peso += len(letta[1])
                file.append(discord.File(io.BytesIO(letta[1]), filename=f"anteprima-{c.id}.png"))
    return "\n".join(righe), file


class MessageLogsCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._pulizia = giro_periodico(hours=1)(self._giro_pulizia)
        self._scrittura = giro_periodico(seconds=15)(self._giro_scrittura)

    async def cog_load(self) -> None:
        self._pulizia.start()
        self._scrittura.start()

    async def cog_unload(self) -> None:
        self._pulizia.cancel()
        self._scrittura.cancel()
        await self._giro_scrittura()  # LOG-029: il lotto in attesa non si perde

    async def _giro_scrittura(self) -> None:
        """LOG-029 (D122): il testo cifrato si scrive a lotti, mai uno per messaggio."""
        try:
            await log_testi_servizio.coda.svuota()
        except Exception:  # noqa: BLE001
            logger.warning("Scrittura del testo dei messaggi non riuscita", exc_info=True)

    async def _testo_acceso(self, guild_id: int) -> bool:
        """Il server registra i messaggi (log avanzato e almeno uno tra cancellati e modificati) e c'è la chiave."""
        if not log_testi_servizio.attivo() or not await logging_avanzato_attivo(guild_id, self.bot):
            return False
        return await log_eventi_repo.evento_acceso(guild_id, "message_delete") or await log_eventi_repo.evento_acceso(guild_id, "message_edit")

    @commands.Cog.listener("on_message")
    async def salva_testo(self, message: discord.Message) -> None:
        """LOG-029 (D122): il testo di ogni messaggio dei canali registrati, cifrato, in coda per la scrittura a lotti."""
        guild = message.guild
        if guild is None or message.author.bot or not (message.content or message.attachments):
            return
        try:
            if not await self._testo_acceso(guild.id):
                return
            if _scartato(await log_ignora_repo.carica(guild.id), message.channel, message, message.channel.id):
                return
            log_testi_servizio.coda.accoda(
                guild.id, message.channel.id, message.id, message.author.id, "creato", message.content, message.attachments,
            )
        except Exception:  # noqa: BLE001 - il testo dei log non deve mai rompere altro
            logger.warning("Testo del messaggio non accodato", exc_info=True)

    async def _giro_pulizia(self) -> None:
        try:
            tolti = await allegati_sicuri.pulisci()
            if tolti:
                logger.info("Copie degli allegati: %d file tolti", tolti)
            potate = await log_testi_servizio.pota()  # LOG-029: tetto per server
            if potate:
                logger.info("Testo dei messaggi: %d righe oltre il tetto del server tolte", potate)
        except Exception:  # noqa: BLE001
            logger.warning("Pulizia delle copie degli allegati non riuscita", exc_info=True)

    @commands.Cog.listener("on_message")
    async def copia_allegati(self, message: discord.Message) -> None:
        """D61, D74: ogni allegato passa dalla decisione unica; solo le immagini vere si copiano, il resto e' una scheda."""
        guild = message.guild
        if guild is None or message.author.bot or not message.attachments:
            return
        scelti = message.attachments[: allegati_sicuri.MAX_PER_MESSAGGIO]
        try:
            if not await logging_avanzato_attivo(guild.id, self.bot):
                return
            if not await log_eventi_repo.evento_acceso(guild.id, "message_delete"):
                return
            ignorati = await log_ignora_repo.carica(guild.id)
            if _scartato(ignorati, message.channel, message, message.channel.id):
                return
            for a in scelti:
                if a.size > allegati_sicuri.MAX_BYTE:  # troppo grande da scaricare: solo scheda dal nome
                    await allegati_sicuri.salva_senza_byte(
                        guild.id, message.channel.id, message.id, message.author.id, "log_messaggi", a.filename,
                        a.content_type, a.size,
                    )
                    continue
                # Blocco B: il posto si chiede PRIMA di scaricare. Senza posto (raid, coda della sandbox piena)
                # non si scarica nulla: resta la scheda con nome, tipo e peso.
                async with cancello.posto(a.size or 0) as posto:
                    if not posto:
                        await allegati_sicuri.salva_senza_byte(
                            guild.id, message.channel.id, message.id, message.author.id, "log_messaggi", a.filename,
                            a.content_type, a.size or 0,
                        )
                        continue
                    await allegati_sicuri.salva(
                        guild.id, message.channel.id, message.id, message.author.id, "log_messaggi", a.filename,
                        await a.read(), content_type=a.content_type,
                    )
        except Exception:  # noqa: BLE001 - il log delle copie non deve mai rompere altro
            logger.warning("Copia degli allegati non riuscita", exc_info=True)

    async def _scrivi(self, guild: discord.Guild, evento: str, autore=None, **contenuto) -> None:
        if not await log_eventi_repo.evento_acceso(guild.id, evento):
            return
        predefinito = await db.get_guild_setting(guild.id, SETTING_LOG_CHANNEL)
        dest = await router.destinazione(guild, TIPO_MESSAGGI, predefinito)
        if dest is None:
            return
        dest, tipo_invio = await log_personalizza.personalizza(guild, TIPO_MESSAGGI, evento, dest, contenuto.get("embed"))  # LOG-016, LOG-026
        # D74: modificato e cancellato escono col nome dell'utente (se acceso); con file o bottoni, come sempre.
        if autore is not None and set(contenuto) == {"embed"} and await log_webhook.invia_a_nome_utente(dest, contenuto["embed"], autore):
            return
        await router.invia_a(dest, guild, tipo_invio, **contenuto)

    @commands.Cog.listener()
    async def on_raw_message_delete(self, payload: discord.RawMessageDeleteEvent) -> None:
        if payload.guild_id is None:
            return
        if not await logging_avanzato_attivo(payload.guild_id, self.bot):
            return
        guild = self.bot.get_guild(payload.guild_id)
        if guild is None:
            return
        messaggio = payload.cached_message
        if messaggio is not None and messaggio.author.bot:
            return
        canale = guild.get_channel_or_thread(payload.channel_id)
        ignorati = await log_ignora_repo.carica(guild.id)
        if _scartato(ignorati, canale, messaggio, payload.channel_id):
            return

        # LOG-027: in memoria solo se l'evento è acceso (spento = il server non li vuole).
        if messaggio is not None and await log_eventi_repo.evento_acceso(guild.id, "message_delete"):
            cancellati_recenti.aggiungi(payload.channel_id, archiviato(messaggio))
        if messaggio is not None and await self._testo_acceso(guild.id):  # LOG-029: il testo dell'ultima versione, cifrato
            log_testi_servizio.coda.accoda(
                guild.id, payload.channel_id, messaggio.id, messaggio.author.id, "cancellato", messaggio.content, messaggio.attachments,
            )
        await event_log_repo.log_event(
            guild.id,
            "message_delete",
            actor_id=None,
            target_user_id=messaggio.author.id if messaggio else None,
            channel_id=payload.channel_id,
            details={"message_id": payload.message_id, "in_memoria": messaggio is not None},
        )
        lingua = await lingua_risposta(guild.id, pubblica=True)  # il log lo leggono tutti: lingua del server
        embed = discord.Embed(
            title=t("log_msg_titolo_cancellato", lingua),
            color=discord.Color.red(),
            timestamp=discord.utils.utcnow(),
        )
        embed.add_field(name=t("log_msg_campo_canale", lingua), value=f"<#{payload.channel_id}>", inline=True)
        if messaggio is None:
            embed.description = t("log_msg_contenuto_non_disponibile", lingua)
            embed.add_field(name=t("log_msg_campo_id_messaggio", lingua), value=str(payload.message_id), inline=True)
        else:
            embed.description = (
                tronca(senza_accento_grave(messaggio.content), DESCRIZIONE_MAX) or t("log_msg_senza_testo", lingua)
            )
            embed.add_field(
                name=t("log_msg_campo_autore", lingua), value=f"{messaggio.author.mention} ({messaggio.author.id})", inline=True
            )
            allegati = testo_allegati([a.filename for a in messaggio.attachments])
            if allegati:
                embed.add_field(name=t("log_msg_campo_allegati", lingua), value=allegati, inline=False)
            testo_degli_embed = testo_embed((e.title, e.description) for e in messaggio.embeds)  # LOG-004
            if testo_degli_embed:
                embed.add_field(name=t("log_msg_campo_embed", lingua), value=testo_degli_embed, inline=False)
        testo_copie, anteprime = await copie_per_il_log(guild.id, payload.message_id)
        contenuto: dict = {"embed": embed}
        if testo_copie:
            embed.add_field(name=t("log_msg_campo_copie", lingua), value=tronca(testo_copie, CAMPO_MAX), inline=False)
        if anteprime:
            embed.set_image(url=f"attachment://{anteprime[0].filename}")
            contenuto["files"] = anteprime
        eccesso = len(embed) - EMBED_TOTALE_SICURO  # un embed di Discord non supera 6000 caratteri in tutto
        if eccesso > 0 and embed.description:
            embed.description = tronca(embed.description, max(len(embed.description) - eccesso, 1))
        await self._scrivi(guild, "message_delete", autore=messaggio.author if messaggio is not None else None, **contenuto)

    @commands.Cog.listener()
    async def on_raw_bulk_message_delete(self, payload: discord.RawBulkMessageDeleteEvent) -> None:
        if payload.guild_id is None:
            return
        if not await logging_avanzato_attivo(payload.guild_id, self.bot):
            return
        guild = self.bot.get_guild(payload.guild_id)
        if guild is None:
            return
        canale = guild.get_channel_or_thread(payload.channel_id)
        ignorati = await log_ignora_repo.carica(guild.id)
        if _scartato(ignorati, canale, None, payload.channel_id):
            return

        totale = len(payload.message_ids)
        archiviati = [
            archiviato(m) for m in payload.cached_messages if not _scartato(ignorati, canale, m, payload.channel_id)
        ]
        if await log_eventi_repo.evento_acceso(guild.id, "message_bulk_delete"):
            for m in archiviati:
                cancellati_recenti.aggiungi(payload.channel_id, m)
        await event_log_repo.log_event(
            guild.id,
            "message_bulk_delete",
            channel_id=payload.channel_id,
            details={"totale": totale, "in_memoria": len(archiviati)},
        )
        lingua = await lingua_risposta(guild.id, pubblica=True)
        embed = discord.Embed(
            title=t("log_msg_titolo_blocco", lingua),
            description=riepilogo_blocco(totale, len(payload.cached_messages), payload.channel_id, lingua),
            color=discord.Color.dark_red(),
            timestamp=discord.utils.utcnow(),
        )
        contenuto: dict = {"embed": embed}
        if archiviati:
            dati = file_blocco(archiviati, totale - len(archiviati), lingua)
            contenuto["file"] = discord.File(io.BytesIO(dati), filename="messaggi_cancellati.txt")
        await self._scrivi(guild, "message_bulk_delete", **contenuto)

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message) -> None:
        if after.guild is None or after.author.bot or before.content == after.content:
            return
        if not await logging_avanzato_attivo(after.guild.id, self.bot):
            return
        ignorati = await log_ignora_repo.carica(after.guild.id)
        # Il campo "Prima" mostra il testo vecchio: se è lui a dover restare fuori dal log, la modifica non si scrive.
        if _scartato(ignorati, after.channel, after, after.channel.id) or _scartato(
            ignorati, after.channel, before, after.channel.id
        ):
            return

        if await self._testo_acceso(after.guild.id):  # LOG-029: il testo nuovo, cifrato
            log_testi_servizio.coda.accoda(
                after.guild.id, after.channel.id, after.id, after.author.id, "modificato", after.content, after.attachments,
            )
        await event_log_repo.log_event(
            after.guild.id,
            "message_edit",
            target_user_id=after.author.id,
            channel_id=after.channel.id,
            details={"message_id": after.id},
        )
        lingua = await lingua_risposta(after.guild.id, pubblica=True)
        embed = discord.Embed(
            title=t("log_msg_titolo_modificato", lingua),
            description=t("log_msg_vai_al_messaggio", lingua, url=after.jump_url),
            color=discord.Color.blurple(),
            timestamp=discord.utils.utcnow(),
        )
        embed.add_field(name=t("log_msg_campo_autore", lingua), value=f"{after.author.mention} ({after.author.id})", inline=True)
        embed.add_field(name=t("log_msg_campo_canale", lingua), value=f"<#{after.channel.id}>", inline=True)
        embed.add_field(
            name=t("log_msg_campo_prima", lingua), value=tronca(senza_accento_grave(before.content), CAMPO_MAX) or t("log_msg_vuoto", lingua), inline=False
        )
        embed.add_field(
            name=t("log_msg_campo_dopo", lingua), value=tronca(senza_accento_grave(after.content), CAMPO_MAX) or t("log_msg_vuoto", lingua), inline=False
        )
        await self._scrivi(after.guild, "message_edit", autore=after.author, embed=embed)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        """LOG-005: inviti Discord scritti in un messaggio."""
        if message.guild is None or message.author.bot:
            return
        codici = codici_invito(message.content)
        if not codici:
            return
        if not await logging_avanzato_attivo(message.guild.id, self.bot):
            return
        ignorati = await log_ignora_repo.carica(message.guild.id)
        if _scartato(ignorati, message.channel, message, message.channel.id):
            return
        await event_log_repo.log_event(
            message.guild.id,
            "invite_posted",
            target_user_id=message.author.id,
            channel_id=message.channel.id,
            details={"message_id": message.id, "codici": list(codici)},
        )
        lingua = await lingua_risposta(message.guild.id, pubblica=True)
        embed = discord.Embed(
            title=t("log_msg_titolo_invito", lingua),
            description=t("log_msg_vai_al_messaggio", lingua, url=message.jump_url),
            color=discord.Color.blurple(),
            timestamp=discord.utils.utcnow(),
        )
        embed.add_field(name=t("log_msg_campo_autore", lingua), value=f"{message.author.mention} ({message.author.id})", inline=True)
        embed.add_field(name=t("log_msg_campo_canale", lingua), value=f"<#{message.channel.id}>", inline=True)
        embed.add_field(
            name=t("log_msg_campo_inviti", lingua), value=tronca(" ".join(f"`discord.gg/{c}`" for c in codici), CAMPO_MAX), inline=False
        )
        await self._scrivi(message.guild, "invite_posted", embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(MessageLogsCog(bot))
