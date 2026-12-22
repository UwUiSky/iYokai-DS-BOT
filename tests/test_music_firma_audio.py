"""
tests/test_music_firma_audio.py
===============================
Un link diretto arriva a Lavalink solo se il file è audio o video davvero (#150): un «.mp3» che dentro è un elenco di
indirizzi (M3U, PLS, XSPF) farebbe aprire a Lavalink un indirizzo interno scelto da altri. Server HTTP vero in locale.
"""

from unittest.mock import AsyncMock, patch

import pytest
from aiohttp import web

from tests.support.area import area
player_module = area("cogs.music.player")
from cogs.music.player import MusicCog
from core import firma_audio, safe_http
from core.firma_audio import e_audio_o_video, link_audio_vero

MP3 = b"\xff\xfb\x90\x64" + bytes(4000)


@pytest.mark.parametrize("inizio", [
    b"ID3\x04\x00", MP3[:64], b"\xff\xf1\x50\x80", b"OggS\x00", b"fLaC\x00", b"RIFF\x24\x00\x00\x00WAVEfmt ", b"FORM\x00\x00\x00\x00AIFF",
    b"\x00\x00\x00\x20ftypisom", b"\x00\x00\x00\x20ftypM4A ", b"\x1aE\xdf\xa3\x01",
])
def test_i_contenitori_veri_passano(inizio):
    assert e_audio_o_video(inizio)


@pytest.mark.parametrize("inizio", [
    b"#EXTM3U\nhttp://169.254.169.254/", b"http://127.0.0.1:2333/", b"[playlist]\nFile1=http://10.0.0.1/", b"<?xml version", b"<asx",
    b"\xef\xbb\xbf#EXTM3U", b"\xff\xfe#\x00E\x00X\x00", b"RIFF\x24\x00\x00\x00WEBP", b"MZ\x90\x00", b"\x89PNG", b"", b"\xff",
])
def test_elenchi_testi_e_altri_file_non_passano(inizio):
    assert not e_audio_o_video(inizio)


@pytest.fixture
async def servi(monkeypatch):
    """Un sito vero su 127.0.0.1, con il controllo di indirizzo e porta spento solo per lui."""
    letti = {"byte": 0}

    async def file(richiesta):
        nome = richiesta.match_info["nome"]
        if nome == "salta.mp3":
            raise web.HTTPFound("https://altrove.example/x.mp3")
        letti["range"] = richiesta.headers.get("Range")
        return web.Response(body={"vero.mp3": MP3, "finto.mp3": b"#EXTM3U\nhttp://127.0.0.1/"}.get(nome, b""), content_type="audio/mpeg")

    app = web.Application()
    app.router.add_get("/{nome}", file)
    runner = web.AppRunner(app)
    await runner.setup()
    sito = web.TCPSite(runner, "127.0.0.1", 0)
    await sito.start()
    monkeypatch.setattr(safe_http, "_ip_e_bloccato", lambda ip: False)
    monkeypatch.setattr(safe_http, "ALLOWED_PORTS", {80, 443, runner.addresses[0][1]})
    yield f"http://127.0.0.1:{runner.addresses[0][1]}", letti
    await safe_http.chiudi_sessione_condivisa()
    await runner.cleanup()


async def test_si_guardano_i_primi_byte_non_il_content_type(servi):
    base, letti = servi
    assert await link_audio_vero(f"{base}/vero.mp3") is True
    assert letti["range"] == "bytes=0-63"
    assert await safe_http.safe_primi_byte(f"{base}/vero.mp3", 64) == MP3[:64]  # anche se il sito manda tutto il file
    assert await link_audio_vero(f"{base}/finto.mp3") is False
    assert await link_audio_vero(f"{base}/manca.mp3") is False


async def test_un_redirect_fuori_dall_elenco_si_rifiuta_senza_leggere(servi, monkeypatch):
    base, _letti = servi
    monkeypatch.setattr(firma_audio, "safe_segui_redirect", AsyncMock(return_value="https://altrove.example/x.mp3"))
    leggi = AsyncMock()
    monkeypatch.setattr(firma_audio, "safe_primi_byte", leggi)
    assert await link_audio_vero(f"{base}/salta.mp3") is False
    leggi.assert_not_called()


async def test_un_finto_mp3_non_arriva_a_lavalink():
    with patch.object(player_module, "url_e_sicuro", new=AsyncMock(return_value=True)), patch.object(
        firma_audio, "safe_segui_redirect", new=AsyncMock(side_effect=lambda u: u)
    ), patch.object(firma_audio, "safe_primi_byte", new=AsyncMock(return_value=b"#EXTM3U\nhttp://127.0.0.1/")), patch(
        "wavelink.Playable.search", new=AsyncMock()
    ) as ricerca:
        assert await MusicCog._cerca_su("https://cdn.discordapp.com/attachments/1/2/canzone.mp3", object()) is None
    ricerca.assert_not_called()
