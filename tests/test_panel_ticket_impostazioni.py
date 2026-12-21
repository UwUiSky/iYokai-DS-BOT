"""
tests/test_panel_ticket_impostazioni.py
=======================================
Pagina «Ticket: impostazioni» (WP1, #91, D16): stesse funzioni dei comandi (`core/ticket/ticket_setup.py`, chiave Bloxlink, archivio dei transcript);
la chiave non torna mai nella pagina; solo gli admin; CSRF; categoria, ruoli e canali sono di questo server.
"""

from unittest.mock import MagicMock

import discord
import pytest

from core import ticket_archivio_canale as archivio
from core import ticket_integrazioni_servizio as integrazioni
from core import ticket_setup
from core.database import db
from tests.support.discord_fakes import fake_text_channel
from tests.test_panel_accesso import ADMIN, GUILD, LETTORE, R_ALTRO, ambiente, _come  # noqa: F401
from tests.test_web_panel_server import _csrf

URL = f"/server/{GUILD}/ticket/impostazioni"
CATEGORIA, CANALE = 8801, 777


@pytest.fixture
def tk(ambiente, monkeypatch):  # noqa: F811
    categoria = MagicMock(spec=discord.CategoryChannel)
    categoria.id, categoria.name = CATEGORIA, "Ticket"
    canale = fake_text_channel(CANALE, "archivio")
    canale.position = 0
    canale.permissions_for = MagicMock(return_value=discord.Permissions(view_channel=True, send_messages=True, attach_files=True))
    g = ambiente.guild
    g.categories, g.text_channels = [categoria], [canale]
    g.get_channel = MagicMock(side_effect=lambda i: {CATEGORIA: categoria, CANALE: canale}.get(i))
    g.get_channel_or_thread = MagicMock(side_effect=lambda i: {CANALE: canale}.get(i))
    g.me = MagicMock()
    ambiente.canale = canale
    return ambiente


async def test_salva_categoria_ruolo_e_roblox_dalla_funzione_del_comando(tk, monkeypatch):
    client = await _come(tk, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        dati = {"csrf": csrf, "azione": "base", "categoria": str(CATEGORIA), "ruolo": str(R_ALTRO), "roblox": "0"}
        assert (await client.post(URL, data={k: v for k, v in dati.items() if k != "csrf"}, allow_redirects=False)).status in (400, 403)
        r = await client.post(URL, data=dati, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok_base")
        assert await db.get_guild_setting(GUILD, ticket_setup.SETTING_CATEGORIA) == CATEGORIA
        assert await db.get_guild_setting(GUILD, ticket_setup.SETTING_RUOLO) == R_ALTRO
        pagina = await (await client.get(URL)).text()
        assert "selected" in pagina and "Ticket" in pagina
        for male, chiave in (({"categoria": "999"}, "categoria_non_valida"), ({"categoria": "x"}, "dati_non_validi"), ({"ruolo": "424242"}, "ruolo_non_valido"),
                             ({"roblox": "forse"}, "dati_non_validi"), ({"roblox": "1"}, "senza_chiave")):
            r = await client.post(URL, data={**dati, **male}, allow_redirects=False)
            assert r.headers["Location"].endswith(f"?e={chiave}"), male
            assert "pw_tkimp" not in await (await client.get(r.headers["Location"])).text()
        assert await db.get_guild_setting(GUILD, "ticket_roblox") is False
    finally:
        await client.close()


async def test_ruoli_di_supporto_con_livello_e_tetto(tk):
    client = await _come(tk, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        base = {"csrf": csrf, "azione": "ruolo_aggiungi", "ruolo": str(R_ALTRO)}
        r = await client.post(URL, data={**base, "livello": "admin"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok_ruolo")
        assert await db.get_guild_setting(GUILD, ticket_setup.SETTING_RUOLI) == [R_ALTRO]
        r = await client.post(URL, data={**base, "livello": "capo"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=livello_non_valido")
        r = await client.post(URL, data={**base, "ruolo": "424242"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ruolo_non_valido")
        r = await client.post(URL, data={"csrf": csrf, "azione": "ruolo_togli", "ruolo": str(R_ALTRO)}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok_ruolo_tolto") and await db.get_guild_setting(GUILD, ticket_setup.SETTING_RUOLI) == []
        r = await client.post(URL, data={"csrf": csrf, "azione": "ruolo_togli", "ruolo": str(R_ALTRO)}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=non_c_era")
        await db.set_guild_setting(GUILD, ticket_setup.SETTING_RUOLI, [1000 + i for i in range(ticket_setup.MAX_RUOLI_SUPPORTO)])
        r = await client.post(URL, data=base, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=troppi_ruoli")
    finally:
        await client.close()


async def test_la_chiave_bloxlink_non_si_rivede_e_il_vuoto_la_toglie(tk, monkeypatch):
    visto = []

    async def finta(guild_id, testo, attore):
        visto.append((guild_id, testo, attore))
        return integrazioni.Esito.SALVATA if testo else integrazioni.Esito.TOLTA

    async def stato(guild_id):
        return (bool(visto and visto[-1][1]), False)

    monkeypatch.setattr(integrazioni, "imposta", finta)
    monkeypatch.setattr(integrazioni, "stato", stato)
    client = await _come(tk, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        r = await client.post(URL, data={"csrf": csrf, "azione": "bloxlink", "chiave": "segretissima-1234"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok_bloxlink") and visto == [(GUILD, "segretissima-1234", ADMIN)]
        assert "segretissima" not in await (await client.get(URL)).text()
        r = await client.post(URL, data={"csrf": csrf, "azione": "bloxlink", "chiave": ""}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok_bloxlink_tolta")
    finally:
        await client.close()


async def test_canale_dell_archivio(tk):
    client = await _come(tk, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        dati = {"csrf": csrf, "azione": "archivio"}
        r = await client.post(URL, data={**dati, "canale": str(CANALE)}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok_archivio") and await archivio.canale_scelto(GUILD) == CANALE
        for male in ("888", "x"):
            r = await client.post(URL, data={**dati, "canale": male}, allow_redirects=False)
            assert r.headers["Location"].endswith("?e=archivio_non_valido")
        tk.canale.permissions_for = MagicMock(return_value=discord.Permissions(view_channel=True))
        r = await client.post(URL, data={**dati, "canale": str(CANALE)}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=archivio_permessi")
        r = await client.post(URL, data={**dati, "canale": ""}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok_archivio_tolto") and await archivio.canale_scelto(GUILD) is None
    finally:
        await client.close()


async def test_solo_gli_admin(tk):
    client = await _come(tk, LETTORE)
    try:
        assert (await client.get(URL)).status == 403
        csrf = await _csrf(client, f"/server/{GUILD}")
        r = await client.post(URL, data={"csrf": csrf, "azione": "archivio", "canale": str(CANALE)}, allow_redirects=False)
        assert r.status == 403 and await archivio.canale_scelto(GUILD) is None
    finally:
        await client.close()
