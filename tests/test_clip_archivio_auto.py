"""
tests/test_clip_archivio_auto.py
================================
Il canale «archivio clip» lo trova o lo crea il bot (AU, D161): ritrova quello salvato, non ne crea due,
il .env vince, permessi giusti, nessun errore se manca il permesso o il server.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from core import clip_servizio as s
from core.repositories.clip_repo import ClipRepository

GUILD_ID = 777


@pytest.fixture
def mondo(db_pool, clean_db, monkeypatch):
    repo = ClipRepository(pool_provider=lambda: db_pool)
    monkeypatch.setattr(s, "clip_repo", repo)
    monkeypatch.setattr(s, "config_bot", SimpleNamespace(CLIP_ARCHIVIO_CHANNEL_ID=0, MAIN_GUILD_ID=GUILD_ID, DATABASE_URL=""))
    monkeypatch.setattr(s, "_creato_dal_bot", 0)
    return repo


def _server(manage=True, esistenti=()):
    g = MagicMock(spec=discord.Guild)
    g.default_role = MagicMock(name="everyone")
    g.me = MagicMock()
    g.me.guild_permissions.manage_channels = manage
    canali = {c.id: c for c in esistenti}
    g.get_channel = lambda i: canali.get(i)
    nuovo = MagicMock(spec=discord.TextChannel)
    nuovo.id = 4242
    g.create_text_channel = AsyncMock(return_value=nuovo)
    return g


def _bot(guild):
    return SimpleNamespace(get_guild=lambda i: guild if i == GUILD_ID else None)


async def test_crea_e_salva(mondo):
    g = _server()
    assert await s.prepara_archivio(_bot(g)) == 4242
    assert s.id_archivio() == 4242
    assert await mondo.valore_bot(s.CHIAVE_ARCHIVIO) == "4242"
    nome = g.create_text_channel.call_args.args[0]
    ow = g.create_text_channel.call_args.kwargs["overwrites"]
    assert nome == "archivio-clip"
    assert ow[g.default_role].view_channel is False
    mio = ow[g.me]
    assert mio.view_channel and mio.send_messages and mio.attach_files and mio.read_message_history


async def test_ritrova_il_salvato_e_non_ne_crea_due(mondo):
    esistente = MagicMock(spec=discord.TextChannel)
    esistente.id = 4242
    await mondo.salva_valore_bot(s.CHIAVE_ARCHIVIO, "4242")
    g = _server(esistenti=[esistente])
    assert await s.prepara_archivio(_bot(g)) == 4242
    g.create_text_channel.assert_not_called()


async def test_canale_cancellato_se_ne_crea_uno_nuovo(mondo):
    await mondo.salva_valore_bot(s.CHIAVE_ARCHIVIO, "999")
    g = _server()
    assert await s.prepara_archivio(_bot(g)) == 4242
    assert await mondo.valore_bot(s.CHIAVE_ARCHIVIO) == "4242"


async def test_il_env_vince(mondo, monkeypatch):
    monkeypatch.setattr(s, "config_bot", SimpleNamespace(CLIP_ARCHIVIO_CHANNEL_ID=55, MAIN_GUILD_ID=GUILD_ID))
    g = _server()
    assert await s.prepara_archivio(_bot(g)) == 55
    assert s.id_archivio() == 55
    g.create_text_channel.assert_not_called()


async def test_senza_permesso_resta_spento(mondo):
    g = _server(manage=False)
    assert await s.prepara_archivio(_bot(g)) == 0
    assert s.id_archivio() == 0
    g.create_text_channel.assert_not_called()


async def test_server_non_raggiungibile(mondo):
    assert await s.prepara_archivio(_bot(None)) == 0


async def test_errore_di_discord_non_esce(mondo):
    g = _server()
    g.create_text_channel.side_effect = discord.Forbidden(MagicMock(status=403), "no")
    assert await s.prepara_archivio(_bot(g)) == 0


async def test_chi_non_e_leader_legge_il_canale_salvato_senza_crearlo(monkeypatch):
    """Un processo seguace non crea il canale: prende l'ID che il leader ha salvato nel database."""
    valori = iter([None, "123456789012345678"])

    async def valore_bot(_chiave):
        return next(valori)

    monkeypatch.setattr(s, "config_bot", SimpleNamespace(CLIP_ARCHIVIO_CHANNEL_ID=0, MAIN_GUILD_ID=GUILD_ID, DATABASE_URL=""))
    monkeypatch.setattr(s.clip_repo, "valore_bot", valore_bot)
    monkeypatch.setattr(servizio, "_creato_dal_bot", 0)
    await s._leggi_archivio_salvato(tentativi=3, attesa=0)
    assert s.id_archivio() == 123456789012345678
