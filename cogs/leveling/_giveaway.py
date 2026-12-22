"""
cogs/leveling/_giveaway.py
==========================
Giveaway: avvio, modelli, giveaway programmati e il bottone per partecipare (resta valido dopo un riavvio).
Funzioni coperte: SPEC §15
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands

from core.command_groups import comando_di_gruppo
from core.i18n import lingua_interazione, lingua_risposta, t, testo_per
from core.repositories.leveling_repo import leveling_repo
from core.ui_base import BaseView
from cogs.leveling._pagine import elenco_entro_2000, taglia
from core.channel_access import PERMESSI_DI_SCRITTURA, motivo_se_il_bot_non_puo
from core.giveaway_immagine import conserva_allegato, file_annuncio
from core.giveaway_logic import (
    MAX_INGRESSI_EXTRA,
    MAX_MESSAGGI_RICHIESTI,
    MAX_PREMIO_GIVEAWAY,
    biglietti_di,
    embed_annuncio,
    motivo_immagine_non_valida,
    motivo_ruolo_non_assegnabile,
    motivo_ruolo_per_attore,
    riempi,
    ruoli_esclusi_di,
    requisiti_mancanti,
)
from core.repositories.giveaway_repo import ModelloPieno, giveaway_repo
from cogs.leveling._comune import _comando_rifiutato
from cogs.leveling._negozio import _rispondi

_SCELTE_AZIONE_PROGRAMMATI = [
    app_commands.Choice(name="Elenca", value="elenco"),
    app_commands.Choice(name="Annulla", value="annulla"),
]

_SCELTE_AZIONE_MODELLO = [
    app_commands.Choice(name="Salva (o aggiorna)", value="salva"),
    app_commands.Choice(name="Elenca", value="elenco"),
    app_commands.Choice(name="Elimina", value="elimina"),
    app_commands.Choice(name="Avvia un giveaway dal modello", value="avvia"),
]


class ComandiGiveaway:
    """Giveaway: avvio, modelli, programmati, bottone d'ingresso."""

    # ================================================================
    # Giveaway (SPEC.md §15.5, con requisiti di ruolo/livello)
    # ================================================================
    class GiveawayEnterView(BaseView):
        """
        PERSISTENTE (timeout=None, custom_id fisso che incorpora
        l'ID del giveaway) — un giveaway dura ore o giorni, deve
        continuare a funzionare anche dopo un riavvio del bot.
        main.py la ri-registra per ogni giveaway ancora attivo ad
        ogni avvio (bot.add_view), altrimenti i pulsanti dei
        messaggi già inviati smetterebbero di rispondere.
        """

        def __init__(self, giveaway_id: int, opzioni=None, lingua: str = "it") -> None:
            super().__init__(timeout=None)
            self._entra.label = t("leveling_giveaway_btn_partecipa", lingua)
            self._partecipanti.label = t("leveling_giveaway_btn_partecipanti", lingua)
            self._entra.custom_id = f"giveaway_enter:{giveaway_id}"
            self._partecipanti.custom_id = f"giveaway_part:{giveaway_id}"
            self.giveaway_id = giveaway_id
            if opzioni is not None:  # aspetto scelto dal server (UTL-130)
                if opzioni.bottone_testo:
                    self._entra.label = opzioni.bottone_testo[:80]
                if opzioni.bottone_emoji:
                    self._entra.emoji = opzioni.bottone_emoji

        @discord.ui.button(emoji="🎉", style=discord.ButtonStyle.primary)
        async def _entra(
            self, interaction: discord.Interaction, button: discord.ui.Button
        ) -> None:
            giveaway = await giveaway_repo.get_giveaway(self.giveaway_id)
            if (
                giveaway is None
                or giveaway.ended
                or not giveaway.started
                or giveaway.ends_at <= datetime.now(timezone.utc)
            ):
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_questo_giveaway_non_piu_attivo"), ephemeral=True
                )
                return

            totali = await leveling_repo.get_totals(giveaway.guild_id, interaction.user.id)
            ruoli_utente = {r.id for r in interaction.user.roles}
            opzioni = await giveaway_repo.get_opzioni(giveaway.guild_id)
            if ruoli_utente & ruoli_esclusi_di(giveaway, opzioni):  # l'esclusione vince anche sul ruolo che salta i requisiti
                await interaction.response.send_message(
                    await testo_per(interaction, "giveaway_ruolo_escluso"), ephemeral=True
                )
                return
            messaggi = (
                await giveaway_repo.message_count(self.giveaway_id, interaction.user.id)
                if giveaway.min_messages > 0
                else 0
            )
            salto = {giveaway.bypass_role_id} if giveaway.bypass_role_id is not None else set()
            mancanti = requisiti_mancanti(
                totali.level, ruoli_utente, giveaway.min_level, giveaway.required_role_id,
                messaggi, giveaway.min_messages, salto, await lingua_interazione(interaction),
            )
            if mancanti:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_non_soddisfi_i_requisiti_per", requisiti=', '.join(mancanti)),
                    ephemeral=True,
                )
                return

            biglietti = biglietti_di(ruoli_utente, giveaway.bonus_role_id, giveaway.bonus_entries)
            nuova = await giveaway_repo.add_entry(self.giveaway_id, interaction.user.id, biglietti)
            if nuova:
                extra = await testo_per(interaction, "leveling_giveaway_ingressi", n=biglietti) if biglietti > 1 else ""
                if opzioni.msg_conferma:  # testo scelto dal server (UTL-132)
                    conferma = riempi(
                        opzioni.msg_conferma, utente=interaction.user.display_name,
                        premio=giveaway.prize, ingressi=biglietti,
                    )[:2000]
                else:
                    conferma = await testo_per(interaction, "leveling_giveaway_partecipazione", extra=extra)
                await interaction.response.send_message(conferma, ephemeral=True)
            else:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_avevi_gia_partecipato_questo_giveaway"), ephemeral=True
                )

        @discord.ui.button(emoji="👥", style=discord.ButtonStyle.secondary)
        async def _partecipanti(
            self, interaction: discord.Interaction, button: discord.ui.Button
        ) -> None:
            from cogs.utility.giveaway_extra import mostra_partecipanti

            await mostra_partecipanti(interaction, self.giveaway_id)

    async def _avvia_giveaway(
        self,
        interaction: discord.Interaction,
        *,
        prize: str,
        durata_minuti: int,
        winners: int,
        min_level: int,
        required_role_id: int | None,
        min_messaggi: int,
        bypass_role_id: int | None,
        bonus_role_id: int | None,
        ingressi_extra: int,
        inizia_tra: int | None,
        ruolo_escluso_id: int | None = None,
        ruolo_premio: discord.Role | None = None,
        immagine: discord.Attachment | None = None,
        immagine_id: int | None = None,
    ) -> None:
        """Crea il giveaway (subito o programmato) e risponde. Condiviso dal comando giveaway e dai modelli."""
        guild = interaction.guild
        if ruolo_premio is not None:
            chiave = motivo_ruolo_non_assegnabile(
                posizione_ruolo=ruolo_premio.position, gestito=ruolo_premio.managed,
                di_base=ruolo_premio.is_default(), posizione_bot=guild.me.top_role.position,
                bot_puo_gestire_ruoli=guild.me.guild_permissions.manage_roles,
            )
            if chiave is not None:
                await interaction.response.send_message(await testo_per(interaction, chiave), ephemeral=True)
                return
            motivo_attore = motivo_ruolo_per_attore(guild, ruolo_premio, interaction.user, await lingua_interazione(interaction))
            if motivo_attore is not None:
                await interaction.response.send_message(motivo_attore, ephemeral=True)
                return
        if ingressi_extra > 0 and bonus_role_id is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_gli_ingressi_extra_servono_un"), ephemeral=True
            )
            return
        programmato = inizia_tra is not None
        if programmato:
            motivo = motivo_se_il_bot_non_puo(
                interaction.channel, guild.me, PERMESSI_DI_SCRITTURA, await lingua_interazione(interaction)
            )
            if motivo is not None:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_non_posso_far_partire_qui", motivo=motivo), ephemeral=True
                )
                return
        if immagine is not None:  # lavoro lento: prima si risponde «un momento», poi si annuncia nel canale
            await interaction.response.defer(ephemeral=True)
            immagine_id, errore = await conserva_allegato(immagine, guild.id)
            if errore:
                await interaction.followup.send(await testo_per(interaction, errore), ephemeral=True)
                return
            if not programmato:
                motivo = motivo_se_il_bot_non_puo(interaction.channel, guild.me, PERMESSI_DI_SCRITTURA, await lingua_interazione(interaction))
                if motivo is not None:
                    await interaction.followup.send(await testo_per(interaction, "leveling_non_posso_far_partire_qui", motivo=motivo), ephemeral=True)
                    return
        adesso = datetime.now(timezone.utc)
        inizio = adesso + timedelta(minutes=inizia_tra) if programmato else adesso
        scadenza = inizio + timedelta(minutes=durata_minuti)

        giveaway_id = await giveaway_repo.create_giveaway(
            guild.id, interaction.channel.id, prize, winners, min_level,
            required_role_id, scadenza, interaction.user.id,
            min_messages=min_messaggi, bypass_role_id=bypass_role_id,
            bonus_role_id=bonus_role_id, bonus_entries=ingressi_extra,
            starts_at=inizio if programmato else None,
            duration_seconds=durata_minuti * 60 if programmato else None,
            ruolo_escluso=ruolo_escluso_id, ruolo_premio=ruolo_premio.id if ruolo_premio else None,
            immagine_id=immagine_id,
        )
        if programmato:
            await _rispondi(
                interaction,
                await testo_per(interaction, "leveling_giveaway_programmato_parte_in_questo", v1=int(inizio.timestamp()), durata_minuti=durata_minuti),
            )
            return

        opzioni = await giveaway_repo.get_opzioni(guild.id)
        lingua = await lingua_risposta(guild.id, pubblica=True)
        embed = embed_annuncio(await giveaway_repo.get_giveaway(giveaway_id), opzioni, lingua)
        view = self.GiveawayEnterView(giveaway_id, opzioni, lingua)
        if immagine_id is not None:  # la risposta è già data (effimera): l'annuncio va nel canale, con l'immagine allegata
            try:
                messaggio = await interaction.channel.send(
                    embed=embed, view=view, file=await file_annuncio(immagine_id)
                )
            except discord.HTTPException:
                await giveaway_repo.mark_ended(giveaway_id)  # senza annuncio nessuno può partecipare
                await interaction.followup.send(await testo_per(interaction, "giveaway_annuncio_non_inviato"), ephemeral=True)
                return
            await giveaway_repo.set_message_id(giveaway_id, messaggio.id)
            await interaction.followup.send(await testo_per(interaction, "giveaway_annuncio_inviato"), ephemeral=True)
            return
        await interaction.response.send_message(embed=embed, view=view)
        messaggio = await interaction.original_response()
        await giveaway_repo.set_message_id(giveaway_id, messaggio.id)

    @comando_di_gruppo(
        "admin-giveaway",
        nome="avvia",
        descrizione="Avvia un giveaway.",
    )
    @app_commands.describe(
        prize="Cosa si vince",
        duration_minutes="Durata in minuti",
        winners="Numero di vincitori (default 1)",
        min_level="Livello minimo richiesto (facoltativo)",
        required_role="Ruolo richiesto per partecipare (facoltativo)",
        min_messaggi="Messaggi da scrivere dopo la partenza (facoltativo)",
        ruolo_bypass="Chi ha questo ruolo salta i requisiti",
        ruolo_extra="Ruolo con più ingressi",
        ingressi_extra="Ingressi in più per il ruolo extra",
        inizia_tra="Parte tra tanti minuti (facoltativo)",
        ruolo_escluso="Chi ha questo ruolo non può partecipare",
        ruolo_premio="Ruolo dato ai vincitori",
        immagine="Immagine dell'annuncio (facoltativa)",
    )
    async def giveaway(
        self,
        interaction: discord.Interaction,
        prize: app_commands.Range[str, 1, MAX_PREMIO_GIVEAWAY],
        duration_minutes: app_commands.Range[int, 1, 43200],
        winners: app_commands.Range[int, 1, 50] = 1,
        min_level: app_commands.Range[int, 0, 1000] = 0,
        required_role: discord.Role | None = None,
        min_messaggi: app_commands.Range[int, 0, MAX_MESSAGGI_RICHIESTI] = 0,
        ruolo_bypass: discord.Role | None = None,
        ruolo_extra: discord.Role | None = None,
        ingressi_extra: app_commands.Range[int, 0, MAX_INGRESSI_EXTRA] = 0,
        inizia_tra: app_commands.Range[int, 1, 43200] | None = None,
        ruolo_escluso: discord.Role | None = None,
        ruolo_premio: discord.Role | None = None,
        immagine: discord.Attachment | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        if interaction.guild is None or interaction.channel is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return
        if immagine is not None:
            errore = motivo_immagine_non_valida(immagine.content_type, immagine.width, immagine.height, immagine.size)
            if errore:
                await interaction.response.send_message(await testo_per(interaction, errore), ephemeral=True)
                return
        await self._avvia_giveaway(
            interaction, prize=prize, durata_minuti=duration_minutes, winners=winners,
            min_level=min_level, required_role_id=required_role.id if required_role else None,
            min_messaggi=min_messaggi, bypass_role_id=ruolo_bypass.id if ruolo_bypass else None,
            bonus_role_id=ruolo_extra.id if ruolo_extra else None,
            ingressi_extra=ingressi_extra, inizia_tra=inizia_tra,
            ruolo_escluso_id=ruolo_escluso.id if ruolo_escluso else None, ruolo_premio=ruolo_premio,
            immagine=immagine,
        )

    @comando_di_gruppo(
        "admin-giveaway",
        nome="modello",
        descrizione="Modelli di giveaway: salva, elenca, elimina, avvia.",
    )
    @app_commands.describe(
        azione="Cosa fare",
        nome="Nome del modello",
        premio="Cosa si vince",
        vincitori="Numero di vincitori",
        durata_minuti="Durata in minuti",
        min_livello="Livello minimo",
        ruolo_richiesto="Ruolo richiesto",
        min_messaggi="Messaggi richiesti dopo la partenza",
        ruolo_bypass="Ruolo che salta i requisiti",
        ruolo_extra="Ruolo con più ingressi",
        ingressi_extra="Ingressi in più per il ruolo extra",
        inizia_tra="Parte tra tanti minuti (solo avvia)",
        ruolo_escluso="Chi ha questo ruolo non può partecipare",
        ruolo_premio="Ruolo dato ai vincitori",
        immagine="Immagine dell'annuncio (facoltativa)",
    )
    @app_commands.choices(azione=_SCELTE_AZIONE_MODELLO)
    async def giveaway_modello(
        self,
        interaction: discord.Interaction,
        azione: app_commands.Choice[str],
        nome: app_commands.Range[str, 1, 32] | None = None,
        premio: app_commands.Range[str, 1, MAX_PREMIO_GIVEAWAY] | None = None,
        vincitori: app_commands.Range[int, 1, 50] | None = None,
        durata_minuti: app_commands.Range[int, 1, 43200] | None = None,
        min_livello: app_commands.Range[int, 0, 1000] | None = None,
        ruolo_richiesto: discord.Role | None = None,
        min_messaggi: app_commands.Range[int, 0, MAX_MESSAGGI_RICHIESTI] | None = None,
        ruolo_bypass: discord.Role | None = None,
        ruolo_extra: discord.Role | None = None,
        ingressi_extra: app_commands.Range[int, 0, MAX_INGRESSI_EXTRA] | None = None,
        inizia_tra: app_commands.Range[int, 1, 43200] | None = None,
        ruolo_escluso: discord.Role | None = None,
        ruolo_premio: discord.Role | None = None,
        immagine: discord.Attachment | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        if interaction.guild is None or interaction.channel is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return
        guild_id = interaction.guild.id
        cosa = azione.value

        if cosa == "elenco":
            modelli = await giveaway_repo.list_templates(guild_id)
            if not modelli:
                await interaction.response.send_message(await testo_per(interaction, "leveling_nessun_modello_salvato"), ephemeral=True)
                return
            lingua = await lingua_interazione(interaction)
            righe = [
                taglia(t("leveling_giveaway_modello_riga", lingua, nome=m.name, premio=m.prize, vincitori=m.winners_count, minuti=m.duration_minutes), 76)
                for m in modelli
            ]
            await interaction.response.send_message(elenco_entro_2000(righe, lingua), ephemeral=True)
            return

        if nome is None:
            await interaction.response.send_message(await testo_per(interaction, "leveling_indica_il_nome_del_modello"), ephemeral=True)
            return

        if cosa == "elimina":
            tolto = await giveaway_repo.delete_template(guild_id, nome)
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_modello_eliminato") if tolto else await testo_per(interaction, "leveling_questo_modello_non_esiste"), ephemeral=True
            )
            return

        if cosa == "salva":
            if premio is None or durata_minuti is None:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_per_salvare_servono_almeno_il"), ephemeral=True
                )
                return
            if ingressi_extra and ruolo_extra is None:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_gli_ingressi_extra_servono_un"), ephemeral=True
                )
                return
            if immagine is not None:
                errore = motivo_immagine_non_valida(immagine.content_type, immagine.width, immagine.height, immagine.size)
                if errore:
                    await interaction.response.send_message(await testo_per(interaction, errore), ephemeral=True)
                    return
            if ruolo_premio is not None:
                chiave = motivo_ruolo_non_assegnabile(
                    posizione_ruolo=ruolo_premio.position, gestito=ruolo_premio.managed,
                    di_base=ruolo_premio.is_default(), posizione_bot=interaction.guild.me.top_role.position,
                    bot_puo_gestire_ruoli=interaction.guild.me.guild_permissions.manage_roles,
                )
                if chiave is not None:
                    await interaction.response.send_message(await testo_per(interaction, chiave), ephemeral=True)
                    return
                motivo_attore = motivo_ruolo_per_attore(
                    interaction.guild, ruolo_premio, interaction.user, await lingua_interazione(interaction)
                )
                if motivo_attore is not None:
                    await interaction.response.send_message(motivo_attore, ephemeral=True)
                    return
            immagine_id = None
            if immagine is not None:
                await interaction.response.defer(ephemeral=True)
                immagine_id, errore = await conserva_allegato(immagine, guild_id)
                if errore:
                    await _rispondi(interaction, await testo_per(interaction, errore))
                    return
            try:
                await giveaway_repo.save_template(
                    guild_id, nome, prize=premio, winners_count=vincitori or 1,
                    duration_minutes=durata_minuti, min_level=min_livello or 0,
                    required_role_id=ruolo_richiesto.id if ruolo_richiesto else None,
                    min_messages=min_messaggi or 0,
                    bypass_role_id=ruolo_bypass.id if ruolo_bypass else None,
                    bonus_role_id=ruolo_extra.id if ruolo_extra else None,
                    bonus_entries=ingressi_extra or 0,
                    ruolo_escluso=ruolo_escluso.id if ruolo_escluso else None,
                    ruolo_premio=ruolo_premio.id if ruolo_premio else None,
                    immagine_id=immagine_id,
                )
            except ModelloPieno:
                await _rispondi(interaction, await testo_per(interaction, "leveling_ci_sono_gia_modelli_eliminane"))
                return
            await _rispondi(interaction, await testo_per(interaction, "leveling_modello_salvato", nome=nome))
            return

        modello = await giveaway_repo.get_template(guild_id, nome)  # cosa == "avvia"
        if modello is None:
            await interaction.response.send_message(await testo_per(interaction, "leveling_questo_modello_non_esiste"), ephemeral=True)
            return
        await self._avvia_giveaway(
            interaction, prize=modello.prize, durata_minuti=modello.duration_minutes,
            winners=modello.winners_count, min_level=modello.min_level,
            required_role_id=modello.required_role_id, min_messaggi=modello.min_messages,
            bypass_role_id=modello.bypass_role_id, bonus_role_id=modello.bonus_role_id,
            ingressi_extra=modello.bonus_entries, inizia_tra=inizia_tra,
            ruolo_escluso_id=modello.ruolo_escluso,
            ruolo_premio=interaction.guild.get_role(modello.ruolo_premio) if modello.ruolo_premio else None,
            immagine_id=modello.immagine_id,
        )

    @comando_di_gruppo(
        "admin-giveaway",
        nome="programmati",
        descrizione="Giveaway programmati: elenca (anche quelli in errore) o annulla.",
    )
    @app_commands.describe(azione="Cosa fare", numero="Numero del giveaway (solo annulla)")
    @app_commands.choices(azione=_SCELTE_AZIONE_PROGRAMMATI)
    async def giveaway_programmati(
        self,
        interaction: discord.Interaction,
        azione: app_commands.Choice[str],
        numero: app_commands.Range[int, 1, 2_147_483_647] | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        if interaction.guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return
        guild_id = interaction.guild.id
        if azione.value == "annulla":
            if numero is None:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_indica_il_numero_del_giveaway"),
                    ephemeral=True,
                )
                return
            tolto = await giveaway_repo.cancel_scheduled(guild_id, numero)
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_giveaway_annullato", numero=numero) if tolto
                else await testo_per(interaction, "leveling_nessun_giveaway_programmato_con_questo"),
                ephemeral=True,
            )
            return
        programmati = await giveaway_repo.list_scheduled(guild_id)
        if not programmati:
            await interaction.response.send_message(await testo_per(interaction, "leveling_nessun_giveaway_programmato"), ephemeral=True)
            return
        lingua = await lingua_interazione(interaction)
        righe = []
        for g in programmati:
            quando = f"<t:{int(g.starts_at.timestamp())}:R>" if g.starts_at else "?"
            stato = t("leveling_giveaway_non_partito", lingua, errore=g.errore) if g.errore else ""
            righe.append(taglia(f"• **{g.id}** — {g.prize} in <#{g.channel_id}> {quando}{stato}", 160))
        await interaction.response.send_message(
            elenco_entro_2000(righe, lingua),
            ephemeral=True,
            allowed_mentions=discord.AllowedMentions.none(),
        )
