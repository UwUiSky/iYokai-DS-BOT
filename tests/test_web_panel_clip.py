"""
tests/test_web_panel_clip.py
============================
Pagina pubblica /clip/<codice> (CL2, D159): link fresco a ogni apertura, CSP stretta con il solo video della CDN, meta tag
per l'anteprima, nessun testo dell'utente senza escape, rimozione solo dell'autore con CSRF.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiohttp.test_utils import TestClient, TestServer

from core import clip_servizio as servizio
from core import web_panel_clip as pagina
from core import web_panel_logic as regole
from core.repositories.clip_repo import ClipRepository
from core.web_panel_server import build_app

ME = 10
FRESCO = "https://cdn.discordapp.com/attachments/1/2/clip-x.mp4?ex=aa&is=bb&hm=cc"


@pytest.fixture
async def sito(clean_db, monkeypatch):
    repo = ClipRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr(pagina, "clip_repo", repo)
    monkeypatch.setattr(servizio, "clip_repo", repo)
    link = AsyncMock(return_value=FRESCO)
    monkeypatch.setattr(servizio, "link_fresco", link)
    bot = MagicMock()
    bot.get_user = MagicMock(return_value=SimpleNamespace(display_name="Ann <b>"))
    sessioni = SimpleNamespace(utente_della_sessione=AsyncMock(side_effect=lambda h: ME if h else None))
    app = build_app(
        bot=bot, sessioni=sessioni, oauth=MagicMock(), client_id="1", client_secret="s" * 8,
        url_pubblico="https://pannello.test", chiave="k" * 48, ponte=SimpleNamespace(e_proprietario=lambda u: False, e_bloccato=AsyncMock(return_value=False)),
    )
    riga = await repo.crea(codice="abcdefghjk", user_id=ME, titolo="Ace <script>", gioco="Valorant", durata_s=3, dimensione=9, tipo="mp4",
                           channel_id=1, message_id=2, attachment_id=2, filename="f")
    async with TestClient(TestServer(app)) as client:
        yield SimpleNamespace(client=client, repo=repo, link=link, riga=riga, bot=bot, chiave="k" * 48)


async def test_pagina_con_video_fresco_csp_e_anteprima(sito):
    r = await sito.client.get("/clip/abcdefghjk")
    html = await r.text()
    assert r.status == 200
    assert f'<video controls preload="metadata" playsinline src="{FRESCO.replace("&", "&amp;")}"' in html
    assert 'property="og:video"' in html and 'property="og:video:type" content="video/mp4"' in html and 'property="og:title"' in html
    assert "<script>" not in html and "&lt;script&gt;" in html and "Ann &lt;b&gt;" in html  # testi dell'utente con escape
    csp = r.headers["Content-Security-Policy"]
    assert csp == regole.CSP_CLIP and "media-src https://cdn.discordapp.com" in csp and "script-src" not in csp and "frame-src" not in csp
    assert "default-src 'none'" in csp and "frame-ancestors 'none'" in csp
    assert sito.link.await_count == 1
    await sito.client.get("/clip/abcdefghjk")
    assert sito.link.await_count == 2  # un link nuovo a ogni apertura


async def test_senza_link_la_pagina_dice_che_non_e_disponibile(sito):
    sito.link.return_value = None
    r = await sito.client.get("/clip/abcdefghjk")
    html = await r.text()
    assert r.status == 200 and "<video" not in html and "og:video" not in html


async def test_codice_sconosciuto_o_storto_404(sito):
    for codice in ("zzzzzzzzzz", "ABC", "x" * 30, "a-b"):
        assert (await sito.client.get(f"/clip/{codice}")).status == 404
    assert regole.SCHEDA_CLIP.match("/clip/abcdefghjk") and not regole.SCHEDA_CLIP.match("/clip/abc/rimuovi")


async def test_tutte_le_altre_pagine_non_hanno_il_video(sito):
    r = await sito.client.get("/privacy")
    assert "media-src" not in r.headers["Content-Security-Policy"]


async def test_il_limite_per_indirizzo(sito):
    stati = [(await sito.client.get("/clip/zzzzzzzzzz")).status for _ in range(31)]
    assert stati[:30] == [404] * 30 and stati[30] == 429


def _accedi(sito):
    sito.client.session.cookie_jar.update_cookies({regole.nome_cookie_sessione("https://pannello.test"): "tok"})


async def test_rimuovere_serve_l_accesso(sito):
    r = await sito.client.post("/clip/abcdefghjk/rimuovi", allow_redirects=False)
    assert r.status == 302 and r.headers["Location"] == "/accedi"
    assert await sito.repo.per_codice("abcdefghjk") is not None


async def test_rimozione_solo_dell_autore_con_csrf(sito, monkeypatch):
    rimuovi = AsyncMock(return_value=True)
    monkeypatch.setattr(servizio, "rimuovi", rimuovi)
    _accedi(sito)
    pagina_html = await (await sito.client.get("/clip/abcdefghjk")).text()
    assert "/clip/abcdefghjk/rimuovi" in pagina_html  # l'autore vede il bottone
    csrf = pagina_html.split('name="csrf" value="')[1].split('"')[0]
    r = await sito.client.post("/clip/abcdefghjk/rimuovi", data={"csrf": "sbagliato"})
    assert r.status == 403 and not rimuovi.called
    r = await sito.client.post("/clip/abcdefghjk/rimuovi", data={"csrf": csrf})
    assert r.status == 200 and rimuovi.await_count == 1
    # un'altra persona non vede il bottone e non può rimuovere
    altra = await sito.repo.crea(codice="bbbbbbbbbb", user_id=77, titolo="x", gioco="", durata_s=0, dimensione=1, tipo="webm",
                                 channel_id=1, message_id=3, attachment_id=3, filename="f")
    html = await (await sito.client.get("/clip/bbbbbbbbbb")).text()
    assert "/rimuovi" not in html and 'content="video/webm"' in html
    r = await sito.client.post("/clip/bbbbbbbbbb/rimuovi", data={"csrf": csrf})
    assert r.status == 404 and rimuovi.await_count == 1


async def test_rimozione_rifiutata_da_discord_502(sito, monkeypatch):
    monkeypatch.setattr(servizio, "rimuovi", AsyncMock(return_value=False))
    _accedi(sito)
    html = await (await sito.client.get("/clip/abcdefghjk")).text()
    csrf = html.split('name="csrf" value="')[1].split('"')[0]
    r = await sito.client.post("/clip/abcdefghjk/rimuovi", data={"csrf": csrf})
    assert r.status == 502
