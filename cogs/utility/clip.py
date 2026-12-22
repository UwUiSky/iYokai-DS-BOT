"""
cogs/utility/clip.py
====================
Clip di iYokai Desktop (CL2, D159): registra il bottone persistente «Qualità troppo bassa» sotto le clip condivise, così
funziona anche dopo il riavvio. La logica sta in `core/app/clip_bottone.py` e `core/app/clip_servizio.py`; i comandi non ci sono:
il caricamento e la condivisione partono dal programma (rotte `/api/desktop/clip…`).
Funzioni coperte: SPEC D.14 (#108, D159)
"""

from __future__ import annotations

from discord.ext import commands

from core.clip_bottone import BottoneQualita


class ClipCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        self.bot.add_dynamic_items(BottoneQualita)

    async def cog_unload(self) -> None:
        self.bot.remove_dynamic_items(BottoneQualita)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ClipCog(bot))
