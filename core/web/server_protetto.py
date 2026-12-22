"""
core/web/server_protetto.py
===========================
Come si avvia un server HTTP del bot (W8): tempo massimo per le intestazioni e per il corpo, connessioni ferme chiuse
e un tetto di connessioni, in tutto e per indirizzo (il proxy fidato non ha il tetto per indirizzo: porta tutti).
Il proxy davanti resta necessario (README): questo è il secondo muro.
Funzioni coperte: SPEC §24.1; SICUREZZA.md §6
Dipende da: core/pannello/web_panel_logic.py
"""

from __future__ import annotations

import asyncio
from collections import Counter

from aiohttp import web

from core.web_panel_logic import chiave_rete, proxy_fidati

TEMPO_INTESTAZIONI = 20
TEMPO_CORPO = 60
TEMPO_CORPO_GRANDE = 900  # video: caricamento multipart e depositi PUT (hanno anche i loro limiti)
TEMPO_FERMA = 30  # connessione aperta senza richieste, dopo la prima
MAX_CONNESSIONI = 400
MAX_PER_INDIRIZZO = 40


class Porta:
    """Le connessioni di un server: quante sono, di chi, e chi non ha ancora finito le intestazioni."""

    def __init__(self, fidati: frozenset[str]) -> None:
        self.fidati = fidati
        self.aperte = 0
        self.per_indirizzo: Counter[str] = Counter()
        self.attese: dict[asyncio.BaseTransport, asyncio.TimerHandle] = {}

    def entra(self, transport) -> str | None:
        """La chiave con cui contare la connessione, o None se è di troppo (va chiusa subito)."""
        nome = transport.get_extra_info("peername")
        indirizzo = str(nome[0]) if nome else "?"
        chiave = "" if indirizzo in self.fidati else chiave_rete(indirizzo)
        if self.aperte >= MAX_CONNESSIONI or (chiave and self.per_indirizzo[chiave] >= MAX_PER_INDIRIZZO):
            return None
        self.aperte += 1
        self.per_indirizzo[chiave] += 1
        self.attese[transport] = asyncio.get_running_loop().call_later(TEMPO_INTESTAZIONI, transport.close)
        return chiave

    def esce(self, transport, chiave: str) -> None:
        self.aperte -= 1
        self.per_indirizzo[chiave] -= 1
        if not self.per_indirizzo[chiave]:
            del self.per_indirizzo[chiave]
        self.intestazioni_arrivate(transport)

    def intestazioni_arrivate(self, transport) -> None:
        attesa = self.attese.pop(transport, None)
        if attesa is not None:
            attesa.cancel()


class _Sorvegliata(asyncio.Protocol):
    """Passa tutto al protocollo di aiohttp e tiene il conto della connessione."""

    def __init__(self, sotto: asyncio.Protocol, porta: Porta) -> None:
        self._sotto, self._porta = sotto, porta
        self._transport = None
        self._chiave: str | None = None

    def connection_made(self, transport) -> None:
        self._transport = transport
        self._chiave = self._porta.entra(transport)
        self._sotto.connection_made(transport)
        if self._chiave is None:
            transport.abort()

    def connection_lost(self, exc) -> None:
        if self._chiave is not None:
            self._porta.esce(self._transport, self._chiave)
            self._chiave = None
        self._sotto.connection_lost(exc)

    def data_received(self, data: bytes) -> None:
        self._sotto.data_received(data)

    def eof_received(self):
        return self._sotto.eof_received()

    def pause_writing(self) -> None:
        self._sotto.pause_writing()

    def resume_writing(self) -> None:
        self._sotto.resume_writing()


def _scadenze(porta: Porta):
    @web.middleware
    async def scadenze(request: web.Request, handler):
        transport = request.transport
        porta.intestazioni_arrivate(transport)
        if not request.body_exists or transport is None:
            return await handler(request)
        grande = request.method == "PUT" or request.content_type.startswith("multipart/")
        contenuto = request.content

        def scaduto() -> None:
            if not contenuto.is_eof():
                transport.close()

        attesa = asyncio.get_running_loop().call_later(TEMPO_CORPO_GRANDE if grande else TEMPO_CORPO, scaduto)
        try:
            return await handler(request)
        finally:
            attesa.cancel()

    return scadenze


class _Sito(web.TCPSite):
    def __init__(self, runner: web.AppRunner, host: str, port: int, porta: Porta) -> None:
        super().__init__(runner, host, port)
        self._porta = porta

    async def start(self) -> None:
        await web.BaseSite.start(self)
        server = self._runner.server
        self._server = await asyncio.get_running_loop().create_server(
            lambda: _Sorvegliata(server(), self._porta), self._host, self._port, backlog=self._backlog
        )


async def avvia(app: web.Application, host: str, port: int, **opzioni_runner) -> web.AppRunner:
    """L'UNICO modo di avviare un server HTTP del bot. Il chiamante lo ferma con `runner.cleanup()`."""
    from core.config import config

    porta = Porta(proxy_fidati(config.WEB_PANEL_TRUSTED_PROXY))
    app.middlewares.insert(0, _scadenze(porta))
    runner = web.AppRunner(app, keepalive_timeout=TEMPO_FERMA, **opzioni_runner)
    await runner.setup()
    await _Sito(runner, host, port, porta).start()
    return runner
