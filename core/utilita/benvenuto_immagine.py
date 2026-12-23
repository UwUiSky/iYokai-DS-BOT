"""
core/utilita/benvenuto_immagine.py
==================================
Il punto unico (D16) dell'immagine di benvenuto: lo usano `/admin-benvenuto immagine` e l'editor del pannello. Ciò che non
si indica resta com'è. Errori: `ErroreTesto` con la chiave del testo.
Funzioni coperte: SPEC §24.5, NF-11, RUO-004, RUO-005, RUO-007, RUO-008, RUO-010
Dipende da: core/utilita/welcome_image.py, core/repositories/greetings_repo.py
"""

from __future__ import annotations

from core.i18n import ErroreTesto
from core.parole_scritte import e_parola
from core.leveling_logic import colore_valido
from core.repositories.greetings_repo import GreetingsConfig, greetings_repo
from core.safe_image import ImmagineTroppoGrande, SandboxNonDisponibile, run_image_task
from core.welcome_image import (
    ALLINEAMENTI, FORME, MAX_SFONDO_BYTE, MAX_TESTO, MAX_TITOLO, MISURA_MAX, MISURA_MIN, MODELLI, DatiBenvenuto, prepara_sfondo,
)

ORDINI = ("insieme", "immagine_prima", "solo_immagine")
PREDEFINITO = "predefinito"
TOGLI = "togli"


def _colore(testo: str) -> str:
    colore = colore_valido(testo)
    if colore is None:
        raise ErroreTesto("greetings_il_colore_va_scritto_come")
    return colore


def _tra(valore, ammessi, attuale):
    """Il valore se è nell'elenco, quello attuale se manca; un valore fuori elenco è un modulo manomesso."""
    if valore is None:
        return attuale
    if valore not in ammessi:
        raise ErroreTesto("pw_rmenu_non_valido")
    return valore


def scelta(attuale: GreetingsConfig, *, modello=None, forma=None, colore=None, titolo=None, opacita=None, testo=None, ordine=None,
           allineamento=None, colore_nome=None, trasparente=None, larghezza=None, altezza=None) -> tuple[DatiBenvenuto, str]:
    """I valori nuovi sopra quelli attuali, controllati: (dati del disegno senza nome e numero, ordine)."""
    if colore_nome is not None:
        colore_nome = "" if not colore_nome or e_parola(colore_nome, PREDEFINITO) else _colore(colore_nome)
    dati = DatiBenvenuto(
        nome="", numero=0,
        titolo=(titolo or attuale.welcome_image_title)[:MAX_TITOLO],
        modello=_tra(modello, MODELLI, attuale.welcome_image_template),
        forma=_tra(forma, FORME, attuale.welcome_image_shape),
        colore_testo=_colore(colore) if colore is not None else attuale.welcome_image_color,
        opacita=_tra(opacita, range(0, 101), attuale.welcome_image_opacity),
        testo=attuale.welcome_image_text if testo is None else ("" if e_parola(testo, TOGLI) else testo[:MAX_TESTO]),
        allineamento=_tra(allineamento, ALLINEAMENTI, attuale.welcome_image_align),
        colore_nome=attuale.welcome_image_name_color if colore_nome is None else colore_nome,
        larghezza=_tra(larghezza, range(MISURA_MIN, MISURA_MAX + 1), attuale.welcome_image_width),
        altezza=_tra(altezza, range(MISURA_MIN, MISURA_MAX + 1), attuale.welcome_image_height),
        trasparente=attuale.welcome_image_transparent if trasparente is None else trasparente,
    )
    return dati, _tra(ordine, ORDINI, attuale.welcome_image_order)


async def sfondo_da_byte(dati: bytes) -> bytes:
    """Lo sfondo pronto da salvare (sandbox, ritaglio, JPEG). `ErroreTesto` se è troppo grande o non si apre."""
    if len(dati) > MAX_SFONDO_BYTE:
        raise ErroreTesto("greetings_lo_sfondo_pesa_troppo_il")
    try:
        return await run_image_task(prepara_sfondo, dati)
    except ImmagineTroppoGrande as errore:
        raise ErroreTesto("greetings_lo_sfondo_ha_troppi_pixel") from errore
    except SandboxNonDisponibile as errore:
        raise ErroreTesto("err_sandbox_non_disponibile") from errore
    except Exception as errore:  # noqa: BLE001 - Pillow solleva di tutto sui file rotti
        raise ErroreTesto("greetings_non_riesco_ad_aprire_lo") from errore


async def salva(guild_id: int, attiva: bool, *, sfondo: bytes | None = None, togli_sfondo: bool = False, **campi) -> bool:
    """Controlla e scrive tutto insieme. Vero se il messaggio di benvenuto è acceso (se no l'immagine non parte)."""
    attuale = await greetings_repo.get_config(guild_id)
    dati, ordine = scelta(attuale, **campi)
    await greetings_repo.set_welcome_image(
        guild_id, enabled=attiva, template=dati.modello, shape=dati.forma, color=dati.colore_testo, title=dati.titolo,
    )
    await greetings_repo.set_welcome_image_extra(guild_id, dati.opacita, dati.testo, ordine, dati.allineamento, dati.colore_nome)
    await greetings_repo.set_welcome_image_misure(guild_id, dati.larghezza, dati.altezza, dati.trasparente)
    if sfondo is not None:
        await greetings_repo.set_welcome_background(guild_id, sfondo)
    elif togli_sfondo:
        await greetings_repo.clear_welcome_background(guild_id)
    return attuale.welcome_enabled
