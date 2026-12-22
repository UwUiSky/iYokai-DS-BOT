"""
core/backup/backup_queue_worker.py
==================================
Coda dei job di backup (SPEC.md §11.2) e aggiornamento continuo (§11.17): un loop periodico avviato da main.py.
Un job alla volta. Il job nasce dal collegamento con il codice (D8) già legato
al server di backup creato da un admin; il Creator lo porta allo stato
corrente con il suo client e il proprietario del server principale riceve
un riepilogo. Il giro parte solo quando il bot principale è pronto.
Funzioni coperte: SPEC §11.2, §11.17, BKP-008, M 12.1, M 12.2, REVIEW.md BUG-19
"""

from __future__ import annotations

import logging
import discord
from discord.ext import commands, tasks

from core.i18n import lingua_risposta, t
from core.bot_ready import attendi_bot_pronto
from core.backup_orchestrator import popola_server_backup, riassunto_copia
from core.backup_automatico_logic import fai_copia_automatica
from core.repositories.backup_mirror_repo import backup_mirror_repo
from core.repositories.backup_repo import backup_repo
from core.giro_periodico import giro_periodico

logger = logging.getLogger("iyokai.backup_queue_worker")

TICK_SECONDS = 60
# 11.17: ogni coppia si riallinea a questo intervallo, una coppia per giro.
ALLINEAMENTO_ORE = 6


class BackupQueueWorker:
    def __init__(self) -> None:
        self._loop_task: tasks.Loop | None = None

    async def _trova_proprietario(self, guild: discord.Guild) -> discord.abc.Snowflake | None:
        owner = guild.owner
        if owner is None:
            try:
                owner = await guild.fetch_member(guild.owner_id)
            except discord.HTTPException:
                owner = None
        return owner

    async def _manda_dm(self, guild: discord.Guild, embed: discord.Embed, contesto: str) -> None:
        """
        Condiviso da tutti i tipi di notifica (backup pronto,
        riepilogo finale) — un solo punto
        che trova il proprietario e manda il DM, non tre copie della
        stessa logica.
        """
        owner = await self._trova_proprietario(guild)
        if owner is None:
            logger.warning(
                "Impossibile trovare il proprietario del server %s per %s.", guild.id, contesto
            )
            return

        try:
            await owner.send(embed=embed)
        except discord.HTTPException:
            logger.warning(
                "Impossibile mandare il DM di %s al proprietario del server %s.",
                contesto,
                guild.id,
            )

    async def _notifica_amministratore(
        self, main_guild: discord.Guild, backup_guild: discord.Guild, riepilogo: str
    ) -> None:
        """DM al proprietario: la copia è finita. Se il DM fallisce il job resta completato."""
        lingua = await lingua_risposta(main_guild.id, pubblica=True)
        testo = t("backup_queue_copia_finita", lingua, principale=main_guild.name, backup=backup_guild.name)
        if riepilogo:
            testo += f"\n\n{riepilogo}"
        embed = discord.Embed(
            title=t("backup_queue_backup_pronto", lingua), description=testo[:4000], color=discord.Color.blurple()
        )
        await self._manda_dm(main_guild, embed, contesto="il backup pronto")

    async def _fallisci(self, job, messaggio: str) -> None:
        """Job fallito: il server non resta registrato come backup (sarebbe vuoto)."""
        await backup_repo.mark_failed(job.id, messaggio)
        if job.backup_guild_id is not None:
            await backup_repo.rimuovi_coppia(job.main_guild_id, job.backup_guild_id)

    async def riprendi_interrotti(self) -> int:
        """Alla partenza: i job «running» di un processo morto tornano in coda (niente blocco di 24 ore)."""
        ripresi = await backup_repo.riprendi_job_interrotti()
        if ripresi:
            logger.warning("%d job di backup interrotti da un riavvio sono tornati in coda.", ripresi)
        return ripresi

    async def _scadenza_job(self) -> None:
        """Un job bloccato da oltre 24 ore non deve fermare la coda."""
        scaduti = await backup_repo.expire_stale_jobs()
        if scaduti:
            logger.info("%d job di backup scaduti (oltre 24h bloccati).", scaduti)

    async def tick(
        self,
        creator_client: discord.Client,
        main_bot: commands.Bot,
        main_permissions: discord.Permissions | None = None,
    ) -> None:
        """Un giro. ``main_permissions`` resta nella firma per ``main.py``, non serve più."""
        await self._scadenza_job()

        job = await backup_repo.get_next_pending_job()
        if job is None:
            try:
                await fai_copia_automatica(main_bot)  # BKP-008: una sola per giro
            except Exception:
                logger.exception("Copia automatica della struttura fallita.")
            await self._allinea_una_coppia(creator_client, main_bot)
            return

        await backup_repo.mark_running(job.id)

        main_guild = main_bot.get_guild(job.main_guild_id)
        if main_guild is None:
            await self._fallisci(job, t("backup_queue_esito_main_assente", await lingua_risposta(job.main_guild_id, pubblica=True)))
            return

        if job.backup_guild_id is None:
            await backup_repo.mark_failed(
                job.id, t("backup_queue_esito_senza_server", await lingua_risposta(job.main_guild_id, pubblica=True))
            )
            return

        # M 12.2: la copia usa il client del Creator, non quello principale.
        backup_guild = creator_client.get_guild(job.backup_guild_id)
        if backup_guild is None:
            await self._fallisci(
                job, t("backup_queue_esito_creator_assente", await lingua_risposta(job.main_guild_id, pubblica=True))
            )
            return

        try:
            mappa_webhook_mirror, riepilogo = await popola_server_backup(main_guild, backup_guild)
        except Exception as exc:
            logger.exception("Job di backup #%s fallito durante la copia.", job.id)
            await self._fallisci(job, str(exc)[:500])
            return

        try:
            # Mirror in tempo reale (SPEC.md §11.9): sostituisce la mappa precedente.
            await backup_mirror_repo.save_mapping(
                main_guild_id=job.main_guild_id,
                backup_guild_id=backup_guild.id,
                channel_webhook_map=mappa_webhook_mirror,
            )
            await backup_repo.mark_completed(job.id, backup_guild_id=backup_guild.id)
            await backup_repo.segna_allineamento(
                job.main_guild_id, t("backup_queue_esito_copia_iniziale", await lingua_risposta(job.main_guild_id, pubblica=True))
            )
        except Exception as exc:
            logger.exception("Job di backup #%s fallito dopo la copia.", job.id)
            await self._fallisci(job, str(exc)[:500])
            return
        await self._notifica_amministratore(
            main_guild, backup_guild, riassunto_copia(riepilogo, await lingua_risposta(main_guild.id, pubblica=True))
        )

    async def _allinea_una_coppia(self, creator_client: discord.Client, main_bot: commands.Bot) -> None:
        """11.17 (D8): ruoli, canali, permessi, espressioni e webhook del server di backup si
        riallineano al principale. Non cancella nulla e non ricopia i messaggi. Il giro sta
        nello stesso loop dei job (mai due copie insieme): un job aspetta al massimo un giro."""
        coppia = await backup_repo.prossima_coppia_da_allineare(ALLINEAMENTO_ORE)
        if coppia is None:
            return
        main_guild = main_bot.get_guild(coppia.main_guild_id)
        backup_guild = creator_client.get_guild(coppia.backup_guild_id)
        if main_guild is None or backup_guild is None:
            await backup_repo.segna_allineamento(
                coppia.main_guild_id,
                t("backup_queue_esito_saltato", await lingua_risposta(coppia.main_guild_id, pubblica=True)),
            )
            return
        try:
            mappa_webhook, riepilogo = await popola_server_backup(
                main_guild, backup_guild, con_messaggi=False
            )
            salvata = await backup_mirror_repo.save_mapping(
                main_guild_id=coppia.main_guild_id,
                backup_guild_id=backup_guild.id,
                channel_webhook_map=mappa_webhook,
                solo_se_collegata=True,
            )
        except Exception as exc:
            logger.exception("Aggiornamento del backup di %s fallito.", coppia.main_guild_id)
            await backup_repo.segna_allineamento(
                coppia.main_guild_id,
                t("backup_queue_esito_errore", await lingua_risposta(coppia.main_guild_id, pubblica=True), tipo=type(exc).__name__),
            )
            return
        if not salvata:
            return  # la coppia è cambiata durante il giro (promozione): niente mirror, niente esito
        lingua = await lingua_risposta(coppia.main_guild_id, pubblica=True)
        note = riassunto_copia(riepilogo, lingua)
        await backup_repo.segna_allineamento(
            coppia.main_guild_id, t("backup_queue_esito_allineato", lingua) + (f" {note}" if note else "")
        )

    async def _giro(
        self,
        creator_client: discord.Client,
        main_bot: commands.Bot,
        main_permissions: discord.Permissions | None,
    ) -> None:
        """Un giro del loop: salta se il Creator non è pronto, non solleva mai."""
        if not creator_client.is_ready():
            # Il Creator può non essere partito (token sbagliato): è
            # tollerato, si riprova al giro dopo.
            logger.debug("Il Creator non è pronto: giro della coda dei backup saltato.")
            return
        try:
            await self.tick(creator_client, main_bot, main_permissions)
        except Exception:
            logger.exception("Errore nel tick del backup queue worker")

    def start(
        self,
        creator_client: discord.Client,
        main_bot: commands.Bot,
        main_permissions: discord.Permissions,
    ) -> None:
        if self._loop_task is not None:
            return

        @giro_periodico(seconds=TICK_SECONDS)
        async def _loop():
            await self._giro(creator_client, main_bot, main_permissions)

        @_loop.before_loop
        async def _before():
            # Solo il bot principale: il Creator si controlla a ogni giro.
            await attendi_bot_pronto(main_bot)
            try:
                await self.riprendi_interrotti()
            except Exception:
                logger.exception("Ripresa dei job di backup interrotti fallita.")

        self._loop_task = _loop
        _loop.start()
        logger.info("Backup queue worker avviato (controllo ogni %ds).", TICK_SECONDS)


backup_queue_worker = BackupQueueWorker()
