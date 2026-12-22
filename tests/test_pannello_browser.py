"""
tests/test_pannello_browser.py
==============================
Il pannello aperto in un browser vero (Chromium senza finestra): ogni pagina si carica senza errori, senza violare la
CSP e senza allargarsi oltre lo schermo del telefono; un nome ostile resta testo; un modulo salva con i cookie, il
CSRF e l'Origin messi dal browser; una pagina di un altro sito non può né incorniciare né inviare.
"""

import os
import secrets
from urllib.parse import parse_qs, urlparse

import aiohttp
import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer, unused_port

from core import web_panel_accesso as accesso
from core.database import db
from core.repositories.web_panel_session_repo import WebPanelSessionRepository
from core.web_panel_server import build_app
from tests.support import browser
from tests.test_panel_accesso import ADMIN, GUILD, ambiente  # noqa: F401

ESEGUIBILE = browser.trova()
pytestmark = [
    pytest.mark.asyncio,
    pytest.mark.skipif(ESEGUIBILE is None and not os.environ.get("CI"), reason="nessun Chromium in questa macchina"),
]

OSTILE = "<img src=x onerror=alert(1)>\"'><script>alert(2)</script>"
_SERVER = "/server/{guild_id}"
# Le pagine HTML del server senza altri parametri: una nuova entra da sola nel giro.
PAGINE = sorted(
    p.replace("{guild_id}", str(GUILD)) for (m, p) in accesso.TABELLA_ROTTE
    if m == "GET" and p.startswith(_SERVER) and "{" not in p.removeprefix(_SERVER) and not p.endswith(".png")
)
PAGINE_LIBERE = ["/", "/wiki", "/privacy", "/termini", "/modelli", "/miei-dati", "/miei-inviti", "/ruoli-collegati", "/hub"]


@pytest.fixture
async def sito(ambiente, tmp_path):  # noqa: F811
    """Il pannello vero su una porta locale e il browser già entrato come admin."""
    porta = unused_port()
    base = f"http://127.0.0.1:{porta}"
    ambiente.guild.name = OSTILE
    ambiente.guild.owner_id = ADMIN  # backup e join sono solo del proprietario
    ambiente.guild.me.guild_avatar = ambiente.guild.me.guild_banner = None
    ambiente.guild.member_count = 1234
    for ruolo in ambiente.ruoli.values():
        ruolo.name = OSTILE
    ambiente.oauth.utente_id = ADMIN
    app = build_app(
        bot=ambiente.bot, sessioni=WebPanelSessionRepository(pool_provider=lambda: ambiente.pool), oauth=ambiente.oauth,
        client_id="1", client_secret="s" * 8, url_pubblico=base, chiave=secrets.token_urlsafe(48),
    )
    async with TestServer(app, port=porta), browser.Browser(ESEGUIBILE, tmp_path / "profilo") as b:
        await b.apri(base + "/")
        # Discord non c'è: lo `state` si legge dall'indirizzo a cui il pannello ci manderebbe.
        async with aiohttp.ClientSession() as s, s.get(base + "/accedi", allow_redirects=False) as r:
            state = parse_qs(urlparse(r.headers["Location"]).query)["state"][0]
            for nome, c in r.cookies.items():
                await b.chiedi("Network.setCookie", name=nome, value=c.value, url=base, httpOnly=True, sameSite="Lax")
        await b.apri(f"{base}/callback?code=abc&state={state}")
        b.guai.clear()
        yield base, b


async def _controlla(base: str, b, pagine: list[str], larghezza: int) -> list[str]:
    problemi = []
    await b.schermo(larghezza)
    for pagina in pagine:
        b.guai.clear()
        await b.apri(base + pagina)
        vista = await b.js(
            "({stato: performance.getEntriesByType('navigation')[0].responseStatus,"
            " largo: document.documentElement.scrollWidth, schermo: innerWidth, titolo: document.title,"
            " ostile: document.querySelectorAll('img[src=\"x\"], [onerror]').length})"
        )
        if vista["stato"] != 200:
            problemi.append(f"{pagina}: risposta {vista['stato']}")
        if vista["ostile"]:
            problemi.append(f"{pagina}: il nome ostile è diventato un elemento")
        if vista["largo"] > max(vista["schermo"], larghezza) or vista["schermo"] > larghezza:
            problemi.append(f"{pagina}: larga {vista['largo']} su uno schermo di {larghezza}")
        if not vista["titolo"]:
            problemi.append(f"{pagina}: senza titolo")
        problemi += [f"{pagina}: {g}" for g in b.guai]
    return problemi


@pytest.mark.parametrize("larghezza", [360, 1280])
async def test_ogni_pagina_si_apre_pulita(sito, larghezza):
    base, b = sito
    assert len(PAGINE) > 30
    problemi = await _controlla(base, b, PAGINE + PAGINE_LIBERE, larghezza)
    assert not problemi, "\n".join(problemi)


async def test_un_modulo_salva_dal_browser(sito):
    base, b = sito
    modulo = f'form[action="/server/{GUILD}/lingua"]'
    await b.apri(f"{base}/server/{GUILD}")
    await b.js(f"void (document.querySelector('{modulo} [name=lingua]').value = 'en')")
    await b.invia_modulo(modulo)
    assert await db.get_guild_language(GUILD) == "en"
    assert not b.guai


async def test_un_altro_sito_non_incornicia_e_non_invia(sito):
    base, b = sito
    altro = web.Application()

    async def trappola(_):
        return web.Response(content_type="text/html", text=f"""
            <iframe src="{base}/server/{GUILD}"></iframe>
            <form method="post" action="{base}/server/{GUILD}/lingua"><input name="lingua" value="fr"></form>""")

    altro.router.add_get("/", trappola)
    prima = await db.get_guild_language(GUILD)
    async with TestServer(altro) as cattivo:
        await b.apri(str(cattivo.make_url("/")))
        assert any("frame" in g.lower() for g in b.guai), b.guai  # X-Frame-Options / frame-ancestors
        await b.invia_modulo("form")
    assert await b.js("performance.getEntriesByType('navigation')[0].responseStatus") in (302, 400, 403)
    assert await db.get_guild_language(GUILD) == prima
