"""
tests/test_copie_db.py
======================
Copie del database: cifratura, copia vera con pg_dump, prova di ripristino, pezzi nel canale, pulizia a 30 giorni, avvisi.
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
import discord
import pytest

from core import copie_db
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


# ------------------------------------------------------------------ nomi, pezzi, pulizia
def test_si_tolgono_solo_le_nostre_oltre_i_30_giorni(tmp_path):
    oggi = dt.date(2026, 12, 28)
    vecchia, limite = (logica.nome_del(oggi - dt.timedelta(days=g)) for g in (31, 30))
    for nome in (vecchia, vecchia + ".json", limite, "foto.png", "iyokai_db_2020-99-99.iydb", "iyokai_db_2020-01-01.iydb.bak"):
        (tmp_path / nome).write_bytes(b"x")
    assert logica.pulisci_cartella(tmp_path, oggi) == [vecchia]
    assert {f.name for f in tmp_path.iterdir()} == {limite, "foto.png", "iyokai_db_2020-99-99.iydb", "iyokai_db_2020-01-01.iydb.bak"}


def test_pezzi_e_unione(tmp_path):
    file = tmp_path / logica.nome_del(LUNEDI.date())
    file.write_bytes(dati := os.urandom(2500))
    parti = list(logica.pezzi(file, 1000))
    assert [n[-5:] for n, _ in parti] == [".p001", ".p002", ".p003"]
    file.unlink()
    for nome, contenuto in parti:
        (tmp_path / nome).write_bytes(contenuto)
    assert logica.unisci(tmp_path, file.name).read_bytes() == dati
    (tmp_path / parti[1][0]).unlink()
    with pytest.raises(logica.CopiaRotta):
        logica.unisci(tmp_path, file.name)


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


# ------------------------------------------------------------------ il giro della notte, con Discord finto
class Canale:
    """Un canale di testo con la sua cronologia."""

    def __init__(self, bot_id=1):
        self.messaggi, self.bot_id, self.rompi_al = [], bot_id, None
        self.finto = MagicMock(spec=discord.TextChannel)
        self.finto.guild.filesize_limit = 1000
        self.finto.members = [SimpleNamespace(id=copie_db.config.OWNER_ID), SimpleNamespace(id=bot_id)]
        self.finto.permissions_for.return_value = SimpleNamespace(view_channel=False)
        self.finto.send, self.finto.history = self._send, self._history

    def metti(self, nome, quando, autore=None):
        m = SimpleNamespace(author=SimpleNamespace(id=autore or self.bot_id), attachments=[SimpleNamespace(filename=nome)] if nome else [], created_at=quando)
        m.delete = AsyncMock(side_effect=lambda: self.messaggi.remove(m))
        self.messaggi.append(m)

    async def _send(self, testo, *, file, silent, allowed_mentions):
        if self.rompi_al == len(self.nomi()):
            raise discord.DiscordException("rete giù")
        assert silent and len(file.fp.read()) <= 990
        self.metti(file.filename, discord.utils.utcnow())

    async def _history(self, *, limit, after=None, before=None):
        for m in list(self.messaggi):
            if (after is None or m.created_at > after) and (before is None or m.created_at < before):
                yield m

    def nomi(self):
        return [m.attachments[0].filename if m.attachments else None for m in self.messaggi]


@pytest.fixture
def giro(monkeypatch, tmp_path):
    canale = Canale()
    bot = MagicMock()
    bot.user.id, bot.get_channel.return_value = 1, canale.finto
    esporta = MagicMock(side_effect=lambda dsn, chiave, file: file.write_bytes(os.urandom(2500)))
    prova, avvisi = MagicMock(return_value=500), MagicMock()
    monkeypatch.setenv("COPIE_DB_CHIAVE", CHIAVE)
    monkeypatch.setenv("COPIE_DB_CANALE_ID", "77")
    monkeypatch.setattr(logica, "esporta", esporta)
    monkeypatch.setattr(logica, "prova_ripristino", prova)
    monkeypatch.setattr(copie_db, "avvisi_owner", avvisi)
    monkeypatch.setattr(copie_db, "_lingua_owner", AsyncMock(return_value="it"))
    return SimpleNamespace(bot=bot, canale=canale, esporta=esporta, prova=prova, avvisi=avvisi, cartella=tmp_path,
                           lancia=lambda quando: copie_db.giro(bot, quando, tmp_path))


@pytest.mark.asyncio
async def test_una_copia_per_notte(giro):
    await giro.lancia(LUNEDI.replace(hour=1))
    assert giro.esporta.call_count == 0
    for ora in (3, 4, 15):
        await giro.lancia(LUNEDI.replace(hour=ora))
    nome = logica.nome_del(LUNEDI.date())
    assert giro.esporta.call_count == 1 and giro.canale.nomi() == [f"{nome}.p00{i}" for i in (1, 2, 3)]
    assert giro.prova.call_count == 0 and not giro.avvisi.caduto.called
    await giro.lancia(LUNEDI + dt.timedelta(days=1))
    assert giro.esporta.call_count == 2 and len(giro.canale.nomi()) == 6


@pytest.mark.asyncio
async def test_la_domenica_si_prova_il_ripristino(giro):
    await giro.lancia(DOMENICA)
    await giro.lancia(DOMENICA.replace(hour=5))
    assert giro.prova.call_count == 1
    giro.prova.side_effect = logica.CopiaRotta("non torna")
    await giro.lancia(DOMENICA + dt.timedelta(days=7))
    assert giro.avvisi.caduto.call_args.args[1:] == (copie_db.SERVIZIO, "non torna") and len(giro.canale.nomi()) == 6


@pytest.mark.asyncio
async def test_caricamento_a_meta_riparte_pulito_senza_rifare_la_copia(giro):
    adesso = discord.utils.utcnow().replace(hour=3)
    vecchio = logica.nome_del((adesso - dt.timedelta(days=40)).date()) + ".p001"
    giro.canale.metti(vecchio, adesso - dt.timedelta(days=40))
    giro.canale.metti(vecchio, adesso - dt.timedelta(days=40), autore=99)      # di un altro: non si tocca
    giro.canale.metti(None, adesso - dt.timedelta(days=40))
    giro.canale.rompi_al = 4
    await giro.lancia(adesso)
    assert giro.avvisi.caduto.called and giro.canale.nomi().count(vecchio) == 2   # copia nuova a metà: le vecchie restano
    giro.canale.rompi_al = None
    await giro.lancia(adesso)
    nome = logica.nome_del(adesso.date())
    assert giro.esporta.call_count == 1 and giro.canale.nomi() == [vecchio, None, *(f"{nome}.p00{i}" for i in (1, 2, 3))]
    assert giro.avvisi.tornato.call_args.args[1] == copie_db.SERVIZIO


@pytest.mark.asyncio
async def test_il_canale_deve_essere_privato(giro):
    giro.canale.finto.permissions_for.return_value = SimpleNamespace(view_channel=True)
    await giro.lancia(LUNEDI)
    assert giro.canale.nomi() == [] and "tutti" in giro.avvisi.caduto.call_args.args[2]
    giro.canale.finto.permissions_for.return_value = SimpleNamespace(view_channel=False)
    giro.canale.finto.members.append(SimpleNamespace(id=555))
    await giro.lancia(LUNEDI)
    assert len(giro.canale.nomi()) == 3 and giro.avvisi.caduto.call_args.args[1] == copie_db.SERVIZIO_CANALE


@pytest.mark.asyncio
async def test_senza_chiave_o_senza_spazio_si_avvisa(giro, monkeypatch):
    monkeypatch.setattr(copie_db, "spazio_basta", lambda cartella: False)
    await giro.lancia(LUNEDI)
    assert "spazio" in giro.avvisi.caduto.call_args.args[2]
    monkeypatch.setenv("COPIE_DB_CHIAVE", "")
    await giro.lancia(LUNEDI)
    assert "COPIE_DB_CHIAVE" in giro.avvisi.caduto.call_args.args[2] and giro.esporta.call_count == 0


@pytest.mark.asyncio
async def test_senza_canale_resta_la_copia_sul_server(giro, monkeypatch):
    monkeypatch.setenv("COPIE_DB_CANALE_ID", "0")
    await giro.lancia(LUNEDI)
    assert (giro.cartella / logica.nome_del(LUNEDI.date())).exists() and giro.canale.nomi() == [] and not giro.avvisi.caduto.called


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


# ------------------------------------------------------------------ lo script del ritorno
@pytest.mark.asyncio
async def test_lo_script_scarica_l_ultima_copia_o_quella_del_giorno(monkeypatch, tmp_path):
    from scripts import copia_db as script

    canale, contenuti = Canale(), {}
    for giorno in ("2026-12-26", "2026-12-27", "2026-12-28"):
        for n in (1, 2):
            nome = f"iyokai_db_{giorno}.iydb.p00{n}"
            contenuti[nome] = f"{giorno}/{n} ".encode()
            canale.metti(nome, LUNEDI)
    canale.metti("iyokai_db_2026-12-29.iydb.p001", LUNEDI, autore=99)            # un altro prova a mettere una copia sua
    canale.metti(None, LUNEDI)
    canale.messaggi.reverse()                                                     # Discord dà prima i più recenti
    for m in canale.messaggi:
        for a in m.attachments:
            a.save = AsyncMock(side_effect=lambda dove, a=a: dove.write_bytes(contenuti[a.filename]))
    client = MagicMock(user=SimpleNamespace(id=1), login=AsyncMock(), fetch_channel=AsyncMock(return_value=canale.finto))
    client.__aenter__, client.__aexit__ = AsyncMock(return_value=client), AsyncMock(return_value=False)
    monkeypatch.setattr(script.discord, "Client", lambda intents: client)
    monkeypatch.setattr(script, "CARTELLA", tmp_path)
    monkeypatch.setenv("COPIE_DB_CANALE_ID", "77")
    monkeypatch.setenv("YOKAI_BOT_TOKEN", "finto")
    assert (await script._scarica(None)).read_bytes() == b"2026-12-28/1 2026-12-28/2 "
    assert (await script._scarica("2026-12-27")).read_bytes() == b"2026-12-27/1 2026-12-27/2 "
    assert sorted(f.name for f in tmp_path.iterdir()) == ["iyokai_db_2026-12-27.iydb", "iyokai_db_2026-12-28.iydb"]
    with pytest.raises(logica.CopiaRotta):
        await script._scarica("2026-12-01")
