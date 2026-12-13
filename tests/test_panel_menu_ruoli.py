"""
tests/test_panel_menu_ruoli.py
==============================
Pagina «Menu dei ruoli» del pannello (WP1, D16): gruppo e tavolozza dei colori dalle stesse funzioni di `/admin-ruoli-menu gruppo|colori`; solo admin; CSRF;
un menu di un altro server o non «unique» (per i colori) è rifiutato.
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
