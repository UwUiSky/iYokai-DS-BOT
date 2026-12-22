"""
core/economia/negozio_servizio.py
=================================
I punti unici (D16) del negozio: quanti oggetti ruotano in vetrina (ECO-075), quali oggetti ruotano e cosa fa un oggetto quando lo si usa (ECO-060, ECO-101).
Li usano `/admin-economia-negozio rotazione quanti|rotazione oggetto|oggetto-azione` e la pagina «Negozio» del sito. Errori: `ErroreTesto` con la chiave del testo.
Funzioni coperte: ECO-060, ECO-075, ECO-101, SPEC §24.15 (WP1, #91)
Dipende da: core/repositories/negozio_repo.py, core/repositories/shop_repo.py, core/ruoli/role_safety.py
"""

from __future__ import annotations

import discord

from core.i18n import ErroreTesto
from core.negozio_logic import MAX_ROTAZIONE
from core.repositories.negozio_repo import negozio_repo
from core.repositories.shop_repo import shop_repo
from core.role_safety import check_role_assignable


async def imposta_rotazione_negozio(guild_id: int, quanti: int) -> None:
    """Quanti oggetti a rotazione sono in vetrina ogni giorno (0 = spenta)."""
    if not 0 <= quanti <= MAX_ROTAZIONE:
        raise ErroreTesto("neg_rotazione_range", massimo=MAX_ROTAZIONE)
    await negozio_repo.imposta_rotazione(guild_id, quanti)


async def imposta_oggetto_a_rotazione(guild_id: int, item_id: int, ruota: bool) -> None:
    if not await negozio_repo.imposta_a_rotazione(guild_id, item_id, ruota):
        raise ErroreTesto("neg_oggetto_no")


async def imposta_azione_oggetto(
    guild: discord.Guild, autore: discord.Member, item_id: int, azione: str, *,
    monete: int | None = None, ruolo: discord.Role | None = None, specie: int | None = None, lingua: str = "it",
) -> None:
    """Cosa fa l'oggetto quando lo si usa. Un ruolo che chi imposta non può dare è rifiutato col motivo; un oggetto di un altro server non esiste."""
    if azione == "creatura":
        valore = specie
    else:
        valore = monete if azione == "monete" else (ruolo.id if ruolo else None)
    if ruolo is not None and azione in ("ruolo_dai", "ruolo_togli"):
        motivo = check_role_assignable(guild, ruolo, autore, self_service=True, lingua=lingua)
        if motivo is not None:
            raise ErroreTesto("impval_testo_pronto", testo=motivo)
    if not await shop_repo.imposta_azione(item_id, guild.id, azione, valore):
        raise ErroreTesto("inv_oggetto_inesistente")
