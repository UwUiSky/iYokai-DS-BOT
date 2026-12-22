"""
cogs/leveling/leveling.py
============================
Il cog dei livelli e dell'economia. Qui restano avvio, chiusura e lettura delle impostazioni; ogni argomento sta nel suo
file: `_guadagno_xp.py` (XP, annunci, premi), `_livelli.py`, `_monete.py`, `_negozio.py`, `_gilde.py`, `_giveaway.py`,
`_impostazioni.py`; `_comune.py` ha ciò che serve a tutti. Modulo sempre gratuito.
Funzioni coperte: SPEC §15, §22.14, §23.6
"""

from __future__ import annotations

import discord
from discord.ext import commands

from core.command_groups import CogConGruppi, togli_comandi_del_cog
from core.bounded_cache import BoundedCache
from core.repositories.leveling_settings_repo import leveling_settings_repo
from core.moneta_server import aggiungi_moneta
from core import economia_autolavoro
from core.leveling_logic import ConfigLivelli
from core.premium import PremiumModule, registry
from cogs.leveling._comune import MODULE_LEVELING, logger
from cogs.leveling._gilde import BottoneInvitoClan
from cogs.leveling._guadagno_xp import GuadagnoXp
from cogs.leveling._livelli import ComandiLivelli
from cogs.leveling._monete import ComandiMonete
from cogs.leveling._negozio import ComandiNegozio
from cogs.leveling._gilde import ComandiGilde
from cogs.leveling._impostazioni import ComandiImpostazioni
from cogs.leveling._giveaway import ComandiGiveaway


class LevelingCog(
    GuadagnoXp, ComandiLivelli, ComandiMonete, ComandiNegozio, ComandiGilde, ComandiImpostazioni, ComandiGiveaway,
    CogConGruppi, commands.Cog,
):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._colori_icona: BoundedCache[tuple, str] = BoundedCache(max_size=500)
        self._ultimo_drop: dict[int, float] = {}  # ECO-053: pausa tra due drop, per server
        self._voice_xp_tick.start()
        self._scadenza_ruoli_shop.start()
        self._ripara_gilde.start()

    def cog_unload(self) -> None:
        self._voice_xp_tick.cancel()
        self._scadenza_ruoli_shop.cancel()
        self._ripara_gilde.cancel()
        togli_comandi_del_cog(self)

    async def _config(self, guild_id: int) -> ConfigLivelli:
        """
        Le impostazioni dei livelli del server. Se il database non risponde
        valgono i valori di sempre: un guasto qui non deve fermare l'XP.
        """
        try:
            return await leveling_settings_repo.get_config(guild_id)
        except Exception:
            logger.warning("Impostazioni dei livelli non lette per %s: uso quelle di base.", guild_id)
            return ConfigLivelli()

    async def _con_moneta(self, embed: discord.Embed, guild_id: int) -> discord.File:
        """D38: miniatura della moneta del server sull'embed; il file va passato a `file=`."""
        try:
            immagine = await leveling_settings_repo.get_immagine_moneta(guild_id)
        except Exception:
            logger.warning("Immagine della moneta non letta per %s: uso quella di iYokai.", guild_id)
            immagine = None
        return aggiungi_moneta(embed, immagine)

    async def _moneta(self, guild_id: int) -> str:
        """ECO-001: come questo server chiama la moneta (di base «coin»)."""
        return (await self._config(guild_id)).impostazioni.currency_name


async def setup(bot: commands.Bot) -> None:
    registry.register(
        PremiumModule(
            name=MODULE_LEVELING,
            display_name="Livelli & Economia",
            category="leveling",
            description="XP, livelli, daily/work/pay, classifiche mensili e all-time.",
            premium_capable=False,
        )
    )
    registry.register(
        PremiumModule(
            name=economia_autolavoro.MODULO_AUTOLAVORO,
            display_name="Lavoro automatico",
            category="leveling",
            description="Il lavoro di `/monete work` si fa da solo ogni 4 ore per chi lo accende.",
        )
    )
    # Gli inviti in gilda devono funzionare anche dopo un riavvio.
    bot.add_dynamic_items(BottoneInvitoClan)
    await bot.add_cog(LevelingCog(bot))
