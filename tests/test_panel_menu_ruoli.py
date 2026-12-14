"""
tests/test_panel_menu_ruoli.py
==============================
Pagina «Menu dei ruoli» del pannello (WP1, D16): gruppo e tavolozza dei colori dalle stesse funzioni di `/admin-ruoli-menu gruppo|colori`; solo admin; CSRF;
un menu di un altro server o non «unique» (per i colori) è rifiutato.
Immagine del messaggio (WP2): caricamento comune, stessa funzione del comando, copia senza metadati.
"""

import pytest

from core import ruoli_menu_servizio as servizio
from core.i18n import ErroreTesto
from core.repositories.role_menu_repo import role_menu_repo
from tests.test_panel_accesso import ADMIN, GUILD, LETTORE, ambiente, _come  # noqa: F401
from tests.test_web_panel_server import _csrf

URL = f"/server/{GUILD}/menu-ruoli"


@pytest.fixture
def menu(ambiente, monkeypatch):  # noqa: F811
    monkeypatch.setattr(role_menu_repo, "_pool_provider", lambda: ambiente.pool, raising=False)
    return ambiente


async def _crea(guild_id, behavior="normal"):
    return await role_menu_repo.create_menu(guild_id, 1, "select", True, None, "Colori", "", behavior=behavior)


async def test_gruppo_e_colori_dal_pannello(menu):
    unico = await _crea(GUILD, "unique")
    normale = await _crea(GUILD)
    altro = await _crea(GUILD + 1, "unique")
    client = await _come(menu, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        dati = {"csrf": csrf, "menu_id": str(unico), "gruppo": "Tinte", "colori": "1"}
        assert (await client.post(URL, data={**dati, "csrf": "no"}, allow_redirects=False)).status in (400, 403)
        r = await client.post(URL, data=dati, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok")
        m = await role_menu_repo.get_menu(unico)
        assert (m.gruppo, m.colori) == ("tinte", True)
        r = await client.post(URL, data={"csrf": csrf, "menu_id": str(normale), "colori": "1"}, allow_redirects=False)
        assert r.headers["Location"].endswith("ruoli_extra_colori_serve_unique")
        r = await client.post(URL, data={"csrf": csrf, "menu_id": str(altro), "gruppo": "x"}, allow_redirects=False)
        assert r.headers["Location"].endswith("ruoli_extra_menu_non_trovato")
        r = await client.post(URL, data={"csrf": csrf, "menu_id": "abc"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=non_valido")
        r = await client.post(URL, data={"csrf": csrf, "menu_id": str(unico)}, allow_redirects=False)  # vuoto toglie
        m = await role_menu_repo.get_menu(unico)
        assert (m.gruppo, m.colori) == (None, False)
        assert "Colori" in await (await client.get(URL)).text()
    finally:
        await client.close()


async def test_punto_unico_menu_di_un_altro_server(menu):
    altro = await _crea(GUILD + 1)
    with pytest.raises(ErroreTesto):
        await servizio.imposta_colori_menu(GUILD, altro, False)


async def test_solo_admin(ambiente):  # noqa: F811
    client = await _come(ambiente, LETTORE)
    try:
        assert (await client.get(URL)).status == 403
    finally:
        await client.close()


# ---------------------------------------------------------------- immagine (WP2, #91)
import io

import aiohttp
from PIL import Image

URL_IMMAGINE = URL + "/immagine"


def _img(formato="PNG", dimensioni=(40, 30), **opzioni) -> bytes:
    b = io.BytesIO()
    Image.new("RGB", dimensioni, (10, 200, 10)).save(b, formato, **opzioni)
    return b.getvalue()


def _modulo(csrf, menu_id, dati=None, togli=False):
    form = aiohttp.FormData(default_to_multipart=True)  # un modulo del browser con file è sempre multipart
    if csrf is not None:
        form.add_field("csrf", csrf)
    form.add_field("menu_id", str(menu_id))
    if togli:
        form.add_field("togli", "1")
    if dati is not None:
        form.add_field("immagine", dati, filename="x.png", content_type="image/png")
    return form


def _repo_extra(ambiente):
    from core.repositories.ruoli_extra_repo import RuoliExtraRepository

    return RuoliExtraRepository(lambda: ambiente.pool)


async def test_immagine_dal_pannello_e_la_copia_rifatta(menu):
    m = await _crea(GUILD)
    exif = Image.Exif()
    exif[0x010E] = "posizione-gps"
    client = await _come(menu, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        r = await client.post(URL_IMMAGINE, data=_modulo(csrf, m, _img("JPEG", exif=exif.tobytes())), allow_redirects=False)
        assert r.headers["Location"].endswith("?e=pw_rmenu_img_ok")
        salvata = await _repo_extra(menu).immagine_menu(m)
        assert salvata.startswith(b"\x89PNG") and b"posizione-gps" not in salvata
        r = await client.post(URL_IMMAGINE, data=_modulo(csrf, m, togli=True), allow_redirects=False)
        assert r.headers["Location"].endswith("?e=pw_rmenu_img_tolta")
        assert await _repo_extra(menu).immagine_menu(m) is None
    finally:
        await client.close()


async def test_immagine_rifiuti_del_pannello(menu):
    m = await _crea(GUILD)
    altro = await _crea(GUILD + 1)
    client = await _come(menu, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        r = await client.post(URL_IMMAGINE, data=_modulo(None, m, _img()), allow_redirects=False)
        assert r.status == 403
        r = await client.post(URL_IMMAGINE, data=_modulo("no", m, _img()), allow_redirects=False)
        assert r.status == 403
        r = await client.post(URL_IMMAGINE, data=_modulo(csrf, m, b"<svg/>"), allow_redirects=False)
        assert r.headers["Location"].endswith("?e=pw_img_tipo_non_ammesso")
        r = await client.post(URL_IMMAGINE, data=_modulo(csrf, m, _img("BMP")), allow_redirects=False)
        assert r.headers["Location"].endswith("?e=pw_img_tipo_non_ammesso")
        r = await client.post(URL_IMMAGINE, data=_modulo(csrf, m, b"\x89PNG\r\n\x1a\n" + b"rotto" * 20), allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ruoli_extra_img_non_valida")
        r = await client.post(URL_IMMAGINE, data=_modulo(csrf, altro, _img()), allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ruoli_extra_menu_non_trovato")
        r = await client.post(URL_IMMAGINE, data=_modulo(csrf, "abc", _img()), allow_redirects=False)
        assert r.headers["Location"].endswith("?e=non_valido")
        r = await client.post(URL_IMMAGINE, data=_modulo(csrf, m), allow_redirects=False)  # né file né «togli»
        assert r.headers["Location"].endswith("?e=non_valido")
        r = await client.post(URL_IMMAGINE, data=_modulo(csrf, m, b"\0" * (9 * 1024 * 1024)), allow_redirects=False)
        assert r.status == 413
        assert await _repo_extra(menu).immagine_menu(m) is None
        assert await _repo_extra(menu).immagine_menu(altro) is None
    finally:
        await client.close()


async def test_immagine_menu_esterno_si_rifiuta(menu):
    m = await _crea(GUILD)
    await menu.pool.execute("UPDATE role_menus SET external = TRUE WHERE id = $1", m)
    client = await _come(menu, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        r = await client.post(URL_IMMAGINE, data=_modulo(csrf, m, _img()), allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ruoli_extra_img_menu_esterno")
    finally:
        await client.close()


async def test_immagine_solo_admin(menu):
    m = await _crea(GUILD)
    client = await _come(menu, LETTORE)
    try:
        assert (await client.post(URL_IMMAGINE, data=_modulo("x", m, _img()), allow_redirects=False)).status == 403
    finally:
        await client.close()


async def test_il_comando_e_il_pannello_usano_lo_stesso_punto_unico():
    import inspect

    from cogs.utility import ruoli_extra
    from core import web_panel_menu_ruoli

    assert "servizio.imposta_immagine_menu" in inspect.getsource(web_panel_menu_ruoli)
    assert "servizio.imposta_immagine_menu" in inspect.getsource(ruoli_extra)
    assert "imposta_immagine_menu(" not in inspect.getsource(ruoli_extra).replace("servizio.imposta_immagine_menu(", "")
