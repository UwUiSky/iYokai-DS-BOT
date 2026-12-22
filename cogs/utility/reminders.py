"""
cogs/utility/reminders.py
============================
Reminder personali (SPEC.md §14.16). Riusa lo scheduler generico
(core/base/scheduler.py): nessuna tabella nuova, nessun timer in memoria
che sparirebbe a un riavvio del bot.

Consegna: DM all'utente, oppure nel canale se lo chiede. Se i DM sono
chiusi, ripiego nel canale dove il promemoria è stato impostato
(menzionando l'utente), se esiste ancora; altrimenti resta non
consegnato (scritto nel log, non ritentato all'infinito).
Catalogo #128: promemoria che si ripete (UTL-098), nel canale invece
che in DM (UTL-099), annullare tutti i propri (UTL-102), lo staff vede
e annulla quelli del server (UTL-103, `/admin-messaggi promemoria`: è per lo staff, D56).
"""

from __future__ import annotations

import logging
import secrets
from datetime import datetime, timedelta, timezone

import discord
from discord import app_commands
from discord.ext import commands

from core.command_access import Livello, puo_usare
from core.controllo_link import togli_link_pericolosi
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.voce_eventi_logic import lancia_evento_vocale
from core.database import db
from core.duration_logic import format_duration, parse_duration
from core.i18n import lingua_interazione, lingua_server, t, testo_errore, testo_per
from core.lista_limiti_logic import righe_entro_limite
from core.premium import PremiumModule, registry
from core.repositories.promemoria_iscritti_repo import MAX_ISCRITTI, promemoria_iscritti_repo
from core.scheduler import scheduler
from core.ui_base import BaseView, _utente_o_server_in_blacklist

logger = logging.getLogger("iyokai.reminders")

MODULE_REMINDERS = "reminders"
REMINDER_ACTION_TYPE = "reminder_fire"

# LIM-13: il testo finale ("⏰ Promemoria: " + testo, più la menzione nel canale
# di ripiego) deve stare in 2000 caratteri.
TestoPromemoria = app_commands.Range[str, 1, 1800]
# Un promemoria che si ripete non scatta più spesso di così.
MIN_RIPETIZIONE_SECONDI = 30 * 60
# Promemoria in sospeso per persona: senza tetto i ripetuti nel canale diventano spam.
MAX_PROMEMORIA_PER_UTENTE = 25
SOTTOGRUPPO = ("reminder", "Promemoria personali")


class BottoneRicordaAnche(
    discord.ui.DynamicItem[discord.ui.Button], template=r"rem:iscr:(?P<s>[a-f0-9]{6,32})"
):
    """«Ricordalo anche a me» sotto un promemoria pubblico. Funziona anche dopo il riavvio."""

    def __init__(self, serie: str, etichetta: str = "Ricordalo anche a me") -> None:
        super().__init__(
            discord.ui.Button(label=etichetta[:80], style=discord.ButtonStyle.secondary, custom_id=f"rem:iscr:{serie}")
        )
        self.serie = serie

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(match["s"])

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        # SEC-10: un bottone dinamico non ha una BaseView sopra di sé, il controllo blacklist si fa qui.
        return not await _utente_o_server_in_blacklist(interaction)

    async def callback(self, interaction: discord.Interaction) -> None:
        if interaction.guild is None:
            return
        if not await promemoria_iscritti_repo.serie_attiva(self.serie, REMINDER_ACTION_TYPE):
            await interaction.response.send_message(await testo_per(interaction, "reminders_iscrizione_scaduto"), ephemeral=True)
            return
        esito = await promemoria_iscritti_repo.iscrivi(self.serie, interaction.guild.id, interaction.user.id)
        chiave = {"ok": "reminders_iscritto", "gia": "reminders_gia_iscritto", "pieno": "reminders_iscrizioni_piene"}[esito]
        await interaction.response.send_message(await testo_per(interaction, chiave, massimo=MAX_ISCRITTI), ephemeral=True)


class RemindersCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def handle_reminder_fire(
        self, guild_id: int, user_id: int, payload: dict
    ) -> None:
        """Handler chiamato dallo scheduler quando un reminder scade."""
        lingua = await lingua_server(guild_id)  # consegna fuori da un comando: lingua del server
        testo_promemoria = payload.get("message", t("reminders_nessun_testo", lingua))
        testo = t("reminders_promemoria", lingua, testo=testo_promemoria)
        ripeti = payload.get("ripeti")
        if ripeti or payload.get("nel_canale"):
            # Chi è uscito dal server non riceve più ripetuti né messaggi nel canale.
            server = self.bot.get_guild(guild_id)
            if server is None or server.get_member(user_id) is None:
                logger.info("Promemoria di %s fermato: non è più nel server %s.", user_id, guild_id)
                return
        consegnato = False
        if not payload.get("nel_canale"):
            user = self.bot.get_user(user_id)
            if user is None:
                try:
                    user = await self.bot.fetch_user(user_id)
                except discord.HTTPException:
                    user = None
            if user is not None:
                try:
                    messaggio = await user.send(testo)
                    consegnato = True
                    # Voce facoltativa del server: solo una frase fissa (il testo dell'utente non si dice mai a voce).
                    if getattr(messaggio, "channel", None) is not None:
                        lancia_evento_vocale(guild_id, "promemoria", messaggio.channel, [getattr(user, "display_name", "")])
                except discord.HTTPException:
                    pass  # DM chiusi: si prova il canale sotto

        # Con i DM chiusi una serie non si ripete nel canale ogni volta: si ferma e lo si dice.
        ferma_serie = bool(ripeti) and not payload.get("nel_canale") and not consegnato
        if not consegnato:
            await self._consegna_nel_canale(guild_id, user_id, payload, testo, lingua, ferma_serie=ferma_serie)
        if ripeti and not ferma_serie:
            await self._riprogramma(guild_id, user_id, payload, int(ripeti))

    @staticmethod
    async def _riprogramma(guild_id: int, user_id: int, payload: dict, ripeti: int) -> None:
        """Mette in coda il giro dopo, una volta sola: se esiste già (azione rifatta dopo uno spegnimento) non lo raddoppia."""
        serie = payload.get("serie") or secrets.token_hex(6)
        giro = int(payload.get("giro", 0))
        in_sospeso = await scheduler.list_pending_for_user(user_id, REMINDER_ACTION_TYPE, 100)
        if any(a["payload"].get("serie") == serie and int(a["payload"].get("giro", 0)) > giro for a in in_sospeso):
            return
        await scheduler.schedule(
            guild_id, user_id, REMINDER_ACTION_TYPE,
            datetime.now(timezone.utc) + timedelta(seconds=ripeti), {**payload, "serie": serie, "giro": giro + 1},
        )

    async def _consegna_nel_canale(
        self, guild_id: int, user_id: int, payload: dict, testo: str, lingua: str, *, ferma_serie: bool
    ) -> None:
        channel_id = payload.get("channel_id")
        guild = self.bot.get_guild(guild_id)
        channel = guild.get_channel(channel_id) if guild and channel_id is not None else None
        membro = guild.get_member(user_id) if guild else None
        if isinstance(channel, discord.TextChannel) and membro is not None:
            try:
                # Il testo l'ha scritto l'utente: lo si pubblica solo se può scrivere lì, senza link pericolosi.
                puo_scrivere = channel.permissions_for(membro).send_messages
                destinatari = [user_id]
                serie = payload.get("serie")
                if puo_scrivere and serie:
                    destinatari += [u for u in await promemoria_iscritti_repo.iscritti(serie)
                                    if u != user_id and guild.get_member(u) is not None]
                if puo_scrivere:
                    testo_pubblico, _ = await togli_link_pericolosi(testo)
                elif ferma_serie:
                    testo_pubblico = t("reminders_dm_chiusi_serie_ferma", lingua)
                else:
                    testo_pubblico = t("reminders_dm_chiusi_avviso", lingua)
                if puo_scrivere and ferma_serie:
                    testo_pubblico += " " + t("reminders_dm_chiusi_serie_ferma", lingua)
                await channel.send(
                    " ".join(f"<@{u}>" for u in destinatari) + f" {testo_pubblico}"[:1900],
                    allowed_mentions=discord.AllowedMentions(
                        everyone=False, roles=False, users=[discord.Object(id=u) for u in destinatari]
                    ),
                )
                if puo_scrivere:
                    lancia_evento_vocale(guild_id, "promemoria", channel, [getattr(membro, "display_name", "")])
                if serie and not payload.get("ripeti"):
                    await promemoria_iscritti_repo.cancella_serie(serie)
                return
            except discord.HTTPException:
                pass

        logger.warning(
            "Impossibile consegnare il reminder dell'utente %s (server %s): "
            "DM chiusi e canale di fallback non disponibile.",
            user_id,
            guild_id,
        )

    # ================================================================
    # Comandi
    # ================================================================
    @comando_di_gruppo(
        "utility",
        nome="set",
        descrizione="Imposta un promemoria.",
        sottogruppo=SOTTOGRUPPO,
    )
    @app_commands.describe(
        duration="Tra quanto tempo, es. 30m, 2h, 7d",
        message="Il testo del promemoria",
        ripeti="Ripeti ogni..., es. 1d o 1w (minimo 30m)",
        nel_canale="Scrivilo in questo canale invece che in privato",
    )
    async def set_reminder(
        self,
        interaction: discord.Interaction,
        duration: app_commands.Range[str, 2, 10],
        message: TestoPromemoria,
        ripeti: app_commands.Range[str, 2, 10] | None = None,
        nel_canale: bool = False,
    ) -> None:
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return

        if not await db.is_module_active_for_guild(guild.id, MODULE_REMINDERS):
            await interaction.response.send_message(
                await testo_per(interaction, "ping_questo_modulo_non_attivo_su"),
                ephemeral=True,
            )
            return

        try:
            duration_seconds = parse_duration(duration)
            ripeti_secondi = parse_duration(ripeti) if ripeti else None
        except ValueError as exc:
            await interaction.response.send_message(testo_errore(exc, await lingua_interazione(interaction)), ephemeral=True)
            return
        if ripeti_secondi is not None and ripeti_secondi < MIN_RIPETIZIONE_SECONDI:
            await interaction.response.send_message(
                await testo_per(interaction, "reminders_un_promemoria_si_puo_ripetere"), ephemeral=True
            )
            return
        if nel_canale and not interaction.channel.permissions_for(interaction.user).send_messages:
            await interaction.response.send_message(
                await testo_per(interaction, "reminders_non_puoi_scrivere_in_questo"),
                ephemeral=True,
            )
            return
        in_sospeso = await scheduler.list_pending_for_user(
            interaction.user.id, REMINDER_ACTION_TYPE, MAX_PROMEMORIA_PER_UTENTE
        )
        if len(in_sospeso) >= MAX_PROMEMORIA_PER_UTENTE:
            await interaction.response.send_message(
                await testo_per(interaction, "reminders_puoi_avere_al_massimo_promemoria", v1=MAX_PROMEMORIA_PER_UTENTE),
                ephemeral=True,
            )
            return

        payload = {"message": message, "channel_id": interaction.channel.id}
        if ripeti_secondi is not None:
            payload["ripeti"] = ripeti_secondi
        if nel_canale or ripeti_secondi is not None:
            payload["serie"] = secrets.token_hex(6)  # lo stesso per tutte le ripetizioni: ci si iscrive a quello, e si evitano i doppioni
        if nel_canale:
            payload["nel_canale"] = True
        execute_at = datetime.now(timezone.utc) + timedelta(seconds=duration_seconds)
        action_id = await scheduler.schedule(
            guild_id=guild.id,
            user_id=interaction.user.id,
            action_type=REMINDER_ACTION_TYPE,
            execute_at=execute_at,
            payload=payload,
        )

        lingua = await lingua_interazione(interaction, pubblica=bool(nel_canale))
        testo = t("reminders_impostato", lingua, durata=format_duration(duration_seconds, lingua))
        if ripeti_secondi is not None:
            testo += t("reminders_poi_ogni", lingua, durata=format_duration(ripeti_secondi, lingua))
        testo += t("reminders_id_annulla", lingua, id=action_id)
        if nel_canale:
            # Pubblico, con il bottone per ricordarlo anche agli altri. Il testo l'ha scritto l'utente: nessuna menzione.
            pubblica_lingua = await lingua_interazione(interaction, pubblica=True)
            vista = BaseView(timeout=None)
            vista.add_item(BottoneRicordaAnche(payload["serie"], await testo_per(interaction, "reminders_bottone_ricorda", pubblica=True)))
            pubblico = await testo_per(
                interaction, "reminders_pubblico", pubblica=True, mention=interaction.user.mention,
                durata=format_duration(duration_seconds, pubblica_lingua), testo=message[:300], massimo=MAX_ISCRITTI,
            )
            if ripeti_secondi is not None:  # chi legge deve sapere che il promemoria torna
                pubblico += "\n" + await testo_per(interaction, "reminders_pubblico_ripete", pubblica=True, ogni=format_duration(ripeti_secondi, pubblica_lingua))
            await interaction.response.send_message(pubblico[:2000], view=vista, allowed_mentions=discord.AllowedMentions.none())
            return
        await interaction.response.send_message(testo, ephemeral=True)

    @comando_di_gruppo(
        "utility",
        nome="list",
        descrizione="Mostra i tuoi promemoria in sospeso.",
        sottogruppo=SOTTOGRUPPO,
    )
    async def list_reminders(self, interaction: discord.Interaction) -> None:
        azioni = await scheduler.list_pending_for_user(
            interaction.user.id, REMINDER_ACTION_TYPE
        )
        if not azioni:
            await interaction.response.send_message(
                await testo_per(interaction, "reminders_non_hai_promemoria_in_sospeso"), ephemeral=True
            )
            return

        righe = []
        lingua = await lingua_interazione(interaction)
        for azione in azioni:
            quando = f'{discord.utils.format_dt(azione["execute_at"], style="f")} ({discord.utils.format_dt(azione["execute_at"], style="R")})'
            testo = azione["payload"].get("message", t("reminders_nessun_testo", lingua))
            righe.append(f"`#{azione['id']}` {quando} — {testo}")  # UTL-101: giorno e ora esatti, nel fuso di chi guarda

        descrizione, _ = righe_entro_limite(righe, 4000)  # LIM-13: 4096 al massimo
        embed = discord.Embed(
            title=await testo_per(interaction, "reminders_tuoi_promemoria"),
            description=descrizione,
            color=discord.Color.blurple(),
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @comando_di_gruppo(
        "utility",
        nome="cancel",
        descrizione="Annulla un promemoria, o tutti i tuoi.",
        sottogruppo=SOTTOGRUPPO,
    )
    @app_commands.describe(
        reminder_id="ID del promemoria (mostrato da /utility reminder list)",
        tutti="Annulla tutti i tuoi promemoria",
    )
    async def cancel_reminder(
        self, interaction: discord.Interaction, reminder_id: int | None = None, tutti: bool = False
    ) -> None:
        if tutti:
            azioni = await scheduler.list_pending_for_user(interaction.user.id, REMINDER_ACTION_TYPE, 100)
            for azione in azioni:
                await scheduler.cancel(azione["id"])
                if azione["payload"].get("serie"):
                    await promemoria_iscritti_repo.cancella_serie(azione["payload"]["serie"])
            await interaction.response.send_message(await testo_per(interaction, "reminders_annullati_promemoria", v1=len(azioni)), ephemeral=True)
            return
        if reminder_id is None:
            await interaction.response.send_message(
                await testo_per(interaction, "reminders_indica_id_del_promemoria_oppure"), ephemeral=True
            )
            return

        azione = await scheduler.get_pending_action(reminder_id)
        if (
            azione is None
            or azione["action_type"] != REMINDER_ACTION_TYPE
            or azione["executed"]
        ):
            await interaction.response.send_message(
                await testo_per(interaction, "reminders_nessun_promemoria_trovato_con_questo"), ephemeral=True
            )
            return

        if azione["user_id"] != interaction.user.id and not await self._staff_del_server(interaction, azione):
            await interaction.response.send_message(
                await testo_per(interaction, "reminders_puoi_annullare_solo_tuoi_promemoria"), ephemeral=True
            )
            return

        await scheduler.cancel(reminder_id)
        if azione["payload"].get("serie"):
            await promemoria_iscritti_repo.cancella_serie(azione["payload"]["serie"])
        await interaction.response.send_message(await testo_per(interaction, "reminders_promemoria_annullato"), ephemeral=True)

    @staticmethod
    async def _staff_del_server(interaction: discord.Interaction, azione: dict) -> bool:
        """UTL-103: un admin del server può annullare i promemoria impostati nel suo server."""
        guild = interaction.guild
        return guild is not None and azione["guild_id"] == guild.id and await puo_usare(interaction, Livello.ADMIN)

    @comando_di_gruppo(
        "admin-messaggi",
        nome="promemoria",
        descrizione="Per lo staff: i promemoria impostati in questo server.",
    )
    async def server_reminders(self, interaction: discord.Interaction) -> None:
        guild = interaction.guild
        if guild is None or not await puo_usare(interaction, Livello.ADMIN):
            await interaction.response.send_message(await testo_per(interaction, "reminders_solo_gli_admin_del_server"), ephemeral=True)
            return
        azioni = await scheduler.list_pending_for_guild(guild.id, REMINDER_ACTION_TYPE, 100)
        if not azioni:
            await interaction.response.send_message(await testo_per(interaction, "reminders_nessun_promemoria_in_sospeso_in"), ephemeral=True)
            return
        righe = [
            f"`#{a['id']}` <@{a['user_id']}> {discord.utils.format_dt(a['execute_at'], style='R')} — "
            f"{str(a['payload'].get('message', ''))[:80]}"
            for a in azioni
        ]
        descrizione, _ = righe_entro_limite(righe, 4000)
        embed = discord.Embed(title=await testo_per(interaction, "reminders_promemoria_del_server"), description=descrizione, color=discord.Color.blurple())
        embed.set_footer(text=await testo_per(interaction, "reminders_per_annullarne_uno_utility_reminder"))
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    registry.register(
        PremiumModule(
            name=MODULE_REMINDERS,
            display_name="Reminders",
            category="utility",
            description="Promemoria personali con consegna via DM (fallback nel canale).",
            premium_capable=False,
        )
    )
    cog = RemindersCog(bot)
    await bot.add_cog(cog)
    bot.add_dynamic_items(BottoneRicordaAnche)
    scheduler.register_handler(REMINDER_ACTION_TYPE, cog.handle_reminder_fire)
