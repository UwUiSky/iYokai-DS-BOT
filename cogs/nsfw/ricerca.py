"""
cogs/nsfw/ricerca.py
====================
Comandi dell'istanza NSFW: `/nsfw cerca` per i membri e `/nsfw-admin`
per lo staff (attiva, lista permessa, pubblicazione automatica, stato),
più il bottone «Segnala» sotto ogni contenuto. Si carica solo sul client
NSFW (core/nsfw/nsfw_bot.py): sul bot principale `setup` non fa nulla. Ogni comando chiede la
dichiarazione maggiorenne di chi lo usa (D195); `/nsfw-admin segnala-minorenne` ne fa a meno.
Funzioni coperte: SPEC §16.10 (NF-23, D195)
Dipende da: core/nsfw/nsfw_servizio.py, core/nsfw/nsfw_eta.py
"""

from __future__ import annotations

import inspect
import logging

import discord
from discord import app_commands
from discord.ext import commands

from core import altre_impostazioni_servizio as altre_servizio
from core import nsfw_eta as eta
from core import nsfw_servizio as servizio
from core.command_access import AccessoNegato
from core.config import config
from core.i18n import lingua_interazione, t, testo_per
from core.nsfw_bot import e_istanza_nsfw
from core.nsfw_filter_logic import MAX_TAG_PERMESSI, canale_ammesso
from core.ui_base import BaseView

logger = logging.getLogger("iyokai.nsfw")

ID_SEGNALA = "nsfw:segnala"
COMANDO_SEGNALA_MINORENNE = "segnala-minorenne"
AVVISO_ATTIVA = "nsfw_ricerca_avviso_attiva"  # chiave del testo di conferma: si traduce al momento dell'uso


class VistaSegnala(BaseView):
    """Bottone persistente sotto ogni contenuto: lo toglie e lo blocca in tutti i server."""

    def __init__(self, lingua: str = "it") -> None:
        super().__init__(timeout=None)
        self.segnala.label = t("nsfw_btn_segnala", lingua)

    @discord.ui.button(style=discord.ButtonStyle.danger, custom_id=ID_SEGNALA)
    async def segnala(self, interaction: discord.Interaction, _bottone: discord.ui.Button) -> None:
        # Database e cancellazione possono passare i 3 secondi di Discord: prima si risponde.
        await interaction.response.defer(ephemeral=True, thinking=True)
        messaggio = interaction.message
        esito = await servizio.segnala(messaggio.id, interaction.user.id) if messaggio else None
        if esito is None:
            await interaction.followup.send(await testo_per(interaction, "ricerca_questo_contenuto_non_nel_registro"), ephemeral=True)
            return
        try:
            await messaggio.delete()
        except discord.HTTPException:
            pass
        invio, ovunque = esito
        dove = await testo_per(interaction, "nsfw_ricerca_dove_tutti" if ovunque else "nsfw_ricerca_dove_questo")
        await interaction.followup.send(
            await testo_per(interaction, "nsfw_ricerca_contenuto_tolto_e_bloccato_se", dove=dove),
            ephemeral=True,
        )
        if ovunque:  # oltre il tetto niente DM all'owner: il bottone non diventa un modo per riempirgli i DM
            await _avvisa_owner(
                interaction.client, f"Contenuto NSFW segnalato e bloccato: {invio.fonte}/{invio.id_fonte}."
            )


def vista_pubblicazione(lingua: str = "it") -> discord.ui.View:
    return VistaSegnala(lingua)


async def _avvisa_owner(client: discord.Client, testo: str) -> None:
    try:
        owner = await client.fetch_user(config.OWNER_ID)
        await owner.send(testo[:2000])
    except discord.HTTPException:
        logger.info("Avviso all'owner non consegnato (nessun DM possibile dall'istanza NSFW).")


def _puo_gestire(interaction: discord.Interaction) -> bool:
    permessi = getattr(interaction.user, "guild_permissions", None)
    return bool(permessi and permessi.manage_guild)


class NsfwCog(commands.Cog):
    nsfw = app_commands.Group(
        name="nsfw", description="Contenuti per adulti, solo nei canali vietati ai minori.", guild_only=True, nsfw=True
    )
    admin = app_commands.Group(
        name="nsfw-admin",
        description="Impostazioni dell'istanza NSFW di questo server.",
        guild_only=True,
        nsfw=True,
        default_permissions=discord.Permissions(manage_guild=True),
    )

    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    async def _tag_permessi(self, interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
        if interaction.guild is None:
            return []
        config_server = await servizio.leggi(interaction.guild.id)
        cerca = current.lower().strip()
        return [app_commands.Choice(name=t, value=t) for t in config_server.tag_permessi if cerca in t][:25]

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        """D195: ogni comando chiede una dichiarazione maggiorenne e non bloccata di chi lo usa (il flag del canale resta)."""
        base = super().interaction_check(interaction)  # controllo base del Cog
        if inspect.isawaitable(base):
            base = await base
        if not base:
            return False
        if interaction.command is not None and interaction.command.name == COMANDO_SEGNALA_MINORENNE:
            return True  # proteggere un minorenne non chiede una dichiarazione
        stato = await eta.stato_di(interaction.user.id)
        if stato == eta.OK:
            return True
        raise AccessoNegato(messaggio=eta.testo_rifiuto(stato, await lingua_interazione(interaction)))

    # ---------------------------------------------------------------- membri
    @nsfw.command(name="cerca", description="Pubblica qui un contenuto con un tag permesso dal server.")
    @app_commands.describe(tag="Un tag della lista permessa del server")
    @app_commands.checks.cooldown(1, 15, key=lambda i: i.user.id)
    async def cerca(self, interaction: discord.Interaction, tag: app_commands.Range[str, 2, 32]) -> None:
        if not canale_ammesso(interaction.channel):
            await interaction.response.send_message(await testo_per(interaction, servizio.CANALE_NON_AMMESSO), ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        scelta = await servizio.scegli(interaction.guild.id, tag, lingua=await lingua_interazione(interaction))
        if isinstance(scelta, str):
            await interaction.followup.send(scelta, ephemeral=True)
            return
        esito = await servizio.pubblica(
            interaction.channel, scelta, vista_pubblicazione(await lingua_interazione(interaction, pubblica=True)), await lingua_interazione(interaction, pubblica=True),
        )
        await interaction.followup.send(await testo_per(interaction, "ricerca_pubblicato") if not isinstance(esito, str) else esito, ephemeral=True)

    cerca.autocomplete("tag")(_tag_permessi)

    # ---------------------------------------------------------------- staff
    async def _solo_staff(self, interaction: discord.Interaction) -> bool:
        if _puo_gestire(interaction):
            return True
        await interaction.response.send_message(await testo_per(interaction, "ricerca_serve_il_permesso_gestisci_server"), ephemeral=True)
        return False

    @admin.command(name="attiva", description="Accende o spegne l'istanza NSFW in questo server.")
    @app_commands.describe(accesa="Accesa o spenta", conferma="Confermo le regole sui contenuti per adulti")
    async def attiva(self, interaction: discord.Interaction, accesa: bool, conferma: bool = False) -> None:
        if not await self._solo_staff(interaction):
            return
        if accesa and not conferma:
            await interaction.response.send_message(await testo_per(interaction, "nsfw_ricerca_ripeti_il_comando_con_conferma", avviso_attiva=await testo_per(interaction, AVVISO_ATTIVA)), ephemeral=True)
            return
        await altre_servizio.imposta_istanza_nsfw(interaction.guild.id, accesa, conferma, interaction.user.id)
        testo = await testo_per(interaction, "nsfw_ricerca_istanza_accesa") if accesa else await testo_per(interaction, "nsfw_ricerca_istanza_nsfw_spenta_anche_le")
        await interaction.response.send_message(testo, ephemeral=True)

    @admin.command(name="tag-aggiungi", description="Aggiunge un tag alla lista permessa del server.")
    @app_commands.describe(tag="Il tag da permettere (2-32 caratteri)")
    async def tag_aggiungi(self, interaction: discord.Interaction, tag: app_commands.Range[str, 2, 32]) -> None:
        if not await self._solo_staff(interaction):
            return
        _ok, testo = await servizio.aggiungi_tag(interaction.guild.id, tag, await lingua_interazione(interaction))
        await interaction.response.send_message(testo, ephemeral=True)

    @admin.command(name="tag-togli", description="Toglie un tag dalla lista permessa del server.")
    @app_commands.describe(tag="Il tag da togliere")
    async def tag_togli(self, interaction: discord.Interaction, tag: app_commands.Range[str, 2, 32]) -> None:
        if not await self._solo_staff(interaction):
            return
        _ok, testo = await servizio.togli_tag(interaction.guild.id, tag, await lingua_interazione(interaction))
        await interaction.response.send_message(testo, ephemeral=True)

    tag_togli.autocomplete("tag")(_tag_permessi)

    @admin.command(name="autopost", description="Pubblica da solo in un canale vietato ai minori.")
    @app_commands.describe(
        canale="Canale vietato ai minori", tag="Tag della lista permessa (vuoto: uno a caso)", minuti="Ogni quanti minuti"
    )
    async def autopost(
        self,
        interaction: discord.Interaction,
        canale: discord.TextChannel,
        tag: app_commands.Range[str, 2, 32] | None = None,
        minuti: app_commands.Range[int, 30, 1440] = 120,
    ) -> None:
        if not await self._solo_staff(interaction):
            return
        _ok, testo = await servizio.imposta_autopost(interaction.guild.id, canale, tag, minuti, interaction.user.id, await lingua_interazione(interaction))
        await interaction.response.send_message(testo, ephemeral=True)

    autopost.autocomplete("tag")(_tag_permessi)

    @admin.command(name="autopost-ferma", description="Ferma la pubblicazione automatica (vuoto: tutte).")
    @app_commands.describe(canale="Il canale da fermare; vuoto per fermarle tutte")
    async def autopost_ferma(self, interaction: discord.Interaction, canale: discord.TextChannel | None = None) -> None:
        if not await self._solo_staff(interaction):
            return
        tolte = await servizio.ferma_autopost(interaction.guild.id, canale.id if canale else None)
        await interaction.response.send_message(await testo_per(interaction, "ricerca_pubblicazioni_automatiche_fermate", tolte=tolte), ephemeral=True)

    @admin.command(name=COMANDO_SEGNALA_MINORENNE, description="Segnala un account come minorenne: nel bot NSFW è bloccato subito.")
    @app_commands.describe(utente="Il membro da segnalare", motivo="Perché lo ritieni minorenne (fino a 512 caratteri)")
    @app_commands.checks.cooldown(3, 60, key=lambda i: i.user.id)
    async def segnala_minorenne(
        self, interaction: discord.Interaction, utente: discord.Member, motivo: app_commands.Range[str, 3, eta.MOTIVO_MAX]
    ) -> None:
        if not (_puo_gestire(interaction) or eta.e_staff_iyokai(interaction.user.id)):
            await interaction.response.send_message(await testo_per(interaction, "ricerca_serve_il_permesso_gestisci_server"), ephemeral=True)
            return
        if utente.bot:
            await interaction.response.send_message(await testo_per(interaction, "nsfw_eta_segnala_bot"), ephemeral=True)
            return
        await eta.segnala_minorenne(utente.id, interaction.user.id, interaction.guild.id, motivo)
        await interaction.response.send_message(
            await testo_per(interaction, "nsfw_eta_segnalato", utente=f"`{discord.utils.escape_markdown(utente.display_name)[:80]}`"),
            ephemeral=True, allowed_mentions=discord.AllowedMentions.none(),
        )

    @admin.command(name="stato", description="Mostra le impostazioni NSFW del server.")
    async def stato(self, interaction: discord.Interaction) -> None:
        if not await self._solo_staff(interaction):
            return
        config_server = await servizio.leggi(interaction.guild.id)
        autopost = await servizio.elenco_autopost(interaction.guild.id)
        embed = discord.Embed(title=await testo_per(interaction, "ricerca_istanza_nsfw"), color=discord.Color.dark_red())
        embed.add_field(name=await testo_per(interaction, "ricerca_stato"), value=await testo_per(interaction, "ricerca_accesa") if config_server.attivo else await testo_per(interaction, "ricerca_spenta"), inline=False)
        tag = ", ".join(f"`{t}`" for t in config_server.tag_permessi) or await testo_per(interaction, "nsfw_ricerca_nessuno")
        embed.add_field(
            name=await testo_per(interaction, "ricerca_lista_permessa", v1=len(config_server.tag_permessi), v2=MAX_TAG_PERMESSI), value=tag[:1024], inline=False
        )
        righe = [await testo_per(interaction, "nsfw_ricerca_ogni_min", channel_id=a.channel_id, tag=a.tag or await testo_per(interaction, "nsfw_ricerca_tag_a_caso"), intervallo_minuti=a.intervallo_minuti) for a in autopost]
        embed.add_field(name=await testo_per(interaction, "ricerca_pubblicazione_automatica"), value="\n".join(righe)[:1024] or await testo_per(interaction, "nsfw_ricerca_nessuna"), inline=False)
        embed.set_footer(text=await testo_per(interaction, "ricerca_la_lista_vietata_fissa_nel"))
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    """Solo sul client NSFW: il bot principale non riceve questi comandi."""
    if not e_istanza_nsfw(bot):
        return
    await bot.add_cog(NsfwCog(bot))
    bot.add_view(VistaSegnala())
