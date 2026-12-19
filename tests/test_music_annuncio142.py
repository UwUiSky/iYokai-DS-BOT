"""
tests/test_music_annuncio142.py
==============================
Annuncio vocale prima di ogni brano nei player musicali (D203, #142): elemento della coda segnato come annuncio,
visibile in `/music coda mostra`, non saltabile (salvo piano a pagamento), ignorato da conteggi, coda salvata e cronologia.
"""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
import wavelink

import core.music_annuncio as annuncio_mod
from core.i18n import ErroreTesto, t
from core.music_annuncio import CodaConAnnunci, nodo_locale, prepara_annuncio
from core.music_logic import build_queue_display
from core.music_playlist_logic import brani_da_coda, brano_da_traccia
from core.music_queue_logic import (
    corrente_reale, e_annuncio, segna_annuncio, senza_annunci,
)
import core.music_queue_logic as logica_coda

LINGUE = ("it", "en-US", "de", "es-ES", "fr", "ja", "ko", "ru", "uk", "zh-CN")


def _brano(titolo="Alba", encoded="QAAA"):
    return SimpleNamespace(title=titolo, encoded=encoded, extras={}, source="youtube", uri="https://x", length=1000)


def _annuncio(testo="Ora in onda: Alba."):
    return segna_annuncio(SimpleNamespace(title="voce-abc.ogg", encoded="QBBB", extras={}, source="local", length=900), testo)


class _Brano(wavelink.Playable):  # un Playable vero: la coda vera lo controlla
    def __init__(self, titolo, extras=None):
        self._t = titolo
        self._extras = extras or {}

    @property
    def title(self):
        return self._t

    @property
    def extras(self):
        return self._extras

    @extras.setter
    def extras(self, v):
        self._extras = v


def _coda(*titoli):
    coda = CodaConAnnunci()
    brani = [_Brano(x) for x in titoli]
    for b in brani:
        coda._items.append(b)
    return coda, brani


# ------------------------------------------------------------ logica
def test_e_annuncio_legge_dict_e_namespace():
    assert e_annuncio(_annuncio()) and not e_annuncio(_brano()) and not e_annuncio(None)
    assert e_annuncio(SimpleNamespace(extras=SimpleNamespace(annuncio="sponsor")))
    assert logica_coda.testo_annuncio(_annuncio("Ciao")) == "Ciao"


def test_senza_annunci_e_corrente_reale():
    a, b = _annuncio(), _brano()
    assert senza_annunci([a, b, a]) == [b]
    assert corrente_reale(SimpleNamespace(current=a)) is None and corrente_reale(SimpleNamespace(current=b)) is b


def test_un_annuncio_non_e_mai_un_brano_salvato():
    assert brano_da_traccia(_annuncio()) is None
    brani, fuori = brani_da_coda(corrente_reale(SimpleNamespace(current=_annuncio())), [_brano()])
    assert len(brani) == 1 and fuori == 0


def test_la_coda_nasconde_l_annuncio_e_lo_da_prima_del_brano():
    coda, (a, b) = _coda("a", "b")
    ann = _annuncio()
    assert coda.imposta_annuncio(a, ann)
    assert len(coda) == 2 and list(coda) == [a, b] and coda.annuncio_in_attesa() is ann
    assert coda.get() is ann and coda.annuncio_in_attesa() is None
    assert coda.get() is a and list(coda) == [b]


def test_annuncio_solo_per_il_primo_brano_e_cade_se_cambia_il_primo():
    coda, (a, b) = _coda("a", "b")
    assert not coda.imposta_annuncio(b, _annuncio())
    assert coda.imposta_annuncio(a, _annuncio())
    coda.delete(0)
    assert coda.annuncio_in_attesa() is None and coda.get() is b


def test_clear_toglie_l_annuncio_e_la_cronologia_lo_ignora():
    coda, (a, _b) = _coda("a", "b")
    coda.imposta_annuncio(a, _annuncio())
    coda.clear()
    assert coda.annuncio_in_attesa() is None
    assert coda.history.put(_annuncio()) == 0 and len(coda.history) == 0
    assert coda.put(_annuncio()) == 0 and len(coda) == 0


def test_con_ripeti_brano_l_annuncio_non_si_ripete():
    coda, (a, b) = _coda("a", "b")
    coda.imposta_annuncio(a, _annuncio())
    ann = coda.get()
    assert e_annuncio(ann)
    coda.mode = wavelink.QueueMode.loop
    assert coda.get() is b or coda.get() is a  # mai l'annuncio
    assert not e_annuncio(coda.get())


def test_mescola_e_coda_equa_non_vedono_l_annuncio():
    coda, (a, b) = _coda("a", "b")
    coda.imposta_annuncio(a, _annuncio())
    assert [x.title for x in list(coda)] == ["a", "b"] and not coda.is_empty and coda.count == 2


# ------------------------------------------------------------ chi puo' saltare
@pytest.mark.asyncio
async def test_server_a_pagamento_salta_gratuito_no(monkeypatch):
    from core import piani

    monkeypatch.setattr(piani, "livello_server", AsyncMock(return_value=piani.GRATUITO))
    assert await annuncio_mod.server_puo_saltare(1) is False
    monkeypatch.setattr(piani, "livello_server", AsyncMock(return_value=piani.PREMIUM))
    assert await annuncio_mod.server_puo_saltare(1) is True
    monkeypatch.setattr(piani, "livello_server", AsyncMock(side_effect=RuntimeError("db")))
    assert await annuncio_mod.server_puo_saltare(1) is False  # nel dubbio non si salta


@pytest.mark.asyncio
async def test_spegnere_gli_annunci_solo_a_pagamento(monkeypatch):
    from core import altre_impostazioni_servizio as srv
    from core import piani

    chiamate = []
    monkeypatch.setattr(srv.ai_voce_repo, "imposta_evento", AsyncMock(side_effect=lambda *a: chiamate.append(a)))
    monkeypatch.setattr(piani, "livello_server", AsyncMock(return_value=piani.GRATUITO))
    await srv.imposta_evento_voce(5, "annunci", True)          # accendere si puo'
    with pytest.raises(ErroreTesto):
        await srv.imposta_evento_voce(5, "annunci", False)
    monkeypatch.setattr(piani, "livello_server", AsyncMock(return_value=piani.PREMIUM))
    await srv.imposta_evento_voce(5, "annunci", False)
    assert chiamate == [(5, "annunci", True), (5, "annunci", False)]


# ------------------------------------------------------------ preparazione
class _Voce:
    lingua = "it"

    async def identificatori_prima_di(self, numero, titolo):
        return ["local:/audio/local/.voce/voce-x.ogg"]


def _player(coda, locale=True, **kw):
    nodo = SimpleNamespace(identifier="iyokai-local-node@w1" if locale else "pubblico@w1")
    p = SimpleNamespace(queue=coda, guild=SimpleNamespace(id=77), node=nodo, current=None, is_radio=False, is_nonstop=False)
    p.__dict__.update(kw)
    return p


@pytest.fixture
def voce_ok(monkeypatch):
    async def _voce(*a):
        return _Voce()

    async def _fetch(percorso, node=None):
        return [SimpleNamespace(title="voce-x.ogg", encoded="QCCC", extras={}, source="local", length=900)]

    async def _lingua(*a, **k):
        return "it"

    monkeypatch.setattr(annuncio_mod, "voce_degli_annunci", _voce)
    monkeypatch.setattr(annuncio_mod.wavelink.Pool, "fetch_tracks", _fetch)
    monkeypatch.setattr(annuncio_mod, "lingua_risposta", _lingua)


@pytest.mark.asyncio
async def test_prepara_l_annuncio_del_prossimo_brano(voce_ok):
    coda, (a, _b) = _coda("Alba", "b")
    player = _player(coda)
    assert await prepara_annuncio(player, "/c", "/r") is True
    ann = coda.annuncio_in_attesa()
    assert e_annuncio(ann) and "Alba" in logica_coda.testo_annuncio(ann)
    assert await prepara_annuncio(player, "/c", "/r") is False  # gia' pronto


@pytest.mark.asyncio
@pytest.mark.parametrize("caso", ["nodo_pubblico", "radio", "ripeti", "corrente_annuncio", "coda_vuota"])
async def test_nessun_annuncio_quando_non_serve(voce_ok, caso):
    coda, _ = _coda("Alba") if caso != "coda_vuota" else _coda()
    player = _player(coda, locale=caso != "nodo_pubblico", is_radio=caso == "radio",
                     current=_annuncio() if caso == "corrente_annuncio" else None)
    if caso == "ripeti":
        coda.mode = wavelink.QueueMode.loop
    assert await prepara_annuncio(player, "/c", "/r") is False and coda.annuncio_in_attesa() is None


@pytest.mark.asyncio
async def test_voce_spenta_o_motore_spento_nessun_annuncio(monkeypatch, voce_ok):
    async def _niente(*a):
        return None

    monkeypatch.setattr(annuncio_mod, "voce_degli_annunci", _niente)
    coda, _ = _coda("Alba")
    assert await prepara_annuncio(_player(coda), "/c", "/r") is False


@pytest.mark.asyncio
async def test_un_clip_lento_o_rotto_non_ferma_la_musica(monkeypatch, voce_ok):
    async def _lento(*a):
        await asyncio.sleep(5)

    monkeypatch.setattr(annuncio_mod, "ATTESA_CLIP", 0.05)
    monkeypatch.setattr(annuncio_mod, "voce_degli_annunci", _lento)
    coda, _ = _coda("Alba")
    assert await prepara_annuncio(_player(coda), "/c", "/r") is False


def test_nodo_locale_solo_con_identificatore_locale():
    assert nodo_locale(_player(None)) and not nodo_locale(_player(None, locale=False))


def test_il_brano_cambiato_durante_la_sintesi_scarta_l_annuncio(voce_ok, monkeypatch):
    coda, (a, b) = _coda("Alba", "b")

    async def _voce(*a_):
        coda.delete(0)  # nel frattempo qualcuno toglie il brano
        return _Voce()

    monkeypatch.setattr(annuncio_mod, "voce_degli_annunci", _voce)
    assert asyncio.run(prepara_annuncio(_player(coda), "/c", "/r")) is False


# ------------------------------------------------------------ comandi
import cogs.music.player as player_module  # noqa: E402
from tests.test_music_controllo import _Persona, _prepara  # noqa: E402
from tests.test_music_queue_cmds import _cog, _Interazione, _player as _player_cmd, _t  # noqa: E402


@pytest.mark.asyncio
async def test_skip_e_voto_rifiutati_con_annuncio_in_onda(monkeypatch):
    player = _player_cmd([], corrente=_annuncio())
    _c, musica, i = _prepara(player, monkeypatch, utente=None)
    monkeypatch.setattr(player_module, "server_puo_saltare", AsyncMock(return_value=False))
    await musica.skip.callback(musica, i)
    player.skip.assert_not_called()
    assert i.response.inviati and "annuncio" in i.response.inviati[0].lower()


@pytest.mark.asyncio
async def test_server_a_pagamento_salta_l_annuncio(monkeypatch):
    player = _player_cmd([], corrente=_annuncio())
    _c, musica, i = _prepara(player, monkeypatch, utente=_Persona(1, staff=True))
    monkeypatch.setattr(player_module, "server_puo_saltare", AsyncMock(return_value=True))
    await musica.skip.callback(musica, i)
    player.skip.assert_awaited_once()


@pytest.mark.asyncio
async def test_salta_a_e_precedente_rifiutati_con_annuncio(monkeypatch):
    player = _player_cmd([_t("a"), _t("b")], corrente=_annuncio())
    cog = _cog(player, monkeypatch)
    monkeypatch.setattr(player_module, "server_puo_saltare", AsyncMock(return_value=False))
    for nome, kw in (("skipto", {"numero": 2}), ("previous", {})):
        i = _Interazione()
        await getattr(cog, nome).callback(cog, i, **kw)
        assert i.response.inviati and "annuncio" in i.response.inviati[0].lower()
    player.skip.assert_not_called()
    assert len(player.queue) == 2


@pytest.mark.asyncio
async def test_coda_subito_e_vai_a_rifiutati_con_annuncio(monkeypatch):
    player = _player_cmd([_t("a", 1)], corrente=_annuncio())
    player.current.is_seekable = True
    c, musica, i = _prepara(player, monkeypatch, utente=_Persona(1, staff=True))
    monkeypatch.setattr(player_module, "server_puo_saltare", AsyncMock(return_value=False))
    await c.coda_subito.callback(c, i, posizione=1)
    player.skip.assert_not_called()
    assert i.response.inviati and "annuncio" in i.response.inviati[0].lower()


def test_la_coda_mostra_l_annuncio_senza_numero():
    testo = build_queue_display(None, ["Uno", "Due"], annuncio_in_onda="Ora in onda: Alba.")
    assert "Ora in onda: Alba." in testo and "1. Uno" in testo
    testo = build_queue_display("Alba", ["Uno"], annuncio_prossimo="Ora in onda: Uno.")
    assert testo.index("Ora in onda: Uno.") < testo.index("1. Uno")


def test_stato_del_canale_richieste_con_annuncio():
    from core.music_request_logic import stato_da_player

    p = SimpleNamespace(current=_annuncio("Ora in onda: Alba."), queue=[], position=0, paused=False, channel=None)
    assert stato_da_player(p).titolo == "Ora in onda: Alba."


# ------------------------------------------------------------ traduzioni
@pytest.mark.parametrize("lingua", LINGUE)
def test_testi_in_tutte_le_lingue(lingua):
    for chiave in ("music_annuncio_non_saltabile", "voce_annunci_serve_piano", "voce_ev_nome_annunci"):
        assert t(chiave, lingua) != chiave
    for chiave in ("music_coda_annuncio_in_onda", "music_coda_annuncio_prossimo"):
        assert "Ora" in t(chiave, lingua, testo="Ora") or "Ora" in t(chiave, lingua, testo="Ora")


# ------------------------------------------------------------ eventi
@pytest.mark.asyncio
async def test_inizio_brano_prepara_l_annuncio_del_dopo_ma_non_per_un_annuncio():
    from cogs.music.eventi import MusicEventiCog

    chiamate = []
    musica = SimpleNamespace(_annuncio_in_background=lambda p: chiamate.append(p))
    cog = MusicEventiCog(SimpleNamespace(get_cog=lambda n: musica))
    player = SimpleNamespace(guild=SimpleNamespace(id=31), queue=object(), client=None)
    await cog.su_inizio_brano(SimpleNamespace(player=player, track=_annuncio()))
    assert chiamate == []
    await cog.su_inizio_brano(SimpleNamespace(player=player, track=_brano()))
    assert chiamate == [player]
