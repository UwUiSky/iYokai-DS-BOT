"""
cogs/ai/config.py
=================
Il gruppo `/admin-ai` (D26): consenso e interruttore del server, canali spenti,
limiti e tetto di spesa, privacy e memoria, lore con temi pronti, parole
vietate, funzioni automatiche (menzione, bandiere), moderazione con l'AI,
traduzione automatica dei canali, personaggi del server, base di
conoscenza, costruzione del server da una descrizione, stato e uso.
In più il controllo orario delle chiavi con avviso privato all'owner e il
riepilogo giornaliero dell'uso.
Funzioni coperte: SPEC §25.4, §25.7, §25.9, §25.13–§25.20, §25.23, §25.24, §25.35, §25.46, §25.58, §25.75, §25.82, §25.83, §25.96
"""

from __future__ import annotations

import logging

import discord
from discord import app_commands
from discord.ext import commands

import core.channel_router as router
from cogs.ai._comune import (
    NESSUNA_MENZIONE, chiedi, completa_lingue, registra_modulo_ai, richiede_ai, richiesta_da, taglia,
)
from core.ai_cost_logic import GIORNI_PROVA, prova_attiva
from core.ai_impostazioni import (
    MAX_CANALI_SPENTI, MAX_PAROLE_VIETATE, TESTO_CONSENSO, accendi_ai, imposta_canali_spenti, imposta_lore, imposta_parole_vietate,
    imposta_interruttore, imposta_scelte, lore_del_server, spegni_ai,
)
from core.config_schema import ImpostazioneNonValida
from core.ai_router import avviso_chiavi
from core import ai_override_logic as ov
from core.ai_servizio import imposta_manutenzione_ai, imposta_scelte_owner, servizio_ai
from core.ai_testi_logic import INTERRUTTORI, ISTRUZIONI, LINGUE, MAX_LORE_PREMIUM, TEMI, leggi_proposta_server, nome_lingua, testo_lore
from core.bot_ready import attendi_bot_pronto
from core.command_access import Livello, autocomplete_protetto
from core.command_groups import CogConGruppi, SOTTOGRUPPI, comando_di_gruppo
from core.config import config
from core.repositories.ai_repo import ai_repo
from core.repositories.output_channel_repo import output_channel_repo
from core.ui_base import BaseModal, BaseView
from core.giro_periodico import giro_periodico
from core.i18n import lingua_interazione, t, testo_errore, testo_guild, testo_per

logger = logging.getLogger("iyokai.ai_config")

SOTTO_CONOSCENZA = ("conoscenza", "Base di conoscenza usata dall'assistente")
MAX_CONOSCENZA = 50
MAX_CANALI_MODERAZIONE = 10


def _euro(millesimi: int | None) -> str:
    return f"{(millesimi or 0) / 100_000:.2f} €"


class _ConsensoView(BaseView):
    def __init__(self, autore_id: int, lingua: str = "it") -> None:
        super().__init__(timeout=120)
        self.autore_id = autore_id
        self.conferma.label = t("ai_config_acconsento_e_accendo", lingua)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.autore_id:
            await interaction.response.send_message(await testo_per(interaction, "ai_config_solo_chi_ha_avviato_il_comando_puo"), ephemeral=True)
            return False
        return await super().interaction_check(interaction)

    @discord.ui.button(style=discord.ButtonStyle.success)
    async def conferma(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        testo = await accendi_ai(interaction.guild_id, interaction.user.id)
        await interaction.response.edit_message(content=testo, embed=None, view=None)


class _ConoscenzaModal(BaseModal):
    titolo = discord.ui.TextInput(label="-", max_length=100)
    testo = discord.ui.TextInput(label="-", style=discord.TextStyle.paragraph, max_length=1500)

    def __init__(self, lingua: str = "it") -> None:
        super().__init__(title=t("ai_config_modale_conoscenza_titolo", lingua))
        self.titolo.label = t("ai_config_modale_titolo", lingua)
        self.testo.label = t("ai_config_modale_testo", lingua)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        if await ai_repo.conoscenza_conta(interaction.guild_id) >= MAX_CONOSCENZA:
            await interaction.response.send_message(await testo_per(interaction, "ai_config_al_massimo_voci_togline_una_prima", max_conoscenza=MAX_CONOSCENZA), ephemeral=True)
            return
        voce = await ai_repo.conoscenza_aggiungi(
            interaction.guild_id, self.titolo.value.strip(), self.testo.value.strip(), interaction.user.id
        )
        await interaction.response.send_message(await testo_per(interaction, "ai_config_voce_aggiunta", voce=voce), ephemeral=True)


class _CostruisciView(BaseView):
    def __init__(self, autore_id: int, proposta, lingua: str = "it") -> None:
        super().__init__(timeout=300)
        self.annulla.label = t("btn_annulla", lingua)
        self.crea.label = t("ai_config_crea_tutto", lingua)
        self.autore_id = autore_id
        self.proposta = proposta

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.autore_id:
            await interaction.response.send_message(await testo_per(interaction, "ai_config_solo_chi_ha_avviato_il_comando_puo"), ephemeral=True)
            return False
        return await super().interaction_check(interaction)

    @discord.ui.button(style=discord.ButtonStyle.success)
    async def crea(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.edit_message(content=await testo_per(interaction, "ai_config_creo_ruoli_e_canali"), view=None)
        motivo = await testo_guild(interaction.guild, "ai_config_motivo_costruzione", utente=interaction.user, user_id=interaction.user.id)
        creati, falliti = 0, 0
        guild = interaction.guild
        for nome in self.proposta.ruoli:
            try:
                await guild.create_role(name=nome, reason=motivo)
                creati += 1
            except discord.HTTPException:
                falliti += 1
        for nome_cat, canali in self.proposta.categorie:
            try:
                categoria = await guild.create_category(nome_cat, reason=motivo)
                creati += 1
            except discord.HTTPException:
                falliti += 1 + len(canali)
                continue
            for nome, tipo in canali:
                try:
                    if tipo == "voce":
                        await guild.create_voice_channel(nome, category=categoria, reason=motivo)
                    else:
                        await guild.create_text_channel(nome, category=categoria, reason=motivo)
                    creati += 1
                except discord.HTTPException:
                    falliti += 1
        await interaction.edit_original_response(
            content=await testo_per(interaction, "ai_config_fatto_creati_con_errori" if falliti else "ai_config_fatto_creati", creati=creati, falliti=falliti)
        )

    @discord.ui.button(style=discord.ButtonStyle.secondary)
    async def annulla(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await interaction.response.edit_message(content=await testo_per(interaction, "ai_config_annullato_non_ho_creato_niente"), embed=None, view=None)


class AiConfigCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._segnalati: frozenset[str] = frozenset()
        self._giri = 0

    async def cog_load(self) -> None:
        self._controllo_orario.start()
        await super().cog_load()

    async def cog_unload(self) -> None:
        self._controllo_orario.cancel()
        await super().cog_unload()

    # ------------------------------------------------------------ completamenti
    @autocomplete_protetto(Livello.ADMIN)
    async def _lingue(self, interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
        return completa_lingue(current)

    @autocomplete_protetto(Livello.ADMIN)
    async def _personaggi(self, interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
        elenco = await ai_repo.personaggi(interaction.guild_id)
        return [
            app_commands.Choice(name=f"{p.nome}{' (installato)' if p.installato else ''}"[:100], value=p.nome)
            for p in elenco if current.lower() in p.nome.lower()
        ][:25]

    # ------------------------------------------------------------ stato e accensione
    @comando_di_gruppo("admin-ai", nome="stato", descrizione="Stato dell'AI nel server: fornitori, scelte e uso del mese.")
    async def stato(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        servizio = servizio_ai()
        cfg = await ai_repo.get_config(interaction.guild_id)
        embed = discord.Embed(title=await testo_per(interaction, "ai_config_intelligenza_artificiale"), color=discord.Color.blurple())
        fornitori = servizio.motore.fornitori
        embed.add_field(
            name=await testo_per(interaction, "ai_config_fornitori"),
            value=taglia(", ".join(f"{f.nome} ({f.fascia})" for f in fornitori), 1000) if fornitori
            else await testo_per(interaction, "ai_config_nessuno_l_ai_non_e_configurata_dal"),
            inline=False,
        )
        embed.add_field(name=await testo_per(interaction, "ricerca_stato"), value=await testo_per(interaction, "ricerca_accesa") if cfg.attivo else await testo_per(interaction, "ricerca_spenta"))
        if cfg.prova_inizio is not None:
            fine = int(cfg.prova_inizio.timestamp()) + GIORNI_PROVA * 86400
            embed.add_field(
                name=await testo_per(interaction, "ai_config_prova_gratuita"),
                value=await testo_per(interaction, "ai_config_fino_a_t_d", fine=fine) if prova_attiva(cfg.prova_inizio) else await testo_per(interaction, "ai_config_finita"),
            )
        embed.add_field(name=await testo_per(interaction, "ai_config_privacy"), value=cfg.privacy.replace("_", " "))
        embed.add_field(name=await testo_per(interaction, "ai_config_memoria"), value=await testo_per(interaction, "ai_config_min", conservazione_minuti=cfg.conservazione_minuti))
        embed.add_field(
            name=await testo_per(interaction, "ai_config_limiti"),
            value=await testo_per(interaction, "ai_config_tetto_al_mese_al_giorno_ogni_30", tetto=cfg.tetto_mensile_cent / 100, quota_utente_giorno=cfg.quota_utente_giorno, quota_utente_30g=cfg.quota_utente_30g, quota_funzione_giorno=cfg.quota_funzione_giorno, quota_immagini_settimana=cfg.quota_immagini_settimana),
            inline=False,
        )
        lore = await lore_del_server(interaction.guild_id, cfg)
        embed.add_field(name=await testo_per(interaction, "ai_config_lore"), value=taglia(lore, 1000) if lore else await testo_per(interaction, "amregole_e_nessuna"), inline=False)
        righe = await ai_repo.riepilogo_mese(interaction.guild_id)
        embed.add_field(
            name=await testo_per(interaction, "ai_config_uso_del_mese"),
            value=taglia("\n".join(
                await testo_per(
                    interaction, "ai_config_riga_uso", fornitore=r["fornitore"], richieste=r["richieste"],
                    token=r["token"] or 0, spesa=_euro(r["spesa"]),
                ) for r in righe
            ) or await testo_per(interaction, "ai_config_nessuna_richiesta"), 1000),
            inline=False,
        )
        if interaction.user.id == config.OWNER_ID:
            tutte = await ai_repo.riepilogo_mese(None)
            stati = [servizio.motore.stato.riepilogo(f) for f in fornitori]
            embed.add_field(
                name=await testo_per(interaction, "ai_config_tutti_i_server_solo_owner"),
                value=taglia("\n".join(
                    await testo_per(
                        interaction, "ai_config_riga_uso_breve", fornitore=r["fornitore"], richieste=r["richieste"],
                        spesa=_euro(r["spesa"]),
                    ) for r in tutte
                ) or await testo_per(interaction, "ai_config_nessuna_richiesta"), 1000),
                inline=False,
            )
            embed.add_field(
                name=await testo_per(interaction, "ai_config_quote_di_oggi_solo_owner"),
                value=taglia("\n".join(
                    f"{f.nome}: {s['richieste_oggi']} rich., uso {s['uso']:.0%}{' · in pausa' if s['in_pausa'] else ''}"
                    for f, s in zip(fornitori, stati)
                ) or "-", 1000),
                inline=False,
            )
        await interaction.followup.send(embed=embed, ephemeral=True)

    @comando_di_gruppo("admin-ai", nome="attiva", descrizione="Accende o spegne l'AI nel server (serve il consenso).")
    @app_commands.describe(acceso="Sì per accendere, no per spegnere")
    async def attiva(self, interaction: discord.Interaction, acceso: bool) -> None:
        if not acceso:
            await interaction.response.send_message(await spegni_ai(interaction.guild_id, interaction.user.id), ephemeral=True)
            return
        embed = discord.Embed(title=await testo_per(interaction, "ai_config_consenso_all_uso_dell_ai"), description=TESTO_CONSENSO, color=discord.Color.orange())
        if not servizio_ai().configurato:
            embed.add_field(name=await testo_per(interaction, "scheda_azione_nota"), value=await testo_per(interaction, "ai_config_il_proprietario_del_bot_non_ha"))
        await interaction.response.send_message(embed=embed, view=_ConsensoView(interaction.user.id, await lingua_interazione(interaction)), ephemeral=True)

    @comando_di_gruppo("owner", nome="manutenzione", descrizione="AI in manutenzione ovunque.", sottogruppo=SOTTOGRUPPI["owner ai"])
    @app_commands.describe(acceso="Sì: l'AI si ferma; no: riparte", messaggio="Cosa vedranno gli utenti")
    async def manutenzione(
        self, interaction: discord.Interaction, acceso: bool, messaggio: app_commands.Range[str, 1, 300] | None = None
    ) -> None:
        if interaction.user.id != config.OWNER_ID:
            await interaction.response.send_message(await testo_per(interaction, "ai_boss_questo_comando_e_solo_del"), ephemeral=True)
            return
        await imposta_manutenzione_ai(acceso, messaggio or "", interaction.user.id)
        await interaction.response.send_message(
            await testo_per(interaction, "ai_config_ai_in_manutenzione_in_tutti_i") if acceso else await testo_per(interaction, "ai_config_ai_di_nuovo_in_servizio"), ephemeral=True
        )

    @autocomplete_protetto(Livello.OWNER)
    async def _completa_fornitore(self, interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
        if interaction.user.id != config.OWNER_ID:
            return []
        nomi = [f.nome for f in servizio_ai().motore._fornitori_base if current.lower() in f.nome.lower()]
        return [app_commands.Choice(name=n, value=n) for n in nomi[:25]]

    @comando_di_gruppo("owner", nome="modello", descrizione="Modello, fascia e tipi; tetto.", sottogruppo=SOTTOGRUPPI["owner ai"])
    @app_commands.describe(
        fornitore="Fornitore (vuoto: elenco)", modello="Nome del modello",
        fascia="bassa, media o alta", tipi="Lavori, separati da virgola",
        tetto_token="Tetto di token (100-4000)", togli_tetto="Sì: toglie il tetto",
    )
    @app_commands.choices(fascia=[app_commands.Choice(name=n, value=n) for n in ("bassa", "media", "alta")])
    @app_commands.autocomplete(fornitore=_completa_fornitore)
    async def modello(
        self, interaction: discord.Interaction, fornitore: app_commands.Range[str, 1, 40] | None = None, modello: app_commands.Range[str, 1, 80] | None = None,
        fascia: str | None = None, tipi: app_commands.Range[str, 1, 100] | None = None,
        tetto_token: app_commands.Range[int, 100, 4000] | None = None, togli_tetto: bool = False,
    ) -> None:
        if interaction.user.id != config.OWNER_ID:
            await interaction.response.send_message(await testo_per(interaction, "ai_boss_questo_comando_e_solo_del"), ephemeral=True)
            return
        if fornitore is not None or tetto_token is not None or togli_tetto:
            errore = await imposta_scelte_owner(
                fornitore, modello, fascia, tipi, tetto_token, interaction.user.id, togli_tetto=togli_tetto
            )
            if errore:
                await interaction.response.send_message(errore, ephemeral=True)
                return
        servizio = servizio_ai()
        await servizio._leggi_scelte_owner()
        righe = [ov.riga_fornitore(f) for f in servizio.motore.fornitori] or [await testo_per(interaction, "ai_config_nessun_fornitore_nel_env")]
        righe.append(await testo_per(
            interaction, "ai_config_tetto_di_lunghezza",
            tetto=servizio.tetto_token or await testo_per(interaction, "ai_config_nessun_tetto"),
        ))
        await interaction.response.send_message("\n".join(righe), ephemeral=True)

    @comando_di_gruppo("admin-ai", nome="canale", descrizione="Spegne o riaccende l'AI in un canale.")
    @app_commands.describe(canale="Il canale", acceso="Sì: l'AI lavora qui; no: spenta qui")
    async def canale(self, interaction: discord.Interaction, canale: discord.TextChannel, acceso: bool) -> None:
        cfg = await ai_repo.get_config(interaction.guild_id)
        spenti = [c for c in cfg.canali_spenti if c != canale.id]
        if not acceso:
            if len(spenti) >= MAX_CANALI_SPENTI:
                await interaction.response.send_message(await testo_per(interaction, "ai_config_al_massimo_canali_con_l_ai_spenta", max_canali_spenti=MAX_CANALI_SPENTI), ephemeral=True)
                return
            spenti.append(canale.id)
        validi = {c.id for c in interaction.guild.text_channels} | {canale.id}
        await imposta_canali_spenti(interaction.guild_id, spenti, validi)
        await interaction.response.send_message(
            await testo_per(interaction, "ai_config_ai_accesa_in" if acceso else "ai_config_ai_spenta_in", mention=canale.mention), ephemeral=True
        )

    # ------------------------------------------------------------ limiti, privacy, lore
    @comando_di_gruppo("admin-ai", nome="limiti", descrizione="Tetto di spesa e quote: per utente, funzione, immagini.")
    @app_commands.describe(
        tetto_euro_cent="Spesa massima al mese in centesimi (0 = solo servizi gratuiti)",
        utente_giorno="Richieste al giorno per persona (0 = senza tetto)",
        utente_30_giorni="Richieste gratuite per persona ogni 30 giorni (0 = senza tetto)",
        funzione_giorno="Richieste al giorno per ogni funzione (0 = senza tetto)",
        immagini_settimana="Immagini a settimana per persona (0 = senza tetto)",
        prezzo_pacchetto="Monete per 5 immagini in più (0 = non in vendita)",
    )
    async def limiti(
        self, interaction: discord.Interaction,
        tetto_euro_cent: app_commands.Range[int, 0, 1_000_000] | None = None,
        utente_giorno: app_commands.Range[int, 0, 10_000] | None = None,
        utente_30_giorni: app_commands.Range[int, 0, 100_000] | None = None,
        funzione_giorno: app_commands.Range[int, 0, 100_000] | None = None,
        immagini_settimana: app_commands.Range[int, 0, 1000] | None = None,
        prezzo_pacchetto: app_commands.Range[int, 0, 100_000_000] | None = None,
    ) -> None:
        campi = {
            k: v for k, v in {
                "tetto_mensile_cent": tetto_euro_cent, "quota_utente_giorno": utente_giorno,
                "quota_utente_30g": utente_30_giorni, "quota_funzione_giorno": funzione_giorno,
                "quota_immagini_settimana": immagini_settimana, "prezzo_pacchetto_immagini": prezzo_pacchetto,
            }.items() if v is not None
        }
        if not campi:
            await interaction.response.send_message(await testo_per(interaction, "ai_config_indica_almeno_un_valore_lo_stato"), ephemeral=True)
            return
        await imposta_scelte(interaction.guild_id, **campi)
        await interaction.response.send_message(await testo_per(interaction, "ai_config_limiti_salvati"), ephemeral=True)

    @comando_di_gruppo("admin-ai", nome="privacy", descrizione="Messaggi degli utenti all'AI, memoria e lunghezza delle risposte.")
    @app_commands.describe(
        livello="completa: anche riassunti, ticket e moderazione; senza_messaggi: solo richieste dirette",
        memoria_minuti="Per quanti minuti l'AI ricorda la conversazione (0 = niente)",
        lunghezza="Lunghezza delle risposte",
    )
    @app_commands.choices(
        livello=[app_commands.Choice(name=n, value=n) for n in ("completa", "senza_messaggi")],
        lunghezza=[app_commands.Choice(name=n, value=n) for n in ("corta", "media", "lunga")],
    )
    async def privacy(
        self, interaction: discord.Interaction, livello: str | None = None,
        memoria_minuti: app_commands.Range[int, 0, 1440] | None = None, lunghezza: str | None = None,
    ) -> None:
        campi = {k: v for k, v in {"privacy": livello, "conservazione_minuti": memoria_minuti, "lunghezza": lunghezza}.items() if v is not None}
        if not campi:
            await interaction.response.send_message(await testo_per(interaction, "ai_config_indica_almeno_un_valore"), ephemeral=True)
            return
        await imposta_scelte(interaction.guild_id, **campi)
        await interaction.response.send_message(await testo_per(interaction, "ai_config_scelte_salvate"), ephemeral=True)

    @comando_di_gruppo("admin-ai", nome="lore", descrizione="Tono e ambientazione del server per ogni testo dell'AI.")
    @app_commands.describe(
        tema="Un tema pronto", testo="Le tue parole: max 1000 caratteri, 2000 con Premium (vuoto con tema 'nessuno' toglie la lore)",
        nomi_a_tema="Sì: il tema dà il nome alla moneta, ai punti e ai titoli dei livelli",
    )
    @app_commands.choices(tema=[app_commands.Choice(name=n, value=n) for n in (*TEMI, "nessuno")])
    async def lore(
        self, interaction: discord.Interaction, tema: str, testo: app_commands.Range[str, 1, 2000] | None = None,
        nomi_a_tema: bool = False,
    ) -> None:
        scelto = None if tema == "nessuno" else tema
        try:
            nomi = await imposta_lore(interaction.guild_id, scelto, testo, nomi_a_tema=nomi_a_tema)
        except (ImpostazioneNonValida, ValueError) as errore:
            await interaction.response.send_message(testo_errore(errore, await lingua_interazione(interaction)), ephemeral=True)
            return
        lore = testo_lore(scelto, testo, MAX_LORE_PREMIUM)
        risposta = await testo_per(interaction, "ai_config_lore_salvata", lore=taglia(lore, 1500)) if lore else await testo_per(interaction, "ai_config_lore_tolta")
        if nomi:
            risposta += f"\nNomi a tema: moneta «{nomi['moneta']}», punti «{nomi['punti']}», titoli «{nomi['titoli']}»."
        await interaction.response.send_message(risposta, ephemeral=True)

    @comando_di_gruppo("admin-ai", nome="vietate", descrizione="Parole o argomenti che l'AI deve rifiutare.")
    @app_commands.describe(azione="Cosa fare", parola="Parola o frase (per aggiungi e togli)")
    @app_commands.choices(azione=[app_commands.Choice(name=n, value=n) for n in ("aggiungi", "togli", "elenco")])
    async def vietate(
        self, interaction: discord.Interaction, azione: str, parola: app_commands.Range[str, 2, 60] | None = None
    ) -> None:
        cfg = await ai_repo.get_config(interaction.guild_id)
        parole = list(cfg.parole_vietate)
        if azione == "elenco" or parola is None:
            await interaction.response.send_message(
                taglia("Parole vietate: " + (", ".join(parole) or "nessuna"), 2000), ephemeral=True,
                allowed_mentions=NESSUNA_MENZIONE,
            )
            return
        voce = " ".join(parola.lower().split())
        if azione == "aggiungi":
            if voce not in parole:
                if len(parole) >= MAX_PAROLE_VIETATE:
                    await interaction.response.send_message(await testo_per(interaction, "ai_config_al_massimo_voci", max_parole_vietate=MAX_PAROLE_VIETATE), ephemeral=True)
                    return
                parole.append(voce)
        else:
            parole = [p for p in parole if p != voce]
        await imposta_parole_vietate(interaction.guild_id, "\n".join(parole))
        await interaction.response.send_message(await testo_per(interaction, "ai_config_elenco_aggiornato"), ephemeral=True)

    @comando_di_gruppo("admin-ai", nome="funzioni", descrizione="Accende le funzioni automatiche: risposta alla menzione, bandiere.")
    @app_commands.describe(funzione="menzione: il bot risponde quando lo nomini; bandiere: traduce chi reagisce con una bandiera", acceso="Sì o no")
    @app_commands.choices(funzione=[app_commands.Choice(name=n, value=n) for n in ("menzione", "bandiere")])
    async def funzioni(self, interaction: discord.Interaction, funzione: str, acceso: bool) -> None:
        await ai_repo.imposta(interaction.guild_id, **{funzione: acceso})
        await interaction.response.send_message(f"{funzione}: {'accesa' if acceso else 'spenta'}.", ephemeral=True)

    @comando_di_gruppo("admin-ai", nome="interruttore", descrizione="Spegne o riaccende una funzione dell'AI, una per una.")
    @app_commands.describe(funzione="La funzione", acceso="Sì o no")
    @app_commands.choices(funzione=[app_commands.Choice(name=n, value=n) for n in INTERRUTTORI])
    async def interruttore(self, interaction: discord.Interaction, funzione: str, acceso: bool) -> None:
        """AI-017: ogni funzione ha il suo interruttore; tutto parte acceso solo dopo `/admin-ai attiva`."""
        try:
            spente = await imposta_interruttore(interaction.guild_id, funzione, acceso)
        except ImpostazioneNonValida as errore:
            await interaction.response.send_message(testo_errore(errore, await lingua_interazione(interaction)), ephemeral=True)
            return
        elenco = ", ".join(spente) or "nessuna"
        await interaction.response.send_message(
            await testo_per(interaction, "ai_config_funzioni_spente_accesa" if acceso else "ai_config_funzioni_spente", funzione=funzione, elenco=elenco), ephemeral=True
        )

    @comando_di_gruppo("admin-ai", nome="moderazione", descrizione="L'AI segnala allo staff i messaggi sospetti di un canale.")
    @app_commands.describe(canale="Canale da sorvegliare", acceso="Sì o no", avvisi="Dove mandare le segnalazioni (vuoto: canale dei log)")
    async def moderazione(
        self, interaction: discord.Interaction, canale: discord.TextChannel, acceso: bool,
        avvisi: discord.TextChannel | None = None,
    ) -> None:
        if avvisi is not None:
            await output_channel_repo.imposta(interaction.guild_id, router.TIPO_AI, avvisi.id)
        cfg = await ai_repo.get_config(interaction.guild_id)
        canali = [c for c in cfg.moderazione_canali if c != canale.id]
        if acceso:
            if len(canali) >= MAX_CANALI_MODERAZIONE:
                await interaction.response.send_message(await testo_per(interaction, "ai_config_al_massimo_canali", max_canali_moderazione=MAX_CANALI_MODERAZIONE), ephemeral=True)
                return
            canali.append(canale.id)
        await ai_repo.imposta(interaction.guild_id, moderazione_canali=tuple(canali))
        await interaction.response.send_message(
            await testo_per(interaction, "ai_config_sorveglianza_accesa" if acceso else "ai_config_sorveglianza_spenta", mention=canale.mention), ephemeral=True,
        )

    @comando_di_gruppo("admin-ai", nome="traduzione", descrizione="Traduce da solo ogni messaggio di un canale in una lingua.")
    @app_commands.describe(canale="Il canale", lingua="Lingua di arrivo (vuoto: spegne)")
    @app_commands.autocomplete(lingua=_lingue)
    async def traduzione(self, interaction: discord.Interaction, canale: discord.TextChannel, lingua: app_commands.Range[str, 2, 5] | None = None) -> None:
        if lingua is not None and lingua not in LINGUE:
            await interaction.response.send_message(await testo_per(interaction, "ai_config_lingua_non_riconosciuta_scegli"), ephemeral=True)
            return
        await ai_repo.traduzione_imposta(interaction.guild_id, canale.id, lingua)
        cog = self.bot.get_cog("AiTraduzioneCog")
        if cog is not None:
            await cog.ricarica_canali()
        await interaction.response.send_message(
            await testo_per(interaction, "ai_config_traduzione_automatica_in" if lingua else "ai_config_traduzione_automatica_spenta", mention=canale.mention, lingua=nome_lingua(lingua) if lingua else ""), ephemeral=True
        )

    @comando_di_gruppo("admin-ai", nome="personaggio", descrizione="Installa, toglie o cancella un personaggio AI del server.")
    @app_commands.describe(azione="Cosa fare", nome="Il personaggio")
    @app_commands.autocomplete(nome=_personaggi)
    @app_commands.choices(azione=[app_commands.Choice(name=n, value=n) for n in ("installa", "togli", "cancella")])
    async def personaggio(self, interaction: discord.Interaction, azione: str, nome: app_commands.Range[str, 1, 40]) -> None:
        if azione == "cancella":
            ok = await ai_repo.personaggio_togli(interaction.guild_id, nome)
        else:
            ok = await ai_repo.personaggio_installa(interaction.guild_id, nome, azione == "installa")
        await interaction.response.send_message(
            await testo_per(interaction, "ai_config_personaggio_fatto", nome=nome) if ok else await testo_per(interaction, "ai_config_personaggio_non_trovato"), ephemeral=True,
            allowed_mentions=NESSUNA_MENZIONE,
        )

    @comando_di_gruppo("admin-ai", nome="costruisci", descrizione="L'AI propone ruoli e canali da una descrizione; tu confermi.")
    @app_commands.describe(descrizione="Che server vuoi? es. 'community di un gioco con tornei'")
    @richiede_ai()
    async def costruisci(self, interaction: discord.Interaction, descrizione: app_commands.Range[str, 10, 500]) -> None:
        await interaction.response.defer(ephemeral=True)
        risposta, locale = await chiedi(
            richiesta_da(
                interaction, "costruisci", "testo", descrizione, fascia="media", istruzioni=ISTRUZIONI["costruisci"],
                lingua=await lingua_interazione(interaction),
            )
        )
        if risposta is None:
            await interaction.followup.send(locale, ephemeral=True)
            return
        proposta = leggi_proposta_server(risposta.testo)
        if proposta is None:
            await interaction.followup.send(await testo_per(interaction, "ai_config_l_ai_non_ha_dato_una_proposta"), ephemeral=True)
            return
        righe = [f"**Ruoli:** {', '.join(proposta.ruoli) or 'nessuno'}"]
        for nome_cat, canali in proposta.categorie:
            righe.append(f"**{nome_cat}**: " + ", ".join(f"{'🔊' if t == 'voce' else '#'}{n}" for n, t in canali))
        embed = discord.Embed(title=await testo_per(interaction, "ai_config_proposta_per_il_server"), description=taglia("\n".join(righe)), color=discord.Color.blurple())
        embed.set_footer(text=await testo_per(interaction, "ai_config_ruoli_categorie_canali_niente_si", ruoli=len(proposta.ruoli), categorie=len(proposta.categorie), canali_totali=proposta.canali_totali))
        await interaction.followup.send(embed=embed, view=_CostruisciView(interaction.user.id, proposta, await lingua_interazione(interaction)), ephemeral=True)

    # ------------------------------------------------------------ base di conoscenza
    @comando_di_gruppo("admin-ai", nome="aggiungi", descrizione="Aggiunge una voce alla base di conoscenza.", sottogruppo=SOTTO_CONOSCENZA)
    async def conoscenza_aggiungi(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_modal(_ConoscenzaModal(await lingua_interazione(interaction)))

    @comando_di_gruppo("admin-ai", nome="elenco", descrizione="Le voci della base di conoscenza.", sottogruppo=SOTTO_CONOSCENZA)
    async def conoscenza_elenco(self, interaction: discord.Interaction) -> None:
        voci = await ai_repo.conoscenza_elenco(interaction.guild_id)
        testo = "\n".join(f"#{v['id']} **{v['titolo']}** — {taglia(v['testo'], 80)}" for v in voci)
        await interaction.response.send_message(
            taglia(testo or await testo_per(interaction, "ai_config_nessuna_voce"), 2000), ephemeral=True, allowed_mentions=NESSUNA_MENZIONE
        )

    @comando_di_gruppo("admin-ai", nome="togli", descrizione="Toglie una voce dalla base di conoscenza.", sottogruppo=SOTTO_CONOSCENZA)
    @app_commands.describe(numero="Il numero della voce (da elenco)")
    async def conoscenza_togli(self, interaction: discord.Interaction, numero: app_commands.Range[int, 1, 2_000_000_000]) -> None:
        ok = await ai_repo.conoscenza_togli(interaction.guild_id, numero)
        await interaction.response.send_message(await testo_per(interaction, "ai_config_voce_tolta") if ok else await testo_per(interaction, "ai_config_voce_non_trovata"), ephemeral=True)

    # ------------------------------------------------------------ controllo orario delle chiavi
    @giro_periodico(hours=1)
    async def _controllo_orario(self) -> None:
        servizio = servizio_ai()
        if not servizio.configurato:
            return
        try:
            esiti = await servizio.motore.controlla_chiavi()
            testo, self._segnalati = avviso_chiavi(esiti, servizio.motore.quote_in_esaurimento(), self._segnalati)
            self._giri += 1
            if self._giri % 24 == 0:
                righe = await ai_repo.riepilogo_mese(None)
                riepilogo = "\n".join(f"- {r['fornitore']}: {r['richieste']} richieste, {_euro(r['spesa'])}" for r in righe)
                testo = "\n\n".join(t for t in (testo, f"Uso dell'AI nel mese:\n{riepilogo or '- nessuna richiesta'}") if t)
            if testo:
                owner = self.bot.get_user(config.OWNER_ID) or await self.bot.fetch_user(config.OWNER_ID)
                await owner.send(taglia(testo, 2000))
        except Exception:
            logger.warning("Controllo dei fornitori AI non riuscito.", exc_info=True)

    @_controllo_orario.before_loop
    async def _prima_del_controllo(self) -> None:
        await attendi_bot_pronto(self.bot)


async def setup(bot: commands.Bot) -> None:
    registra_modulo_ai()
    await bot.add_cog(AiConfigCog(bot))
