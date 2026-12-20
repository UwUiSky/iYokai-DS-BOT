"""
tests/test_music_annuncio_nodo206.py
====================================
Annunci dei brani (D206, #142): interruttore per tutti i server, non saltabili sui gratuiti, nodo locale preferito.
Funzioni coperte: SPEC §9 (D206)
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import core.music_annuncio as annuncio_mod
from core.music_logic import LOCAL_NODE_BASE, choose_node, scegli_nodo_player


def _nodo(identificatore, connesso=True, giocatori=0):
    stato = SimpleNamespace(name="CONNECTED" if connesso else "DISCONNECTED")
    return SimpleNamespace(identifier=identificatore, status=stato, players={i: 1 for i in range(giocatori)})


PUBBLICO = lambda **k: _nodo("pubblico@main", **k)  # noqa: E731
LOCALE = lambda **k: _nodo(f"{LOCAL_NODE_BASE}@main", **k)  # noqa: E731


# ------------------------------------------------------------ interruttore
@pytest.mark.asyncio
async def test_server_gratuito_spegne_gli_annunci(monkeypatch):
    from core import altre_impostazioni_servizio as srv
    from core import piani

    chiamate = []
    monkeypatch.setattr(srv.ai_voce_repo, "imposta_evento", AsyncMock(side_effect=lambda *a: chiamate.append(a)))
    monkeypatch.setattr(piani, "livello_server", AsyncMock(return_value=piani.GRATUITO))
    await srv.imposta_evento_voce(5, "annunci", True)
    await srv.imposta_evento_voce(5, "annunci", False)
    assert chiamate == [(5, "annunci", True), (5, "annunci", False)]


@pytest.mark.asyncio
async def test_acceso_su_gratuito_non_si_salta(monkeypatch):
    from core import piani

    monkeypatch.setattr(piani, "livello_server", AsyncMock(return_value=piani.GRATUITO))
    assert await annuncio_mod.server_puo_saltare(1) is False
    monkeypatch.setattr(piani, "livello_server", AsyncMock(return_value=piani.PREMIUM))
    assert await annuncio_mod.server_puo_saltare(1) is True


def test_nessun_testo_dice_che_i_gratuiti_non_spengono():
    from core.i18n import t

    assert t("voce_annunci_serve_piano", "it") == "voce_annunci_serve_piano"  # chiave tolta


# ------------------------------------------------------------ nodo
def test_annunci_accesi_locale_scelto_se_pronto():
    nodi = [PUBBLICO(), LOCALE()]
    assert scegli_nodo_player(nodi, preferisci_locale=True) is nodi[1]


def test_annunci_accesi_locale_assente_o_fermo_ripiega():
    pubblico = PUBBLICO()
    assert scegli_nodo_player([pubblico], preferisci_locale=True) is pubblico
    assert scegli_nodo_player([pubblico, LOCALE(connesso=False)], preferisci_locale=True) is pubblico
    assert scegli_nodo_player([], preferisci_locale=True) is None


def test_annunci_spenti_scelta_invariata():
    nodi = [LOCALE(), PUBBLICO(giocatori=3)]
    assert scegli_nodo_player(nodi, preferisci_locale=False) is choose_node(nodi) is nodi[1]
    assert scegli_nodo_player(nodi) is choose_node(nodi)


@pytest.mark.asyncio
async def test_annunci_accesi_legge_il_server(monkeypatch):
    from core.repositories import ai_voce_repo as repo

    cfg = lambda acceso: SimpleNamespace(evento_acceso=lambda e: acceso and e == "annunci")  # noqa: E731
    monkeypatch.setattr(repo.ai_voce_repo, "config", AsyncMock(return_value=cfg(True)))
    assert await annuncio_mod.annunci_accesi(1) is True
    monkeypatch.setattr(repo.ai_voce_repo, "config", AsyncMock(return_value=cfg(False)))
    assert await annuncio_mod.annunci_accesi(1) is False
    monkeypatch.setattr(repo.ai_voce_repo, "config", AsyncMock(side_effect=RuntimeError("db")))
    assert await annuncio_mod.annunci_accesi(1) is False
