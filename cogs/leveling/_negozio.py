"""
cogs/leveling/_negozio.py
=========================
Negozio del server: elenco, acquisto con conferma, oggetti dello staff, ruoli a tempo scaduti.
Funzioni coperte: SPEC §15
"""

from __future__ import annotations

import discord
from discord import app_commands

from core.allegati_cancello import leggi_allegato
from core.moderation_shadowban import add_roles_se_libero
from core.command_groups import SOTTOGRUPPI, comando_di_gruppo
from core.i18n import lingua_interazione, t, testo_errore, testo_guild, testo_per
from core.role_safety import check_role_assignable
from core.ui_base import BaseView
from cogs.leveling._pagine import invia_lista, taglia
from core.negozio_logic import prezzo_con_sconto
from core.repositories.negozio_repo import negozio_repo
from core.repositories.shop_repo import (
    EsitoAcquisto,
    MAX_CATEGORIA,
    MAX_ORE_RUOLO,
    MAX_POSIZIONE,
    MAX_RISPOSTA,
    MAX_TENTATIVI_SCADENZA,
    righe_valide,
    shop_repo,
)
from core.giro_periodico import giro_periodico
from core.motivi_salvati import motivo_registro
from cogs.leveling._comune import IdOggetto, LIMITE_MOTIVO, _comando_rifiutato, logger
MAX_NOME_OGGETTO = 80
MAX_DESCRIZIONE_OGGETTO = 200
LIMITE_RIGA_NEGOZIO = 380
_SG_SHOP = ("shop", "Negozio: spendi i tuoi coin su oggetti o ruoli.")


class ConfermaAcquistoView(BaseView):
    """
    «Confermi?» prima di un acquisto nel negozio (ECO-069). Solo chi ha dato il
    comando può premere; il bottone vale una volta sola. L'acquisto passa dallo
    stesso codice di /monete shop buy, quindi resta una scrittura atomica.
    """

    def __init__(
        self, cog, interazione_comando: discord.Interaction, item_id: int, prezzo: int, lingua: str = "it"
    ) -> None:
        super().__init__(timeout=60)
        self.conferma.label = t("leveling_btn_conferma", lingua)
        self.annulla.label = t("leveling_btn_annulla", lingua)
        self.cog = cog
        self.interazione_comando = interazione_comando
        self.item_id = item_id
        self.prezzo = prezzo  # quello mostrato a chi conferma
        self.autore_id = interazione_comando.user.id
        self._usata = False

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        if interaction.user.id != self.autore_id:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_solo_chi_ha_usato_il"), ephemeral=True
            )
            return False
        return True

    @discord.ui.button(style=discord.ButtonStyle.success)
    async def conferma(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if self._usata:  # nessun await tra controllo e segno: due clic non passano insieme
            await interaction.response.send_message(await testo_per(interaction, "leveling_gia_fatto"), ephemeral=True)
            return
        self._usata = True
        self.stop()
        try:
            await self.interazione_comando.edit_original_response(content=await testo_per(interaction, "leveling_acquisto_in_corso"), view=None)
        except discord.HTTPException:
            pass
        await self.cog._acquista(interaction, self.item_id, prezzo_atteso=self.prezzo)

    @discord.ui.button(style=discord.ButtonStyle.secondary)
    async def annulla(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        self._usata = True
        self.stop()
        await interaction.response.edit_message(content=await testo_per(interaction, "leveling_acquisto_annullato", pubblica=True), view=None)


MAX_FILE_RIGHE_SHOP = 64 * 1024


async def _leggi_righe_shop(allegato: discord.Attachment) -> tuple[list[str], str | None]:
    """Righe di un file di testo per un oggetto «a elenco»; o la chiave del testo del rifiuto."""
    if allegato.size > MAX_FILE_RIGHE_SHOP:
        return [], "leveling_shop_file_troppo_grande"
    try:
        contenuto = (await leggi_allegato(allegato)).decode("utf-8")
    except (UnicodeDecodeError, discord.HTTPException):
        return [], "leveling_shop_file_illeggibile"
    return contenuto.splitlines(), None


async def _rispondi(interaction: discord.Interaction, testo: str) -> None:
    """Risposta effimera: dopo un defer() va nel followup, se no nella risposta."""
    if interaction.response.is_done():
        await interaction.followup.send(testo, ephemeral=True)
    else:
        await interaction.response.send_message(testo, ephemeral=True)


async def _rispondi_shop(
    interaction: discord.Interaction, testo: str, differita: bool = False
) -> None:
    """Risponde in privato; `differita` = il comando aveva già fatto il defer."""
    if differita:
        await interaction.followup.send(testo, ephemeral=True)
    else:
        await interaction.response.send_message(testo, ephemeral=True)


async def _codice_in_privato(
    utente: discord.abc.User, nome: str, server: discord.Guild, riga: str | None
) -> None:
    """ECO-067: la riga comprata anche in DM (il messaggio effimero sparisce). DM chiusi: pazienza."""
    if riga is None:
        return
    try:
        await utente.send(await testo_guild(server, "leveling_il_tuo_codice_per_server", nome=nome, server_nome=taglia(server.name, 100), riga=riga))
    except discord.HTTPException:
        logger.info("Codice dello shop non mandato in DM a %s: DM chiusi.", utente.id)


class ComandiNegozio:
    """Negozio del server: elenco, acquisto, oggetti, ruoli a tempo."""

    # ECO-063: toglie i ruoli comprati nello shop che sono scaduti.
    @giro_periodico(minutes=5)
    async def _scadenza_ruoli_shop(self) -> None:
        await self.togli_ruoli_shop_scaduti()

    @_scadenza_ruoli_shop.before_loop
    async def _before_scadenza_ruoli_shop(self) -> None:
        await self.bot.wait_until_ready()

    async def togli_ruoli_shop_scaduti(self) -> None:
        """
        Per ogni ruolo comprato e scaduto: lo toglie e chiude l'acquisto (si
        potrà ricomprare). Membro o ruolo spariti: niente da togliere. Se
        Discord rifiuta, si riprova al giro dopo, al massimo 5 volte.
        """
        for acquisto in await shop_repo.list_expired_roles([g.id for g in self.bot.guilds]):
            guild = self.bot.get_guild(acquisto["guild_id"])
            if guild is None:
                continue  # bot non pronto per quel server: al prossimo giro
            ruolo = guild.get_role(acquisto["role_id"])
            membro = guild.get_member(acquisto["user_id"])
            if ruolo is not None and membro is not None and ruolo in membro.roles:
                try:
                    await membro.remove_roles(ruolo, reason=await motivo_registro(guild, "reg_leveling_ruolo_dello_shop_scaduto"))
                except discord.NotFound:
                    pass
                except discord.HTTPException:
                    falliti = await shop_repo.note_expiry_failure(acquisto["id"])
                    if falliti < MAX_TENTATIVI_SCADENZA:
                        continue
                    logger.warning(
                        "Ruolo shop %s non tolto a %s dopo %s tentativi: lascio perdere.",
                        acquisto["role_id"], acquisto["user_id"], falliti,
                    )
            await shop_repo.close_role_purchase(acquisto["id"])

    # ================================================================
    # Shop (SPEC.md §15.4)
    # ================================================================

    @comando_di_gruppo(
        "monete",
        nome="list",
        descrizione="Mostra gli oggetti disponibili nello shop.",
        sottogruppo=SOTTOGRUPPI["monete shop"],
    )
    @app_commands.describe(categoria="Mostra solo questa categoria (facoltativo)")
    async def shop_list(
        self,
        interaction: discord.Interaction,
        categoria: app_commands.Range[str, 1, MAX_CATEGORIA] | None = None,
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        oggetti = await shop_repo.list_items(guild.id, categoria=categoria)
        if not oggetti:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_lo_shop_di_questo_server") if categoria is None
                else await testo_per(interaction, "leveling_nessun_oggetto_in_questa_categoria"),
                ephemeral=True,
            )
            return

        moneta = await self._moneta(guild.id)
        in_vetrina = await negozio_repo.in_vetrina(guild.id)  # ECO-075
        offerte = await negozio_repo.offerte_attive(guild.id)  # ECO-076
        oggetti = [o for o in oggetti if in_vetrina is None or not o.a_rotazione or o.id in in_vetrina or o.id in offerte]
        if not oggetti:
            await interaction.response.send_message(await testo_per(interaction, "leveling_lo_shop_di_questo_server"), ephemeral=True)
            return
        lingua = await lingua_interazione(interaction, pubblica=True)  # lo shop si mostra a tutti
        righe = []
        categoria_corrente = object()
        con_categorie = any(o.category for o in oggetti)
        for oggetto in oggetti:
            if con_categorie and oggetto.category != categoria_corrente:
                categoria_corrente = oggetto.category
                righe.append(f"__**{taglia(oggetto.category or t('leveling_shop_senza_categoria', lingua), MAX_CATEGORIA)}**__")
            nome = taglia(oggetto.name, MAX_NOME_OGGETTO)
            offerta = offerte.get(oggetto.id)
            if offerta is not None:
                riga = f"`{oggetto.id}` **{nome}** — ~~{oggetto.price}~~ {prezzo_con_sconto(oggetto.price, offerta.sconto_pct)} {moneta} (-{offerta.sconto_pct}%, <t:{int(offerta.scade_at.timestamp())}:R>)"
            else:
                riga = f"`{oggetto.id}` **{nome}** — {oggetto.price} {moneta}"
            if oggetto.role_id is not None:
                riga += t("leveling_shop_riga_ruolo", lingua, ruolo=f"<@&{oggetto.role_id}>")
            if oggetto.list_item:
                riga += t("leveling_shop_riga_rimasti", lingua, n=oggetto.lines_left) if oggetto.lines_left else t("leveling_shop_riga_esaurito", lingua)
            elif oggetto.stock is not None:
                riga += t("leveling_shop_riga_rimasti", lingua, n=oggetto.stock) if oggetto.stock > 0 else t("leveling_shop_riga_esaurito", lingua)
            if oggetto.role_id is not None and oggetto.role_duration_hours:
                riga += t("leveling_shop_riga_dura", lingua, ore=oggetto.role_duration_hours)
            if oggetto.required_role_id is not None:
                riga += t("leveling_shop_riga_serve", lingua, ruolo=f"<@&{oggetto.required_role_id}>")
            if oggetto.description:
                riga += f"\n> {taglia(oggetto.description, MAX_DESCRIZIONE_OGGETTO)}"
            righe.append(taglia(riga, LIMITE_RIGA_NEGOZIO))

        await invia_lista(interaction, t("leveling_shop_titolo", lingua), righe, discord.Color.green())

    @comando_di_gruppo(
        "monete",
        nome="buy",
        descrizione="Acquista un oggetto dello shop.",
        sottogruppo=SOTTOGRUPPI["monete shop"],
    )
    @app_commands.describe(item_id="ID dell'oggetto (vedi /monete shop list)")
    async def shop_buy(self, interaction: discord.Interaction, item_id: IdOggetto) -> None:
        if await _comando_rifiutato(interaction):
            return
        if interaction.guild is not None and (
            await self._config(interaction.guild.id)
        ).impostazioni.shop_confirm:
            oggetto = await shop_repo.get_item(item_id, interaction.guild.id)
            if oggetto is not None:
                nome = taglia(oggetto.name, MAX_NOME_OGGETTO)
                moneta = await self._moneta(interaction.guild.id)
                prezzo_oggi, _ = await negozio_repo.prezzo_oggi(interaction.guild.id, oggetto)  # ECO-076
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_vuoi_comprare_per", nome=nome, price=prezzo_oggi, moneta=moneta),
                    ephemeral=True,
                    view=ConfermaAcquistoView(self, interaction, item_id, prezzo_oggi, await lingua_interazione(interaction)),
                )
                return
        await self._acquista(interaction, item_id)

    async def _acquista(
        self, interaction: discord.Interaction, item_id: int, prezzo_atteso: int | None = None
    ) -> None:
        """
        L'acquisto vero e proprio; chi lo chiama ha già controllato il modulo.
        `prezzo_atteso` è il prezzo che l'utente ha visto e confermato: se nel
        frattempo è cambiato, non si compra e gli si dice il prezzo nuovo.
        """
        guild = interaction.guild
        if guild is None or not isinstance(interaction.user, discord.Member):
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return

        oggetto = await shop_repo.get_item(item_id, guild.id)
        if oggetto is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_nessun_oggetto_trovato_con_questo"), ephemeral=True
            )
            return

        if oggetto.required_role_id is not None and not any(
            r.id == oggetto.required_role_id for r in interaction.user.roles
        ):
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_per_comprarlo_serve_il_ruolo", required_role_id=oggetto.required_role_id), ephemeral=True
            )
            return

        # SEC-4/SEC-17: il ruolo si ricontrolla PRIMA di far spendere i
        # coin: può essere stato cancellato o aver preso permessi
        # pericolosi dopo che è stato messo nello shop.
        ruolo_shop = None
        if oggetto.role_id is not None:
            ruolo_shop = guild.get_role(oggetto.role_id)
            if ruolo_shop is None:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_questo_oggetto_non_piu_acquistabile"),
                    ephemeral=True,
                )
                return
            motivo_rifiuto = check_role_assignable(guild, ruolo_shop, guild.me, self_service=True, lingua=await lingua_interazione(interaction))
            if motivo_rifiuto is not None:
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_questo_oggetto_non_e_piu", motivo_rifiuto=motivo_rifiuto),
                    ephemeral=True,
                )
                return

        moneta = await self._moneta(guild.id)
        # Senza conferma vale il prezzo appena letto: addebito, messaggio e rimborso coincidono.
        if prezzo_atteso is None:
            prezzo_atteso, _ = await negozio_repo.prezzo_oggi(guild.id, oggetto)
        acquisto = await shop_repo.buy_item(guild.id, interaction.user.id, oggetto, prezzo_atteso=prezzo_atteso)
        if acquisto.esito == EsitoAcquisto.NON_IN_VENDITA:
            await interaction.response.send_message(await testo_per(interaction, "neg_non_in_vetrina"), ephemeral=True)
            return
        if acquisto.esito == EsitoAcquisto.PREZZO_CAMBIATO:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_il_prezzo_cambiato_mentre_confermavi", prezzo_atteso=prezzo_atteso, moneta=moneta),
                ephemeral=True,
            )
            return
        if acquisto.esito == EsitoAcquisto.GIA_ACQUISTATO:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_hai_gia_acquistato_questo_oggetto"), ephemeral=True
            )
            return
        if acquisto.esito == EsitoAcquisto.ESAURITO:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_questo_oggetto_esaurito"), ephemeral=True
            )
            return
        if acquisto.esito == EsitoAcquisto.SALDO_INSUFFICIENTE:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_non_hai_abbastanza_servono", moneta=moneta, price=prezzo_atteso), ephemeral=True
            )
            return

        nome = taglia(oggetto.name, 200)
        riservato = acquisto.riga is not None
        lingua = await lingua_interazione(interaction, pubblica=not riservato)  # senza codice il messaggio è pubblico
        conferma = t("leveling_buy_acquistato", lingua, nome=nome, prezzo=acquisto.prezzo, moneta=moneta)
        if acquisto.ruolo_scade_il is not None:
            conferma += t("leveling_buy_ruolo_dura", lingua, scadenza=int(acquisto.ruolo_scade_il.timestamp()))
        if oggetto.reply_text:
            testo = oggetto.reply_text.replace("{utente}", interaction.user.display_name)
            conferma += "\n" + taglia(testo.replace("{oggetto}", nome), MAX_RISPOSTA)
        # Oggetto a elenco: la riga la vede solo chi ha comprato.
        if riservato:
            conferma += t("leveling_buy_codice", lingua, riga=acquisto.riga)
        if ruolo_shop is None:
            await interaction.response.send_message(conferma, ephemeral=riservato)
            await _codice_in_privato(interaction.user, nome, guild, acquisto.riga)
            return

        # Da qui si parla con Discord: prima il defer, poi il ruolo.
        await interaction.response.defer(ephemeral=riservato)
        try:
            await add_roles_se_libero(interaction.user, 
                ruolo_shop, reason=taglia(await motivo_registro(guild, "reg_leveling_acquisto_shop", name=oggetto.name), LIMITE_MOTIVO)
            )
        except discord.HTTPException:
            # Il ruolo non è arrivato: l'acquisto si annulla e i coin
            # tornano indietro.
            await shop_repo.refund_purchase(
                acquisto.purchase_id, guild.id, interaction.user.id, acquisto.prezzo, acquisto.con_offerta
            )
            logger.warning(
                "Impossibile assegnare il ruolo shop %s a %s: acquisto rimborsato.",
                oggetto.role_id,
                interaction.user.id,
            )
            await interaction.followup.send(
                await testo_per(interaction, "leveling_non_sono_riuscito_darti_il", price=acquisto.prezzo, moneta=moneta),
                ephemeral=True,
            )
            return

        await interaction.followup.send(conferma, ephemeral=riservato)
        await _codice_in_privato(interaction.user, nome, guild, acquisto.riga)

    @comando_di_gruppo(
        "admin-economia",
        nome="shop-add",
        descrizione="Aggiunge un oggetto allo shop.",
    )
    @app_commands.describe(
        name="Nome dell'oggetto",
        price="Prezzo in coin",
        role="Ruolo da assegnare all'acquisto (facoltativo)",
        description="Descrizione (facoltativa)",
        scorte="Quanti pezzi in vendita (vuoto = illimitati)",
        ruolo_richiesto="Chi non ha questo ruolo non può comprare (facoltativo)",
        posizione="Ordine nella lista: i numeri bassi vengono prima (facoltativo)",
        categoria="Categoria dell'oggetto (facoltativa)",
        risposta="Testo detto a chi compra; {utente} e {oggetto} si sostituiscono (facoltativo)",
        durata_ruolo_ore="Il ruolo comprato si toglie dopo queste ore (facoltativo)",
        righe="File .txt con una riga per acquisto, per codici o chiavi (facoltativo)",
    )
    async def shop_add_item(
        self,
        interaction: discord.Interaction,
        name: app_commands.Range[str, 1, MAX_NOME_OGGETTO],
        price: app_commands.Range[int, 1, 1000000],
        role: discord.Role | None = None,
        description: app_commands.Range[str, 1, MAX_DESCRIZIONE_OGGETTO] | None = None,
        scorte: app_commands.Range[int, 1, 1_000_000] | None = None,
        ruolo_richiesto: discord.Role | None = None,
        posizione: app_commands.Range[int, 0, MAX_POSIZIONE] | None = None,
        categoria: app_commands.Range[str, 1, MAX_CATEGORIA] | None = None,
        risposta: app_commands.Range[str, 1, MAX_RISPOSTA] | None = None,
        durata_ruolo_ore: app_commands.Range[int, 1, MAX_ORE_RUOLO] | None = None,
        righe: discord.Attachment | None = None,
    ) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return
        name = name.strip()
        if not name:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_il_nome_dell_oggetto_non"), ephemeral=True
            )
            return

        if role is not None and isinstance(interaction.user, discord.Member):
            motivo_rifiuto = check_role_assignable(guild, role, interaction.user, self_service=True, lingua=await lingua_interazione(interaction))
            if motivo_rifiuto is not None:
                await interaction.response.send_message(motivo_rifiuto, ephemeral=True)
                return

        if durata_ruolo_ore is not None and role is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_la_durata_serve_solo_se"), ephemeral=True
            )
            return
        righe_file = None
        if righe is not None:
            await interaction.response.defer(ephemeral=True)
            righe_file, errore = await _leggi_righe_shop(righe)
            if errore:
                await interaction.followup.send(await testo_per(interaction, errore), ephemeral=True)
                return
        try:
            if righe_file is not None:
                righe_file = righe_valide(righe_file)
            item_id = await shop_repo.add_item(
                guild.id, name=name, price=price,
                role_id=role.id if role else None, description=description,
                stock=scorte, required_role_id=ruolo_richiesto.id if ruolo_richiesto else None,
                sort_order=posizione or 0, category=categoria, reply_text=risposta,
                role_duration_hours=durata_ruolo_ore,
            )
            aggiunte = await shop_repo.add_lines(item_id, guild.id, righe_file) if righe_file else None
        except ValueError as errore:
            await _rispondi_shop(interaction, testo_errore(errore, await lingua_interazione(interaction)), righe is not None)
            return
        testo = await testo_per(interaction, "leveling_shop_aggiunto", nome=name, id=item_id)
        if aggiunte:
            testo += await testo_per(interaction, "leveling_shop_righe_da_consegnare", n=aggiunte)
        await _rispondi_shop(interaction, testo, righe is not None)

    @comando_di_gruppo(
        "admin-economia",
        nome="shop-edit",
        descrizione="Cambia un oggetto dello shop (prezzo, scorte, ruolo richiesto...).",
    )
    @app_commands.describe(
        item_id="ID dell'oggetto (vedi /monete shop list)",
        name="Nuovo nome",
        price="Nuovo prezzo",
        scorte="Nuove scorte (0 = esaurito)",
        scorte_illimitate="Togli il limite alle scorte",
        description="Nuova descrizione",
        ruolo_richiesto="Nuovo ruolo richiesto",
        senza_ruolo_richiesto="Togli il ruolo richiesto",
        posizione="Nuova posizione nella lista",
        categoria="Nuova categoria",
        senza_categoria="Togli la categoria",
        risposta="Nuovo testo detto a chi compra",
        senza_risposta="Togli il testo di risposta",
        durata_ruolo_ore="Il ruolo comprato dura queste ore",
        senza_scadenza="Il ruolo comprato non scade più",
        righe="File .txt con altre righe da consegnare (oggetto a elenco)",
    )
    async def shop_edit_item(
        self,
        interaction: discord.Interaction,
        item_id: IdOggetto,
        name: app_commands.Range[str, 1, MAX_NOME_OGGETTO] | None = None,
        price: app_commands.Range[int, 1, 1000000] | None = None,
        scorte: app_commands.Range[int, 0, 1_000_000] | None = None,
        scorte_illimitate: bool | None = None,
        description: app_commands.Range[str, 1, MAX_DESCRIZIONE_OGGETTO] | None = None,
        ruolo_richiesto: discord.Role | None = None,
        senza_ruolo_richiesto: bool | None = None,
        posizione: app_commands.Range[int, 0, MAX_POSIZIONE] | None = None,
        categoria: app_commands.Range[str, 1, MAX_CATEGORIA] | None = None,
        senza_categoria: bool | None = None,
        risposta: app_commands.Range[str, 1, MAX_RISPOSTA] | None = None,
        senza_risposta: bool | None = None,
        durata_ruolo_ore: app_commands.Range[int, 1, MAX_ORE_RUOLO] | None = None,
        senza_scadenza: bool | None = None,
        righe: discord.Attachment | None = None,
    ) -> None:
        if await _comando_rifiutato(interaction):
            return
        campi = {}
        if name is not None:
            if not name.strip():
                await interaction.response.send_message(
                    await testo_per(interaction, "leveling_il_nome_dell_oggetto_non"), ephemeral=True
                )
                return
            campi["name"] = name.strip()
        if price is not None:
            campi["price"] = price
        if scorte_illimitate:
            campi["stock"] = None
        elif scorte is not None:
            campi["stock"] = scorte
        if description is not None:
            campi["description"] = description
        if senza_ruolo_richiesto:
            campi["required_role_id"] = None
        elif ruolo_richiesto is not None:
            campi["required_role_id"] = ruolo_richiesto.id
        if posizione is not None:
            campi["sort_order"] = posizione
        if senza_categoria:
            campi["category"] = None
        elif categoria is not None:
            campi["category"] = categoria
        if senza_risposta:
            campi["reply_text"] = None
        elif risposta is not None:
            campi["reply_text"] = risposta
        if senza_scadenza:
            campi["role_duration_hours"] = None
        elif durata_ruolo_ore is not None:
            campi["role_duration_hours"] = durata_ruolo_ore
        if not campi and righe is None:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_scegli_almeno_un_valore_da"), ephemeral=True
            )
            return
        righe_file = None
        if righe is not None:
            await interaction.response.defer(ephemeral=True)
            righe_file, errore = await _leggi_righe_shop(righe)
            if errore:
                await interaction.followup.send(await testo_per(interaction, errore), ephemeral=True)
                return
        guild_id = interaction.guild.id
        try:
            if righe_file is not None:
                righe_file = righe_valide(righe_file)
            if durata_ruolo_ore is not None:
                attuale = await shop_repo.get_item(item_id, guild_id)
                if attuale is not None and attuale.role_id is None:
                    await _rispondi_shop(
                        interaction, await testo_per(interaction, "leveling_la_durata_serve_solo_se"), righe is not None
                    )
                    return
            oggetto = (
                await shop_repo.update_item(item_id, guild_id, **campi)
                if campi else await shop_repo.get_item(item_id, guild_id)
            )
            aggiunte = None
            if oggetto is not None and righe_file:
                aggiunte = await shop_repo.add_lines(item_id, guild_id, righe_file)
        except ValueError as errore:
            await _rispondi_shop(interaction, testo_errore(errore, await lingua_interazione(interaction)), righe is not None)
            return
        if oggetto is None:
            await _rispondi_shop(interaction, await testo_per(interaction, "leveling_shop_oggetto_non_trovato"), righe is not None)
            return
        testo = await testo_per(interaction, "leveling_shop_aggiornato", nome=taglia(oggetto.name, MAX_NOME_OGGETTO))
        if aggiunte:
            testo += await testo_per(interaction, "leveling_shop_righe_aggiunte", n=aggiunte)
        await _rispondi_shop(interaction, testo, righe is not None)

    @comando_di_gruppo(
        "admin-economia",
        nome="shop-remove",
        descrizione="Rimuove un oggetto dallo shop.",
    )
    @app_commands.describe(item_id="ID dell'oggetto (vedi /monete shop list)")
    async def shop_remove_item(self, interaction: discord.Interaction, item_id: IdOggetto) -> None:
        guild = interaction.guild
        if await _comando_rifiutato(interaction):
            return

        if await shop_repo.remove_item(item_id, guild.id):
            await interaction.response.send_message(await testo_per(interaction, "leveling_oggetto_rimosso_dallo_shop"), ephemeral=True)
        else:
            await interaction.response.send_message(
                await testo_per(interaction, "leveling_nessun_oggetto_trovato_con_questo_2"), ephemeral=True
            )
