"""
core/economia/card_server.py
============================
Il punto unico (D16) dell'aspetto delle card del server: sfondi con immagine sì o no, colore e sfondo di base. Lo usano
`/admin-livelli card` e l'editor del pannello. Errori: `ErroreTesto` con la chiave del testo.
Funzioni coperte: SPEC §24.5, LIV-053, LIV-055, LIV-056, LIV-057
Dipende da: core/economia/rank_card_image.py, core/immagini/sfondi_pronti.py, core/repositories/leveling_settings_repo.py
"""

from __future__ import annotations

from core.i18n import ErroreTesto
from core.leveling_logic import colore_valido
from core.rank_card_image import SfondoNonValido, prepara_sfondo
from core.repositories.leveling_repo import leveling_repo
from core.repositories.leveling_settings_repo import leveling_settings_repo
from core.safe_image import SandboxNonDisponibile, run_image_task
from core.sfondi_pronti import SFONDI_PRONTI, disegna_sfondo_pronto

AUTO = "auto"


def colore_card(testo: str) -> str:
    """"" (nessun colore), "auto" (dall'icona del server) o #RRGGBB."""
    testo = testo.strip()
    if testo.lower() in ("", AUTO):
        return testo.lower()
    colore = colore_valido(testo)
    if colore is None:
        raise ErroreTesto("leveling_il_colore_deve_essere_nel")
    return colore


async def sfondo_da_byte(dati: bytes) -> bytes:
    try:
        return await run_image_task(prepara_sfondo, dati)
    except SfondoNonValido as errore:
        raise ErroreTesto("leveling_sfondo_non_apribile") from errore
    except SandboxNonDisponibile as errore:
        raise ErroreTesto("err_sandbox_non_disponibile") from errore


async def sfondo_dal_catalogo(id_sfondo: str) -> bytes:
    if id_sfondo not in SFONDI_PRONTI:
        raise ErroreTesto("sfondo_pronto_sconosciuto")
    return await run_image_task(disegna_sfondo_pronto, id_sfondo)


async def salva(
    guild_id: int, *, sfondi: bool | None = None, colore: str | None = None, sfondo: bytes | None = None, togli_sfondo: bool = False,
) -> None:
    """Cambia solo ciò che si indica. `sfondo` è già pronto (`sfondo_da_byte` o `sfondo_dal_catalogo`)."""
    campi: dict = {}
    if sfondi is not None:
        campi["card_images"] = sfondi
    if colore is not None:
        campi["card_colore"] = colore_card(colore)
    if campi:
        await leveling_settings_repo.set_options(guild_id, **campi)
    if sfondo is not None or togli_sfondo:
        await leveling_repo.set_sfondo_server(guild_id, sfondo)
