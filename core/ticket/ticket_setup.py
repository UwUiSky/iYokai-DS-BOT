"""
core/ticket/ticket_setup.py
===========================
Il punto unico (D16) della configurazione di base dei ticket: categoria dei canali, ruolo di supporto storico, profilo Roblox acceso
e ruoli di supporto con il loro livello. Lo usano `/admin-ticket setup`, `/admin-ticket ruolo aggiungi|togli` e la pagina
«Ticket: impostazioni» del pannello. Chi chiama ha già controllato il permesso. Gli esiti sono codici (`Esito`), mai frasi.
Funzioni coperte: SPEC §13 (TKT-088, §13.13), SPEC §24.15 (WP1, #91)
Dipende da: core/base/database.py, core/ticket/ticket_roblox.py, core/repositories/ticket_repo.py
"""

from __future__ import annotations

import enum

import discord

from core import ticket_roblox
from core.database import db
from core.repositories.ticket_repo import ticket_repo
from core.ticket_logic import LIVELLO_ADDETTO, LIVELLO_ADMIN

SETTING_CATEGORIA = "ticket_category_id"
SETTING_RUOLO = "ticket_support_role_id"
SETTING_RUOLI = "ticket_support_role_ids"
MAX_RUOLI_SUPPORTO = 25
LIVELLI = (LIVELLO_ADDETTO, LIVELLO_ADMIN)


class Esito(enum.Enum):
    OK = "ok"
    CATEGORIA_NON_VALIDA = "categoria_non_valida"
    RUOLO_NON_VALIDO = "ruolo_non_valido"
    SENZA_CHIAVE = "senza_chiave"  # il profilo Roblox si accende solo con la chiave Bloxlink
    LIVELLO_NON_VALIDO = "livello_non_valido"
    TROPPI_RUOLI = "troppi_ruoli"
    NON_C_ERA = "non_c_era"


def categoria_del_server(guild: discord.Guild, categoria_id: int | None) -> discord.CategoryChannel | None:
    """La categoria con questo ID, solo se è davvero una categoria di questo server."""
    trovata = guild.get_channel(categoria_id) if categoria_id is not None else None
    return trovata if isinstance(trovata, discord.CategoryChannel) else None


def ruolo_del_server(guild: discord.Guild, ruolo_id: int | None) -> discord.Role | None:
    """Il ruolo con questo ID, se è di questo server e non è @everyone."""
    if ruolo_id is None or ruolo_id == guild.id:
        return None
    return guild.get_role(ruolo_id)


async def imposta_configurazione(
    guild: discord.Guild, categoria: discord.CategoryChannel, ruolo: discord.Role | None, roblox: bool | None, changed_by: int | None
) -> Esito:
    """Categoria dei ticket, ruolo di supporto storico (facoltativo) e profilo Roblox. Prima si controlla, poi si scrive."""
    if roblox and not await ticket_roblox.disponibile(guild.id):
        return Esito.SENZA_CHIAVE
    await db.set_guild_setting(guild.id, SETTING_CATEGORIA, categoria.id, changed_by=changed_by)
    if ruolo is not None:
        await db.set_guild_setting(guild.id, SETTING_RUOLO, ruolo.id, changed_by=changed_by)
    if roblox is not None:
        await db.set_guild_setting(guild.id, ticket_roblox.SETTING_ACCESO, roblox, changed_by=changed_by)
    return Esito.OK


async def aggiungi_ruolo_supporto(guild: discord.Guild, ruolo: discord.Role, livello: str | None, changed_by: int | None) -> Esito:
    """Aggiunge un ruolo di supporto (e il suo livello, se dato)."""
    if livello is not None and livello not in LIVELLI:
        return Esito.LIVELLO_NON_VALIDO
    attuali = list(await db.get_guild_setting(guild.id, SETTING_RUOLI, default=[]))
    if ruolo.id not in attuali:
        if len(attuali) >= MAX_RUOLI_SUPPORTO:
            return Esito.TROPPI_RUOLI
        attuali.append(ruolo.id)
        await db.set_guild_setting(guild.id, SETTING_RUOLI, attuali, changed_by=changed_by)
    if livello is not None:
        await ticket_repo.imposta_livello_ruolo(guild.id, ruolo.id, livello)
    return Esito.OK


async def togli_ruolo_supporto(guild_id: int, ruolo_id: int, changed_by: int | None) -> Esito:
    """Toglie il ruolo dalla lista e dal ruolo storico. `NON_C_ERA` se non era un ruolo di supporto."""
    rimosso = False
    attuali = list(await db.get_guild_setting(guild_id, SETTING_RUOLI, default=[]))
    if ruolo_id in attuali:
        attuali.remove(ruolo_id)
        await db.set_guild_setting(guild_id, SETTING_RUOLI, attuali, changed_by=changed_by)
        rimosso = True
    await ticket_repo.togli_livello_ruolo(guild_id, ruolo_id)
    # Il ruolo può essere anche quello «storico» di `/admin-ticket setup`: la chiave si toglie del tutto (un `null` sarebbe poi rifiutato dall'import).
    if await db.get_guild_setting(guild_id, SETTING_RUOLO) == ruolo_id:
        await db.remove_guild_setting(guild_id, SETTING_RUOLO, changed_by)
        rimosso = True
    return Esito.OK if rimosso else Esito.NON_C_ERA
