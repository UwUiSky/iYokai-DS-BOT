"""
core/ruoli/role_safety.py
=========================
Controllo condiviso da chiamare ogni volta che il bot sta per lasciare
che un ruolo venga assegnato a qualcuno — sia in fase di
configurazione (un admin sceglie il ruolo per shop/level-roles/role
menu/verify/vocali temporanei) sia in fase di assegnazione vera e
propria (il ruolo può aver cambiato permessi nel frattempo).
Funzioni coperte: REVIEW.md SEC-4/SEC-17 (issue #10, #14, #29, #32).
"""

from __future__ import annotations

import discord

from core.i18n import t

# Permessi che rendono un ruolo pericoloso da lasciar prendere a un
# utente DA SOLO (self_service=True): shop, level-roles, role menu,
# verify, ruolo piattaforma dei vocali temporanei. Un admin può
# comunque assegnare a mano un ruolo con questi permessi (self_service
# resta False in quel percorso, es. /moderation), ma non renderlo
# auto-assegnabile da chiunque.
_PERMESSI_PERICOLOSI_SELF_SERVICE = (
    "administrator",
    "manage_guild",
    "manage_roles",
    "manage_channels",
    "ban_members",
    "kick_members",
    "moderate_members",
    "manage_webhooks",
    "mention_everyone",
)


def ruolo_non_dabile(guild: discord.Guild, role: discord.Role, actor: discord.Member | None) -> bool:
    """Vero se chi comanda non potrebbe dare il ruolo: pari o sopra il suo (il proprietario può tutto). Senza membro: vero."""
    return actor is None or (actor.id != guild.owner_id and role >= actor.top_role)


def check_role_assignable(
    guild: discord.Guild,
    role: discord.Role,
    actor: discord.Member,
    *,
    self_service: bool,
    lingua: str = "it",
) -> str | None:
    """
    Restituisce None se il ruolo può essere assegnato, altrimenti il
    motivo del rifiuto nella `lingua` di chi legge (di base l'italiano),
    pronto da mostrare all'utente.

    self_service=True per un ruolo che un utente ottiene da solo senza
    passare da un moderatore (acquisto shop, level-roles automatico,
    click su un role menu, verify, ruolo piattaforma dei vocali
    temporanei). self_service=False per un'assegnazione manuale fatta
    da chi ha già i permessi di moderazione (es. un comando di mod-… che
    assegna un ruolo), dove il controllo di gerarchia resta ma quello sui
    permessi pericolosi no: un moderatore autorizzato può assegnare a
    mano un ruolo "forte" a un altro membro fidato.
    """
    if role.is_default():
        return t("rolesafety_everyone", lingua)

    if role.managed:
        return t("rolesafety_gestito", lingua)

    if role >= guild.me.top_role:
        return t("rolesafety_sopra_bot", lingua)

    if actor.id != guild.owner_id and role >= actor.top_role:
        return t("rolesafety_sopra_tuo", lingua)

    if self_service:
        permessi = role.permissions
        for nome_permesso in _PERMESSI_PERICOLOSI_SELF_SERVICE:
            if getattr(permessi, nome_permesso):
                return t("rolesafety_pericoloso", lingua, ruolo=role.name, permesso=nome_permesso)

    return None


def motivo_ruolo_automatico_non_assegnabile(guild: discord.Guild | None, role_id: int, lingua: str = "it") -> str | None:
    """
    Per i ruoli che il bot assegna da solo passando dall'API REST,
    partendo dal solo ID (restore utenti): cerca il ruolo nel server e
    applica check_role_assignable con self_service=True e il bot come
    attore. None se il ruolo può essere assegnato, altrimenti il motivo
    del rifiuto. Se il server o il ruolo non si trovano il controllo
    non si può fare, quindi vale come rifiuto.
    """
    if guild is None:
        return t("rolesafety_server_non_trovato", lingua)
    role = guild.get_role(role_id)
    if role is None:
        return t("rolesafety_ruolo_non_trovato", lingua)
    return check_role_assignable(guild, role, guild.me, self_service=True, lingua=lingua)
