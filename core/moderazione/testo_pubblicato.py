"""
core/moderazione/testo_pubblicato.py
====================================
Il punto unico per i testi scritti da un utente e pubblicati dal bot: l'AutoMod non giudica i messaggi del bot, quindi
qui si toglie ciò che l'utente non potrebbe scrivere da solo. Niente link mascherati, link pericolosi, parole vietate e inviti.
Funzioni coperte: SPEC §6.21 (AMD-030), sicurezza B7
Dipende da: core/moderazione/controllo_link.py, core/automod/automod_parole_opzioni.py
"""

from __future__ import annotations

import discord

from core.automod_parole_opzioni import trova_nel_testo
from core.controllo_link import togli_link_pericolosi
from core.i18n import testo_per
from core.nome_filtri_logic import contiene_invito, link_in_chiaro, nome_inerte
from core.repositories.automod_repo import automod_repo

__all__ = ["link_in_chiaro", "nome_inerte", "testo_ammesso", "testo_ripubblicato"]


async def testo_ripubblicato(testo: str) -> str:
    """Un messaggio già scritto in un canale e mostrato di nuovo (snipe, bacheca): link in chiaro, senza quelli pericolosi."""
    pulito, _ = await togli_link_pericolosi(testo or "", solo_locale=True)
    return link_in_chiaro(pulito)


async def _vietato(interaction: discord.Interaction, testo: str) -> bool:
    server = interaction.guild
    if server is None:  # nei DM non ci sono regole di un server
        return False
    if isinstance(interaction.user, discord.Member) and interaction.user.guild_permissions.manage_guild:
        return False  # come l'AutoMod di Discord: chi gestisce il server non è filtrato
    if await trova_nel_testo(server.id, testo) is not None:
        return True
    return contiene_invito(testo) and (await automod_repo.get_config(server.id)).block_invites


async def testo_ammesso(interaction: discord.Interaction, testo: str) -> str | None:
    """
    Il testo pronto da pubblicare, o None se non è ammesso (e allora ha già risposto in privato). Solo liste locali: si può
    chiamare prima di `defer` senza far scadere l'interazione.
    """
    if await _vietato(interaction, testo):
        avviso = await testo_per(interaction, "testo_non_ammesso")
        invia = interaction.followup.send if interaction.response.is_done() else interaction.response.send_message
        await invia(avviso, ephemeral=True)
        return None
    return await testo_ripubblicato(testo)
