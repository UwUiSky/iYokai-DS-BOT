"""
tests/test_hub_streamer_repo.py
===============================
Hub degli streamer (D158): canale collegato, consenso, preferiti con tetto, su PostgreSQL vero.
"""

import pytest

from core.repositories.hub_streamer_repo import GIA, OK, PIENO, HubStreamerRepository


@pytest.fixture
def repo(clean_db):
    return HubStreamerRepository(pool_provider=lambda: clean_db)


async def test_preferiti_tetto_doppioni_e_toglie(repo, monkeypatch):
    monkeypatch.setattr("core.repositories.hub_streamer_repo.MAX_PREFERITI", 2)
    assert await repo.aggiungi_preferito(1, "twitch", "a") == OK
    assert await repo.aggiungi_preferito(1, "twitch", "a") == GIA
    assert await repo.aggiungi_preferito(1, "kick", "a") == OK
    assert await repo.aggiungi_preferito(1, "kick", "b") == PIENO
    assert await repo.aggiungi_preferito(2, "kick", "b") == OK  # il tetto è per persona
    assert await repo.preferiti(1) == [("twitch", "a"), ("kick", "a")]
    assert await repo.chi_ha_come_preferito("kick", "b") == [2]
    assert await repo.togli_preferito(1, "kick", "a") and not await repo.togli_preferito(1, "kick", "a")


async def test_kick_dichiarato_e_consenso(repo, clean_db):
    await repo.collega_kick(5, "xx")
    assert await repo.collegati() == [("kick", "xx", True)]
    await repo.imposta_mostra(5, "kick", False)
    assert await repo.collegati() == [("kick", "xx", False)]
    assert await repo.canali_della_persona(5) == {"kick": ("xx", False)}
    assert await repo.scollega_kick(5) and await repo.collegati() == []


async def test_twitch_dai_ruoli_collegati_con_scelta_di_non_comparire(repo, clean_db):
    await clean_db.execute(
        "INSERT INTO ruoli_collegati_twitch (user_id, twitch_id, twitch_login, tipo, twitch_token) VALUES (9, '1', 'Zeta', '', 'x')"
    )
    assert await repo.collegati() == [("twitch", "zeta", True)]
    await repo.imposta_mostra(9, "twitch", False)
    assert await repo.collegati() == [("twitch", "zeta", False)]
    assert await repo.canali_della_persona(9) == {"twitch": ("Zeta", False)}
