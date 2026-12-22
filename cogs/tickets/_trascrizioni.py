"""
cogs/tickets/_trascrizioni.py
=============================
Trascrizione di un ticket: lettura dei messaggi, allegati, consegna, copie.
Funzioni coperte: SPEC §13
"""

# NF-13 (#84): pannelli multipli con modulo di domande, chiusura automatica
# per inattività (scheduler, azione `ticket_autoclose`) e voto a stelle in DM.
# Le regole pure stanno in core/ticket/ticket_form_logic.py, i dati in
# core/repositories/ticket_form_repo.py. I bottoni dei pannelli e del voto sono
# DynamicItem: rispondono anche dopo un riavvio (bot.add_dynamic_items in setup).

from __future__ import annotations

import asyncio
import io

import discord

from core.command_groups import comando_di_gruppo
from core.database import db
from core.allegati_tipo_logic import nome_pulito
from core.i18n import lingua_risposta, t, testo_guild, testo_per
from core.ticket_opzioni_logic import Opzioni
from core.ticket_logic import (
    avviso_message_content,
    build_transcript_text,
    format_transcript_line,
    split_text_by_size,
)
from core import ticket_transcript_logic as tr_logic
from core import ticket_archivio_canale as archivio_canale
from core import ticket_archivio_drive as archivio_drive
from core import ticket_trascrizioni_servizio as trascrizioni
from core import allegati_sicuri
from core.ticket_transcript_logic import AllegatoT
from cogs.logging.basic_logs import SETTING_LOG_CHANNEL
from core import channel_router as router
from core.channel_router import TIPO_EVENTI
from cogs.tickets._comune import _opzioni_pannello, logger

# Un file allegato deve restare sotto i 10 MiB (LIM-55). Ci fermiamo a
# 8 per lasciare margine al resto della richiesta.
MAX_TRANSCRIPT_FILE_BYTES = 8 * 1024 * 1024
# Un ticket enorme (decine di migliaia di messaggi) porterebbe il processo in OOM: si leggono al massimo
# questi messaggi, i più vecchi per primi, e il transcript dice che è troncato.
TETTO_MESSAGGI_TRANSCRIPT = 10_000
MAX_COPIE_TRANSCRIPT = 30  # allegati conservati 30 giorni per ogni transcript (D74); gli altri restano nome e peso


async def _avvisa_drive_rifiutato(guild) -> None:
    """TKT-073: Google ha rifiutato il collegamento a Drive, l'archivio si è spento: lo staff lo sa (una volta sola), nel log dei ticket.
    Mai il token. Non solleva."""
    try:
        predefinito = await db.get_guild_setting(guild.id, SETTING_LOG_CHANNEL)
        destinazione = await router.destinazione(guild, router.TIPO_TICKET, predefinito)
        if destinazione is None:
            return
        embed = discord.Embed(
            title=await testo_guild(guild, "tickets_drive_rifiutato_titolo"), description=await testo_guild(guild, "tickets_drive_rifiutato"),
            color=discord.Color.orange(),
        )
        await router.invia_a(destinazione, guild, router.TIPO_TICKET, embed=embed, allowed_mentions=discord.AllowedMentions.none())
    except Exception:  # noqa: BLE001
        logger.warning("Avviso di Google Drive rifiutato non inviato (server %s).", getattr(guild, "id", None), exc_info=True)


class Trascrizioni:
    """Copia dei messaggi di un ticket: file, allegati, archivio."""

    @comando_di_gruppo("ticket", nome="transcript", descrizione="Ricevi il transcript senza chiudere il ticket.")
    async def transcript(self, interaction: discord.Interaction) -> None:
        ticket = await self._get_ticket_for_staff_or_reply(interaction)
        if ticket is None:
            return
        await interaction.response.defer(ephemeral=True)
        try:
            file_pronti = await self._file_transcript(interaction.guild, interaction.channel, ticket)
        except discord.HTTPException:
            await interaction.followup.send(
                await testo_per(interaction, "tickets_non_riesco_leggere_messaggi_del"), ephemeral=True
            )
            return
        for nome_file, contenuto in file_pronti:
            await interaction.followup.send(
                file=discord.File(io.BytesIO(contenuto), filename=nome_file), ephemeral=True
            )

    async def _build_transcript_text(self, channel: discord.TextChannel, ticket) -> str:
        """
        SPEC.md §13.10: legge la history del canale e la trasforma in
        testo semplice tramite le funzioni pure di core/ticket/ticket_logic.py.
        Senza l'intent Message Content Discord consegna i messaggi
        vuoti (BUG-5): in quel caso l'intestazione lo dice.
        """
        messaggi = await self._leggi_messaggi(channel)
        lingua = await lingua_risposta(getattr(getattr(channel, "guild", None), "id", None), pubblica=True)
        return await asyncio.to_thread(self._testo_da_messaggi, ticket, messaggi, lingua)

    @staticmethod
    async def _leggi_messaggi(channel) -> list:
        """La history del ticket, UNA sola lettura, dai più vecchi e con un tetto (TETTO_MESSAGGI_TRANSCRIPT)."""
        return [m async for m in channel.history(limit=TETTO_MESSAGGI_TRANSCRIPT, oldest_first=True)]

    def _testo_da_messaggi(self, ticket, messaggi, lingua: str = "it") -> str:
        """Il transcript in testo, scritto nella lingua del server (`lingua`)."""
        nd = t("ticket_tr_nd", lingua)
        header = [
            t("ticket_tr_titolo", lingua, numero=f"{ticket.ticket_number:04d}"),
            t("ticket_tr_aperto_da_il", lingua, utente=ticket.user_id, data=ticket.created_at.isoformat()),
            f"{t('ticket_tr_l_categoria', lingua)}: {ticket.category_label or nd}",
            f"{t('ticket_tr_l_priorita', lingua)}: {ticket.priority}",
            f"{t('ticket_tr_l_preso_da', lingua)}: {ticket.claimed_by or t('ticket_opz_nessuno', lingua)}",
        ]
        if ticket.close_reason:
            header.append(f"{t('ticket_tr_l_motivo_chiusura', lingua)}: {ticket.close_reason}")
        if not self.bot.intents.message_content:
            header.append(avviso_message_content(lingua))
        if len(messaggi) >= TETTO_MESSAGGI_TRANSCRIPT:
            header.append(t("ticket_tr_troncato", lingua, n=TETTO_MESSAGGI_TRANSCRIPT))
        righe = []
        for messaggio in messaggi:
            righe.append(
                format_transcript_line(
                    messaggio.created_at.strftime("%Y-%m-%d %H:%M"),
                    str(messaggio.author),
                    messaggio.content,
                    [allegato.filename for allegato in messaggio.attachments],
                    lingua,
                )
            )
        return build_transcript_text(header, righe, lingua)

    @staticmethod
    def _transcript_files(testo: str, ticket_number: int) -> list[tuple[str, bytes]]:
        """
        (nome, contenuto) dei file del transcript: uno solo di norma,
        più d'uno se il testo supera il limite di peso (LIM-55).
        """
        base = f"ticket-{ticket_number:04d}-transcript"
        parti = split_text_by_size(testo, MAX_TRANSCRIPT_FILE_BYTES)
        if len(parti) == 1:
            return [(f"{base}.txt", parti[0].encode("utf-8"))]
        return [
            (f"{base}-parte-{numero}-di-{len(parti)}.txt", parte.encode("utf-8"))
            for numero, parte in enumerate(parti, start=1)
        ]

    async def _allegati_trascritti(self, guild: discord.Guild, messaggio, conteggio: list[int]) -> tuple[AllegatoT, ...]:
        """
        TKT-070/074: nome, peso e impronta di ogni allegato. Ogni allegato passa da `core/allegati_sicuri` (D74):
        la copia sicura resta 30 giorni come quelle dei log (stessa scadenza, stessa cancellazione `/privacy`) e
        nello ZIP va solo la copia ricodificata delle immagini pulite, mai l'originale.
        """
        risultato = []
        for indice, allegato in enumerate(messaggio.attachments):
            png, sha = b"", ""
            tipo = (getattr(allegato, "content_type", None) or "").lower()
            e_immagine = tipo.startswith("image/") or allegato.filename.lower().endswith(
                (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".ico", ".avif", ".heic", ".heif")
            )
            if len(conteggio) < 2:
                conteggio.append(0)
            if indice < allegati_sicuri.MAX_PER_MESSAGGIO and conteggio[1] < MAX_COPIE_TRANSCRIPT:
                conteggio[1] += 1
                copia = await allegati_sicuri.conserva(
                    allegato, guild.id, messaggio.channel.id, messaggio.id, getattr(messaggio.author, "id", 0),
                    allegati_sicuri.ORIGINE_TICKET,
                )
                if copia is not None and copia.sotto_carico:
                    # #69: il cancello dei download era pieno, il file non e' stato copiato: il transcript lo dice.
                    tipo = t("allegato_non_copiato_carico", await lingua_risposta(guild.id, pubblica=True))
                elif copia is not None:
                    sha = copia.sha256
                    if e_immagine and copia.con_file and conteggio[0] < tr_logic.MAX_IMMAGINI:
                        conteggio[0] += 1
                        letta = await allegati_sicuri.leggi(copia.id)
                        if letta is not None:
                            png = letta[1]
            risultato.append(AllegatoT(nome_pulito(allegato.filename), allegato.size or 0, sha, png, tipo[:80]))
        return tuple(risultato)

    async def _conserva_copie_canale(self, guild: discord.Guild, channel, messaggi: list) -> None:
        """Transcript solo testo: gli allegati si conservano comunque 30 giorni (D74). Non ferma mai la chiusura."""
        fatte = 0
        try:
            for m in messaggi:
                for indice, allegato in enumerate(m.attachments):
                    if indice >= allegati_sicuri.MAX_PER_MESSAGGIO or fatte >= MAX_COPIE_TRANSCRIPT:
                        break
                    fatte += 1
                    await allegati_sicuri.conserva(
                        allegato, guild.id, channel.id, m.id, getattr(m.author, "id", 0), allegati_sicuri.ORIGINE_TICKET
                    )
        except Exception:  # noqa: BLE001
            logger.warning("Copie degli allegati del ticket %s non conservate.", channel.id, exc_info=True)

    async def _file_transcript(
        self, guild: discord.Guild, channel, ticket, parti_out: list[str] | None = None
    ) -> list[tuple[str, bytes]]:
        """
        I file del transcript secondo il pannello (TKT-071): testo, HTML o entrambi, più lo ZIP delle immagini
        controllate (TKT-074). Con le opzioni di base è identico al transcript testuale di sempre.
        TKT-072: se `parti_out` è una lista, ci finiscono le pagine HTML (anche se il pannello non vuole il file),
        da conservare cifrate per lo staff.
        """
        opzioni = await _opzioni_pannello(ticket.panel_id)
        formato = tr_logic.formato_valido(opzioni.transcript_formato)
        messaggi = await self._leggi_messaggi(channel)  # una sola lettura per tutti i formati
        lingua = await lingua_risposta(guild.id, pubblica=True)  # il transcript è scritto nella lingua del server
        if formato == "testo" and not opzioni.allegati_zip and parti_out is None:
            await self._conserva_copie_canale(guild, channel, messaggi)
            testo = await asyncio.to_thread(self._testo_da_messaggi, ticket, messaggi, lingua)
            return await asyncio.to_thread(self._transcript_files, testo, ticket.ticket_number)
        base = f"ticket-{ticket.ticket_number:04d}"
        file_pronti: list[tuple[str, bytes]] = []
        if formato in ("testo", "entrambi"):
            testo = await asyncio.to_thread(self._testo_da_messaggi, ticket, messaggi, lingua)
            file_pronti += await asyncio.to_thread(self._transcript_files, testo, ticket.ticket_number)
        conteggio = [0]
        convertiti = []
        tutti: list[AllegatoT] = []
        for m in messaggi:
            allegati = await self._allegati_trascritti(guild, m, conteggio)
            tutti += allegati
            testo = m.content or ""
            for e in getattr(m, "embeds", None) or []:
                testo += "\n" + "\n".join(x for x in (getattr(e, "title", None), getattr(e, "description", None)) if x)
            convertiti.append(tr_logic.MessaggioT(
                tr_logic.ora_completa(m.created_at), tr_logic.nome_autore(str(m.author)), testo.strip(), allegati,
                bool(getattr(m.author, "bot", False)),
            ))
        if formato in ("html", "entrambi") or parti_out is not None:
            riga = lambda k, v: (k, str(v))  # noqa: E731
            testata = tr_logic.IntestazioneT(
                ticket.ticket_number,
                tuple(riga(k, v) for k, v in (
                    (t("ticket_tr_l_aperto_da", lingua), ticket.user_id),
                    (t("ticket_tr_l_aperto_il", lingua), ticket.created_at.isoformat()),
                    (t("ticket_tr_l_categoria", lingua), ticket.category_label or t("ticket_tr_nd", lingua)),
                    (t("ticket_tr_l_priorita", lingua), ticket.priority),
                    (t("ticket_tr_l_preso_da", lingua), ticket.claimed_by or t("ticket_opz_nessuno", lingua)),
                ) + (((t("ticket_tr_l_motivo_chiusura", lingua), ticket.close_reason),) if ticket.close_reason else ())),
                None if self.bot.intents.message_content else avviso_message_content(lingua),
            )
            parti = await asyncio.to_thread(tr_logic.html_in_parti, testata, convertiti, tr_logic.MAX_BYTE_FILE, lingua)  # fuori dal ciclo principale
            if parti_out is not None:
                parti_out.extend(parti)
            for numero, pagina in enumerate(parti, start=1):
                if formato not in ("html", "entrambi"):
                    break
                nome = f"{base}-transcript.html" if len(parti) == 1 else f"{base}-transcript-parte-{numero}-di-{len(parti)}.html"
                file_pronti.append((nome, pagina.encode("utf-8")))
        if opzioni.allegati_zip:
            archivio = await asyncio.to_thread(tr_logic.zip_allegati, tutti, lingua)
            if archivio:
                file_pronti.append((f"{base}-allegati.zip", archivio))
        return file_pronti

    async def _deliver_transcript(
        self, guild: discord.Guild, channel: discord.TextChannel, ticket, *, dm: bool = True
    ) -> None:
        """SPEC.md §13.11: invio nel canale log configurato + DM all'utente (se il pannello lo vuole, TKT-075)."""
        conserva = await trascrizioni.attiva(guild.id)  # TKT-072: copia cifrata per lo staff nel pannello
        parti_html: list[str] | None = [] if conserva else None
        try:
            file_del_transcript = await self._file_transcript(guild, channel, ticket, parti_html)
        except discord.HTTPException:
            logger.warning("Impossibile leggere la history del ticket %s per il transcript", channel.id)
            return
        nota = ""
        if parti_html and await trascrizioni.conserva(guild.id, ticket, parti_html):
            nota = "\n" + await testo_guild(guild, "tickets_trascrizione_conservata")

        # Il canale dei log può essere un forum: il router lo gestisce (post nel forum).
        predefinito = await db.get_guild_setting(guild.id, SETTING_LOG_CHANNEL)
        destinazione = await router.destinazione(guild, TIPO_EVENTI, predefinito)
        if destinazione is not None:
            for nome_file, contenuto in file_del_transcript:
                await router.invia_a(
                    destinazione,
                    guild,
                    TIPO_EVENTI,
                    content=await testo_guild(guild, "ticket_tr_transcript_log", numero=f"{ticket.ticket_number:04d}") + nota,
                    file=discord.File(io.BytesIO(contenuto), filename=nome_file),
                )

        await archivio_canale.invia(  # TKT-073: la copia nel canale di archivio scelto dal server
            guild, ticket, file_del_transcript,
            await testo_guild(guild, "ticket_archivio_contenuto", numero=f"{(ticket.ticket_number or 0):04d}"),
        )

        try:  # TKT-073: la copia su Google Drive, se il server l'ha collegato (mai blocca la chiusura)
            await archivio_drive.invia(guild.id, ticket.ticket_number, file_del_transcript)
        except archivio_drive.DriveRifiutato:
            await _avvisa_drive_rifiutato(guild)
        except Exception:  # noqa: BLE001 - l'archivio esterno non deve togliere il DM della chiusura
            logger.warning("Archivio Drive del ticket %s non riuscito.", getattr(ticket, "id", "?"), exc_info=True)

        if not dm:
            return
        lingua = await lingua_risposta(guild.id, ticket.user_id)
        try:
            utente = guild.get_member(ticket.user_id) or await self.bot.fetch_user(ticket.user_id)
            for nome_file, contenuto in file_del_transcript:
                await utente.send(
                    content=t("tickets_ecco_il_transcript_del_tuo", lingua, numero=ticket.ticket_number),
                    file=discord.File(io.BytesIO(contenuto), filename=nome_file),
                )
        except discord.HTTPException:
            logger.info("Impossibile inviare il transcript in DM all'utente %s (DM chiusi?)", ticket.user_id)

    async def _transcript_senza_bloccare(
        self, guild: discord.Guild, channel: discord.TextChannel, ticket
    ) -> None:
        """Un transcript che fallisce non deve mai impedire l'eliminazione del canale."""
        self._transcript_in_corso.add(channel.id)
        opzioni = Opzioni()
        try:
            opzioni = await _opzioni_pannello(ticket.panel_id)
            await self._deliver_transcript(guild, channel, ticket, dm=opzioni.transcript_dm)
        except Exception:
            logger.exception("Transcript del ticket %s non riuscito", channel.id)
        try:
            await self._fine_ticket(guild, ticket, opzioni)
        except Exception:
            logger.exception("Ruoli o DM di chiusura del ticket %s non riusciti", channel.id)
        try:
            # #139: dopo la chiusura il bot propone allo staff di salvare la risposta come standard.
            risposte = self._cog_risposte()
            if risposte is not None:
                await risposte.proponi_da_ticket(guild, channel, ticket)
        except Exception:
            logger.exception("Proposta di risposta standard del ticket %s non riuscita", channel.id)
        try:
            # TKT-086: se il pannello lo vuole, il riassunto AI della conversazione va nel log.
            assistente = self.bot.get_cog("AiTicketCog")
            if assistente is not None:
                await assistente.riassunto_alla_chiusura(guild, channel, ticket)
        except Exception:
            logger.exception("Riassunto AI del ticket %s non riuscito", channel.id)
        finally:
            self._transcript_in_corso.discard(channel.id)
