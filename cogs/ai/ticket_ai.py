"""
cogs/ai/ticket_ai.py
====================
`/ticket assistente` dentro un ticket. Per chi ha aperto il ticket: risposta
dell'assistente dalla base di conoscenza del server, visibile a tutti nel
ticket, segnata come automatica. Per lo staff: bozza di risposta e
smistamento (categoria, urgenza, ruolo da chiamare), visibili solo a lui:
la risposta ufficiale la manda una persona.
Funzioni coperte: SPEC §25.65–§25.68 (AI-R-071..074; catalogo AI-019)

Il bottone "Chiedi all'assistente" sta nel messaggio di apertura (vista persistente
di questo file) e fa la stessa cosa del comando. Con la prima risposta automatica accesa per
il pannello (`/admin-ai staff prima-risposta`), l'AI risponde da sola una volta sola per ticket.
Funzioni coperte anche: SPEC §25.66 (AI-R-072)
"""

from __future__ import annotations

import asyncio
import logging

import discord
from discord import app_commands
from discord.ext import commands

from cogs.ai._comune import MODULO_AI, NESSUNA_MENZIONE, chiedi, embed_risposta, registra_modulo_ai, richiesta_da, taglia, testo_canale
from cogs.ai.helpdesk import conoscenza_del_server
from cogs.ai.staff import SOTTO_STAFF
from cogs.tickets.risposte import completa_pannelli
from core.ai_servizio import RichiestaAI
from cogs.logging.basic_logs import SETTING_LOG_CHANNEL
from core import channel_router as router
from core.ai_guardrail_logic import pulisci_uscita
from core.ai_testi_logic import ISTRUZIONI, estrai_json, riconosci_lingua
from core.database import db
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.premium import requires_module
from core.repositories.ai_ticket_repo import ai_ticket_repo
from core.repositories.ticket_form_repo import ticket_form_repo
from core.repositories.ticket_repo import ticket_repo
from core.ui_base import BaseView
from core.i18n import lingua_interazione, lingua_risposta, t, testo_per

logger = logging.getLogger("iyokai.ai_ticket")

MESSAGGI_LETTI = 30
MESSAGGI_RIASSUNTO = 80  # TKT-086: gli ultimi messaggi letti per il riassunto
CARATTERI_RIASSUNTO = 8000  # tetto di testo mandato all'AI (e quindi di costo)


def testo_smistamento(dati: dict | None, lingua: str = "it") -> str:
    """Il testo dello smistamento (categoria, urgenza, chi chiamare) nella lingua di chi lo legge."""
    if not dati:
        return t("ai_ticket_ai_smistamento_non_riuscito", lingua)
    return t(
        "ai_ticket_ai_smistamento_dati", lingua,
        categoria=taglia(str(dati.get("categoria") or "-"), 80),
        urgenza=taglia(str(dati.get("urgenza") or "?"), 5),
        ruolo=taglia(str(dati.get("ruolo") or "staff"), 80),
    )


async def rispondi_assistente(interaction: discord.Interaction) -> None:
    ticket = await ticket_repo.get_ticket_by_channel(interaction.channel_id)
    if ticket is None or ticket.status != "open":
        await interaction.response.send_message(await testo_per(interaction, "ai_ticket_ai_questo_comando_si_usa_dentro_un"), ephemeral=True)
        return
    staff = interaction.user.id != ticket.user_id
    await interaction.response.defer(ephemeral=staff)
    conversazione = await testo_canale(interaction.channel, MESSAGGI_LETTI, max_caratteri=6000)
    if not conversazione:
        await interaction.followup.send(await testo_per(interaction, "ai_ticket_ai_nel_ticket_non_c_e_ancora_testo_da"), ephemeral=True)
        return
    conoscenza = await conoscenza_del_server(interaction.guild_id)
    base = f"\n\nBase di conoscenza:\n{conoscenza}" if conoscenza else "\n\nBase di conoscenza: vuota."
    lingua = riconosci_lingua(conversazione)
    # Il ticket lo vede tutto lo staff e chi lo ha aperto: se la risposta non è privata decide la lingua del server.
    lingua_ui = await lingua_interazione(interaction, pubblica=not staff)
    if not staff:
        risposta, locale = await chiedi(richiesta_da(
            interaction, "ticket_utente", "testo", conversazione, fascia="media",
            istruzioni=ISTRUZIONI["ticket_utente"] + base, messaggi_utenti=True, lingua=lingua, riusa=False,
        ))
        testo = risposta.testo if risposta else f"{locale}\n{t('ai_ticket_ai_staff_rispondera_a_breve', lingua_ui)}"
        embed = embed_risposta(t("ai_ticket_ai_assistente", lingua_ui), testo, lingua=lingua_ui)
        embed.set_footer(text=t("ai_ticket_ai_risposta_automatica_lo_staff_la", lingua_ui))
        await interaction.followup.send(embed=embed, allowed_mentions=NESSUNA_MENZIONE)
        return
    bozza, locale = await chiedi(richiesta_da(
        interaction, "ticket_bozza", "testo", conversazione, fascia="media",
        istruzioni=ISTRUZIONI["ticket_bozza"] + base, messaggi_utenti=True, lingua=lingua, riusa=False,
    ))
    if bozza is None:
        await interaction.followup.send(locale, ephemeral=True)
        return
    smista, _ = await chiedi(richiesta_da(
        interaction, "ticket_smista", "giudizio", conversazione, fascia="media",
        istruzioni=ISTRUZIONI["ticket_smista"], messaggi_utenti=True, riusa=False,
    ))
    embed = embed_risposta(t("ai_ticket_ai_bozza_di_risposta", lingua_ui), bozza.testo, lingua=lingua_ui)
    embed.add_field(name=t("ai_ticket_ai_smistamento", lingua_ui), value=testo_smistamento(estrai_json(smista.testo) if smista else None, lingua_ui), inline=False)
    await interaction.followup.send(embed=embed, ephemeral=True)



class AssistenteTicketView(BaseView):
    """Bottone persistente «Chiedi all'assistente» nel messaggio di apertura del ticket (AI-R-071)."""

    def __init__(self, lingua: str = "it") -> None:
        super().__init__(timeout=None)
        self.chiedi_assistente.label = t("ai_ticket_btn_chiedi", lingua)

    @discord.ui.button(style=discord.ButtonStyle.secondary, custom_id="aitk:chiedi")
    async def chiedi_assistente(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        await rispondi_assistente(interaction)


class AiTicketCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def cog_load(self) -> None:
        await super().cog_load()
        self.bot.add_view(AssistenteTicketView())

    # ---------------------------------------------------------------- prima risposta automatica (AI-R-072)
    async def prima_risposta(self, channel, ticket, contenuto: str) -> bool:
        """Una sola risposta automatica per ticket, solo con il pannello acceso. Lo staff la vede nel ticket."""
        if ticket.panel_id is None or not await ai_ticket_repo.prima_risposta_attiva(ticket.guild_id, ticket.panel_id):
            return False
        if not contenuto.strip() or not await ai_ticket_repo.prenota_risposta(channel.id, ticket.guild_id):
            return False
        conoscenza = await conoscenza_del_server(ticket.guild_id)
        base = f"\n\nBase di conoscenza:\n{conoscenza}" if conoscenza else "\n\nBase di conoscenza: vuota."
        risposta, _ = await chiedi(RichiestaAI(
            user_id=ticket.user_id, funzione="ticket_prima_risposta", tipo="testo", testo=contenuto[:3000], guild_id=ticket.guild_id,
            channel_id=channel.id, fascia="media", istruzioni=ISTRUZIONI["ticket_utente"] + base, messaggi_utenti=True,
            lingua=riconosci_lingua(contenuto), riusa=False, conta_utente=False,
        ))
        if risposta is None or not risposta.testo.strip():
            await ai_ticket_repo.rilascia_risposta(channel.id)  # AI ferma: si riprova al prossimo messaggio
            return False
        lingua_ui = await lingua_risposta(ticket.guild_id, pubblica=True)  # lo leggono tutti nel ticket
        embed = embed_risposta(t("ai_ticket_ai_assistente", lingua_ui), risposta.testo, lingua=lingua_ui)
        embed.set_footer(text=t("ai_ticket_ai_risposta_automatica_lo_staff_la_2", lingua_ui))
        try:
            await channel.send(embed=embed, allowed_mentions=NESSUNA_MENZIONE)
        except discord.HTTPException:
            await ai_ticket_repo.rilascia_risposta(channel.id)
            return False
        return True

    async def dopo_apertura(self, channel, ticket_user_id: int, guild_id: int, panel_id: int | None, contenuto: str) -> None:
        """Dall'apertura del ticket: se ci sono già parole della persona (motivo, risposte del modulo) si risponde subito."""
        ticket = await ticket_repo.get_ticket_by_channel(channel.id)
        if ticket is not None and contenuto.strip():
            await self.prima_risposta(channel, ticket, contenuto)

    # ---------------------------------------------------------------- riassunto nel log (TKT-086)
    async def riassunto_alla_chiusura(self, guild: discord.Guild, channel, ticket) -> None:
        """
        Chiamato da TicketsCog mentre il canale esiste ancora. Solo se il pannello lo ha acceso: il testo del ticket va al
        fornitore AI, con i tetti e le regole dell'AI del server. Il riassunto va nel canale dei log, pulito da menzioni di
        massa e inviti. Mai solleva verso chi chiude: senza AI il ticket si chiude lo stesso.
        """
        if ticket.panel_id is None or not await ai_ticket_repo.riassunto_attivo(ticket.guild_id, ticket.panel_id):
            return
        conversazione = await testo_canale(channel, MESSAGGI_RIASSUNTO, max_caratteri=CARATTERI_RIASSUNTO)
        if not conversazione:
            return
        risposta, _ = await chiedi(RichiestaAI(
            user_id=ticket.user_id, funzione="ticket_riassunto", tipo="testo", testo=conversazione, guild_id=ticket.guild_id,
            channel_id=channel.id, fascia="bassa", istruzioni=ISTRUZIONI["ticket_riassunto"], messaggi_utenti=True,
            lingua=riconosci_lingua(conversazione), riusa=False, conta_utente=False,
        ))
        if risposta is None or not risposta.testo.strip():
            return
        predefinito = await db.get_guild_setting(guild.id, SETTING_LOG_CHANNEL)
        destinazione = await router.destinazione(guild, router.TIPO_EVENTI, predefinito)
        if destinazione is None:
            return
        lingua_ui = await lingua_risposta(guild.id, pubblica=True)  # va nel canale dei log: decide il server
        embed = embed_risposta(
            t("ai_ticket_ai_riassunto_del_ticket", lingua_ui, numero=f"{(ticket.ticket_number or 0):04d}"),
            pulisci_uscita(risposta.testo, 3500), lingua=lingua_ui,
        )
        await router.invia_a(destinazione, guild, router.TIPO_EVENTI, embed=embed, allowed_mentions=NESSUNA_MENZIONE)

    @comando_di_gruppo("admin-ai", nome="riassunto-ticket", descrizione="Accende o spegne il riassunto AI nel log alla chiusura di un ticket.", sottogruppo=SOTTO_STAFF)
    @app_commands.describe(pannello="Il pannello dei ticket", attiva="Sì: alla chiusura il riassunto va nel canale dei log (il testo va all'AI)")
    @app_commands.autocomplete(pannello=completa_pannelli)
    async def riassunto_cmd(self, interaction: discord.Interaction, pannello: app_commands.Range[str, 1, 50], attiva: bool) -> None:
        panel = await ticket_form_repo.pannello_per_nome(interaction.guild_id, pannello.strip())
        if panel is None:
            await interaction.response.send_message(await testo_per(interaction, "ai_ticket_ai_nessun_pannello_chiamato", pannello=pannello.strip()[:100]), ephemeral=True)
            return
        await ai_ticket_repo.imposta_riassunto(interaction.guild_id, panel.id, attiva)
        await interaction.response.send_message(
            await testo_per(
                interaction, "ai_ticket_ai_riassunto_acceso" if attiva else "ai_ticket_ai_riassunto_spento", pannello=panel.name[:100],
            ), ephemeral=True,
        )

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        """Il primo messaggio di chi ha aperto il ticket, se all'apertura non c'era niente da leggere."""
        if message.guild is None or message.author.bot or not message.content:
            return
        try:
            ticket = await ticket_repo.get_ticket_by_channel(message.channel.id)
            if ticket is None or ticket.status != "open" or message.author.id != ticket.user_id or ticket.panel_id is None:
                return
            if not await ai_ticket_repo.prima_risposta_attiva(ticket.guild_id, ticket.panel_id):
                return
            await asyncio.sleep(2)  # se la risposta standard dello staff scatta, l'AI non si aggiunge
            ticket = await ticket_repo.get_ticket_by_channel(message.channel.id)
            if ticket is None or ticket.standard_reply_id is not None or ticket.first_response_at is not None:
                return
            await self.prima_risposta(message.channel, ticket, message.content)
        except Exception:  # noqa: BLE001 - un errore dell'AI non ferma mai un ticket
            logger.warning("Prima risposta automatica non riuscita.", exc_info=True)

    @comando_di_gruppo("admin-ai", nome="prima-risposta", descrizione="Accende o spegne la prima risposta automatica dell'AI in un pannello ticket.", sottogruppo=SOTTO_STAFF)
    @app_commands.describe(pannello="Il pannello dei ticket", attiva="Sì: l'AI risponde da sola una volta, lo staff la vede")
    @app_commands.autocomplete(pannello=completa_pannelli)
    async def prima_risposta_cmd(self, interaction: discord.Interaction, pannello: app_commands.Range[str, 1, 50], attiva: bool) -> None:
        panel = await ticket_form_repo.pannello_per_nome(interaction.guild_id, pannello.strip())
        if panel is None:
            await interaction.response.send_message(await testo_per(interaction, "ai_ticket_ai_nessun_pannello_chiamato", pannello=pannello.strip()[:100]), ephemeral=True)
            return
        await ai_ticket_repo.imposta_prima_risposta(interaction.guild_id, panel.id, attiva)
        await interaction.response.send_message(
            await testo_per(
                interaction, "ai_ticket_ai_prima_risposta_accesa" if attiva else "ai_ticket_ai_prima_risposta_spenta",
                pannello=panel.name[:100],
            ), ephemeral=True,
        )

    @comando_di_gruppo("ticket", nome="assistente", descrizione="Risposta dell'assistente AI (per lo staff: bozza e smistamento).")
    @requires_module(MODULO_AI)
    async def assistente(self, interaction: discord.Interaction) -> None:
        await rispondi_assistente(interaction)


async def setup(bot: commands.Bot) -> None:
    registra_modulo_ai()
    await bot.add_cog(AiTicketCog(bot))
