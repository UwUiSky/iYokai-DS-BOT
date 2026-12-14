"""
tests/test_caccia6_prove.py
===========================
Prove della caccia ai bug del blocco e0075d60..ff20b6c5 (#179): devono FALLIRE finché il difetto c'è.
Funzioni coperte: SPEC D.17 (D202), §13.22 (TKT-073)
"""

import pytest

from core import iyokai_ac_servizio as S
from core import web_panel_logic as regole
from core.iyokai_ac_logic import ErroreAC
from tests.test_ac_registrazioni import G, ORG
from tests.test_tornei_flusso_consenso import A, B, _torneo
from tests.test_tornei_flusso_consenso import flusso  # noqa: F401 - fixture
from tests.test_ac_spazio import repo  # noqa: F401 - fixture


async def test_ingresso_con_codice_rispetta_le_piattaforme_ammesse(flusso):  # noqa: F811
    """D202: un torneo solo PlayStation. Chi entra con il codice dal Desktop finisce iscritto come «pc» (non ammessa) e con l'AC."""
    t = await _torneo(flusso, giocatori=())
    await S.imposta_piattaforme(t["id"], G, ["playstation"])
    codice = await S.crea_codice(t["id"], G, ORG)
    try:
        await S.entra_con_codice(A, codice)
    except ErroreAC:
        return  # rifiutare (o chiedere la piattaforma) va bene
    assert await flusso.piattaforma_di(t["id"], A) in ("playstation",), "iscritto con una piattaforma che il torneo non ammette"


async def test_ammissione_rifiutata_non_lascia_lo_storico(flusso):  # noqa: F811
    """D201: `ammetti` scrive tornei_ammissioni anche quando l'iscrizione esisteva già (ON CONFLICT), e la persona salta il giro T-10."""
    t = await _torneo(flusso, giocatori=(B,))
    ok = await flusso.ammetti(t["id"], B, 900)
    assert ok is False
    assert B not in await flusso.ammessi_a_mano(t["id"]), "ammissione registrata per chi si era iscritto da solo"


async def test_ritiro_toglie_l_ammissione_a_mano(flusso):  # noqa: F811
    """D201: chi è ammesso a mano, si ritira e si riscrive da solo resta esente dal giro T-10."""
    t = await _torneo(flusso, giocatori=())
    await S.ammetti_ritardatario(t["id"], G, A, 900, e_staff=True)
    await S.ritira(t["id"], G, A)
    assert A not in await flusso.ammessi_a_mano(t["id"]), "l'esenzione resta dopo il ritiro"


def test_csp_ammette_il_redirect_verso_google():
    """TKT-073: «Collega Google Drive» è un POST che risponde 302 verso accounts.google.com; i browser applicano form-action ai redirect."""
    assert "https://accounts.google.com" in regole.CSP
