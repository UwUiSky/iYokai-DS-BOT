"""
cogs/utility/backup_mirror.py
=================================
Listener che collega on_message al BackupMirrorDispatcher (SPEC.md
§11.9) — nessun comando qui, solo il ponte tra gli eventi di
discord.py e la logica testata in core/backup/backup_mirror_dispatch.py.
Cancellazioni e modifiche del principale seguono la copia nel backup (#175).
Funzioni coperte: SPEC §11.9, BKP-028
"""

from __future__ import annotations

import discord
from discord.ext import commands

from core.backup_mirror_dispatch import BackupMirrorDispatcher
from core.repositories.backup_mirror_messaggi_repo import backup_mirror_messaggi_repo
from core.repositories.backup_mirror_repo import backup_mirror_repo
from core.repositories.backup_sincronia_canali_repo import backup_sincronia_canali_repo


class BackupMirrorCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.dispatcher = BackupMirrorDispatcher(
            mirror_repo=backup_mirror_repo, copie_repo=backup_mirror_messaggi_repo, fonte="mirror"
        )
        # BKP-028: stessa coda ordinata, un invio alla volta; i messaggi di bot e webhook non tornano indietro.
        self.sincronia = BackupMirrorDispatcher(
            mirror_repo=backup_sincronia_canali_repo, copie_repo=backup_mirror_messaggi_repo, fonte="sincronia"
        )

    async def cog_unload(self) -> None:
        # Attesa diretta: un task lanciato e non conservato può essere
        # eliminato da Python prima di chiudere la sessione HTTP.
        await self.dispatcher.close()
        await self.sincronia.close()

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        await self.dispatcher.handle_message(message)
        await self.sincronia.handle_message(message)

    @commands.Cog.listener()
    async def on_raw_message_delete(self, payload: discord.RawMessageDeleteEvent) -> None:
        # GDPR: chi cancella nel principale cancella anche la copia nel backup.
        await self.dispatcher.handle_delete(payload.channel_id, [payload.message_id])
        await self.sincronia.handle_delete(payload.channel_id, [payload.message_id])

    @commands.Cog.listener()
    async def on_raw_bulk_message_delete(self, payload: discord.RawBulkMessageDeleteEvent) -> None:
        ids = list(payload.message_ids)
        await self.dispatcher.handle_delete(payload.channel_id, ids)
        await self.sincronia.handle_delete(payload.channel_id, ids)

    @commands.Cog.listener()
    async def on_raw_message_edit(self, payload: discord.RawMessageUpdateEvent) -> None:
        dati = payload.data or {}
        if "content" not in dati or (dati.get("author") or {}).get("bot") or dati.get("webhook_id"):
            return  # cambia solo un embed, o è un bot/webhook (non si copiano)
        await self.dispatcher.handle_edit(payload.channel_id, payload.message_id, dati["content"])
        await self.sincronia.handle_edit(payload.channel_id, payload.message_id, dati["content"])


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(BackupMirrorCog(bot))
