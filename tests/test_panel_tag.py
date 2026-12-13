"""
tests/test_panel_tag.py
=======================
Pagina «Gruppi di tag» del pannello (WP1, D16): le stesse funzioni di `/admin-messaggi-tag gruppi`; solo admin; CSRF; canale o ruolo di un altro server rifiutati.
"""

import pytest

from core import tag_gruppi_servizio as servizio
from core.i18n import ErroreTesto
from core.repositories.custom_command_repo import custom_command_repo
from tests.support.discord_fakes import fake_text_channel
from tests.test_panel_accesso import ADMIN, GUILD, LETTORE, R_ALTRO, ambiente, _come  # noqa: F401
from tests.test_web_panel_server import _csrf

URL = f"/server/{GUILD}/tag-gruppi"


async def test_gruppo_dal_pannello(ambiente, monkeypatch):  # noqa: F811
    canale = fake_text_channel(951, "tag")
    canale.position = 0
    ambiente.guild.text_channels = [canale]
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        dati = {"csrf": csrf, "azione": "salva", "gruppo": "aiuti", "canale": "951", "ruolo": str(R_ALTRO)}
        assert (await client.post(URL, data={**dati, "csrf": "no"}, allow_redirects=False)).status in (400, 403)
        r = await client.post(URL, data=dati, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok")
        g = await custom_command_repo.elenco_gruppi(GUILD)
        assert [(x["gruppo"], x["canale_id"], x["ruolo_id"]) for x in g] == [("aiuti", 951, R_ALTRO)]
        assert "aiuti" in await (await client.get(URL)).text()
        for storto in ({"gruppo": "no spazi!"}, {"canale": "999"}, {"ruolo": "12"}):
            r = await client.post(URL, data={**dati, **storto}, allow_redirects=False)
            assert "?e=" in r.headers["Location"] and not r.headers["Location"].endswith("?e=ok"), storto
        r = await client.post(URL, data={"csrf": csrf, "azione": "togli", "gruppo": "aiuti"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=tolto") and await custom_command_repo.elenco_gruppi(GUILD) == []
    finally:
        await client.close()


async def test_punto_unico_rifiuta_il_nome_storto(ambiente):  # noqa: F811
    with pytest.raises(ErroreTesto):
        await servizio.imposta_gruppo_tag(GUILD, "", None, None)


async def test_solo_admin(ambiente):  # noqa: F811
    client = await _come(ambiente, LETTORE)
    try:
        assert (await client.get(URL)).status == 403
    finally:
        await client.close()
