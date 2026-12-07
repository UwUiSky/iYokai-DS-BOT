"""
tests/test_backup_dati_personali.py
===================================
Copie e chat salvate: la cancellazione dei dati di un utente anonimizza i suoi messaggi, ban e membri dentro le copie;
le copie di un server fermo da troppo tempo scadono (D169, #173 voce 10).
"""
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from core import data_registry
from core import retention_worker
from core.backup_messages_logic import leggi_chat
from core.forget_user_service import dimentica_utente


async def _inserisci(pool, guild_id, dati, giorni_fa=0, nome="c"):
    return await pool.fetchval(
        "INSERT INTO backup_strutture (guild_id, nome, created_by, dati, creato_il) VALUES ($1, $2, 1, $3::jsonb, $4) RETURNING id",
        guild_id, nome, json.dumps(dati), datetime.now(timezone.utc) - timedelta(days=giorni_fa),
    )


def _msg(autore_id, testo="ciao"):
    return {"autore": f"Nome{autore_id}", "autore_id": autore_id, "avatar": "https://cdn.discordapp.com/a.png",
            "contenuto": testo, "allegati": [{"nome": "f.png", "url": "https://cdn.discordapp.com/f.png", "size": 3}],
            "fissato": False, "ora": "2026-01-01T00:00:00"}


async def _dati(pool, id_):
    return json.loads(await pool.fetchval("SELECT dati::text FROM backup_strutture WHERE id = $1", id_))


@pytest.mark.asyncio
async def test_i_messaggi_di_una_chat_salvata_dell_utente_si_anonimizzano(clean_db):
    id_ = await _inserisci(clean_db, 10, {"tipo": "chat", "messaggi": [_msg(5, "segreto"), _msg(6, "pubblico"), _msg(5, "altro")]})
    rapporto = await dimentica_utente(clean_db, 5)
    dati = await _dati(clean_db, id_)
    mie = [dati["messaggi"][0], dati["messaggi"][2]]
    codice = await clean_db.fetchval("SELECT codice FROM codici_caso WHERE user_id = 5")  # D185: nome di caso, storico che resta
    assert all(m["autore"] == codice and m["avatar"] is None and m["allegati"] == [] for m in mie)
    assert [m["contenuto"] for m in mie] == ["segreto", "altro"]
    assert dati["messaggi"][1]["contenuto"] == "pubblico" and dati["messaggi"][1]["autore"] == "Nome6"
    assert [m["autore_id"] for m in dati["messaggi"]] == [codice, 6, codice]  # l'ordine e il legame non cambiano
    assert rapporto["backup_strutture"]["anonimizzate"] >= 1


@pytest.mark.asyncio
async def test_i_messaggi_per_canale_ban_e_membri_della_copia_del_server(clean_db):
    dati = {
        "versione": 1, "tipo": "server",
        "messaggi": {"generale": [_msg(5, "x"), _msg(7, "y")], "altro": [_msg(5, "z")]},
        "ban": [{"user_id": 5, "nome": "mario", "motivo": "spam"}, {"user_id": 8, "nome": "luca", "motivo": "flood"}],
        "membri": [{"user_id": 5, "nick": "Mario", "ruoli": ["a"]}, {"user_id": 9, "nick": "Anna", "ruoli": []}],
    }
    id_ = await _inserisci(clean_db, 11, dati)
    await dimentica_utente(clean_db, 5)
    d = await _dati(clean_db, id_)
    codice = await clean_db.fetchval("SELECT codice FROM codici_caso WHERE user_id = 5")
    assert d["messaggi"]["generale"][0]["autore"] == codice and d["messaggi"]["generale"][1]["contenuto"] == "y"
    assert d["messaggi"]["altro"][0]["autore"] == codice
    assert d["ban"][0] == {"user_id": 5, "nome": "[cancellato]", "motivo": None}  # il ban resta, senza nome né motivo
    assert d["ban"][1]["nome"] == "luca"
    assert d["membri"] == [{"user_id": 9, "nick": "Anna", "ruoli": []}]


@pytest.mark.asyncio
async def test_una_copia_senza_dati_dell_utente_non_si_tocca(clean_db):
    dati = {"tipo": "server", "ruoli": [], "messaggi": {"g": [_msg(7)]}}
    id_ = await _inserisci(clean_db, 12, dati)
    prima = await _dati(clean_db, id_)
    await dimentica_utente(clean_db, 5)
    assert await _dati(clean_db, id_) == prima


@pytest.mark.asyncio
async def test_una_copia_senza_messaggi_ne_ban_non_si_rompe(clean_db):
    id_ = await _inserisci(clean_db, 13, {"tipo": "server", "ruoli": []})
    await dimentica_utente(clean_db, 5)
    assert await _dati(clean_db, id_) == {"tipo": "server", "ruoli": []}


@pytest.mark.asyncio
async def test_leggi_chat_salva_l_id_dell_autore():
    class _Canale:
        async def history(self, limit):
            m = SimpleNamespace(
                type=__import__("discord").MessageType.default, content="ciao", attachments=[], pinned=False,
                created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
                author=SimpleNamespace(id=42, display_name="Mario", display_avatar=SimpleNamespace(url="https://cdn.discordapp.com/a.png")),
            )
            yield m

    righe = await leggi_chat(_Canale(), 5)
    assert righe[0]["autore_id"] == 42


@pytest.mark.asyncio
async def test_scade_la_copia_di_un_server_fermo_da_troppo_tempo(clean_db):
    giorni = data_registry.GIORNI_COPIE_BACKUP
    fermo = await _inserisci(clean_db, 20, {"tipo": "server"}, giorni + 5)
    attivo_vecchia = await _inserisci(clean_db, 21, {"tipo": "server"}, giorni + 50, "vecchia")
    attivo_nuova = await _inserisci(clean_db, 21, {"tipo": "server"}, 1, "nuova")
    tolte = await retention_worker.pulisci_scaduti(clean_db)
    ids = {r["id"] for r in await clean_db.fetch("SELECT id FROM backup_strutture")}
    assert tolte.get("backup_strutture") == 1
    assert fermo not in ids and attivo_vecchia in ids and attivo_nuova in ids  # conta l'ultima copia del server


def test_giorni_di_conservazione_dalla_variabile(monkeypatch):
    monkeypatch.delenv("BACKUP_COPIE_GIORNI", raising=False)
    assert data_registry.giorni_copie_backup() == 90
    monkeypatch.setenv("BACKUP_COPIE_GIORNI", "30")
    assert data_registry.giorni_copie_backup() == 30
    for sbagliato in ("0", "-5", "abc", "99999", " "):
        monkeypatch.setenv("BACKUP_COPIE_GIORNI", sbagliato)
        assert data_registry.giorni_copie_backup() == 90, sbagliato
