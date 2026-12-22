"""
core/sicurezza/security_access.py
=================================
Controllo premium per i listener dei moduli di sicurezza (spam-trap,
anti-nuke, anti-raid, ban globale, heatmap). I comandi usano il
decorator `requires_module` di core/abbonamenti/premium.py; un listener non ha
un'interazione, quindi chiede qui se il server può usare il modulo.
Funzioni coperte: SPEC §3.3
"""

from __future__ import annotations

import discord

from core.i18n import testo_per

from core.security_logic import AntiNukeConfig, is_extra_owner


# Ruoli staff esentati dalla Spam Trap (impostazione per server in
# guild_config.settings); contano anche come esenti dal ban globale.
SETTING_STAFF_ROLES = "spam_trap_staff_role_ids"


async def modifica_ruoli_staff(guild_id: int, *, aggiungi: int | None = None, togli: int | None = None, changed_by: int | None = None) -> list[int]:
    """Il punto unico dei ruoli staff esentati (SEC-8b): lo usano `/admin-sicurezza spamtrap` e la pagina «Sicurezza» del pannello.

    Aggiunge `aggiungi` e toglie `togli` (se ci sono) e ritorna l'elenco salvato. Scrive solo se ne è stato dato uno.
    """
    from core.database import db

    attuali = await db.get_guild_setting(guild_id, SETTING_STAFF_ROLES, default=[])
    ruoli = [r for r in attuali if isinstance(r, int) and not isinstance(r, bool)] if isinstance(attuali, list) else []
    if aggiungi is not None and aggiungi not in ruoli:
        ruoli.append(aggiungi)
    if togli is not None and togli in ruoli:
        ruoli.remove(togli)
    if aggiungi is not None or togli is not None:
        await db.set_guild_setting(guild_id, SETTING_STAFF_ROLES, ruoli, changed_by=changed_by)
    return ruoli


async def premium_sbloccato(guild_id: int, module_name: str, bot=None) -> bool:
    """
    True se il server può usare il modulo: sempre, finché il modulo
    non è premium (nessuna lettura dal database in quel caso);
    altrimenti solo se il server lo ha sbloccato.
    """
    from core.livelli_funzione import server_puo_usare

    return await server_puo_usare(guild_id, module_name, bot=bot)


def puo_gestire_antinuke(owner_id: int, user_id: int, config: AntiNukeConfig) -> bool:
    """
    SIC-018: chi puo' cambiare la lista dei fidati e le protezioni piu'
    delicate dell'anti-nuke: il proprietario del server e gli "extra
    owner". Un amministratore qualsiasi (o un "fidato") no: altrimenti
    il primo admin che decide di fare danni si metterebbe da solo nella
    lista degli esenti.
    """
    return user_id == owner_id or is_extra_owner(user_id, config)


async def solo_chi_gestisce(interaction: discord.Interaction, config: AntiNukeConfig) -> bool:
    """
    Le impostazioni che decidono chi e' esente o quanto e' forte la
    difesa (fiducia, soglie, punizione, recovery, blocco della quarantena,
    rilascio) le cambiano solo il proprietario e gli extra owner. Nessuna
    scorciatoia per un amministratore qualsiasi: il primo che decide di
    fare danni se le abbasserebbe da solo. Risponde da solo, con un
    rifiuto, se chi chiama non e' tra questi.
    """
    if puo_gestire_antinuke(interaction.guild.owner_id, interaction.user.id, config):
        return True
    await interaction.response.send_message(await testo_per(interaction, "secacc_solo_proprietario"), ephemeral=True)
    return False


def is_staff_exempt(
    member: discord.Member, guild: discord.Guild, staff_role_ids: set[int] | frozenset[int] = frozenset()
) -> bool:
    """
    Chi non va mai punito da un automatismo di sicurezza: un bot, chi ha
    "Gestisci messaggi", "Bannare" o "Amministratore", chi ha uno dei ruoli
    staff configurati, o chi ha un ruolo sopra a quello del bot (il bot non
    potrebbe comunque agire su di lui).
    """
    if member.bot:
        return True
    permessi = member.guild_permissions
    if permessi.manage_messages or permessi.administrator or permessi.ban_members:
        return True
    if any(ruolo.id in staff_role_ids for ruolo in member.roles):
        return True
    return member.top_role > guild.me.top_role
