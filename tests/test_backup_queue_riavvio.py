"""
tests/test_backup_queue_riavvio.py
==================================
Un job di copia rimasto «running» per un riavvio si riprende alla partenza del worker,
senza aspettare le 24 ore di `expire_stale_jobs` (#173 voce 4).
"""
import asyncio

import pytest

from core.backup_clone_logic import RiepilogoCopia
from core.backup_queue_worker import BackupQueueWorker
from core.repositories.backup_mirror_repo import BackupMirrorRepository
from core.repositories.backup_repo import STATUS_COMPLETED, STATUS_PENDING, STATUS_RUNNING, BackupRepository
from tests.test_backup_queue_worker import (  # noqa: F401
    _FakeCreatorClient, _FakeMainBot, _FakeMainGuild, _FakeOwner, database_e_repo,
)


@pytest.mark.asyncio
async def test_un_job_running_torna_in_coda_alla_partenza(database_e_repo, monkeypatch):
    _db, repo, mirror_repo = database_e_repo
    import core.backup_queue_worker as wm

    monkeypatch.setattr(wm, "backup_repo", repo)
    monkeypatch.setattr(wm, "backup_mirror_repo", mirror_repo)
    interrotto = await repo.enqueue_linked_job(100, 777)
    await repo.mark_running(interrotto)  # il processo è morto qui
    assert await repo.has_active_job(100) is True
    assert await repo.get_next_pending_job() is None  # senza il fix resta fermo fino alle 24 ore

    ripresi = await BackupQueueWorker().riprendi_interrotti()

    assert ripresi == 1
    assert (await repo.get_job(interrotto)).status == STATUS_PENDING
    assert (await repo.get_next_pending_job()).id == interrotto


@pytest.mark.asyncio
async def test_il_worker_riprende_il_job_interrotto_e_lo_completa(database_e_repo, monkeypatch):
    _db, repo, mirror_repo = database_e_repo
    import core.backup_queue_worker as wm

    async def _copia(main_guild, backup_guild):
        return {}, RiepilogoCopia()

    monkeypatch.setattr(wm, "backup_repo", repo)
    monkeypatch.setattr(wm, "backup_mirror_repo", mirror_repo)
    monkeypatch.setattr(wm, "popola_server_backup", _copia)
    job = await repo.enqueue_linked_job(100, 777)
    await repo.mark_running(job)
    worker = BackupQueueWorker()
    await worker.riprendi_interrotti()
    await worker.tick(_FakeCreatorClient([777]), _FakeMainBot(_FakeMainGuild(100, _FakeOwner())))
    assert (await repo.get_job(job)).status == STATUS_COMPLETED


@pytest.mark.asyncio
async def test_start_riprende_i_job_dopo_che_il_bot_e_pronto(database_e_repo, monkeypatch):
    _db, repo, mirror_repo = database_e_repo
    import core.backup_queue_worker as wm

    monkeypatch.setattr(wm, "backup_repo", repo)
    monkeypatch.setattr(wm, "backup_mirror_repo", mirror_repo)
    job = await repo.enqueue_linked_job(100, 777)
    await repo.mark_running(job)

    class _Bot(_FakeMainBot):
        def is_ready(self):
            return True

    class _Creator(_FakeCreatorClient):
        def is_ready(self):
            return False  # i giri della coda si saltano: qui conta solo la ripresa

    worker = BackupQueueWorker()
    worker.start(_Creator(), _Bot(_FakeMainGuild(100, _FakeOwner())), None)
    try:
        for _ in range(50):
            await asyncio.sleep(0.1)
            if (await repo.get_job(job)).status != STATUS_RUNNING:
                break
    finally:
        worker._loop_task.cancel()
    assert (await repo.get_job(job)).status == STATUS_PENDING
