"""
tests/test_panel_risposte.py
============================
Pagina «Risposte del bot» del pannello (#122, D16, WP1): stessa funzione di `/admin-bot-config risposte`; i colori sono premium come nel
comando; solo gli admin; CSRF obbligatorio; il canale è di questo server.
"""

import pytest

from core import risposte_server as rs
from core import web_panel_risposte as pagina_risposte
from core.database import db
from tests.support.discord_fakes import fake_text_channel
from tests.test_panel_accesso import ADMIN, GUILD, LETTORE, ambiente, _come  # noqa: F401
from tests.test_web_panel_server import _csrf

URL = f"/server/{GUILD}/risposte"


@pytest.fixture
def con_canale(ambiente):  # noqa: F811
    canale = fake_text_channel(777, "bot")
    canale.position = 0
    ambiente.guild.text_channels = [canale]
    return ambiente


def _premium(monkeypatch, valore):
    async def _p(guild_id, modulo, bot=None):
        assert modulo == rs.MODULO_COLORI
        return valore

    monkeypatch.setattr(pagina_risposte, "guild_has_premium_access", _p)


async def test_salva_le_risposte_dalla_stessa_funzione_del_comando(con_canale, monkeypatch):
    _premium(monkeypatch, True)
    client = await _come(con_canale, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        dati = {"csrf": csrf, "effimere": "1", "cancella_secondi": "30", "canale_bot": "777", "comandi": "fun dado, Giochi",
                "colore_ok": "#C24A3A", "colore_err": ""}
        senza = await client.post(URL, data={k: v for k, v in dati.items() if k != "csrf"}, allow_redirects=False)
        assert senza.status in (400, 403)
        r = await client.post(URL, data=dati, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok")
        attuali = await rs.leggi_risposte(GUILD)
        assert (attuali.effimere, attuali.cancella_secondi, attuali.canale_bot) == (True, 30, 777)
        assert attuali.comandi_canale_bot == ("fun dado", "giochi") and attuali.colore_successo == 0xC24A3A and attuali.colore_errore is None
        pagina = await (await client.get(URL + "?e=ok")).text()
        assert "#c24a3a" in pagina and "fun dado, giochi" in pagina and "#bot" in pagina and "selected" in pagina
        r = await client.post(URL, data=dati, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=niente")  # niente di nuovo
        r = await client.post(URL, data={**dati, "effimere": "0", "cancella_secondi": "0", "canale_bot": "", "comandi": "", "colore_ok": ""}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok")
        assert (await rs.leggi_risposte(GUILD)).di_base
        assert await db.get_guild_setting(GUILD, rs.CHIAVE_COLORE_OK) is None  # la chiave si toglie, non resta «base»
    finally:
        await client.close()


async def test_valori_storti_non_scrivono_niente(con_canale, monkeypatch):
    _premium(monkeypatch, True)
    client = await _come(con_canale, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        buoni = {"csrf": csrf, "effimere": "1", "cancella_secondi": "10", "canale_bot": "", "comandi": "", "colore_ok": "", "colore_err": ""}
        storti = [
            ({"effimere": "forse"}, "risp_effimere_non_valido"), ({"cancella_secondi": "601"}, "risp_cancella_non_valido"),
            ({"cancella_secondi": "-1"}, "risp_cancella_non_valido"), ({"cancella_secondi": "x"}, "risp_cancella_non_valido"),
            ({"canale_bot": "888"}, "risp_canale_non_valido"), ({"canale_bot": "abc"}, "risp_canale_non_valido"),
            ({"comandi": "../etc/passwd"}, "risp_comando_non_valido"), ({"comandi": ",".join(f"c{i}" for i in range(26))}, "risp_troppi_comandi"),
            ({"colore_ok": "rosso"}, "risp_colore_non_valido"), ({"colore_err": "#12345"}, "risp_colore_non_valido"),
        ]
        for male, chiave in storti:
            r = await client.post(URL, data={**buoni, **male}, allow_redirects=False)
            assert r.headers["Location"].endswith(f"?e={chiave}"), male
            pagina = await (await client.get(r.headers["Location"])).text()
            assert "risp_" not in pagina  # il testo è tradotto, mai la chiave
        assert (await rs.leggi_risposte(GUILD)).di_base  # nemmeno la parte valida è stata scritta
        r = await client.get(URL + "?e=<script>")
        assert "<script>" not in await r.text()
    finally:
        await client.close()


async def test_i_colori_restano_premium_come_nel_comando(con_canale, monkeypatch):
    _premium(monkeypatch, False)
    client = await _come(con_canale, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        buoni = {"csrf": csrf, "effimere": "0", "cancella_secondi": "0", "canale_bot": "", "comandi": "", "colore_ok": "", "colore_err": ""}
        r = await client.post(URL, data={**buoni, "colore_ok": "#c24a3a"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=risp_colori_premium")
        assert (await rs.leggi_risposte(GUILD)).colore_successo is None
        # senza premium si può comunque cambiare il resto e togliere un colore già scelto
        await db.set_guild_setting(GUILD, rs.CHIAVE_COLORE_OK, 0xC24A3A)
        r = await client.post(URL, data={**buoni, "effimere": "1", "colore_ok": "#c24a3a"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok") and (await rs.leggi_risposte(GUILD)).effimere
        r = await client.post(URL, data={**buoni, "effimere": "1"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok") and (await rs.leggi_risposte(GUILD)).colore_successo is None
    finally:
        await client.close()


async def test_solo_gli_admin_e_il_permesso_si_ricontrolla(con_canale, monkeypatch):
    _premium(monkeypatch, True)
    client = await _come(con_canale, LETTORE)
    try:
        assert (await client.get(URL)).status == 403
        csrf = await _csrf(client, f"/server/{GUILD}")
        r = await client.post(URL, data={"csrf": csrf, "effimere": "1"}, allow_redirects=False)
        assert r.status == 403 and (await rs.leggi_risposte(GUILD)).di_base
    finally:
        await client.close()
