"""
cogs/utility/sticky_messages.py
===================================
Sticky Messages (SPEC.md §14.13): un messaggio che resta sempre in
fondo a un canale — ad ogni nuovo messaggio, il vecchio sticky viene
cancellato e ripubblicato in coda. Debounce minimo (core/sticky_
message_logic.py) per non cancellare+reinviare ad ogni singolo
messaggio in un canale attivo.
"""

from __future__ import annotations

import asyncio
import logging
import weakref
from datetime import datetime, timezone

import discord
from discord import app_commands
from discord.ext import commands

from core.admin_mentions_logic import menzioni_ammesse, utente_puo_pingare_ruoli
from core.command_groups import CogConGruppi, SOTTOGRUPPI, comando_di_gruppo
from core.database import db
from core.embed_builder_logic import utente_puo_scrivere
from core.i18n import testo_per
from core.messaggi_auto_logic import MODELLI_FISSI, chiave_modello
from core.premium import PremiumModule, registry
from core.repositories.sticky_message_repo import sticky_message_repo
from core.sticky_message_logic import should_repost_sticky

logger = logging.getLogger("iyokai.sticky_messages")

MODULE_STICKY_MESSAGES = "sticky_messages"


async def _completa_modello(interaction: discord.Interaction, corrente: str) -> list[app_commands.Choice[str]]:
    return [app_commands.Choice(name=m, value=m) for m in MODELLI_FISSI if corrente.strip().casefold() in m]


class StickyMessagesCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        # M 10.4: un blocco per canale. Il blocco vive finché qualcuno lo
        # tiene (WeakValueDictionary): nessun elenco da ripulire.
        self._blocchi: "weakref.WeakValueDictionary[int, asyncio.Lock]" = (
            weakref.WeakValueDictionary()
        )

    def _blocco(self, channel_id: int) -> asyncio.Lock:
        blocco = self._blocchi.get(channel_id)
        if blocco is None:
            blocco = asyncio.Lock()
            self._blocchi[channel_id] = blocco
        return blocco

    @staticmethod
    async def _cancella_messaggio(channel: discord.TextChannel, message_id: int | None) -> None:
        if message_id is None:
            return
        try:
            vecchio = await channel.fetch_message(message_id)
            await vecchio.delete()
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            pass  # già cancellato o non raggiungibile

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return
        if message.guild is None:
            return
        if not isinstance(message.channel, discord.TextChannel):
            return

        if not await db.is_module_active_for_guild(message.guild.id, MODULE_STICKY_MESSAGES):
            return

        # Lettura, cancellazione, invio e salvataggio dello stato sono un
        # blocco solo: con dieci messaggi veloci ne passa uno e gli altri
        # trovano il debounce già scattato.
        async with self._blocco(message.channel.id):
            sticky = await sticky_message_repo.get_sticky(message.channel.id)
            if sticky is None:
                return

            ora = datetime.now(timezone.utc)
            if not should_repost_sticky(sticky.last_reposted_at, ora):
                return

            if sticky.last_message_id is not None:
                try:
                    vecchio = await message.channel.fetch_message(sticky.last_message_id)
                    await vecchio.delete()
                except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                    pass  # già cancellato o non raggiungibile: non blocca la ripubblicazione

            try:
                nuovo_messaggio = await message.channel.send(
                    sticky.message_text,
                    allowed_mentions=menzioni_ammesse(sticky.ping_ruoli),
                )
            except discord.HTTPException as errore:
                # Comprende Forbidden (permessi mancanti) e gli errori 400/5xx.
                logger.warning(
                    "Non riesco a ripubblicare lo sticky nel canale %s: %s",
                    message.channel.id,
                    errore,
                )
                return

            await sticky_message_repo.update_repost_state(
                message.channel.id, nuovo_messaggio.id, ora
            )

    # ================================================================
    # Comandi
    # ================================================================
    @comando_di_gruppo(
        "admin-messaggi",
        nome="imposta",
        descrizione="Imposta lo sticky message di un canale.",
        sottogruppo=SOTTOGRUPPI["admin-messaggi fissi"],
    )
    @app_commands.describe(
        channel="Il canale dove impostare lo sticky",
        message="Il testo dello sticky message (massimo 2000 caratteri)",
        modello="Oppure un testo pronto (regole, benvenuto, faq, annunci, eventi)",
    )
    @app_commands.autocomplete(modello=_completa_modello)
    async def set_sticky(
        self,
        interaction: discord.Interaction,
        channel: discord.TextChannel,
        # Lo sticky è un messaggio normale: Discord ne accetta 2000 caratteri.
        message: app_commands.Range[str, 1, 2000] | None = None,
        modello: app_commands.Range[str, 1, 20] | None = None,
    ) -> None:
        guild = interaction.guild
        if message is None:
            if modello not in MODELLI_FISSI:
                await interaction.response.send_message(await testo_per(interaction, "fissi_serve_testo_o_modello"), ephemeral=True)
                return
            # È un messaggio pubblico: il testo del modello segue la lingua del server.
            message = (await testo_per(interaction, chiave_modello(modello), pubblica=True))[:2000]
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return

        if not await db.is_module_active_for_guild(guild.id, MODULE_STICKY_MESSAGES):
            await interaction.response.send_message(
                await testo_per(interaction, "ping_questo_modulo_non_attivo_su"),
                ephemeral=True,
            )
            return

        if not utente_puo_scrivere(channel, interaction.user):
            await interaction.response.send_message(
                await testo_per(interaction, "canale_utente_non_scrive", canale=channel.mention),
                ephemeral=True, allowed_mentions=discord.AllowedMentions.none())
            return

        ping_ruoli = utente_puo_pingare_ruoli(interaction.user)
        # Stesso blocco del listener: mentre si cambia il testo nessuno
        # ripubblica, e il messaggio vecchio non resta orfano nel canale.
        async with self._blocco(channel.id):
            vecchio = await sticky_message_repo.get_sticky(channel.id)
            await sticky_message_repo.set_sticky(
                channel.id, guild.id, message, ping_ruoli=ping_ruoli
            )
            if vecchio is not None:
                await self._cancella_messaggio(channel, vecchio.last_message_id)
        await interaction.response.send_message(
            await testo_per(interaction, "stickymessag_sticky_message_impostato_per_verra", mention=channel.mention),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-messaggi",
        nome="elenco",
        descrizione="Elenca i messaggi fissi del server.",
        sottogruppo=SOTTOGRUPPI["admin-messaggi fissi"],
    )
    @app_commands.describe(pagina="Quale pagina (10 canali per pagina)")
    async def elenco_sticky(self, interaction: discord.Interaction, pagina: app_commands.Range[int, 1, 100] = 1) -> None:
        if interaction.guild is None:
            await interaction.response.send_message(await testo_per(interaction, "guild_only_command"), ephemeral=True)
            return
        voci = await sticky_message_repo.list_for_guild(interaction.guild.id)
        if not voci:
            await interaction.response.send_message(await testo_per(interaction, "fissi_elenco_vuoto"), ephemeral=True)
            return
        pagine = max(1, -(-len(voci) // 10))
        p = min(pagina, pagine)
        righe = [f"<#{v.channel_id}> — {v.message_text.replace(chr(10), ' ')[:80]}" for v in voci[(p - 1) * 10 : p * 10]]
        embed = discord.Embed(description="\n".join(righe)[:4000], color=discord.Color.blurple())
        embed.set_footer(text=await testo_per(interaction, "fissi_elenco_pagina", p=p, n=pagine, tot=len(voci)))
        await interaction.response.send_message(embed=embed, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())

    @comando_di_gruppo(
        "admin-messaggi",
        nome="togli",
        descrizione="Rimuove lo sticky message di un canale.",
        sottogruppo=SOTTOGRUPPI["admin-messaggi fissi"],
    )
    @app_commands.describe(channel="Il canale da cui rimuovere lo sticky")
    async def remove_sticky(
        self, interaction: discord.Interaction, channel: discord.TextChannel
    ) -> None:
        async with self._blocco(channel.id):
            sticky = await sticky_message_repo.get_sticky(channel.id)
            rimosso = await sticky_message_repo.remove_sticky(channel.id)
            if rimosso and sticky is not None:
                await self._cancella_messaggio(channel, sticky.last_message_id)

        if not rimosso:
            await interaction.response.send_message(
                await testo_per(interaction, "stickymessag_nessuno_sticky_message_configurato_per", mention=channel.mention),
                ephemeral=True,
            )
            return

        await interaction.response.send_message(
            await testo_per(interaction, "stickymessag_sticky_message_rimosso_da", mention=channel.mention), ephemeral=True
        )


async def setup(bot: commands.Bot) -> None:
    registry.register(
        PremiumModule(
            name=MODULE_STICKY_MESSAGES,
            display_name="Sticky Messages",
            category="utility",
            description="Messaggio fisso in fondo a un canale, ripubblicato automaticamente.",
            premium_capable=False,
        )
    )
    await bot.add_cog(StickyMessagesCog(bot))
