"""
tests/test_clip_bottone.py
==========================
Clip (CL2, D159): il bottone «Qualità troppo bassa» conta una persona una volta, risponde in privato con i consigli,
e funziona dopo il riavvio (DynamicItem registrato dal cog).
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from core import clip_bottone as b
from core import clip_servizio as s
from core.repositories.clip_repo import ClipRepository


@pytest.fixture
def repo(clean_db, monkeypatch):
    r = ClipRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr(s, "clip_repo", r)
    monkeypatch.setattr(b, "_utente_o_server_in_blacklist", AsyncMock(return_value=False))
    monkeypatch.setattr(b, "lingua_interazione", AsyncMock(return_value="it"))
    return r


def _interazione(user=7):
    i = MagicMock()
    i.user = SimpleNamespace(id=user)
    i.response.send_message = AsyncMock()
    return i


async def test_prima_segnalazione_poi_gia_segnalata_poi_clip_sparita(repo):
    clip = await repo.crea(codice="abcdefghjk", user_id=1, titolo="t", gioco="", durata_s=0, dimensione=1, tipo="mp4",
                           channel_id=1, message_id=1, attachment_id=1, filename="f")
    bottone = b.BottoneQualita(clip["id"])
    i = _interazione()
    await bottone.callback(i)
    testo = i.response.send_message.call_args.args[0]
    assert i.response.send_message.call_args.kwargs["ephemeral"] is True
    assert "(segnalazioni: 1)" in testo and "30 invece di 60" in testo and "YouTube" in testo
    i = _interazione()
    await bottone.callback(i)
    assert "già segnalato" in i.response.send_message.call_args.args[0]
    await repo.elimina(clip["id"])
    i = _interazione(8)
    await bottone.callback(i)
    assert "non c'è più" in i.response.send_message.call_args.args[0]


async def test_il_bottone_si_ricostruisce_dal_custom_id():
    m = b.BottoneQualita.__discord_ui_compiled_template__.fullmatch("clip:q:123")
    assert (await b.BottoneQualita.from_custom_id(None, None, m)).clip_id == 123


async def test_cog_registra_il_bottone_persistente():
    from cogs.utility.clip import ClipCog

    bot = MagicMock()
    await ClipCog(bot).cog_load()
    bot.add_dynamic_items.assert_called_once_with(b.BottoneQualita)


def test_didascalia_con_e_senza_gioco():
    clip = {"titolo": "Ace", "gioco": "Valorant"}
    assert b.didascalia(clip, "Ann", "https://x/clip/a", "it") == "Clip: **Ace** (Valorant) - di Ann\nhttps://x/clip/a"
    assert b.didascalia({"titolo": "Ace", "gioco": ""}, "Ann", "", "en-US") == "Clip: **Ace** - by Ann"
