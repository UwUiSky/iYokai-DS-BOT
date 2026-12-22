"""
cogs/utility/desktop_licenze.py
===============================
La licenza di iYokai Desktop di una persona, gestita dall'owner (AG, D163, #108): `/owner desktop licenza` mostra lo stato, revoca
(spegne tutti i dispositivi), ripristina, cambia il limite dei dispositivi per piattaforma, Windows e Android (da 1 a 10, di base 2: D179) e il piano. Passa da
`core/app/desktop_licenze.py`, lo stesso punto del pannello (D16). Un account in blacklist ha già tutti i dispositivi spenti.
Funzioni coperte: SPEC D.16 (#108)
Dipende da: core/app/desktop_licenze.py, core/comandi/command_groups.py
"""

from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

from core import desktop_licenze as licenze
from core.command_groups import CogConGruppi, comando_di_gruppo
from core.config import config
from core.i18n import testo_per
from core import owner_totp
from core.owner_totp import CodiceTotp

_AZIONI = [app_commands.Choice(name=n, value=n) for n in licenze.AZIONI]
_PIANI = [app_commands.Choice(name=n, value=n) for n in ("gratis", "premium")]


class DesktopLicenzeCog(CogConGruppi, commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @comando_di_gruppo("owner", nome="licenza", descrizione="Licenza Desktop di una persona.",
                       sottogruppo=("desktop", "Licenze di iYokai Desktop"))
    @app_commands.describe(azione="Cosa fare", utente="La persona", motivo="Il motivo della revoca",
                           numero="Quanti dispositivi (1-10)", piano="Solo per il piano", codice="Codice TOTP")
    @app_commands.choices(azione=_AZIONI, piano=_PIANI)
    async def licenza(
        self, interaction: discord.Interaction, azione: app_commands.Choice[str], utente: discord.User,
        motivo: app_commands.Range[str, 1, 200] | None = None, numero: app_commands.Range[int, 1, 10] | None = None,
        piano: app_commands.Choice[str] | None = None, codice: CodiceTotp | None = None,
    ) -> None:
        if interaction.user.id != config.OWNER_ID:
            await interaction.response.send_message(await testo_per(interaction, "desktop_licenza_riservato"), ephemeral=True)
            return
        if not await owner_totp.richiedi(interaction, codice):
            return
        try:
            lic = await licenze.applica(
                azione.value, utente.id, interaction.user.id, motivo=motivo, numero=numero, piano=piano.value if piano else None
            )
        except licenze.ErroreLicenza as errore:
            chiave = {"limite_non_valido": "desktop_licenza_limite_non_valido", "piano_non_valido": "desktop_licenza_serve_piano"}.get(errore.codice)
            await interaction.response.send_message(await testo_per(interaction, chiave or "desktop_licenza_azione_non_valida"), ephemeral=True)
            return
        chiave = {
            "revoca": "desktop_licenza_revocata", "ripristina": "desktop_licenza_ripristinata", "limite": "desktop_licenza_limite_ok",
            "piano": "desktop_licenza_piano_ok", "stato": "desktop_licenza_stato",
        }[azione.value]
        stato = await testo_per(interaction, "desktop_licenza_s_" + lic["stato"])
        testo = await testo_per(
            interaction, chiave, utente=f"<@{utente.id}>", piano=lic["piano"], stato=stato, dispositivi=lic["dispositivi"],
            massimo=lic["max_dispositivi"], motivo=lic["motivo"] or "-",
        )
        await interaction.response.send_message(testo[:1900], ephemeral=True, allowed_mentions=discord.AllowedMentions.none())


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(DesktopLicenzeCog(bot))
