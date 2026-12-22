"""
cogs/automod/automod.py
=======================
Il cog AutoMod (sempre gratuito). Qui restano avvio e lavori a tempo; ogni argomento sta nel suo file:
`_sync.py` (le regole AutoMod di Discord), `_segnali.py` (cosa si misura di un messaggio), `_controllo.py` (ascolto dei messaggi
e regole), `_comandi_parole.py`, `_comandi_filtri.py`, `_comandi_regole.py`; `_comune.py` ha ciò che serve a tutti.
Funzioni coperte: SPEC §6 (M 2.1-2.7, D35, catalogo AMD), §23 (NF-31, SIC-042)
"""

from __future__ import annotations

from discord.ext import commands

from cogs.automod._comandi_filtri import ComandiFiltri
from cogs.automod._comandi_parole import ComandiParole
from cogs.automod._comandi_regole import ComandiRegole
from cogs.automod._comune import MODULE_AUTOMOD
from cogs.automod._controllo import ControlloMessaggi
from core import automod_azioni as azioni_motore
from core.automod_decisioni import BottoneDecisione
from core.automod_parole_logic import MessaggiBrevi
from core.command_groups import CogConGruppi
from core.premium import PremiumModule, registry
from core.scheduler import scheduler


class AutomodCog(ComandiParole, ComandiFiltri, ComandiRegole, ControlloMessaggi, CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._sync_inviti_in_attesa: set[int] = set()
        self._brevi = MessaggiBrevi()  # AMD-014: parola divisa in piu' messaggi

    async def fine_ruolo_a_tempo(self, guild_id: int, user_id: int, payload: dict) -> None:
        await azioni_motore.gestisci_ruolo_fine(self.bot, guild_id, user_id, payload)

    async def fine_slowmode_a_tempo(self, guild_id: int, user_id: int, payload: dict) -> None:
        await azioni_motore.gestisci_slowmode_fine(self.bot, guild_id, user_id, payload)

    async def fine_permessi_a_tempo(self, guild_id: int, user_id: int, payload: dict) -> None:
        await azioni_motore.gestisci_permessi_fine(self.bot, guild_id, user_id, payload)


async def setup(bot: commands.Bot) -> None:
    registry.register(
        PremiumModule(
            name=MODULE_AUTOMOD,
            display_name="AutoMod",
            category="automod",
            description="Filtri base: parole vietate e blocco inviti, sincronizzati con l'AutoMod nativo di Discord.",
            premium_capable=False,
        )
    )
    cog = AutomodCog(bot)
    await bot.add_cog(cog)
    bot.add_dynamic_items(BottoneDecisione)
    scheduler.register_handler(azioni_motore.AZIONE_RUOLO_FINE, cog.fine_ruolo_a_tempo)
    scheduler.register_handler(azioni_motore.AZIONE_SLOWMODE_FINE, cog.fine_slowmode_a_tempo)
    scheduler.register_handler(azioni_motore.AZIONE_PERMESSI_FINE, cog.fine_permessi_a_tempo)
