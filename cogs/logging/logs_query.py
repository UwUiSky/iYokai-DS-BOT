"""
cogs/logging/logs_query.py
=============================
Interfaccia comandi sul log eventi unificato (BACKLOG.md §3):
/admin-log cerca utente, canale e ruolo (con filtro «ultimi N giorni»),
/admin-log esporta. Nessuna logica propria
oltre alla formattazione — legge tramite core/repositories/
event_log_repo.py, scritto da cogs/logging/basic_logs.py.
/admin-log archivio-canale scarica gli ultimi messaggi di un canale in un file,
con quelli cancellati nell'ultima ora (LOG-027, LOG-030).
Funzioni coperte: SPEC §8.17, §8.18 (LOG-027, LOG-030)

Nessun gate is_module_active_for_guild qui: se il modulo è
disattivato, semplicemente non c'è nulla da mostrare (la tabella
resta vuota per quel server) — non serve bloccare il comando stesso,
che a differenza dei listener non ha nessun costo continuo.

Limiti: ogni voce è tagliata e l'elenco si ferma a 4000 caratteri
(descrizione di un embed: 4096); l'export legge a pagine, è diviso in al
massimo 10 file sotto gli 8 MiB e, dopo 14 minuti, passa al DM (token da 15).
"""

from __future__ import annotations

import asyncio
import io
import json
import logging
import time
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands

from cogs.logging import message_logs
from core import channel_router as router
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.i18n import lingua_interazione, t, testo_per
from core.message_log_logic import ARCHIVIO_BYTE_MAX, ARCHIVIO_MESSAGGI_MAX, file_archivio
from core.repositories.event_log_repo import EventLogEntry, event_log_repo
from core.repositories.log_eventi_repo import log_eventi_repo


logger = logging.getLogger("iyokai.logging.query")

# La descrizione di un embed tiene 4096 caratteri (LIM-15). Con i
# dettagli tagliati a 50 caratteri entrano tutte le 25 voci; se una
# volta non bastasse, l'elenco si ferma a 4000 e dice quante ne mancano.
MAX_DETAILS_LENGTH = 50
MAX_LIST_LENGTH = 4000

# Filtro per tempo: da 1 giorno a 180 (la retention più lunga, Premium).
GIORNI_MAX = 180


def _da_quando(giorni: int | None) -> datetime | None:
    """Inizio della finestra «ultimi N giorni»; None se non c'è filtro."""
    if giorni is None:
        return None
    return datetime.now(timezone.utc) - timedelta(days=giorni)


async def _etichetta_periodo(interaction: discord.Interaction, giorni: int | None) -> str:
    """Il periodo da aggiungere alla frase («negli ultimi N giorni»), vuoto se non c'è un limite."""
    return "" if giorni is None else await testo_per(interaction, "logs_query_ultimi_giorni", giorni=giorni)


# Un file allegato deve restare sotto i 10 MiB (LIM-55). Ci fermiamo a
# 8 per lasciare margine al resto della richiesta.
MAX_EXPORT_FILE_BYTES = 8 * 1024 * 1024
# Plausibile #9 (#175): al massimo 10 file (80 MiB); eventi letti a pagine.
MAX_EXPORT_FILES = 10
PAGINA_EXPORT = 2000
# Il token di un'interazione dura 15 minuti: oltre i 14 si passa al DM.
SCADENZA_TOKEN_SECONDI = 14 * 60
# Server con un /admin-log archivio-canale in corso (uno alla volta per server).
_archivi_in_corso: set[int] = set()


def _format_entry(entry: EventLogEntry, lingua: str = "it") -> str:
    quando = discord.utils.format_dt(entry.created_at, style="R")
    pezzi = [f"`#{entry.id}` **{entry.event_type}** — {quando}"]
    if entry.actor_id:
        pezzi.append(f"{t('log_query_da', lingua)} <@{entry.actor_id}>")
    if entry.case_number:
        pezzi.append(t("log_query_caso", lingua, numero=entry.case_number))
    if entry.details:
        # L'accento grave chiuderebbe il blocco di codice a metà.
        dettagli = json.dumps(entry.details, ensure_ascii=False).replace("`", "'")
        if len(dettagli) > MAX_DETAILS_LENGTH:
            dettagli = dettagli[: MAX_DETAILS_LENGTH - 1] + "…"
        pezzi.append(f"`{dettagli}`")
    return " ".join(pezzi)


def _format_entries(entries: list[EventLogEntry], lingua: str = "it") -> str:
    """Una voce per riga, finché stanno nella descrizione di un embed."""
    mostrate: list[str] = []
    lunghezza = 0
    for entry in entries:
        riga = _format_entry(entry, lingua)
        lunghezza += len(riga) + 1  # 1 = l'a capo
        if lunghezza > MAX_LIST_LENGTH:
            break
        mostrate.append(riga)

    testo = "\n".join(mostrate)
    escluse = len(entries) - len(mostrate)
    if escluse:
        testo += t("log_query_altre_voci", lingua, n=escluse)
    return testo


def _parti_extra_probabili(totale_eventi: int) -> bool:
    """Prima stima: con meno di 2000 eventi basta un file, e si chiama «completo»."""
    return totale_eventi > PAGINA_EXPORT


async def _parti_export(guild_id: int):
    """
    I file dell'export, uno alla volta: legge a pagine dal database e chiude
    un file quando arriva al peso massimo. Il JSON si prepara fuori dal ciclo
    principale. Niente resta in memoria oltre il file in corso.
    """
    voci: list[bytes] = []
    peso = 2

    def prepara(pagina) -> list[bytes]:
        return [
            json.dumps(
                {
                    "id": e.id,
                    "event_type": e.event_type,
                    "actor_id": e.actor_id,
                    "target_user_id": e.target_user_id,
                    "channel_id": e.channel_id,
                    "role_id": e.role_id,
                    "case_number": e.case_number,
                    "details": e.details,
                    "created_at": e.created_at.isoformat(),
                },
                ensure_ascii=False,
                indent=2,
            ).encode("utf-8")
            for e in pagina
        ]

    def chiudi() -> bytes:
        return b"[\n" + b",\n".join(voci) + b"\n]"

    async for pagina in event_log_repo.pagine_export(guild_id, PAGINA_EXPORT):
        for voce in await asyncio.to_thread(prepara, pagina):
            peso_voce = len(voce) + 2
            if voci and peso + peso_voce + 2 > MAX_EXPORT_FILE_BYTES:
                yield chiudi()
                voci, peso = [], 2
            voci.append(voce)
            peso += peso_voce
    if voci or peso == 2:
        yield chiudi()


def split_export(events: list[dict], max_bytes: int) -> list[bytes]:
    """
    Divide gli eventi in più file JSON, ognuno una lista valida e
    ognuno entro `max_bytes`. Restituisce sempre almeno un file (una
    lista vuota se non ci sono eventi). Un singolo evento più grande
    del limite finisce da solo nel suo file.
    """
    parti: list[bytes] = []
    voci: list[bytes] = []
    peso = 2  # le due parentesi quadre

    def chiudi() -> None:
        parti.append(b"[\n" + b",\n".join(voci) + b"\n]")

    for event in events:
        voce = json.dumps(event, ensure_ascii=False, indent=2).encode("utf-8")
        peso_voce = len(voce) + 2  # virgola e a capo
        if voci and peso + peso_voce + 2 > max_bytes:
            chiudi()
            voci, peso = [], 2
        voci.append(voce)
        peso += peso_voce

    if voci or not parti:
        chiudi()
    return parti


class LogsQueryCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @comando_di_gruppo(
        "admin-log",
        nome="utente",
        descrizione="Mostra lo storico eventi di un utente.",
        sottogruppo=("cerca", "Cerca nello storico eventi del server."),
    )
    @app_commands.describe(
        member="L'utente da consultare",
        limit="Quante voci mostrare (default 15, massimo 25)",
        giorni="Solo gli ultimi N giorni (1-180)",
    )
    async def logs_user(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        limit: app_commands.Range[int, 1, 25] = 15,
        giorni: app_commands.Range[int, 1, GIORNI_MAX] | None = None,
    ) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return

        eventi = await event_log_repo.get_events_by_user(
            guild.id, member.id, limit=limit, since=_da_quando(giorni)
        )
        if not eventi:
            await interaction.response.send_message(
                await testo_per(interaction, "logs_query_nessun_evento_registrato_per", mention=member.mention, periodo=await _etichetta_periodo(interaction, giorni)), ephemeral=True
            )
            return

        embed = discord.Embed(
            title=await testo_per(interaction, "logsquery_storico_eventi", member=member),
            description=_format_entries(eventi, await lingua_interazione(interaction)),
            color=discord.Color.blurple(),
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @comando_di_gruppo(
        "admin-log",
        nome="canale",
        descrizione="Mostra lo storico eventi di un canale.",
        sottogruppo=("cerca", "Cerca nello storico eventi del server."),
    )
    @app_commands.describe(
        channel="Il canale da consultare",
        limit="Quante voci mostrare (default 15, massimo 25)",
        giorni="Solo gli ultimi N giorni (1-180)",
    )
    async def logs_channel(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel,
        limit: app_commands.Range[int, 1, 25] = 15,
        giorni: app_commands.Range[int, 1, GIORNI_MAX] | None = None,
    ) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return

        eventi = await event_log_repo.get_events_by_channel(
            guild.id, channel.id, limit=limit, since=_da_quando(giorni)
        )
        if not eventi:
            await interaction.response.send_message(
                await testo_per(interaction, "logs_query_nessun_evento_registrato_per", mention=channel.mention, periodo=await _etichetta_periodo(interaction, giorni)), ephemeral=True
            )
            return

        embed = discord.Embed(
            title=await testo_per(interaction, "logsquery_storico_eventi_2", name=channel.name),
            description=_format_entries(eventi, await lingua_interazione(interaction)),
            color=discord.Color.blurple(),
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @comando_di_gruppo(
        "admin-log",
        nome="ruolo",
        descrizione="Mostra lo storico eventi di un ruolo.",
        sottogruppo=("cerca", "Cerca nello storico eventi del server."),
    )
    @app_commands.describe(
        ruolo="Il ruolo da consultare",
        limit="Quante voci mostrare (default 15, massimo 25)",
        giorni="Solo gli ultimi N giorni (1-180)",
    )
    async def logs_role(
        self,
        interaction: discord.Interaction,
        ruolo: discord.Role,
        limit: app_commands.Range[int, 1, 25] = 15,
        giorni: app_commands.Range[int, 1, GIORNI_MAX] | None = None,
    ) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return

        eventi = await event_log_repo.get_events_by_role(
            guild.id, ruolo.id, limit=limit, since=_da_quando(giorni)
        )
        if not eventi:
            await interaction.response.send_message(
                await testo_per(interaction, "logs_query_nessun_evento_registrato_per", mention=ruolo.mention, periodo=await _etichetta_periodo(interaction, giorni)),
                ephemeral=True,
                allowed_mentions=discord.AllowedMentions.none(),
            )
            return

        embed = discord.Embed(
            title=t("log_query_storico_ruolo", await lingua_interazione(interaction), ruolo=ruolo.name)[:256],
            description=_format_entries(eventi, await lingua_interazione(interaction)),
            color=discord.Color.blurple(),
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @comando_di_gruppo(
        "admin-log",
        nome="esporta",
        descrizione="Esporta lo storico eventi completo del server come file JSON.",
    )
    async def logs_export(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return

        await interaction.response.defer(ephemeral=True)

        lingua = await lingua_interazione(interaction)
        totale_eventi = await event_log_repo.conta_export(guild.id)
        inizio = time.monotonic()
        inviati = 0
        in_dm = False
        tagliato = False
        try:
            async for parte in _parti_export(guild.id):
                if inviati >= MAX_EXPORT_FILES:
                    tagliato = True
                    break
                inviati += 1
                nome = f"event_log_{guild.id}_parte_{inviati}.json"
                testo = t("log_query_export_file_n", lingua, n=totale_eventi, numero=inviati)
                if inviati == 1 and not _parti_extra_probabili(totale_eventi):
                    nome = f"event_log_{guild.id}.json"
                    testo = t("log_query_export_completo", lingua, n=totale_eventi)
                # Il token dura 15 minuti: oltre la scadenza i file vanno in DM.
                if not in_dm and time.monotonic() - inizio > SCADENZA_TOKEN_SECONDI:
                    in_dm = True
                file = discord.File(io.BytesIO(parte), filename=nome)
                if in_dm:
                    await interaction.user.send(testo, file=file)
                else:
                    await interaction.followup.send(testo, file=file, ephemeral=True)
            if tagliato:
                await self._avviso_export(interaction, in_dm, t("log_query_export_tagliato", lingua, n=MAX_EXPORT_FILES))
        except discord.Forbidden:
            if in_dm:
                await self._avviso_canale(interaction, t("log_query_export_dm_chiusi", lingua))
            else:
                logger.warning("Export dei log non inviato (server %s): permesso negato", guild.id)
        except discord.HTTPException as errore:
            logger.warning("Export dei log non inviato (server %s): %s", guild.id, errore)
            await self._avviso_export(
                interaction, in_dm, await testo_per(interaction, "logsquery_non_sono_riuscito_inviare_il")
            )

    async def _avviso_export(self, interaction: discord.Interaction, in_dm: bool, testo: str) -> None:
        """Messaggio finale: col token finché vale, altrimenti in DM."""
        if not in_dm:
            await interaction.followup.send(testo, ephemeral=True)
            return
        try:
            await interaction.user.send(testo)
        except discord.HTTPException:
            await self._avviso_canale(interaction, testo)

    async def _avviso_canale(self, interaction: discord.Interaction, testo: str) -> None:
        """Ultima via a token scaduto: un messaggio normale nel canale, senza file e senza menzioni di massa."""
        canale = interaction.channel
        if canale is None:
            return
        try:
            await canale.send(
                f"{interaction.user.mention} {testo}"[:2000],
                allowed_mentions=discord.AllowedMentions(everyone=False, roles=False, users=[interaction.user]),
            )
        except discord.HTTPException:
            logger.warning("Avviso dell'export non recapitato nel canale")


    @comando_di_gruppo(
        "admin-log",
        nome="archivio-canale",
        descrizione="Scarica in un file gli ultimi messaggi di un canale, anche quelli appena cancellati.",
    )
    @app_commands.describe(
        canale="Il canale da archiviare",
        messaggi=f"Quanti messaggi, dai più recenti (default 200, massimo {ARCHIVIO_MESSAGGI_MAX})",
    )
    async def archivio_canale(
        self,
        interaction: discord.Interaction,
        canale: discord.TextChannel,
        messaggi: app_commands.Range[int, 1, ARCHIVIO_MESSAGGI_MAX] = 200,
    ) -> None:
        if interaction.guild is None:
            await interaction.response.send_message(await testo_per(interaction, "ruolistrumen_questo_comando_funziona_solo_in"), ephemeral=True)
            return
        tuoi = canale.permissions_for(interaction.user)
        if not (tuoi.view_channel and tuoi.read_message_history):
            await interaction.response.send_message(await testo_per(interaction, "logsquery_non_puoi_leggere_la_cronologia"), ephemeral=True)
            return
        miei = canale.permissions_for(interaction.guild.me)
        if router.canale_nascosto(canale) or not (miei.view_channel and miei.read_message_history):
            await interaction.response.send_message(
                await testo_per(interaction, "logsquery_non_posso_leggere_la_cronologia"), ephemeral=True
            )
            return
        # Un archivio alla volta per server: 20.000 messaggi pesano su memoria e rate limit.
        if interaction.guild.id in _archivi_in_corso:
            await interaction.response.send_message(
                await testo_per(interaction, "logsquery_sto_gia_preparando_un_archivio"), ephemeral=True
            )
            return
        _archivi_in_corso.add(interaction.guild.id)
        try:
            await self._archivio(interaction, canale, messaggi)
        finally:
            _archivi_in_corso.discard(interaction.guild.id)

    async def _archivio(self, interaction: discord.Interaction, canale: discord.TextChannel, messaggi: int) -> None:
        await interaction.response.defer(ephemeral=True, thinking=True)
        letti = []
        peso = 0
        troncato = False
        try:
            async for m in canale.history(limit=messaggi):
                voce = message_logs.archiviato(m)
                peso += len(voce.testo.encode("utf-8")) + len(voce.author_nome.encode("utf-8")) + 64
                if peso > ARCHIVIO_BYTE_MAX:
                    troncato = True
                    break
                letti.append(voce)
        except discord.HTTPException as errore:
            logger.warning("Archivio del canale %s interrotto: %s", canale.id, errore)
        # Evento spento dopo la cancellazione: i messaggi in memoria non escono.
        cancellati = (
            message_logs.cancellati_recenti.di(canale.id)
            if await log_eventi_repo.evento_acceso(canale.guild.id, "message_delete")
            else []
        )
        parti = file_archivio(canale.name, letti, cancellati, MAX_EXPORT_FILE_BYTES, await lingua_interazione(interaction))
        if troncato:
            limite = ARCHIVIO_BYTE_MAX // (1024 * 1024)
            await interaction.followup.send(
                await testo_per(interaction, "logsquery_mi_sono_fermato_messaggi_oltre", v1=len(letti), limite=limite),
                ephemeral=True,
            )
        try:
            for numero, parte in enumerate(parti, start=1):
                nome = f"archivio_{canale.name}.txt" if len(parti) == 1 else f"archivio_{canale.name}_{numero}.txt"
                await interaction.followup.send(
                    await testo_per(interaction, "logs_query_archivio_di_messaggi_cancellati_di", canale=canale.mention, ricevuti=len(letti), cancellati=len(cancellati), parte_file=await testo_per(interaction, "logs_query_file_numero", numero=numero, totale=len(parti)) if len(parti) > 1 else ""),
                    file=discord.File(io.BytesIO(parte), filename=nome),
                    ephemeral=True,
                )
        except discord.HTTPException as errore:
            logger.warning("Archivio del canale %s non inviato: %s", canale.id, errore)
            await interaction.followup.send(await testo_per(interaction, "logsquery_non_sono_riuscito_mandare_il"), ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(LogsQueryCog(bot))
