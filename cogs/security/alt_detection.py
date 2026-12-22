"""
cogs/security/alt_detection.py
==============================
Account doppi trovati dalla verifica web (NF-21): l'avviso allo staff nel
canale del log della verifica e `/admin-sicurezza alt elenco`. Nessun ban
automatico: decide lo staff. La verifica dalla pagina e il confronto delle
impronte stanno in `core/web/panel_bridge.py` e `core/sicurezza/alt_detection_logic.py`.
Funzioni coperte: SPEC §4.2, §4.3 (NF-21), VER-023 (ruolo avvisato)
"""

from __future__ import annotations

import logging

import discord
from discord.ext import commands

from cogs.moderation._shared import ensure_module_enabled
from core.database import db
from core.i18n import lingua_interazione, lingua_risposta, t
from core.alt_detection_logic import GIORNI_DOPPI, Doppio, testo_avviso
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.repositories.fingerprint_repo import MAX_ELENCO, fingerprint_repo
from core.repositories.verify_repo import verify_repo

logger = logging.getLogger("iyokai.alt_detection")

MODULO_VERIFY = "verify"
SETTING_RUOLO_AVVISO_ALT = "verify_alt_ruolo_id"  # VER-023 (scritto da `verify opzioni`)
SOTTOGRUPPO = ("alt", "Account doppi trovati dalla verifica web.")


async def avvisa_staff(guild: discord.Guild, membro: discord.Member, doppi: list[Doppio]) -> bool:
    """Manda l'avviso nel canale del log della verifica. False se non c'è o non si può scrivere."""
    config = await verify_repo.get_config(guild.id)
    canale = guild.get_channel(config.log_channel_id) if config.log_channel_id else None
    if not isinstance(canale, discord.TextChannel):
        return False
    lingua = await lingua_risposta(guild.id, pubblica=True)
    embed = discord.Embed(
        title=t("alt_titolo_avviso", lingua),
        description=testo_avviso(membro.mention, membro.id, doppi, lingua=lingua)[:4096],
        color=discord.Color.orange(),
    )
    try:
        ruolo_id = await db.get_guild_setting(guild.id, SETTING_RUOLO_AVVISO_ALT)
    except Exception:  # un ruolo non letto non deve fermare l'avviso
        ruolo_id = None
    ruolo = guild.get_role(ruolo_id) if isinstance(ruolo_id, int) and not isinstance(ruolo_id, bool) else None
    if ruolo is not None and ruolo.is_default():
        ruolo = None
    menzioni = discord.AllowedMentions(
        everyone=False, users=False, replied_user=False, roles=[ruolo] if ruolo is not None else False
    )
    try:
        await canale.send(content=ruolo.mention if ruolo is not None else None, embed=embed, allowed_mentions=menzioni)
    except discord.HTTPException:
        logger.warning("Avviso dei doppi non inviato nel server %s.", guild.id)
        return False
    return True


def embed_elenco(righe, lingua: str = "it") -> discord.Embed:
    embed = discord.Embed(title=t("alt_titolo_elenco", lingua), color=discord.Color.orange())
    if not righe:
        embed.description = t("alt_nessun_doppio", lingua)
        return embed
    embed.description = "\n".join(
        f"<t:{int(r['trovato_il'].timestamp())}:d> <@{r['user_id']}> ↔ <@{r['altro_user_id']}> "
        f"(`{r['user_id']}` · `{r['altro_user_id']}`): **{r['livello']}**"
        for r in righe
    )[:4096]
    embed.set_footer(text=t("alt_footer", lingua, max_elenco=MAX_ELENCO, giorni_doppi=GIORNI_DOPPI))
    return embed


class AltDetectionCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member) -> None:
        """D184: chi entra con IP o impronta già note di un bannato dalla rete: ban esteso o quarantena (solo con la verifica accesa)."""
        try:
            attivo = await db.is_module_active_for_guild(member.guild.id, MODULO_VERIFY)
        except Exception:
            return
        if attivo:
            from core import secondi_account

            await secondi_account.controlla(member.guild, member)

    @comando_di_gruppo(
        "admin-sicurezza", nome="elenco", descrizione="Gli account doppi trovati dalla verifica web.", sottogruppo=SOTTOGRUPPO
    )
    async def elenco_cmd(self, interaction: discord.Interaction) -> None:
        if not await ensure_module_enabled(interaction, MODULO_VERIFY):
            return
        righe = await fingerprint_repo.elenco_doppi(interaction.guild.id)
        await interaction.response.send_message(
            embed=embed_elenco(righe, await lingua_interazione(interaction)), ephemeral=True, allowed_mentions=discord.AllowedMentions.none()
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AltDetectionCog(bot))
