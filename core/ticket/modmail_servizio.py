"""
core/ticket/modmail_servizio.py
===============================
Il punto unico (D16) per accendere o spegnere il ModMail: la categoria dove nascono i canali dello staff. Lo usano `/admin-ticket modmail attiva`
e la pagina «Pannelli dei ticket» del sito. Errori: `ErroreTesto` con la chiave del testo.
Funzioni coperte: SPEC §24.15 (WP1, #91), §13 (ModMail)
Dipende da: core/repositories/modmail_repo.py, core/ticket/ticket_setup.py
"""

from __future__ import annotations

import discord

from core import ticket_setup
from core.i18n import ErroreTesto
from core.repositories.modmail_repo import modmail_repo


async def imposta_modmail(guild: discord.Guild, categoria_id: int | None, autore_id: int | None) -> discord.CategoryChannel | None:
    """Accende il ModMail nella categoria `categoria_id` (deve essere una categoria di questo server); None lo spegne."""
    if categoria_id is None:
        await modmail_repo.imposta_categoria(guild.id, None)
        return None
    categoria = ticket_setup.categoria_del_server(guild, categoria_id)
    if categoria is None:
        raise ErroreTesto("modmail_per_accendere_il_modmail_scegli")
    await modmail_repo.imposta_categoria(guild.id, categoria.id, autore_id)
    return categoria
