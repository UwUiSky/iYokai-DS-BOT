"""
cogs/leveling/_livelli.py
=========================
Rank card, classifiche, premi, calcolo dei livelli, ruoli-premio, vincitori mensili, modifica degli XP di un membro.
Funzioni coperte: SPEC §15, §23.6; LIV-013, LIV-053, LIV-061
"""

from __future__ import annotations

import io

import discord
from discord import app_commands

from core.command_groups import SOTTOGRUPPI, comando_di_gruppo
from core import livelli_funzione
from core.i18n import lingua_interazione, t, testo_per
from core.role_safety import check_role_assignable
from core.lore_nomi_logic import titolo_livello
from core.repositories.ai_repo import ai_repo
from core.repositories.leveling_repo import leveling_repo
from core.repositories.level_reward_repo import level_reward_repo
from core.repositories.leveling_settings_repo import leveling_settings_repo
from core.monthly_winners_logic import MEDALS, previous_period_key
from cogs.leveling._pagine import invia_lista
from core.repositories.monthly_winners_repo import monthly_winners_repo
from core.rank_card_image import (
    COLORE_DI_BASE,
    TEMA_DI_BASE,
    DatiRankCard,
    render_rank_card,
)
from core.safe_image import SandboxNonDisponibile, run_image_task
from core import economia_registro
from core.leveling_azzera_logic import rifiutato_dal_blocco
from core.repositories.top_settimanale_repo import top_settimanale_repo
from core.top_settimanale_logic import settimana_precedente
from core.leveling_logic import (
    level_for_xp,
    LIVELLO_MASSIMO,
    MAX_RUOLI_PER_LIVELLO,
    colore_valido,
    week_key,
    stima_per_livello,
    xp_for_level,
)
from cogs.leveling._comune import (
    _comando_rifiutato,
    _completa_sfondo_pronto,
    _format_seconds,
    _salva_sfondo,
    _sfondo_dal_catalogo,
    logger,
)
from cogs.leveling._impostazioni import _CHIAVI_MOLTIPLICATORI, _SCELTE_TEMA
RUOLI_PREMIO_PER_PAGINA = 20


_SG_RUOLI = ("ruoli", "Ruoli: ruoli-premio per livello e menu di ruoli")

_SCELTE_AZIONE_XP = [
    app_commands.Choice(name="Aggiungi XP", value="aggiungi"),
    app_commands.Choice(name="Togli XP", value="togli"),
    app_commands.Choice(name="Imposta il livello", value="livello"),
    app_commands.Choice(name="Imposta gli XP dentro il livello", value="xp_nel_livello"),
    app_commands.Choice(name="Azzera XP e livello", value="azzera"),
]


class ComandiLivelli:
    """I comandi `/level` e quelli dei ruoli-premio."""

    # ================================================================
    # Comandi
    # ================================================================
    @comando_di_gruppo(
        "level",
        nome="rank",
        descrizione="Mostra la rank card: livello, XP, posizione e coin.",
    )
    @app_commands.describe(
        member="Il membro di cui vedere la card (facoltativo)",
        colore="Il tuo colore, es. #FF8800 (resta salvato)",
        tema="Lo sfondo della tua card (resta salvato)",
        reimposta="Torna al colore, al tema e allo sfondo di base",
        sfondo="Un'immagine tua come sfondo di card e profilo (PNG, JPEG, WEBP; max 8 MB)",
        colore_testo="Colore del nome e dell'anello dell'avatar, es. #FFFFFF (resta salvato)",
        velo="Quanto il pannello copre lo sfondo, da 0 (si vede tutto) a 100 (resta salvato)",
        sfondo_pronto="Uno sfondo già pronto (al posto di un'immagine tua)",
    )
    @app_commands.choices(tema=_SCELTE_TEMA)
    @app_commands.autocomplete(sfondo_pronto=_completa_sfondo_pronto)
    async def rank(
        self,
        interaction: discord.Interaction,
        member: discord.Member | None = None,
        colore: app_commands.Range[str, 1, 20] | None = None,
        tema: app_commands.Choice[str] | None = None,
        reimposta: bool | None = None,
        sfondo: discord.Attachment | None = None,
        colore_testo: app_commands.Range[str, 1, 7] | None = None,
        velo: app_commands.Range[int, 0, 100] | None = None,
        sfondo_pronto: app_commands.Range[str, 1, 20] | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        # NF-12: il disegno e il download dell'avatar possono superare i 3
        # secondi, quindi si risponde subito.
        await interaction.response.defer()

        target = member or interaction.user
        nota = None
        vuole_cambiare = (
            colore is not None or tema is not None or reimposta or sfondo is not None
            or colore_testo is not None or velo is not None or sfondo_pronto is not None
        )
        if vuole_cambiare:
            if target.id != interaction.user.id:
                nota = await testo_per(interaction, "leveling_card_solo_la_tua", pubblica=True)
            elif reimposta:
                await leveling_repo.reset_rank_card_prefs(target.id)
                nota = await testo_per(interaction, "leveling_card_riportata_base", pubblica=True)
            else:
                esadecimale = None
                if colore is not None:
                    esadecimale = colore_valido(colore)
                    if esadecimale is None:
                        await interaction.followup.send(
                            await testo_per(interaction, "leveling_il_colore_deve_essere_nel"),
                            ephemeral=True,
                        )
                        return
                if sfondo is not None:
                    errore = await _salva_sfondo(target.id, sfondo)
                    if errore:
                        await interaction.followup.send(await testo_per(interaction, errore), ephemeral=True)
                        return
                elif sfondo_pronto is not None:  # LIV-053
                    disegnato = await _sfondo_dal_catalogo(sfondo_pronto)
                    if disegnato is None:
                        await interaction.followup.send(await testo_per(interaction, "sfondo_pronto_sconosciuto"), ephemeral=True)
                        return
                    await leveling_repo.set_sfondo_card(target.id, disegnato)
                await leveling_repo.set_rank_card_prefs(
                    target.id, colore=esadecimale, tema=tema.value if tema else None
                )
                if colore_testo is not None or velo is not None:  # LIV-051, LIV-054
                    esa_testo = colore_valido(colore_testo) if colore_testo is not None else None
                    if colore_testo is not None and esa_testo is None:
                        await interaction.followup.send(
                            await testo_per(interaction, "leveling_il_colore_deve_essere_nel"), ephemeral=True
                        )
                        return
                    await leveling_repo.set_card_extra(target.id, colore_testo=esa_testo, velo=velo)

        if isinstance(target, discord.Member):  # LIV-043: chi guarda la card ricontrolla i suoi premi
            try:
                await self.sincronizza_premi(interaction.guild, target)
            except Exception:
                logger.warning("Premi di %s non ricontrollati da /level rank.", target.id, exc_info=True)

        totali = await leveling_repo.get_totals(interaction.guild.id, target.id)
        posizione = await leveling_repo.get_xp_position(interaction.guild.id, target.id)
        colore_salvato, tema_salvato = await leveling_repo.get_rank_card_prefs(target.id)
        colore_testo_salvato, velo_salvato = await leveling_repo.get_card_extra(target.id)

        formula = (await self._config(interaction.guild.id)).impostazioni.formula
        xp_livello_attuale = xp_for_level(totali.level, formula)
        xp_prossimo_livello = xp_for_level(totali.level + 1, formula)
        progresso = totali.xp_total - xp_livello_attuale
        richiesti = xp_prossimo_livello - xp_livello_attuale
        impostazioni = (await self._config(interaction.guild.id)).impostazioni
        tetto = impostazioni.max_level
        if tetto and totali.level >= tetto:
            progresso, richiesti = 0, 0  # al livello massimo non c'è un prossimo livello

        try:
            avatar = await target.display_avatar.read()
        except Exception:  # anche errori di rete (aiohttp) dopo il defer: la card esce senza avatar
            avatar = None
        dati = DatiRankCard(
            nome=target.display_name,
            livello=totali.level,
            xp_nel_livello=progresso,
            xp_richiesti=richiesti,
            xp_totale=totali.xp_total,
            posizione=posizione,
            coin=totali.coins_total,
            colore=colore_salvato or await self._colore_server(interaction.guild, impostazioni) or COLORE_DI_BASE,
            tema=tema_salvato or TEMA_DI_BASE,
            colore_testo=colore_testo_salvato,
            velo=velo_salvato,
        )
        immagine_sfondo = None
        if impostazioni.card_images:  # LIV-055: senza sfondo suo, vale quello del server
            immagine_sfondo = await leveling_repo.get_sfondo_card(target.id) or await leveling_repo.get_sfondo_server(
                interaction.guild.id
            )
        try:
            png = await run_image_task(render_rank_card, dati, avatar, immagine_sfondo)
        except (SandboxNonDisponibile, Exception):
            logger.exception("Rank card non disegnata per %s: mando l'embed.", target.id)
            ai_cfg = await ai_repo.get_config(interaction.guild.id)  # nomi a tema (§25.69)
            embed = discord.Embed(
                title=await testo_per(interaction, "leveling_livello_di", display_name=target.display_name, pubblica=True), color=discord.Color.blurple()
            )
            embed.set_thumbnail(url=target.display_avatar.url)
            embed.add_field(
                name=await testo_per(interaction, "app_profilo_livello", pubblica=True),
                value=titolo_livello(ai_cfg.lore_tema, ai_cfg.prefisso_titolo, totali.level) if ai_cfg.prefisso_titolo else str(totali.level),
                inline=True,
            )
            nome_xp = await testo_per(interaction, "leveling_punti_totale", pubblica=True, nome=ai_cfg.nome_punti) if ai_cfg.nome_punti else await testo_per(interaction, "leveling_xp_totale", pubblica=True)
            embed.add_field(name=nome_xp, value=str(totali.xp_total), inline=True)
            embed.add_field(name=await testo_per(interaction, "leveling_coin", pubblica=True), value=str(totali.coins_total), inline=True)
            embed.add_field(
                name=await testo_per(interaction, "leveling_progresso_al_prossimo_livello", pubblica=True),
                value=await testo_per(interaction, "leveling_xp", progresso=progresso, richiesti=richiesti, pubblica=True) if richiesti else await testo_per(interaction, "leveling_livello_massimo", pubblica=True),
                inline=False,
            )
            await interaction.followup.send(nota, embed=embed)
            return

        await interaction.followup.send(nota, file=discord.File(io.BytesIO(png), filename="rank.png"))

    @comando_di_gruppo(
        "level",
        nome="premi",
        descrizione="Mostra i ruoli-premio dei livelli e i moltiplicatori di XP attivi.",
    )
    async def premi(self, interaction: discord.Interaction) -> None:
        """ECO-150: l'elenco dei premi di ogni livello (ruoli-premio) e dei moltiplicatori attivi."""
        """LIV-048 e LIV-027: elenco pubblico di ruoli-premio e moltiplicatori."""
        if await _comando_rifiutato(interaction):
            return
        guild = interaction.guild
        ricompense = await level_reward_repo.list_rewards(guild.id)
        config = await self._config(guild.id)
        lingua = await lingua_interazione(interaction, pubblica=True)  # elenco pubblico
        righe = [t("leveling_premi_riga_livello", lingua, livello=r.level_threshold, ruolo=f"<@&{r.role_id}>") for r in ricompense]
        moltiplicatori = [t("leveling_premi_molt_canale", lingua, fattore=f"{f:g}", canale=f"<#{c}>") for c, f in sorted(config.mult_canali.items())]
        moltiplicatori += [t("leveling_premi_molt_ruolo", lingua, fattore=f"{f:g}", ruolo=f"<@&{r}>") for r, f in sorted(config.mult_ruoli.items())]
        if moltiplicatori:
            modo = t(_CHIAVI_MOLTIPLICATORI[config.impostazioni.multiplier_mode], lingua)
            righe += ["", t("leveling_premi_molt_titolo", lingua, modo=modo), *moltiplicatori]
        if not righe:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_questo_server_non_ha_ruoli"), ephemeral=True
            )
            return
        await invia_lista(
            interaction, t("leveling_premi_titolo", lingua), righe, discord.Color.gold(),
            ephemeral=False, per_pagina=RUOLI_PREMIO_PER_PAGINA,
        )

    @comando_di_gruppo(
        "level",
        nome="livelli-recenti",
        descrizione="Gli ultimi 25 level-up del server.",
    )
    async def livelli_recenti(self, interaction: discord.Interaction) -> None:
        """LIV-039: registro degli ultimi level-up (si riempie da solo)."""
        if await _comando_rifiutato(interaction):
            return
        ultimi = await leveling_repo.ultimi_level_up(interaction.guild.id)
        if not ultimi:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_nessun_level_up_registrato_finora"), ephemeral=True
            )
            return
        lingua = await lingua_interazione(interaction, pubblica=True)
        righe = [
            t("leveling_livelli_recenti_riga", lingua, utente=f"<@{utente}>", livello=livello, quando=int(quando.timestamp()))
            for utente, livello, quando in ultimi
        ]
        embed = discord.Embed(
            title=await testo_per(interaction, "leveling_livelli_recenti", pubblica=True), description="\n".join(righe), color=discord.Color.blurple()
        )
        await interaction.response.send_message(embed=embed, allowed_mentions=discord.AllowedMentions.none())

    # ================================================================
    # Classifiche
    # ================================================================
    @comando_di_gruppo(
        "level",
        nome="leaderboard",
        descrizione="Mostra la classifica del server.",
    )
    @app_commands.describe(
        metric="XP, XP da messaggi o vocale, coin, minuti in vocale o reazioni (questi: di sempre)",
        period="Questa settimana, questo mese o di sempre",
        posizioni="Quante posizioni mostrare, da 10 a 100 (a pagine)",
        solo_presenti="Sì = niente chi ha lasciato il server",
    )
    @app_commands.choices(
        metric=[
            app_commands.Choice(name="XP", value="xp"),
            app_commands.Choice(name="Coin", value="coins"),
            app_commands.Choice(name="XP da messaggi", value="xp_testo"),  # LIV-013
            app_commands.Choice(name="XP da vocale", value="xp_vocale"),  # LIV-013
            app_commands.Choice(name="Minuti in vocale", value="voce"),  # LIV-059
            app_commands.Choice(name="Reazioni messe", value="reazioni"),  # LIV-060
            app_commands.Choice(name="Reazioni ricevute", value="reazioni_ricevute"),  # LIV-060
        ],
        period=[
            app_commands.Choice(name="Questa settimana", value="week"),
            app_commands.Choice(name="Questo mese", value="month"),
            app_commands.Choice(name="Di sempre", value="alltime"),
        ],
    )
    async def leaderboard(
        self,
        interaction: discord.Interaction,
        metric: app_commands.Choice[str],
        period: app_commands.Choice[str],
        posizioni: app_commands.Range[int, 10, 100] = 10,
        solo_presenti: bool = False,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return

        richieste = min(300, posizioni * 3) if solo_presenti else posizioni  # ECO-013: se ne chiedono di più, poi si tolgono gli usciti
        if metric.value == "voce":
            voci = await leveling_repo.top_minuti_vocale(interaction.guild.id, richieste)
        elif metric.value in ("xp_testo", "xp_vocale"):  # LIV-013
            voci = await leveling_repo.top_xp_tipo(interaction.guild.id, metric.value[3:], richieste)
        elif metric.value in ("reazioni", "reazioni_ricevute"):
            voci = await leveling_repo.top_reazioni(
                interaction.guild.id, metric.value == "reazioni_ricevute", richieste
            )
        elif metric.value == "xp" and period.value == "alltime":
            voci = await leveling_repo.top_xp_alltime(interaction.guild.id, richieste)
        elif metric.value == "xp":
            voci = await leveling_repo.top_xp_period(
                interaction.guild.id, richieste, week_key() if period.value == "week" else None
            )
        elif metric.value == "coins" and period.value == "alltime":
            voci = await leveling_repo.top_coins_alltime(interaction.guild.id, richieste)
        else:
            voci = await leveling_repo.top_coins_period(
                interaction.guild.id, richieste, week_key() if period.value == "week" else None
            )
        if solo_presenti:  # ECO-013
            voci = [v for v in voci if interaction.guild.get_member(v.user_id) is not None][:posizioni]

        if not voci:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_nessun_dato_ancora_disponibile_per"), ephemeral=True
            )
            return

        moneta = await self._moneta(interaction.guild.id)
        config_livelli = await self._config(interaction.guild.id)
        lingua = await lingua_interazione(interaction, pubblica=True)  # la classifica è pubblica
        righe = []
        for posizione, voce in enumerate(voci, start=1):
            prefisso = MEDALS[posizione - 1] if posizione <= len(MEDALS) else f"{posizione}."
            # LIV-013: «XP (livello N)» dal solo XP di quel tipo
            unita = {
                "xp": "XP", "xp_testo": "XP", "xp_vocale": "XP",
                "voce": t("leveling_classifica_unita_minuti", lingua),
                "reazioni": t("leveling_classifica_unita_reazioni", lingua),
                "reazioni_ricevute": t("leveling_classifica_unita_reazioni", lingua),
            }.get(metric.value, moneta)
            livello_tipo = (
                t("leveling_classifica_livello_tipo", lingua, livello=level_for_xp(voce.amount, config_livelli.impostazioni.max_level, config_livelli.impostazioni.formula))
                if metric.value in ("xp_testo", "xp_vocale") else ""
            )
            righe.append(f"{prefisso} <@{voce.user_id}> — **{voce.amount}** {unita}{livello_tipo}")

        solo_sempre = metric.value in ("voce", "reazioni", "reazioni_ricevute", "xp_testo", "xp_vocale")
        titolo = t(
            "leveling_classifica_titolo", lingua,
            metrica=t(f"leveling_metrica_{metric.value}", lingua),
            periodo=t(f"leveling_periodo_{'alltime' if solo_sempre else period.value}", lingua),
        )
        if posizioni > 10:
            await invia_lista(
                interaction, titolo, righe, discord.Color.gold(), per_pagina=10
            )
            return
        embed = discord.Embed(
            title=titolo,
            description="\n".join(righe),
            color=discord.Color.gold(),
        )
        await interaction.response.send_message(embed=embed)

    @comando_di_gruppo(
        "level",
        nome="calcola",
        descrizione="Quanti messaggi o minuti in vocale mancano per arrivare a un livello.",
    )
    @app_commands.describe(
        livello="Il livello che vuoi raggiungere", member="Di chi fare il calcolo (facoltativo)"
    )
    async def calcola(
        self,
        interaction: discord.Interaction,
        livello: app_commands.Range[int, 1, 1000],
        member: discord.Member | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        impostazioni = (await self._config(interaction.guild.id)).impostazioni
        if impostazioni.max_level and livello > impostazioni.max_level:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_il_livello_massimo_di_questo", max_level=impostazioni.max_level), ephemeral=True
            )
            return
        target = member or interaction.user
        totali = await leveling_repo.get_totals(interaction.guild.id, target.id)
        stima = stima_per_livello(
            totali.xp_total, livello, impostazioni.text_xp, impostazioni.text_cooldown_seconds,
            impostazioni.voice_xp_per_minute, impostazioni.formula,
        )
        lingua = await lingua_interazione(interaction)
        if stima.xp_mancanti == 0:
            testo = t("leveling_stima_gia_raggiunto", lingua, mention=target.mention, livello=livello)
        else:
            vocale = (
                t("leveling_stima_minuti_vocale", lingua, minuti=stima.minuti_vocale)
                if stima.minuti_vocale is not None
                else t("leveling_stima_niente_vocale", lingua)
            )
            testo = t(
                "leveling_stima_mancano", lingua, mention=target.mention, livello=livello, xp_mancanti=stima.xp_mancanti,
                messaggi=stima.messaggi, tempo_minimo=_format_seconds(stima.secondi_minimi_testo),
                cooldown=impostazioni.text_cooldown_seconds, vocale=vocale,
            )
        embed = discord.Embed(
            title=await testo_per(interaction, "leveling_verso_il_livello", livello=livello), description=testo, color=discord.Color.blurple()
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # ================================================================
    # Ruoli-premio (SPEC.md §15.13)
    # ================================================================

    @comando_di_gruppo(
        "admin-livelli",
        nome="aggiungi",
        descrizione="Assegna un ruolo a chi raggiunge un livello.",
        sottogruppo=SOTTOGRUPPI["admin-livelli premi"],
    )
    @app_commands.describe(
        level="Livello richiesto",
        role="Ruolo da assegnare al raggiungimento (fino a 3 per livello)",
        avvisa_dm="Manda un messaggio privato a chi riceve il ruolo",
        livello_vocale="Serve anche questo livello vocale (0 = basta il livello)",
    )
    async def level_roles_add(
        self,
        interaction: discord.Interaction,
        level: app_commands.Range[int, 1, 1000],
        role: discord.Role,
        avvisa_dm: bool = False,
        livello_vocale: app_commands.Range[int, 0, 1000] = 0,
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        if not isinstance(interaction.user, discord.Member):
            return

        motivo_rifiuto = check_role_assignable(guild, role, interaction.user, self_service=True, lingua=await lingua_interazione(interaction))
        if motivo_rifiuto is not None:
            await interaction.response.send_message(motivo_rifiuto, ephemeral=True)
            return

        # LIV-042: il primo ruolo di un livello è libero; dal secondo vale il livello di abbonamento.
        gia = [r for r in await level_reward_repo.list_rewards(guild.id) if r.level_threshold == level]
        if gia and role.id not in {r.role_id for r in gia}:
            livello_abb = livelli_funzione.livello_di("livelli_piu_ruoli")
            if not await livelli_funzione.ha_livello(interaction, livello_abb, "livelli_piu_ruoli"):
                await interaction.response.send_message(
                    await testo_per(interaction, "premi_piu_ruoli_livello_abbonamento",
                                    livello=livelli_funzione.etichetta_livello(livello_abb, await lingua_interazione(interaction))),
                    ephemeral=True,
                )
                return
        esito = await level_reward_repo.add_reward(
            guild.id, level_threshold=level, role_id=role.id, avvisa_dm=avvisa_dm, livello_vocale=livello_vocale
        )
        if esito is None:
            await interaction.response.send_message(
                await testo_per(interaction, "premi_livello_pieno", massimo=MAX_RUOLI_PER_LIVELLO), ephemeral=True
            )
            return
        await interaction.response.send_message(
            await testo_per(interaction, "leveling_chi_raggiunge_il_livello_ricevera", level=level, mention=role.mention),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-livelli",
        nome="togli",
        descrizione="Rimuove un ruolo-premio configurato.",
        sottogruppo=SOTTOGRUPPI["admin-livelli premi"],
    )
    @app_commands.describe(reward_id="ID della ricompensa (vedi /admin-livelli premi elenco)")
    async def level_roles_remove(self, interaction: discord.Interaction, reward_id: int) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        rimossa = await level_reward_repo.remove_reward(reward_id, guild.id)
        if rimossa:
            await interaction.response.send_message(await testo_per(interaction, "leveling_ruolo_premio_rimosso"), ephemeral=True)
        else:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_nessun_ruolo_premio_trovato_con"), ephemeral=True
            )

    @comando_di_gruppo(
        "admin-livelli",
        nome="elenco",
        descrizione="Mostra i ruoli-premio configurati su questo server.",
        sottogruppo=SOTTOGRUPPI["admin-livelli premi"],
    )
    async def level_roles_list(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        ricompense = await level_reward_repo.list_rewards(guild.id)
        if not ricompense:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_nessun_ruolo_premio_configurato_su"), ephemeral=True
            )
            return

        lingua = await lingua_interazione(interaction)
        righe = [t("leveling_ruoli_premio_riga", lingua, id=r.id, livello=r.level_threshold, ruolo=f"<@&{r.role_id}>") for r in ricompense]
        await invia_lista(
            interaction, t("leveling_ruoli_premio_titolo", lingua), righe, discord.Color.gold(),
            ephemeral=True, per_pagina=RUOLI_PREMIO_PER_PAGINA,
        )


    # ================================================================
    # Annuncio vincitori mensile (SPEC.md §15.11)
    # ================================================================

    @comando_di_gruppo(
        "admin-economia",
        nome="vincitori-set",
        descrizione="Imposta il canale dove annunciare i vincitori del mese.",
        sottogruppo=SOTTOGRUPPI["admin-economia annunci"],
    )
    @app_commands.describe(
        channel="Canale dell'annuncio",
        settimanale="Sì = annuncia la top 10 di ogni settimana (il lunedì) invece dei vincitori del mese",
        registro="Sì = il canale riceve ogni minuto il riepilogo dei movimenti di monete (ECO-006)",
    )
    async def monthly_winners_set(
        self, interaction: discord.Interaction, channel: discord.TextChannel, settimanale: bool = False,
        registro: bool = False,
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        if registro:  # ECO-006
            permessi = channel.permissions_for(guild.me)
            if not (permessi.view_channel and permessi.send_messages and permessi.embed_links):
                await interaction.response.send_message(
                    await testo_per(interaction, "annuncio_prova_permessi", canale=channel.mention), ephemeral=True
                )
                return
            await economia_registro.imposta(guild.id, channel.id)
            await interaction.response.send_message(
                await testo_per(interaction, "economia_registro_attivo", mention=channel.mention), ephemeral=True
            )
            return

        if settimanale:  # LIV-061
            permessi = channel.permissions_for(guild.me)
            if not (permessi.view_channel and permessi.send_messages and permessi.embed_links):
                await interaction.response.send_message(
                    await testo_per(interaction, "annuncio_prova_permessi", canale=channel.mention), ephemeral=True
                )
                return
            await top_settimanale_repo.imposta(guild.id, channel.id, gia_coperta=settimana_precedente())
            await interaction.response.send_message(
                await testo_per(interaction, "top_settimanale_attiva", mention=channel.mention), ephemeral=True
            )
            return
        await monthly_winners_repo.set_channel(
            guild.id, channel.id, already_covered_period=previous_period_key()
        )
        await interaction.response.send_message(
            await testo_per(interaction, "leveling_vincitori_del_mese_verranno_annunciati", mention=channel.mention),
            ephemeral=True,
        )

    @comando_di_gruppo(
        "admin-economia",
        nome="vincitori-off",
        descrizione="Disattiva l'annuncio dei vincitori del mese.",
        sottogruppo=SOTTOGRUPPI["admin-economia annunci"],
    )
    @app_commands.describe(
        settimanale="Sì = spegne la top 10 della settimana invece dei vincitori del mese",
        registro="Sì = spegne il registro dei movimenti di monete (ECO-006)",
    )
    async def monthly_winners_disable(
        self, interaction: discord.Interaction, settimanale: bool = False, registro: bool = False
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        if registro:  # ECO-006
            chiave = "economia_registro_spento" if await economia_registro.togli(guild.id) else "economia_registro_non_era_attivo"
            await interaction.response.send_message(await testo_per(interaction, chiave), ephemeral=True)
            return

        if settimanale:  # LIV-061
            chiave = "top_settimanale_spenta" if await top_settimanale_repo.togli(guild.id) else "top_settimanale_non_era_attiva"
            await interaction.response.send_message(await testo_per(interaction, chiave), ephemeral=True)
            return
        if await monthly_winners_repo.disable(guild.id):
            await interaction.response.send_message(await testo_per(interaction, "leveling_annuncio_mensile_disattivato"), ephemeral=True)
        else:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_annuncio_mensile_non_era_attivo"), ephemeral=True
            )

    @comando_di_gruppo(
        "admin-livelli",
        nome="membro",
        descrizione="Modifica XP e livello di un membro.",
    )
    @app_commands.describe(
        azione="Cosa fare",
        membro="Il membro",
        valore="XP o livello (non serve per azzerare)",
    )
    @app_commands.choices(azione=_SCELTE_AZIONE_XP)
    async def gestione_xp(
        self,
        interaction: discord.Interaction,
        azione: app_commands.Choice[str],
        membro: discord.Member,
        valore: app_commands.Range[int, 0, 10_000_000] = 0,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        # LIV-071: con il blocco acceso gli XP a mano li cambia solo il proprietario del server.
        blocchi = (await leveling_settings_repo.get_config(interaction.guild.id, fresco=True)).impostazioni
        if rifiutato_dal_blocco(blocchi.blocca_xp, interaction.user.id, interaction.guild.owner_id):
            await interaction.response.send_message(
                await testo_per(interaction, "azz_solo_proprietario"), ephemeral=True
            )
            return
        if membro.bot:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_bot_non_hanno_xp"), ephemeral=True
            )
            return
        if azione.value != "azzera" and valore == 0 and azione.value in ("aggiungi", "togli"):
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_indica_quanti_xp_almeno"), ephemeral=True
            )
            return
        if azione.value == "livello" and valore > LIVELLO_MASSIMO:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_il_livello_massimo_impostabile", v1=LIVELLO_MASSIMO), ephemeral=True
            )
            return
        # Dopo la scrittura si toccano i ruoli su Discord: si risponde con defer.
        await interaction.response.defer(ephemeral=True)
        guild = interaction.guild
        config = await self._config(guild.id)
        tetto = config.impostazioni.max_level
        esito = await leveling_repo.modifica_xp(
            guild.id, membro.id, azione.value, valore, tetto
        )
        ruoli_a_posto = await self._grant_level_rewards(
            membro, guild, esito.livello_dopo, config.impostazioni.reward_mode,
            togli_superiori=True, esecutore=interaction.user,
        )
        logger.info(
            "XP modificati dallo staff: server %s, staff %s, membro %s, %s %s (%s -> %s).",
            guild.id, interaction.user.id, membro.id, azione.value, valore,
            esito.xp_prima, esito.xp_dopo,
        )
        await interaction.followup.send(
            await testo_per(interaction, "leveling_livello_xp", mention=membro.mention, livello_prima=esito.livello_prima, livello_dopo=esito.livello_dopo, xp_prima=esito.xp_prima, xp_dopo=esito.xp_dopo,
                avviso_ruoli="" if ruoli_a_posto is not False else await testo_per(interaction, "leveling_livello_xp_ruoli")),
            ephemeral=True,
            allowed_mentions=discord.AllowedMentions.none(),
        )
