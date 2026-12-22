"""
cogs/tickets/_gestione.py
=========================
Menu «Gestisci» dentro il ticket: spostare, etichette, solo admin, entrare in un ticket-thread.
Funzioni coperte: SPEC §13; TKT-046
"""

# NF-13 (#84): pannelli multipli con modulo di domande, chiusura automatica
# per inattività (scheduler, azione `ticket_autoclose`) e voto a stelle in DM.
# Le regole pure stanno in core/ticket/ticket_form_logic.py, i dati in
# core/repositories/ticket_form_repo.py. I bottoni dei pannelli e del voto sono
# DynamicItem: rispondono anche dopo un riavvio (bot.add_dynamic_items in setup).

from __future__ import annotations

import discord

from core.i18n import t, testo_per
from core.repositories.ticket_form_repo import ticket_form_repo
from core import ticket_form_logic as form
from core.repositories.ticket_repo import ticket_repo
from core.ticket_logic import (
    looks_like_emoji,
    ruoli_con_accesso,
)
from core import ticket_gestione_logic as gestione
from core.repositories.ticket_gestione_repo import ticket_gestione_repo
from core.ui_base import BaseModal, BaseView, _rispondi_con_errore, _utente_o_server_in_blacklist
from core.motivi_salvati import motivo_registro
from cogs.tickets._comune import (
    _is_ticket_admin,
    _is_ticket_staff,
    _membro_admin,
    _membro_staff,
    _ruoli_admin,
    _ruoli_staff,
    logger,
)


async def _etichette_gestisci(interaction) -> dict[str, str]:
    return {
        "segnaposto": await testo_per(interaction, "tickets_gestisci_segnaposto", pubblica=True),
        "solo_admin": await testo_per(interaction, "tickets_gestisci_solo_admin", pubblica=True),
        "tutti": await testo_per(interaction, "tickets_gestisci_tutto_lo_staff", pubblica=True),
        "etichette": await testo_per(interaction, "tickets_gestisci_etichette", pubblica=True),
        "sposta": await testo_per(interaction, "tickets_gestisci_sposta", pubblica=True),
    }


async def sposta_ticket(channel, guild: discord.Guild, ticket, nuovo) -> str | None:
    """
    TKT-067: porta il ticket in un altro pannello. Cambia categoria, permessi dello staff e pannello nel database.
    Restituisce None se è andato bene, altrimenti il codice dell'errore («categoria_mancante», «categoria_piena»,
    «permessi» se Discord non lascia spostare il canale); in quel caso non cambia niente. Dopo lo spostamento il
    pannello si salva subito: un ruolo che non si riesce a cambiare finisce nel log e non ferma gli altri.
    """
    categoria = guild.get_channel(nuovo.category_id)
    if not isinstance(categoria, discord.CategoryChannel):
        return "categoria_mancante"
    cambia_categoria = getattr(channel, "category_id", None) != categoria.id
    if cambia_categoria and len(categoria.channels) >= 50:
        return "categoria_piena"
    vecchi = set(await _ruoli_staff(guild.id, ticket.panel_id))
    ruoli_admin = await _ruoli_admin(guild.id)
    nuovi = ruoli_con_accesso(await _ruoli_staff(guild.id, nuovo.id), ruoli_admin, ticket.solo_admin)
    if cambia_categoria:
        try:
            await channel.edit(category=categoria, reason=await motivo_registro(guild, "reg_tickets_ticket_spostato_in_un_altro"))
        except discord.HTTPException:
            logger.warning("Ticket %s non spostato nella categoria %s.", channel.id, categoria.id)
            return "permessi"
    await ticket_repo.set_panel(channel.id, nuovo.id)
    vista = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
    for role_id, overwrite in [(r, None) for r in vecchi - set(nuovi)] + [(r, vista) for r in nuovi]:
        ruolo = guild.get_role(role_id)
        if ruolo is None or role_id == guild.id:
            continue
        try:
            await channel.set_permissions(ruolo, overwrite=overwrite, reason=await motivo_registro(guild, "reg_tickets_ticket_spostato_in_un_altro"))
        except discord.HTTPException:
            logger.warning("Permessi del ruolo %s non cambiati nel ticket spostato %s.", role_id, channel.id)
    return None


async def _esegui_sposta(interaction: discord.Interaction, ticket, nuovo) -> None:
    errore = await sposta_ticket(interaction.channel, interaction.guild, ticket, nuovo)
    if errore:
        await interaction.followup.send(
            await testo_per(interaction, f"tickets_sposta_{errore}"),
            ephemeral=True,
        )
        return
    await interaction.followup.send(await testo_per(interaction, "tickets_sposta_fatto", name=nuovo.name), ephemeral=True)
    try:
        await interaction.channel.send(
            await testo_per(interaction, "tickets_sposta_avviso", pubblica=True, chi=interaction.user.mention, name=nuovo.name),
            allowed_mentions=discord.AllowedMentions.none(),
        )
    except discord.HTTPException:
        logger.warning("Avviso di spostamento non inviato nel ticket %s.", interaction.channel.id)


class ModuloSposta(BaseModal):
    """TKT-067: con più di 24 pannelli il nome si scrive."""

    def __init__(self, ticket, titolo: str, campo: str) -> None:
        super().__init__(title=titolo[:45], timeout=300)
        self._ticket = ticket
        self.nome = discord.ui.TextInput(label=campo[:45], max_length=form.MAX_NOME_PANNELLO, custom_id="nome")
        self.add_item(self.nome)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        panel = await ticket_form_repo.pannello_per_nome(interaction.guild.id, self.nome.value.strip())
        if panel is None:
            await interaction.response.send_message(
                await testo_per(interaction, "opzioni_nessun_pannello_chiamato", v1=self.nome.value.strip()[:100]), ephemeral=True,
                allowed_mentions=discord.AllowedMentions.none(),
            )
            return
        await interaction.response.defer(ephemeral=True)
        await _esegui_sposta(interaction, self._ticket, panel)


class VistaSposta(BaseView):
    """TKT-067: menu dei pannelli (fino a 24 + «Altri…»)."""

    def __init__(self, ticket, pannelli, altri: str = "Altri…") -> None:
        super().__init__(timeout=180)
        self._ticket = ticket
        select = discord.ui.Select(
            placeholder="…",
            options=[
                discord.SelectOption(label=etichetta, value=valore)
                for valore, etichetta in gestione.voci_sposta(pannelli, ticket.panel_id, altri)
            ],
        )
        select.callback = self._on_select
        self.add_item(select)

    async def _on_select(self, interaction: discord.Interaction) -> None:
        scelto = self.children[0].values[0]
        if scelto == gestione.VALORE_ALTRI:
            await interaction.response.send_modal(ModuloSposta(
                self._ticket, await testo_per(interaction, "tickets_sposta_altri_titolo"),
                await testo_per(interaction, "tickets_sposta_altri_campo"),
            ))
            return
        panel = await ticket_form_repo.pannello_per_id(int(scelto))
        if panel is None or panel.guild_id != interaction.guild.id:
            await interaction.response.send_message(await testo_per(interaction, "tickets_questo_pannello_non_esiste_piu"), ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        await _esegui_sposta(interaction, self._ticket, panel)


class VistaEtichette(BaseView):
    """TKT-068: scelta multipla delle etichette del ticket. Colora il benvenuto, mai il nome del canale (LIM-3)."""

    def __init__(self, ticket, messaggio, etichette, nome_campo: str, assegnate=()) -> None:
        super().__init__(timeout=180)
        self._ticket, self._messaggio, self._nome_campo = ticket, messaggio, nome_campo
        select = discord.ui.Select(
            placeholder="…", min_values=0, max_values=max(1, len(etichette)),
            options=[
                discord.SelectOption(
                    label=e.nome[:100], value=str(e.id), default=e.id in assegnate,
                    emoji=e.emoji if e.emoji and looks_like_emoji(e.emoji) else None,
                )
                for e in etichette[:gestione.MAX_ETICHETTE]
            ],
        )
        select.callback = self._on_select
        self.add_item(select)

    async def _on_select(self, interaction: discord.Interaction) -> None:
        ids = [int(v) for v in self.children[0].values]
        assegnate = await ticket_gestione_repo.assegna_etichette(self._ticket.id, interaction.guild.id, ids)
        embed = discord.Embed.from_dict(self._messaggio.embeds[0].to_dict())
        gestione.applica_etichette(embed, [(e.nome, e.colore) for e in assegnate], self._nome_campo)
        await self._messaggio.edit(embeds=[embed])
        await interaction.response.edit_message(content=await testo_per(interaction, "tickets_etichette_salvate"), view=None)


async def imposta_solo_admin(channel, guild: discord.Guild, ticket, attivo: bool) -> None:
    """
    TKT-046: toglie (o rimette) nel canale i ruoli degli addetti e, all'attivazione, i permessi personali
    degli addetti. Chi ha «Gestisci server», i ruoli admin e l'autore restano. Una modifica per ruolo o persona.
    """
    ruoli_staff = await _ruoli_staff(guild.id, ticket.panel_id)
    ruoli_admin = await _ruoli_admin(guild.id)
    for role_id in ruoli_staff:
        if role_id in ruoli_admin or role_id == guild.id:
            continue
        ruolo = guild.get_role(role_id)
        if ruolo is None:
            continue
        if attivo:
            await channel.set_permissions(ruolo, overwrite=None, reason=await motivo_registro(guild, "reg_tickets_ticket_solo_admin"))
        else:
            await channel.set_permissions(
                ruolo, overwrite=discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
                reason=await motivo_registro(guild, "reg_tickets_ticket_di_nuovo_tutto_lo"),
            )
    if attivo:
        # Reperibili e chi aveva preso il ticket hanno un permesso personale: agli addetti va tolto
        # (l'autore resta sempre, anche se è un addetto).
        for bersaglio in list(dict(channel.overwrites)):
            if (
                not isinstance(bersaglio, discord.Member) or bersaglio.id == ticket.user_id
                or not await _membro_staff(bersaglio, guild.id, ticket.panel_id)
                or await _membro_admin(bersaglio, guild.id, ticket.panel_id)
            ):
                continue
            await channel.set_permissions(bersaglio, overwrite=None, reason=await motivo_registro(guild, "reg_tickets_ticket_solo_admin"))
    await ticket_repo.set_solo_admin(channel.id, attivo)


class MenuGestisci(
    discord.ui.DynamicItem[discord.ui.Select], template=r"tkt:gst:(?P<id>[0-9]+)"
):
    """Menu «Gestisci» dello staff sul messaggio di benvenuto. Per ora: solo admin. Le azioni nuove vanno qui, non in /ticket."""

    def __init__(self, ticket_id: int, etichette: dict[str, str] | None = None) -> None:
        e = etichette or {
            "segnaposto": t("tickets_gestisci_segnaposto"), "solo_admin": t("tickets_gestisci_solo_admin"),
            "tutti": t("tickets_gestisci_tutto_lo_staff"), "etichette": t("tickets_gestisci_etichette"),
            "sposta": t("tickets_gestisci_sposta"),
        }
        super().__init__(
            discord.ui.Select(
                custom_id=f"tkt:gst:{ticket_id}",
                placeholder=e["segnaposto"][:150],
                options=[
                    discord.SelectOption(label=e["solo_admin"][:100], value="solo_admin"),
                    discord.SelectOption(label=e["tutti"][:100], value="tutti"),
                    discord.SelectOption(label=e["etichette"][:100], value="etichette"),
                    discord.SelectOption(label=e["sposta"][:100], value="sposta"),
                ],
            )
        )
        self.ticket_id = ticket_id

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["id"]))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        return not await _utente_o_server_in_blacklist(interaction)

    async def on_error(self, interaction: discord.Interaction, error: Exception) -> None:
        logger.exception("Errore nel menu Gestisci dei ticket: %s", error)
        await _rispondi_con_errore(interaction)

    async def _etichette(self, interaction: discord.Interaction, ticket) -> None:
        """TKT-068: le etichette le assegna ogni membro dello staff dei ticket."""
        if not await _is_ticket_staff(interaction, ticket):
            await interaction.response.send_message(await testo_per(interaction, "tickets_solo_lo_staff_permesso_manage_2"), ephemeral=True)
            return
        etichette = await ticket_gestione_repo.elenca_etichette(interaction.guild.id)
        if not etichette or interaction.message is None or not interaction.message.embeds:
            await interaction.response.send_message(await testo_per(interaction, "tickets_etichette_nessuna_definita"), ephemeral=True)
            return
        gia = [e.id for e in await ticket_gestione_repo.etichette_del_ticket(ticket.id)]
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_etichette_scegli"),
            view=VistaEtichette(ticket, interaction.message, etichette, await testo_per(interaction, "tickets_etichette_campo", pubblica=True), gia),
            ephemeral=True,
        )

    async def callback(self, interaction: discord.Interaction) -> None:
        ticket = await ticket_repo.get_ticket_by_channel(interaction.channel.id) if interaction.channel else None
        if ticket is None or ticket.id != self.ticket_id or ticket.status != "open":
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_questo_comando_funziona_solo_dentro"), ephemeral=True
            )
            return
        scelta = self.item.values[0]
        if scelta == "etichette":
            await self._etichette(interaction, ticket)
            return
        if isinstance(interaction.channel, discord.Thread):
            await interaction.response.send_message(await testo_per(interaction, "tickets_thread_non_disponibile"), ephemeral=True)
            return
        if not await _is_ticket_admin(interaction, ticket):
            await interaction.response.send_message(await testo_per(interaction, "tickets_solo_admin_dei_ticket"), ephemeral=True)
            return
        if scelta == "sposta":
            pannelli = await ticket_form_repo.elenca_pannelli(interaction.guild.id)
            if not gestione.voci_sposta(pannelli, ticket.panel_id):
                await interaction.response.send_message(await testo_per(interaction, "tickets_sposta_nessun_altro_pannello"), ephemeral=True)
                return
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_sposta_scegli"), view=VistaSposta(ticket, pannelli, await testo_per(interaction, "tickets_sposta_altri")),
                ephemeral=True,
            )
            return
        attivo = scelta == "solo_admin"
        if attivo and not await _ruoli_admin(interaction.guild.id):
            await interaction.response.send_message(await testo_per(interaction, "tickets_solo_admin_nessun_ruolo"), ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        await imposta_solo_admin(interaction.channel, interaction.guild, ticket, attivo)
        await interaction.followup.send(
            await testo_per(interaction, "tickets_solo_admin_attivato" if attivo else "tickets_solo_admin_disattivato"),
            ephemeral=True,
        )


class BottoneEntra(
    discord.ui.DynamicItem[discord.ui.Button], template=r"tkt:ent:(?P<id>[0-9]+)"
):
    """TKT-032: lo staff che non vede i thread privati entra in un ticket a thread da questo bottone."""

    def __init__(self, thread_id: int, etichetta: str = "Entra") -> None:
        super().__init__(
            discord.ui.Button(label=etichetta[:45], style=discord.ButtonStyle.primary, custom_id=f"tkt:ent:{thread_id}")
        )
        self.thread_id = thread_id

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["id"]))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        return not await _utente_o_server_in_blacklist(interaction)

    async def on_error(self, interaction: discord.Interaction, error: Exception) -> None:
        logger.exception("Errore nel bottone Entra dei ticket: %s", error)
        await _rispondi_con_errore(interaction)

    async def callback(self, interaction: discord.Interaction) -> None:
        ticket = await ticket_repo.get_ticket_by_channel(self.thread_id)
        guild = interaction.guild
        if ticket is None or guild is None:
            await interaction.response.send_message(await testo_per(interaction, "tickets_thread_non_trovato"), ephemeral=True)
            return
        if not await _is_ticket_staff(interaction, ticket):
            await interaction.response.send_message(await testo_per(interaction, "tickets_solo_lo_staff_permesso_manage_2"), ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        try:
            thread = guild.get_thread(self.thread_id) or await guild.fetch_channel(self.thread_id)
            await thread.add_user(interaction.user)
        except discord.NotFound:
            await interaction.followup.send(await testo_per(interaction, "tickets_thread_non_trovato"), ephemeral=True)
            return
        except discord.HTTPException:
            await interaction.followup.send(await testo_per(interaction, "tickets_thread_entra_fallito"), ephemeral=True)
            return
        await interaction.followup.send(await testo_per(interaction, "tickets_thread_entrato", thread=thread.mention), ephemeral=True)
