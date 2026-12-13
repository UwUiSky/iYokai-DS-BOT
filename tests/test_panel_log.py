"""
tests/test_panel_log.py
=======================
Pagina «Log personalizzati» del pannello (WP1, D16): le stesse funzioni di `/admin-log rotta|formato|vista-forum`; solo admin; CSRF; canale
che il bot non può usare o evento sconosciuto rifiutati.
"""

import pytest

from core import log_personalizza_servizio as servizio
from core.i18n import ErroreTesto
from core.repositories.log_personalizza_repo import log_personalizza_repo
from core.database import db
from core.channel_router import SETTING_LOG_CHANNEL
from tests.support.discord_fakes import fake_text_channel
from tests.test_panel_accesso import ADMIN, GUILD, LETTORE, ambiente, _come  # noqa: F401
from tests.test_web_panel_server import _csrf

URL = f"/server/{GUILD}/log-personalizzati"


@pytest.fixture
def con_canale(ambiente, monkeypatch):  # noqa: F811
    canale = fake_text_channel(901, "log-ban")
    canale.position = 0
    canale.guild = ambiente.guild
    ambiente.guild.text_channels = [canale]
    ambiente.guild.get_channel = lambda cid: canale if cid == 901 else None
    monkeypatch.setattr(servizio.router, "canale_nascosto", lambda c: False)
    monkeypatch.setattr(log_personalizza_repo, "_pool_provider", lambda: ambiente.pool, raising=False)
    return ambiente


async def test_rotta_e_formato_dal_pannello(con_canale):
    log_personalizza_repo._cache.clear() if hasattr(log_personalizza_repo._cache, "clear") else None
    await db.set_guild_setting(GUILD, SETTING_LOG_CHANNEL, 901)
    client = await _come(con_canale, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        dati = {"csrf": csrf, "canale_ban": "901", "testo_ban": "{utente} bannato", "data_ban": "R"}
        assert (await client.post(URL, data={**dati, "csrf": "no"}, allow_redirects=False)).status in (400, 403)
        r = await client.post(URL, data=dati, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok"), r.headers["Location"]
        pers = await log_personalizza_repo.carica(GUILD)
        assert pers.rotte["ban"] == 901 and pers.formati["ban"] == ("{utente} bannato", "R")
        r = await client.post(URL, data=dati, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=niente")
        r = await client.post(URL, data={"csrf": csrf, "canale_ban": "", "testo_ban": ""}, allow_redirects=False)
        pers = await log_personalizza_repo.carica(GUILD)
        assert "ban" not in pers.rotte and "ban" not in pers.formati
        r = await client.post(URL, data={"csrf": csrf, "canale_ban": "555"}, allow_redirects=False)
        assert r.headers["Location"].endswith("non_valido")
        assert (await client.get(URL)).status == 200
    finally:
        await client.close()


async def test_punti_unici_rifiutano_evento_sconosciuto(con_canale):
    with pytest.raises(ErroreTesto):
        await servizio.imposta_rotta(con_canale.guild, "inventato", None)
    with pytest.raises(ErroreTesto):
        await servizio.imposta_formato(GUILD, "ban", "x", "zzz")


async def test_solo_admin(ambiente):  # noqa: F811
    client = await _come(ambiente, LETTORE)
    try:
        assert (await client.get(URL)).status == 403
    finally:
        await client.close()
