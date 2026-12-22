"""
tests/test_web_panel_verifica_eta.py
====================================
D204 (#94): le rotte della verifica dell'età con selfie sul pannello. Il bottone c'è solo con un fornitore attivo; l'avvio
vuole l'accesso e il CSRF e manda la persona al fornitore; il ritorno vale solo per chi ha aperto la sessione; il webhook
firmato non ha cookie né CSRF, rifiuta firme sbagliate e corpi grandi; la CSP lascia uscire il modulo verso il fornitore.
"""

import asyncio
import json
from types import SimpleNamespace

import pytest

from core import nsfw_eta as eta
from core import verifica_eta as ve
from core.repositories.nsfw_eta_repo import NsfwEtaRepository
from core.repositories.nsfw_eta_verifica_repo import NsfwEtaVerificaRepository
from core.verifica_eta import Esito, Risultato
from core.verifica_eta_finta import FornitoreFinto
from tests.test_web_panel_server import ADMIN, _client, _csrf, _entra, ambiente  # noqa: F401 - `ambiente` è una fixture

pytestmark = pytest.mark.asyncio


@pytest.fixture
def sito(ambiente, monkeypatch):
    ver = NsfwEtaVerificaRepository(pool_provider=lambda: ambiente.pool)
    cfg = SimpleNamespace(OWNER_ID=5, WEB_PANEL_PUBLIC_URL="https://p.test", NSFW_ETA_VERIFICA_RICHIESTA=False)
    monkeypatch.setattr(eta, "nsfw_eta_repo", NsfwEtaRepository(pool_provider=lambda: ambiente.pool))
    for modulo in (eta, ve):
        monkeypatch.setattr(modulo, "config", cfg)
    for modulo in (eta, ve):
        monkeypatch.setattr(modulo, "nsfw_eta_verifica_repo", ver)
    ambiente.ver = ver
    ambiente.finto = FornitoreFinto()
    monkeypatch.setattr(ve, "fornitore_attivo", lambda: ambiente.finto)
    return ambiente


async def test_bottone_solo_con_fornitore_attivo(sito, monkeypatch):
    client = await _client(sito.app)
    try:
        await _entra(client)
        assert 'action="/nsfw-eta/verifica"' in await (await client.get("/nsfw-eta")).text()
        monkeypatch.setattr(ve, "fornitore_attivo", lambda: None)
        assert 'action="/nsfw-eta/verifica"' not in await (await client.get("/nsfw-eta")).text()
    finally:
        await client.close()


async def test_avvio_vuole_accesso_e_csrf_e_manda_al_fornitore(sito):
    client = await _client(sito.app)
    try:
        r = await client.post("/nsfw-eta/verifica", data={}, allow_redirects=False)
        assert r.status in (302, 403) and not sito.finto.aperte
        await _entra(client)
        csrf = await _csrf(client, "/nsfw-eta")
        r = await client.post("/nsfw-eta/verifica", data={"csrf": "no"}, allow_redirects=False)
        assert r.status == 403 and not sito.finto.aperte
        r = await client.post("/nsfw-eta/verifica", data={"csrf": csrf}, allow_redirects=False)
        assert r.status == 302 and r.headers["Location"].startswith("https://finto.example/verifica/")
        assert len(sito.finto.aperte) == 1
        r = await client.post("/nsfw-eta/verifica", data={"csrf": csrf}, headers={"Origin": "https://evil.test"}, allow_redirects=False)
        assert r.status == 403
    finally:
        await client.close()


async def test_ritorno_chiude_la_verifica_e_mostra_l_esito(sito):
    client = await _client(sito.app)
    try:
        await _entra(client)
        csrf = await _csrf(client, "/nsfw-eta")
        await client.post("/nsfw-eta/verifica", data={"csrf": csrf}, allow_redirects=False)
        ritorno = sito.finto.aperte[0][1].replace("https://p.test", "")
        r = await client.get(ritorno, allow_redirects=False)
        assert r.headers["Location"] == "/nsfw-eta?esito=v_attesa"
        sito.finto.risultato = Risultato(Esito.MAGGIORENNE, 29)
        r = await client.get(ritorno, allow_redirects=False)
        assert r.headers["Location"] == "/nsfw-eta?esito=v_verificata"
        assert await eta.stato_di(ADMIN) == eta.OK
        pagina = await (await client.get("/nsfw-eta?esito=v_verificata")).text()
        assert 'action="/nsfw-eta/verifica"' not in pagina  # già verificato
        r = await client.get("/nsfw-eta/ritorno?s=" + "x" * 43, allow_redirects=False)
        assert r.headers["Location"] == "/nsfw-eta?esito=v_scaduta"
    finally:
        await client.close()


async def test_ritorno_senza_accesso_manda_all_accesso(sito):
    client = await _client(sito.app)
    try:
        r = await client.get("/nsfw-eta/ritorno?s=abc", allow_redirects=False)
        assert r.status == 302 and r.headers["Location"] == "/accedi"
    finally:
        await client.close()


async def test_webhook_firmato_senza_cookie_ne_csrf(sito):
    client = await _client(sito.app)
    try:
        await _entra(client)
        csrf = await _csrf(client, "/nsfw-eta")
        await client.post("/nsfw-eta/verifica", data={"csrf": csrf}, allow_redirects=False)
        sito.finto.risultato = Risultato(Esito.MAGGIORENNE, 41)
        corpo = json.dumps({"sessione": "00000000-0000-0000-0000-000000000001", "riferimento": sito.finto.aperte[0][0]}).encode()
        senza_cookie = await _client(sito.app)
        try:
            r = await senza_cookie.post("/api/nsfw-eta/webhook/finto", data=corpo, headers={"X-Signature": "00" * 32})
            assert r.status == 401 and await sito.ver.verifica_di(ADMIN) is None
            r = await senza_cookie.post("/api/nsfw-eta/webhook/finto", data=corpo, headers={"X-Signature": FornitoreFinto.firma(corpo)})
            assert r.status == 200 and (await sito.ver.verifica_di(ADMIN))["esito"] == "maggiorenne"
            r = await senza_cookie.post("/api/nsfw-eta/webhook/sconosciuto", data=corpo, headers={"X-Signature": FornitoreFinto.firma(corpo)})
            assert r.status == 404
            grande = b"x" * (ve.LUNGHEZZA_MASSIMA_CORPO + 10)
            r = await senza_cookie.post("/api/nsfw-eta/webhook/finto", data=grande)
            assert r.status == 413
            r = await senza_cookie.get("/api/nsfw-eta/webhook/finto")
            assert r.status in (404, 405)
        finally:
            await senza_cookie.close()
    finally:
        await client.close()


async def test_csp_lascia_uscire_il_modulo_verso_il_fornitore(sito):
    client = await _client(sito.app)
    try:
        await _entra(client)
        csp = (await client.get("/nsfw-eta")).headers["Content-Security-Policy"]
        assert "form-action 'self'" in csp and "https://verify.didit.me" in csp
    finally:
        await client.close()


async def test_richieste_insieme_non_superano_i_tentativi_al_giorno(sito):
    """W10: il posto si prenota prima di chiamare il fornitore, anche se le chiamate sono lente e partono insieme."""
    originale = sito.finto.avvia

    async def lenta(*a, **k):
        await asyncio.sleep(0.2)
        return await originale(*a, **k)

    sito.finto.avvia = lenta
    esiti = await asyncio.gather(*(ve.avvia(ADMIN, "it") for _ in range(10)))
    assert [e[0] for e in esiti].count(ve.ATTESA) == ve.TENTATIVI_AL_GIORNO == len(sito.finto.aperte)


async def test_un_fornitore_che_non_risponde_non_consuma_il_tentativo(sito):
    async def rotta(*a, **k):
        raise ve.ErroreVerificaEta("giù")

    originale, sito.finto.avvia = sito.finto.avvia, rotta
    for _ in range(5):
        assert (await ve.avvia(ADMIN, "it"))[0] == ve.ERRORE
    sito.finto.avvia = originale
    assert (await ve.avvia(ADMIN, "it"))[0] == ve.ATTESA
