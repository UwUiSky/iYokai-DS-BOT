"""
cogs/ai/images.py
=================
Immagini: `/ai immagina` (generazione, con i bottoni Variazione e
Ingrandisci), `/ai ingrandisci` (ingrandisce e ripulisce un'immagine
caricata, sulla macchina del bot), `/ai pacchetto` (5 immagini in più
comprate con le monete del server). Quota settimanale per persona.
Funzioni coperte: SPEC §25.8, §25.60–§25.63 (AI-R-065..069; catalogo AI-005..008)

L'ingrandimento non usa un servizio AI: lo fa Pillow sul server del bot, così
funziona anche con l'AI ferma.
"""

from __future__ import annotations

import io
import logging

import discord
from discord import app_commands
from discord.ext import commands

from cogs.ai._comune import MODULO_AI, SOTTO_AI, chiedi, registra_modulo_ai, richiesta_da
from core.allegati_cancello import leggi_allegato
from core.ai_immagini_logic import ImmagineNonValida, ingrandisci, ripulisci
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.premium import requires_module
from core.safe_image import MAX_IMAGE_BYTES, run_image_task
from core.repositories.ai_repo import ai_repo
from core.repositories.leveling_repo import leveling_repo
from core.ui_base import BaseView
from core.i18n import lingua_interazione, t, testo_errore, testo_per

logger = logging.getLogger("iyokai.ai_images")

IMMAGINI_PER_PACCHETTO = 5
_TIPI_IMMAGINE = ("image/png", "image/jpeg", "image/webp", "image/gif")


class _ImmagineView(BaseView):
    """Bottoni sotto l'immagine generata: solo chi l'ha chiesta li usa."""

    def __init__(self, autore_id: int, prompt: str, dati: bytes, variante: int = 1, lingua: str = "it") -> None:
        super().__init__(timeout=600)
        self.variazione.label = t("ai_images_btn_variazione", lingua)
        self.ingrandisci.label = t("ai_images_btn_ingrandisci", lingua)
        self.autore_id = autore_id
        self.prompt = prompt
        self.dati = dati
        self.variante = variante

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.autore_id:
            await interaction.response.send_message(await testo_per(interaction, "ai_images_solo_chi_ha_chiesto_l_immagine_usa"), ephemeral=True)
            return False
        return await super().interaction_check(interaction)

    @discord.ui.button(style=discord.ButtonStyle.primary)
    async def variazione(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(thinking=True)
        await genera(interaction, self.prompt, variante=self.variante + 1)

    @discord.ui.button(style=discord.ButtonStyle.secondary)
    async def ingrandisci(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.defer(thinking=True)
        await _manda_ingrandita(interaction, self.dati)


async def _manda_ingrandita(interaction: discord.Interaction, dati: bytes) -> None:
    try:
        grande, estensione = await run_image_task(ingrandisci, dati)
    except ImmagineNonValida as exc:
        await interaction.followup.send(testo_errore(exc, await lingua_interazione(interaction)), ephemeral=True)
        return
    await interaction.followup.send(file=discord.File(io.BytesIO(grande), filename=f"ingrandita.{estensione}"))


async def genera(interaction: discord.Interaction, prompt: str, variante: int = 1) -> None:
    """Genera e manda l'immagine (la risposta deve essere già differita)."""
    testo = prompt if variante == 1 else f"{prompt} (variante {variante}, composizione diversa)"
    risposta, locale = await chiedi(richiesta_da(interaction, "immagina", "immagine", testo, riusa=False))
    if risposta is None or not risposta.immagine:
        await interaction.followup.send(locale or await testo_per(interaction, "ai_images_il_servizio_non_ha_restituito_un_2"), ephemeral=True)
        return
    try:
        immagine = await run_image_task(ripulisci, risposta.immagine)  # AI-004: controllo dopo la generazione
    except ImmagineNonValida:
        await interaction.followup.send(await testo_per(interaction, "ai_images_il_servizio_non_ha_restituito_un"), ephemeral=True)
        return
    embed = discord.Embed(description=prompt[:300], color=discord.Color.blurple())
    embed.set_image(url="attachment://immagine.png")
    embed.set_footer(text=await testo_per(interaction, "ai_images_immagine_generata_dall_ai", pubblica=True))
    await interaction.followup.send(
        embed=embed, file=discord.File(io.BytesIO(immagine), filename="immagine.png"),
        view=_ImmagineView(interaction.user.id, prompt, immagine, variante),
    )


class AiImmaginiCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @comando_di_gruppo("ai", nome="immagina", descrizione="Genera un'immagine da una descrizione.")
    @app_commands.describe(descrizione="Cosa disegnare")
    @requires_module(MODULO_AI)
    async def immagina(self, interaction: discord.Interaction, descrizione: app_commands.Range[str, 3, 500]) -> None:
        await interaction.response.defer(thinking=True)
        await genera(interaction, descrizione)

    @comando_di_gruppo("ai", nome="ingrandisci", descrizione="Ingrandisce e ripulisce un'immagine che carichi.")
    @app_commands.describe(immagine="PNG, JPEG, WEBP o GIF (fino a 8 MB)")
    async def ingrandisci(self, interaction: discord.Interaction, immagine: discord.Attachment) -> None:
        if (immagine.content_type or "").split(";")[0] not in _TIPI_IMMAGINE or immagine.size > MAX_IMAGE_BYTES:
            await interaction.response.send_message(await testo_per(interaction, "ai_images_serve_un_immagine_png_jpeg_webp_o"), ephemeral=True)
            return
        await interaction.response.defer(thinking=True)
        try:
            dati = await leggi_allegato(immagine)
        except discord.HTTPException:
            await interaction.followup.send(await testo_per(interaction, "ai_images_non_riesco_a_scaricare_l_immagine"), ephemeral=True)
            return
        await _manda_ingrandita(interaction, dati)

    @comando_di_gruppo("ai", nome="pacchetto", descrizione="Compra 5 immagini AI in più con le monete del server.")
    @requires_module(MODULO_AI)
    async def pacchetto(self, interaction: discord.Interaction) -> None:
        cfg = await ai_repo.get_config(interaction.guild_id)
        prezzo = cfg.prezzo_pacchetto_immagini
        if prezzo <= 0:
            await interaction.response.send_message(await testo_per(interaction, "ai_images_in_questo_server_i_pacchetti_di"), ephemeral=True)
            return
        if not await leveling_repo.spend_coins(interaction.guild_id, interaction.user.id, prezzo):
            await interaction.response.send_message(await testo_per(interaction, "ai_images_servono_monete", prezzo=prezzo), ephemeral=True)
            return
        totale = await ai_repo.crediti_aggiungi(interaction.guild_id, interaction.user.id, IMMAGINI_PER_PACCHETTO)
        await interaction.response.send_message(
            await testo_per(interaction, "ai_images_fatto_immagini_in_piu_per_monete", immagini_per_pacchetto=IMMAGINI_PER_PACCHETTO, prezzo=prezzo, totale=totale), ephemeral=True,
        )


async def setup(bot: commands.Bot) -> None:
    registra_modulo_ai()
    await bot.add_cog(AiImmaginiCog(bot))
