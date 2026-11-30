"""
tests/test_panel_lingue.py
==========================
Il pannello web nella lingua scelta per il sito (SPEC §24.1, #122): ordine cookie -> lingua personale ->
Accept-Language -> italiano, selettore su ogni pagina, `<html lang>`, nessun reindirizzamento fuori dal sito.
Funzioni coperte: SPEC §24.1
"""

import pytest

from core import web_panel_lingua as lingua
from core.i18n import LINGUE
from tests.test_web_panel_server import ADMIN, GUILD, _client, _csrf, _entra, ambiente  # noqa: F401


def test_accept_language_sceglie_la_lingua_con_il_peso_piu_alto():
    assert lingua.lingua_da_intestazione("de-AT,de;q=0.9,en;q=0.5") == "de"
    assert lingua.lingua_da_intestazione("fr;q=0.4, ja;q=0.8") == "ja"
    assert lingua.lingua_da_intestazione("en-GB") == "en-US"
    assert lingua.lingua_da_intestazione("zh-TW,zh;q=0.9") == "zh-CN"
    assert lingua.lingua_da_intestazione("pt-BR,pt;q=0.9") is None
    assert lingua.lingua_da_intestazione("*") is None
    assert lingua.lingua_da_intestazione("it;q=0, en;q=0.1") == "en-US"
    assert lingua.lingua_da_intestazione("it;q=abc") is None
    assert lingua.lingua_da_intestazione("x" * 5000) is None
    assert lingua.lingua_da_intestazione(None) is None


def test_ogni_lingua_del_bot_ha_il_suo_nome_nel_selettore():
    assert [codice for codice, _ in lingua.NOMI_LINGUE] == list(LINGUE)


def test_il_ritorno_dal_referer_vale_solo_per_questo_sito_e_toglie_l_esito():
    sito = "http://pannello.test"
    assert lingua.ritorno_da_referer(sito + "/wiki?q=ban&esito=salvato", sito) == "/wiki?q=ban"
    assert lingua.ritorno_da_referer(sito + "/server/5?esito=salvato", sito) == "/server/5"
    for cattivo in (None, "", "http://evil.test/wiki", "https://pannello.test/wiki", "http://pannello.test.evil.test/x", "x" * 500):
        assert lingua.ritorno_da_referer(cattivo, sito) == "/"


def test_il_ritorno_e_sempre_un_percorso_di_questo_sito():
    assert lingua.percorso_di_ritorno("/server/5?esito=salvato") == "/server/5?esito=salvato"
    for cattivo in ("//evil.test", "https://evil.test/", "/\\evil", "evil", "", None, "/a\r\nSet-Cookie: x=1", "/" + "a" * 400):
        assert lingua.percorso_di_ritorno(cattivo) == "/"


@pytest.mark.asyncio
async def test_pagina_pubblica_senza_scelta_e_in_italiano(ambiente):  # noqa: F811
    client = await _client(ambiente.app)
    try:
        testo = await (await client.get("/")).text()
        assert '<html lang="it">' in testo and "Accedi con Discord" in testo
    finally:
        await client.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("codice,atteso", [("it", "Accedi con Discord"), ("en-US", "Sign in with Discord"), ("ja", "Discordでログイン")])
async def test_il_cookie_sceglie_la_lingua_della_pagina(ambiente, codice, atteso):  # noqa: F811
    client = await _client(ambiente.app)
    try:
        testo = await (await client.get("/", headers={"Cookie": f"iyokai_lingua={codice}"})).text()
        assert f'<html lang="{codice}">' in testo and atteso in testo
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_senza_cookie_vale_accept_language_e_il_cookie_vince(ambiente):  # noqa: F811
    client = await _client(ambiente.app)
    try:
        testo = await (await client.get("/", headers={"Accept-Language": "ja,en;q=0.5"})).text()
        assert '<html lang="ja">' in testo and "Discordでログイン" in testo
        testo = await (await client.get("/", headers={"Accept-Language": "ja", "Cookie": "iyokai_lingua=en-US"})).text()
        assert '<html lang="en-US">' in testo
        testo = await (await client.get("/", headers={"Accept-Language": "ja", "Cookie": "iyokai_lingua=klingon"})).text()
        assert '<html lang="ja">' in testo  # cookie non valido: si ignora
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_il_selettore_c_e_su_ogni_pagina_e_ha_le_dieci_lingue(ambiente):  # noqa: F811
    client = await _client(ambiente.app)
    try:
        for percorso in ("/", "/privacy", "/termini", "/wiki", "/non-esiste-ma-risponde-404"):
            testo = await (await client.get(percorso)).text()
            if percorso.startswith("/non"):
                continue  # la 404 di aiohttp e' senza pagina
            assert 'action="/lingua"' in testo, percorso
            for codice in LINGUE:
                assert f'value="{codice}"' in testo, (percorso, codice)
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_cambiare_lingua_salva_il_cookie_senza_accesso(ambiente):  # noqa: F811
    client = await _client(ambiente.app)
    try:
        risposta = await client.post(
            "/lingua", data={"lingua": "de"}, headers={"Referer": "http://pannello.test/wiki"}, allow_redirects=False
        )
        assert risposta.status == 302 and risposta.headers["Location"] == "/wiki"
        assert risposta.cookies["iyokai_lingua"].value == "de"
        assert "SameSite=Lax" in risposta.headers["Set-Cookie"]
        testo = await (await client.get("/")).text()
        assert '<html lang="de">' in testo
        # lingua inventata: niente cookie nuovo, si torna dove si era
        rifiutata = await client.post(
            "/lingua", data={"lingua": "xx"}, headers={"Referer": "http://evil.test/wiki"}, allow_redirects=False
        )
        assert rifiutata.headers["Location"] == "/" and "iyokai_lingua" not in rifiutata.cookies
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_con_l_accesso_la_scelta_diventa_la_lingua_personale_del_bot(ambiente):  # noqa: F811
    from core.i18n import imposta_lingua_utente, lingua_utente

    client = await _client(ambiente.app)
    try:
        await _entra(client)
        await client.post("/lingua", data={"lingua": "ko"}, allow_redirects=False)
        assert await lingua_utente(ADMIN) == "ko"
    finally:
        await client.close()
    # un altro browser dello stesso utente, senza cookie di lingua: vale la lingua personale, ma il cookie vince
    altro = await _client(ambiente.app)
    try:
        await _entra(altro)
        await imposta_lingua_utente(ADMIN, "fr")
        assert '<html lang="fr">' in await (await altro.get("/", headers={"Accept-Language": "ja"})).text()
        assert '<html lang="ru">' in await (await altro.get("/", headers={"Cookie": "iyokai_lingua=ru"})).text()
    finally:
        await altro.close()


@pytest.mark.asyncio
async def test_gli_errori_e_gli_esiti_seguono_la_lingua(ambiente):  # noqa: F811
    client = await _client(ambiente.app)
    try:
        await _entra(client)
        en = {"Cookie": "iyokai_lingua=en-US"}
        pagina = await (await client.get("/server/123", headers=en)).text()
        assert "Access denied" in pagina and "Accesso negato" not in pagina
        pagina = await (await client.get(f"/server/{GUILD}?esito=salvato", headers=en)).text()
        assert "Saved." in pagina and "Salvato" not in pagina
    finally:
        await client.close()
