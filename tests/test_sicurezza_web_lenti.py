"""
tests/test_sicurezza_web_lenti.py
=================================
W8: i server HTTP del bot chiudono le connessioni lentissime (vuote, intestazioni a metà, corpo a metà) e hanno un
tetto di connessioni. Server veri su una porta locale, socket veri.
Funzioni coperte: SPEC §24.1
"""

import asyncio
import pathlib
import re

import pytest
from aiohttp import web

from core import server_protetto as sp


@pytest.fixture
async def server(monkeypatch):
    for nome, valore in (("TEMPO_INTESTAZIONI", 0.5), ("TEMPO_CORPO", 0.5), ("TEMPO_FERMA", 0.5), ("MAX_PER_INDIRIZZO", 3)):
        monkeypatch.setattr(sp, nome, valore)
    monkeypatch.setattr(sp, "proxy_fidati", lambda testo: frozenset())

    async def eco(request: web.Request) -> web.Response:
        return web.Response(body=await request.read())

    app = web.Application()
    app.router.add_post("/", eco)
    runner = await sp.avvia(app, "127.0.0.1", 0, access_log=None)
    yield runner.addresses[0][1]
    await runner.cleanup()


async def _chiusa_entro(porta: int, inviato: bytes, secondi: float = 4) -> bool:
    lettore, scrittore = await asyncio.open_connection("127.0.0.1", porta)
    try:
        if inviato:
            scrittore.write(inviato)
            await scrittore.drain()
        try:
            await asyncio.wait_for(lettore.read(), secondi)
        except TimeoutError:
            return False
        except ConnectionError:
            return True
        return True
    finally:
        scrittore.close()


TESTA = b"POST / HTTP/1.1\r\nHost: x\r\nContent-Length: 10\r\n\r\n"


@pytest.mark.parametrize("inviato", [b"", b"POST / HTTP/1.1\r\nHost: x\r\n", TESTA + b"abc"], ids=["vuota", "intestazioni", "corpo"])
async def test_la_connessione_lenta_viene_chiusa(server, inviato):
    assert await _chiusa_entro(server, inviato)


async def test_la_richiesta_normale_passa(server):
    lettore, scrittore = await asyncio.open_connection("127.0.0.1", server)
    scrittore.write(TESTA + b"0123456789")
    assert b"0123456789" in await asyncio.wait_for(lettore.read(), 4)  # poi la connessione ferma si chiude
    scrittore.close()


async def test_oltre_il_tetto_per_indirizzo_si_chiude_subito(server, monkeypatch):
    monkeypatch.setattr(sp, "TEMPO_INTESTAZIONI", 30)
    aperte = [await asyncio.open_connection("127.0.0.1", server) for _ in range(3)]
    try:
        assert await _chiusa_entro(server, b"", 2)
    finally:
        for _, scrittore in aperte:
            scrittore.close()
    await asyncio.sleep(0.2)
    lettore, scrittore = await asyncio.open_connection("127.0.0.1", server)  # liberati i posti si entra di nuovo
    scrittore.write(TESTA + b"0123456789")
    assert b"0123456789" in await asyncio.wait_for(lettore.read(), 4)
    scrittore.close()


def test_nessun_server_del_bot_si_avvia_da_solo():
    """Chi apre una porta passa da `server_protetto.avvia`."""
    colpevoli = [
        str(p) for p in pathlib.Path("core").rglob("*.py")
        if p.name != "server_protetto.py" and re.search(r"web\.(TCPSite|AppRunner)\(", p.read_text(encoding="utf-8"))
    ]
    assert not colpevoli
