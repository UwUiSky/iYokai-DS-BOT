"""
tests/test_moderation_ban_vita.py
=================================
D183 (#182): chi è bannato dalla rete iYokai resta segnato a vita. Si tengono solo ID, numero, data e motivo; il
segno non sparisce con la cancellazione dei dati né con la scadenza delle copie.
"""

import pytest

from core import ban_vita
from core.forget_user_service import dimentica_utente
from core.repositories.ban_vita_repo import BanVitaRepository

UTENTE = 700100


@pytest.fixture
def repo(monkeypatch, clean_db):
    r = BanVitaRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr("core.repositories.ban_vita_repo.ban_vita_repo", r)
    return r


@pytest.mark.asyncio
async def test_si_segna_con_numero_data_e_motivo(repo):
    segno = await ban_vita.segna(UTENTE, "Truffe ripetute su più server")
    assert segno["user_id"] == UTENTE and segno["numero"] >= 1
    assert segno["motivo"] == "Truffe ripetute su più server" and segno["creato_il"] is not None
    assert set(segno) == {"user_id", "numero", "creato_il", "motivo", "collegato_a"}


@pytest.mark.asyncio
async def test_segnare_due_volte_tiene_lo_stesso_numero(repo):
    primo = await ban_vita.segna(UTENTE, "primo motivo scritto")
    secondo = await ban_vita.segna(UTENTE, "altro motivo")
    assert secondo["numero"] == primo["numero"] and secondo["motivo"] == "primo motivo scritto"
    altro = await ban_vita.segna(UTENTE + 1, "un altro utente")
    assert altro["numero"] != primo["numero"]


@pytest.mark.asyncio
async def test_il_motivo_si_accorcia_e_non_e_mai_vuoto(repo):
    lungo = await ban_vita.segna(UTENTE, "x" * 900)
    assert len(lungo["motivo"]) == ban_vita.MOTIVO_MAX
    vuoto = await ban_vita.segna(UTENTE + 1, "   ")
    assert vuoto["motivo"] == ban_vita.MOTIVO_PREDEFINITO


@pytest.mark.asyncio
async def test_chi_non_e_segnato_non_ha_segno(repo):
    assert await ban_vita.segno_di(UTENTE) is None
    await ban_vita.segna(UTENTE, "motivo valido qui")
    assert (await ban_vita.segno_di(UTENTE))["user_id"] == UTENTE


@pytest.mark.asyncio
async def test_il_segno_resta_dopo_la_cancellazione_dei_dati(repo, clean_db):
    await ban_vita.segna(UTENTE, "motivo valido qui")
    rapporto = await dimentica_utente(clean_db, UTENTE)
    assert await ban_vita.segno_di(UTENTE) is not None
    assert rapporto["ban_vita"]["conservate"] >= 1


@pytest.mark.asyncio
async def test_il_segno_resta_dopo_la_scadenza_delle_copie(repo, clean_db):
    from core import retention_worker

    await ban_vita.segna(UTENTE, "motivo valido qui")
    await clean_db.execute("UPDATE ban_vita SET creato_il = now() - interval '5 years'")
    await retention_worker.pulisci_scaduti(clean_db)
    assert await ban_vita.segno_di(UTENTE) is not None


def test_la_tabella_e_dichiarata_come_conservata():
    from core.data_registry import tabella

    t = tabella("ban_vita")
    assert t.utente == "conserva" and t.scadenza is None
