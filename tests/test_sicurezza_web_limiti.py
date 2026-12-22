"""
tests/test_sicurezza_web_limiti.py
==================================
W11: nell'API di Desktop e Android il limite viene prima di ogni query al database e di ogni chiamata a Discord.
Funzioni coperte: SPEC D.14
"""

from unittest.mock import AsyncMock

from core import desktop_api as api
from core import desktop_logic as dl
from tests.test_desktop_api import _auth, mondo  # noqa: F401
from tests.test_web_panel_server import URL, _client, ambiente  # noqa: F401


def _spia(monkeypatch, repo):
    spia = AsyncMock(side_effect=repo.token_valido)
    monkeypatch.setattr(repo, "token_valido", spia)
    return spia


async def test_token_a_raffica_non_arrivano_al_database(mondo, monkeypatch):  # noqa: F811
    spia = _spia(monkeypatch, mondo.repo)
    finto = dl.nuovo_token()
    stati = [(await mondo.client.get("/api/desktop/io", headers=_auth(mondo, finto))).status for _ in range(320)]
    assert spia.await_count <= api.LIMITE_PRIMA_PER_TOKEN and stati[-1] == 429


async def test_token_sempre_diversi_dallo_stesso_indirizzo(mondo, monkeypatch):  # noqa: F811
    spia = _spia(monkeypatch, mondo.repo)
    for _ in range(api.LIMITE_PRIMA_PER_INDIRIZZO + 20):
        await mondo.client.get("/api/desktop/io", headers=_auth(mondo, dl.nuovo_token()))
    assert spia.await_count <= api.LIMITE_PRIMA_PER_INDIRIZZO


async def test_oltre_il_limite_per_persona_niente_discord_ne_altre_query(mondo, monkeypatch):  # noqa: F811
    for _ in range(60):
        assert (await mondo.client.get("/api/desktop/io", headers=_auth(mondo))).status == 200
    presenza, blocco = AsyncMock(return_value=True), AsyncMock(return_value=None)
    monkeypatch.setattr(api, "_presenza", presenza)
    monkeypatch.setattr(mondo.repo, "motivo_di_blocco", blocco)
    assert (await mondo.client.get("/api/desktop/io", headers=_auth(mondo))).status == 429
    presenza.assert_not_awaited()
    blocco.assert_not_awaited()


# ------------------------------------------------------------------ W12: i contatori reggono a un riavvio
async def test_i_codici_nuovi_per_rete_restano_contati_dopo_un_riavvio(clean_db):
    from core.repositories.pannello_limiti_repo import LimitePersistente

    def nuovo():  # un processo nuovo: nessuna memoria, stesso database
        return LimitePersistente("prova_rete", 3, 600, "rete", pool_provider=lambda: clean_db)

    assert [await nuovo().consenti_ip("2001:db8::1") for _ in range(3)] == [True] * 3
    assert not await nuovo().consenti_ip("2001:db8::ffff")  # stessa /64, «riavviato»
    assert await nuovo().consenti_ip("2001:db8:0:1::1")


async def test_accessi_e_verifica_restano_contati_dopo_un_riavvio(ambiente):  # noqa: F811
    for percorso, quanti in (("/accedi", 10), ("/verifica/abc-123", 30)):
        client = await _client(ambiente.app)
        try:
            stati = [(await client.get(percorso, allow_redirects=False)).status for _ in range(quanti)]
            assert 429 not in stati, percorso
        finally:
            await client.close()
        client = await _client(_nuova_app(ambiente))  # il bot è ripartito
        try:
            assert (await client.get(percorso, allow_redirects=False)).status == 429, percorso
        finally:
            await client.close()


async def test_i_codici_del_comando_restano_contati_dopo_un_riavvio(mondo):  # noqa: F811
    from core.repositories.pannello_limiti_repo import limite_codici

    for _ in range(5):
        assert await limite_codici(mondo.repo, 42)
    assert not await limite_codici(mondo.repo, 42)
    assert await limite_codici(mondo.repo, 43)


def _nuova_app(ambiente):
    from core.repositories.web_panel_session_repo import WebPanelSessionRepository
    from core.web_panel_server import build_app

    return build_app(
        bot=ambiente.bot, sessioni=WebPanelSessionRepository(pool_provider=lambda: ambiente.pool), oauth=ambiente.oauth,
        client_id="1", client_secret="s" * 8, url_pubblico=URL, chiave=ambiente.chiave,
    )
