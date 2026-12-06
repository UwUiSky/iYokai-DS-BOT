"""
tests/test_backup_frasi_lingua.py
=================================
Le frasi fisse di backup e ripristino escono nella lingua del server: riassunto della copia, esiti del worker
(mostrati da `/admin-backup stato`) e errori delle copie di canali e ruoli (#173 voce 8).
"""
from types import SimpleNamespace

import pytest

from core.backup_clone_logic import RiepilogoCopia
from core.backup_copia_logic import copia_canale, copia_ruolo
from core.backup_mirror_logic import NOME_CANALE_OFFUSCATO
from core.backup_orchestrator import riassunto_copia
from core.backup_queue_worker import BackupQueueWorker
from tests.test_backup_queue_worker import (  # noqa: F401
    _FakeCreatorClient, _FakeMainBot, _FakeMainGuild, _FakeOwner, database_e_repo,
)


def _tutto():
    return RiepilogoCopia(
        canali_offuscati=1, canali_non_visibili=2, webhook_saltati=3, mirror_non_creati=4, posizioni_ruoli_fallite=True,
        ruoli_non_aggiornati=5, permessi_ridotti=6, messaggi_interrotti=True, canali_messaggi_saltati=7,
        messaggi_falliti=8, espressioni_senza_permesso=True,
    )


def test_il_riassunto_in_italiano_non_cambia():
    testo = riassunto_copia(_tutto())
    assert "Canali offuscati saltati: 1." in testo and "Ruoli sopra quello del Creator, non aggiornati: 5." in testo


@pytest.mark.parametrize("lingua", ["en-US", "de", "ja", "ru"])
def test_il_riassunto_segue_la_lingua(lingua):
    testo = riassunto_copia(_tutto(), lingua)
    assert testo and "Canali" not in testo and "Ruoli" not in testo and "Copia dei messaggi" not in testo
    for n in "1234567":
        assert n in testo


def test_il_riassunto_dei_limiti_del_server_in_inglese():
    testo = riassunto_copia(RiepilogoCopia(emoji_saltate=2, sticker_saltati=1), "en-US")
    assert "3" in testo and "oltre" not in testo


@pytest.mark.asyncio
async def test_errori_della_copia_di_un_canale_in_inglese():
    canale = SimpleNamespace(name=NOME_CANALE_OFFUSCATO)
    esito = await copia_canale(SimpleNamespace(channels=[]), canale, lingua="en-US")
    assert esito.errore and "nascosto" not in esito.errore
    pieno = SimpleNamespace(channels=[0] * 500)
    esito = await copia_canale(pieno, SimpleNamespace(name="x"), lingua="en-US")
    assert "500" in esito.errore and "già" not in esito.errore


@pytest.mark.asyncio
async def test_errori_della_copia_di_un_ruolo_in_inglese():
    ruolo = SimpleNamespace(is_default=lambda: True, managed=False)
    esito = await copia_ruolo(SimpleNamespace(roles=[]), ruolo, lingua="en-US")
    assert esito.errore and "integrazioni" not in esito.errore


@pytest.mark.asyncio
async def test_gli_esiti_del_worker_seguono_la_lingua_del_server(database_e_repo, monkeypatch):
    _db, repo, mirror_repo = database_e_repo
    import core.backup_queue_worker as wm

    async def lingua(*a, **k):
        return "en-US"

    monkeypatch.setattr(wm, "backup_repo", repo)
    monkeypatch.setattr(wm, "backup_mirror_repo", mirror_repo)
    monkeypatch.setattr(wm, "lingua_risposta", lingua)
    job = await repo.enqueue_linked_job(100, 777)
    await BackupQueueWorker().tick(_FakeCreatorClient([]), _FakeMainBot(_FakeMainGuild(100, _FakeOwner())))
    messaggio = (await repo.get_job(job)).error_message
    assert "Creator" in messaggio and "invitalo" not in messaggio


@pytest.mark.asyncio
async def test_job_con_server_principale_assente_in_inglese(database_e_repo, monkeypatch):
    _db, repo, mirror_repo = database_e_repo
    import core.backup_queue_worker as wm

    async def lingua(*a, **k):
        return "en-US"

    monkeypatch.setattr(wm, "backup_repo", repo)
    monkeypatch.setattr(wm, "backup_mirror_repo", mirror_repo)
    monkeypatch.setattr(wm, "lingua_risposta", lingua)
    job = await repo.enqueue_linked_job(100, 777)
    await BackupQueueWorker().tick(_FakeCreatorClient([777]), _FakeMainBot(_FakeMainGuild(555, _FakeOwner())))
    assert "non risulta" not in (await repo.get_job(job)).error_message
