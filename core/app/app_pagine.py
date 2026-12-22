"""
core/app/app_pagine.py
======================
Liste a pagine di iYokai App con i bottoni Precedente e Successiva. Ogni clic è un'interazione nuova (token nuovo,
nessun messaggio successivo consumato), quindi funziona anche dove l'app non è nel server. Solo chi ha aperto la
lista può girare le pagine. Dopo 14 minuti (il token dura 15) i bottoni si spengono.
Funzioni coperte: SPEC §B (NF-36, #107)
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable

import discord

from core.i18n import t, testo_per
from core.ui_base import BaseView

logger = logging.getLogger("iyokai.app_pagine")

TEMPO_BOTTONI = 14 * 60

# Dato il cursore della pagina: (embed, cursore della pagina dopo oppure None). Embed None = nessun elemento.
CaricaPagina = Callable[[int], Awaitable[tuple[discord.Embed | None, int | None]]]


class PaginaView(BaseView):
    def __init__(self, user_id: int, carica: CaricaPagina, lingua: str = "it") -> None:
        super().__init__(timeout=TEMPO_BOTTONI)
        self.user_id, self.carica, self.lingua = user_id, carica, lingua
        self.cursori = [0]  # il cursore con cui si è caricata ogni pagina vista
        self.indice = 0
        self.prossimo: int | None = None
        self._interazione: discord.Interaction | None = None
        self.indietro.label = t("app_pagina_precedente", lingua)[:80]
        self.avanti.label = t("app_pagina_successiva", lingua)[:80]

    async def _disegna(self) -> discord.Embed | None:
        embed, self.prossimo = await self.carica(self.cursori[self.indice])
        self.indietro.disabled = self.indice == 0
        self.avanti.disabled = self.prossimo is None
        if embed is not None:
            embed.set_footer(text=t("app_pagina_numero", self.lingua, n=self.indice + 1))
        return embed

    async def invia(self, interaction: discord.Interaction, vuoto: str) -> None:
        """Prima pagina come risposta privata; i bottoni solo se c'è più di una pagina."""
        embed = await self._disegna()
        if embed is None:
            await interaction.response.send_message(vuoto, ephemeral=True)
            return
        if self.prossimo is None:
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return
        self._interazione = interaction
        await interaction.response.send_message(embed=embed, view=self, ephemeral=True)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):  # blacklist (SEC-10)
            return False
        if interaction.user.id == self.user_id:
            return True
        await interaction.response.send_message(await testo_per(interaction, "app_pagina_non_tua"), ephemeral=True)
        return False

    async def _vai(self, interaction: discord.Interaction, passo: int) -> None:
        if passo > 0 and self.prossimo is not None:
            self.cursori = self.cursori[: self.indice + 1] + [self.prossimo]
        self.indice = max(0, self.indice + passo)
        embed = await self._disegna()
        if embed is None:  # la lista si è svuotata nel frattempo
            self.stop()
            await interaction.response.edit_message(content=await testo_per(interaction, "app_pagina_vuota"), embed=None, view=None)
            return
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(style=discord.ButtonStyle.secondary, row=0)
    async def indietro(self, interaction: discord.Interaction, _bottone: discord.ui.Button) -> None:
        await self._vai(interaction, -1)

    @discord.ui.button(style=discord.ButtonStyle.primary, row=0)
    async def avanti(self, interaction: discord.Interaction, _bottone: discord.ui.Button) -> None:
        await self._vai(interaction, +1)

    async def on_timeout(self) -> None:
        for figlio in self.children:
            figlio.disabled = True
        if self._interazione is not None:
            try:
                await self._interazione.edit_original_response(view=self)
            except discord.HTTPException:
                logger.debug("Bottoni della lista non spenti: messaggio non più modificabile.")
