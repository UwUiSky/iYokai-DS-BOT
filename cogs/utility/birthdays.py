"""
cogs/utility/birthdays.py
=========================
Compleanni (NF-26, SPEC §23.4): ogni utente registra giorno e mese (niente anno) e può
cancellarli; il giorno giusto il bot fa gli auguri in un canale e può dare un ruolo per 24 ore.
Comandi: `/utility-server compleanno imposta|rimuovi` (utente), `/admin-moduli compleanni canale|ruolo` (admin).
Il giro è in core/utilita/birthday_worker.py ed è ospitato da questo cog.
Funzioni coperte: SPEC §23 (NF-26); catalogo #128 UTL-156, 157, 161, 162 (r2utl)
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

import discord
from discord import app_commands
from discord.ext import commands

from core.admin_mentions_logic import utente_puo_pingare_ruoli
from core.birthday_logic import MAX_MESSAGGIO, data_valida
from core.birthday_worker import BIRTHDAY_ROLE_ACTION_TYPE, MODULE_BIRTHDAYS, BirthdayWorker
from core.command_groups import CogConGruppi, comando_di_gruppo, SOTTOGRUPPI
from core.database import db
from core.i18n import testo_per
from core.premium import PremiumModule, registry
from core.repositories.birthday_repo import birthday_repo
from core.role_safety import check_role_assignable
from core.scheduler import scheduler
from core.giro_periodico import giro_periodico
from core.motivi_salvati import motivo_registro

logger = logging.getLogger("iyokai.birthdays")

_SG_COMPLEANNO = ("compleanno", "Il tuo compleanno")
_SG_COMPLEANNI = ("compleanni", "Auguri di compleanno del server")
_NESSUNA_MENZIONE = discord.AllowedMentions.none()
PER_PAGINA = 15
_MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
         "settembre", "ottobre", "novembre", "dicembre")


class BirthdaysCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._worker = BirthdayWorker(birthday_repo, scheduler)

        @giro_periodico(minutes=30)
        async def _giro() -> None:
            await self._worker.tick(self.bot)

        @_giro.before_loop
        async def _prima() -> None:
            await self.bot.wait_until_ready()

        self._giro = _giro

    async def cog_load(self) -> None:
        await super().cog_load()
        if not self._giro.is_running():
            self._giro.start()

    async def cog_unload(self) -> None:
        self._giro.cancel()
        await super().cog_unload()

    async def handle_ruolo_scaduto(self, guild_id: int, user_id: int, payload: dict) -> None:
        """Handler dello scheduler: toglie il ruolo del compleanno dopo 24 ore."""
        guild = self.bot.get_guild(guild_id)
        role_id = payload.get("role_id")
        if guild is None or role_id is None:
            return
        membro, ruolo = guild.get_member(user_id), guild.get_role(role_id)
        if membro is None or ruolo is None or ruolo not in membro.roles:
            return
        await membro.remove_roles(ruolo, reason=await motivo_registro(guild, "reg_birthdays_compleanno_finito"))

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member) -> None:
        """Chi esce dal server perde il compleanno registrato (dato personale, NF-04)."""
        if member.bot:
            return
        try:
            await birthday_repo.remove_birthday(member.guild.id, member.id)
        except Exception:
            logger.exception("Errore nel cancellare il compleanno di %s", member.id)

    async def _pronto(self, interaction: discord.Interaction) -> bool:
        if interaction.guild is None:
            await interaction.response.send_message(
                await testo_per(interaction, "guild_only_command"), ephemeral=True
            )
            return False
        if not await db.is_module_active_for_guild(interaction.guild.id, MODULE_BIRTHDAYS):
            await interaction.response.send_message(
                await testo_per(interaction, "ping_questo_modulo_non_attivo_su"),
                ephemeral=True,
            )
            return False
        return True

    # ---- utente
    @comando_di_gruppo("utility-server", nome="imposta", descrizione="Registra il tuo compleanno (solo giorno e mese).", sottogruppo=SOTTOGRUPPI["utility-server compleanno"])
    @app_commands.describe(giorno="Il giorno", mese="Il mese (1-12)")
    async def imposta(
        self,
        interaction: discord.Interaction,
        giorno: app_commands.Range[int, 1, 31],
        mese: app_commands.Range[int, 1, 12],
    ) -> None:
        if not await self._pronto(interaction):
            return
        if not data_valida(giorno, mese):
            await interaction.response.send_message(await testo_per(interaction, "birthdays_il_non_esiste", giorno=giorno, p2=_MESI[mese - 1]), ephemeral=True)
            return
        await birthday_repo.set_birthday(interaction.guild.id, interaction.user.id, giorno, mese)
        await interaction.response.send_message(
            await testo_per(interaction, "birthdays_compleanno_registrato_non_salvo_l_anno", giorno=giorno, p2=_MESI[mese - 1]),
            ephemeral=True,
        )

    @comando_di_gruppo("utility-server", nome="rimuovi", descrizione="Cancella il tuo compleanno.", sottogruppo=SOTTOGRUPPI["utility-server compleanno"])
    async def rimuovi(self, interaction: discord.Interaction) -> None:
        if not await self._pronto(interaction):
            return
        fatto = await birthday_repo.remove_birthday(interaction.guild.id, interaction.user.id)
        await interaction.response.send_message(
            await testo_per(interaction, "birthdays_compleanno_cancellato") if fatto else await testo_per(interaction, "birthdays_non_avevi_un_compleanno_registrato"), ephemeral=True
        )

    @comando_di_gruppo("utility-server", nome="mostra", descrizione="Mostra il tuo compleanno o quello di un membro.", sottogruppo=SOTTOGRUPPI["utility-server compleanno"])
    @app_commands.describe(membro="Di chi (vuoto = il tuo)")
    async def mostra(self, interaction: discord.Interaction, membro: discord.Member | None = None) -> None:
        if not await self._pronto(interaction):
            return
        if membro is not None and membro.id != interaction.user.id:
            data = await birthday_repo.get_birthday(interaction.guild.id, membro.id)
            testo = (
                await testo_per(interaction, "birthdays_di_membro", mention=membro.mention, giorno=data[0], mese=_MESI[data[1] - 1])
                if data else await testo_per(interaction, "birthdays_membro_senza", mention=membro.mention)
            )
            await interaction.response.send_message(testo, ephemeral=True, allowed_mentions=_NESSUNA_MENZIONE)
            return
        data = await birthday_repo.get_birthday(interaction.guild.id, interaction.user.id)
        await interaction.response.send_message(
            await testo_per(interaction, "birthdays_hai_registrato_il", p1=data[0], p2=_MESI[data[1] - 1]) if data else await testo_per(interaction, "birthdays_non_hai_registrato_nessun_compleanno"),
            ephemeral=True,
        )

    @comando_di_gruppo("utility-server", nome="prossimi", descrizione="I prossimi compleanni del server.", sottogruppo=SOTTOGRUPPI["utility-server compleanno"])
    @app_commands.describe(pagina="Quale pagina (15 compleanni per pagina)")
    async def prossimi(self, interaction: discord.Interaction, pagina: app_commands.Range[int, 1, 100] = 1) -> None:
        if not await self._pronto(interaction):
            return
        guild = interaction.guild
        totale = await birthday_repo.conta(guild.id)
        if not totale:
            await interaction.response.send_message(await testo_per(interaction, "birthdays_nessuno_registrato"), ephemeral=True)
            return
        pagine = -(-totale // PER_PAGINA)
        p = min(pagina, pagine)
        voci = await birthday_repo.prossimi(guild.id, datetime.now(timezone.utc).date(), PER_PAGINA, (p - 1) * PER_PAGINA)
        righe = [f"**{g} {_MESI[m - 1]}** — <@{u}>" for u, g, m in voci]
        embed = discord.Embed(
            title=await testo_per(interaction, "birthdays_prossimi_titolo"), description="\n".join(righe)[:4000], color=discord.Color.blurple()
        )
        embed.set_footer(text=await testo_per(interaction, "birthdays_prossimi_pagina", p=p, n=pagine, tot=totale))
        await interaction.response.send_message(embed=embed, ephemeral=True, allowed_mentions=_NESSUNA_MENZIONE)

    # ---- admin
    @comando_di_gruppo("admin-moduli", nome="membro", descrizione="Registra il compleanno di un membro (solo giorno e mese).", sottogruppo=_SG_COMPLEANNI)
    @app_commands.describe(membro="Di chi", giorno="Il giorno", mese="Il mese (1-12)")
    async def membro(
        self,
        interaction: discord.Interaction,
        membro: discord.Member,
        giorno: app_commands.Range[int, 1, 31],
        mese: app_commands.Range[int, 1, 12],
    ) -> None:
        if not await self._pronto(interaction):
            return
        if membro.bot:
            await interaction.response.send_message(await testo_per(interaction, "birthdays_non_per_bot"), ephemeral=True)
            return
        if not data_valida(giorno, mese):
            await interaction.response.send_message(await testo_per(interaction, "birthdays_il_non_esiste", giorno=giorno, p2=_MESI[mese - 1]), ephemeral=True)
            return
        await birthday_repo.set_birthday(interaction.guild.id, membro.id, giorno, mese, inserito_da=interaction.user.id)
        await interaction.response.send_message(
            await testo_per(interaction, "birthdays_registrato_da_staff", mention=membro.mention, giorno=giorno, mese=_MESI[mese - 1]),
            ephemeral=True, allowed_mentions=_NESSUNA_MENZIONE,
        )

    @comando_di_gruppo("admin-moduli", nome="canale", descrizione="Scegli il canale degli auguri (vuoto per spegnerli).", sottogruppo=_SG_COMPLEANNI)
    @app_commands.describe(
        canale="Dove fare gli auguri",
        messaggio=f"Il testo, con {{users}} al posto dei festeggiati (massimo {MAX_MESSAGGIO} caratteri)",
    )
    async def canale(
        self,
        interaction: discord.Interaction,
        canale: discord.TextChannel | None = None,
        messaggio: app_commands.Range[str, 1, MAX_MESSAGGIO] | None = None,
    ) -> None:
        if not await self._pronto(interaction):
            return
        if canale is None:
            await birthday_repo.set_channel(interaction.guild.id, None, None, False)
            await interaction.response.send_message(await testo_per(interaction, "birthdays_auguri_di_compleanno_spenti"), ephemeral=True)
            return
        permessi = canale.permissions_for(interaction.guild.me)
        if not (permessi.view_channel and permessi.send_messages):
            await interaction.response.send_message(
                await testo_per(interaction, "birthdays_in_al_bot_servono_permessi", mention=canale.mention),
                ephemeral=True, allowed_mentions=_NESSUNA_MENZIONE,
            )
            return
        await birthday_repo.set_channel(
            interaction.guild.id, canale.id, messaggio, utente_puo_pingare_ruoli(interaction.user)
        )
        await interaction.response.send_message(
            await testo_per(interaction, "birthdays_auguri_in_un_solo_messaggio", mention=canale.mention),
            ephemeral=True, allowed_mentions=_NESSUNA_MENZIONE,
        )

    @comando_di_gruppo("admin-moduli", nome="stato", descrizione="Come sono impostati gli auguri di compleanno.", sottogruppo=_SG_COMPLEANNI)
    async def stato(self, interaction: discord.Interaction) -> None:
        if not await self._pronto(interaction):
            return
        c = await birthday_repo.get_config(interaction.guild.id)
        testo = await testo_per(
            interaction, "birthdays_stato", canale=f"<#{c.channel_id}>" if c.channel_id else "-",
            ruolo=f"<@&{c.role_id}>" if c.role_id else "-", registrati=await birthday_repo.conta(interaction.guild.id),
            messaggio=discord.utils.escape_markdown(c.message)[:300] if c.message else "-")
        await interaction.response.send_message(testo[:2000], ephemeral=True, allowed_mentions=_NESSUNA_MENZIONE)

    @comando_di_gruppo("admin-moduli", nome="ruolo", descrizione="Un ruolo per 24 ore a chi compie gli anni (vuoto per toglierlo).", sottogruppo=_SG_COMPLEANNI)
    @app_commands.describe(ruolo="Il ruolo del compleanno")
    async def ruolo(self, interaction: discord.Interaction, ruolo: discord.Role | None = None) -> None:
        if not await self._pronto(interaction):
            return
        if ruolo is not None:
            motivo = check_role_assignable(interaction.guild, ruolo, interaction.user, self_service=True)
            if motivo is not None:
                await interaction.response.send_message(motivo, ephemeral=True)
                return
        await birthday_repo.set_role(interaction.guild.id, ruolo.id if ruolo else None)
        await interaction.response.send_message(
            await testo_per(interaction, "birthdays_il_ruolo_durera_ore", mention=ruolo.mention) if ruolo else await testo_per(interaction, "birthdays_nessun_ruolo_di_compleanno"),
            ephemeral=True, allowed_mentions=_NESSUNA_MENZIONE,
        )


async def setup(bot: commands.Bot) -> None:
    registry.register(
        PremiumModule(
            name=MODULE_BIRTHDAYS,
            display_name="Compleanni",
            category="community",
            description="Auguri nel canale il giorno del compleanno e ruolo per 24 ore.",
            premium_capable=False,
        )
    )
    cog = BirthdaysCog(bot)
    await bot.add_cog(cog)
    scheduler.register_handler(BIRTHDAY_ROLE_ACTION_TYPE, cog.handle_ruolo_scaduto)
