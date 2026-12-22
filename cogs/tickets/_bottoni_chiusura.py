"""
cogs/tickets/_bottoni_chiusura.py
=================================
Bottoni attorno alla chiusura: voto e questionario, riapri/elimina, richiesta e conferma di chiusura, salto all'inizio.
Funzioni coperte: SPEC §13
"""

# NF-13 (#84): pannelli multipli con modulo di domande, chiusura automatica
# per inattività (scheduler, azione `ticket_autoclose`) e voto a stelle in DM.
# Le regole pure stanno in core/ticket/ticket_form_logic.py, i dati in
# core/repositories/ticket_form_repo.py. I bottoni dei pannelli e del voto sono
# DynamicItem: rispondono anche dopo un riavvio (bot.add_dynamic_items in setup).

from __future__ import annotations

import discord

from core.i18n import t, testo_guild, testo_per
from core.repositories.ticket_form_repo import ticket_form_repo
from core import ticket_form_logic as form
from core.repositories.ticket_repo import ticket_repo
from core.ui_base import BaseModal, BaseView, _rispondi_con_errore, _utente_o_server_in_blacklist
from cogs.tickets._comune import _is_ticket_admin, _is_ticket_staff, logger, registra_azione


class BottoneVoto(
    discord.ui.DynamicItem[discord.ui.Button], template=r"tkt:voto:(?P<t>[0-9]+):(?P<s>[1-5])"
):
    """Stella di valutazione nel DM di chiusura. Vale una volta sola, solo per chi ha aperto il ticket."""

    def __init__(self, ticket_id: int, stelle: int) -> None:
        super().__init__(
            discord.ui.Button(
                label=str(stelle),
                emoji="⭐",
                style=discord.ButtonStyle.secondary,
                custom_id=form.custom_id_voto(ticket_id, stelle),
            )
        )
        self.ticket_id = ticket_id
        self.stelle = stelle

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["t"]), int(match["s"]))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        # SEC-10: un bottone dinamico non ha una BaseView sopra: la blacklist si controlla qui.
        return not await _utente_o_server_in_blacklist(interaction)

    async def on_error(self, interaction: discord.Interaction, error: Exception) -> None:
        logger.exception("Errore in un bottone dei ticket: %s", error)
        await _rispondi_con_errore(interaction)

    async def callback(self, interaction: discord.Interaction) -> None:
        registrato = await ticket_repo.set_rating(self.ticket_id, interaction.user.id, self.stelle)
        # TKT-066: dopo il voto, la domanda del pannello (anche a chi ha già votato ma non ha ancora risposto).
        domanda = await ticket_form_repo.questionario_in_attesa(self.ticket_id, interaction.user.id)
        try:
            if domanda:
                await interaction.response.send_modal(ModuloQuestionario(self.ticket_id, domanda))
            elif not registrato:
                await interaction.response.send_message(
                    await testo_per(interaction, "tickets_hai_gia_votato_questo_ticket"), ephemeral=True
                )
            else:
                await interaction.response.edit_message(
                    content=await testo_per(interaction, "tickets_grazie_per_il_voto", stelle=form.testo_stelle(self.stelle)), view=None
                )
        finally:
            # Il log dopo la risposta: la finestra va data entro 3 secondi, il log può essere lento.
            if registrato:
                ticket = await ticket_repo.get_ticket_by_id(self.ticket_id)
                if ticket is not None:
                    await registra_azione(
                        interaction.client.get_guild(ticket.guild_id), "voto", ticket, dettaglio=form.testo_stelle(self.stelle)
                    )


class ModuloQuestionario(BaseModal):
    """TKT-066: la domanda del pannello dopo il voto. Una sola risposta per ticket, solo di chi lo ha aperto."""

    def __init__(self, ticket_id: int, domanda: str) -> None:
        super().__init__(title=form.titolo_modulo(domanda), timeout=600)
        self._ticket_id = ticket_id
        self.add_item(discord.ui.TextInput(
            label=domanda[: form.MAX_ETICHETTA_DOMANDA], style=discord.TextStyle.paragraph, required=True,
            max_length=form.MAX_RISPOSTA_LUNGA, custom_id="risposta",
        ))

    async def on_submit(self, interaction: discord.Interaction) -> None:
        risposta = (self.children[0].value or "").strip()
        if not risposta or not await ticket_form_repo.salva_risposta_questionario(self._ticket_id, interaction.user.id, risposta):
            await interaction.response.send_message(await testo_per(interaction, "tickets_questionario_non_salvato"), ephemeral=True)
            return
        ticket = await ticket_repo.get_ticket_by_id(self._ticket_id)
        if ticket is not None:
            await registra_azione(interaction.client.get_guild(ticket.guild_id), "voto", ticket, dettaglio=risposta)
        await interaction.response.edit_message(content=await testo_per(interaction, "tickets_questionario_grazie"), view=None)


class BottoneChiuso(
    discord.ui.DynamicItem[discord.ui.Button], template=r"tkt:cls:(?P<t>[0-9]+):(?P<a>[rets])"
):
    """TKT-051: Riapri, Elimina e Transcript di un ticket chiuso il cui canale è rimasto. Solo staff."""

    # azione -> (chiave dell'etichetta, stile)
    _ETICHETTE = {
        "r": ("tickets_btn_riapri", discord.ButtonStyle.success),
        "e": ("tickets_btn_elimina", discord.ButtonStyle.danger),
        "t": ("tickets_btn_transcript", discord.ButtonStyle.secondary),
    }

    def __init__(self, ticket_id: int, azione: str, lingua: str = "it") -> None:
        chiave, stile = self._ETICHETTE.get(azione, ("tickets_btn_riapri", discord.ButtonStyle.success))
        super().__init__(
            discord.ui.Button(label=t(chiave, lingua), style=stile, custom_id=f"tkt:cls:{ticket_id}:{azione}")
        )
        self.ticket_id = ticket_id
        self.azione = azione

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["t"]), match["a"])

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        return not await _utente_o_server_in_blacklist(interaction)

    async def on_error(self, interaction: discord.Interaction, error: Exception) -> None:
        logger.exception("Errore in un bottone del ticket chiuso: %s", error)
        await _rispondi_con_errore(interaction)

    async def callback(self, interaction: discord.Interaction) -> None:
        cog = interaction.client.get_cog("TicketsCog")
        ticket = await ticket_repo.get_ticket_by_channel(interaction.channel.id)
        if cog is None or ticket is None or ticket.id != self.ticket_id:
            await interaction.response.send_message(await testo_per(interaction, "tickets_questo_ticket_non_piu"), ephemeral=True)
            return
        if not await _is_ticket_staff(interaction, ticket):
            await interaction.response.send_message(await testo_per(interaction, "tickets_solo_lo_staff_dei_ticket"), ephemeral=True)
            return
        if self.azione == "e" and not await _is_ticket_admin(interaction, ticket):
            # Come /ticket forceclose (TKT-045): eliminare il canale è da admin dei ticket.
            await interaction.response.send_message(await testo_per(interaction, "tickets_solo_admin_dei_ticket"), ephemeral=True)
            return
        if self.azione == "e" and ticket.status != "closed":
            # Bottone rimasto dopo /ticket riapri: un ticket aperto si chiude prima.
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_il_ticket_stato_riaperto_chiudilo"), ephemeral=True
            )
            return
        await cog.azione_ticket_chiuso(interaction, ticket, self.azione)


def vista_ticket_chiuso(ticket_id: int, lingua: str = "it") -> discord.ui.View:
    vista = BaseView(timeout=None)
    for azione in ("r", "t", "e"):
        vista.add_item(BottoneChiuso(ticket_id, azione, lingua))
    return vista


class BottoneRichiestaChiusura(
    discord.ui.DynamicItem[discord.ui.Button], template=r"tkt:chc:(?P<t>[0-9]+):(?P<s>[ar])"
):
    """TKT-055: Accetta (chiude) o Rifiuta (resta aperto). Solo chi ha aperto il ticket."""

    def __init__(self, ticket_id: int, scelta: str, lingua: str = "it") -> None:
        accetta = scelta == "a"
        super().__init__(
            discord.ui.Button(
                label=t("tickets_si_chiudi", lingua) if accetta else t("tickets_no_ho_ancora_bisogno", lingua),
                style=discord.ButtonStyle.success if accetta else discord.ButtonStyle.secondary,
                custom_id=f"tkt:chc:{ticket_id}:{scelta}",
            )
        )
        self.ticket_id = ticket_id
        self.scelta = scelta

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["t"]), match["s"])

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        # SEC-10: un bottone dinamico non ha una BaseView sopra: la blacklist si controlla qui.
        return not await _utente_o_server_in_blacklist(interaction)

    async def on_error(self, interaction: discord.Interaction, error: Exception) -> None:
        logger.exception("Errore in un bottone dei ticket: %s", error)
        await _rispondi_con_errore(interaction)

    async def callback(self, interaction: discord.Interaction) -> None:
        ticket = await ticket_repo.get_ticket_by_channel(interaction.channel.id)
        if ticket is None or ticket.id != self.ticket_id or ticket.status != "open" or ticket.chiusura_richiesta_at is None:
            await interaction.response.send_message(await testo_per(interaction, "tickets_questa_richiesta_non_vale_piu"), ephemeral=True)
            return
        if interaction.user.id != ticket.user_id:
            await interaction.response.send_message(await testo_per(interaction, "tickets_risponde_solo_chi_ha_aperto"), ephemeral=True)
            return
        if self.scelta == "r":
            await ticket_repo.annulla_richiesta_chiusura(interaction.channel.id)
            await interaction.response.edit_message(
                content=await testo_per(interaction, "tickets_utente_ha_ancora_bisogno_di", pubblica=True), view=None
            )
            return
        cog = interaction.client.get_cog("TicketsCog")
        if cog is None:
            await interaction.response.send_message(await testo_per(interaction, "tickets_ticket_non_sono_disponibili_ora"), ephemeral=True)
            return
        await cog.esegui_close(interaction, ticket, await testo_guild(interaction.guild, "tickets_motivo_chiusura_accettata"))


class ConfermaChiusura(BaseView):
    """TKT-054: conferma prima di chiudere (solo chi ha lanciato /ticket close, un minuto)."""

    def __init__(self, cog, user_id: int, motivo: str | None, lingua: str = "it") -> None:
        super().__init__(timeout=60)
        self._cog = cog
        self._user_id = user_id
        self._motivo = motivo
        self.conferma.label = t("tickets_bottone_chiudi", lingua)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return await super().interaction_check(interaction) and interaction.user.id == self._user_id

    @discord.ui.button(style=discord.ButtonStyle.danger)
    async def conferma(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        ticket = await ticket_repo.get_ticket_by_channel(interaction.channel.id)
        if ticket is None or ticket.status != "open":
            await interaction.response.edit_message(content=await testo_per(interaction, "tickets_questo_ticket_gia_stato_chiuso", pubblica=True), view=None)
            return
        self.stop()
        await self._cog.esegui_close(interaction, ticket, self._motivo)


def link_inizio(channel) -> str:
    """TKT-040: un link a un id pari a quello del canale porta Discord al primo messaggio."""
    return f"https://discord.com/channels/{channel.guild.id}/{channel.id}/{channel.id}"


def vista_inizio(channel, vista: discord.ui.View | None = None, lingua: str = "it") -> discord.ui.View:
    """TKT-040: aggiunge il bottone «Torna all'inizio» (link, nessun clic da gestire)."""
    vista = vista or BaseView(timeout=None)
    vista.add_item(discord.ui.Button(label=t("tickets_torna_all_inizio", lingua), style=discord.ButtonStyle.link, url=link_inizio(channel)))
    return vista


def vista_voto(ticket_id: int) -> discord.ui.View:
    vista = BaseView(timeout=None)
    for stelle in range(form.STELLE_MIN, form.STELLE_MAX + 1):
        vista.add_item(BottoneVoto(ticket_id, stelle))
    return vista
