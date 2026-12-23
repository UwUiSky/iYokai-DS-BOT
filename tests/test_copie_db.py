"""
tests/test_copie_db.py
======================
Copie del database: cifratura, copia vera con pg_dump, prova di ripristino, pulizia a 30 giorni, avvisi.
Funzioni coperte: SPEC D.22 (D234)
"""

from __future__ import annotations

import asyncio
import datetime as dt
import io
import os
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import asyncpg
import pytest

from core import copia_server, copie_db
from core import copie_db_logic as logica

CHIAVE = "k" * 40
DOMENICA = dt.datetime(2026, 12, 27, 3, tzinfo=dt.timezone.utc)
LUNEDI = dt.datetime(2026, 12, 28, 3, tzinfo=dt.timezone.utc)
DSN = os.environ.get("DATABASE_URL", "postgresql://postgres:testpass@127.0.0.1:5432/iyokai_test")


# ------------------------------------------------------------------ cifratura
def _cifrato(dati: bytes) -> bytes:
    uscita = io.BytesIO()
    logica.cifra(io.BytesIO(dati), uscita, CHIAVE)
    return uscita.getvalue()


def _aperto(dati: bytes, chiave: str = CHIAVE) -> bytes:
    return b"".join(logica.decifra(io.BytesIO(dati), chiave))


@pytest.mark.parametrize("misura", [0, 1, logica.BLOCCO - 1, logica.BLOCCO, logica.BLOCCO + 1, 3 * logica.BLOCCO])
def test_andata_e_ritorno(misura):
    dati = os.urandom(misura)
    assert _aperto(_cifrato(dati)) == dati


def test_un_file_toccato_non_si_apre():
    dati = _cifrato(os.urandom(3 * logica.BLOCCO))
    testa, passo = len(logica.MAGIA) + 16, logica.BLOCCO + logica.ETICHETTA
    uno, due, tre = (dati[testa + i * passo: testa + (i + 1) * passo] for i in range(3))
    guasti = [dati[:-1], dati[:testa + 2 * passo], dati[:testa] + due + uno + tre, dati[:testa] + uno + tre, dati + b"x",
              dati[:testa + 5] + bytes([dati[testa + 5] ^ 1]) + dati[testa + 6:], b"altro", b""]
    for guasto in guasti:
        with pytest.raises(logica.CopiaRotta):
            _aperto(guasto)
    with pytest.raises(logica.CopiaRotta):
        _aperto(dati, "z" * 40)
    with pytest.raises(logica.CopiaRotta):
        logica.cifra(io.BytesIO(b"x"), io.BytesIO(), "corta")


# ------------------------------------------------------------------ nomi, pulizia
def test_si_tolgono_solo_le_nostre_oltre_i_30_giorni(tmp_path):
    oggi = dt.date(2026, 12, 28)
    vecchia, limite = (logica.nome_del(oggi - dt.timedelta(days=g)) for g in (31, 30))
    for nome in (vecchia, vecchia + ".provata", limite, "foto.png", "iyokai_db_2020-99-99.iydb", "iyokai_db_2020-01-01.iydb.bak"):
        (tmp_path / nome).write_bytes(b"x")
    assert logica.pulisci_cartella(tmp_path, oggi) == [vecchia]
    assert {f.name for f in tmp_path.iterdir()} == {limite, "foto.png", "iyokai_db_2020-99-99.iydb", "iyokai_db_2020-01-01.iydb.bak"}


def test_la_password_non_sta_negli_argomenti():
    amb = logica.ambiente_pg("postgresql://ut%40e:p%2Fw@db.local:5433/iyokai_bot?sslmode=require")
    assert (amb["PGUSER"], amb["PGPASSWORD"], amb["PGHOST"], amb["PGPORT"], amb["PGDATABASE"], amb["PGSSLMODE"]) == (
        "ut@e", "p/w", "db.local", "5433", "iyokai_bot", "require")
    assert "YOKAI_BOT_TOKEN" not in amb
    assert logica.dsn_di_prova("postgresql://a:b@h/iyokai_bot?sslmode=require") == "postgresql://a:b@h/iyokai_bot_prova_copia?sslmode=require"


# ------------------------------------------------------------------ con PostgreSQL vero
@pytest.fixture
async def db_prova(clean_db):
    nome = f"{logica.nome_database(DSN)}{logica.SUFFISSO_PROVA}"
    async with clean_db.acquire() as conn:
        await conn.execute(f'DROP DATABASE IF EXISTS "{nome}"')
        await conn.execute(f'CREATE DATABASE "{nome}"')
    yield clean_db
    async with clean_db.acquire() as conn:
        await conn.execute(f'DROP DATABASE IF EXISTS "{nome}" WITH (FORCE)')


@pytest.mark.asyncio
async def test_copia_vera_controllata_e_ripristinata(db_prova, tmp_path):
    await db_prova.execute("INSERT INTO ac_ban_fidati (user_id, aggiunto_da) VALUES (424242, 1)")
    file = tmp_path / logica.nome_del(LUNEDI.date())
    await asyncio.to_thread(logica.esporta, DSN, CHIAVE, file)
    assert [f.name for f in tmp_path.iterdir()] == [file.name] and b"ac_ban_fidati" not in file.read_bytes()
    if os.name == "posix":
        assert file.stat().st_mode & 0o077 == 0
    # Un database con dentro qualcosa non si tocca.
    with pytest.raises(logica.CopiaRotta, match="non è vuoto"):
        await asyncio.to_thread(logica.ripristina, file, CHIAVE, DSN)
    prova = logica.dsn_di_prova(DSN)
    await asyncio.to_thread(logica.ripristina, file, CHIAVE, prova)
    conn = await asyncpg.connect(prova)
    try:
        assert await conn.fetchval("SELECT user_id FROM ac_ban_fidati") == 424242
    finally:
        await conn.close()
    assert await asyncio.to_thread(logica.prova_ripristino, file, CHIAVE, DSN) > 100   # riparte da un database sporco
    assert await logica._tabelle(prova) == set()                                      # e lo lascia vuoto
    assert await db_prova.fetchval("SELECT user_id FROM ac_ban_fidati") == 424242    # quello vero non è stato toccato


@pytest.mark.asyncio
async def test_la_prova_non_svuota_mai_un_altro_database(clean_db):
    with pytest.raises(logica.CopiaRotta):
        await logica._svuota(DSN)
    assert len(await logica._tabelle(DSN)) > 100


@pytest.mark.asyncio
async def test_senza_database_di_prova_si_salta(clean_db, tmp_path):
    assert await asyncio.to_thread(logica.prova_ripristino, tmp_path / "x", CHIAVE, DSN.rsplit("/", 1)[0] + "/iyokai_non_esiste") is None


@pytest.mark.asyncio
async def test_copia_fallita_non_lascia_niente_e_non_dice_la_password(tmp_path):
    with pytest.raises(logica.CopiaRotta) as errore:
        await asyncio.to_thread(logica.esporta, "postgresql://postgres:segretissima@127.0.0.1:1/x", CHIAVE, tmp_path / "iyokai_db_2026-12-28.iydb")
    assert "segretissima" not in str(errore.value) and list(tmp_path.iterdir()) == []


# ------------------------------------------------------------------ il giro della notte
@pytest.fixture
def giro(monkeypatch, tmp_path):
    esporta = MagicMock(side_effect=lambda dsn, chiave, file: file.write_bytes(b"copia"))
    prova, avvisi, server = MagicMock(return_value=500), MagicMock(), AsyncMock()
    monkeypatch.setenv("COPIE_DB_CHIAVE", CHIAVE)
    monkeypatch.setattr(logica, "esporta", esporta)
    monkeypatch.setattr(logica, "prova_ripristino", prova)
    monkeypatch.setattr(copie_db, "avvisi_owner", avvisi)
    monkeypatch.setattr(copia_server, "tutti", server)
    return SimpleNamespace(esporta=esporta, prova=prova, avvisi=avvisi, server=server, cartella=tmp_path,
                           lancia=lambda quando: copie_db.giro(MagicMock(), quando, tmp_path))


@pytest.mark.asyncio
async def test_una_copia_per_notte_e_via_le_vecchie(giro):
    vecchia = giro.cartella / logica.nome_del(LUNEDI.date() - dt.timedelta(days=31))
    vecchia.write_bytes(b"x")
    await giro.lancia(LUNEDI.replace(hour=1))
    assert giro.esporta.call_count == 0 and not giro.server.called
    for ora in (3, 4, 15):
        await giro.lancia(LUNEDI.replace(hour=ora))
    assert giro.esporta.call_count == 1 and [f.name for f in giro.cartella.iterdir()] == [logica.nome_del(LUNEDI.date())]
    assert giro.prova.call_count == 0 and giro.server.await_count == 3 and not giro.avvisi.caduto.called
    await giro.lancia(LUNEDI + dt.timedelta(days=1))
    assert giro.esporta.call_count == 2


@pytest.mark.asyncio
async def test_la_domenica_si_prova_il_ripristino(giro):
    await giro.lancia(DOMENICA)
    await giro.lancia(DOMENICA.replace(hour=5))
    assert giro.prova.call_count == 1
    giro.prova.side_effect = logica.CopiaRotta("non torna")
    await giro.lancia(DOMENICA + dt.timedelta(days=7))
    assert giro.avvisi.caduto.call_args.args[1:] == (copie_db.SERVIZIO_PROVA, "non torna")
    assert giro.server.await_count == 3      # le copie dei server vanno avanti lo stesso


@pytest.mark.asyncio
async def test_senza_chiave_o_senza_spazio_si_avvisa(giro, monkeypatch):
    monkeypatch.setattr(copie_db, "spazio_basta", lambda cartella: False)
    await giro.lancia(LUNEDI)
    assert "spazio" in giro.avvisi.caduto.call_args.args[2]
    monkeypatch.setenv("COPIE_DB_CHIAVE", "")
    await giro.lancia(LUNEDI)
    assert "COPIE_DB_CHIAVE" in giro.avvisi.caduto.call_args.args[2] and giro.esporta.call_count == 0


@pytest.mark.asyncio
async def test_lo_spegnimento_ferma_la_copia(monkeypatch):
    fermati = MagicMock()
    monkeypatch.setattr(logica, "ferma_processi", fermati)
    compito = asyncio.create_task(copie_db._in_thread(__import__("time").sleep, 0.3))
    await asyncio.sleep(0.05)
    compito.cancel()
    with pytest.raises(asyncio.CancelledError):
        await compito
    assert fermati.called

