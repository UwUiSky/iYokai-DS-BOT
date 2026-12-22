"""
core/app/clip_bottone.py
========================
Il bottone «Qualità troppo bassa» sotto una clip condivisa (CL2, D159): persistente (DynamicItem), conta una segnalazione per
persona e risponde in privato, nella lingua di chi preme, con i consigli per una qualità migliore. La didascalia del messaggio
condiviso sta qui, così la usano insieme l'API del Desktop e la condivisione.
Funzioni coperte: SPEC D.14 (#108, D159)
Dipende da: core/app/clip_servizio.py
"""

from __future__ import annotations

import discord

from core import clip_servizio as servizio
from core.i18n import lingua_interazione, t
from core.ui_base import BaseView, _utente_o_server_in_blacklist


def didascalia(clip, autore: str, pagina: str, lingua: str) -> str:
    """Il testo sotto la clip condivisa: titolo, gioco, autore e (se c'è) la pagina."""
    chiave = "clip_didascalia_gioco" if clip["gioco"] else "clip_didascalia"
    testo = t(chiave, lingua, titolo=clip["titolo"], gioco=clip["gioco"], autore=autore, pagina=pagina)
    return testo.strip()[:1900]


class BottoneQualita(discord.ui.DynamicItem[discord.ui.Button], template=r"clip:q:(?P<id>[0-9]+)"):
    def __init__(self, clip_id: int, etichetta: str = "…") -> None:
        super().__init__(discord.ui.Button(label=etichetta[:80], style=discord.ButtonStyle.secondary, custom_id=f"clip:q:{clip_id}"))
        self.clip_id = clip_id

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["id"]))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return await super().interaction_check(interaction) and not await _utente_o_server_in_blacklist(interaction)

    async def callback(self, interaction: discord.Interaction) -> None:
        lingua = await lingua_interazione(interaction)
        esito = await servizio.segnala_qualita(self.clip_id, interaction.user.id)
        if esito is None:
            testo = t("clip_non_trovata", lingua)
        elif not esito[0]:
            testo = t("clip_qualita_gia", lingua, n=esito[1])
        else:
            testo = t("clip_qualita_risposta", lingua, n=esito[1])
        await interaction.response.send_message(testo, ephemeral=True)


def vista_clip(clip_id: int, lingua: str) -> BaseView:
    vista = BaseView(timeout=None)
    vista.add_item(BottoneQualita(clip_id, t("clip_bottone_qualita", lingua)))
    return vista
