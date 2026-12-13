"""
core/ruoli_menu_servizio.py
===========================
I punti unici (D16) di due scelte di un menu dei ruoli: il gruppo di menu in cui si tiene un solo ruolo (RUO-069) e il menu usato come tavolozza dei
colori del nome (RUO-046). Li usano `/admin-ruoli-menu gruppo|colori` e la pagina «Menu dei ruoli» del pannello. Errori: `ErroreTesto` con la chiave del testo.
Funzioni coperte: RUO-046, RUO-069, SPEC §24.15 (WP1, #91)
Dipende da: core/repositories/role_menu_repo.py, core/repositories/ruoli_extra_repo.py
"""

from __future__ import annotations

from core.i18n import ErroreTesto
from core.repositories.role_menu_repo import role_menu_repo
from core.repositories.ruoli_extra_repo import RuoliExtraRepository
from core.ruoli_extra_logic import pulisci_nome_gruppo
from core.testo_con_chiave import TestoConChiave


def _repo() -> RuoliExtraRepository:
    return RuoliExtraRepository(role_menu_repo.pool_provider())


async def _menu(guild_id: int, menu_id: int):
    menu = await role_menu_repo.get_menu(menu_id)
    if menu is None or menu.guild_id != guild_id:
        raise ErroreTesto("ruoli_extra_menu_non_trovato")
    return menu


async def imposta_gruppo_menu(guild_id: int, menu_id: int, nome: str) -> str | None:
    """Mette il menu nel gruppo `nome` (vuoto: lo toglie). Ritorna il nome pulito o None."""
    await _menu(guild_id, menu_id)
    pulito = pulisci_nome_gruppo(nome) if nome.strip() else None
    if nome.strip() and pulito is None:
        raise ErroreTesto("ruoli_extra_gruppo_nome_non_valido")
    rifiuto = await _repo().imposta_gruppo(menu_id, guild_id, pulito)
    if rifiuto is not None:
        if isinstance(rifiuto, TestoConChiave):
            raise ErroreTesto(rifiuto.chiave, **rifiuto.valori)
        raise ErroreTesto("ruoli_extra_gruppo_nome_non_valido")
    return pulito


async def imposta_colori_menu(guild_id: int, menu_id: int, attivo: bool) -> None:
    """Il menu è (o non è più) la tavolozza dei colori. Serve un menu «unique»."""
    menu = await _menu(guild_id, menu_id)
    if attivo and menu.behavior != "unique":
        raise ErroreTesto("ruoli_extra_colori_serve_unique")
    await _repo().imposta_colori(menu_id, guild_id, attivo)
