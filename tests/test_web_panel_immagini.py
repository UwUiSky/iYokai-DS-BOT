"""
tests/test_web_panel_immagini.py
================================
Caricamento sicuro e comune delle immagini del pannello (WP2, #91): tipo deciso dai byte e non dal nome, tetto di byte letto
a pezzi, tetto di pixel, nessun campo inatteso.
"""

import io

import aiohttp
import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from PIL import Image

from core import web_panel_immagini as imm


def _immagine(formato="PNG", dimensioni=(40, 30), **opzioni) -> bytes:
    b = io.BytesIO()
    Image.new("RGB", dimensioni, (200, 10, 10)).save(b, formato, **opzioni)
    return b.getvalue()


@pytest.mark.parametrize("formato", ["PNG", "JPEG", "WEBP", "GIF"])
def test_il_tipo_si_decide_dai_byte(formato):
    assert imm.controlla_byte_immagine(_immagine(formato)) in ("png", "jpeg", "webp", "gif")


@pytest.mark.parametrize("dati", [b"testo", b"<svg xmlns='x'/>", _immagine("BMP"), b"", b"MZ\x90\x00" + b"\0" * 100])
def test_un_tipo_non_ammesso_si_rifiuta_anche_se_il_nome_dice_png(dati):
    with pytest.raises(imm.ImmagineRifiutata) as e:
        imm.controlla_byte_immagine(dati)
    assert e.value.chiave == "pw_img_tipo_non_ammesso"


def test_troppi_pixel_si_rifiutano_prima_di_decodificare():
    b = io.BytesIO()
    Image.new("1", (5000, 5000)).save(b, "PNG")
    with pytest.raises(imm.ImmagineRifiutata) as e:
        imm.controlla_byte_immagine(b.getvalue())
    assert e.value.chiave == "pw_img_troppi_pixel"


def test_troppi_byte_si_rifiutano():
    with pytest.raises(imm.ImmagineRifiutata) as e:
        imm.controlla_byte_immagine(b"\x89PNG\r\n\x1a\n" + b"\0" * imm.MAX_BYTE)
    assert e.value.chiave == "pw_img_troppo_grande"


# ------------------------------------------------------------ lettura del modulo


async def _client(esito: dict) -> TestClient:
    async def gestore(request: web.Request) -> web.Response:
        try:
            esito["campi"] = await imm.leggi_caricamento(request, testi=("tipo",))
        except imm.CaricamentoRifiutato as errore:
            return web.Response(status=errore.stato, text=errore.chiave)
        return web.Response(text="ok")

    app = web.Application(client_max_size=8 * 1024)
    app.router.add_post("/", gestore)
    client = TestClient(TestServer(app))
    await client.start_server()
    return client


def _modulo(**campi) -> aiohttp.FormData:
    form = aiohttp.FormData()
    for nome, valore in campi.items():
        if nome == "immagine":
            form.add_field(nome, valore, filename="../../etc/passwd.png", content_type="image/png")
        else:
            form.add_field(nome, valore)
    return form


async def test_il_modulo_si_legge_e_il_nome_del_file_non_conta():
    esito: dict = {}
    client = await _client(esito)
    try:
        dati = _immagine(dimensioni=(300, 300))
        r = await client.post("/", data=_modulo(csrf="abc", tipo="x" * 1000, immagine=dati))
        assert r.status == 200
        assert esito["campi"]["immagine"] == dati and esito["campi"]["csrf"] == "abc" and len(esito["campi"]["tipo"]) <= 256
    finally:
        await client.close()


async def test_una_parte_inattesa_si_rifiuta():
    client = await _client({})
    try:
        r = await client.post("/", data=_modulo(csrf="abc", altro="1", immagine=_immagine()))
        assert (r.status, await r.text()) == (400, "pw_err_richiesta_non_valida")
    finally:
        await client.close()


async def test_il_tetto_si_applica_mentre_si_legge_senza_content_length():
    """Senza `Content-Length` (trasferimento a pezzi) il file si ferma al tetto: non si carica tutto in memoria."""
    client = await _client({})
    try:
        async def pezzi():
            yield b"--B\r\nContent-Disposition: form-data; name=\"immagine\"; filename=\"a.png\"\r\n\r\n"
            for _ in range(imm.MAX_BYTE // 65536 + 4):
                yield b"\0" * 65536
            yield b"\r\n--B--\r\n"

        r = await client.post("/", data=pezzi(), headers={"Content-Type": "multipart/form-data; boundary=B"})
        assert r.status in (400, 413)
    finally:
        await client.close()


async def test_un_file_troppo_grande_si_rifiuta_dalla_lunghezza_dichiarata():
    client = await _client({})
    try:
        r = await client.post("/", data=_modulo(csrf="a", immagine=b"\0" * (imm.MAX_BYTE + 200_000)))
        assert (r.status, await r.text()) == (413, "pw_err_file_troppo_grande")
    finally:
        await client.close()


async def test_il_413_di_aiohttp_resta_come_causa(monkeypatch):
    """B904: il «troppo grande» del lettore di aiohttp diventa il nostro errore con la causa vera attaccata (log leggibili)."""
    from types import SimpleNamespace

    class _LettoreCheSupera:
        def __init__(self, *args, **kwargs):
            pass

        def __aiter__(self):
            return self

        async def __anext__(self):
            raise web.HTTPRequestEntityTooLarge(max_size=1, actual_size=2)

    monkeypatch.setattr(imm, "MultipartReader", _LettoreCheSupera)
    with pytest.raises(imm.CaricamentoRifiutato) as e:
        await imm.leggi_caricamento(SimpleNamespace(content_length=10, headers={}, content=None))
    assert isinstance(e.value.__cause__, web.HTTPRequestEntityTooLarge)

