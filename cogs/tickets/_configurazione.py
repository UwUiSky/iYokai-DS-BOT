"""
cogs/tickets/_configurazione.py
===============================
Impostazioni dei ticket: canali, pannelli, moduli, motivi, etichette, categorie, ruoli dello staff, statistiche.
Funzioni coperte: SPEC §13, §13.2, §13.13
"""

# NF-13 (#84): pannelli multipli con modulo di domande, chiusura automatica
# per inattività (scheduler, azione `ticket_autoclose`) e voto a stelle in DM.
# Le regole pure stanno in core/ticket/ticket_form_logic.py, i dati in
# core/repositories/ticket_form_repo.py. I bottoni dei pannelli e del voto sono
# DynamicItem: rispondono anche dopo un riavvio (bot.add_dynamic_items in setup).

from __future__ import annotations

import discord
from discord import app_commands

from core import piani
from core.command_access import Livello, autocomplete_protetto
from core.command_groups import SOTTOGRUPPI, comando_di_gruppo
from core.database import db
from core.i18n import ErroreTesto, lingua_interazione, testo_per
from core import ticket_pannello_opzioni as opzioni_pannello
from core.repositories.ticket_standard_repo import ticket_standard_repo
from core import ticket_setup
from core.repositories.ticket_form_repo import (
    PannelloGiaEsistente,
    PannelloTicket,
    TroppeDomande,
    TroppiMotivi,
    TroppiPannelli,
    ticket_form_repo,
)
from core import embed_builder_logic as embed_builder
from core import ticket_form_logic as form
from core.repositories.saved_embed_repo import saved_embed_repo
from core.repositories.ticket_log_repo import ticket_log_repo
from core import ticket_log_logic
from core import ticket_modelli_logic as modelli_logic
from core import ticket_statistiche_logic as stat_logic
from core.repositories.ticket_repo import ticket_repo
from core.ticket_logic import (
    MAX_CATEGORY_LABEL_LENGTH,
    MAX_EMOJI_LENGTH,
    MAX_TICKET_CATEGORIES,
    format_duration_seconds,
    looks_like_emoji,
    LIVELLO_ADDETTO,
    LIVELLO_ADMIN,
    truncate_label,
)
from core import ticket_gestione_logic as gestione
from core import ticket_archivio_canale as archivio_canale
from core import ticket_archivio_drive as archivio_drive
from core.repositories.ticket_gestione_repo import (
    EtichettaGiaEsistente,
    TroppeEtichette,
    TroppiArticoli,
    ticket_gestione_repo,
)
from cogs.moderation._shared import ensure_module_enabled
from core import channel_router as router
from core.motivi_salvati import motivo_registro
from cogs.tickets._apertura import ModuloBloxlink, TicketPanelView, _puo_scavalcare, vista_pannelli
from cogs.tickets._comune import LIMITE_PER_UTENTE_MAX, MODULE_TICKETS, SETTING_MAX_PER_UTENTE, _support_role_ids, _svuota_riserva

# Sotto-gruppo dei comandi degli admin.
GESTIONE_TICKET = ("ticket", "Ticket: configurazione, pannello, categorie, ruoli di supporto, statistiche")
# Sotto-gruppo con i ticket avanzati (NF-13, NF-33, #139).
ADMIN_TICKET = ("ticket", "Ticket avanzati: pannelli, modulo, chiusura, DM, risposte")


async def _risposta_drive(interaction, guild, azione: str) -> str:
    """TKT-073: il testo per `/admin-ticket archivio drive:...`. Collegare si fa solo dal pannello (serve il consenso di Google nel browser)."""
    if azione == "scollega":
        fatto = await archivio_drive.scollega(guild.id)
        return await testo_per(interaction, "ticket_drive_scollegato" if fatto else "ticket_drive_niente")
    stato = await archivio_drive.stato(guild.id)
    if not stato.disponibile:
        return await testo_per(interaction, "ticket_drive_stato_spento")
    link = archivio_drive.link_pagina(guild.id) or await testo_per(interaction, "ticket_drive_senza_pannello")
    if stato.attivo:
        return await testo_per(interaction, "ticket_drive_stato_si")
    return await testo_per(interaction, "ticket_drive_stato_rifiutato" if stato.collegato else "ticket_drive_stato_no", link=link)


class ComandiConfigurazione:
    """I comandi `/admin-ticket` e `/admin-ticket-pannelli`."""

    @comando_di_gruppo(
        "admin-ticket",
        nome="setup",
        descrizione="Configura la categoria (e opzionalmente il ruolo di supporto) per i ticket.",
    )
    @app_commands.describe(
        category="La categoria dove verranno creati i canali dei ticket",
        support_role="Ruolo che vedrà automaticamente ogni ticket (facoltativo)",
        roblox="Mostra nel ticket il profilo Roblox di chi lo apre (prima: /admin-ticket bloxlink)",
    )
    async def ticket_setup(
        self,
        interaction: discord.Interaction,
        category: discord.CategoryChannel,
        support_role: discord.Role | None = None,
        roblox: bool | None = None,
    ) -> None:
        if interaction.guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"),
                ephemeral=True,
            )
            return

        esito = await ticket_setup.imposta_configurazione(
            interaction.guild, category, support_role, roblox, interaction.user.id
        )
        if esito is ticket_setup.Esito.SENZA_CHIAVE:  # TKT-088
            await interaction.response.send_message(await testo_per(interaction, "tickets_roblox_senza_chiave"), ephemeral=True)
            return
        messaggio = await testo_per(interaction, "tickets_setup_categoria", nome=category.name)
        if support_role is not None:
            messaggio += await testo_per(interaction, "tickets_setup_ruolo_supporto", ruolo=support_role.mention)
        await interaction.response.send_message(messaggio, ephemeral=True)

    @comando_di_gruppo(
        "admin-ticket",
        nome="bloxlink",
        descrizione="Inserisci o togli la chiave Bloxlink del server (per il profilo Roblox nei ticket).",
    )
    async def ticket_bloxlink(self, interaction: discord.Interaction) -> None:
        if interaction.guild is None:
            await interaction.response.send_message(await testo_per(interaction, "guild_only_command"), ephemeral=True)
            return
        if not _puo_scavalcare(interaction.user):
            await interaction.response.send_message(await testo_per(interaction, "tickets_bloxlink_solo_gestori"), ephemeral=True)
            return
        await interaction.response.send_modal(ModuloBloxlink(
            await testo_per(interaction, "tickets_bloxlink_titolo"), await testo_per(interaction, "tickets_bloxlink_campo"),
            await testo_per(interaction, "tickets_bloxlink_segnaposto"),
        ))

    @comando_di_gruppo(
        "admin-ticket",
        nome="archivio",
        descrizione="Canale dove il bot archivia il transcript di ogni ticket chiuso.",
    )
    @app_commands.describe(
        canale="Il canale di testo dell'archivio (vuoto: mostra quello attuale)", togli="Sì: non archiviare più in un canale",
        drive="Google Drive: mostra lo stato o scollega (si collega dal pannello web)",
    )
    @app_commands.choices(drive=[app_commands.Choice(name=n, value=n) for n in ("stato", "scollega")])
    async def ticket_archivio(
        self, interaction: discord.Interaction, canale: discord.TextChannel | None = None, togli: bool = False,
        drive: app_commands.Choice[str] | None = None,
    ) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(await testo_per(interaction, "guild_only_command"), ephemeral=True)
            return
        if drive is not None:  # TKT-073: stesso punto del pannello (core/ticket/ticket_archivio_drive.py)
            if drive.value == "scollega":  # la revoca presso Google può durare fino a 25 secondi
                await interaction.response.defer(ephemeral=True)
                await interaction.followup.send(await _risposta_drive(interaction, guild, drive.value), ephemeral=True)
                return
            await interaction.response.send_message(await _risposta_drive(interaction, guild, drive.value), ephemeral=True)
            return
        if togli:
            await archivio_canale.imposta(guild.id, None)
            await interaction.response.send_message(await testo_per(interaction, "ticket_archivio_tolto"), ephemeral=True)
            return
        if canale is None:
            attuale = await archivio_canale.canale_scelto(guild.id)
            chiave, extra = ("ticket_archivio_attuale", {"canale": f"<#{attuale}>"}) if attuale else ("ticket_archivio_nessuno", {})
            await interaction.response.send_message(await testo_per(interaction, chiave, **extra), ephemeral=True)
            return
        if not archivio_canale.canale_valido(canale):
            await interaction.response.send_message(await testo_per(interaction, "ticket_archivio_non_valido"), ephemeral=True)
            return
        if guild.me is None or archivio_canale.permessi_mancanti(canale, guild.me):
            await interaction.response.send_message(
                await testo_per(interaction, "ticket_archivio_permessi", canale=canale.mention), ephemeral=True
            )
            return
        await archivio_canale.imposta(guild.id, canale.id)
        await interaction.response.send_message(
            await testo_per(interaction, "ticket_archivio_impostato", canale=canale.mention),
            ephemeral=True, allowed_mentions=discord.AllowedMentions.none(),
        )

    @comando_di_gruppo(
        "admin-ticket",
        nome="limite",
        descrizione="Quanti ticket aperti alla volta può avere ogni utente (predefinito 1).",
    )
    @app_commands.describe(massimo="Da 1 a 5 ticket aperti per utente")
    async def ticket_limite(
        self,
        interaction: discord.Interaction,
        massimo: app_commands.Range[int, 1, LIMITE_PER_UTENTE_MAX],
    ) -> None:
        if interaction.guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return
        await db.set_guild_setting(interaction.guild.id, SETTING_MAX_PER_UTENTE, int(massimo))
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_ogni_utente_potra_avere_al", massimo=massimo),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-ticket",
        nome="panel",
        descrizione="Pubblica il pannello per l'apertura dei ticket in questo canale.",
    )
    async def ticket_panel(self, interaction: discord.Interaction) -> None:
        if not await ensure_module_enabled(interaction, MODULE_TICKETS):
            return

        embed = discord.Embed(
            title=await testo_per(interaction, "tickets_supporto", pubblica=True),
            description=await testo_per(interaction, "tickets_premi_il_bottone_qui_sotto", pubblica=True),
            color=discord.Color.blurple(),
        )
        await interaction.response.send_message(embed=embed, view=TicketPanelView(await lingua_interazione(interaction, pubblica=True)))

    # ================================================================
    # NF-13 — pannelli, modulo, chiusura automatica, voto
    # ================================================================
    @autocomplete_protetto(Livello.ADMIN)
    async def _completa_pannelli(self, interaction: discord.Interaction, corrente: str):
        """Nomi dei pannelli; in un elenco separato da virgole completa l'ultimo nome."""
        if interaction.guild is None:
            return []
        pannelli = await ticket_form_repo.elenca_pannelli(interaction.guild.id)
        prefisso, _, ultimo = corrente.rpartition(",")
        gia = {n.casefold() for n in form.nomi_da_elenco(prefisso)}
        risultati = []
        for p in pannelli:
            if p.name.casefold() in gia or ultimo.strip().casefold() not in p.name.casefold():
                continue
            valore = (prefisso + ", " if prefisso else "") + p.name
            risultati.append(app_commands.Choice(name=p.name[:100], value=valore[:100]))
        return risultati[:25]

    async def _pannello_o_risposta(self, interaction: discord.Interaction, nome: str):
        if interaction.guild is None:
            return None
        panel = await ticket_form_repo.pannello_per_nome(interaction.guild.id, nome.strip())
        if panel is None:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_nessun_pannello_chiamato_vedi_admin", v1=nome.strip()[:100]),
                ephemeral=True,
            )
        return panel

    @comando_di_gruppo(
        "admin-ticket-pannelli",
        nome="crea",
        descrizione="Crea un pannello di ticket.",
    )
    @app_commands.describe(
        nome="Nome del pannello",
        categoria="Categoria dei canali",
        etichetta="Testo del bottone",
        emoji="Emoji del bottone",
        benvenuto="Benvenuto ({utente} = menzione)",
    )
    async def pannello_crea(
        self,
        interaction: discord.Interaction,
        nome: app_commands.Range[str, 1, form.MAX_NOME_PANNELLO],
        categoria: discord.CategoryChannel,
        etichetta: app_commands.Range[str, 1, form.MAX_ETICHETTA_BOTTONE] | None = None,
        emoji: app_commands.Range[str, 1, MAX_EMOJI_LENGTH] | None = None,
        benvenuto: app_commands.Range[str, 1, form.MAX_TESTO_BENVENUTO] | None = None,
    ) -> None:
        if interaction.guild is None:
            return
        try:
            nome_pulito = form.nome_pannello_valido(nome)
        except form.ErroreConfigurazione as errore:
            await interaction.response.send_message(errore.testo(await lingua_interazione(interaction)), ephemeral=True)
            return
        if emoji is not None and not looks_like_emoji(emoji):
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_quella_non_sembra_un_emoji"),
                ephemeral=True,
            )
            return
        try:
            panel = await ticket_form_repo.crea_pannello(
                interaction.guild.id,
                nome_pulito,
                categoria.id,
                form.etichetta_bottone(etichetta or nome_pulito),
                emoji,
                benvenuto,
            )
        except PannelloGiaEsistente:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_esiste_gia_un_pannello_chiamato", nome_pulito=nome_pulito), ephemeral=True
            )
            return
        except TroppiPannelli:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_un_server_puo_avere_al", v1=await piani.limite_server_sicuro(interaction.guild.id, "pannelli_ticket")),
                ephemeral=True,
            )
            return
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_pannello_creato_aggiungi_le_domande", name=panel.name),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-ticket-pannelli",
        nome="rimuovi",
        descrizione="Elimina un pannello e il suo modulo.",
    )
    @app_commands.describe(nome="Il pannello da eliminare")
    @app_commands.autocomplete(nome=_completa_pannelli)
    async def pannello_rimuovi(
        self, interaction: discord.Interaction, nome: app_commands.Range[str, 1, form.MAX_NOME_PANNELLO]
    ) -> None:
        panel = await self._pannello_o_risposta(interaction, nome)
        if panel is None:
            return
        await _svuota_riserva(interaction.guild, panel.id, await motivo_registro(interaction.guild, "reg_tickets_pannello_dei_ticket_eliminato"))
        await ticket_form_repo.rimuovi_pannello(interaction.guild.id, panel.name)
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_pannello_eliminato_con_il_suo", name=panel.name),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-ticket-pannelli",
        nome="elenco",
        descrizione="Elenca i pannelli di ticket del server.",
    )
    async def pannello_lista(self, interaction: discord.Interaction) -> None:
        if interaction.guild is None:
            return
        pannelli = await ticket_form_repo.elenca_pannelli(interaction.guild.id)
        if not pannelli:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_nessun_pannello_creane_uno_con"), ephemeral=True
            )
            return
        righe = []
        for p in pannelli:
            domande = await ticket_form_repo.elenca_domande(p.id)
            righe.append(
                f"**{p.name[:60]}** · {len(domande)} domande · "
                f"chiusura auto: {str(p.autoclose_minutes) + ' min' if p.autoclose_minutes else 'no'} · "
                f"voto: {'sì' if p.rating_enabled else 'no'}"
            )
        testo = "\n".join(righe)
        await interaction.response.send_message(testo[:1900], ephemeral=True)

    @comando_di_gruppo(
        "admin-ticket-pannelli",
        nome="pubblica",
        descrizione="Pubblica qui i bottoni di uno o più pannelli.",
    )
    @app_commands.describe(
        pannelli="Nomi separati da virgola",
        titolo="Titolo del messaggio",
        testo="Testo del messaggio",
        per_riga="Bottoni per riga (da 1 a 5)",
        colore="Colore dell'embed, come #RRGGBB",
        miniatura="Indirizzo (https) della miniatura",
        immagine="Indirizzo (https) dell'immagine grande",
        embed="Un embed salvato col costruttore, al posto di titolo e testo",
    )
    @app_commands.autocomplete(pannelli=_completa_pannelli)
    async def pannello_pubblica(
        self,
        interaction: discord.Interaction,
        pannelli: app_commands.Range[str, 1, 500],
        titolo: app_commands.Range[str, 1, 256] | None = None,
        testo: app_commands.Range[str, 1, 2000] | None = None,
        per_riga: app_commands.Range[int, 1, 5] = 5,
        colore: app_commands.Range[str, 1, 7] | None = None,
        miniatura: app_commands.Range[str, 1, 2000] | None = None,
        immagine: app_commands.Range[str, 1, 2000] | None = None,
        embed: app_commands.Range[str, 1, 32] | None = None,
    ) -> None:
        if not await ensure_module_enabled(interaction, MODULE_TICKETS):
            return
        trovati: list[PannelloTicket] = []
        for nome in form.nomi_da_elenco(pannelli):
            panel = await ticket_form_repo.pannello_per_nome(interaction.guild.id, nome)
            if panel is None:
                await interaction.response.send_message(await testo_per(interaction, "opzioni_nessun_pannello_chiamato", v1=nome[:100]), ephemeral=True)
                return
            trovati.append(panel)
        if not trovati:
            await interaction.response.send_message(await testo_per(interaction, "tickets_indica_almeno_un_pannello"), ephemeral=True)
            return
        try:
            vista = vista_pannelli(trovati, per_riga)
        except form.ErroreConfigurazione as errore:
            await interaction.response.send_message(errore.testo(await lingua_interazione(interaction)), ephemeral=True)
            return
        # Senza titolo o testo scelti si usano quelli predefiniti, nella lingua del server (il pannello lo vedono tutti).
        titolo = titolo or await testo_per(interaction, "tickets_pannello_titolo_predefinito", pubblica=True)
        testo = testo or await testo_per(interaction, "tickets_pannello_testo_predefinito", pubblica=True)
        # TKT-003: titolo, testo, colore, miniatura, immagine, oppure un embed salvato; tutto controllato prima dell'invio.
        dati = embed_builder.DatiEmbed(title=titolo, description=testo, color=colore, thumbnail_url=miniatura, image_url=immagine)
        if embed is not None:
            salvato = await saved_embed_repo.get(interaction.guild.id, embed.strip().lower())
            if salvato is None:
                await interaction.response.send_message(await testo_per(interaction, "tickets_embed_non_trovato", v1=embed[:32]), ephemeral=True)
                return
            dati = embed_builder.da_json(salvato.data)
        errori = embed_builder.valida(dati)
        if errori:
            await interaction.response.send_message("\n".join(errori)[:2000], ephemeral=True)
            return
        await interaction.response.send_message(embed=embed_builder.costruisci(dati), view=vista)

    @comando_di_gruppo(
        "admin-ticket-pannelli",
        nome="modulo-aggiungi",
        descrizione="Aggiungi una domanda al modulo (max 5).",
    )
    @app_commands.describe(
        pannello="Il pannello",
        domanda="La domanda (max 45 caratteri)",
        suggerimento="Testo grigio nel campo",
        obbligatoria="Risposta obbligatoria",
        lunga="Risposta su più righe",
        minimo="Caratteri minimi della risposta (0-4000)",
        massimo="Caratteri massimi della risposta (1-4000)",
        tipo="Testo libero (predefinito), menu a scelta, utente, ruolo o canale",
        voci="Per il menu a scelta: le voci separate da punto e virgola (da 2 a 25)",
        scelte_max="Per i campi a scelta: quante voci si possono scegliere (1-25)",
    )
    @app_commands.choices(tipo=[app_commands.Choice(name=n, value=n) for n in form.TIPI_CAMPO])
    @app_commands.autocomplete(pannello=_completa_pannelli)
    async def modulo_aggiungi(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, form.MAX_NOME_PANNELLO],
        domanda: app_commands.Range[str, 1, form.MAX_ETICHETTA_DOMANDA],
        suggerimento: app_commands.Range[str, 1, form.MAX_SEGNAPOSTO] | None = None,
        obbligatoria: bool = True,
        lunga: bool = False,
        minimo: app_commands.Range[int, 0, form.MAX_RISPOSTA_CAMPO] | None = None,
        massimo: app_commands.Range[int, 1, form.MAX_RISPOSTA_CAMPO] | None = None,
        tipo: app_commands.Choice[str] | None = None,
        voci: app_commands.Range[str, 1, 2600] | None = None,
        scelte_max: app_commands.Range[int, 1, form.MAX_OPZIONI_SCELTA] = 1,
    ) -> None:
        panel = await self._pannello_o_risposta(interaction, pannello)
        if panel is None:
            return
        genere = tipo.value if tipo is not None else "testo"
        try:
            etichetta, segnaposto = form.domanda_valida(domanda, suggerimento)
            minimo_ok, massimo_ok = form.limiti_testo(minimo, massimo) if genere == "testo" else (None, None)
            opzioni = form.opzioni_scelta(voci) if genere == "scelta" else ()
            if genere == "scelta" and scelte_max > len(opzioni):
                raise form.ErroreConfigurazione("ticket_form_scelta_troppe")
        except form.ErroreConfigurazione as errore:
            await interaction.response.send_message(errore.testo(await lingua_interazione(interaction)), ephemeral=True)
            return
        try:
            nuova = await ticket_form_repo.aggiungi_domanda(
                panel.id, etichetta, segnaposto, obbligatoria, lunga, min_length=minimo_ok, max_length=massimo_ok,
                tipo=genere, opzioni=opzioni, max_valori=scelte_max if genere != "testo" else 1,
            )
        except TroppeDomande:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_il_modulo_ha_gia_domande", v1=form.MAX_DOMANDE),
                ephemeral=True,
            )
            return
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_domanda_aggiunta_al_pannello", position=nuova.position, name=panel.name), ephemeral=True
        )

    @comando_di_gruppo(
        "admin-ticket-pannelli",
        nome="modulo-copia",
        descrizione="Copia il modulo di un pannello su un altro (sostituisce le sue domande).",
    )
    @app_commands.describe(da="Il pannello da cui copiare le domande", a="Il pannello che le riceve")
    @app_commands.autocomplete(da=_completa_pannelli, a=_completa_pannelli)
    async def modulo_copia(
        self,
        interaction: discord.Interaction,
        da: app_commands.Range[str, 1, form.MAX_NOME_PANNELLO],
        a: app_commands.Range[str, 1, form.MAX_NOME_PANNELLO],
    ) -> None:
        """TKT-014: un modulo usato su più pannelli. Il modulo di destinazione diventa una copia; poi sono indipendenti."""
        origine = await self._pannello_o_risposta(interaction, da)
        if origine is None:
            return
        destinazione = await self._pannello_o_risposta(interaction, a)
        if destinazione is None:
            return
        if origine.id == destinazione.id:
            await interaction.response.send_message(await testo_per(interaction, "tickets_modulo_copia_stesso"), ephemeral=True)
            return
        quante = await ticket_form_repo.copia_modulo(origine.id, destinazione.id)
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_modulo_copiato", n=quante, da=origine.name, a=destinazione.name),
            ephemeral=True, allowed_mentions=discord.AllowedMentions.none(),
        )

    async def _completa_risposte_pronte(self, interaction: discord.Interaction, corrente: str):
        """CFG-044: i titoli delle risposte pronte approvate del pannello scelto in `da`."""
        if interaction.guild is None:
            return []
        panel = await ticket_form_repo.pannello_per_nome(interaction.guild.id, str(getattr(interaction.namespace, "da", "") or "").strip())
        if panel is None:
            return []
        risposte = await ticket_standard_repo.approvate(interaction.guild.id, panel.id)
        return [
            app_commands.Choice(name=r.title[:100], value=r.title[:100])
            for r in risposte if corrente.strip().casefold() in r.title.casefold()
        ][:25]

    @comando_di_gruppo(
        "admin-ticket-pannelli",
        nome="duplica",
        descrizione="Duplica un pannello già configurato, o copia una risposta pronta su un altro pannello.",
    )
    @app_commands.describe(
        da="Il pannello da copiare",
        nome="Nome del nuovo pannello (per duplicare tutto il pannello)",
        categoria="Categoria dei canali del nuovo pannello (di base quella dell'originale)",
        risposta="Una risposta pronta di «da» da copiare (con «a»), invece di duplicare il pannello",
        a="Il pannello che riceve la risposta pronta",
    )
    @app_commands.autocomplete(da=_completa_pannelli, a=_completa_pannelli, risposta=_completa_risposte_pronte)
    async def pannello_duplica(
        self,
        interaction: discord.Interaction,
        da: app_commands.Range[str, 1, form.MAX_NOME_PANNELLO],
        nome: app_commands.Range[str, 1, form.MAX_NOME_PANNELLO] | None = None,
        categoria: discord.CategoryChannel | None = None,
        risposta: app_commands.Range[str, 1, 100] | None = None,
        a: app_commands.Range[str, 1, form.MAX_NOME_PANNELLO] | None = None,
    ) -> None:
        """CFG-044: copia un pannello (domande, motivi, opzioni, accessi, risposte pronte approvate) o una sola risposta pronta."""
        if interaction.guild is None:
            return
        if (risposta is None) == (nome is None) or (risposta is not None) != (a is not None):
            await interaction.response.send_message(await testo_per(interaction, "tickets_duplica_scelta"), ephemeral=True)
            return
        origine = await self._pannello_o_risposta(interaction, da)
        if origine is None:
            return
        if risposta is not None:
            destinazione = await self._pannello_o_risposta(interaction, a)
            if destinazione is None:
                return
            scelta = next(
                (r for r in await ticket_standard_repo.approvate(interaction.guild.id, origine.id) if r.title.casefold() == risposta.strip().casefold()),
                None,
            )
            copia = await ticket_standard_repo.copia_su_pannello(interaction.guild.id, scelta.id, destinazione.id) if scelta else None
            chiave = "tickets_risposta_copiata" if copia else "tickets_risposta_non_trovata"
            await interaction.response.send_message(
                await testo_per(interaction, chiave, titolo=risposta[:100], a=destinazione.name),
                ephemeral=True, allowed_mentions=discord.AllowedMentions.none(),
            )
            return
        try:
            nome_pulito = form.nome_pannello_valido(nome)
            nuovo = await ticket_form_repo.duplica_pannello(
                interaction.guild.id, origine.id, nome_pulito, categoria.id if categoria else None
            )
        except form.ErroreConfigurazione as errore:
            await interaction.response.send_message(errore.testo(await lingua_interazione(interaction)), ephemeral=True)
            return
        except PannelloGiaEsistente:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_esiste_gia_un_pannello_chiamato", nome_pulito=nome), ephemeral=True
            )
            return
        except TroppiPannelli:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_un_server_puo_avere_al", v1=await piani.limite_server_sicuro(interaction.guild.id, "pannelli_ticket")), ephemeral=True
            )
            return
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_pannello_duplicato", da=origine.name, nuovo=nuovo.name),
            ephemeral=True, allowed_mentions=discord.AllowedMentions.none(),
        )

    @comando_di_gruppo(
        "admin-ticket-pannelli",
        nome="modello",
        descrizione="Importa un modello pronto di pannello (modulo, motivi, risposte).",
    )
    @app_commands.describe(
        modello="Il modello da importare (vuoto: l'elenco dei modelli)",
        categoria="Categoria Discord dove nascono i ticket",
        nome="Nome del pannello (predefinito: quello del modello)",
    )
    @app_commands.choices(modello=[app_commands.Choice(name=n, value=n) for n in modelli_logic.IDENTIFICATORI])
    async def pannello_modello(
        self,
        interaction: discord.Interaction,
        modello: app_commands.Choice[str] | None = None,
        categoria: discord.CategoryChannel | None = None,
        nome: app_commands.Range[str, 1, form.MAX_NOME_PANNELLO] | None = None,
    ) -> None:
        """TKT-080: tre o quattro modelli nel bot, nella lingua del server; crea il pannello, il modulo, i motivi e le risposte."""
        if interaction.guild is None:
            return
        lingua = await lingua_interazione(interaction, pubblica=True)
        if modello is None:
            elenco = "\n".join(f"**{m.id}** · {m.descrizione}" for m in modelli_logic.modelli(lingua))
            await interaction.response.send_message(elenco, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())
            return
        scelto = modelli_logic.modello(modello.value, lingua)
        if scelto is None or categoria is None:
            await interaction.response.send_message(await testo_per(interaction, "tickets_modello_serve_categoria"), ephemeral=True)
            return
        try:
            nome_pulito = form.nome_pannello_valido(nome or scelto.nome)
            panel = await ticket_form_repo.crea_pannello(
                interaction.guild.id, nome_pulito, categoria.id, form.etichetta_bottone(scelto.nome), None, scelto.benvenuto
            )
        except form.ErroreConfigurazione as errore:
            await interaction.response.send_message(errore.testo(await lingua_interazione(interaction)), ephemeral=True)
            return
        except PannelloGiaEsistente:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_esiste_gia_un_pannello_chiamato", nome_pulito=nome_pulito), ephemeral=True
            )
            return
        except TroppiPannelli:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_un_server_puo_avere_al", v1=await piani.limite_server_sicuro(interaction.guild.id, "pannelli_ticket")), ephemeral=True
            )
            return
        await interaction.response.defer(ephemeral=True)
        for d in scelto.domande:
            await ticket_form_repo.aggiungi_domanda(
                panel.id, d.etichetta, d.segnaposto, d.obbligatoria, d.lunga,
                min_length=d.minimo, tipo=d.tipo, opzioni=d.voci,
            )
        for etichetta, descrizione in scelto.motivi:
            await ticket_form_repo.aggiungi_motivo(panel.id, etichetta, None, None, descrizione)
        importati = 0
        for titolo, testo in scelto.articoli:
            try:
                if await ticket_gestione_repo.salva_articolo(
                    interaction.guild.id, titolo, testo, gestione.parole_articolo(titolo, testo), interaction.user.id
                ):
                    importati += 1
            except TroppiArticoli:
                break  # il server è al tetto: le risposte restano quelle che ci sono
        if scelto.voto:
            await ticket_form_repo.imposta_voto(panel.id, True)
        await interaction.followup.send(
            await testo_per(
                interaction, "tickets_modello_importato", name=panel.name, domande=len(scelto.domande),
                motivi=len(scelto.motivi), articoli=importati,
            ),
            ephemeral=True, allowed_mentions=discord.AllowedMentions.none(),
        )

    @comando_di_gruppo(
        "admin-ticket-pannelli",
        nome="aspetto",
        descrizione="Colore del bottone, testo del menu e messaggio di apertura di un pannello.",
    )
    @app_commands.describe(
        pannello="Il pannello",
        colore_bottone="Colore del bottone: blu, grigio, verde o rosso",
        segnaposto_menu="Testo del menu dei motivi prima della scelta (max 150)",
        embed_apertura="Nome di un embed salvato da usare come messaggio di apertura («nessuno» lo toglie)",
    )
    @app_commands.choices(colore_bottone=[app_commands.Choice(name=n, value=n) for n in form.STILI_BOTTONE])
    @app_commands.autocomplete(pannello=_completa_pannelli)
    async def pannello_aspetto(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, form.MAX_NOME_PANNELLO],
        colore_bottone: app_commands.Choice[str] | None = None,
        segnaposto_menu: app_commands.Range[str, 1, 150] | None = None,
        embed_apertura: app_commands.Range[str, 1, 32] | None = None,
    ) -> None:
        """TKT-004, TKT-005, TKT-036: solo i valori dati cambiano. Il benvenuto accetta {utente} {nome} {server} {numero} {pannello}."""
        panel = await self._pannello_o_risposta(interaction, pannello)
        if panel is None:
            return
        try:
            await opzioni_pannello.imposta_aspetto_pannello(
                interaction.guild.id, panel, colore=colore_bottone.value if colore_bottone is not None else None,
                segnaposto=segnaposto_menu, embed=embed_apertura,
            )
        except ErroreTesto as errore:
            await interaction.response.send_message(errore.testo(await lingua_interazione(interaction)), ephemeral=True)
            return
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_aspetto_salvato", name=panel.name), ephemeral=True,
            allowed_mentions=discord.AllowedMentions.none(),
        )

    @comando_di_gruppo(
        "admin-ticket-pannelli",
        nome="modulo-togli",
        descrizione="Togli una domanda dal modulo.",
    )
    @app_commands.describe(pannello="Il pannello", numero="Numero della domanda")
    @app_commands.autocomplete(pannello=_completa_pannelli)
    async def modulo_rimuovi(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, form.MAX_NOME_PANNELLO],
        numero: app_commands.Range[int, 1, form.MAX_DOMANDE],
    ) -> None:
        panel = await self._pannello_o_risposta(interaction, pannello)
        if panel is None:
            return
        if await ticket_form_repo.rimuovi_domanda(panel.id, numero):
            await interaction.response.send_message(await testo_per(interaction, "tickets_domanda_tolta", numero=numero), ephemeral=True)
        else:
            await interaction.response.send_message(await testo_per(interaction, "tickets_non_una_domanda", numero=numero), ephemeral=True)

    @comando_di_gruppo(
        "admin-ticket-pannelli",
        nome="modulo-mostra",
        descrizione="Mostra le domande del modulo di un pannello.",
    )
    @app_commands.describe(pannello="Il pannello")
    @app_commands.autocomplete(pannello=_completa_pannelli)
    async def modulo_mostra(
        self, interaction: discord.Interaction, pannello: app_commands.Range[str, 1, form.MAX_NOME_PANNELLO]
    ) -> None:
        panel = await self._pannello_o_risposta(interaction, pannello)
        if panel is None:
            return
        domande = await ticket_form_repo.elenca_domande(panel.id)
        if not domande:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_il_pannello_non_ha_domande", name=panel.name), ephemeral=True
            )
            return
        righe = [
            f"{d.position}. {d.label} ({'obbligatoria' if d.required else 'facoltativa'}"
            f"{', lunga' if d.long_answer else ''})"
            for d in domande
        ]
        await interaction.response.send_message("\n".join(righe), ephemeral=True)

    @comando_di_gruppo(
        "admin-ticket-pannelli",
        nome="motivo-aggiungi",
        descrizione="Aggiungi un motivo pronto al pannello (max 24).",
    )
    @app_commands.describe(
        pannello="Il pannello",
        etichetta="Nome del motivo nel menu (max 80 caratteri)",
        testo="Testo scritto nel ticket (se vuoto: l'etichetta)",
        emoji="Emoji accanto al nome",
        descrizione="Riga grigia sotto il nome, nel menu (max 100 caratteri)",
    )
    @app_commands.autocomplete(pannello=_completa_pannelli)
    async def motivo_aggiungi(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, form.MAX_NOME_PANNELLO],
        etichetta: app_commands.Range[str, 1, form.MAX_ETICHETTA_MOTIVO],
        testo: app_commands.Range[str, 1, form.MAX_TESTO_MOTIVO] | None = None,
        emoji: app_commands.Range[str, 1, MAX_EMOJI_LENGTH] | None = None,
        descrizione: app_commands.Range[str, 1, form.MAX_DESCRIZIONE_VOCE] | None = None,
    ) -> None:
        panel = await self._pannello_o_risposta(interaction, pannello)
        if panel is None:
            return
        try:
            etichetta, testo = form.motivo_valido(etichetta, testo)
        except form.ErroreConfigurazione as errore:
            await interaction.response.send_message(errore.testo(await lingua_interazione(interaction)), ephemeral=True)
            return
        if emoji is not None and not looks_like_emoji(emoji):
            emoji = None
        try:
            nuovo = await ticket_form_repo.aggiungi_motivo(panel.id, etichetta, emoji, testo, (descrizione or '').strip() or None)
        except TroppiMotivi:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_troppi_motivi", massimo=form.MAX_MOTIVI), ephemeral=True
            )
            return
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_motivo_aggiunto", etichetta=etichetta, name=panel.name, posizione=nuovo.posizione),
            ephemeral=True,
            allowed_mentions=discord.AllowedMentions.none(),
        )

    @comando_di_gruppo(
        "admin-ticket-pannelli",
        nome="motivo-togli",
        descrizione="Togli un motivo pronto dal pannello (senza numero: li elenca).",
    )
    @app_commands.describe(pannello="Il pannello", numero="Numero del motivo (vuoto = elenco)")
    @app_commands.autocomplete(pannello=_completa_pannelli)
    async def motivo_togli(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, form.MAX_NOME_PANNELLO],
        numero: app_commands.Range[int, 1, form.MAX_MOTIVI] | None = None,
    ) -> None:
        panel = await self._pannello_o_risposta(interaction, pannello)
        if panel is None:
            return
        if numero is None:
            motivi = await ticket_form_repo.elenca_motivi(panel.id)
            if not motivi:
                await interaction.response.send_message(
                    await testo_per(interaction, "tickets_pannello_senza_motivi", name=panel.name), ephemeral=True
                )
                return
            righe = [f"{m.posizione}. {m.etichetta}" for m in motivi]
            await interaction.response.send_message(
                "\n".join(righe)[:2000], ephemeral=True, allowed_mentions=discord.AllowedMentions.none()
            )
            return
        if await ticket_form_repo.rimuovi_motivo(panel.id, numero):
            await interaction.response.send_message(await testo_per(interaction, "tickets_motivo_tolto", numero=numero), ephemeral=True)
        else:
            await interaction.response.send_message(await testo_per(interaction, "tickets_non_un_motivo", numero=numero), ephemeral=True)

    @comando_di_gruppo(
        "admin-ticket",
        nome="aggiungi",
        descrizione="Crea un'etichetta colorata per i ticket (max 25).",
        sottogruppo=SOTTOGRUPPI["admin-ticket etichette"],
    )
    @app_commands.describe(
        nome="Nome dell'etichetta (max 32 caratteri)", colore="Colore come #RRGGBB (di base blu)", emoji="Emoji accanto al nome"
    )
    async def etichetta_aggiungi(
        self,
        interaction: discord.Interaction,
        nome: app_commands.Range[str, 1, gestione.MAX_NOME_ETICHETTA],
        colore: app_commands.Range[str, 1, 7] | None = None,
        emoji: app_commands.Range[str, 1, MAX_EMOJI_LENGTH] | None = None,
    ) -> None:
        if interaction.guild is None:
            return
        try:
            nome = gestione.etichetta_valida(nome)
            valore = gestione.colore_valido(colore)
        except form.ErroreConfigurazione as errore:
            await interaction.response.send_message(errore.testo(await lingua_interazione(interaction)), ephemeral=True)
            return
        try:
            await ticket_gestione_repo.aggiungi_etichetta(
                interaction.guild.id, nome, valore, emoji if emoji and looks_like_emoji(emoji) else None
            )
        except TroppeEtichette:
            await interaction.response.send_message(await testo_per(interaction, "tickets_troppe_etichette", massimo=gestione.MAX_ETICHETTE), ephemeral=True)
            return
        except EtichettaGiaEsistente:
            await interaction.response.send_message(await testo_per(interaction, "tickets_etichetta_esiste", nome=nome), ephemeral=True, allowed_mentions=discord.AllowedMentions.none())
            return
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_etichetta_aggiunta", nome=nome), ephemeral=True, allowed_mentions=discord.AllowedMentions.none()
        )

    @comando_di_gruppo(
        "admin-ticket",
        nome="togli",
        descrizione="Togli un'etichetta (sparisce dai ticket che la hanno).",
        sottogruppo=SOTTOGRUPPI["admin-ticket etichette"],
    )
    @app_commands.describe(nome="Il nome dell'etichetta")
    async def etichetta_togli(
        self, interaction: discord.Interaction, nome: app_commands.Range[str, 1, gestione.MAX_NOME_ETICHETTA]
    ) -> None:
        if interaction.guild is None:
            return
        chiave = "tickets_etichetta_tolta" if await ticket_gestione_repo.togli_etichetta(interaction.guild.id, nome) else "tickets_etichetta_non_trovata"
        await interaction.response.send_message(
            await testo_per(interaction, chiave, nome=nome.strip()[:40]), ephemeral=True, allowed_mentions=discord.AllowedMentions.none()
        )

    @comando_di_gruppo(
        "admin-ticket",
        nome="elenco",
        descrizione="Elenca le etichette dei ticket.",
        sottogruppo=SOTTOGRUPPI["admin-ticket etichette"],
    )
    async def etichetta_elenco(self, interaction: discord.Interaction) -> None:
        if interaction.guild is None:
            return
        etichette = await ticket_gestione_repo.elenca_etichette(interaction.guild.id)
        if not etichette:
            await interaction.response.send_message(await testo_per(interaction, "tickets_nessuna_etichetta"), ephemeral=True)
            return
        righe = [f"{e.emoji + ' ' if e.emoji else ''}{e.nome} · #{e.colore:06X}" for e in etichette]
        await interaction.response.send_message("\n".join(righe)[:2000], ephemeral=True, allowed_mentions=discord.AllowedMentions.none())

    @comando_di_gruppo(
        "admin-ticket",
        nome="chiusura-auto",
        descrizione="Chiudi i ticket fermi da N minuti (0 = spenta).",
    )
    @app_commands.describe(pannello="Il pannello", minuti="Minuti senza messaggi (5-43200)")
    @app_commands.autocomplete(pannello=_completa_pannelli)
    async def chiusura_auto(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, form.MAX_NOME_PANNELLO],
        minuti: app_commands.Range[int, 0, form.MAX_MINUTI_CHIUSURA],
    ) -> None:
        panel = await self._pannello_o_risposta(interaction, pannello)
        if panel is None:
            return
        try:
            valore = await opzioni_pannello.imposta_chiusura_pannello(panel, minuti)
        except ErroreTesto as errore:
            await interaction.response.send_message(errore.testo(await lingua_interazione(interaction)), ephemeral=True)
            return
        if valore is None:
            testo = await testo_per(interaction, "tickets_chiusura_auto_spenta", nome=panel.name)
        else:
            testo = await testo_per(interaction, "tickets_chiusura_auto_accesa", nome=panel.name, valore=valore)
        await interaction.response.send_message(testo, ephemeral=True)

    @comando_di_gruppo(
        "admin-ticket",
        nome="voto",
        descrizione="Voto a stelle in DM alla chiusura.",
    )
    @app_commands.describe(
        pannello="Il pannello", attivo="Chiedi il voto",
        questionario="Domanda dopo il voto (max 45 caratteri; «nessuno» la toglie)",
    )
    @app_commands.autocomplete(pannello=_completa_pannelli)
    async def voto(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, form.MAX_NOME_PANNELLO],
        attivo: bool,
        questionario: app_commands.Range[str, 1, form.MAX_ETICHETTA_DOMANDA] | None = None,
    ) -> None:
        panel = await self._pannello_o_risposta(interaction, pannello)
        if panel is None:
            return
        await opzioni_pannello.imposta_voto_pannello(panel, attivo, questionario)  # TKT-066
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_voto_per", v1=(await testo_per(interaction, "opzioni_acceso")) if attivo else (await testo_per(interaction, "opzioni_spento")), name=panel.name), ephemeral=True
        )

    # ================================================================
    # SPEC.md §13.2 — categorie ticket configurabili
    # ================================================================
    @comando_di_gruppo(
        "admin-ticket",
        nome="aggiungi",
        descrizione="Aggiungi (o aggiorna) una categoria di ticket.",
        sottogruppo=SOTTOGRUPPI["admin-ticket categoria"],
    )
    @app_commands.describe(
        label="Nome mostrato nel select menu (es. 'Supporto tecnico')",
        category="La categoria Discord dove creare i canali di questa categoria",
        emoji="Emoji da mostrare accanto al nome (facoltativo)",
        descrizione="Riga grigia sotto il nome, nel menu (max 100 caratteri)",
    )
    async def ticket_category_add(
        self,
        interaction: discord.Interaction,
        label: app_commands.Range[str, 1, MAX_CATEGORY_LABEL_LENGTH],
        category: discord.CategoryChannel,
        emoji: app_commands.Range[str, 1, MAX_EMOJI_LENGTH] | None = None,
        descrizione: app_commands.Range[str, 1, form.MAX_DESCRIZIONE_VOCE] | None = None,
    ) -> None:
        if interaction.guild is None:
            return

        label = label.strip()
        if not label:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_il_nome_della_categoria_non"), ephemeral=True
            )
            return
        if emoji is not None and not looks_like_emoji(emoji.strip()):
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_quella_non_sembra_un_emoji_2"),
                ephemeral=True,
            )
            return

        # Un menu a tendina tiene 25 opzioni (LIM-6). Aggiornare una
        # categoria che esiste già non ne aggiunge una.
        esistenti = await ticket_repo.list_categories(interaction.guild.id)
        if len(esistenti) >= MAX_TICKET_CATEGORIES and label not in {c.label for c in esistenti}:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_hai_gia_categorie_il_massimo", v1=MAX_TICKET_CATEGORIES),
                ephemeral=True,
            )
            return

        emoji = emoji.strip() if emoji is not None else None
        await ticket_repo.add_category(interaction.guild.id, label, category.id, emoji, (descrizione or '').strip() or None)
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_categoria_impostata_su", label=label, name=category.name), ephemeral=True
        )

    @comando_di_gruppo(
        "admin-ticket",
        nome="togli",
        descrizione="Rimuovi una categoria di ticket.",
        sottogruppo=SOTTOGRUPPI["admin-ticket categoria"],
    )
    @app_commands.describe(label="Il nome esatto della categoria da rimuovere")
    async def ticket_category_remove(
        self,
        interaction: discord.Interaction,
        label: app_commands.Range[str, 1, MAX_CATEGORY_LABEL_LENGTH],
    ) -> None:
        if interaction.guild is None:
            return
        rimossa = await ticket_repo.remove_category(interaction.guild.id, label.strip())
        if rimossa:
            await interaction.response.send_message(await testo_per(interaction, "tickets_categoria_rimossa", label=label), ephemeral=True)
        else:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_nessuna_categoria_chiamata", label=label), ephemeral=True
            )

    @comando_di_gruppo(
        "admin-ticket",
        nome="elenco",
        descrizione="Elenca le categorie di ticket configurate.",
        sottogruppo=SOTTOGRUPPI["admin-ticket categoria"],
    )
    async def ticket_category_list(self, interaction: discord.Interaction) -> None:
        if interaction.guild is None:
            return
        categorie = await ticket_repo.list_categories(interaction.guild.id)
        if not categorie:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_nessuna_categoria_configurata_il_pannell"),
                ephemeral=True,
            )
            return
        # In un embed: 25 categorie con nomi lunghi superano i 2000
        # caratteri di un messaggio, ma stanno nei 4096 della descrizione.
        righe = [
            f"- {c.emoji or ''} **{truncate_label(c.label)}** -> <#{c.category_id}>"
            for c in categorie[:MAX_TICKET_CATEGORIES]
        ]
        mostrate: list[str] = []
        lunghezza = 0
        for riga in righe:
            lunghezza += len(riga) + 1
            if lunghezza > 4000:
                break
            mostrate.append(riga)
        if len(mostrate) < len(categorie):
            mostrate.append(await testo_per(interaction, "tickets_categorie_altre", n=len(categorie) - len(mostrate)))
        embed = discord.Embed(
            title=await testo_per(interaction, "tickets_categorie_dei_ticket"),
            description="\n".join(mostrate),
            color=discord.Color.blurple(),
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # ================================================================
    # SPEC.md §13.13 — ruoli di supporto multipli
    # ================================================================
    @comando_di_gruppo(
        "admin-ticket",
        nome="aggiungi",
        descrizione="Aggiungi un ruolo di supporto.",
        sottogruppo=SOTTOGRUPPI["admin-ticket ruolo"],
    )
    @app_commands.describe(
        role="Il ruolo da aggiungere",
        livello="Addetto: vede e risponde. Admin: chiude, forza la chiusura, «solo admin»",
    )
    @app_commands.choices(
        livello=[app_commands.Choice(name=n, value=n) for n in (LIVELLO_ADDETTO, LIVELLO_ADMIN)]
    )
    async def ticket_support_role_add(
        self, interaction: discord.Interaction, role: discord.Role, livello: app_commands.Choice[str] | None = None
    ) -> None:
        if interaction.guild is None:
            return
        esito = await ticket_setup.aggiungi_ruolo_supporto(
            interaction.guild, role, livello.value if livello is not None else None, interaction.user.id
        )
        if esito is ticket_setup.Esito.TROPPI_RUOLI:
            await interaction.response.send_message(await testo_per(interaction, "tickets_troppi_ruoli_supporto", massimo=ticket_setup.MAX_RUOLI_SUPPORTO), ephemeral=True)
            return
        if livello is not None:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_ruolo_livello_impostato", mention=role.mention, livello=livello.value),
                ephemeral=True,
            )
            return
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_aggiunto_ai_ruoli_di_supporto", mention=role.mention), ephemeral=True
        )

    @comando_di_gruppo(
        "admin-ticket",
        nome="togli",
        descrizione="Rimuovi un ruolo di supporto.",
        sottogruppo=SOTTOGRUPPI["admin-ticket ruolo"],
    )
    @app_commands.describe(role="Il ruolo da rimuovere")
    async def ticket_support_role_remove(self, interaction: discord.Interaction, role: discord.Role) -> None:
        if interaction.guild is None:
            return
        rimosso = await ticket_setup.togli_ruolo_supporto(interaction.guild.id, role.id, interaction.user.id) is ticket_setup.Esito.OK
        if not rimosso:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_non_tra_ruoli_di_supporto", mention=role.mention), ephemeral=True
            )
            return
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_rimosso_dai_ruoli_di_supporto", mention=role.mention),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-ticket",
        nome="elenco",
        descrizione="Elenca i ruoli di supporto configurati.",
        sottogruppo=SOTTOGRUPPI["admin-ticket ruolo"],
    )
    async def ticket_support_role_list(self, interaction: discord.Interaction) -> None:
        if interaction.guild is None:
            return
        ruoli_id = await _support_role_ids(interaction.guild.id)
        if not ruoli_id:
            await interaction.response.send_message(await testo_per(interaction, "tickets_nessun_ruolo_di_supporto_configurato"), ephemeral=True)
            return
        livelli = await ticket_repo.livelli_ruoli(interaction.guild.id)
        righe = [f"<@&{rid}> ({livelli.get(rid, LIVELLO_ADDETTO)})" for rid in ruoli_id]
        await interaction.response.send_message(", ".join(righe), ephemeral=True)

    # ================================================================
    # SPEC.md §13.12 — statistiche
    # ================================================================
    @comando_di_gruppo(
        "admin-ticket",
        nome="stats",
        descrizione="Statistiche del sistema di ticket.",
    )
    @app_commands.describe(
        operator="Mostra le statistiche di questo operatore invece di quelle del server",
        dettagli="Aggiungi giorni, arretrato, ore di punta, tempo di soluzione, motivi e voti per operatore",
    )
    async def ticket_stats(
        self, interaction: discord.Interaction, operator: discord.Member | None = None, dettagli: bool = False
    ) -> None:
        if interaction.guild is None:
            return
        if dettagli and operator is None:
            await self._statistiche_avanzate(interaction)
            return

        if operator is not None:
            stats = await ticket_repo.get_operator_stats(interaction.guild.id, operator.id)
            embed = discord.Embed(
                title=await testo_per(interaction, "tickets_statistiche_ticket", display_name=operator.display_name),
                color=discord.Color.blurple(),
            )
            embed.add_field(name=await testo_per(interaction, "tickets_presi_in_carico"), value=str(stats.claimed_count))
            embed.add_field(name=await testo_per(interaction, "tickets_chiusi"), value=str(stats.closed_count))
            embed.add_field(
                name=await testo_per(interaction, "tickets_tempo_medio_di_prima_risposta"),
                value=format_duration_seconds(stats.avg_response_seconds),
            )
        else:
            stats = await ticket_repo.get_guild_stats(interaction.guild.id)
            embed = discord.Embed(title=await testo_per(interaction, "tickets_statistiche_ticket_del_server"), color=discord.Color.blurple())
            embed.add_field(name=await testo_per(interaction, "tickets_totali"), value=str(stats.total_count))
            embed.add_field(name=await testo_per(interaction, "tickets_aperti"), value=str(stats.open_count))
            embed.add_field(name=await testo_per(interaction, "tickets_chiusi"), value=str(stats.closed_count))
            embed.add_field(
                name=await testo_per(interaction, "tickets_tempo_medio_di_prima_risposta"),
                value=format_duration_seconds(stats.avg_response_seconds),
            )
            media, voti = await ticket_repo.get_rating_summary(interaction.guild.id)
            embed.add_field(name=await testo_per(interaction, "tickets_voto_medio"), value=form.Media(media, voti).testo(await lingua_interazione(interaction)))

        await interaction.response.send_message(embed=embed, ephemeral=True)

    async def _statistiche_avanzate(self, interaction: discord.Interaction) -> None:
        """TKT-077: i numeri in più. «Chiusi con una sola risposta» non si può contare (i messaggi non si salvano): si
        mostrano i chiusi senza nessuna risposta dello staff, che è il caso più utile."""
        dati = await ticket_repo.get_statistiche_avanzate(interaction.guild.id)
        embed = discord.Embed(title=await testo_per(interaction, "tickets_stat_titolo"), color=discord.Color.blurple())
        antico = dati["piu_vecchio"]
        arretrato = str(dati["aperti"]) + (
            f" · {await testo_per(interaction, 'tickets_stat_piu_vecchio')}: {discord.utils.format_dt(antico, 'R')}" if antico else ""
        )
        campi = (
            ("tickets_stat_arretrato", arretrato),
            ("tickets_stat_soluzione", format_duration_seconds(dati["soluzione_s"])),
            ("tickets_stat_senza_risposta", f"{dati['senza_risposta']} / {dati['chiusi']}"),
            ("tickets_stat_giorni", stat_logic.riga_giorni(dati["giorni"])),
            ("tickets_stat_ore", stat_logic.riga_ore(dati["ore"])),
            ("tickets_stat_motivi", stat_logic.riga_motivi(dati["motivi"])),
            ("tickets_stat_operatori", stat_logic.riga_operatori(dati["operatori"])),
        )
        for chiave, valore in campi:
            embed.add_field(name=await testo_per(interaction, chiave), value=valore[:1024], inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())

    @comando_di_gruppo(
        "admin-ticket",
        nome="log",
        descrizione="Quali azioni sui ticket finiscono nel log, e in quale canale.",
    )
    @app_commands.describe(
        azione="Quale azione (o tutte)", acceso="Sì: scrivila nel log; no: non scriverla",
        canale="Canale di testo dei log dei ticket (predefinito: il canale dei log del server)",
    )
    @app_commands.choices(azione=[app_commands.Choice(name=n, value=n) for n in (*ticket_log_logic.AZIONI, ticket_log_logic.TUTTE)])
    async def ticket_log(
        self,
        interaction: discord.Interaction,
        azione: app_commands.Choice[str] | None = None,
        acceso: bool = True,
        canale: discord.TextChannel | None = None,
    ) -> None:
        """TKT-076: un interruttore per azione (tutti spenti finché non li accendi). Senza azione mostra lo stato."""
        if interaction.guild is None:
            return
        if canale is not None:
            permessi = canale.permissions_for(interaction.guild.me)
            if not (permessi.view_channel and permessi.send_messages and permessi.embed_links):
                await interaction.response.send_message(await testo_per(interaction, "tickets_log_canale_senza_permessi"), ephemeral=True)
                return
            await router.output_channel_repo.imposta(interaction.guild.id, router.TIPO_TICKET, canale.id)
        if azione is not None:
            await ticket_log_repo.imposta(interaction.guild.id, ticket_log_logic.azioni_scelte(azione.value), acceso)
        accese = await ticket_log_repo.accese(interaction.guild.id)
        elenco = ", ".join(n for n in ticket_log_logic.AZIONI if n in accese) or await testo_per(interaction, "tickets_log_nessuna")
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_log_stato", v1=elenco), ephemeral=True, allowed_mentions=discord.AllowedMentions.none()
        )
