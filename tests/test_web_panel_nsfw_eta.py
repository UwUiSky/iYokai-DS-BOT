"""
tests/test_web_panel_nsfw_eta.py
================================
Pagina /nsfw-eta (D195, #94): serve l'accesso con Discord e dopo l'accesso si torna alla pagina; la data si dichiara una volta
sola, con la conferma e il CSRF; un minorenne è bloccato e non rivede il modulo; data non plausibile rifiutata; limite di richieste.
"""

import pytest

from core import nsfw_eta as eta
from core.repositories.nsfw_eta_repo import NsfwEtaRepository
from core.repositories.nsfw_eta_verifica_repo import NsfwEtaVerificaRepository
from tests.test_web_panel_server import ADMIN, _client, _csrf, _entra, ambiente  # noqa: F401 - `ambiente` è una fixture

pytestmark = pytest.mark.asyncio


@pytest.fixture
def sito(ambiente, monkeypatch):
    repo = NsfwEtaRepository(pool_provider=lambda: ambiente.pool)
    monkeypatch.setattr(eta, "nsfw_eta_repo", repo)
    monkeypatch.setattr(eta, "nsfw_eta_verifica_repo", NsfwEtaVerificaRepository(pool_provider=lambda: ambiente.pool))
    ambiente.repo = repo
    return ambiente


def _modulo(csrf, nascita="1990-05-01", conferma=True):
    dati = {"csrf": csrf, "nascita": nascita}
    if conferma:
        dati["conferma_vera"] = "1"
    return dati


async def test_senza_accesso_manda_all_accesso_e_poi_torna_qui(sito):
    client = await _client(sito.app)
    try:
        r = await client.get("/nsfw-eta", allow_redirects=False)
        assert r.status == 302 and r.headers["Location"] == "/accedi"
        assert "iyokai_ritorno" in r.headers.get("Set-Cookie", "") or "iyokai_ritorno" in {c.key for c in client.session.cookie_jar}
        r = await _entra(client)
        assert r.headers["Location"] == "/nsfw-eta"
        r = await client.post("/nsfw-eta", data={"nascita": "1990-05-01"}, allow_redirects=False)
        assert r.status == 403  # senza CSRF
    finally:
        await client.close()


async def test_dichiarazione_maggiorenne_una_volta_sola(sito):
    client = await _client(sito.app)
    try:
        await _entra(client)
        html = await (await client.get("/nsfw-eta")).text()
        assert 'type="date"' in html and 'name="conferma_vera"' in html and 'href="/termini"' in html
        csrf = await _csrf(client, "/nsfw-eta")
        r = await client.post("/nsfw-eta", data=_modulo("sbagliato"), allow_redirects=False)
        assert r.status == 403 and await sito.repo.per_utente(ADMIN) is None
        r = await client.post("/nsfw-eta", data=_modulo(csrf), allow_redirects=False)
        assert r.status == 302 and r.headers["Location"] == "/nsfw-eta?esito=ok"
        assert await eta.stato_di(ADMIN) == eta.OK
        pagina = await (await client.get("/nsfw-eta?esito=ok")).text()
        assert 'type="date"' not in pagina  # il modulo non c'è più
        r = await client.post("/nsfw-eta", data=_modulo(csrf, "1980-01-01"), allow_redirects=False)
        assert r.headers["Location"] == "/nsfw-eta?esito=gia"
        assert str((await sito.repo.per_utente(ADMIN))["data_nascita"]) == "1990-05-01"
    finally:
        await client.close()


async def test_minorenne_bloccato_senza_modulo_e_senza_nuovi_tentativi(sito):
    client = await _client(sito.app)
    try:
        await _entra(client)
        csrf = await _csrf(client, "/nsfw-eta")
        r = await client.post("/nsfw-eta", data=_modulo(csrf, "2018-01-01"), allow_redirects=False)
        assert r.headers["Location"] == "/nsfw-eta?esito=minorenne"
        assert await eta.stato_di(ADMIN) == eta.BLOCCATO
        pagina = await (await client.get("/nsfw-eta?esito=minorenne")).text()
        assert 'type="date"' not in pagina
        r = await client.post("/nsfw-eta", data=_modulo(csrf, "1980-01-01"), allow_redirects=False)
        assert r.headers["Location"] == "/nsfw-eta?esito=gia" and await eta.stato_di(ADMIN) == eta.BLOCCATO
    finally:
        await client.close()


async def test_data_storta_o_senza_conferma_non_scrive(sito):
    client = await _client(sito.app)
    try:
        await _entra(client)
        csrf = await _csrf(client, "/nsfw-eta")
        for dati, esito in (
            (_modulo(csrf, "2999-01-01"), "data"), (_modulo(csrf, "1800-01-01"), "data"), (_modulo(csrf, "ciao"), "data"),
            (_modulo(csrf, "x" * 500), "data"), (_modulo(csrf, conferma=False), "conferma"),
        ):
            r = await client.post("/nsfw-eta", data=dati, allow_redirects=False)
            assert r.headers["Location"] == f"/nsfw-eta?esito={esito}"
        assert await sito.repo.per_utente(ADMIN) is None
        assert "esito=<" not in (await (await client.get("/nsfw-eta?esito=<b>")).text())  # un codice sconosciuto non si mostra
    finally:
        await client.close()


async def test_limite_di_richieste(sito):
    client = await _client(sito.app)
    try:
        await _entra(client)
        csrf = await _csrf(client, "/nsfw-eta")
        stati = [(await client.post("/nsfw-eta", data=_modulo(csrf, "ciao"), allow_redirects=False)).status for _ in range(12)]
        assert stati[:10] == [302] * 10 and 429 in stati[10:]
    finally:
        await client.close()


async def test_l_invito_del_bot_nsfw_solo_dopo_la_verifica(sito, monkeypatch):
    from types import SimpleNamespace

    from core import nsfw_bot

    client = await _client(sito.app)
    monkeypatch.setattr(nsfw_bot, "_client", SimpleNamespace(application_id=4242, guilds=[]))
    try:
        await _entra(client)
        assert "client_id=4242" not in await (await client.get("/nsfw-eta")).text()  # età non ancora dichiarata
        await client.post("/nsfw-eta", data=_modulo(await _csrf(client, "/nsfw-eta")), allow_redirects=False)
        html = await (await client.get("/nsfw-eta")).text()
        assert "client_id=4242" in html and f"guild_id={sito.bot.guilds[0].id}" in html
        assert "<b>di</b>" not in html  # il nome del server è testo, mai HTML
        monkeypatch.setattr(nsfw_bot, "_client", SimpleNamespace(application_id=4242, guilds=sito.bot.guilds))
        assert "client_id=4242" not in await (await client.get("/nsfw-eta")).text()  # il bot c'è già
    finally:
        await client.close()
