"""
core/ruoli/ruoli_menu_servizio.py
=================================
I punti unici (D16) delle scelte di un menu dei ruoli: il gruppo di menu in cui si tiene un solo ruolo (RUO-069), il menu usato come tavolozza dei
colori del nome (RUO-046) e l'immagine dentro il messaggio (RUO-053, con il rifacimento del messaggio). Li usano `/admin-ruoli-menu gruppo|colori|immagine`
e la pagina «Menu dei ruoli» del pannello. Errori: `ErroreTesto` con la chiave del testo.
Funzioni coperte: RUO-046, RUO-053, RUO-069, SPEC §24.15 (WP1, WP2, #91)
Dipende da: core/repositories/role_menu_repo.py, core/repositories/ruoli_extra_repo.py, core/ruoli/ruoli_immagini.py
"""

from __future__ import annotations

import asyncio
import logging

from core.i18n import ErroreTesto
from core.repositories.role_menu_repo import role_menu_repo
from core.repositories.ruoli_extra_repo import RuoliExtraRepository
from core.ruoli_extra_logic import pulisci_nome_gruppo
from core.ruoli_immagini import ricodifica_per_menu
from core.safe_image import ImmagineTroppoGrande, SandboxNonDisponibile, run_image_task
from core.testo_con_chiave import TestoConChiave

logger = logging.getLogger("iyokai.ruoli_menu")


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


async def imposta_immagine_menu(guild_id: int, menu_id: int, dati: bytes | None) -> None:
    """
    Mette `dati` come immagine del menu (rifatta da zero, senza metadati: D74) oppure la toglie (`None`).
    Un menu di altri messaggi non ha immagine. Errori: `ErroreTesto` (menu non trovato, esterno, immagine non valida).
    """
    menu = await _menu(guild_id, menu_id)
    if menu.external:
        raise ErroreTesto("ruoli_extra_img_menu_esterno")
    if dati is None:
        await _repo().togli_immagine_menu(menu_id)
        return
    try:
        copia = await run_image_task(ricodifica_per_menu, dati)
    except (ImmagineTroppoGrande, SandboxNonDisponibile, OSError, ValueError) as errore:  # UnidentifiedImageError è un OSError
        raise ErroreTesto("ruoli_extra_img_non_valida") from errore
    await _repo().imposta_immagine_menu(menu_id, copia)


async def ripubblica_menu(bot, guild, menu_id: int) -> None:
    """
    Rifà il messaggio del menu (con l'immagine nuova o senza). Se non riesce l'immagine resta salvata e il messaggio si aggiorna alla prossima modifica.
    """
    cog = bot.get_cog("RoleMenuCog")
    menu = await role_menu_repo.get_menu(menu_id)
    if cog is None or menu is None or menu.message_id is None or menu.external:
        return
    async with cog._blocco_menu(menu_id):
        try:
            await cog._pubblica_menu(guild, menu, await role_menu_repo.get_options(menu_id))
        except (Exception, asyncio.TimeoutError) as errore:  # MenuNonPubblicabile o altro
            logger.info("Messaggio del menu %s non aggiornato con l'immagine: %s", menu_id, errore)
