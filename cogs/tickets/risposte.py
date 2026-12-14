"""
cogs/tickets/risposte.py
========================
Parte senza AI di #139 (AI-R-104, AI-R-105), accesa per pannello:

1. Risposte standard imparate dallo staff. Alla chiusura di un ticket in cui lo staff
   ha risposto, il bot propone nel canale dei log di salvare quella risposta (allegati
   compresi, ricaricati nel canale dei log). Lo staff Approva, Modifica o Scarta. Senza
   approvazione una risposta non si usa mai. Al ticket successivo, se le parole della
   richiesta corrispondono alle parole chiave di una risposta approvata, il bot la dà subito.
2. Sollecito. Se dopo N minuti nessuno dello staff ha risposto, il bot chiede all'utente di
   cosa ha bisogno; se la richiesta non ha una risposta standard, chiama il ruolo scelto
   per il pannello (o i ruoli di supporto).

Con l'AI accesa nel server (core/ai_servizio.py, la porta unica): sollecito nella lingua
dell'utente, scelta tra le risposte approvate quando le parole non bastano, ruolo da
chiamare (moderatore o amministratore). L'AI non scrive mai testo libero all'utente
(core/ticket_ai_logic.py). Con l'AI ferma resta tutto per parole
(core/ticket_standard_logic.py). Il timer passa dallo scheduler (azione `ticket_sollecito`).
Con la voce di Yokai accesa (interruttore `ticket`, cogs/ai/voce.py) il sollecito e la risposta standard sono detti
anche a voce, sempre con il testo nel ticket (§14.19).
Comandi: `/admin-ticket risposte standard|sollecito|risposte-lista|risposta-modifica|risposta-elimina`.
Funzioni coperte: SPEC §25.97, §25.98, §14.19 (voce nei ticket)
"""

from __future__ import annotations

import asyncio
import io
import logging

import discord
from discord import app_commands
from discord.ext import commands

from cogs.logging.basic_logs import SETTING_LOG_CHANNEL
from cogs.tickets.modmail import completa_articoli_modmail, testo_da_articolo
from cogs.tickets.tickets import (
    ADMIN_TICKET,
    TICKET_SOLLECITO_ACTION_TYPE,
    _is_ticket_staff,
    _support_role_ids,
)
from core.allegati_cancello import AllegatiSottoCarico, leggi_allegato
from core import channel_router as router
from core import ticket_ai_logic as ai_logica
from core import ticket_ai_parole_logic as ai_parole
from core import ticket_standard_logic as logica
from core.ai_servizio import AINonDisponibile, RichiestaAI, servizio_ai
from core.command_access import SETTING_ADMIN_ROLE, SETTING_MOD_ROLE
from core.channel_router import TIPO_EVENTI
from core.command_access import Livello, autocomplete_protetto
from core.command_groups import CogConGruppi, SOTTOGRUPPI, comando_di_gruppo
from core.database import db
from core import allegati_tipo_logic
from core.allegati_mostra import MAX_TOTALE_COPIE
from core.immagini_pipeline import esamina_allegato
from core.i18n import ErroreTesto, lingua_interazione, lingua_risposta, t, testo_errore, testo_guild, testo_per
from core import ticket_pannello_opzioni as opzioni_pannello
from core.repositories.ai_ticket_repo import ai_ticket_repo
from core.repositories.ticket_form_repo import PannelloTicket, ticket_form_repo
from core.repositories.ticket_repo import ticket_repo
from core.repositories.ticket_standard_repo import RispostaStandard, ticket_standard_repo
from core import ticket_form_logic as form
from core import ticket_gestione_logic as gestione
from core.repositories.ticket_gestione_repo import TroppiArticoli, ticket_gestione_repo
from core.scheduler import scheduler
from core.ui_base import BaseModal, BaseView, _rispondi_con_errore, _utente_o_server_in_blacklist

logger = logging.getLogger("iyokai.tickets.risposte")
_COMPITI_VOCE: set[asyncio.Task] = set()  # i vocali in corso (si tengono vivi finché non finiscono)

_ESTENSIONI_IMMAGINE = (".png", ".jpg", ".jpeg", ".gif", ".webp")
MENZIONI_MASSIME = 5
_CHIAVI_STATO = {
    "proposta": "risposte_stato_proposta", "approvata": "risposte_stato_approvata", "scartata": "risposte_stato_scartata",
}


def _candidate(risposte: list[RispostaStandard]) -> list[logica.Candidata]:
    return [
        logica.Candidata(r.id, frozenset(logica.parole_dal_testo_salvato(r.keywords)), r.use_count)
        for r in risposte
    ]


def embed_proposta(r: RispostaStandard, stato: str = "proposta", lingua: str = "it") -> discord.Embed:
    """L'embed della proposta di risposta standard per lo staff, nella lingua `lingua`."""
    colori = {"proposta": discord.Color.orange(), "approvata": discord.Color.green(), "scartata": discord.Color.dark_grey()}
    embed = discord.Embed(
        title=t("risposte_risposta_standard", lingua, id=r.id, stato=t(_CHIAVI_STATO.get(stato, "risposte_stato_proposta"), lingua)),
        description=logica.taglia(r.body, 3500),
        color=colori.get(stato, discord.Color.orange()),
    )
    embed.add_field(name=t("tickets_articolo_campo_titolo", lingua), value=logica.taglia(r.title, 256), inline=False)
    embed.add_field(name=t("risposte_parole_chiave", lingua), value=logica.taglia(r.keywords, 1000) or "—", inline=False)
    if r.source_ticket_number is not None:
        embed.add_field(name=t("risposte_nata_dal_ticket", lingua), value=f"#{r.source_ticket_number:04d}")
    if r.attachments:
        embed.add_field(
            name=t("modmail_allegati", lingua),
            value=logica.taglia("\n".join(f"[{a['filename'][:60]}]({a['url']})" for a in r.attachments), 1000),
            inline=False,
        )
    return embed


def embed_risposta_automatica(r: RispostaStandard, user_id: int | None = None, lingua: str = "it") -> discord.Embed:
    embed = discord.Embed(
        title=t("risposte_forse_ti_serve_questo", lingua),
        description=logica.taglia(
            logica.corpo_per_utente(r.body, user_id) if user_id is not None else r.body.replace(logica.SEGNAPOSTO_UTENTE, t("risposte_te", lingua)),
            3800,
        ),
        color=discord.Color.blurple(),
    )
    immagine = next((a for a in r.attachments if a["filename"].lower().endswith(_ESTENSIONI_IMMAGINE)), None)
    if immagine is not None:
        embed.set_image(url=immagine["url"])
    altri = [a for a in r.attachments if a is not immagine]
    if altri:
        embed.add_field(
            name=t("risposte_allegati", lingua),
            value=logica.taglia("\n".join(f"[{a['filename'][:60]}]({a['url']})" for a in altri), 1000),
            inline=False,
        )
    embed.set_footer(text=t("risposte_risposta_preparata_dallo_staff_se", lingua))
    return embed


# ====================================================================
# Bottoni e finestra (persistenti: DynamicItem)
# ====================================================================
class ModuloRispostaStandard(BaseModal):
    def __init__(self, r: RispostaStandard, lingua: str = "it") -> None:
        super().__init__(title=t("risposte_titolo_modale", lingua, id=r.id)[:45], timeout=600)
        self._id = r.id
        self.titolo = discord.ui.TextInput(
            label=t("tickets_articolo_campo_titolo", lingua), default=r.title, max_length=logica.MAX_TITOLO, custom_id="titolo"
        )
        self.parole = discord.ui.TextInput(
            label=t("risposte_parole_chiave_separate_da_virgola", lingua), default=r.keywords,
            max_length=logica.MAX_PAROLE_TESTO, custom_id="parole",
        )
        self.corpo = discord.ui.TextInput(
            label=t("tag_risposta_etichetta", lingua), default=r.body, style=discord.TextStyle.paragraph,
            max_length=logica.MAX_CORPO, custom_id="corpo",
        )
        for item in (self.titolo, self.parole, self.corpo):
            self.add_item(item)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        parole = logica.parole_da_testo_staff(self.parole.value)
        if not parole:
            await interaction.response.send_message(
                await testo_per(interaction, "risposte_servono_parole_chiave_vere_non"),
                ephemeral=True,
            )
            return
        corpo = self.corpo.value.strip()
        if not corpo:
            await interaction.response.send_message(await testo_per(interaction, "risposte_la_risposta_non_puo_essere"), ephemeral=True)
            return
        if not await ticket_standard_repo.aggiorna(
            self._id, logica.taglia(self.titolo.value, logica.MAX_TITOLO), logica.parole_come_testo(parole), corpo
        ):
            await interaction.response.send_message(await testo_per(interaction, "risposte_questa_risposta_non_esiste_piu"), ephemeral=True)
            return
        r = await ticket_standard_repo.per_id(self._id)
        await interaction.response.send_message(
            await testo_per(interaction, "risposte_salvata", da_approvare=await testo_per(interaction, "risposte_premi_approva") if r and r.status == "proposed" else ""),
            ephemeral=True,
        )


class BottoneRispostaStandard(
    discord.ui.DynamicItem[discord.ui.Button],
    template=r"tkt:std:(?P<a>ok|mod|no):(?P<id>[0-9]+)",
):
    _ETICHETTE = {
        "ok": ("risposte_bottone_approva", discord.ButtonStyle.success),
        "mod": ("risposte_bottone_modifica", discord.ButtonStyle.secondary),
        "no": ("risposte_bottone_scarta", discord.ButtonStyle.danger),
    }

    def __init__(self, azione: str, reply_id: int, lingua: str = "it") -> None:
        chiave, stile = self._ETICHETTE[azione]
        super().__init__(
            discord.ui.Button(label=t(chiave, lingua), style=stile, custom_id=logica.custom_id_bottone(azione, reply_id))
        )
        self.azione = azione
        self.reply_id = reply_id

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(match["a"], int(match["id"]))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        # SEC-10: un bottone dinamico non ha una BaseView sopra: la blacklist si controlla qui.
        if await _utente_o_server_in_blacklist(interaction):
            return False
        if not await _is_ticket_staff(interaction):
            await interaction.response.send_message(
                await testo_per(interaction, "risposte_solo_lo_staff_permesso_manage"), ephemeral=True
            )
            return False
        return True

    async def on_error(self, interaction: discord.Interaction, error: Exception) -> None:
        logger.exception("Errore in un bottone delle risposte standard: %s", error)
        await _rispondi_con_errore(interaction)

    async def callback(self, interaction: discord.Interaction) -> None:
        r = await ticket_standard_repo.per_id(self.reply_id)
        if r is None or r.guild_id != (interaction.guild.id if interaction.guild else 0):
            await interaction.response.send_message(await testo_per(interaction, "risposte_questa_proposta_non_esiste_piu"), ephemeral=True)
            return
        if self.azione == "mod":
            await interaction.response.send_modal(ModuloRispostaStandard(r, await lingua_interazione(interaction)))
            return
        if self.azione == "no":
            if r.status == "approved":
                await interaction.response.send_message(
                    await testo_per(interaction, "risposte_gia_approvata_per_toglierla_usa"), ephemeral=True
                )
                return
            if not await ticket_standard_repo.scarta(r.guild_id, r.id):
                await interaction.response.send_message(
                    await testo_per(interaction, "risposte_era_gia_stata_decisa_se"), ephemeral=True
                )
                return
            await interaction.response.edit_message(embed=embed_proposta(r, "scartata", await lingua_interazione(interaction)), view=None)
            return
        if not await ticket_standard_repo.approva(r.id, interaction.user.id):
            await interaction.response.send_message(await testo_per(interaction, "risposte_era_gia_stata_decisa"), ephemeral=True)
            return
        r = await ticket_standard_repo.per_id(r.id)
        await interaction.response.edit_message(embed=embed_proposta(r, "approvata", await lingua_interazione(interaction)), view=_vista_approvata(r.id, await lingua_interazione(interaction)))


def _vista_proposta(reply_id: int, lingua: str = "it") -> discord.ui.View:
    vista = BaseView(timeout=None)
    for azione in ("ok", "mod", "no"):
        vista.add_item(BottoneRispostaStandard(azione, reply_id, lingua))
    return vista


def _vista_approvata(reply_id: int, lingua: str = "it") -> discord.ui.View:
    vista = BaseView(timeout=None)
    vista.add_item(BottoneRispostaStandard("mod", reply_id, lingua))
    return vista


@autocomplete_protetto(Livello.ADMIN)
async def completa_pannelli(interaction: discord.Interaction, corrente: str):
    if interaction.guild is None:
        return []
    pannelli = await ticket_form_repo.elenca_pannelli(interaction.guild.id)
    return [
        app_commands.Choice(name=p.name[:100], value=p.name[:100])
        for p in pannelli
        if corrente.strip().casefold() in p.name.casefold()
    ][:25]


@autocomplete_protetto(Livello.ADMIN)
async def completa_articoli(interaction: discord.Interaction, corrente: str):
    """Gli articoli del server con il loro numero (il valore è il numero, mai il testo)."""
    if interaction.guild is None:
        return []
    articoli = await ticket_gestione_repo.cerca_articoli(interaction.guild.id, corrente, 25)
    return [app_commands.Choice(name=f"#{a.id} {a.titolo}"[:100], value=a.id) for a in articoli]


class ModuloArticolo(BaseModal):
    """TKT-079: titolo (≤ 100) e testo (≤ 4.000) di un articolo, nuovo o da correggere."""

    def __init__(self, articolo=None, titoli: tuple[str, str, str] = ("Articolo", "Titolo", "Testo dell'articolo")) -> None:
        super().__init__(title=titoli[0][:45], timeout=900)
        self._articolo = articolo
        self.titolo = discord.ui.TextInput(
            label=titoli[1][:45], max_length=gestione.MAX_TITOLO_ARTICOLO, default=articolo.titolo if articolo else None, custom_id="titolo"
        )
        self.testo = discord.ui.TextInput(
            label=titoli[2][:45], style=discord.TextStyle.paragraph, max_length=gestione.MAX_TESTO_ARTICOLO,
            default=articolo.testo if articolo else None, custom_id="testo",
        )
        self.add_item(self.titolo)
        self.add_item(self.testo)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        try:
            titolo, testo = gestione.articolo_valido(self.titolo.value, self.testo.value)
        except gestione.ErroreConfigurazione as errore:
            await interaction.response.send_message(errore.testo(await lingua_interazione(interaction)), ephemeral=True)
            return
        try:
            salvato = await ticket_gestione_repo.salva_articolo(
                interaction.guild.id, titolo, testo, gestione.parole_articolo(titolo, testo), interaction.user.id,
                self._articolo.id if self._articolo else None,
            )
        except TroppiArticoli:
            await interaction.response.send_message(await testo_per(interaction, "tickets_troppi_articoli", massimo=gestione.MAX_ARTICOLI), ephemeral=True)
            return
        if salvato is None:
            await interaction.response.send_message(await testo_per(interaction, "tickets_articolo_non_trovato"), ephemeral=True)
            return
        await interaction.response.send_message(await testo_per(interaction, "tickets_articolo_salvato", id=salvato.id), ephemeral=True)


# ====================================================================
# Cog
# ====================================================================
class RisposteStandardCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    # ---------------------------------------------------------------- TKT-078: risposte pronte per lo staff
    @comando_di_gruppo("ticket", nome="pronta", descrizione="Scrivi nel ticket una risposta pronta (articolo approvato).")
    @app_commands.autocomplete(articolo=completa_articoli_modmail)
    @app_commands.describe(articolo="La risposta pronta (articolo approvato della base di conoscenza)")
    async def risposta_pronta(self, interaction: discord.Interaction, articolo: app_commands.Range[str, 1, 100]) -> None:
        """
        Lo staff sceglie un articolo approvato e il bot lo scrive nel ticket al posto suo. Segnaposto ammessi (elenco
        chiuso): {utente} {nome} {server} {numero} {pannello} {staff}. Solo staff, solo dentro un ticket aperto.
        """
        if interaction.guild is None:
            return
        ticket = await ticket_repo.get_ticket_by_channel(interaction.channel.id)
        if ticket is None or ticket.status != "open":
            await interaction.response.send_message(await testo_per(interaction, "tickets_questo_comando_funziona_solo_in"), ephemeral=True)
            return
        if not await _is_ticket_staff(interaction, ticket):
            await interaction.response.send_message(await testo_per(interaction, "tickets_solo_lo_staff_dei_ticket_2"), ephemeral=True)
            return
        testo = await testo_da_articolo(interaction.guild.id, articolo)  # conta anche l'uso dell'articolo
        if testo is None or testo == articolo:
            await interaction.response.send_message(await testo_per(interaction, "tickets_articolo_non_trovato"), ephemeral=True)
            return
        panel = await ticket_form_repo.pannello_per_id(ticket.panel_id) if ticket.panel_id else None
        proprietario = interaction.guild.get_member(ticket.user_id)
        valori = {
            "utente": f"<@{ticket.user_id}>",
            "nome": form.nome_sicuro(getattr(proprietario, "display_name", "") or ""),
            "server": form.nome_sicuro(interaction.guild.name, 100),
            "numero": f"{ticket.ticket_number or 0:04d}",
            "pannello": form.nome_sicuro(panel.name, 50) if panel is not None else "",
            "staff": form.nome_sicuro(interaction.user.display_name),
        }
        embed = discord.Embed(description=form.testo_benvenuto(testo, valori, 4000), color=discord.Color.blurple())
        # Solo chi ha aperto il ticket viene avvisato; nessun ruolo, nessun @everyone scritto nell'articolo.
        await interaction.response.send_message(
            content=f"<@{ticket.user_id}>", embed=embed, allowed_mentions=discord.AllowedMentions(everyone=False, roles=False, users=[discord.Object(ticket.user_id)])
        )

    # ---------------------------------------------------------------- proposta alla chiusura
    async def proponi_da_ticket(self, guild: discord.Guild, channel, ticket) -> None:
        """Chiamato da TicketsCog mentre il canale esiste ancora. Mai solleva verso chi chiude."""
        if ticket.panel_id is None or ticket.standard_reply_id is not None or ticket.first_response_at is None:
            return
        panel = await ticket_form_repo.pannello_per_id(ticket.panel_id)
        if panel is None or not panel.standard_attive:
            return
        if await ticket_standard_repo.conta(guild.id) >= logica.MAX_RISPOSTE_PER_SERVER:
            return

        storia: list[discord.Message] = []
        async for m in channel.history(limit=200, oldest_first=True):
            storia.append(m)
        coppia = logica.scegli_coppia(
            [logica.MessaggioStorico(m.author.id, m.author.bot, m.content or "", len(m.attachments)) for m in storia],
            ticket.user_id,
        )
        if coppia is None:
            return
        risposta_staff = storia[coppia.indice_risposta]
        # I nomi si leggono dagli autori dei messaggi di chi ha aperto il ticket: se è uscito dal server
        # (il ticket si chiude proprio per questo) il membro non è più in cache.
        membro = guild.get_member(ticket.user_id)
        sue = [m.author for m in storia if m.author.id == ticket.user_id]
        nomi = logica.nomi_dell_utente(
            getattr(membro, "name", None), getattr(membro, "display_name", None),
            *[getattr(a, attr, None) for a in sue[:1] for attr in ("name", "display_name", "global_name")],
        )
        # Né il titolo, né le parole, né il corpo conservano dati di chi ha scritto.
        richiesta_pulita = logica.senza_dati_personali(coppia.richiesta, nomi)
        testo_richiesta = richiesta_pulita + " " + (ticket.category_label or "")
        parole = logica.parole_chiave(testo_richiesta)
        parole = ai_parole.unisci(parole, await self._parole_ai(guild.id, ticket.user_id, richiesta_pulita))
        if len(parole) < logica.MIN_PAROLE_CONDIVISE:
            return
        esistenti = await ticket_standard_repo.tutte_del_pannello(guild.id, panel.id)
        if logica.trova_migliore(_candidate(esistenti), testo_richiesta) is not None:
            return  # già coperta da una risposta salvata o in attesa di decisione

        predefinito = await db.get_guild_setting(guild.id, SETTING_LOG_CHANNEL)
        dest = await router.destinazione(guild, TIPO_EVENTI, predefinito)
        if dest is None:
            return  # nessun posto dove chiedere allo staff

        corpo = logica.taglia(
            logica.corpo_con_segnaposto(risposta_staff.content or await testo_guild(guild, "ticket_risp_solo_allegati"), nomi), logica.MAX_CORPO
        )
        proposta = await ticket_standard_repo.crea_proposta(
            guild.id, panel.id, logica.titolo_da(richiesta_pulita, await lingua_risposta(guild.id, pubblica=True)), logica.parole_come_testo(parole), corpo,
            ticket.ticket_number, ticket.user_id,
        )
        files = await self._copie_allegati(risposta_staff)
        durevoli = [(f.filename, f.fp.getvalue()) for f in files if isinstance(f.fp, io.BytesIO)]
        if durevoli:  # archivio durevole: i file restano nel database anche se il canale dei log sparisce
            await ai_ticket_repo.salva_allegati(guild.id, proposta.id, durevoli)
        try:
            lingua = await lingua_risposta(guild.id, pubblica=True)
            messaggio = await dest.send(
                embed=embed_proposta(proposta, lingua=lingua), view=_vista_proposta(proposta.id, lingua), files=files,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except discord.HTTPException:
            await ticket_standard_repo.elimina(guild.id, proposta.id)
            logger.warning("Proposta di risposta standard non inviata (server %s)", guild.id)
            return
        allegati = [{"filename": a.filename, "url": a.url} for a in getattr(messaggio, "attachments", [])]
        await ticket_standard_repo.imposta_messaggio(proposta.id, messaggio.id, allegati)
        if allegati:
            aggiornata = await ticket_standard_repo.per_id(proposta.id)
            try:
                await messaggio.edit(embed=embed_proposta(aggiornata, lingua=lingua))
            except discord.HTTPException:
                pass

    @staticmethod
    async def _copie_allegati(messaggio: discord.Message) -> list[discord.File]:
        """
        Ricarica gli allegati nel canale dei log: i link del ticket spariscono con il canale. D61/D62: le immagini
        solo ricodificate; PDF, audio, video e testo come copie convertite nel processo a parte; sospette, non
        analizzate, travestiti, Office e archivi restano fuori (D74). Al massimo 9,5 MiB di copie per messaggio.
        """
        allegati = list(messaggio.attachments)
        file: list[discord.File] = []
        totale = 0
        for i in logica.allegati_da_scaricare([a.size for a in allegati]):
            try:
                contenuto = await leggi_allegato(allegati[i])
            except (discord.HTTPException, AllegatiSottoCarico):
                continue  # file sparito o cancello pieno: l'allegato non si ricarica
            copia, d = await esamina_allegato(
                contenuto, allegati[i].filename, getattr(allegati[i], "content_type", None),
                messaggio.guild.id if getattr(messaggio, "guild", None) else 0, con_video=True,
            )
            if copia is not None and totale + len(copia[1]) <= MAX_TOTALE_COPIE:
                totale += len(copia[1])
                file.append(discord.File(io.BytesIO(copia[1]), filename=copia[0]))
            else:  # D74: solo le copie rifatte; il resto non si rimanda, resta la riga nel registro tecnico
                logger.info("Allegato della risposta non ricaricato: %s", allegati_tipo_logic.riga_scheda(d)
                            if d.azione == allegati_tipo_logic.SCHEDA else allegati_tipo_logic.riga_avviso(d))
        return file

    # ---------------------------------------------------------------- uso nei ticket
    async def su_messaggio_dell_utente(self, message: discord.Message, ticket) -> None:
        """Chiamato da TicketsCog per i messaggi di chi ha aperto un ticket ancora senza risposta dello staff."""
        if ticket.first_response_at is not None or ticket.panel_id is None:
            return
        if ticket.escalato_at is not None:
            return
        panel = await ticket_form_repo.pannello_per_id(ticket.panel_id)
        if panel is None or not (panel.standard_attive or panel.sollecito_minuti):
            return
        if ticket.standard_reply_id is not None:
            # Ha scritto ancora dopo la risposta pronta e nessuno dello staff è intervenuto: non bastava.
            await self._chiama_lo_staff(message.channel, ticket, panel, dopo_standard=True)
            return
        await ticket_repo.mark_user_wrote(message.channel.id)
        if panel.standard_attive:
            approvate = await ticket_standard_repo.approvate(ticket.guild_id, panel.id)
            scelta = logica.trova_migliore(_candidate(approvate), message.content or "")
            if scelta is not None and await ticket_repo.mark_standard_reply(message.channel.id, scelta.id):
                risposta = next(r for r in approvate if r.id == scelta.id)
                await ticket_standard_repo.usata(risposta.id)
                await self._manda_standard(message, ticket, risposta)
                return
            # Le parole non bastano: l'AI (se accesa nel server) sceglie tra le risposte approvate.
            risposta = await self._scelta_ai(message, approvate) if approvate else None
            if risposta is not None and await ticket_repo.mark_standard_reply(message.channel.id, risposta.id):
                await ticket_standard_repo.usata(risposta.id)
                await self._manda_standard(message, ticket, risposta)
                return
        if ticket.sollecito_at is not None:
            await self._chiama_lo_staff(message.channel, ticket, panel)

    async def _manda_standard(self, message: discord.Message, ticket, risposta: RispostaStandard) -> None:
        """La risposta standard nel ticket (il testo c'è sempre); poi, in un compito a parte, anche a voce."""
        try:
            await message.channel.send(
                embed=embed_risposta_automatica(risposta, ticket.user_id, await lingua_risposta(ticket.guild_id, pubblica=True)), reference=message,
                allowed_mentions=discord.AllowedMentions.none(), files=await self._file_della_risposta(risposta.guild_id, risposta.id),
            )
        except discord.HTTPException:
            logger.warning("Risposta standard non inviata nel ticket %s", message.channel.id)
            return
        self._dillo_a_voce(message.channel, ticket.guild_id, risposta.body)

    def _dillo_a_voce(self, canale, guild_id: int, testo: str) -> None:
        """Il testo già nel ticket detto anche a voce (§14.19): compito a parte, il ticket non aspetta; senza voce non fa niente."""
        voce = self.bot.get_cog("AiVoceCog")
        if voce is None:
            return
        compito = asyncio.create_task(voce.vocale_ticket(canale, guild_id, testo))
        _COMPITI_VOCE.add(compito)
        compito.add_done_callback(_COMPITI_VOCE.discard)

    # ---------------------------------------------------------------- parte con l'AI (#139)
    async def _parole_ai(self, guild_id: int, user_id: int, richiesta_pulita: str) -> list[str]:
        """Parole sul tema della richiesta scelte dall'AI (già ripulita dai dati personali); vuoto se l'AI è ferma."""
        testo = await self._chiedi_ai(RichiestaAI(
            user_id=user_id, funzione="ticket_standard_parole", tipo="giudizio", testo=richiesta_pulita[: ai_logica.MAX_CARATTERI_RICHIESTA],
            guild_id=guild_id, istruzioni=ai_parole.ISTRUZIONI, messaggi_utenti=True, riusa=False, conta_utente=False,
        ))
        return ai_parole.leggi_parole(testo)

    @staticmethod
    async def _file_della_risposta(guild_id: int, reply_id: int) -> list[discord.File]:
        """I file conservati nel database, pronti da rimandare con la risposta standard."""
        try:
            return [discord.File(io.BytesIO(c), filename=n) for n, c in await ai_ticket_repo.allegati_di(guild_id, reply_id)]
        except Exception:  # noqa: BLE001 - senza i file la risposta parte comunque
            logger.warning("File della risposta standard %s non letti.", reply_id, exc_info=True)
            return []

    @staticmethod
    async def _chiedi_ai(richiesta: RichiestaAI) -> str | None:
        """Il testo dell'AI, o None se è ferma, spenta nel server o in errore: chi chiama va avanti senza."""
        try:
            return (await servizio_ai().richiedi(richiesta)).testo
        except AINonDisponibile:
            return None
        except Exception:  # noqa: BLE001 - un errore dell'AI non ferma mai un ticket
            logger.warning("Richiesta AI %s non riuscita.", richiesta.funzione, exc_info=True)
            return None

    async def _scelta_ai(self, message: discord.Message, approvate: list[RispostaStandard]) -> RispostaStandard | None:
        elenco = ai_logica.elenco_per_scelta([(r.id, r.title, r.keywords) for r in approvate])
        testo = await self._chiedi_ai(RichiestaAI(
            user_id=message.author.id, funzione="ticket_standard", tipo="giudizio",
            testo=(message.content or "")[: ai_logica.MAX_CARATTERI_RICHIESTA],
            guild_id=message.guild.id, channel_id=message.channel.id,
            istruzioni=ai_logica.ISTRUZIONI_SCEGLI.format(elenco=elenco),
            # Parte da ogni messaggio dell'utente: conta sul suo limite, se no uno solo svuota la quota del server.
            messaggi_utenti=True, riusa=False, conta_utente=True,
        ))
        numero = ai_logica.leggi_scelta(testo, {r.id for r in approvate})
        return next((r for r in approvate if r.id == numero), None)

    @staticmethod
    async def _testi_utente(channel, user_id: int, limite: int = 20) -> list[str]:
        """I messaggi dell'utente e le risposte del modulo (campi del benvenuto) nel ticket."""
        testi: list[str] = []
        try:
            async for m in channel.history(limit=limite, oldest_first=True):
                if m.author.id == user_id and m.content:
                    testi.append(m.content)
                elif m.author.bot and m.embeds:
                    testi.extend(f.value for f in m.embeds[0].fields if f.value)
        except discord.HTTPException:
            return []
        return testi

    async def _ruolo_secondo_ai(self, channel, ticket) -> int | None:
        """Moderatore o amministratore secondo la richiesta; None se l'AI non decide (si chiama il supporto)."""
        testi = [t for t in await self._testi_utente(channel, ticket.user_id) if t]
        if not testi:
            return None
        esito = ai_logica.leggi_ruolo(await self._chiedi_ai(RichiestaAI(
            user_id=ticket.user_id, funzione="ticket_ruolo", tipo="giudizio",
            testo="\n".join(testi)[: ai_logica.MAX_CARATTERI_RICHIESTA],
            guild_id=ticket.guild_id, channel_id=channel.id, istruzioni=ai_logica.ISTRUZIONI_RUOLO,
            messaggi_utenti=True, riusa=False, conta_utente=False,
        )))
        if esito is None:
            return None
        role_id = await db.get_guild_setting(ticket.guild_id, SETTING_ADMIN_ROLE if esito == "admin" else SETTING_MOD_ROLE)
        guild = getattr(channel, "guild", None)
        return int(role_id) if role_id and guild is not None and guild.get_role(int(role_id)) is not None else None

    async def _testo_sollecito(self, channel, ticket) -> str:
        """AI-R-105: il sollecito nella lingua dell'utente; senza AI in italiano o inglese."""
        guild = getattr(channel, "guild", None)
        predefinita = str(getattr(guild, "preferred_locale", "") or "it")[:2]
        lingua = ai_logica.lingua_utente(await self._testi_utente(channel, ticket.user_id), predefinita)
        modello = ai_logica.SOLLECITO_LOCALE.get(lingua)
        if modello is None:
            originale = ai_logica.SOLLECITO_LOCALE["it"]
            modello = ai_logica.traduzione_valida(originale, await self._chiedi_ai(RichiestaAI(
                user_id=ticket.user_id, funzione="ticket_sollecito", tipo="traduzione", testo=originale,
                guild_id=ticket.guild_id, channel_id=channel.id,
                istruzioni=ai_logica.istruzioni_traduzione(lingua), lingua=lingua, conta_utente=False,
            ))) or ai_logica.sollecito_locale(lingua)
        return modello.replace("{utente}", f"<@{ticket.user_id}>")[:2000]

    async def _chiama_lo_staff(self, channel, ticket, panel: PannelloTicket, *, dopo_standard: bool = False) -> None:
        if not await ticket_repo.mark_escalation(channel.id):
            return
        guild = getattr(channel, "guild", None)
        scelto = panel.ruolo_escalation
        # Mai @everyone e mai un ruolo cancellato: in quel caso si chiamano i ruoli di supporto.
        if scelto and (scelto == ticket.guild_id or (guild is not None and guild.get_role(scelto) is None)):
            scelto = None
        if not scelto:
            # Nessun ruolo scelto dall'admin: l'AI dice se serve un moderatore o un amministratore.
            scelto = await self._ruolo_secondo_ai(channel, ticket)
        ruoli = [scelto] if scelto else (await _support_role_ids(ticket.guild_id))[:MENZIONI_MASSIME]
        ruoli = [r for r in ruoli if r != ticket.guild_id]
        menzioni = " ".join(f"<@&{r}>" for r in ruoli)
        chi = f"{menzioni} <@{ticket.user_id}>" if menzioni else f"<@{ticket.user_id}>"
        try:
            await channel.send(
                await testo_guild(
                    ticket.guild_id, "ticket_risp_chiama_pronta" if dopo_standard else "ticket_risp_chiama_nessuna", chi=chi
                ),
                allowed_mentions=discord.AllowedMentions(everyone=False, roles=[discord.Object(id=r) for r in ruoli], users=False),
            )
        except discord.HTTPException:
            logger.warning("Chiamata allo staff non inviata nel ticket %s", channel.id)

    async def handle_ticket_sollecito(self, guild_id: int, user_id: int, payload: dict) -> None:
        """Handler dello scheduler. Se solleva, lo scheduler riprova più tardi."""
        channel_id = payload["channel_id"]
        ticket = await ticket_repo.get_ticket_by_channel(channel_id)
        if (
            ticket is None
            or ticket.status != "open"
            or ticket.first_response_at is not None
            or ticket.standard_reply_id is not None
            or ticket.panel_id is None
        ):
            return
        panel = await ticket_form_repo.pannello_per_id(ticket.panel_id)
        if panel is None or not panel.sollecito_minuti:
            return
        channel = self.bot.get_channel(channel_id)
        if channel is None:
            try:
                channel = await self.bot.fetch_channel(channel_id)
            except discord.NotFound:
                return
        # Il segno «sollecitato» solo dopo aver raggiunto il canale: se la lettura fallisce, lo scheduler riprova.
        if not await ticket_repo.mark_sollecito(channel_id):
            return
        if ticket.utente_scritto_at is not None:
            # Ha già scritto e nessuna risposta pronta ha scattato: serve una persona.
            await self._chiama_lo_staff(channel, ticket, panel)
            return
        try:
            testo = await self._testo_sollecito(channel, ticket)
            await channel.send(
                testo,
                allowed_mentions=discord.AllowedMentions(everyone=False, roles=False, users=[discord.Object(id=ticket.user_id)]),
            )
        except discord.HTTPException:
            logger.warning("Sollecito non inviato nel ticket %s", channel_id)
            return
        self._dillo_a_voce(channel, ticket.guild_id, testo)

    # ---------------------------------------------------------------- comandi
    async def _pannello(self, interaction: discord.Interaction, nome: str) -> PannelloTicket | None:
        if interaction.guild is None:
            return None
        panel = await ticket_form_repo.pannello_per_nome(interaction.guild.id, nome.strip())
        if panel is None:
            await interaction.response.send_message(await testo_per(interaction, "opzioni_nessun_pannello_chiamato", v1=nome.strip()[:100]), ephemeral=True)
        return panel

    @comando_di_gruppo(
        "admin-ticket",
        nome="standard",
        descrizione="Risposte standard imparate dallo staff.",
        sottogruppo=SOTTOGRUPPI["admin-ticket risposte"],
    )
    @app_commands.describe(pannello="Il pannello", attive="Accese o spente")
    @app_commands.autocomplete(pannello=completa_pannelli)
    async def standard(
        self, interaction: discord.Interaction, pannello: app_commands.Range[str, 1, 50], attive: bool
    ) -> None:
        panel = await self._pannello(interaction, pannello)
        if panel is None:
            return
        await opzioni_pannello.imposta_standard_pannello(panel, attive)
        testo = await testo_per(
            interaction, "ticket_risp_standard_accese" if attive else "ticket_risp_standard_spente", nome=panel.name
        )
        await interaction.response.send_message(testo, ephemeral=True)

    @comando_di_gruppo(
        "admin-ticket",
        nome="sollecito",
        descrizione="Sollecito dopo N minuti senza staff (0 = spento).",
    )
    @app_commands.describe(
        pannello="Il pannello",
        minuti="Minuti di attesa (1-1440)",
        ruolo="Chi chiamare (predefinito: il supporto)",
    )
    @app_commands.autocomplete(pannello=completa_pannelli)
    async def sollecito(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, 50],
        minuti: app_commands.Range[int, 0, logica.MAX_MINUTI_SOLLECITO],
        ruolo: discord.Role | None = None,
    ) -> None:
        panel = await self._pannello(interaction, pannello)
        if panel is None:
            return
        try:
            valore = await opzioni_pannello.imposta_sollecito_pannello(panel, minuti, ruolo.id if ruolo else None, interaction.guild.id)
        except ErroreTesto as errore:
            await interaction.response.send_message(errore.testo(await lingua_interazione(interaction)), ephemeral=True)
            return
        if valore is None:
            testo = await testo_per(interaction, "ticket_risp_sollecito_spento", nome=panel.name)
        else:
            chi = ruolo.mention if ruolo else await testo_per(interaction, "ticket_opz_ruoli_supporto")
            testo = await testo_per(interaction, "ticket_risp_sollecito_acceso", nome=panel.name, valore=valore, chi=chi)
        await interaction.response.send_message(testo, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())

    @comando_di_gruppo(
        "admin-ticket",
        nome="elenco",
        descrizione="Elenca le risposte standard del server.",
        sottogruppo=SOTTOGRUPPI["admin-ticket risposte"],
    )
    @app_commands.describe(stato="Quali mostrare")
    @app_commands.choices(
        stato=[
            app_commands.Choice(name="approvate", value="approved"),
            app_commands.Choice(name="in attesa", value="proposed"),
        ]
    )
    async def lista(self, interaction: discord.Interaction, stato: app_commands.Choice[str] | None = None) -> None:
        if interaction.guild is None:
            return
        risposte = await ticket_standard_repo.elenca(interaction.guild.id, stato.value if stato else None, 25)
        if not risposte:
            await interaction.response.send_message(await testo_per(interaction, "risposte_nessuna_risposta_standard"), ephemeral=True)
            return
        righe = [
            f"`#{r.id}` {'✅' if r.status == 'approved' else '⏳'} {logica.taglia(r.title, 60)} · usata {r.use_count} volte"
            for r in risposte
        ]
        await interaction.response.send_message(logica.taglia("\n".join(righe), 1900), ephemeral=True)

    @comando_di_gruppo(
        "admin-ticket",
        nome="modifica",
        descrizione="Correggi una risposta standard.",
        sottogruppo=SOTTOGRUPPI["admin-ticket risposte"],
    )
    @app_commands.describe(numero="Numero della risposta")
    async def modifica(self, interaction: discord.Interaction, numero: app_commands.Range[int, 1, 2**31 - 1]) -> None:
        r = await ticket_standard_repo.per_id(numero)
        if r is None or interaction.guild is None or r.guild_id != interaction.guild.id:
            await interaction.response.send_message(await testo_per(interaction, "risposte_nessuna_risposta_con_questo_numero"), ephemeral=True)
            return
        await interaction.response.send_modal(ModuloRispostaStandard(r, await lingua_interazione(interaction)))

    @comando_di_gruppo(
        "admin-ticket",
        nome="articolo",
        descrizione="Base di conoscenza: nuovo articolo, correggilo o eliminalo.",
        sottogruppo=SOTTOGRUPPI["admin-ticket risposte"],
    )
    @app_commands.describe(numero="Articolo da correggere o eliminare (vuoto = nuovo)", elimina="Elimina l'articolo scelto")
    @app_commands.autocomplete(numero=completa_articoli)
    async def articolo(
        self,
        interaction: discord.Interaction,
        numero: app_commands.Range[int, 1, 2**31 - 1] | None = None,
        elimina: bool = False,
    ) -> None:
        if interaction.guild is None:
            return
        esistente = None
        if numero is not None:
            esistente = await ticket_gestione_repo.articolo(interaction.guild.id, numero)
            if esistente is None:
                await interaction.response.send_message(await testo_per(interaction, "tickets_articolo_non_trovato"), ephemeral=True)
                return
        if elimina:
            if esistente is None or not await ticket_gestione_repo.elimina_articolo(interaction.guild.id, esistente.id):
                await interaction.response.send_message(await testo_per(interaction, "tickets_articolo_non_trovato"), ephemeral=True)
                return
            await interaction.response.send_message(await testo_per(interaction, "tickets_articolo_eliminato", id=esistente.id), ephemeral=True)
            return
        titoli = (
            await testo_per(interaction, "tickets_articolo_modulo_titolo"),
            await testo_per(interaction, "tickets_articolo_campo_titolo"),
            await testo_per(interaction, "tickets_articolo_campo_testo"),
        )
        await interaction.response.send_modal(ModuloArticolo(esistente, titoli))

    @comando_di_gruppo(
        "admin-ticket",
        nome="elimina",
        descrizione="Elimina una risposta standard.",
        sottogruppo=SOTTOGRUPPI["admin-ticket risposte"],
    )
    @app_commands.describe(numero="Numero della risposta")
    async def elimina(self, interaction: discord.Interaction, numero: app_commands.Range[int, 1, 2**31 - 1]) -> None:
        if interaction.guild is None:
            return
        if await ticket_standard_repo.elimina(interaction.guild.id, numero):
            await interaction.response.send_message(await testo_per(interaction, "risposte_risposta_eliminata", numero=numero), ephemeral=True)
        else:
            await interaction.response.send_message(await testo_per(interaction, "risposte_nessuna_risposta_con_questo_numero"), ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    cog = RisposteStandardCog(bot)
    await bot.add_cog(cog)
    scheduler.register_handler(TICKET_SOLLECITO_ACTION_TYPE, cog.handle_ticket_sollecito)
    bot.add_dynamic_items(BottoneRispostaStandard)
