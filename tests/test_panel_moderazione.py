"""
tests/test_panel_moderazione.py
===============================
Pagina «Moderazione» del pannello (WP1, D16): DM per azione e aspetto dei casi dalle stesse funzioni dei comandi; solo admin; CSRF; colore
e icona sbagliati non scrivono niente.
"""

import pytest

from core import moderation_aspetto as aspetto
from core import moderation_opzioni as opzioni
from core.config_schema import ImpostazioneNonValida
from core.database import db
from tests.test_panel_accesso import ADMIN, GUILD, LETTORE, ambiente, _come  # noqa: F401
from tests.test_web_panel_server import _csrf

URL = f"/server/{GUILD}/moderazione"


def _form(csrf, **extra):
    dati = {"csrf": csrf, **{f"dm_{a}": "1" for a in opzioni.AZIONI_CON_DM}}
    dati.update(extra)
    return dati


async def test_salva_dm_e_aspetto_dalle_funzioni_dei_comandi(ambiente):  # noqa: F811
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        dati = _form(csrf, colore_ban="#C24A3A", icona_ban="🔨")
        del dati["dm_kick"]
        assert (await client.post(URL, data={**dati, "csrf": "no"}, allow_redirects=False)).status in (400, 403)
        r = await client.post(URL, data=dati, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok")
        assert "kick" in (await opzioni.leggi(GUILD)).dm_spenti
        assert aspetto.pulita(await db.get_guild_setting(GUILD, aspetto.SETTING_ASPETTO))["ban"] == {"colore": 0xC24A3A, "icona": "🔨"}
        assert "c24a3a" in await (await client.get(URL)).text()
        r = await client.post(URL, data=_form(csrf, colore_ban="", icona_ban="🔨"), allow_redirects=False)  # vuoto toglie il colore
        assert aspetto.pulita(await db.get_guild_setting(GUILD, aspetto.SETTING_ASPETTO))["ban"] == {"icona": "🔨"}
        assert "kick" not in (await opzioni.leggi(GUILD)).dm_spenti  # la casella era di nuovo spuntata
    finally:
        await client.close()


async def test_valori_storti_e_permessi(ambiente):  # noqa: F811
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        r = await client.post(URL, data=_form(csrf, colore_warn="rosso"), allow_redirects=False)
        assert r.headers["Location"].endswith("opzioni_aspetto_colore_no")
        r = await client.post(URL, data=_form(csrf, icona_warn="troppo lungo per una emoji"), allow_redirects=False)
        assert r.headers["Location"].endswith("opzioni_aspetto_icona_no")
        assert aspetto.pulita(await db.get_guild_setting(GUILD, aspetto.SETTING_ASPETTO)) == {}
    finally:
        await client.close()
    lettore = await _come(ambiente, LETTORE)
    try:
        assert (await lettore.get(URL)).status == 403
    finally:
        await lettore.close()


async def test_imposta_aspetto_rifiuta_tipo_sconosciuto(ambiente):  # noqa: F811
    with pytest.raises(ImpostazioneNonValida):
        await aspetto.imposta_aspetto(GUILD, "inventato", "#c24a3a", None, ADMIN)
