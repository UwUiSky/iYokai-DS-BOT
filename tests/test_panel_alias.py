"""
tests/test_panel_alias.py
=========================
Pagina «Alias e prefisso» del pannello (WP1, D16): le stesse funzioni di `/admin-bot aggiungi|togli|prefisso`; errori con chiave nota; solo admin; CSRF.
"""

import pytest

from core import alias_servizio as servizio
from tests.test_panel_accesso import ADMIN, GUILD, LETTORE, ambiente, _come  # noqa: F401
from tests.test_web_panel_server import _albero, _csrf

URL = f"/server/{GUILD}/alias"


@pytest.fixture
def con_albero(ambiente):  # noqa: F811
    radici = {g.name: g for g in _albero()}
    ambiente.bot.tree.get_command.side_effect = lambda nome, **k: radici.get(nome)
    ambiente.bot.tree.get_commands.return_value = list(radici.values())
    servizio.svuota_cache()
    return ambiente


async def test_alias_e_prefisso_dal_pannello(con_albero):
    client = await _come(con_albero, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        r = await client.post(URL + "/aggiungi", data={"csrf": "no", "alias": "bb", "comando": "moderazione ban"}, allow_redirects=False)
        assert r.status in (400, 403)
        r = await client.post(URL + "/aggiungi", data={"csrf": csrf, "alias": "bb", "comando": "moderazione ban"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok") and await servizio.risolvi(GUILD, "bb") == "moderazione ban"
        r = await client.post(URL + "/aggiungi", data={"csrf": csrf, "alias": "cc", "comando": "non esiste"}, allow_redirects=False)
        assert r.headers["Location"].endswith("alias_percorso_non_esiste") and await servizio.risolvi(GUILD, "cc") is None
        assert "bb" in await (await client.get(URL)).text()
        r = await client.post(URL + "/togli", data={"csrf": csrf, "alias": "bb"}, allow_redirects=False)
        assert await servizio.risolvi(GUILD, "bb") is None
        r = await client.post(URL + "/togli", data={"csrf": csrf, "alias": "zzz"}, allow_redirects=False)
        assert r.headers["Location"].endswith("alias_non_esiste")
        r = await client.post(URL + "/prefisso", data={"csrf": csrf, "simbolo": "?"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok") and await servizio.prefisso_extra(GUILD) == "?"
        r = await client.post(URL + "/prefisso", data={"csrf": csrf, "simbolo": "/"}, allow_redirects=False)
        assert r.headers["Location"].endswith("alias_prefisso_slash") and await servizio.prefisso_extra(GUILD) == "?"
        await client.post(URL + "/prefisso", data={"csrf": csrf, "simbolo": ""}, allow_redirects=False)
        assert await servizio.prefisso_extra(GUILD) is None
    finally:
        await client.close()


async def test_solo_admin(ambiente):  # noqa: F811
    client = await _come(ambiente, LETTORE)
    try:
        assert (await client.get(URL)).status == 403
    finally:
        await client.close()
