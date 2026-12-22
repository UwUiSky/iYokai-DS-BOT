"""
core/musica/music_radio_view.py
===============================
Elenco della playlist della radio a pagine (M 8.15, LIM-21): una
descrizione di embed regge 4096 caratteri, la playlist può avere centinaia
di brani. 2 componenti (Precedente / Successiva), in una riga.
"""

from __future__ import annotations

import discord

from core.ui_base import BaseView
from core.i18n import t, testo_per


def pagina_embed(pagine: list[str], indice: int, lingua: str = "it") -> discord.Embed:
    embed = discord.Embed(
        title=t("music_radio_view_playlist_della_radio", lingua),
        description=pagine[indice],
        color=discord.Color.blurple(),
    )
    if len(pagine) > 1:
        embed.set_footer(text=t("music_radio_view_pagina", lingua, pagina=indice + 1, totali=len(pagine)))
    return embed


class RadioListView(BaseView):
    def __init__(self, pagine: list[str], user_id: int, lingua: str = "it") -> None:
        super().__init__(timeout=180)
        self.pagine = pagine
        self.indice = 0
        self.user_id = user_id
        self.lingua = lingua
        self.precedente.label = t("music_radio_view_precedente", lingua)
        self.successiva.label = t("music_radio_view_successiva", lingua)
        self._aggiorna_bottoni()

    def _aggiorna_bottoni(self) -> None:
        self.precedente.disabled = self.indice <= 0
        self.successiva.disabled = self.indice >= len(self.pagine) - 1

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                await testo_per(interaction, "mondo_radio_di_altri"), ephemeral=True
            )
            return False
        return await super().interaction_check(interaction)

    @discord.ui.button(style=discord.ButtonStyle.secondary)
    async def precedente(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.indice = max(0, self.indice - 1)
        self._aggiorna_bottoni()
        await interaction.response.edit_message(
            embed=pagina_embed(self.pagine, self.indice, self.lingua), view=self
        )

    @discord.ui.button(style=discord.ButtonStyle.secondary)
    async def successiva(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.indice = min(len(self.pagine) - 1, self.indice + 1)
        self._aggiorna_bottoni()
        await interaction.response.edit_message(
            embed=pagina_embed(self.pagine, self.indice, self.lingua), view=self
        )
