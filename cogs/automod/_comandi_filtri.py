"""
cogs/automod/_comandi_filtri.py
===============================
/admin-automod-filtri e affini: link, spam, maiuscole, phishing, messaggi, contenuto, canali solo media, emergenza.
Funzioni coperte: SPEC §6.3-§6.10 (AMD-001, 004, 006, 007, 022-024), NF-31, SIC-042
"""

from __future__ import annotations

import discord
from discord import app_commands

from cogs.automod._comune import (
    MODULE_AUTOMOD, MAX_LUNGHEZZA_DOMINIO, MAX_FINESTRA_SECONDI, MAX_CANALI_MEDIA, _replace_settings,
)
from cogs.moderation._shared import ensure_module_enabled
from core import channel_router as router, automod_emergenza as emergenza_logic
from core.automod_advanced_logic import (
    AntiLinkConfig, CapsFilterConfig, MAX_DOMINI_LISTA, RateFilterConfig, ThresholdFilterConfig, MAX_ESTENSIONI,
    pulisci_estensioni, normalize_domain,
)
from core.command_groups import comando_di_gruppo
from core.config_schema import ImpostazioneNonValida
from core.i18n import lingua_interazione, t, testo_per
from core.phishing_azione_logic import SCELTE as SCELTE_PHISHING_EXTRA
from core.phishing_list_fetcher import lista_phishing
from core.phishing_logic import CATEGORIE_SITI
from core.repositories.automod_advanced_repo import automod_advanced_repo
from core.repositories.output_channel_repo import output_channel_repo


class ComandiFiltri:
    # ================================================================
    # Filtri avanzati lato bot (SPEC.md §6.3-§6.10)
    # ================================================================
    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="anti-link-mode",
        descrizione="Imposta la modalità del filtro link.",
    )
    @app_commands.describe(mode="off = spento, whitelist = solo i domini elencati, blacklist = blocca i domini elencati")
    @app_commands.choices(
        mode=[
            app_commands.Choice(name="Disattivato", value="off"),
            app_commands.Choice(name="Whitelist", value="whitelist"),
            app_commands.Choice(name="Blacklist", value="blacklist"),
        ]
    )
    async def anti_link_mode(self, interaction: discord.Interaction, mode: app_commands.Choice[str]) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(settings, anti_link=AntiLinkConfig(
            mode=mode.value, whitelist=settings.config.anti_link.whitelist, blacklist=settings.config.anti_link.blacklist,
        ))
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(await testo_per(interaction, "automod_modalita_anti_link_impostata_su", name=mode.name), ephemeral=True)

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="anti-link-domain",
        descrizione="Aggiunge o rimuove un dominio dalla whitelist/blacklist link.",
    )
    @app_commands.describe(action="add o remove", lista="whitelist o blacklist", domain="Il dominio, es. esempio.com")
    @app_commands.choices(
        action=[app_commands.Choice(name="Aggiungi", value="add"), app_commands.Choice(name="Rimuovi", value="remove")],
        lista=[app_commands.Choice(name="Whitelist", value="whitelist"), app_commands.Choice(name="Blacklist", value="blacklist")],
    )
    async def anti_link_domain(
        self,
        interaction: discord.Interaction,
        action: app_commands.Choice[str],
        lista: app_commands.Choice[str],
        domain: app_commands.Range[str, 1, MAX_LUNGHEZZA_DOMINIO],
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        # Si salva il solo nome host: "https://www.Evil.com:443/x" e
        # "evil.com" sono la stessa voce.
        dominio = normalize_domain(domain)
        if not dominio:
            await interaction.response.send_message(
                await testo_per(interaction, "automod_non_riconosco_un_dominio_in"),
                ephemeral=True,
            )
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        attuale = settings.config.anti_link.whitelist if lista.value == "whitelist" else settings.config.anti_link.blacklist

        if action.value == "add":
            if dominio not in attuale and len(attuale) >= MAX_DOMINI_LISTA:
                await interaction.response.send_message(
                    await testo_per(interaction, "automod_la_ha_gia_domini_il", v1=lista.name.lower(), v2=MAX_DOMINI_LISTA),
                    ephemeral=True,
                )
                return
            aggiornata = tuple(attuale) if dominio in attuale else tuple(attuale) + (dominio,)
        else:
            aggiornata = tuple(d for d in attuale if d != dominio)

        nuovo_link_config = AntiLinkConfig(
            mode=settings.config.anti_link.mode,
            whitelist=aggiornata if lista.value == "whitelist" else settings.config.anti_link.whitelist,
            blacklist=aggiornata if lista.value == "blacklist" else settings.config.anti_link.blacklist,
        )
        await automod_advanced_repo.save_settings(_replace_settings(settings, anti_link=nuovo_link_config))
        await interaction.response.send_message(
            await testo_per(interaction, "automod_dominio", dominio=dominio, v2=(await testo_per(interaction, "automod_aggiunto")) if action.value == 'add' else (await testo_per(interaction, "automod_rimosso_da")), name=lista.name),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="anti-spam-messages",
        descrizione="Configura l'anti-spam messaggi (troppi messaggi in poco tempo).",
    )
    @app_commands.describe(enabled="Attiva/disattiva", max_messages="Numero massimo consentito", seconds="Finestra in secondi (da 1 a 300)")
    async def anti_spam_messages(
        self,
        interaction: discord.Interaction,
        enabled: bool,
        max_messages: int = 5,
        seconds: app_commands.Range[int, 1, MAX_FINESTRA_SECONDI] = 10,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(
            settings,
            anti_spam_messages=RateFilterConfig(enabled=enabled, max_count=max_messages, window_seconds=seconds),
        )
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(
            await testo_per(interaction, "automod_anti_spam_messaggi_max_ogni", v1=(await testo_per(interaction, "greetings_attivato")) if enabled else (await testo_per(interaction, "greetings_disattivato")), max_messages=max_messages, seconds=seconds),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="anti-spam-emoji",
        descrizione="Configura l'anti-spam emoji (troppe emoji in un messaggio).",
    )
    @app_commands.describe(enabled="Attiva/disattiva", max_emoji="Numero massimo di emoji per messaggio")
    async def anti_spam_emoji(self, interaction: discord.Interaction, enabled: bool, max_emoji: int = 5) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(settings, anti_spam_emoji=ThresholdFilterConfig(enabled=enabled, max_count=max_emoji))
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(
            await testo_per(interaction, "automod_anti_spam_emoji_max_per", v1=(await testo_per(interaction, "greetings_attivato")) if enabled else (await testo_per(interaction, "greetings_disattivato")), max_emoji=max_emoji),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="anti-spam-sticker",
        descrizione="Configura l'anti-spam sticker (troppi sticker in poco tempo).",
    )
    @app_commands.describe(enabled="Attiva/disattiva", max_sticker="Numero massimo consentito", seconds="Finestra in secondi (da 1 a 300)")
    async def anti_spam_sticker(
        self,
        interaction: discord.Interaction,
        enabled: bool,
        max_sticker: int = 3,
        seconds: app_commands.Range[int, 1, MAX_FINESTRA_SECONDI] = 30,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(
            settings,
            anti_spam_sticker=RateFilterConfig(enabled=enabled, max_count=max_sticker, window_seconds=seconds),
        )
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(
            await testo_per(interaction, "automod_anti_spam_sticker_max_ogni", v1=(await testo_per(interaction, "greetings_attivato")) if enabled else (await testo_per(interaction, "greetings_disattivato")), max_sticker=max_sticker, seconds=seconds),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="anti-caps",
        descrizione="Configura l'anti-caps (troppo maiuscolo).",
    )
    @app_commands.describe(enabled="Attiva/disattiva", percent="Percentuale di lettere maiuscole per far scattare il filtro", min_length="Lunghezza minima del messaggio (in lettere) da valutare")
    async def anti_caps(
        self, interaction: discord.Interaction, enabled: bool, percent: int = 70, min_length: int = 10
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(
            settings, anti_caps=CapsFilterConfig(enabled=enabled, threshold_percent=percent, min_length=min_length)
        )
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(
            await testo_per(interaction, "automod_anti_caps_soglia_min_lettere", v1=(await testo_per(interaction, "greetings_attivato")) if enabled else (await testo_per(interaction, "greetings_disattivato")), percent=percent, min_length=min_length),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="anti-zalgo",
        descrizione="Attiva o disattiva l'anti-zalgo (testo con segni diacritici anomali).",
    )
    @app_commands.describe(enabled="Attiva/disattiva")
    async def anti_zalgo(self, interaction: discord.Interaction, enabled: bool) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(settings, anti_zalgo_enabled=enabled)
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(await testo_per(interaction, "automod_anti_zalgo", v1=(await testo_per(interaction, "greetings_attivato")) if enabled else (await testo_per(interaction, "greetings_disattivato"))), ephemeral=True)

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="phishing",
        descrizione="Attiva o disattiva il blocco dei link di phishing (finti regali, finti login).",
    )
    @app_commands.describe(
        enabled="Attiva/disattiva",
        canale_log="Canale o forum dove scrivere ogni link bloccato (vuoto: il log dell'AutoMod)",
        accorciatori="Blocca anche gli accorciatori di link (bit.ly, tinyurl...); vuoto: non cambia",
        inviti_adulti="Blocca anche gli inviti a server per adulti; vuoto: non cambia",
        siti="Blocca siti che catturano l'IP, per adulti o malware; «nessuno» li spegne",
        link_pericolosi="Controlla ogni link con liste e servizi di sicurezza; vuoto: non cambia",
        azione_extra="Sanzione in più oltre alla cancellazione (mai sullo staff); vuoto: non cambia",
    )
    @app_commands.choices(siti=[
        app_commands.Choice(name="Nessuno", value="nessuno"),
        app_commands.Choice(name="Cattura dell'IP", value="ip_logger"),
        app_commands.Choice(name="Per adulti", value="adulti"),
        app_commands.Choice(name="Malware", value="malware"),
        app_commands.Choice(name="Tutti", value="tutti"),
    ], link_pericolosi=[
        app_commands.Choice(name="Spento", value="0"),
        app_commands.Choice(name="Solo i pericolosi", value="1"),
        app_commands.Choice(name="Anche i sospetti", value="2"),
    ], azione_extra=[
        app_commands.Choice(name="nessuna", value="nessuna"),
        *(app_commands.Choice(name=n, value=n) for n in SCELTE_PHISHING_EXTRA),
    ])
    async def anti_phishing(
        self,
        interaction: discord.Interaction,
        enabled: bool,
        canale_log: discord.TextChannel | discord.ForumChannel | None = None,
        accorciatori: bool | None = None,
        inviti_adulti: bool | None = None,
        azione_extra: str | None = None,
        siti: app_commands.Choice[str] | None = None,
        link_pericolosi: app_commands.Choice[str] | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        if canale_log is not None:
            await output_channel_repo.imposta(interaction.guild.id, router.TIPO_PHISHING, canale_log.id)
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        cambi = {"anti_phishing_enabled": enabled}
        if accorciatori is not None:
            cambi["phishing_accorciatori"] = accorciatori
        if inviti_adulti is not None:
            cambi["phishing_inviti_adulti"] = inviti_adulti
        if siti is not None:  # AMD-031: una scelta sola per volta; «tutti» le accende tutte, «nessuno» le spegne
            cambi["phishing_siti"] = (
                () if siti.value == "nessuno" else CATEGORIE_SITI if siti.value == "tutti" else (siti.value,)
            )
        if link_pericolosi is not None:  # AMD-030
            cambi["link_pericolosi"] = int(link_pericolosi.value)
        if azione_extra is not None:
            cambi["phishing_azione_extra"] = "" if azione_extra == "nessuna" else azione_extra  # SIC-041
        nuova = _replace_settings(settings, **cambi)
        await automod_advanced_repo.save_settings(nuova)
        if enabled:
            lista_phishing.aggiorna_se_serve()
        c = nuova.config
        lingua = await lingua_interazione(interaction)
        await interaction.response.send_message(
            t(
                "amphi_riepilogo", lingua,
                stato=t("amphi_attivato" if enabled else "amphi_disattivato", lingua),
                accorciatori=t("amphi_bloccati" if c.phishing_accorciatori else "amphi_permessi", lingua),
                adulti=t("amphi_bloccati" if c.phishing_inviti_adulti else "amphi_permessi", lingua),
                siti=", ".join(c.phishing_siti) or t("amphi_permessi", lingua),
                link=t(f"amphi_link_{c.link_pericolosi}", lingua),
                extra=c.phishing_azione_extra or t("amphi_nessuna", lingua),
                canale=t("amphi_canale", lingua, canale=canale_log.mention) if canale_log is not None else "",
            ),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="forma-testo",
        descrizione="Limiti sulla forma del messaggio: a-capo, lunghezza, spoiler (0 = spento).",
    )
    @app_commands.describe(
        max_a_capo="Massimo di righe a capo (muri di testo); 0 = spento",
        max_lunghezza="Massimo di caratteri per messaggio; 0 = spento",
        max_spoiler="Massimo di pezzi ||nascosti||; 0 = spento",
    )
    async def forma_testo(
        self,
        interaction: discord.Interaction,
        max_a_capo: app_commands.Range[int, 0, 200] | None = None,
        max_lunghezza: app_commands.Range[int, 0, 4000] | None = None,
        max_spoiler: app_commands.Range[int, 0, 100] | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        c = settings.config
        nuovi = {
            "max_a_capo": c.max_a_capo if max_a_capo is None else max_a_capo,
            "max_lunghezza": c.max_lunghezza if max_lunghezza is None else max_lunghezza,
            "max_spoiler": c.max_spoiler if max_spoiler is None else max_spoiler,
        }
        await automod_advanced_repo.save_settings(_replace_settings(settings, **nuovi))
        lingua = await lingua_interazione(interaction)
        nomi = {
            "max_a_capo": t("amfil_limite_a_capo", lingua),
            "max_lunghezza": t("amfil_limite_caratteri", lingua),
            "max_spoiler": t("amfil_limite_spoiler", lingua),
        }
        righe = [f"{nomi[k]}: {v if v else t('amfil_spento', lingua)}" for k, v in nuovi.items()]
        await interaction.response.send_message(t("amfil_limiti_salvati", lingua, righe="; ".join(righe)), ephemeral=True)

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="messaggi",
        descrizione="Ripetuti, troppo corti, link e menzioni contati nel tempo (0 = spento).",
    )
    @app_commands.describe(
        max_ripetuti="Stesso testo mandato più di N volte di fila",
        min_caratteri="Messaggi di testo più corti di N caratteri",
        max_link="Più di N link nella finestra",
        finestra_link="Finestra dei link, in secondi",
        max_menzioni="Più di N menzioni nella finestra, su più messaggi",
        finestra_menzioni="Finestra delle menzioni, in secondi",
    )
    async def messaggi(
        self,
        interaction: discord.Interaction,
        max_ripetuti: app_commands.Range[int, 0, 20] | None = None,
        min_caratteri: app_commands.Range[int, 0, 2000] | None = None,
        max_link: app_commands.Range[int, 0, 50] | None = None,
        finestra_link: app_commands.Range[int, 1, MAX_FINESTRA_SECONDI] | None = None,
        max_menzioni: app_commands.Range[int, 0, 100] | None = None,
        finestra_menzioni: app_commands.Range[int, 1, MAX_FINESTRA_SECONDI] | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        c = settings.config
        cambi = {}
        if max_ripetuti is not None:
            cambi["max_ripetuti"] = max_ripetuti
        if min_caratteri is not None:
            cambi["min_caratteri"] = min_caratteri
        if max_link is not None or finestra_link is not None:
            massimo = c.link_nel_tempo.max_count if max_link is None else max_link
            cambi["link_nel_tempo"] = RateFilterConfig(
                enabled=massimo > 0 if max_link is not None else c.link_nel_tempo.enabled,
                max_count=massimo or c.link_nel_tempo.max_count,
                window_seconds=finestra_link or c.link_nel_tempo.window_seconds,
            )
        if max_menzioni is not None or finestra_menzioni is not None:
            massimo = c.menzioni_nel_tempo.max_count if max_menzioni is None else max_menzioni
            cambi["menzioni_nel_tempo"] = RateFilterConfig(
                enabled=massimo > 0 if max_menzioni is not None else c.menzioni_nel_tempo.enabled,
                max_count=massimo or c.menzioni_nel_tempo.max_count,
                window_seconds=finestra_menzioni or c.menzioni_nel_tempo.window_seconds,
            )
        nuova = _replace_settings(settings, **cambi).config
        await automod_advanced_repo.save_settings(_replace_settings(settings, **cambi))
        link = nuova.link_nel_tempo
        menz = nuova.menzioni_nel_tempo
        lingua = await lingua_interazione(interaction)
        spento = t("amfil_spento", lingua)
        await interaction.response.send_message(
            t(
                "amfil_ripetuti", lingua,
                ripetuti=nuova.max_ripetuti or spento, minimo=nuova.min_caratteri or spento,
                link=t("amfil_piu_di", lingua, max=link.max_count, sec=link.window_seconds) if link.enabled else spento,
                menzioni=t("amfil_piu_di", lingua, max=menz.max_count, sec=menz.window_seconds) if menz.enabled else spento,
            ),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="emergenza",
        descrizione="Blocco dei canali per troppe menzioni e modalità panico dell'AutoMod.",
    )
    @app_commands.describe(
        menzioni_soglia="Blocca i canali se il server riceve più di N menzioni nella finestra (0 = spento, da 5 a 500)",
        menzioni_secondi="Finestra delle menzioni, in secondi (da 5 a 300)",
        menzioni_minuti="Dopo quanti minuti il blocco si toglie da solo (da 1 a 1440)",
        panico="Panico: dopo un'ondata di violazioni, gli account sospetti che violano vanno in timeout",
        panico_utenti="Persone diverse che violano una regola in un minuto per accendere il panico (da 3 a 50)",
    )
    async def emergenza(
        self,
        interaction: discord.Interaction,
        menzioni_soglia: app_commands.Range[int, 0, 500] | None = None,
        menzioni_secondi: app_commands.Range[int, 5, 300] | None = None,
        menzioni_minuti: app_commands.Range[int, 1, 1440] | None = None,
        panico: bool | None = None,
        panico_utenti: app_commands.Range[int, 3, 50] | None = None,
    ) -> None:
        """AMD-057, AMD-071. Il blocco passa dal servizio del blocco totale (stato salvato, si riapre com'era)."""
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        guild = interaction.guild
        puo_gestire = interaction.user.id == guild.owner_id or interaction.user.guild_permissions.manage_guild
        try:  # il blocco chiude tutto il server: lo accende chi potrebbe farlo da sé con `/mod-canali blocco attiva`
            attuale = await emergenza_logic.imposta_config(
                guild.id, interaction.user.id, puo_gestire_server=puo_gestire, menzioni_soglia=menzioni_soglia,
                menzioni_secondi=menzioni_secondi, menzioni_minuti=menzioni_minuti, panico=panico, panico_utenti=panico_utenti,
            )
        except ImpostazioneNonValida as errore:
            await interaction.response.send_message(await testo_per(interaction, errore.chiave), ephemeral=True)
            return
        await interaction.response.send_message(
            await testo_per(
                interaction, "automod_emergenza_stato",
                menzioni=(f"più di {attuale['menzioni_soglia']} in {attuale['menzioni_secondi']}s, blocco di {attuale['menzioni_minuti']} min"
                          if attuale["menzioni_soglia"] else "spento"),
                panico=(f"acceso ({attuale['panico_utenti']} persone in un minuto)" if attuale["panico"] else "spento"),
            ),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="contenuto",
        descrizione="Embed e inoltri controllati dai filtri; tipi di file vietati.",
    )
    @app_commands.describe(
        embed="I filtri dei link leggono anche gli embed del messaggio",
        inoltrati="I filtri di testo leggono anche i messaggi inoltrati",
        estensioni_vietate="Estensioni separate da spazi (es. exe bat scr); «-» svuota la lista",
        file_pericolosi="Togliere programmi, script, pagine attive e file travestiti (acceso di base)",
    )
    async def contenuto(
        self,
        interaction: discord.Interaction,
        embed: bool | None = None,
        inoltrati: bool | None = None,
        estensioni_vietate: app_commands.Range[str, 1, 400] | None = None,
        file_pericolosi: bool | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        cambi = {}
        if embed is not None:
            cambi["controlla_embed"] = embed
        if inoltrati is not None:
            cambi["controlla_inoltrati"] = inoltrati
        if file_pericolosi is not None:
            cambi["file_pericolosi"] = file_pericolosi
        if estensioni_vietate is not None:
            cambi["estensioni_vietate"] = () if estensioni_vietate.strip() == "-" else pulisci_estensioni(estensioni_vietate)
        nuova = _replace_settings(settings, **cambi)
        await automod_advanced_repo.save_settings(nuova)
        c = nuova.config
        lingua = await lingua_interazione(interaction)
        await interaction.response.send_message(
            t(
                "amfil_embed", lingua,
                embed=t("amfil_controllati" if c.controlla_embed else "amfil_ignorati", lingua),
                inoltri=t("amfil_controllati" if c.controlla_inoltrati else "amfil_ignorati", lingua),
                n=len(c.estensioni_vietate), max=MAX_ESTENSIONI,
                elenco=", ".join(c.estensioni_vietate) or t("amfil_nessuna", lingua),
                pericolosi=t("anuke_si" if c.file_pericolosi else "anuke_no", lingua),
            ),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="canale-media",
        descrizione="Canale solo media, senza allegati o normale.",
    )
    @app_commands.describe(canale="Il canale", modo="Cosa vale nel canale")
    @app_commands.choices(
        modo=[
            app_commands.Choice(name="Solo media: senza immagine, file o link si cancella", value="solo_media"),
            app_commands.Choice(name="Senza allegati: solo testo", value="senza_allegati"),
            app_commands.Choice(name="Normale", value="normale"),
        ]
    )
    async def canale_media(
        self, interaction: discord.Interaction, canale: discord.TextChannel, modo: app_commands.Choice[str]
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        media = [i for i in settings.config.canali_solo_media if i != canale.id]
        testo = [i for i in settings.config.canali_senza_allegati if i != canale.id]
        if modo.value == "solo_media":
            media.append(canale.id)
        elif modo.value == "senza_allegati":
            testo.append(canale.id)
        if len(media) > MAX_CANALI_MEDIA or len(testo) > MAX_CANALI_MEDIA:
            await interaction.response.send_message(
                await testo_per(interaction, "automod_al_massimo_canali_per_tipo", v1=MAX_CANALI_MEDIA), ephemeral=True
            )
            return
        await automod_advanced_repo.save_settings(
            _replace_settings(settings, canali_solo_media=tuple(media), canali_senza_allegati=tuple(testo))
        )
        await interaction.response.send_message(f"{canale.mention}: {modo.name.lower()}.", ephemeral=True)

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="anti-mention",
        descrizione="Configura l'anti-mass-mention (troppi utenti taggati in un messaggio).",
    )
    @app_commands.describe(enabled="Attiva/disattiva", max_mentions="Numero massimo di menzioni per messaggio")
    async def anti_mention(self, interaction: discord.Interaction, enabled: bool, max_mentions: int = 5) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(settings, anti_mass_mention=ThresholdFilterConfig(enabled=enabled, max_count=max_mentions))
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(
            await testo_per(interaction, "automod_anti_mass_mention_max_per", v1=(await testo_per(interaction, "greetings_attivato")) if enabled else (await testo_per(interaction, "greetings_disattivato")), max_mentions=max_mentions),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-automod-filtri",
        nome="anti-attachment",
        descrizione="Configura l'anti-attachment-spam (troppi allegati in poco tempo).",
    )
    @app_commands.describe(enabled="Attiva/disattiva", max_attachments="Numero massimo consentito", seconds="Finestra in secondi (da 1 a 300)")
    async def anti_attachment(
        self,
        interaction: discord.Interaction,
        enabled: bool,
        max_attachments: int = 5,
        seconds: app_commands.Range[int, 1, MAX_FINESTRA_SECONDI] = 30,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_AUTOMOD):
            return
        settings = await automod_advanced_repo.get_settings(interaction.guild.id)
        nuova = _replace_settings(
            settings,
            anti_attachment_spam=RateFilterConfig(enabled=enabled, max_count=max_attachments, window_seconds=seconds),
        )
        await automod_advanced_repo.save_settings(nuova)
        await interaction.response.send_message(
            await testo_per(interaction, "automod_anti_attachment_spam_max_ogni", v1=(await testo_per(interaction, "greetings_attivato")) if enabled else (await testo_per(interaction, "greetings_disattivato")), max_attachments=max_attachments, seconds=seconds),
            ephemeral=True,
        )
