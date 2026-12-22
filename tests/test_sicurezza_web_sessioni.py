"""
tests/test_sicurezza_web_sessioni.py
====================================
W9: «esci da tutti i dispositivi» chiude tutte le sessioni web; un accesso da una rete mai vista avvisa in privato,
al massimo una volta ogni 12 ore e solo se la persona non ha spento l'avviso.
Funzioni coperte: SPEC §24.1
"""

import asyncio
from unittest.mock import AsyncMock, MagicMock

from core import web_panel_accessi as accessi
from core.repositories.web_panel_accessi_repo import web_panel_accessi_repo
from tests.test_web_panel_server import ADMIN, _client, _csrf, _entra, ambiente  # noqa: F401


def _bot():
    utente = MagicMock()
    utente.send = AsyncMock()
    bot = MagicMock()
    bot.get_user = MagicMock(return_value=utente)
    return bot, utente


async def _finiti():
    await asyncio.gather(*list(accessi._in_volo))


async def test_dm_solo_per_una_rete_nuova_una_volta_ogni_12_ore(ambiente):  # noqa: F811
    bot, utente = _bot()
    for ip in ("203.0.113.5", "203.0.113.5", "198.51.100.7"):
        await accessi.dopo_accesso(bot, ADMIN, ip, "k" * 48, "https://p.test")
    await _finiti()
    assert utente.send.await_count == 1
    testo = utente.send.await_args.args[0]
    assert "https://p.test/miei-dati" in testo and "203.0.113" not in testo
    assert not await ambiente.pool.fetchval("SELECT count(*) FROM web_panel_reti WHERE rete_hash LIKE '%203.0.113%'")
    await ambiente.pool.execute("UPDATE web_panel_avviso_accesso SET ultimo_il = now() - interval '13 hours'")
    await accessi.dopo_accesso(bot, ADMIN, "198.51.100.7", "k" * 48, "https://p.test")  # rete già vista
    await accessi.dopo_accesso(bot, ADMIN, "192.0.2.9", "k" * 48, "https://p.test")
    await _finiti()
    assert utente.send.await_count == 2
    await web_panel_accessi_repo.imposta_avviso(ADMIN, False)
    await ambiente.pool.execute("UPDATE web_panel_avviso_accesso SET ultimo_il = NULL")
    await accessi.dopo_accesso(bot, ADMIN, "192.0.2.200", "k" * 48, "https://p.test")
    await _finiti()
    assert utente.send.await_count == 2


async def test_l_accesso_dal_sito_avvisa(ambiente):  # noqa: F811
    utente = MagicMock()
    utente.send = AsyncMock()
    ambiente.bot.get_user = MagicMock(return_value=utente)
    client = await _client(ambiente.app)
    try:
        await _entra(client)
        await _finiti()
        utente.send.assert_awaited_once()
    finally:
        await client.close()


async def test_esci_da_tutti_i_dispositivi_e_interruttore(ambiente):  # noqa: F811
    primo, secondo = await _client(ambiente.app), await _client(ambiente.app)
    try:
        await _entra(primo)
        await _entra(secondo)
        pagina = await (await primo.get("/miei-dati")).text()
        assert 'value="esci_ovunque"' in pagina and "/desktop dispositivi" in pagina
        csrf = await _csrf(primo, "/miei-dati")
        await primo.post("/miei-dati", data={"csrf": csrf, "azione": "avviso_accesso", "attivo": "0"}, allow_redirects=False)
        assert not await web_panel_accessi_repo.avviso_attivo(ADMIN)
        r = await primo.post("/miei-dati", data={"csrf": csrf, "azione": "esci_ovunque"}, allow_redirects=False)
        assert r.status == 302
        assert await ambiente.pool.fetchval("SELECT count(*) FROM web_panel_sessions WHERE user_id = $1", ADMIN) == 0
        for client in (primo, secondo):
            assert (await client.get("/miei-dati", allow_redirects=False)).headers["Location"] == "/accedi"
    finally:
        await primo.close()
        await secondo.close()
