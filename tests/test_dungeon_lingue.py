"""
tests/test_dungeon_lingue.py
============================
D175 (#180): le storie pronte del dungeon, i nomi delle classi e i finali locali esistono in tutte le 10 lingue;
il server in una lingua vede lobby e storia in quella lingua.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from cogs.ai import dungeon
from core import dungeon_logic as d
from core import i18n
from core.database import db
from core.repositories.ai_gioco_repo import ai_gioco_repo
from core.repositories.ai_repo import ai_repo
from tests.support.discord_fakes import fake_guild, fake_text_channel

G, C, U1 = 9301, 9302, 9303
TEMI = list(d.CLASSI)


@pytest.mark.parametrize("lingua", i18n.LINGUE)
def test_la_storia_pronta_c_e_in_ogni_lingua_ed_e_completa(lingua):
    it = {t: d.storia_pronta(t, "it") for t in TEMI}
    for tema in TEMI:
        s = d.storia_pronta(tema, lingua)
        assert s.rami_mancanti() == [] and s.nodo(s.inizio)
        assert all(len(sc.testo) <= d.MAX_TESTO_SCELTA for n in s.nodi for sc in n.scelte)
        assert all(len(n.testo) <= d.MAX_TESTO_NODO for n in s.nodi)
        if lingua != "it":
            assert s.titolo != it[tema].titolo
            assert all(n.testo != m.testo for n, m in zip(s.nodi, it[tema].nodi))
            assert all(a.testo != b.testo for n, m in zip(s.nodi, it[tema].nodi) for a, b in zip(n.scelte, m.scelte))
        assert "{" not in s.nodo(s.inizio).testo and "dungeon_" not in s.titolo  # nessuna chiave o segnaposto lasciati


def test_la_storia_italiana_resta_la_stessa_trama():
    s = d.storia_pronta("fantasy")  # senza lingua: italiano
    assert s.titolo == "La porta nell'ombra"
    assert [n.id for n in s.nodi] == ["inizio", "porta", "luce", "trappola", "vittoria", "sconfitta"]
    assert "le rovine di un castello antico" in s.nodo("inizio").testo
    assert s.nodo("inizio").scelte[0].testo == "Forzare la porta"


@pytest.mark.parametrize("lingua", i18n.LINGUE)
def test_classi_prove_e_finali_in_ogni_lingua(lingua):
    for tema, classi in d.CLASSI.items():
        for nome, prova in classi:
            assert d.nome_classe(nome, lingua) and not d.nome_classe(nome, lingua).startswith("dungeon_")
            assert not d.nome_prova(prova, lingua).startswith("dungeon_")
    for esito in ("vittoria", "sconfitta", "neutro"):
        assert d.nodo_finale_locale("x", esito, lingua).testo and not d.nodo_finale_locale("x", esito, lingua).testo.startswith("dungeon_")
    assert d.nome_classe("Ninja", "en-US") == "Ninja" and d.nome_classe("Ladro", "en-US") == "Thief"
    assert d.nome_classe("Ladro", "it") == "Ladro"
    assert d.nome_classe("Inventata", "en-US") == "Inventata"  # un nome sconosciuto si mostra com'è


@pytest.fixture
def repo(clean_db, monkeypatch):
    for r in (ai_gioco_repo, ai_repo):
        monkeypatch.setattr(r, "_pool_provider", lambda: clean_db)
    monkeypatch.setattr(db, "_pool", clean_db, raising=False)
    yield ai_gioco_repo


async def test_un_server_in_inglese_vede_lobby_e_storia_in_inglese(repo, monkeypatch):
    async def inglese(guild_id):
        return "en-US"

    monkeypatch.setattr(i18n, "lingua_server", inglese)
    await ai_repo.imposta(G, lore_tema="fantasy")
    canale = fake_text_channel(C)
    messaggio = MagicMock()
    messaggio.id = 9401
    canale.send = AsyncMock(return_value=messaggio)
    pid, motivo = await dungeon.avvia_partita(MagicMock(), fake_guild(G), canale, U1)
    assert pid and not motivo
    invio = canale.send.call_args.kwargs
    assert [b.label for b in invio["view"].children] == ["Warrior", "Thief", "Mage"]
    embed = invio["embed"]
    assert "The Door in the Shadow" in embed.title
    classi = next(f.value for f in embed.fields if f.name == "Classes")
    assert "Warrior (strength)" in classi
    p = await repo.partita(pid)
    storia = await repo.storia_carica(p.storia_id)
    assert storia.titolo == "The Door in the Shadow"
    # un server in italiano riceve la sua storia, non quella inglese
    async def italiano(guild_id):
        return "it"

    monkeypatch.setattr(i18n, "lingua_server", italiano)
    _, storia_it = await dungeon.scegli_storia(G + 1, U1, "fantasy", "", "it")
    assert storia_it.titolo == "La porta nell'ombra"
