"""
tests/test_desktop_corpo.py
===========================
Caccia al pannello (#177, WB1) voce 2: un corpo JSON che arriva in più pezzi si legge tutto, con il tetto.
"""

import asyncio

from tests.test_desktop_api import _auth, mondo  # noqa: F401

CORPO = b'{"testo": "", "lingua": "it"}'


async def _pezzi(*parti):
    for n, parte in enumerate(parti):
        if n:
            await asyncio.sleep(0.1)
        yield parte


async def test_corpo_in_due_pezzi_si_legge_intero(mondo):
    r = await mondo.client.post("/api/desktop/traduci", data=_pezzi(CORPO[:10], CORPO[10:]), headers=_auth(mondo))
    assert r.status != 413 and (await r.json()).get("errore") != "corpo_non_valido"


async def test_corpo_in_due_pezzi_con_content_length(mondo):
    h = {**_auth(mondo), "Content-Length": str(len(CORPO))}
    r = await mondo.client.post("/api/desktop/traduci", data=_pezzi(CORPO[:10], CORPO[10:]), headers=h)
    assert r.status != 413 and (await r.json()).get("errore") != "corpo_non_valido"


async def test_corpo_in_pezzi_troppo_grande_si_rifiuta(mondo):
    grosso = b'{"testo": "' + b"a" * 20000 + b'"}'
    r = await mondo.client.post("/api/desktop/traduci", data=_pezzi(grosso[:9000], grosso[9000:]), headers=_auth(mondo))
    assert r.status == 413
