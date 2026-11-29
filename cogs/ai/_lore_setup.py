"""
cogs/ai/_lore_setup.py
=====================
Passo «scegli il tema» da offrire alla fine della configurazione guidata: un menu con i temi pronti, saltabile.
Senza scelta vale il tema Yokai. Usa lo stesso punto di `/admin-ai lore`.
Funzioni coperte: SPEC §25.47 (AI-R-052)
"""

from __future__ import annotations

import logging

import discord

from core.ai_impostazioni import imposta_lore
from core.ai_testi_logic import TEMI
from core.repositories.ai_repo import ai_repo
from core.ui_base import BaseView
from core.i18n import lingua_interazione, t, testo_per

logger = logging.getLogger("iyokai.ai_lore_setup")

TESTO_PASSO = "ai_lore_setup_testo_passo"  # chiave del testo del passo: si traduce al momento dell'uso


class _ScegliTema(discord.ui.Select):
    def __init__(self, lingua: str = "it") -> None:
        super().__init__(
            placeholder=t("ai_lore_setup_scegli_un_tema", lingua),
            options=[
                discord.SelectOption(label=t(f"ai_tema_nome_{nome}", lingua), value=nome, description=t(f"ai_tema_desc_{nome}", lingua)[:100])
                for nome in TEMI
            ],
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        tema = self.values[0]
        await imposta_lore(interaction.guild_id, tema, None, nomi_a_tema=False)
        self.view.stop()
        await interaction.response.edit_message(
            content=await testo_per(interaction, "ai_lore_setup_tema_salvato_con_admin_ai_lore", tema=tema), view=None
        )


class TemaSetupView(BaseView):
    def __init__(self, lingua: str = "it") -> None:
        super().__init__(timeout=300)
        self.add_item(_ScegliTema(lingua))
        self.salta.label = t("ai_lore_setup_salta", lingua)

    @discord.ui.button(style=discord.ButtonStyle.secondary)
    async def salta(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        self.stop()
        await interaction.response.edit_message(content=await testo_per(interaction, "ai_lore_setup_va_bene_resta_il_tema_yokai"), view=None)


async def proponi_tema(interaction: discord.Interaction) -> bool:
    """Alla fine del wizard: se il server non ha ancora un tema lo propone. Non rompe mai il wizard. True se l'ha mostrato."""
    try:
        if interaction.guild_id is None or (await ai_repo.get_config(interaction.guild_id)).lore_tema:
            return False
        await interaction.followup.send(await testo_per(interaction, TESTO_PASSO), view=TemaSetupView(await lingua_interazione(interaction)), ephemeral=True)
        return True
    except Exception:
        logger.warning("Passo del tema non mostrato.", exc_info=True)
        return False
