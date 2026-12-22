"""
core/utilita/tag_gruppi_servizio.py
===================================
Il punto unico (D16) delle regole di un gruppo di tag: un solo canale e/o un ruolo richiesto. Lo usano `/admin-messaggi-tag gruppi` e la pagina «Tag» del pannello.
Funzioni coperte: SPEC §24.15 (WP1, #91)
Dipende da: core/repositories/custom_command_repo.py, core/utilita/tag_pacchetti_logic.py
"""

from __future__ import annotations

from core.i18n import ErroreTesto
from core.repositories.custom_command_repo import custom_command_repo
from core.tag_pacchetti_logic import nome_gruppo_valido


async def imposta_gruppo_tag(guild_id: int, nome: str, canale_id: int | None, ruolo_id: int | None) -> str:
    """Crea o cambia un gruppo. Ritorna il nome pulito; `ErroreTesto("tag_gruppo_nome")` se il nome non va."""
    pulito = nome_gruppo_valido(nome or "")
    if pulito is None:
        raise ErroreTesto("tag_gruppo_nome")
    await custom_command_repo.imposta_gruppo(guild_id, pulito, canale_id, ruolo_id)
    return pulito


async def togli_gruppo_tag(guild_id: int, nome: str) -> bool:
    """Toglie il gruppo (i suoi tag restano senza gruppo). True se c'era; `ErroreTesto("tag_gruppo_nome")` se il nome non va."""
    pulito = nome_gruppo_valido(nome or "")
    if pulito is None:
        raise ErroreTesto("tag_gruppo_nome")
    return await custom_command_repo.togli_gruppo(guild_id, pulito)
