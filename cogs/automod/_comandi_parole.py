"""
cogs/automod/_comandi_parole.py
===============================
/admin-automod: parole vietate, inviti e sincronizzazione con Discord.
Funzioni coperte: SPEC §6.1, §6.2 (AMD-013, 026, 027)
"""

from __future__ import annotations

import asyncio

import discord
from discord import app_commands
from discord.ext import commands

from cogs.automod._comune import MODULE_AUTOMOD, MAX_ELENCO_IN_CHAT, PAUSA_SYNC_INVITI, MAX_LUNGHEZZA_PAROLA
from cogs.automod._sync import _sync_guild
from cogs.moderation._shared import ensure_module_enabled
from core.automod_native_logic import MAX_CODICI_INVITO, codice_da_testo, parola_con_modo
from core.command_groups import comando_di_gruppo
from core.database import db
from core.i18n import lingua_interazione, t, testo_errore, testo_per
from core.invio_file import invia_file_su_interazione
from core.repositories.automod_repo import automod_repo


class ComandiParole:
    @comando_di_gruppo(
        "admin-automod",
        nome="add",
        descrizione="Aggiunge una parola vietata.",
        sottogruppo=("parole", "Parole vietate."),
    )
    @app_commands.describe(
        word="La parola da vietare (massimo 60 caratteri)",
        modo="Dove vale: parola intera (predefinito), dentro altre parole, a inizio o a fine parola",
    )
    @app_commands.choices(
        modo=[
            app_commands.Choice(name="parola intera", value="intera"),
            app_commands.Choice(name="anche dentro altre parole", value="dentro"),
            app_commands.Choice(name="a inizio parola", value="inizio"),
            app_commands.Choice(name="a fine parola", value="fine"),
        ]
    )
    async def badword_add(
        self,
        interaction: discord.Interaction,
        word: app_commands.Range[str, 1, MAX_LUNGHEZZA_PAROLA],
        modo: app_commands.Choice[str] | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return

        try:
            voce = parola_con_modo(word, modo.value if modo else "intera")
        except ValueError as errore:
            await interaction.response.send_message(testo_errore(errore, await lingua_interazione(interaction)), ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)
        await automod_repo.add_badword(interaction.guild.id, voce)
        avviso = await _sync_guild(interaction.guild, await lingua_interazione(interaction))

        messaggio = f"Parola `{voce}` aggiunta alla lista vietata."
        if avviso:
            messaggio += f"\n⚠️ {avviso}"
        await interaction.followup.send(messaggio, ephemeral=True)

    @comando_di_gruppo(
        "admin-automod",
        nome="remove",
        descrizione="Rimuove una parola vietata.",
        sottogruppo=("parole", "Parole vietate."),
    )
    @app_commands.describe(word="La parola da rimuovere (massimo 60 caratteri)")
    async def badword_remove(
        self,
        interaction: discord.Interaction,
        word: app_commands.Range[str, 1, MAX_LUNGHEZZA_PAROLA],
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return

        await interaction.response.defer(ephemeral=True)
        await automod_repo.remove_badword(interaction.guild.id, word)
        avviso = await _sync_guild(interaction.guild, await lingua_interazione(interaction))

        messaggio = (
            f"Parola `{word}` rimossa: la regola AutoMod su Discord è "
            f"stata aggiornata subito. Eventuali parole aggiunte a mano "
            f"dallo staff direttamente dal pannello Discord non vengono "
            f"toccate."
        )
        if avviso:
            messaggio += f"\n⚠️ {avviso}"
        await interaction.followup.send(messaggio, ephemeral=True)

    @comando_di_gruppo(
        "admin-automod",
        nome="list",
        descrizione="Mostra le parole vietate configurate.",
        sottogruppo=("parole", "Parole vietate."),
    )
    async def badword_list(self, interaction: discord.Interaction) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return

        config = await automod_repo.get_config(interaction.guild.id)
        if not config.custom_badwords:
            await interaction.response.send_message(
                await testo_per(interaction, "automod_nessuna_parola_vietata_configurata"), ephemeral=True
            )
            return

        totale = len(config.custom_badwords)
        lista = ", ".join(f"`{w}`" for w in config.custom_badwords)
        testo = await testo_per(interaction, "amfil_lista_parole", totale=totale, lista=lista)
        if len(testo) <= MAX_ELENCO_IN_CHAT:
            await interaction.response.send_message(testo, ephemeral=True)
            return

        # Un messaggio tiene 2000 caratteri: un elenco lungo va in un file.
        contenuto = "\n".join(config.custom_badwords).encode("utf-8")
        await invia_file_su_interazione(
            interaction,
            contenuto,
            "parole_vietate.txt",
            contenuto=await testo_per(interaction, "amfil_lista_file", totale=totale),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="invites",
        descrizione="Attiva o disattiva il blocco automatico degli inviti Discord.",
    )
    @app_commands.describe(
        enabled="True per bloccare gli inviti, False per consentirli",
        permetti="Un invito da lasciar passare (link o codice)",
        togli="Un invito da non lasciar più passare (link o codice)",
        propri="True per lasciar passare gli inviti di questo server",
    )
    async def invites(
        self,
        interaction: discord.Interaction,
        enabled: bool | None = None,
        permetti: app_commands.Range[str, 2, 100] | None = None,
        togli: app_commands.Range[str, 2, 100] | None = None,
        propri: bool | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        if enabled is None and permetti is None and togli is None and propri is None:
            await interaction.response.send_message(
                await testo_per(interaction, "automod_scegli_almeno_un_opzione_enabled"), ephemeral=True
            )
            return

        guild_id = interaction.guild.id
        config = await automod_repo.get_config(guild_id)
        codici = list(config.invite_allowed)
        errori: list[str] = []
        for testo, aggiungi in ((permetti, True), (togli, False)):
            if testo is None:
                continue
            codice = codice_da_testo(testo)
            if codice is None:
                errori.append(await testo_per(interaction, "aminv_non_invito", testo=testo[:50]))
            elif aggiungi and codice.lower() not in {c.lower() for c in codici}:
                if len(codici) >= MAX_CODICI_INVITO:
                    errori.append(await testo_per(interaction, "aminv_massimo", max=MAX_CODICI_INVITO))
                else:
                    codici.append(codice)
            elif not aggiungi:
                codici = [c for c in codici if c.lower() != codice.lower()]
        if errori and enabled is None and propri is None and tuple(codici) == config.invite_allowed:
            await interaction.response.send_message("\n".join(errori), ephemeral=True)
            return

        await interaction.response.defer(ephemeral=True)
        if tuple(codici) != config.invite_allowed:
            await automod_repo.set_invite_allowed(guild_id, tuple(codici))
        if propri is not None:
            await automod_repo.set_invite_own(guild_id, propri)
        if enabled is not None:
            await automod_repo.set_block_invites(guild_id, enabled)
        avviso = await _sync_guild(interaction.guild, await lingua_interazione(interaction))

        lingua = await lingua_interazione(interaction)
        parti = []
        if enabled is not None:
            parti.append(t("aminv_blocco", lingua, stato=t("aminv_attivato" if enabled else "aminv_disattivato", lingua)))
        if permetti is not None or togli is not None:
            parti.append(t("aminv_lasciati", lingua, elenco=", ".join(f"`{c}`" for c in codici) if codici else t("aminv_nessuno", lingua)))
        if propri is not None:
            parti.append(t("aminv_propri_passano" if propri else "aminv_propri_bloccati", lingua))
        messaggio = " ".join(parti)
        if errori:
            messaggio += "\n" + "\n".join(errori)
        if avviso:
            messaggio += f"\n⚠️ {avviso}"
        await interaction.followup.send(messaggio, ephemeral=True)

    @comando_di_gruppo(
        "admin-automod",
        nome="sync",
        descrizione="Forza una sincronizzazione manuale delle regole AutoMod.",
    )
    async def sync(self, interaction: discord.Interaction) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return

        await interaction.response.defer(ephemeral=True)
        avviso = await _sync_guild(interaction.guild, await lingua_interazione(interaction))
        await interaction.followup.send(avviso or await testo_per(interaction, "amstat_sync_ok"), ephemeral=True)

    @commands.Cog.listener()
    async def on_invite_create(self, invite: discord.Invite) -> None:
        await self._aggiorna_inviti_propri(invite.guild)

    @commands.Cog.listener()
    async def on_invite_delete(self, invite: discord.Invite) -> None:
        await self._aggiorna_inviti_propri(invite.guild)

    async def _aggiorna_inviti_propri(self, guild) -> None:
        """AMD-027: con «propri» acceso, un invito nuovo o tolto cambia le eccezioni."""
        if not isinstance(guild, discord.Guild):
            return
        if not await db.is_module_active_for_guild(guild.id, MODULE_AUTOMOD):
            return
        config = await automod_repo.get_config(guild.id)
        if not (config.block_invites and config.invite_own):
            return
        # Più inviti in pochi secondi (o la cancellazione dopo un uso) valgono un solo sync.
        if guild.id in self._sync_inviti_in_attesa:
            return
        self._sync_inviti_in_attesa.add(guild.id)
        try:
            await asyncio.sleep(PAUSA_SYNC_INVITI)
        finally:
            self._sync_inviti_in_attesa.discard(guild.id)
        await _sync_guild(guild)
