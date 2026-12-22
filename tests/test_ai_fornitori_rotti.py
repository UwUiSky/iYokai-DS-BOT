"""
tests/test_ai_fornitori_rotti.py
================================
Un fornitore AI vero (server HTTP locale) che risponde male in ogni modo: il bot vede sempre e solo `ErroreFornitore`,
così passa al fornitore dopo. Mai memoria senza fine, mai pause infinite, mai conteggi impossibili.
"""

import gzip
import json
import math

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from core import ai_providers
from core.ai_providers import ErroreFornitore, Fornitore, TrasportoHTTP, _retry_after


def _buono(**altro):
    return {"choices": [{"message": {"content": "ciao"}}], **altro}


CORPI_ROTTI = {
    "vuoto": b"", "html": b"<html>502 Bad Gateway</html>", "json tronco": b'{"choices": [{"mess', "numero": b"5", "elenco": b"[]",
    "nullo": b"null", "senza scelte": b"{}", "scelte vuote": b'{"choices": []}', "scelte nulle": b'{"choices": null}',
    "scelta strana": b'{"choices": ["x"]}', "byte a caso": bytes(range(256)), "annidato": b'{"a":' + b"[" * 200_000 + b"]" * 200_000 + b"}",
    "token infiniti": json.dumps(_buono(usage={"prompt_tokens": math.inf})).encode(),
    "token non numero": json.dumps(_buono(usage={"prompt_tokens": math.nan})).encode(),
    "uso strano": json.dumps(_buono(usage=[1, 2])).encode(),
}


@pytest.fixture
async def fornitore(monkeypatch):
    """Il server risponde ciò che c'è in `stato`; il trasporto è quello vero."""
    stato = {"corpo": b"{}", "status": 200, "intestazioni": {}}

    async def rispondi(_):
        return web.Response(body=stato["corpo"], status=stato["status"], headers={"Content-Type": "application/json", **stato["intestazioni"]})

    app = web.Application()
    app.router.add_post("/{coda:.*}", rispondi)
    trasporto = TrasportoHTTP()
    async with TestServer(app) as server:
        yield stato, Fornitore("prova", str(server.make_url("/v1")), "k", "m"), trasporto
        await trasporto.chiudi()


async def _chiama(trasporto, f, cosa="completa"):
    if cosa == "completa":
        return await trasporto.completa(f, [{"role": "user", "content": "x"}], 10)
    return await (trasporto.immagine(f, "x") if cosa == "immagine" else trasporto.moderazione_immagine(f, b"png"))


@pytest.mark.parametrize("nome", CORPI_ROTTI)
@pytest.mark.parametrize("cosa", ["completa", "immagine", "moderazione"])
async def test_ogni_risposta_rotta_e_un_errore_del_fornitore(fornitore, nome, cosa):
    stato, f, trasporto = fornitore
    stato["corpo"] = CORPI_ROTTI[nome]
    with pytest.raises(ErroreFornitore):
        await _chiama(trasporto, f, cosa)


@pytest.mark.parametrize("compresso", [False, True])
async def test_una_risposta_enorme_si_taglia_anche_se_compressa(fornitore, monkeypatch, compresso):
    monkeypatch.setattr(ai_providers, "MAX_BYTES_RISPOSTA", 100_000)
    stato, f, trasporto = fornitore
    grande = json.dumps(_buono(resto="a" * 5_000_000)).encode()
    stato["corpo"] = gzip.compress(grande) if compresso else grande
    stato["intestazioni"] = {"Content-Encoding": "gzip"} if compresso else {}
    with pytest.raises(ErroreFornitore):
        await _chiama(trasporto, f)


async def test_i_token_negativi_non_scontano_la_spesa(fornitore):
    stato, f, trasporto = fornitore
    stato["corpo"] = json.dumps(_buono(usage={"prompt_tokens": -5000, "completion_tokens": 7})).encode()
    esito = await _chiama(trasporto, f)
    assert (esito.testo, esito.token_in, esito.token_out) == ("ciao", 0, 7)


@pytest.mark.parametrize("valore,atteso", [("30", 30), ("-4", 0), ("inf", None), ("nan", None), ("domani", None), (None, None)])
def test_la_pausa_chiesta_dal_fornitore_e_sempre_un_tempo_sensato(valore, atteso):
    assert _retry_after({"Retry-After": valore} if valore else {}) == atteso


async def test_errori_http_portano_lo_stato(fornitore):
    stato, f, trasporto = fornitore
    for codice in (401, 429, 500, 503):
        stato["status"], stato["intestazioni"] = codice, {"Retry-After": "12"}
        with pytest.raises(ErroreFornitore) as e:
            await _chiama(trasporto, f)
        assert (e.value.stato, e.value.retry_after) == (codice, 12)


async def test_fornitore_spento_o_muto(monkeypatch):
    trasporto = TrasportoHTTP()
    try:
        with pytest.raises(ErroreFornitore) as e:
            await _chiama(trasporto, Fornitore("giu", "http://127.0.0.1:9", "k", "m"))
        assert e.value.stato == 0
    finally:
        await trasporto.chiudi()
