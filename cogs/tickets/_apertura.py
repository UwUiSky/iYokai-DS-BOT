"""
cogs/tickets/_apertura.py
=========================
Come si apre un ticket: pannelli, menu dei motivi, moduli, comando e menu sul messaggio.
Funzioni coperte: SPEC §13.2
"""

# NF-13 (#84): pannelli multipli con modulo di domande, chiusura automatica
# per inattività (scheduler, azione `ticket_autoclose`) e voto a stelle in DM.
# Le regole pure stanno in core/ticket/ticket_form_logic.py, i dati in
# core/repositories/ticket_form_repo.py. I bottoni dei pannelli e del voto sono
# DynamicItem: rispondono anche dopo un riavvio (bot.add_dynamic_items in setup).

from __future__ import annotations

import discord

from core.database import db
from core.i18n import lingua_interazione, t, testo_per
from core import ticket_integrazioni_logic
from core import ticket_integrazioni_servizio as integrazioni_servizio
from core.repositories.ticket_form_repo import (
    DomandaModulo,
    PannelloTicket,
    ticket_form_repo,
)
from core import ticket_form_logic as form
from core import ticket_opzioni_logic as opz_logic
from core.repositories.ticket_repo import ticket_repo
from core.ticket_logic import (
    MAX_TICKET_CATEGORIES,
    looks_like_emoji,
    truncate_label,
)
from core.ui_base import BaseModal, BaseView, _rispondi_con_errore, _utente_o_server_in_blacklist
from cogs.tickets._comune import (
    MODULE_TICKETS,
    SETTING_CATEGORY,
    _limite_per_utente,
    _messaggio_limite,
    esito_apertura,
    logger,
)
from cogs.tickets._creazione import _open_ticket_channel

# custom_id fisso: è quello che permette a discord.py di rilegare
# un click su un bottone di un messaggio VECCHIO (creato prima
# dell'ultimo riavvio del bot) alla view registrata come persistente
# in setup() — vedi bot.add_view() in fondo al file.
OPEN_TICKET_CUSTOM_ID = "iyokai_ticket_open"


def _category_options(categorie, with_emoji: bool = True) -> list[discord.SelectOption]:
    """
    Le opzioni del menu delle categorie, sempre dentro i limiti di
    Discord (LIM-6) anche con dati salvati prima dei controlli di
    /admin-ticket categoria aggiungi: al massimo 25, etichetta tagliata a 100,
    emoji solo se sembra valida, voci senza nome saltate. Il valore è
    l'id della riga (corto e unico), non l'etichetta.
    """
    opzioni: list[discord.SelectOption] = []
    for categoria in categorie:
        if not categoria.label.strip():
            continue
        emoji = None
        if with_emoji and categoria.emoji and looks_like_emoji(categoria.emoji):
            emoji = categoria.emoji
        opzioni.append(
            discord.SelectOption(
                label=truncate_label(categoria.label), value=str(categoria.id), emoji=emoji,
                description=(getattr(categoria, "descrizione", None) or "").strip()[: form.MAX_DESCRIZIONE_VOCE] or None,
            )
        )
    return opzioni[:MAX_TICKET_CATEGORIES]


class TicketCategorySelectView(BaseView):
    """
    SPEC.md §13.2: select menu tra più categorie di ticket, mostrato
    invece del bottone unico quando il server ne ha configurato
    almeno una. NON persistente: vive solo per la durata
    dell'interazione ephemeral che la mostra, non deve sopravvivere
    a un riavvio del bot (a differenza di TicketPanelView, che è il
    pannello pubblico sempre visibile).
    """

    def __init__(self, guild: discord.Guild, categorie, with_emoji: bool = True, lingua: str = "it") -> None:
        super().__init__(timeout=180)
        self._guild = guild
        select = discord.ui.Select(
            placeholder=t("tickets_scegli_una_categoria", lingua),
            options=_category_options(categorie, with_emoji),
        )
        select.callback = self._on_select
        self.add_item(select)

    async def _on_select(self, interaction: discord.Interaction) -> None:
        select = self.children[0]
        id_scelto = select.values[0]
        categorie = await ticket_repo.list_categories(self._guild.id)
        scelta = next((c for c in categorie if str(c.id) == id_scelto), None)
        if scelta is None:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_questa_categoria_non_piu_disponibile"), ephemeral=True
            )
            return

        category_channel = self._guild.get_channel(scelta.category_id)
        if not isinstance(category_channel, discord.CategoryChannel):
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_la_categoria_discord_collegata_non"),
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True)
        await _open_ticket_channel(interaction, self._guild, category_channel, scelta.label)


class TicketPanelView(BaseView):
    """
    View PERSISTENTE: timeout=None e un custom_id esplicito sul
    bottone sono entrambi obbligatori perché bot.add_view() la
    accetti (discord.py la rifiuta altrimenti con un ValueError
    esplicito — verificato prima di scrivere questo file, non
    assunto). Senza persistenza, il bottone smetterebbe di
    funzionare ad ogni riavvio del bot per tutti i pannelli già
    pubblicati nei server.
    """

    def __init__(self, lingua: str = "it") -> None:
        super().__init__(timeout=None)
        self.open_ticket.label = t("tickets_apri_ticket", lingua)

    @discord.ui.button(
        style=discord.ButtonStyle.primary,
        emoji="🎫",
        custom_id=OPEN_TICKET_CUSTOM_ID,
    )
    async def open_ticket(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        guild = interaction.guild
        if guild is None:
            return

        if not await db.is_module_active_for_guild(guild.id, MODULE_TICKETS):
            await interaction.response.send_message(
                await testo_per(interaction, "opzioni_il_sistema_di_ticket_non"),
                ephemeral=True,
            )
            return

        # SPEC.md §13.2: se il server ha configurato almeno una
        # categoria, si mostra il select menu invece del bottone
        # unico storico — retrocompatibile con chi non ne ha ancora
        # configurata nessuna.
        categorie = await ticket_repo.list_categories(guild.id)
        if _category_options(categorie):
            testo = await testo_per(interaction, "tickets_scegli_categoria")
            try:
                await interaction.response.send_message(
                    testo, view=TicketCategorySelectView(guild, categorie, lingua=await lingua_interazione(interaction)), ephemeral=True
                )
            except discord.HTTPException:
                # Discord ha rifiutato il menu: quasi sempre un'emoji
                # personalizzata cancellata o di un altro server. Lo
                # stesso menu senza emoji, così i ticket si aprono.
                logger.warning(
                    "Menu delle categorie ticket rifiutato nel server %s: riprovo senza emoji.",
                    guild.id,
                )
                await interaction.response.send_message(
                    testo,
                    view=TicketCategorySelectView(guild, categorie, with_emoji=False, lingua=await lingua_interazione(interaction)),
                    ephemeral=True,
                )
            return

        category_id = await db.get_guild_setting(guild.id, SETTING_CATEGORY)
        if category_id is None:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_il_sistema_di_ticket_non"),
                ephemeral=True,
            )
            return

        category = guild.get_channel(category_id)
        if not isinstance(category, discord.CategoryChannel):
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_la_categoria_configurata_per_ticket"),
                ephemeral=True,
            )
            return

        await interaction.response.defer(ephemeral=True)
        await _open_ticket_channel(interaction, guild, category, category_label=None)


# ====================================================================
# NF-13 — pannelli con modulo, bottoni persistenti
# ====================================================================
def _componente_domanda(domanda: DomandaModulo) -> discord.ui.Item:
    """
    Il campo della finestra per una domanda. TKT-011: testo con minimo e massimo; TKT-012: menu a scelta o
    selezione di utente, ruolo o canale (dentro un'etichetta, come vuole Discord per i menu nelle finestre).
    """
    etichetta = domanda.label[: form.MAX_ETICHETTA_DOMANDA]
    identificatore = f"d{domanda.position}"
    if domanda.tipo == "testo":
        minimo, massimo = form.lunghezza_minima_massima(domanda)
        return discord.ui.TextInput(
            label=etichetta,
            placeholder=domanda.placeholder,
            required=domanda.required,
            style=discord.TextStyle.paragraph if domanda.long_answer else discord.TextStyle.short,
            min_length=minimo or None,
            max_length=massimo,
            custom_id=identificatore,
        )
    comune = dict(
        custom_id=identificatore, required=domanda.required,
        min_values=1 if domanda.required else 0, max_values=max(1, domanda.max_valori),
    )
    if domanda.tipo == "scelta":
        menu: discord.ui.Item = discord.ui.Select(
            options=[discord.SelectOption(label=voce[: form.MAX_OPZIONE], value=voce[: form.MAX_OPZIONE]) for voce in domanda.opzioni[: form.MAX_OPZIONI_SCELTA]],
            **comune,
        )
    elif domanda.tipo == "utente":
        menu = discord.ui.UserSelect(**comune)
    elif domanda.tipo == "ruolo":
        menu = discord.ui.RoleSelect(**comune)
    else:
        menu = discord.ui.ChannelSelect(**comune)
    return discord.ui.Label(text=etichetta, description=domanda.placeholder, component=menu)


def _valori_campo(item) -> list[str]:
    """Le risposte di un campo della finestra come testi: i nomi (puliti) di utenti, ruoli e canali, mai menzioni."""
    componente = item.component if isinstance(item, discord.ui.Label) else item
    if isinstance(componente, discord.ui.TextInput):
        return [componente.value or ""] if (componente.value or "").strip() else []
    risultati = []
    for valore in componente.values:
        if isinstance(valore, str):
            risultati.append(valore)
        else:
            risultati.append(form.nome_sicuro(getattr(valore, "display_name", None) or getattr(valore, "name", "") or str(valore.id), 80))
    return risultati


class ModuloTicket(BaseModal):
    """Finestra con le domande del pannello (al massimo 5, limite di Discord)."""

    def __init__(
        self, panel: PannelloTicket, domande: list[DomandaModulo], *, comando: dict | None = None
    ) -> None:
        super().__init__(title=form.titolo_modulo(panel.name), timeout=600)
        self._panel = panel
        self._domande = domande
        # TKT-007/009: da /ticket apri arrivano anche motivo e link del messaggio.
        self._comando = comando or {}
        for domanda in domande[: form.MAX_DOMANDE]:
            self.add_item(_componente_domanda(domanda))

    async def on_submit(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if guild is None:
            return
        grezze = [_valori_campo(item) for item in self.children]
        risposte = [", ".join(v) for v in grezze]
        mancanti = form.risposte_mancanti(self._domande, risposte)
        if mancanti:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_rispondi_a_tutte_le_domande", mancanti=", ".join(mancanti)), ephemeral=True
            )
            return
        # TKT-011, TKT-012: Discord controlla già misura e voci, ma un invio manipolato non deve passare.
        sbagliate = form.risposte_fuori_misura(self._domande, risposte) + form.scelte_non_ammesse(self._domande, grezze)
        if sbagliate:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_risposte_non_valide", v1=", ".join(sbagliate)[:1500]), ephemeral=True
            )
            return
        # Il pannello può essere cambiato mentre l'utente scriveva: si rilegge.
        panel = await ticket_form_repo.pannello_per_id(self._panel.id)
        if panel is None:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_questo_pannello_non_esiste_piu"), ephemeral=True
            )
            return
        category = guild.get_channel(panel.category_id)
        if not isinstance(category, discord.CategoryChannel):
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_la_categoria_discord_del_pannello"),
                ephemeral=True,
            )
            return
        await interaction.response.defer(ephemeral=True)
        campi = form.campi_risposte(self._domande, risposte)
        if self._comando:
            await apri_da_comando(interaction, guild, category, panel, campi=campi, **self._comando)
            return
        await _open_ticket_channel(interaction, guild, category, panel.name, panel=panel, campi=campi)


async def apri_da_pannello(interaction: discord.Interaction, panel_id: int) -> None:
    """Clic sul bottone di un pannello: controlli veloci, poi finestra o apertura diretta."""
    guild = interaction.guild
    if guild is None:
        return
    if not await db.is_module_active_for_guild(guild.id, MODULE_TICKETS):
        await interaction.response.send_message(
            await testo_per(interaction, "opzioni_il_sistema_di_ticket_non"), ephemeral=True
        )
        return
    panel = await ticket_form_repo.pannello_per_id(panel_id)
    if panel is None or panel.guild_id != guild.id:
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_questo_pannello_non_piu_disponibile"), ephemeral=True
        )
        return
    limite = await _limite_per_utente(guild.id)
    if await ticket_repo.count_open_tickets_for_user(guild.id, interaction.user.id) >= limite:
        await interaction.response.send_message(_messaggio_limite(limite, await lingua_interazione(interaction)), ephemeral=True)
        return
    # Prima della finestra: chi non può aprire non deve riempire il modulo per niente.
    esito = await esito_apertura(guild, interaction.user, panel.id)
    if not esito.permesso:
        await interaction.response.send_message(esito.testo(await lingua_interazione(interaction))[:2000], ephemeral=True)
        return
    category = guild.get_channel(panel.category_id)
    if not isinstance(category, discord.CategoryChannel):
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_la_categoria_discord_del_pannello"),
            ephemeral=True,
        )
        return
    motivi = await ticket_form_repo.elenca_motivi(panel.id)
    if motivi:
        # TKT-006: prima si sceglie il motivo (o «Altro»), poi la finestra del modulo o il ticket.
        await interaction.response.send_message(
            await testo_per(interaction, "tickets_scegli_il_motivo"), view=VistaMotivi(panel, motivi, (
                await testo_per(interaction, "tickets_motivo_segnaposto"), await testo_per(interaction, "tickets_motivo_altro"),
            )),
            ephemeral=True,
        )
        return
    domande = await ticket_form_repo.elenca_domande(panel.id)
    if domande:
        # La finestra deve essere la PRIMA risposta all'interazione.
        await interaction.response.send_modal(ModuloTicket(panel, domande))
        return
    await interaction.response.defer(ephemeral=True)
    await _open_ticket_channel(interaction, guild, category, panel.name, panel=panel)


class ModuloAltroMotivo(BaseModal):
    """TKT-006: «Altro» su un pannello senza modulo: una riga per dire di cosa si ha bisogno."""

    def __init__(self, panel: PannelloTicket, titolo: str, campo: str) -> None:
        super().__init__(title=titolo[:45], timeout=600)
        self._panel = panel
        self.motivo = discord.ui.TextInput(
            label=campo[:45], style=discord.TextStyle.paragraph, required=True,
            max_length=form.MAX_TESTO_MOTIVO, custom_id="motivo",
        )
        self.add_item(self.motivo)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        category = guild.get_channel(self._panel.category_id) if guild else None
        if not isinstance(category, discord.CategoryChannel):
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_la_categoria_discord_del_pannello"), ephemeral=True
            )
            return
        await interaction.response.defer(ephemeral=True)
        await _open_ticket_channel(
            interaction, guild, category, self._panel.name, panel=self._panel, motivo=self.motivo.value.strip()
        )


class ModuloBloxlink(BaseModal):
    """TKT-088: la chiave Bloxlink del server. Campo vuoto = toglie la chiave. La chiave non si ripete mai nelle risposte."""

    def __init__(self, titolo: str, campo: str, segnaposto: str) -> None:
        super().__init__(title=titolo[:45], timeout=300)
        self.chiave = discord.ui.TextInput(
            label=campo[:45], placeholder=segnaposto[:100], required=False,
            max_length=ticket_integrazioni_logic.MAX_CHIAVE, custom_id="chiave",
        )
        self.add_item(self.chiave)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        if interaction.guild is None or not _puo_scavalcare(interaction.user):  # chi gestisce il server, anche qui
            await interaction.response.send_message(await testo_per(interaction, "tickets_bloxlink_solo_gestori"), ephemeral=True)
            return
        esito = await integrazioni_servizio.imposta(interaction.guild.id, self.chiave.value, interaction.user.id)
        await interaction.response.send_message(await testo_per(interaction, f"tickets_bloxlink_{esito.value}"), ephemeral=True)

    async def on_error(self, interaction: discord.Interaction, error: Exception) -> None:
        # Mai il testo dell'errore: potrebbe portarsi dietro la chiave.
        logger.warning("Finestra della chiave Bloxlink non riuscita: %s", type(error).__name__)
        await _rispondi_con_errore(interaction, None)


class VistaMotivi(BaseView):
    """TKT-006: menu dei motivi pronti del pannello (al massimo 24 + «Altro»). Vive solo per questa risposta."""

    def __init__(self, panel: PannelloTicket, motivi, testi: tuple[str, str] = ("…", "Altro")) -> None:
        super().__init__(timeout=180)
        self._panel = panel
        self._motivi = {str(m.id): m for m in motivi}
        select = discord.ui.Select(
            placeholder=(panel.menu_segnaposto or testi[0])[:150],  # TKT-005: il testo scelto dal pannello
            options=[
                discord.SelectOption(
                    label=etichetta, value=valore,
                    emoji=emoji if emoji and looks_like_emoji(emoji) else None,
                    description=descrizione,
                )
                for valore, etichetta, emoji, descrizione in form.opzioni_motivi(motivi, testi[1])
            ],
        )
        select.callback = self._on_select
        self.add_item(select)

    async def _on_select(self, interaction: discord.Interaction) -> None:
        scelto = self.children[0].values[0]
        guild = interaction.guild
        panel = await ticket_form_repo.pannello_per_id(self._panel.id)
        if guild is None or panel is None:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_questo_pannello_non_esiste_piu"), ephemeral=True
            )
            return
        category = guild.get_channel(panel.category_id)
        if not isinstance(category, discord.CategoryChannel):
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_la_categoria_discord_del_pannello"), ephemeral=True
            )
            return
        domande = await ticket_form_repo.elenca_domande(panel.id)
        if scelto == form.VALORE_ALTRO:
            if domande:
                await interaction.response.send_modal(ModuloTicket(panel, domande))
            else:
                await interaction.response.send_modal(ModuloAltroMotivo(
                    panel, await testo_per(interaction, "tickets_altro_motivo_titolo"),
                    await testo_per(interaction, "tickets_altro_motivo_campo"),
                ))
            return
        motivo = self._motivi.get(scelto)
        if motivo is None:
            await interaction.response.send_message(
                await testo_per(interaction, "tickets_questa_categoria_non_piu_disponibile"), ephemeral=True
            )
            return
        testo = motivo.testo or motivo.etichetta
        if domande:
            dati = {"motivo": testo, "link": None, "utente": None, "aggiungi_autore": False}
            await interaction.response.send_modal(ModuloTicket(panel, domande, comando=dati))
            return
        await interaction.response.defer(ephemeral=True)
        await _open_ticket_channel(interaction, guild, category, panel.name, panel=panel, motivo=testo)


async def _puo_leggere(canale, membro) -> bool:
    """
    Chi apre e chi riceve il ticket devono poter leggere il messaggio citato, se no il ticket
    lo mostra a chi non lo vedeva. Un thread privato non ha permessi propri (discord.py li
    prende dal canale padre): conta essere membri del thread, o gestire i thread.
    """
    permessi = canale.permissions_for(membro)
    if not (permessi.view_channel and permessi.read_message_history):
        return False
    if getattr(canale, "type", None) != discord.ChannelType.private_thread or permessi.manage_threads:
        return True
    try:
        await canale.fetch_member(membro.id)
    except discord.HTTPException:
        return False
    return True


async def _messaggio_citato(interaction: discord.Interaction, link: str | None, titolare=None):
    """TKT-009: il messaggio del link, se è di questo server e chi apre (e chi riceve il ticket) può leggerlo.
    Se non si può, il secondo valore è la CHIAVE del testo d'errore da mostrare."""
    if not link:
        return None, None
    parti = opz_logic.leggi_link_messaggio(link)
    if parti is None or parti[0] != interaction.guild.id:
        return None, "tickets_link_non_del_server"
    canale = interaction.guild.get_channel_or_thread(parti[1])
    lettori = [interaction.user] + ([titolare] if titolare is not None and titolare.id != interaction.user.id else [])
    if canale is None or not all([await _puo_leggere(canale, m) for m in lettori]):
        return None, "tickets_canale_non_leggibile"
    try:
        return await canale.fetch_message(parti[2]), None
    except discord.HTTPException:
        return None, "tickets_messaggio_non_trovato"


async def apri_da_comando(
    interaction: discord.Interaction,
    guild: discord.Guild,
    category: discord.CategoryChannel,
    panel: PannelloTicket | None,
    *,
    motivo: str | None = None,
    link: str | None = None,
    utente: discord.Member | None = None,
    aggiungi_autore: bool = False,
    campi: list[tuple[str, str]] | None = None,
) -> None:
    """TKT-007/008/009: apertura da /ticket apri (interazione già deferred)."""
    citato, errore = await _messaggio_citato(interaction, link, utente)
    if errore:
        await interaction.followup.send(await testo_per(interaction, errore), ephemeral=True)
        return
    channel = await _open_ticket_channel(
        interaction, guild, category, panel.name if panel else None,
        panel=panel, campi=campi, utente=utente, motivo=motivo, citato=citato,
    )
    autore = getattr(citato, "author", None)
    titolare = utente or interaction.user
    if channel is None or not aggiungi_autore or not isinstance(autore, discord.Member) or autore.id == titolare.id:
        return
    try:
        if isinstance(channel, discord.Thread):
            await channel.add_user(autore)
        else:
            await channel.set_permissions(autore, view_channel=True, send_messages=True, read_message_history=True)
    except discord.HTTPException:
        logger.warning("Autore del messaggio citato non aggiunto al ticket %s.", channel.id)


class BottonePannello(
    discord.ui.DynamicItem[discord.ui.Button], template=r"tkt:pan:(?P<id>[0-9]+)"
):
    """Bottone di un pannello: l'id del pannello sta nel custom_id, nessuna view da registrare per messaggio."""

    def __init__(
        self, panel_id: int, etichetta: str = "Apri ticket", emoji: str | None = None, stile: str = "primary"
    ) -> None:
        super().__init__(
            discord.ui.Button(
                label=form.etichetta_bottone(etichetta),
                emoji=emoji if emoji and looks_like_emoji(emoji) else None,
                style=getattr(discord.ButtonStyle, stile if stile in form.STILI_BOTTONE.values() else "primary"),
                custom_id=form.custom_id_pannello(panel_id),
            )
        )
        self.panel_id = panel_id

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["id"]))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        # SEC-10: un bottone dinamico non ha una BaseView sopra: la blacklist si controlla qui.
        return not await _utente_o_server_in_blacklist(interaction)

    async def on_error(self, interaction: discord.Interaction, error: Exception) -> None:
        logger.exception("Errore in un bottone dei ticket: %s", error)
        await _rispondi_con_errore(interaction)

    async def callback(self, interaction: discord.Interaction) -> None:
        await apri_da_pannello(interaction, self.panel_id)


def vista_pannelli(pannelli: list[PannelloTicket], per_riga: int = 5) -> discord.ui.View:
    """
    Un messaggio con i bottoni di più pannelli (al massimo 25: 5 righe da 5). TKT-002: `per_riga` (1-5) sceglie
    quanti bottoni per riga; TKT-004: ogni bottone ha il colore del suo pannello.
    """
    form.righe_di_bottoni(len(pannelli), per_riga)  # solleva oltre il limite
    vista = BaseView(timeout=None)
    for posto, p in enumerate(pannelli):
        bottone = BottonePannello(p.id, p.button_label, p.button_emoji, getattr(p, "button_style", "primary"))
        bottone.item.row = posto // per_riga
        vista.add_item(bottone)
    return vista


def _puo_scavalcare(member) -> bool:
    """TKT-050: con la presa esclusiva solo chi ha Manage Server prende o passa il ticket di un altro."""
    permessi = getattr(member, "guild_permissions", None)
    return bool(permessi and permessi.manage_guild)
