"""
tests/test_privacy_nome_di_caso.py
==================================
D185 (#182): chi chiede la cancellazione dei dati non lascia il nome nei messaggi salvati: l'autore diventa `ban_<numero>.<caso>`
(bannati) o `caso_<caso>` (gli altri). Spariscono nome, tag e menzione; il legame tra i messaggi resta. La tabella codice -> ID
la legge solo l'owner.
"""

import json
import re

import pytest

from core import ban_vita, nome_caso
from core.forget_user_service import dimentica_utente
from core.repositories.ban_vita_repo import BanVitaRepository

U = 5001


@pytest.fixture(autouse=True)
def _repo(monkeypatch, clean_db):
    monkeypatch.setattr("core.repositories.ban_vita_repo.ban_vita_repo", BanVitaRepository(lambda: clean_db))
    from core.repositories.codici_caso_repo import CodiciCasoRepository

    monkeypatch.setattr("core.repositories.codici_caso_repo.codici_caso_repo", CodiciCasoRepository(lambda: clean_db))


async def _istantanea(pool, righe):
    i = await pool.fetchval(
        "INSERT INTO log_istantanee (guild_id, channel_id, nome_canale, creata_da, scade_il, accesso, impronta) "
        "VALUES (1, 2, 'gen', 9, now() + interval '1 day', 'gestori', $1) RETURNING id", "a" * 64)
    for n, (autore, nome, testo) in enumerate(righe):
        await pool.execute(
            "INSERT INTO log_istantanee_righe (istantanea_id, posizione, guild_id, message_id, author_id, autore_nome, quando, testo) "
            "VALUES ($1, $2, 1, $3, $4, $5, 'ora', $6)", i, n, 100 + n, autore, nome, testo)
    return i


async def _codice(pool, user_id):
    return await pool.fetchval("SELECT codice FROM codici_caso WHERE user_id = $1", user_id)


def test_il_formato_dei_codici():
    assert re.fullmatch(r"ban_12\.[a-z2-9]{6}", nome_caso.costruisci(12, "abc234"))
    assert re.fullmatch(r"caso_[a-z2-9]{6}", nome_caso.costruisci(None, "abc234"))
    assert nome_caso.nuovo_caso() != nome_caso.nuovo_caso()


@pytest.mark.asyncio
async def test_un_bannato_prende_ban_numero_punto_caso_e_resta_lo_stesso(clean_db):
    segno = await ban_vita.segna(U, "motivo valido qui")
    async with clean_db.acquire() as conn:
        a = await nome_caso.codice_per(conn, U)
        b = await nome_caso.codice_per(conn, U)
    assert a == b and a.startswith(f"ban_{segno['numero']}.")


@pytest.mark.asyncio
async def test_chi_non_e_bannato_prende_un_codice_di_caso_univoco(clean_db):
    async with clean_db.acquire() as conn:
        codici = {await nome_caso.codice_per(conn, U + n) for n in range(20)}
    assert len(codici) == 20 and all(c.startswith("caso_") for c in codici)


@pytest.mark.asyncio
async def test_la_richiesta_di_cancellazione_cambia_l_autore_nelle_istantanee(clean_db):
    i = await _istantanea(clean_db, [
        (U, "Mario", "ciao <@5001> e <@!5001>"), (6, "Luca", "ehi"), (U, "Mario", "ancora"),
    ])
    await dimentica_utente(clean_db, U)
    codice = await _codice(clean_db, U)
    righe = await clean_db.fetch("SELECT * FROM log_istantanee_righe WHERE istantanea_id = $1 ORDER BY posizione", i)
    assert [r["autore_nome"] for r in righe] == [codice, "Luca", codice]
    assert righe[0]["author_id"] is None and righe[1]["author_id"] == 6
    assert righe[0]["testo"] == f"ciao {codice} e {codice}"
    assert "Mario" not in str(await clean_db.fetch("SELECT * FROM log_istantanee_righe"))
    assert len(righe) == 3  # lo storico resta, il legame tra i messaggi pure (stesso codice)


@pytest.mark.asyncio
async def test_per_un_bannato_il_codice_porta_il_numero_del_ban(clean_db):
    segno = await ban_vita.segna(U, "motivo valido qui")
    await _istantanea(clean_db, [(U, "Mario", "x")])
    await dimentica_utente(clean_db, U)
    assert (await _codice(clean_db, U)).startswith(f"ban_{segno['numero']}.")


@pytest.mark.asyncio
async def test_chi_non_chiede_la_cancellazione_tiene_l_autore(clean_db):
    i = await _istantanea(clean_db, [(7, "Anna", "ciao <@7>")])
    await dimentica_utente(clean_db, U)
    r = await clean_db.fetchrow("SELECT * FROM log_istantanee_righe WHERE istantanea_id = $1", i)
    assert (r["author_id"], r["autore_nome"], r["testo"]) == (7, "Anna", "ciao <@7>")


@pytest.mark.asyncio
async def test_le_copie_di_backup_tengono_lo_storico_con_il_codice(clean_db):
    def msg(a, t):
        return {"autore": f"Nome{a}", "autore_menzione": f"<@{a}>", "autore_id": a, "avatar": "https://cdn.discordapp.com/a.png",
                "contenuto": t, "allegati": [{"nome": "f.png", "url": "u", "size": 3}], "fissato": False, "ora": "x"}

    dati = {"tipo": "chat", "messaggi": [msg(U, "ciao <@5001>"), msg(6, "ehi"), msg(U, "ok")]}
    id_ = await clean_db.fetchval(
        "INSERT INTO backup_strutture (guild_id, nome, created_by, dati) VALUES (10, 'c', 1, $1::jsonb) RETURNING id", json.dumps(dati))
    await dimentica_utente(clean_db, U)
    codice = await _codice(clean_db, U)
    m = json.loads(await clean_db.fetchval("SELECT dati::text FROM backup_strutture WHERE id = $1", id_))["messaggi"]
    assert [x["autore"] for x in m] == [codice, "Nome6", codice]
    assert [x["autore_id"] for x in m] == [codice, 6, codice]
    assert m[0]["contenuto"] == f"ciao {codice}" and m[0]["autore_menzione"] == codice
    assert m[0]["avatar"] is None and m[0]["allegati"] == []
    assert m[1]["autore_menzione"] == "<@6>"


@pytest.mark.asyncio
async def test_la_chat_salvata_tiene_menzione_e_nome():
    from datetime import datetime, timezone
    from types import SimpleNamespace

    import discord

    from core.backup_messages_logic import leggi_chat

    class Canale:
        async def history(self, limit):
            yield SimpleNamespace(
                type=discord.MessageType.default, content="ciao", attachments=[], pinned=False,
                created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
                author=SimpleNamespace(id=42, display_name="Mario", display_avatar=SimpleNamespace(url="https://cdn.discordapp.com/a.png")))

    riga = (await leggi_chat(Canale(), 10))[0]
    assert riga["autore_menzione"] == "<@42>" and riga["autore"] == "Mario"


@pytest.mark.asyncio
async def test_la_tabella_dei_codici_resta_e_la_legge_solo_l_owner(clean_db):
    from core.data_registry import tabella

    t = tabella("codici_caso")
    assert t.utente == "conserva" and not t.esporta
    async with clean_db.acquire() as conn:
        codice = await nome_caso.codice_per(conn, U)
    await dimentica_utente(clean_db, U)
    assert await _codice(clean_db, U) == codice
    assert await nome_caso.utente_di(codice.upper()) == U
    assert await nome_caso.utente_di("ban_1.xxxxxx") is None
