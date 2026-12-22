"""
tests/test_backup_cestino.py
============================
B9: le copie di backup le cancella solo il proprietario o un extra owner, restano 7 giorni nel cestino, e la
procedura privacy/pulizia del server le toglie subito. Stessa regola nel comando e nel pannello.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

import core.database as database_module
from cogs.utility.backup import BackupCog, ConfermaEliminaView
from core import retention_worker, web_panel_backup
from core.repositories.backup_struttura_repo import backup_struttura_repo as repo
from tests.support.discord_fakes import fake_guild, fake_interaction, fake_member

SERVER, PROPRIETARIO, ADMIN = 7720001, 1, 42


@pytest.fixture(autouse=True)
def _pool(monkeypatch, clean_db):
    monkeypatch.setattr(database_module.db, "_pool", clean_db)
    database_module.db._modules_cache.clear()
    return clean_db


async def _due_copie():
    return [await repo.salva_struttura(SERVER, f"c{i}", PROPRIETARIO, {"x": i}) for i in range(2)]


def _ix(user_id):
    guild = fake_guild(guild_id=SERVER, owner_id=PROPRIETARIO)
    guild.owner = fake_member(user_id=PROPRIETARIO)
    return fake_interaction(guild=guild, user=fake_member(user_id=user_id, guild_permissions=__import__("discord").Permissions(administrator=True)))


async def test_un_admin_non_elimina_le_copie():
    await _due_copie()
    cog = BackupCog.__new__(BackupCog)
    ix = _ix(ADMIN)
    await BackupCog.elimina.callback(cog, ix, None, True)
    assert "view" not in ix.response.send_message.call_args.kwargs
    ix = _ix(ADMIN)  # anche un bottone rimasto da prima (permesso tolto nel frattempo)
    await ConfermaEliminaView(ADMIN, SERVER, None).conferma.callback(ix)
    assert len(await repo.lista_strutture(SERVER)) == 2


async def test_il_proprietario_elimina_e_recupera():
    ids = await _due_copie()
    codice = await repo.pubblica_modello(SERVER, ids[0])
    ix = _ix(PROPRIETARIO)
    await ConfermaEliminaView(PROPRIETARIO, SERVER, None).conferma.callback(ix)
    assert await repo.lista_strutture(SERVER) == []
    assert await repo.leggi_struttura(SERVER, ids[0]) is None and await repo.leggi_modello(codice) is None
    cog = BackupCog.__new__(BackupCog)
    await BackupCog.elimina.callback(cog, _ix(PROPRIETARIO), None, False, True)
    assert len(await repo.lista_strutture(SERVER)) == 2 and await repo.leggi_modello(codice) is not None


async def test_dopo_sette_giorni_il_giro_le_toglie_davvero(_pool):
    await _due_copie()
    await repo.elimina_tutte(SERVER)
    await retention_worker.giro(_pool)
    assert await _pool.fetchval("SELECT count(*) FROM backup_strutture") == 2
    await _pool.execute("UPDATE backup_strutture SET eliminata_il = now() - interval '8 days'")
    assert await repo.recupera(SERVER) == 0
    await retention_worker.giro(_pool)
    assert await _pool.fetchval("SELECT count(*) FROM backup_strutture") == 0


async def test_la_pulizia_del_server_toglie_subito_anche_il_cestino(_pool):
    await _due_copie()
    await repo.elimina_tutte(SERVER)
    from core.data_registry import REGISTRO

    tabella = next(t for t in REGISTRO if t.nome == "backup_strutture")
    assert tabella.server == "cancella" and tabella.colonna_server == "guild_id"


@pytest.mark.parametrize("utente,ammesso", [(PROPRIETARIO, True), (ADMIN, False)])
async def test_pannello_stessa_regola(monkeypatch, utente, ammesso):
    ids = await _due_copie()

    async def si(*_):
        return True

    monkeypatch.setattr(web_panel_backup, "puo_gestire_backup", si)
    rotte = {}
    app = SimpleNamespace(router=SimpleNamespace(
        add_get=lambda *a: None, add_post=lambda percorso, funzione: rotte.setdefault("elimina", funzione)))
    guild = _ix(utente).guild

    async def server(request, solo_admin=True):
        return guild, None

    async def scrittura(request):
        return {}, None

    web_panel_backup.registra_rotte(
        app, bot=None, pagina=None, errore=lambda r, codice, *a: codice, server=server, scrittura=scrittura, chiave_utente="u")

    class _Richiesta(dict):
        match_info = {"copia": str(ids[0])}

    risposta = await rotte["elimina"](_Richiesta(u=utente))
    assert (len(await repo.lista_strutture(SERVER)) == 1) is ammesso
    assert ammesso or risposta == 403


async def test_il_cestino_ha_un_tetto(monkeypatch):
    """Creare e cancellare a ripetizione non riempie il database: restano le ultime cancellate."""
    monkeypatch.setattr("core.repositories.backup_struttura_repo.MASSIMO_CESTINO", 3)
    for i in range(5):
        await repo.elimina_struttura(SERVER, await repo.salva_struttura(SERVER, f"c{i}", PROPRIETARIO, {"x": i}))
    assert await repo.recupera(SERVER) == 3
    assert {c.nome for c in await repo.lista_strutture(SERVER)} == {"c2", "c3", "c4"}
    await repo.elimina_tutte(SERVER)
    assert await repo.recupera(SERVER) == 3
