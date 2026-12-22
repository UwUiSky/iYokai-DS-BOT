"""
cogs/automod/_comandi_regole.py
===============================
/admin-automod: canali e ruoli esenti, azioni, durata del silenzio, violazioni di una persona (AMD-062, 065), stato.
Funzioni coperte: SPEC §6.11-§6.14 (AMD-041, 062, 065)
"""

from __future__ import annotations

import discord
from discord import app_commands

from cogs.automod._comune import (
    MODULE_AUTOMOD, VIOLAZIONI_PER_PAGINA, _VIOLATION_LABELS, etichetta_violazione, _replace_settings,
)
from cogs.moderation._shared import ensure_module_enabled
from core import altre_impostazioni_servizio as altre_servizio, automod_regole_service as regole_service
from core.command_groups import comando_di_gruppo
from core.i18n import lingua_interazione, t, testo_per
from core.repositories.automod_advanced_repo import automod_advanced_repo


class ComandiRegole:
    # ================================================================
    # Eccezioni per canale/ruolo (SPEC.md §6.11/§6.12) — bypassano
    # TUTTI i filtri avanzati sopra, non uno specifico: un canale
    # #shitpost o il ruolo Staff pensati per essere fuori scope
    # dall'automod in generale, non filtro per filtro (altrimenti
    # servirebbero N eccezioni per N filtri, complessità non richiesta)
    # ================================================================
    @comando_di_gruppo(
        "admin-automod",
        nome="channel-add",
        descrizione="Esenta un canale da tutti i filtri AutoMod avanzati.",
        sottogruppo=("esenzioni", "Canali e ruoli esentati dai filtri."),
    )
    async def exempt_channel_add(self, interaction: discord.Interaction, channel: discord.TextChannel) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        if channel.id not in settings.exempt_channel_ids:
            nuova = _replace_settings(settings, exempt_channel_ids=settings.exempt_channel_ids + (channel.id,))
            await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(await testo_per(interaction, "automod_canale_esentato_dai_filtri_avanzati", mention=channel.mention), ephemeral=True)

    @comando_di_gruppo(
        "admin-automod",
        nome="channel-remove",
        descrizione="Rimuove l'esenzione di un canale.",
        sottogruppo=("esenzioni", "Canali e ruoli esentati dai filtri."),
    )
    async def exempt_channel_remove(self, interaction: discord.Interaction, channel: discord.TextChannel) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(
            settings, exempt_channel_ids=tuple(c for c in settings.exempt_channel_ids if c != channel.id)
        )
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(await testo_per(interaction, "automod_esenzione_rimossa_per", mention=channel.mention), ephemeral=True)

    @comando_di_gruppo(
        "admin-automod",
        nome="role-add",
        descrizione="Esenta un ruolo da tutti i filtri AutoMod avanzati.",
        sottogruppo=("esenzioni", "Canali e ruoli esentati dai filtri."),
    )
    async def exempt_role_add(self, interaction: discord.Interaction, role: discord.Role) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        if role.id not in settings.exempt_role_ids:
            nuova = _replace_settings(settings, exempt_role_ids=settings.exempt_role_ids + (role.id,))
            await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(await testo_per(interaction, "automod_ruolo_esentato_dai_filtri_avanzati", mention=role.mention), ephemeral=True)

    @comando_di_gruppo(
        "admin-automod",
        nome="role-remove",
        descrizione="Rimuove l'esenzione di un ruolo.",
        sottogruppo=("esenzioni", "Canali e ruoli esentati dai filtri."),
    )
    async def exempt_role_remove(self, interaction: discord.Interaction, role: discord.Role) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(
            settings, exempt_role_ids=tuple(r for r in settings.exempt_role_ids if r != role.id)
        )
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(await testo_per(interaction, "automod_esenzione_rimossa_per", mention=role.mention), ephemeral=True)

    # ================================================================
    # Azioni configurabili + log (SPEC.md §6.13/§6.14)
    # ================================================================
    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="actions-set",
        descrizione="Configura quali azioni eseguire quando un filtro avanzato scatta.",
    )
    @app_commands.describe(
        violation="Quale filtro", delete="Cancella il messaggio", warn="Assegna un warn",
        mute="Timeout temporaneo (durata: /admin-automod mute-duration)", ban="Banna l'utente",
        kick="Espelle l'utente",
    )
    @app_commands.choices(
        violation=[app_commands.Choice(name=label, value=key) for key, label in _VIOLATION_LABELS.items()]
    )
    async def actions_set(
        self,
        interaction: discord.Interaction,
        violation: app_commands.Choice[str],
        delete: bool = True,
        warn: bool = False,
        mute: bool = False,
        ban: bool = False,
        kick: bool = False,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        scelte = tuple(
            nome
            for nome, attiva in (("delete", delete), ("warn", warn), ("mute", mute), ("kick", kick), ("ban", ban))
            if attiva
        )
        await altre_servizio.imposta_azioni_del_filtro(interaction.guild.id, violation.value, scelte, interaction.user.id)
        lingua = await lingua_interazione(interaction)
        await interaction.response.send_message(
            t("amfil_azioni_impostate", lingua, name=violation.name, azioni=", ".join(scelte) or t("amfil_nessuna", lingua)),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod",
        nome="mute-duration",
        descrizione="Imposta la durata del timeout usato dall'azione 'mute' dell'AutoMod.",
    )
    @app_commands.describe(seconds="Durata in secondi (max 28 giorni, limite di Discord)")
    async def mute_duration(self, interaction: discord.Interaction, seconds: int) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        limite = 28 * 24 * 3600
        if seconds <= 0 or seconds > limite:
            await interaction.response.send_message(
                await testo_per(interaction, "automod_la_durata_deve_essere_tra", limite=limite),
                ephemeral=True,
            )
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        await automod_advanced_repo.save_settings(_replace_settings(settings, mute_duration_seconds=seconds))
        await regole_service.cambia_durata_mute(interaction.guild.id, settings.mute_duration_seconds, seconds)
        await interaction.response.send_message(await testo_per(interaction, "automod_durata_del_mute_automod_impostata", seconds=seconds), ephemeral=True)

    @comando_di_gruppo(
        "admin-automod",
        nome="violazioni",
        descrizione="Mostra le violazioni AutoMod di un utente, a pagine.",
    )
    @app_commands.describe(utente="L'utente", pagina="Numero di pagina (10 violazioni per pagina)")
    async def violazioni(
        self,
        interaction: discord.Interaction,
        utente: discord.User,
        pagina: app_commands.Range[int, 1, 1000] = 1,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        righe, totale = await automod_advanced_repo.get_user_actions(
            interaction.guild.id, utente.id, VIOLAZIONI_PER_PAGINA, (pagina - 1) * VIOLAZIONI_PER_PAGINA
        )
        if not righe:
            testo = (await testo_per(interaction, "amfil_nessuna_violazione") if totale == 0
                     else await testo_per(interaction, "amfil_no_pagina", pagina=pagina))
            await interaction.response.send_message(testo, ephemeral=True)
            return
        pagine = -(-totale // VIOLAZIONI_PER_PAGINA)
        lingua = await lingua_interazione(interaction)
        elenco = "\n".join(
            t(
                "amfil_riga_violazione", lingua, id=r["id"], data=discord.utils.format_dt(r["created_at"], "f"),
                etichetta=etichetta_violazione(r["violation"], lingua), canale=r["channel_id"],
                azioni=", ".join(r["actions_taken"]) or t("amfil_nessuna_azione", lingua),
            )
            for r in righe
        )
        await interaction.response.send_message(
            t("amfil_violazioni_di", lingua, utente=discord.utils.escape_markdown(str(utente)), totale=totale,
              pagina=pagina, pagine=pagine, elenco=elenco),
            ephemeral=True,
            allowed_mentions=discord.AllowedMentions.none(),
        )

    @comando_di_gruppo(
        "admin-automod",
        nome="violazione-togli",
        descrizione="Toglie una violazione dal registro AutoMod.",
    )
    @app_commands.describe(numero="Il numero della violazione (quello dopo # in /admin-automod violazioni)")
    async def violazione_togli(
        self, interaction: discord.Interaction, numero: app_commands.Range[int, 1, 2_147_483_647]
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        tolta = await automod_advanced_repo.delete_action(interaction.guild.id, numero)
        await interaction.response.send_message(
            await testo_per(interaction, "automod_violazione_tolta_dal_registro_il", numero=numero)
            if tolta
            else await testo_per(interaction, "automod_non_nessuna_violazione_in_questo", numero=numero),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod",
        nome="log-channel",
        descrizione="Imposta il canale dove pubblicare il log delle azioni AutoMod avanzate.",
    )
    async def log_channel(self, interaction: discord.Interaction, channel: discord.TextChannel) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        await automod_advanced_repo.save_settings(_replace_settings(settings, log_channel_id=channel.id))
        await interaction.response.send_message(await testo_per(interaction, "automod_canale_di_log_automod_impostato", mention=channel.mention), ephemeral=True)

    @comando_di_gruppo(
        "admin-automod",
        nome="status",
        descrizione="Mostra la configurazione attuale dei filtri AutoMod avanzati.",
    )
    async def status(self, interaction: discord.Interaction) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        c = settings.config
        lingua = await lingua_interazione(interaction)

        def on(valore: bool) -> str:  # ON/OFF resta uguale in ogni lingua
            return "ON" if valore else "OFF"

        spento = t("amfil_spento", lingua)
        sino = lambda v: t("anuke_si" if v else "anuke_no", lingua)  # noqa: E731
        lt, mt = c.link_nel_tempo, c.menzioni_nel_tempo
        righe = [
            t("amstat_link", lingua, mode=c.anti_link.mode),
            t("amstat_spam_msg", lingua, on=on(c.anti_spam_messages.enabled), max=c.anti_spam_messages.max_count, sec=c.anti_spam_messages.window_seconds),
            t("amstat_spam_emoji", lingua, on=on(c.anti_spam_emoji.enabled), max=c.anti_spam_emoji.max_count),
            t("amstat_spam_sticker", lingua, on=on(c.anti_spam_sticker.enabled), max=c.anti_spam_sticker.max_count, sec=c.anti_spam_sticker.window_seconds),
            t("amstat_caps", lingua, on=on(c.anti_caps.enabled), p=c.anti_caps.threshold_percent),
            t("amstat_zalgo", lingua, on=on(c.anti_zalgo_enabled)),
            t("amstat_phishing", lingua, on=on(c.anti_phishing_enabled), acc=on(c.phishing_accorciatori), adulti=on(c.phishing_inviti_adulti)),
            t("amstat_forma", lingua, a_capo=c.max_a_capo or spento, car=c.max_lunghezza or spento, spoiler=c.max_spoiler or spento),
            t("amstat_mention", lingua, on=on(c.anti_mass_mention.enabled), max=c.anti_mass_mention.max_count),
            t("amstat_allegati", lingua, on=on(c.anti_attachment_spam.enabled), max=c.anti_attachment_spam.max_count, sec=c.anti_attachment_spam.window_seconds),
            t("amstat_ripetuti", lingua, rip=c.max_ripetuti or spento, min=c.min_caratteri or spento),
            t("amstat_tempo", lingua, on_l=on(lt.enabled), max_l=lt.max_count, sec_l=lt.window_seconds,
              on_m=on(mt.enabled), max_m=mt.max_count, sec_m=mt.window_seconds),
            t("amstat_embed", lingua, embed=sino(c.controlla_embed), inoltri=sino(c.controlla_inoltrati),
              est=", ".join(c.estensioni_vietate) or t("amfil_nessuna", lingua), pericolosi=sino(c.file_pericolosi)),
            t("amstat_canali", lingua, media=len(c.canali_solo_media), senza=len(c.canali_senza_allegati)),
            t("amstat_canali_esenti", lingua, n=len(settings.exempt_channel_ids)),
            t("amstat_ruoli_esenti", lingua, n=len(settings.exempt_role_ids)),
            t("amstat_log", lingua, valore=f"<#{settings.log_channel_id}>" if settings.log_channel_id else t("amstat_non_impostato", lingua)),
        ]
        await interaction.response.send_message("\n".join(righe), ephemeral=True)
