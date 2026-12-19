"""
tests/test_nsfw_eta.py
======================
D195 (#94): dichiarazione della data di nascita per il bot NSFW. Una volta sola, minorenne bloccato senza nuovi
tentativi, data plausibile, correzione e sblocco solo dallo staff iYokai e sempre registrati, cancellazione dei dati
che lascia solo il blocco dei minorenni.
"""

from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest

from core import nsfw_eta as eta
from core.repositories.nsfw_eta_repo import NsfwEtaRepository
from core.repositories.nsfw_eta_verifica_repo import NsfwEtaVerificaRepository


OGGI = datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc)
STAFF = 5
UTENTE = 111


@pytest.fixture
async def repo(clean_db, monkeypatch):
    r = NsfwEtaRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr(eta, "nsfw_eta_repo", r)
    monkeypatch.setattr(eta, "nsfw_eta_verifica_repo", NsfwEtaVerificaRepository(pool_provider=lambda: clean_db))
    monkeypatch.setattr(eta, "config", SimpleNamespace(OWNER_ID=STAFF, WEB_PANEL_PUBLIC_URL="https://p.test/"))
    return r


def test_data_plausibile():
    oggi = date(2026, 12, 12)
    assert eta.leggi_data("2000-02-29", oggi) == date(2000, 2, 29)
    for storta in ("2026-12-13", "1900-01-01", "2000-13-01", "12/12/2000", "2000-2-3", "", None, 5, "２０００-01-01"):
        assert eta.leggi_data(storta, oggi) is None
    assert eta.leggi_data("1905-12-13", oggi) == date(1905, 12, 13)  # 120 anni: ancora ammessa
    assert eta.leggi_data("1905-12-12", oggi) is None  # 121 compiuti


def test_diciotto_anni_compiuti_oggi():
    assert eta.e_maggiorenne(date(2008, 12, 12), date(2026, 12, 12))
    assert not eta.e_maggiorenne(date(2008, 12, 13), date(2026, 12, 12))


@pytest.mark.asyncio
async def test_maggiorenne_una_volta_sola(repo):
    assert await eta.stato_di(UTENTE) == eta.MANCA
    assert await eta.dichiara(UTENTE, "1990-05-01", True, OGGI) == eta.MAGGIORENNE
    assert await eta.stato_di(UTENTE) == eta.OK
    riga = await repo.per_utente(UTENTE)
    assert riga["versione_testo"] == eta.VERSIONE_TESTO and riga["dichiarata_il"] == OGGI
    # un secondo tentativo, anche con un'altra data, non cambia nulla
    assert await eta.dichiara(UTENTE, "1980-01-01", True, OGGI) == eta.GIA_DICHIARATA
    assert (await repo.per_utente(UTENTE))["data_nascita"] == date(1990, 5, 1)


@pytest.mark.asyncio
async def test_minorenne_bloccato_senza_nuovi_tentativi(repo):
    assert await eta.dichiara(UTENTE, "2012-01-01", True, OGGI) == eta.MINORENNE
    assert await eta.stato_di(UTENTE) == eta.BLOCCATO
    assert await eta.dichiara(UTENTE, "1990-01-01", True, OGGI) == eta.GIA_DICHIARATA
    assert await eta.stato_di(UTENTE) == eta.BLOCCATO


@pytest.mark.asyncio
async def test_senza_conferma_o_data_storta_non_scrive_niente(repo):
    assert await eta.dichiara(UTENTE, "1990-05-01", False, OGGI) == eta.SENZA_CONFERMA
    assert await eta.dichiara(UTENTE, "2090-05-01", True, OGGI) == eta.DATA_NON_VALIDA
    assert await repo.per_utente(UTENTE) is None


@pytest.mark.asyncio
async def test_segnalazione_blocca_subito_e_si_registra(repo, clean_db):
    await eta.dichiara(UTENTE, "1990-05-01", True, OGGI)
    await eta.segnala_minorenne(UTENTE, 77, 900, "dice di avere 14 anni")
    assert await eta.stato_di(UTENTE) == eta.BLOCCATO
    log = await clean_db.fetch("SELECT * FROM nsfw_eta_registro WHERE user_id = $1", UTENTE)
    assert [(r["staff_id"], r["guild_id"], r["azione"]) for r in log] == [(77, 900, "segnala_minorenne")]
    # anche chi non ha mai dichiarato viene bloccato
    await eta.segnala_minorenne(222, 77, 900, "x")
    assert await eta.stato_di(222) == eta.BLOCCATO


@pytest.mark.asyncio
async def test_sblocco_e_correzione_solo_staff_iyokai(repo, clean_db):
    await eta.dichiara(UTENTE, "2012-01-01", True, OGGI)
    assert await eta.correggi(UTENTE, "1990-01-01", 999, "prova ok") is None  # non è staff
    assert await eta.correggi(UTENTE, "1990-01-01", STAFF, "  ") is None  # senza motivo
    assert await eta.sblocca(UTENTE, STAFF, "prova") == "data_minorenne"  # la data dice minorenne: serve la correzione
    assert await eta.stato_di(UTENTE) == eta.BLOCCATO
    assert await eta.correggi(UTENTE, "1990-01-01", STAFF, "documento visto") == eta.MAGGIORENNE
    assert await eta.stato_di(UTENTE) == eta.OK
    log = await clean_db.fetch("SELECT staff_id, azione, motivo FROM nsfw_eta_registro WHERE user_id = $1", UTENTE)
    assert [(r["staff_id"], r["azione"], r["motivo"]) for r in log] == [(STAFF, "correggi", "documento visto")]
    assert await eta.correggi(404, "1990-01-01", STAFF, "x") is None  # nessuna riga


@pytest.mark.asyncio
async def test_sblocco_di_una_segnalazione_senza_data_toglie_la_riga(repo):
    await eta.segnala_minorenne(UTENTE, 77, None, "sospetto")
    assert await eta.sblocca(UTENTE, 999, "ok") is None
    assert await eta.sblocca(UTENTE, STAFF, "falso allarme") == "tolta"
    assert await eta.stato_di(UTENTE) == eta.MANCA  # dovrà dichiarare


@pytest.mark.asyncio
async def test_sblocco_di_un_maggiorenne_segnalato(repo):
    await eta.dichiara(UTENTE, "1990-05-01", True, OGGI)
    await eta.segnala_minorenne(UTENTE, 77, 900, "sospetto")
    assert await eta.stato_di(UTENTE) == eta.BLOCCATO
    assert await eta.sblocca(UTENTE, STAFF, "falso allarme") == "sbloccato"
    assert await eta.stato_di(UTENTE) == eta.OK


@pytest.mark.asyncio
async def test_cancellazione_lascia_solo_il_blocco_dei_minorenni(repo, clean_db):
    from core.forget_user_service import dimentica_utente

    await eta.dichiara(111, "1990-05-01", True, OGGI)
    await eta.dichiara(222, "2012-01-01", True, OGGI)
    await eta.segnala_minorenne(222, 77, None, "x")
    await dimentica_utente(clean_db, 111)
    await dimentica_utente(clean_db, 222)
    assert await repo.per_utente(111) is None
    riga = await repo.per_utente(222)
    assert riga["bloccato"] and riga["data_nascita"] is None and riga["dichiarata_il"] is None and riga["versione_testo"] is None
    assert await eta.dichiara(222, "1990-01-01", True, OGGI) == eta.GIA_DICHIARATA  # non può ripartire da capo
    assert await eta.stato_di(222) == eta.BLOCCATO


@pytest.mark.asyncio
async def test_la_data_compare_nell_esportazione_dell_utente(repo, clean_db):
    from core.forget_user_service import esporta_utente

    await eta.dichiara(111, "1990-05-01", True, OGGI)
    await eta.segnala_minorenne(111, STAFF, 900, "prova")
    dati = await esporta_utente(clean_db, 111)
    riga = dati["tabelle"]["nsfw_eta"]["righe"][0]
    assert str(riga["data_nascita"]) == "1990-05-01" and riga["versione_testo"] == eta.VERSIONE_TESTO and riga["bloccato"] is True
    log = dati["tabelle"]["nsfw_eta_registro"]["righe"][0]
    assert log["azione"] == "segnala_minorenne" and log["staff_id"] is None  # lo staff non è il soggetto: esce vuoto
