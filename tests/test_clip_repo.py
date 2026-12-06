"""
tests/test_clip_repo.py
=======================
Clip (CL2, D159): archivio di ID, condivisioni, segnalazioni una per persona, token cifrati, limiti delle 24 ore.
"""

import pytest

from core.repositories.clip_repo import ClipRepository


@pytest.fixture
def repo(clean_db):
    return ClipRepository(pool_provider=lambda: clean_db)


async def _clip(repo, codice="aaaaaaaaaa", user=1):
    return await repo.crea(codice=codice, user_id=user, titolo="T", gioco="G", durata_s=30, dimensione=10, tipo="mp4",
                           channel_id=5, message_id=6, attachment_id=7, filename="clip-x.mp4")


async def test_crea_leggi_elimina(repo):
    riga = await _clip(repo)
    assert (await repo.per_codice("aaaaaaaaaa"))["id"] == riga["id"] and (await repo.per_id(riga["id"]))["titolo"] == "T"
    await repo.aggiungi_condivisione(riga["id"], 9, 8, 77)
    assert [r["message_id"] for r in await repo.condivisioni(riga["id"])] == [77]
    await repo.elimina(riga["id"])
    assert await repo.per_codice("aaaaaaaaaa") is None and await repo.condivisioni(riga["id"]) == []


async def test_il_codice_e_unico(repo):
    await _clip(repo)
    with pytest.raises(Exception):
        await _clip(repo, user=2)


async def test_segnalazione_una_per_persona(repo):
    riga = await _clip(repo)
    assert await repo.segnala_qualita(riga["id"], 1) == (True, 1)
    assert await repo.segnala_qualita(riga["id"], 1) == (False, 1)
    assert await repo.segnala_qualita(riga["id"], 2) == (True, 2)
    assert (await repo.elenco_utente(1))[0]["segnalazioni"] == 2


async def test_conteggi(repo):
    await _clip(repo, "aaaaaaaaaa", 1)
    await _clip(repo, "bbbbbbbbbb", 1)
    await _clip(repo, "cccccccccc", 2)
    assert await repo.conta_utente(1) == 2
    assert await repo.conta_ultime_24_ore(1) == 2 and await repo.conta_ultime_24_ore() == 3


async def test_connettori_un_token_per_piattaforma(repo):
    await repo.salva_connettore(1, "youtube", "v2.x.y")
    await repo.salva_connettore(1, "youtube", "v2.x.z")
    assert await repo.token_connettore(1, "youtube") == "v2.x.z" and await repo.piattaforme_collegate(1) == ["youtube"]
    assert await repo.scollega_connettore(1, "youtube") and not await repo.scollega_connettore(1, "youtube")
