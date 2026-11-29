"""
cogs/utility/custom_command_requests.py
===========================================
Custom Commands — sistema di RICHIESTA (SPEC.md §14.8, "progettato
in dettaglio" nello schema originale). Un membro, da QUALUNQUE server
dove il bot è presente, propone un nuovo comando tramite un modal —
la richiesta arriva SEMPRE al server principale dello sviluppatore
(config.MAIN_GUILD_ID), mai al server del membro stesso (distinto dal
Suggestion System di §14.14, che è l'opposto: va al server cliente).

Nessun gate is_module_active_for_guild: è uno strumento rivolto allo
sviluppatore, non una feature che un admin di un server cliente
attiva o disattiva per i propri membri — sempre disponibile ovunque
il bot sia presente, come un modulo di contatto/feedback.
"""

# I comandi creati dal server stanno in cogs/utility/custom_commands.py (NF-09);
# qui restano le richieste di comandi nuovi al proprietario del bot.

from __future__ import annotations

import logging
from datetime import datetime, timezone

import discord
from discord import app_commands
from discord.ext import commands

from core.command_groups import CogConGruppi, comando_di_gruppo
from core.config import config
from core.database import db
from core.i18n import lingua_interazione, lingua_risposta, t, testo_per
from core.repositories.custom_command_request_repo import (
    CustomCommandRequest,
    custom_command_request_repo,
)
from core.suggestion_logic import APPROVED, PENDING, REJECTED, can_decide
from core.ui_base import BaseModal, BaseView
from core.ripristino_differito import ripristina_in_background

logger = logging.getLogger("iyokai.custom_command_requests")

SETTING_REQUESTS_CHANNEL = "custom_command_requests_channel_id"
BUTTON_CUSTOM_ID_PREFIX = "iyokai_ccr"


def _build_embed(request: CustomCommandRequest, lingua: str = "it") -> discord.Embed:
    colori = {
        PENDING: discord.Color.blurple(),
        APPROVED: discord.Color.green(),
        REJECTED: discord.Color.red(),
    }
    etichette = {stato: t(f"custom_command_requests_stato_{stato}", lingua) for stato in (PENDING, APPROVED, REJECTED)}

    embed = discord.Embed(
        title=t("custom_command_requests_richiesta_comando", lingua, command_name=request.command_name),
        color=colori[request.status],
    )
    embed.add_field(name=t("custom_command_requests_descrizione", lingua), value=request.description, inline=False)
    embed.add_field(name=t("custom_command_requests_esempio_d_uso", lingua), value=f"`{request.example}`", inline=False)
    embed.add_field(
        name=t("custom_command_requests_server_richiedente", lingua),
        value=f"{request.requester_guild_name} (`{request.requester_guild_id}`)",
        inline=True,
    )
    embed.add_field(
        name=t("banappeal_utente", lingua),
        value=f"{request.username_snapshot} (<@{request.user_id}>, `{request.user_id}`)",
        inline=True,
    )
    embed.add_field(name=t("ricerca_stato", lingua), value=etichette[request.status], inline=True)
    embed.timestamp = request.created_at
    return embed


class CustomCommandRequestModal(BaseModal):
    """La finestra per chiedere un nuovo comando. I testi dei campi sono nella lingua di chi la apre."""

    def __init__(self, cog: "CustomCommandRequestsCog", lingua: str = "it") -> None:
        super().__init__(title=t("custom_command_requests_richiedi_un_nuovo_comando", lingua))
        self.cog = cog
        # discord.ui.Label che avvolge il TextInput — pattern corretto e non deprecato,
        # stesso schema già verificato e in uso in StaffReplyModal (cogs/security/spam_trap.py).
        self.command_name_label = discord.ui.Label(
            text=t("custom_command_requests_nome_del_comando", lingua),
            component=discord.ui.TextInput(placeholder=t("custom_command_requests_esempio", lingua), max_length=100),
        )
        self.description_label = discord.ui.Label(
            text=t("custom_command_requests_descrizione", lingua),
            component=discord.ui.TextInput(style=discord.TextStyle.paragraph, max_length=500),
        )
        self.example_label = discord.ui.Label(
            text=t("custom_command_requests_esempio_d_uso", lingua),
            component=discord.ui.TextInput(placeholder=t("custom_command_requests_esempio_parametro", lingua), max_length=200),
        )
        for etichetta in (self.command_name_label, self.description_label, self.example_label):
            self.add_item(etichetta)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.cog.handle_modal_submit(
            interaction,
            command_name=self.command_name_label.component.value,
            description=self.description_label.component.value,
            example=self.example_label.component.value,
        )


class CustomCommandRequestsCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    def _build_decision_view(self, request_id: int, lingua: str = "it") -> discord.ui.View:
        view = BaseView(timeout=None)

        approve_button: discord.ui.Button = discord.ui.Button(
            label=t("verify_paese_bottone_approva", lingua),
            style=discord.ButtonStyle.success,
            custom_id=f"{BUTTON_CUSTOM_ID_PREFIX}:approve:{request_id}",
        )
        approve_button.callback = self._make_decision_callback(request_id, APPROVED)
        view.add_item(approve_button)

        reject_button: discord.ui.Button = discord.ui.Button(
            label=t("verify_paese_bottone_rifiuta", lingua),
            style=discord.ButtonStyle.danger,
            custom_id=f"{BUTTON_CUSTOM_ID_PREFIX}:reject:{request_id}",
        )
        reject_button.callback = self._make_decision_callback(request_id, REJECTED)
        view.add_item(reject_button)

        return view

    def _make_decision_callback(self, request_id: int, new_status: str):
        async def callback(interaction: discord.Interaction) -> None:
            await self._handle_decision(interaction, request_id, new_status)

        return callback

    async def _handle_decision(
        self, interaction: discord.Interaction, request_id: int, new_status: str
    ) -> None:
        # La decisione è riservata allo staff del server PRINCIPALE
        # (quello dello sviluppatore) — non del server del membro che
        # ha fatto la richiesta, che non è nemmeno chi vede questo
        # messaggio.
        if (
            not isinstance(interaction.user, discord.Member)
            or not interaction.user.guild_permissions.manage_guild
        ):
            await interaction.response.send_message(
                await testo_per(interaction, "customcomman_solo_lo_staff_puo_decidere"), ephemeral=True
            )
            return

        request = await custom_command_request_repo.get_request(request_id)
        if request is None:
            await interaction.response.send_message(
                await testo_per(interaction, "customcomman_questa_richiesta_non_esiste_piu"), ephemeral=True
            )
            return

        if not can_decide(request.status):
            await interaction.response.send_message(
                await testo_per(interaction, "customcomman_questa_richiesta_gia_stata_decisa"), ephemeral=True
            )
            return

        deciso = await custom_command_request_repo.set_status(
            request_id,
            new_status,
            decided_by=interaction.user.id,
            decided_at=datetime.now(timezone.utc),
        )
        if not deciso:  # M 10.9: un altro dello staff ha deciso un istante prima
            await interaction.response.send_message(
                await testo_per(interaction, "customcomman_questa_richiesta_gia_stata_decisa"), ephemeral=True
            )
            return

        request_aggiornata = await custom_command_request_repo.get_request(request_id)
        embed = _build_embed(request_aggiornata, lingua=await lingua_interazione(interaction, pubblica=True))
        view_disabilitata = BaseView(timeout=None)
        await interaction.response.edit_message(embed=embed, view=view_disabilitata)

        # Notifica di ritorno al richiedente, come previsto dallo
        # schema originale.
        try:
            richiedente = self.bot.get_user(request.user_id) or await self.bot.fetch_user(
                request.user_id
            )
            lingua = await lingua_risposta(interaction.guild.id if interaction.guild else None, request.user_id)
            esito = t("custom_command_requests_approvata" if new_status == APPROVED else "custom_command_requests_rifiutata", lingua)
            await richiedente.send(
                t("custom_command_requests_richiesta_decisa", lingua, command_name=request.command_name, esito=esito),
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except discord.HTTPException:
            logger.warning(
                "Impossibile notificare il richiedente %s dell'esito della "
                "richiesta #%s (DM chiusi?).",
                request.user_id,
                request_id,
            )

    async def handle_modal_submit(
        self,
        interaction: discord.Interaction,
        command_name: str,
        description: str,
        example: str,
    ) -> None:
        guild = self.bot.get_guild(config.MAIN_GUILD_ID)
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "customcomman_il_server_principale_non_raggiungibile"),
                ephemeral=True,
            )
            return

        channel_id = await db.get_guild_setting(guild.id, SETTING_REQUESTS_CHANNEL)
        channel = guild.get_channel(channel_id) if channel_id else None
        if not isinstance(channel, discord.TextChannel):
            await interaction.response.send_message(
                await testo_per(interaction, "customcomman_il_sistema_di_richiesta_comandi"),
                ephemeral=True,
            )
            return

        # LIM-25: salvataggio e pubblicazione sono più chiamate: defer subito.
        await interaction.response.defer(ephemeral=True)
        request_id = await custom_command_request_repo.create_request(
            requester_guild_id=interaction.guild.id if interaction.guild else 0,
            requester_guild_name=interaction.guild.name if interaction.guild else "DM",
            user_id=interaction.user.id,
            username_snapshot=str(interaction.user),
            command_name=command_name,
            description=description,
            example=example,
        )
        request = await custom_command_request_repo.get_request(request_id)
        embed = _build_embed(request, lingua=await lingua_interazione(interaction, pubblica=True))
        view = self._build_decision_view(request_id, lingua=await lingua_interazione(interaction, pubblica=True))

        try:
            messaggio = await channel.send(embed=embed, view=view)
        except discord.HTTPException:
            # Una richiesta senza messaggio non la vedrebbe nessuno: si toglie.
            await custom_command_request_repo.delete_request(request_id)
            await interaction.followup.send(
                await testo_per(interaction, "customcomman_non_stato_possibile_inviare_la"),
                ephemeral=True,
            )
            return

        await custom_command_request_repo.set_message_id(request_id, messaggio.id)
        self.bot.add_view(view, message_id=messaggio.id)

        await interaction.followup.send(
            await testo_per(interaction, "customcomman_richiesta_inviata_riceverai_un_dm"), ephemeral=True
        )

    # ================================================================
    # Comandi
    # ================================================================
    @comando_di_gruppo(
        "utility", nome="richiedi-comando", descrizione="Proponi un nuovo comando per il bot."
    )
    async def request_custom_command(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_modal(CustomCommandRequestModal(self, await lingua_interazione(interaction)))

    @comando_di_gruppo(
        "owner",
        nome="richieste-canale",
        descrizione="Imposta il canale delle richieste (solo nel server principale).",
        sottogruppo=("system", "Sistema: codice, annunci, statistiche"),
    )
    @app_commands.describe(channel="Il canale dove pubblicare le richieste")
    async def setup_requests_channel(
        self, interaction: discord.Interaction, channel: discord.TextChannel
    ) -> None:
        if interaction.guild is None or interaction.guild.id != config.MAIN_GUILD_ID:
            await interaction.response.send_message(
                await testo_per(interaction, "customcomman_questo_comando_va_usato_nel"), ephemeral=True
            )
            return

        await db.set_guild_setting(interaction.guild.id, SETTING_REQUESTS_CHANNEL, channel.id)
        await interaction.response.send_message(
            await testo_per(interaction, "customcomman_le_richieste_di_comandi_verranno", mention=channel.mention), ephemeral=True
        )


async def setup(bot: commands.Bot) -> None:
    cog = CustomCommandRequestsCog(bot)
    await bot.add_cog(cog)

    async def ripristina_view() -> None:
        for request in await custom_command_request_repo.list_pending():
            view = cog._build_decision_view(request.id)
            bot.add_view(view, message_id=request.message_id)

    # Le view dei messaggi già pubblicati si rimettono in background: il setup() non legge il database.
    ripristina_in_background("custom_command_requests", ripristina_view)
