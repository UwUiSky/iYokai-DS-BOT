"""
tests/test_backup_mirror_cancella.py
====================================
Il mirror porta nel backup anche cancellazioni e modifiche del server principale (#175 voce 12, GDPR).
"""

import discord
import pytest

from core.backup_mirror_dispatch import BackupMirrorDispatcher
from core.repositories.backup_mirror_messaggi_repo import BackupMirrorMessaggiRepository
from tests.test_backup_mirror_dispatch import _FakeMessage, _FakeMirrorRepo

URL = "https://discord.com/api/webhooks/1/abc"


class _Copie:
    def __init__(self):
        self.dati: dict[int, int] = {}

    async def salva(self, fonte, messaggio_id, canale_id, guild_id, copia_id):
        self.dati[messaggio_id] = copia_id

    async def copie(self, fonte, ids):
        return {i: self.dati[i] for i in ids if i in self.dati}

    async def togli(self, fonte, ids):
        for i in ids:
            self.dati.pop(i, None)


class _Dispatcher(BackupMirrorDispatcher):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.eventi: list[tuple] = []

    async def _send(self, webhook_url, message):
        self.eventi.append(("invia", message.id))
        return message.id + 5000

    def _get_session(self):
        return None

    async def _togli_copie(self, webhook_url, ids):
        self.eventi.append(("togli", sorted((await self._copie_repo.copie(self._fonte, ids)).values())))
        await self._copie_repo.togli(self._fonte, ids)

    async def _modifica_copia(self, webhook_url, messaggio_id, contenuto):
        copia = (await self._copie_repo.copie(self._fonte, [messaggio_id])).get(messaggio_id)
        self.eventi.append(("modifica", copia, contenuto))


def _msg(canale, mid):
    m = _FakeMessage(channel_id=canale)
    m.id = mid
    return m


@pytest.mark.asyncio
async def test_cancellazione_nel_principale_cancella_la_copia():
    copie = _Copie()
    d = _Dispatcher(mirror_repo=_FakeMirrorRepo({10: URL}), copie_repo=copie)
    await d.handle_message(_msg(10, 1))
    await d.svuota()
    assert await d.handle_delete(10, [1]) is True
    await d.svuota()
    assert d.eventi == [("invia", 1), ("togli", [5001])]
    assert copie.dati == {}


@pytest.mark.asyncio
async def test_modifica_nel_principale_modifica_la_copia_in_ordine():
    d = _Dispatcher(mirror_repo=_FakeMirrorRepo({10: URL}), copie_repo=_Copie())
    await d.handle_message(_msg(10, 2))
    await d.handle_edit(10, 2, "nuovo testo")  # prima ancora che la copia sia partita
    await d.svuota()
    assert d.eventi == [("invia", 2), ("modifica", 5002, "nuovo testo")]


@pytest.mark.asyncio
async def test_canale_non_mappato_non_accoda_nulla():
    d = _Dispatcher(mirror_repo=_FakeMirrorRepo({}), copie_repo=_Copie())
    assert await d.handle_delete(99, [1]) is False
    assert await d.handle_edit(99, 1, "x") is False


@pytest.mark.asyncio
async def test_repo_vero_salva_legge_e_toglie(clean_db):
    repo = BackupMirrorMessaggiRepository(pool_provider=lambda: clean_db)
    await repo.salva("mirror", 1, 10, 100, 5001)
    await repo.salva("sincronia", 1, 10, 100, 7001)
    assert await repo.copie("mirror", [1, 2]) == {1: 5001}
    await repo.togli("mirror", [1])
    assert await repo.copie("mirror", [1]) == {}
    assert await repo.copie("sincronia", [1]) == {1: 7001}


class _Webhook:
    def __init__(self):
        self.chiamate = []

    async def delete_message(self, i):
        self.chiamate.append(("del", i))

    async def edit_message(self, i, **kw):
        self.chiamate.append(("edit", i, kw["content"], kw["allowed_mentions"]))


@pytest.mark.asyncio
async def test_invio_vero_usa_il_webhook_e_senza_menzioni(monkeypatch):
    copie = _Copie()
    copie.dati = {3: 5003}
    d = BackupMirrorDispatcher(mirror_repo=_FakeMirrorRepo({10: URL}), copie_repo=copie)
    wh = _Webhook()
    monkeypatch.setattr(discord.Webhook, "from_url", staticmethod(lambda url, session=None: wh))
    monkeypatch.setattr(d, "_get_session", lambda: None)
    await d.handle_edit(10, 3, "@everyone ciao")
    await d.handle_delete(10, [3])
    await d.svuota()
    assert wh.chiamate[0][:3] == ("edit", 5003, "@everyone ciao")
    assert wh.chiamate[0][3].everyone is False
    assert wh.chiamate[1] == ("del", 5003)
    assert copie.dati == {}
