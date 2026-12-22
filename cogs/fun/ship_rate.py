"""
cogs/fun/ship_rate.py
========================
Ship (SPEC.md §16.5) e Rate (§16.7). Deterministici via hash (core/
fun_logic.py) — stessa coppia o stesso testo danno sempre lo stesso
risultato, non un dado diverso ogni volta.
"""

from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

from core.command_groups import CogConGruppi, comando_di_gruppo
from core.database import db
from core.fun_logic import (
    compute_rate_score,
    compute_ship_percentage,
    rate_flavor_text,
    ship_flavor_text,
)
from core.i18n import testo_per
from core.premium import PremiumModule, registry
from core.testo_pubblicato import nome_inerte, testo_ammesso

MODULE_FUN = "fun"


def _barra_percentuale(percentuale: int, lunghezza: int = 10) -> str:
    piene = round(percentuale / 100 * lunghezza)
    return "█" * piene + "░" * (lunghezza - piene)


class ShipRateCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @comando_di_gruppo("fun", nome="ship", descrizione="Calcola la compatibilità tra due utenti.")
    @app_commands.describe(
        user1="Il primo utente", user2="Il secondo utente", tema="Amore (di base) o amicizia"
    )
    @app_commands.choices(
        tema=[
            app_commands.Choice(name="Amore", value="amore"),
            app_commands.Choice(name="Amicizia", value="amicizia"),
        ]
    )
    async def ship(
        self,
        interaction: discord.Interaction,
        user1: discord.Member,
        user2: discord.Member,
        tema: app_commands.Choice[str] | None = None,
    ) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return

        if not await db.is_module_active_for_guild(guild.id, MODULE_FUN):
            await interaction.response.send_message(
                await testo_per(interaction, "ping_questo_modulo_non_attivo_su"),
                ephemeral=True,
            )
            return

        valore = tema.value if tema is not None else "amore"
        percentuale = compute_ship_percentage(user1.id, user2.id, valore)
        embed = discord.Embed(
            title=await testo_per(
                interaction, "shiprate_ship" if valore == "amore" else "shiprate_ship_amicizia", pubblica=True
            ),
            description=(
                f"**{nome_inerte(user1.display_name)}** + **{nome_inerte(user2.display_name)}**\n\n"
                f"{_barra_percentuale(percentuale)} **{percentuale}%**\n\n"
                f"{ship_flavor_text(percentuale, valore)}"
            ),
            color=discord.Color.pink(),
        )
        await interaction.response.send_message(embed=embed)

    @comando_di_gruppo("fun", nome="rate", descrizione="Valuta qualcosa da 0 a 10.")
    @app_commands.describe(thing="Cosa vuoi far valutare")
    async def rate(self, interaction: discord.Interaction, thing: app_commands.Range[str, 1, 100]) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return

        if not await db.is_module_active_for_guild(guild.id, MODULE_FUN):
            await interaction.response.send_message(
                await testo_per(interaction, "ping_questo_modulo_non_attivo_su"),
                ephemeral=True,
            )
            return

        punteggio = compute_rate_score(thing)
        if (thing := await testo_ammesso(interaction, thing)) is None:
            return
        embed = discord.Embed(
            title=await testo_per(interaction, "shiprate_rate", pubblica=True),
            description=f"**{thing}**: {punteggio}/10\n\n{rate_flavor_text(punteggio)}",
            color=discord.Color.gold(),
        )
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot) -> None:
    registry.register(
        PremiumModule(
            name=MODULE_FUN,
            display_name="Fun",
            category="fun",
            description="Comandi di intrattenimento (Ship, Rate).",
            premium_capable=False,
        )
    )
    await bot.add_cog(ShipRateCog(bot))
