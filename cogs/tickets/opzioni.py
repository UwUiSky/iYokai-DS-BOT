"""
cogs/tickets/opzioni.py
=======================
Opzioni dei pannelli dei ticket e regole di apertura (catalogo #120): limiti, pausa,
orari, chi può aprire, nome e categorie del canale, avvisi, DM, permessi, squadra,
presa in carico, chiusura; lista nera, sospensione, staff reperibile; apertura da
comando (anche per conto di un utente o da un messaggio).
Comandi: `/admin-ticket-opzioni …` (admin), `/admin-ticket lista-nera`, `/admin-ticket sospendi` (admin),
`/ticket azzera-pausa`, `/ticket reperibile` (staff dei ticket), `/ticket apri`.
Le regole stanno in core/ticket_opzioni_logic.py; ogni opzione si salva da
ticket_opzioni_repo.imposta (D16).
Funzioni coperte: SPEC §13.14–§13.20
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands

from cogs.tickets.risposte import completa_pannelli
from cogs.tickets.tickets import (
    MODULE_TICKETS,
    SETTING_CATEGORY,
    ModuloTicket,
    _is_ticket_staff,
    _membro_staff,
    apri_da_comando,
)
from core import ticket_autoclose_worker as regole
from core import ticket_opzioni_logic as logica
from core import ticket_thread_logic as thread_logic
from core.command_access import Livello, richiedi
from core.command_groups import CogConGruppi, SOTTOGRUPPI, comando_di_gruppo
from core.database import db
from core.i18n import ErroreTesto, lingua_interazione, t, testo_errore, testo_per
from core.repositories.ticket_automazioni_repo import TroppeRegole as TroppeRegoleInattivita
from core.repositories.ticket_automazioni_repo import ticket_automazioni_repo
from core.repositories.ticket_form_repo import PannelloTicket, ticket_form_repo
from core.repositories.ticket_opzioni_repo import TroppeRegole, ticket_opzioni_repo
from core.role_safety import check_role_assignable
from core.ui_base import BaseView

logger = logging.getLogger("iyokai.tickets.opzioni")

MAX_ORE_SOSPENSIONE = 720
MAX_TESTO_COMANDO = logica.MAX_TESTO
NIENTE = discord.AllowedMentions.none()


async def completa_pannelli_pubblici(interaction: discord.Interaction, corrente: str):
    """Nomi dei pannelli per /ticket apri: li vede chiunque, come i bottoni dei pannelli."""
    if interaction.guild is None:
        return []
    pannelli = await ticket_form_repo.elenca_pannelli(interaction.guild.id)
    return [
        app_commands.Choice(name=p.name[:100], value=p.name[:100])
        for p in pannelli
        if corrente.strip().casefold() in p.name.casefold()
    ][:25]


def _ruoli_del_server(guild: discord.Guild, testo: str) -> tuple[int, ...]:
    """Gli ID di ruoli esistenti nel testo (mai @everyone). ValueError se uno non esiste."""
    ids = logica.leggi_ids(testo)
    mancanti = [i for i in ids if i == guild.id or guild.get_role(i) is None]
    if mancanti:
        raise ErroreTesto("ticket_opz_ruolo_inesistente", ruolo=mancanti[0])
    return ids


def _categorie_del_server(guild: discord.Guild, testo: str) -> tuple[int, ...]:
    ids = logica.leggi_ids(testo, massimo=5)
    for i in ids:
        if not isinstance(guild.get_channel(i), discord.CategoryChannel):
            raise ErroreTesto("ticket_opz_non_categoria", id=i)
    return ids


def embed_opzioni(panel: PannelloTicket, o: logica.Opzioni, lingua: str = "it") -> discord.Embed:
    embed = discord.Embed(title=t("ticket_opz_titolo_embed", lingua, nome=panel.name)[:256], color=discord.Color.blurple())
    for nome, valore in logica.riassunto(o, lingua):
        embed.add_field(name=nome, value=valore, inline=False)
    return embed


NOME_MENU_APRI = "Apri ticket"


class ScelteMenuApri(BaseView):
    """TKT-009: allo staff il menu offre anche di aggiungere al ticket l'autore del messaggio."""

    def __init__(self, cog, messaggio: discord.Message, etichette: tuple[str, str]) -> None:
        super().__init__(timeout=120)
        self._messaggio = messaggio
        for aggiungi, etichetta in zip((False, True), etichette):
            bottone = discord.ui.Button(
                label=etichetta[:80], style=discord.ButtonStyle.primary if aggiungi else discord.ButtonStyle.secondary
            )
            bottone.callback = self._crea_callback(cog, aggiungi)
            self.add_item(bottone)

    def _crea_callback(self, cog, aggiungi: bool):
        async def callback(interaction: discord.Interaction) -> None:
            await interaction.response.defer(ephemeral=True)
            await cog.apri_dal_messaggio(interaction, self._messaggio, aggiungi)

        return callback


class TicketOpzioniCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._menu_apri = app_commands.ContextMenu(name=NOME_MENU_APRI, callback=self.menu_apri_ticket)
        self._menu_apri.guild_only = True

    async def cog_load(self) -> None:
        await super().cog_load()
        self.bot.tree.add_command(self._menu_apri)

    async def cog_unload(self) -> None:
        self.bot.tree.remove_command(NOME_MENU_APRI, type=discord.AppCommandType.message)
        await super().cog_unload()

    # ---------------------------------------------------------------- TKT-009 tasto destro
    async def apri_dal_messaggio(self, interaction: discord.Interaction, messaggio: discord.Message, aggiungi_autore: bool) -> None:
        """Apre il ticket classico citando il messaggio (interazione già deferred)."""
        guild = interaction.guild
        category_id = await db.get_guild_setting(guild.id, SETTING_CATEGORY)
        category = guild.get_channel(category_id) if category_id else None
        if not isinstance(category, discord.CategoryChannel):
            await interaction.followup.send(await testo_per(interaction, "opzioni_manca_la_categoria_dei_ticket"), ephemeral=True)
            return
        await apri_da_comando(interaction, guild, category, None, link=messaggio.jump_url, aggiungi_autore=aggiungi_autore)

    async def menu_apri_ticket(self, interaction: discord.Interaction, message: discord.Message) -> None:
        guild = interaction.guild
        if guild is None or not await db.is_module_active_for_guild(guild.id, MODULE_TICKETS):
            await interaction.response.send_message(await testo_per(interaction, "opzioni_il_sistema_di_ticket_non"), ephemeral=True)
            return
        if message.guild is None or message.guild.id != guild.id:
            await interaction.response.send_message(await testo_per(interaction, "tickets_menu_apri_non_utilizzabile"), ephemeral=True)
            return
        utente = interaction.user
        puo_aggiungere = (
            isinstance(utente, discord.Member)
            and utente.guild_permissions.manage_messages
            and await _membro_staff(utente, guild.id, None)
        )
        if puo_aggiungere:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_menu_apri_staff"),
                view=ScelteMenuApri(self, message, (
                    await testo_per(interaction, "tickets_apri_semplice"),
                    await testo_per(interaction, "tickets_apri_con_autore"),
                )),
                ephemeral=True,
            )
            return
        await interaction.response.defer(ephemeral=True)
        await self.apri_dal_messaggio(interaction, message, False)

    # ---------------------------------------------------------------- aiuti
    @staticmethod
    async def _pannello(interaction: discord.Interaction, nome: str) -> PannelloTicket | None:
        if interaction.guild is None:
            await interaction.response.send_message(await testo_per(interaction, "ruolistrumen_questo_comando_funziona_solo_in"), ephemeral=True)
            return None
        panel = await ticket_form_repo.pannello_per_nome(interaction.guild.id, nome.strip())
        if panel is None:
            await interaction.response.send_message(
                await testo_per(interaction, "opzioni_nessun_pannello_chiamato", v1=nome.strip()[:100]), ephemeral=True, allowed_mentions=NIENTE
            )
        return panel

    async def _salva(self, interaction: discord.Interaction, pannello: str, prepara) -> None:
        """Legge il pannello, chiama `prepara(guild)` -> dict delle opzioni da cambiare, salva e mostra."""
        panel = await self._pannello(interaction, pannello)
        if panel is None:
            return
        try:
            valori = prepara(interaction.guild)
        except ValueError as errore:
            lingua = await lingua_interazione(interaction)
            await interaction.response.send_message(testo_errore(errore, lingua)[:2000], ephemeral=True, allowed_mentions=NIENTE)
            return
        opzioni = await ticket_opzioni_repo.imposta(panel.id, **valori)
        lingua = await lingua_interazione(interaction)
        testo = t("ticket_opz_salvate" if valori else "ticket_opz_nessuna_modifica", lingua)
        await interaction.response.send_message(
            testo, embed=embed_opzioni(panel, opzioni, lingua), ephemeral=True, allowed_mentions=NIENTE
        )

    # ================================================================ /admin-ticket-opzioni …
    @comando_di_gruppo("admin-ticket-opzioni", nome="limiti", descrizione="Tetto di ticket aperti, pausa e ruoli esenti.")
    @richiedi(Livello.ADMIN)
    @app_commands.describe(
        pannello="Il pannello",
        massimo="Ticket aperti nel pannello (0 = senza tetto)",
        pausa_minuti="Minuti tra due aperture dello stesso utente (0 = nessuna)",
        esenti="Ruoli che saltano limiti, orari e sospensione (o «nessuno»)",
        riserva="Canali vuoti già pronti per aprire i ticket subito (0-5, 0 = nessuno)",
    )
    @app_commands.autocomplete(pannello=completa_pannelli)
    async def limiti(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, 50],
        massimo: app_commands.Range[int, 0, logica.MAX_APERTI_PANNELLO] | None = None,
        pausa_minuti: app_commands.Range[int, 0, logica.MAX_PAUSA_SECONDI // 60] | None = None,
        esenti: app_commands.Range[str, 1, 500] | None = None,
        riserva: app_commands.Range[int, 0, regole.MAX_RISERVA] | None = None,
    ) -> None:
        def prepara(guild):
            valori = {}
            if riserva is not None:
                valori["riserva_canali"] = riserva
            if massimo is not None:
                valori["max_aperti"] = massimo or None
            if pausa_minuti is not None:
                valori["pausa_secondi"] = pausa_minuti * 60
            if esenti is not None:
                valori["ruoli_esenti"] = _ruoli_del_server(guild, esenti)
            return valori

        await self._salva(interaction, pannello, prepara)

    @comando_di_gruppo("admin-ticket-opzioni", nome="orari", descrizione="Orari di apertura e cosa succede fuori orario.")
    @richiedi(Livello.ADMIN)
    @app_commands.describe(
        pannello="Il pannello",
        orari="Es. «lun-ven 09:00-18:00; sab 10:00-12:00» (o «nessuno»)",
        fuso="Fuso orario, es. Europe/Rome",
        messaggio="Cosa leggere fuori orario (o «nessuno»)",
        apri_lo_stesso="Fuori orario il ticket si apre con un avviso",
    )
    @app_commands.autocomplete(pannello=completa_pannelli)
    async def orari(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, 50],
        orari: app_commands.Range[str, 1, 300] | None = None,
        fuso: app_commands.Range[str, 1, 50] | None = None,
        messaggio: app_commands.Range[str, 1, MAX_TESTO_COMANDO] | None = None,
        apri_lo_stesso: bool | None = None,
    ) -> None:
        def prepara(guild):
            valori = {}
            if orari is not None:
                spento = orari.strip().lower() == "nessuno"
                if not spento:
                    logica.leggi_orari(orari)
                valori["orari"] = None if spento else orari.strip()
            if fuso is not None:
                logica.fuso_valido(fuso.strip())
                valori["fuso"] = fuso.strip()
            if messaggio is not None:
                valori["fuori_orario_testo"] = logica.controlla_testo(messaggio)
            if apri_lo_stesso is not None:
                valori["fuori_orario_apri"] = apri_lo_stesso
            return valori

        await self._salva(interaction, pannello, prepara)

    @comando_di_gruppo("admin-ticket-opzioni", nome="accesso", descrizione="Chi può aprire: regole per ruolo, lette dall'alto.")
    @richiedi(Livello.ADMIN)
    @app_commands.describe(
        pannello="Il pannello", ruolo="Il ruolo", regola="Permetti, nega o togli la regola",
        solo_admin="Il ticket nasce visibile solo agli admin dei ticket",
    )
    @app_commands.choices(
        regola=[app_commands.Choice(name=n, value=n) for n in ("permetti", "nega", "togli")]
    )
    @app_commands.autocomplete(pannello=completa_pannelli)
    async def accesso(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, 50],
        ruolo: discord.Role | None = None,
        regola: app_commands.Choice[str] | None = None,
        solo_admin: bool | None = None,
    ) -> None:
        panel = await self._pannello(interaction, pannello)
        if panel is None:
            return
        if solo_admin is not None:
            await ticket_opzioni_repo.imposta(panel.id, solo_admin=solo_admin)
        if ruolo is None or regola is None:
            if solo_admin is None:
                await interaction.response.send_message(await testo_per(interaction, "opzioni_accesso_niente_da_fare"), ephemeral=True)
            else:
                await interaction.response.send_message(
                    await testo_per(interaction, "opzioni_solo_admin_impostato", valore=await testo_per(interaction, "opzioni_solo_admin_si" if solo_admin else "opzioni_solo_admin_no")), ephemeral=True
                )
            return
        permetti = {"permetti": True, "nega": False}.get(regola.value)
        try:
            regole = await ticket_opzioni_repo.imposta_regola(panel.id, ruolo.id, permetti)
        except TroppeRegole:
            await interaction.response.send_message(
                await testo_per(interaction, "opzioni_il_pannello_ha_gia_regole", v1=logica.MAX_REGOLE_ACCESSO), ephemeral=True
            )
            return
        righe = [
            f"{i + 1}. <@&{rid}> → " + await testo_per(interaction, "opzioni_permetti" if p else "opzioni_nega")
            for i, (rid, p) in enumerate(regole)
        ]
        await interaction.response.send_message(
            await testo_per(interaction, "opzioni_regole_di_accesso_la_prima", regole="\n".join(righe) or await testo_per(interaction, "opzioni_nessuna")),
            ephemeral=True,
            allowed_mentions=NIENTE,
        )

    @comando_di_gruppo("admin-ticket-opzioni", nome="canale", descrizione="Nome del canale, categorie di riserva e ticket come thread privati.")
    @richiedi(Livello.ADMIN)
    @app_commands.describe(
        pannello="Il pannello",
        nome="Modello: {numero} {num} {utente} {nickname} (o «nessuno»)",
        riserva="Fino a 5 categorie se la principale è piena (o «nessuno»)",
        thread="Apri i ticket come thread privati (serve il canale dei thread)",
        canale_thread="Canale dove nascono i thread privati dei ticket",
        canale_avvisi="Canale degli avvisi con il bottone «Entra» per lo staff",
    )
    @app_commands.autocomplete(pannello=completa_pannelli)
    async def canale(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, 50],
        nome: app_commands.Range[str, 1, logica.MAX_NOME_CANALE] | None = None,
        riserva: app_commands.Range[str, 1, 300] | None = None,
        thread: bool | None = None,
        canale_thread: discord.TextChannel | None = None,
        canale_avvisi: discord.TextChannel | None = None,
    ) -> None:
        padre_salvato = None
        if thread and canale_thread is None and interaction.guild is not None:
            panel = await ticket_form_repo.pannello_per_nome(interaction.guild.id, pannello.strip())
            padre_salvato = (await ticket_opzioni_repo.opzioni(panel.id)).canale_padre_id if panel else None

        def prepara(guild):
            thread_logic.controlla_thread(thread, canale_thread.id if canale_thread else padre_salvato)
            valori = {}
            if thread is not None:
                valori["tipo"] = "thread" if thread else "canale"
            if canale_thread is not None:
                valori["canale_padre_id"] = canale_thread.id
            if canale_avvisi is not None:
                valori["canale_avvisi_id"] = canale_avvisi.id
            if nome is not None:
                spento = nome.strip().lower() == "nessuno"
                valori["nome_modello"] = None if spento else logica.controlla_modello_nome(nome)
            if riserva is not None:
                valori["categorie_riserva"] = _categorie_del_server(guild, riserva)
            return valori

        await self._salva(interaction, pannello, prepara)

    @comando_di_gruppo("admin-ticket-opzioni", nome="avvisi", descrizione="Chi avvisare all'apertura e primo messaggio fissato.")
    @richiedi(Livello.ADMIN)
    @app_commands.describe(
        pannello="Il pannello",
        ruoli="Ruoli da chiamare (o «nessuno»)",
        here="Chiama anche @here",
        cancella="Cancella il ping subito dopo",
        fissa="Fissa il primo messaggio del ticket",
    )
    @app_commands.autocomplete(pannello=completa_pannelli)
    async def avvisi(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, 50],
        ruoli: app_commands.Range[str, 1, 500] | None = None,
        here: bool | None = None,
        cancella: bool | None = None,
        fissa: bool | None = None,
    ) -> None:
        def prepara(guild):
            valori = {}
            if ruoli is not None:
                valori["ping_ruoli"] = _ruoli_del_server(guild, ruoli)
            for chiave, valore in (("ping_here", here), ("ping_cancella", cancella), ("fissa_primo", fissa)):
                if valore is not None:
                    valori[chiave] = valore
            return valori

        await self._salva(interaction, pannello, prepara)

    @comando_di_gruppo("admin-ticket-opzioni", nome="messaggi", descrizione="DM all'utente e testi di presa e rilascio.")
    @richiedi(Livello.ADMIN)
    @app_commands.describe(
        pannello="Il pannello",
        dm_apertura="DM all'apertura: {utente} {server} {numero} (o «nessuno»)",
        dm_chiusura="DM alla chiusura (o «nessuno»)",
        presa="Testo alla presa in carico, anche {staff} (o «nessuno»)",
        rilascio="Testo al rilascio (o «nessuno»)",
        transcript_dm="Manda il transcript in DM all'utente",
    )
    @app_commands.autocomplete(pannello=completa_pannelli)
    async def messaggi(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, 50],
        dm_apertura: app_commands.Range[str, 1, MAX_TESTO_COMANDO] | None = None,
        dm_chiusura: app_commands.Range[str, 1, MAX_TESTO_COMANDO] | None = None,
        presa: app_commands.Range[str, 1, MAX_TESTO_COMANDO] | None = None,
        rilascio: app_commands.Range[str, 1, MAX_TESTO_COMANDO] | None = None,
        transcript_dm: bool | None = None,
    ) -> None:
        def prepara(guild):
            valori = {}
            for chiave, testo in (
                ("dm_apertura", dm_apertura), ("dm_chiusura", dm_chiusura),
                ("testo_presa", presa), ("testo_rilascio", rilascio),
            ):
                if testo is not None:
                    valori[chiave] = logica.controlla_testo(testo)
            if transcript_dm is not None:
                valori["transcript_dm"] = transcript_dm
            return valori

        await self._salva(interaction, pannello, prepara)

    @comando_di_gruppo("admin-ticket-opzioni", nome="permessi", descrizione="Permessi dell'utente, osservatori, ruoli durante, squadra.")
    @richiedi(Livello.ADMIN)
    @app_commands.describe(
        pannello="Il pannello",
        togli="Tolti all'utente: allegati, link, reazioni, emoji, vocali (o «nessuno»)",
        osservatori="Ruoli che vedono e non scrivono (o «nessuno»)",
        durante="Ruoli dati all'utente finché il ticket è aperto (o «nessuno»)",
        squadra="Staff di questo pannello al posto del supporto (o «nessuno»)",
    )
    @app_commands.autocomplete(pannello=completa_pannelli)
    async def permessi(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, 50],
        togli: app_commands.Range[str, 1, 100] | None = None,
        osservatori: app_commands.Range[str, 1, 500] | None = None,
        durante: app_commands.Range[str, 1, 500] | None = None,
        squadra: app_commands.Range[str, 1, 500] | None = None,
    ) -> None:
        def prepara(guild):
            valori = {}
            if togli is not None:
                valori["permessi_negati"] = logica.leggi_permessi_negati(togli)
            for chiave, testo in (("ruoli_osservatori", osservatori), ("ruoli_durante", durante), ("ruoli_staff", squadra)):
                if testo is not None:
                    valori[chiave] = _ruoli_del_server(guild, testo)
            if durante is not None:
                # Chi apre un ticket prende questi ruoli da solo: stesse regole dei ruoli auto-assegnabili.
                for r in valori["ruoli_durante"]:
                    motivo = check_role_assignable(guild, guild.get_role(r), interaction.user, self_service=True)
                    if motivo:
                        raise ValueError(f"<@&{r}>: {motivo}")
            return valori

        await self._salva(interaction, pannello, prepara)

    @comando_di_gruppo("admin-ticket-opzioni", nome="presa", descrizione="Presa in carico: categoria, esclusiva, assegnazione automatica.")
    @richiedi(Livello.ADMIN)
    @app_commands.describe(
        pannello="Il pannello",
        categoria="Dove spostare i ticket presi in carico",
        togli_categoria="Non spostarli più",
        esclusiva="Dopo la presa gli altri dello staff…",
        automatica="Il primo dello staff che risponde lo prende in carico",
    )
    @app_commands.choices(
        esclusiva=[
            app_commands.Choice(name="scrivono e vedono", value="no"),
            app_commands.Choice(name="vedono ma non scrivono", value="scrivere"),
            app_commands.Choice(name="non vedono", value="vedere"),
        ]
    )
    @app_commands.autocomplete(pannello=completa_pannelli)
    async def presa(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, 50],
        categoria: discord.CategoryChannel | None = None,
        togli_categoria: bool | None = None,
        esclusiva: app_commands.Choice[str] | None = None,
        automatica: bool | None = None,
    ) -> None:
        def prepara(guild):
            valori = {}
            if categoria is not None:
                valori["categoria_presi"] = categoria.id
            if togli_categoria:
                valori["categoria_presi"] = None
            if esclusiva is not None:
                valori["claim_esclusivo"] = esclusiva.value
            if automatica is not None:
                valori["assegna_auto"] = automatica
            return valori

        await self._salva(interaction, pannello, prepara)

    @comando_di_gruppo("admin-ticket-opzioni", nome="chiusura", descrizione="Conferma, chiusura in due passi, chiusi, nomi.")
    @richiedi(Livello.ADMIN)
    @app_commands.describe(
        pannello="Il pannello",
        conferma="Chiedi conferma prima di chiudere",
        utente_chiude="Chi ha aperto il ticket può chiuderlo",
        due_passi="Chiudere non elimina il canale: resta chiuso con Riapri, Elimina e Transcript",
        elimina_dopo_ore="Con i due passi: elimina il canale chiuso dopo N ore (0 = mai)",
        categoria_chiusi="Con i due passi: sposta qui i ticket chiusi",
        senza_categoria_chiusi="Non spostare più i ticket chiusi",
        nome_chiuso="Prefisso del nome del canale quando si chiude (o «nessuno»)",
        nome_preso="Prefisso del nome del canale quando lo staff lo prende (o «nessuno»)",
        formato="Formato del transcript: testo, html o entrambi",
        allegati_zip="Aggiungi uno ZIP con le immagini controllate (mai gli originali)",
    )
    @app_commands.choices(formato=[app_commands.Choice(name=n, value=n) for n in ("testo", "html", "entrambi")])
    @app_commands.autocomplete(pannello=completa_pannelli)
    async def chiusura(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, 50],
        conferma: bool | None = None,
        utente_chiude: bool | None = None,
        due_passi: bool | None = None,
        elimina_dopo_ore: app_commands.Range[int, 0, 720] | None = None,
        categoria_chiusi: discord.CategoryChannel | None = None,
        senza_categoria_chiusi: bool = False,
        nome_chiuso: app_commands.Range[str, 1, logica.PREFISSO_MAX] | None = None,
        nome_preso: app_commands.Range[str, 1, logica.PREFISSO_MAX] | None = None,
        formato: app_commands.Choice[str] | None = None,
        allegati_zip: bool | None = None,
    ) -> None:
        def prepara(guild):
            valori = {}
            if formato is not None:
                valori["transcript_formato"] = formato.value
            if allegati_zip is not None:
                valori["allegati_zip"] = allegati_zip
            if conferma is not None:
                valori["conferma_chiusura"] = conferma
            if utente_chiude is not None:
                valori["utente_chiude"] = utente_chiude
            if due_passi is not None:
                valori["chiusura_due_passi"] = due_passi
            if elimina_dopo_ore is not None:
                valori["elimina_dopo_ore"] = elimina_dopo_ore
            if categoria_chiusi is not None and senza_categoria_chiusi:
                raise ErroreTesto("ticket_opz_chiusi_doppia")
            if categoria_chiusi is not None:
                valori["categoria_chiusi"] = categoria_chiusi.id
            elif senza_categoria_chiusi:
                valori["categoria_chiusi"] = None
            for chiave, scelto in (("prefisso_chiuso", nome_chiuso), ("prefisso_preso", nome_preso)):
                if scelto is not None:
                    pulito = scelto.strip()
                    if pulito.lower() == "nessuno":
                        valori[chiave] = None
                    elif logica.prefisso_valido(pulito):
                        valori[chiave] = pulito
                    else:
                        raise ErroreTesto("ticket_opz_prefisso")
            return valori

        await self._salva(interaction, pannello, prepara)

    @comando_di_gruppo("admin-ticket-opzioni", nome="attesa", descrizione="Sposta in una categoria i ticket che aspettano l'utente.")
    @richiedi(Livello.ADMIN)
    @app_commands.describe(
        pannello="Il pannello",
        categoria="Categoria «in attesa dell'utente»",
        dopo_minuti="Minuti dalla risposta dello staff (0 = spento)",
    )
    @app_commands.autocomplete(pannello=completa_pannelli)
    async def attesa(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, 50],
        categoria: discord.CategoryChannel | None = None,
        dopo_minuti: app_commands.Range[int, 0, regole.MAX_MINUTI] | None = None,
    ) -> None:
        def prepara(guild):
            valori = {}
            if categoria is not None:
                valori["attesa_categoria_id"] = categoria.id
            if dopo_minuti is not None:
                valori["attesa_minuti"] = dopo_minuti
            return valori

        await self._salva(interaction, pannello, prepara)

    @comando_di_gruppo("admin-ticket-opzioni", nome="regole", descrizione="Regole: se nessuno scrive da N minuti, chiudi, elimina o scrivi.")
    @richiedi(Livello.ADMIN)
    @app_commands.describe(
        pannello="Il pannello",
        operazione="Aggiungi una regola, toglila o guarda l'elenco",
        chi="Chi non scrive: utente, staff o chiunque",
        minuti="Minuti senza messaggi (da 5)",
        azione="Cosa fare: chiudi, elimina o messaggio",
        testo="Il messaggio da scrivere ({utente} = chi ha aperto il ticket)",
        ripeti="Ripeti il messaggio ogni N minuti (al massimo 3 volte senza risposta)",
        numero="Numero della regola da togliere (lo trovi nell'elenco)",
    )
    @app_commands.choices(
        operazione=[app_commands.Choice(name=n, value=n) for n in ("aggiungi", "togli", "elenco")],
        chi=[app_commands.Choice(name=n, value=n) for n in regole.CHI],
        azione=[app_commands.Choice(name=n, value=n) for n in regole.AZIONI],
    )
    @app_commands.autocomplete(pannello=completa_pannelli)
    async def regole_inattivita(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, 50],
        operazione: app_commands.Choice[str],
        chi: app_commands.Choice[str] | None = None,
        minuti: app_commands.Range[int, regole.MIN_MINUTI, regole.MAX_MINUTI] | None = None,
        azione: app_commands.Choice[str] | None = None,
        testo: app_commands.Range[str, 1, regole.MAX_TESTO_REGOLA] | None = None,
        ripeti: bool = False,
        numero: app_commands.Range[int, 1, 2_000_000_000] | None = None,
    ) -> None:
        panel = await self._pannello(interaction, pannello)
        if panel is None:
            return
        if operazione.value == "aggiungi":
            if chi is None or minuti is None or azione is None:
                await interaction.response.send_message(await testo_per(interaction, "opzioni_per_aggiungere_servono_chi_minuti"), ephemeral=True)
                return
            try:
                dati = regole.regola_valida(chi.value, minuti, azione.value, testo, ripeti)
                nuova = await ticket_automazioni_repo.aggiungi_regola(panel.id, *dati)
            except regole.ErroreRegola as errore:
                await interaction.response.send_message(errore.testo(await lingua_interazione(interaction)), ephemeral=True)
                return
            except TroppeRegoleInattivita:
                await interaction.response.send_message(
                    await testo_per(interaction, "opzioni_un_pannello_puo_avere_al", massimo=regole.MAX_REGOLE_PANNELLO), ephemeral=True
                )
                return
            await interaction.response.send_message(await testo_per(interaction, "opzioni_regola_aggiunta", id=nuova.id), ephemeral=True)
            return
        if operazione.value == "togli":
            if numero is None:
                await interaction.response.send_message(await testo_per(interaction, "opzioni_per_togliere_serve_il_numero"), ephemeral=True)
                return
            tolta = await ticket_automazioni_repo.togli_regola(panel.id, numero)
            await interaction.response.send_message(
                await testo_per(interaction, "opzioni_regola_tolta", numero=numero) if tolta else await testo_per(interaction, "opzioni_nessuna_regola_con_questo_numero"), ephemeral=True
            )
            return
        elenco = await ticket_automazioni_repo.regole(panel.id)
        lingua = await lingua_interazione(interaction)
        righe = [
            t("ticket_opz_regola_riga", lingua, id=r.id, chi=r.chi, minuti=r.minuti, azione=r.azione)
            + (f" «{r.testo[:60]}»" if r.testo else "") + (t("ticket_opz_regola_ripetuta", lingua) if r.ripeti else "")
            for r in elenco
        ]
        await interaction.response.send_message(
            ("\n".join(righe) or t("ticket_opz_nessuna_regola", lingua))[:2000], ephemeral=True, allowed_mentions=NIENTE
        )

    @comando_di_gruppo("admin-ticket-opzioni", nome="mostra", descrizione="Tutte le opzioni di un pannello.")
    @richiedi(Livello.ADMIN)
    @app_commands.describe(pannello="Il pannello")
    @app_commands.autocomplete(pannello=completa_pannelli)
    async def mostra(self, interaction: discord.Interaction, pannello: app_commands.Range[str, 1, 50]) -> None:
        await self._salva(interaction, pannello, lambda guild: {})

    # ================================================================ regole del server
    @comando_di_gruppo("admin-ticket", nome="lista-nera", descrizione="Utenti e ruoli che non possono aprire ticket.")
    @richiedi(Livello.ADMIN)
    @app_commands.describe(
        azione="Aggiungi, togli o mostra",
        utente="L'utente (anche uscito: scrivi il suo ID)",
        ruolo="Oppure un ruolo",
        motivo="Perché (facoltativo)",
    )
    @app_commands.choices(azione=[app_commands.Choice(name=n, value=n) for n in ("aggiungi", "togli", "mostra")])
    async def lista_nera(
        self,
        interaction: discord.Interaction,
        azione: app_commands.Choice[str],
        utente: discord.User | None = None,
        ruolo: discord.Role | None = None,
        motivo: app_commands.Range[str, 1, 200] | None = None,
    ) -> None:
        guild = interaction.guild
        if azione.value == "mostra":
            righe = [
                f"{'<@&' if is_role else '<@'}{tid}> {('— ' + m) if m else ''}"
                for tid, is_role, m in await ticket_opzioni_repo.lista_nera(guild.id)
            ]
            await interaction.response.send_message(
                t("ticket_opz_lista_nera_elenco", await lingua_interazione(interaction), elenco="\n".join(righe))[:2000] if righe else await testo_per(interaction, "opzioni_la_lista_nera_vuota"),
                ephemeral=True, allowed_mentions=NIENTE,
            )
            return
        if (utente is None) == (ruolo is None) or (ruolo is not None and ruolo.id == guild.id):
            await interaction.response.send_message(await testo_per(interaction, "opzioni_scegli_un_utente_oppure_un"), ephemeral=True)
            return
        bersaglio = utente or ruolo
        if azione.value == "togli":
            tolto = await ticket_opzioni_repo.sblocca(guild.id, bersaglio.id)
            testo = await testo_per(interaction, "ticket_opz_sbloccato" if tolto else "ticket_opz_non_in_lista", mention=bersaglio.mention)
        else:
            if utente is not None and (utente.id == interaction.user.id or utente.bot):
                await interaction.response.send_message(await testo_per(interaction, "opzioni_non_puoi_mettere_in_lista"), ephemeral=True)
                return
            try:
                await ticket_opzioni_repo.blocca(guild.id, bersaglio.id, ruolo is not None, motivo, interaction.user.id)
            except TroppeRegole:
                await interaction.response.send_message(
                    await testo_per(interaction, "opzioni_la_lista_nera_ha_gia", v1=logica.MAX_LISTA_NERA), ephemeral=True
                )
                return
            testo = await testo_per(interaction, "ticket_opz_bloccato", mention=bersaglio.mention)
        await interaction.response.send_message(testo, ephemeral=True, allowed_mentions=NIENTE)

    @comando_di_gruppo("admin-ticket", nome="sospendi", descrizione="Sospendi l'apertura dei ticket (senza motivo: riprendi).")
    @richiedi(Livello.ADMIN)
    @app_commands.describe(motivo="Il motivo mostrato a chi prova ad aprire", ore="Per quante ore (vuoto = finché non riprendi)")
    async def sospendi(
        self,
        interaction: discord.Interaction,
        motivo: app_commands.Range[str, 1, 300] | None = None,
        ore: app_commands.Range[int, 1, MAX_ORE_SOSPENSIONE] | None = None,
    ) -> None:
        guild = interaction.guild
        if motivo is None:
            ripreso = await ticket_opzioni_repo.riprendi(guild.id)
            await interaction.response.send_message(
                await testo_per(interaction, "opzioni_apertura_dei_ticket_ripresa") if ripreso else await testo_per(interaction, "opzioni_apertura_dei_ticket_non_era"), ephemeral=True
            )
            return
        fino = datetime.now(timezone.utc) + timedelta(hours=ore) if ore else None
        await ticket_opzioni_repo.sospendi(guild.id, motivo, fino, interaction.user.id)
        quando = (
            await testo_per(interaction, "opzioni_fino_al", data=int(fino.timestamp())) if fino
            else await testo_per(interaction, "opzioni_finche_non_usi")
        )
        await interaction.response.send_message(
            await testo_per(interaction, "opzioni_apertura_dei_ticket_sospesa_i", quando=quando), ephemeral=True
        )

    @comando_di_gruppo("ticket", nome="azzera-pausa", descrizione="Togli la pausa tra due ticket a un utente.")
    @app_commands.describe(utente="L'utente")
    async def azzera_pausa(self, interaction: discord.Interaction, utente: discord.Member) -> None:
        if not await _is_ticket_staff(interaction):
            await interaction.response.send_message(await testo_per(interaction, "opzioni_solo_lo_staff_dei_ticket"), ephemeral=True)
            return
        await ticket_opzioni_repo.azzera_pausa(interaction.guild.id, utente.id)
        await interaction.response.send_message(
            await testo_per(interaction, "opzioni_puo_aprire_subito_un_altro", mention=utente.mention), ephemeral=True, allowed_mentions=NIENTE
        )

    @comando_di_gruppo("ticket", nome="reperibile", descrizione="Entra o esci dallo staff avvisato a ogni nuovo ticket.")
    async def reperibile(self, interaction: discord.Interaction) -> None:
        if not await _is_ticket_staff(interaction):
            await interaction.response.send_message(await testo_per(interaction, "opzioni_solo_lo_staff_dei_ticket"), ephemeral=True)
            return
        esito = await ticket_opzioni_repo.cambia_reperibile(interaction.guild.id, interaction.user.id)
        testo = await testo_per(
            interaction,
            {True: "ticket_opz_reperibile_si", False: "ticket_opz_reperibile_no", None: "ticket_opz_reperibile_tetto"}[esito],
            massimo=logica.MAX_REPERIBILI,
        )
        await interaction.response.send_message(testo, ephemeral=True)

    # ================================================================ apertura da comando
    @comando_di_gruppo("ticket", nome="apri", descrizione="Apri un ticket (lo staff anche per un utente o da un messaggio).")
    @app_commands.describe(
        pannello="Il pannello (vuoto = ticket classico)",
        motivo="Di cosa hai bisogno",
        utente="Solo staff: apri il ticket per questo utente",
        messaggio="Link di un messaggio da citare nel ticket",
        aggiungi_autore="Solo staff: aggiungi al ticket l'autore del messaggio",
    )
    @app_commands.autocomplete(pannello=completa_pannelli_pubblici)
    async def apri(
        self,
        interaction: discord.Interaction,
        pannello: app_commands.Range[str, 1, 50] | None = None,
        motivo: app_commands.Range[str, 1, 512] | None = None,
        utente: discord.Member | None = None,
        messaggio: app_commands.Range[str, 1, 200] | None = None,
        aggiungi_autore: bool = False,
    ) -> None:
        guild = interaction.guild
        if guild is None or not await db.is_module_active_for_guild(guild.id, MODULE_TICKETS):
            await interaction.response.send_message(await testo_per(interaction, "opzioni_il_sistema_di_ticket_non"), ephemeral=True)
            return
        panel = None
        if pannello is not None:
            panel = await self._pannello(interaction, pannello)
            if panel is None:
                return
            category = guild.get_channel(panel.category_id)
        else:
            category_id = await db.get_guild_setting(guild.id, SETTING_CATEGORY)
            category = guild.get_channel(category_id) if category_id else None
        if not isinstance(category, discord.CategoryChannel):
            await interaction.response.send_message(
                await testo_per(interaction, "opzioni_manca_la_categoria_dei_ticket"), ephemeral=True
            )
            return
        staff = await _membro_staff(interaction.user, guild.id, panel.id if panel else None)
        if (utente is not None or aggiungi_autore) and not staff:
            await interaction.response.send_message(
                await testo_per(interaction, "opzioni_solo_lo_staff_dei_ticket_2"),
                ephemeral=True,
            )
            return
        if utente is not None and utente.bot:
            await interaction.response.send_message(await testo_per(interaction, "opzioni_non_si_apre_un_ticket"), ephemeral=True)
            return
        dati = {
            "motivo": motivo,
            "link": messaggio,
            "utente": utente if utente is not None and utente.id != interaction.user.id else None,
            "aggiungi_autore": aggiungi_autore,
        }
        if panel is not None and dati["utente"] is None:
            domande = await ticket_form_repo.elenca_domande(panel.id)
            if domande:
                # La finestra deve essere la prima risposta: motivo e messaggio la seguono.
                await interaction.response.send_modal(ModuloTicket(panel, domande, comando=dati))
                return
        await interaction.response.defer(ephemeral=True)
        await apri_da_comando(interaction, guild, category, panel, **dati)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(TicketOpzioniCog(bot))
