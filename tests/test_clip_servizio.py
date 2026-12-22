"""
tests/test_clip_servizio.py
===========================
Clip (CL2, D159): archivio nel canale del server del bot (solo ID), tetti, destinazioni con permessi veri, inoltro e
ripiego, link fresco solo dalla CDN, rimozione, segnalazione una per persona. Oggetti fedeli di discord.py.
"""

import os
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from core import clip_logic as L
from core import clip_servizio as s
from core import web_panel_accesso
from core.repositories.clip_repo import ClipRepository
from tests.support.discord_fakes import fake_guild, fake_member, fake_message, fake_text_channel
from tests.support.spia_thread import spia_to_thread
from tests.support.video_finti import mp4_minimo

ME, ARCHIVIO, G, C = 10, 900, 500, 600
SCRIVE = discord.Permissions(view_channel=True, send_messages=True, attach_files=True, send_messages_in_threads=True)
MUTO = discord.Permissions(view_channel=True)


@pytest.fixture
def repo(clean_db, monkeypatch):
    r = ClipRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr(s, "clip_repo", r)
    monkeypatch.setattr(s, "blacklist_repo", SimpleNamespace(
        is_user_blacklisted=AsyncMock(return_value=False), is_guild_blacklisted=AsyncMock(return_value=False)))
    monkeypatch.setattr(web_panel_accesso, "policy_blocca", AsyncMock(return_value=False))
    return r


def _allegato(aid=70, url="https://cdn.discordapp.com/attachments/1/70/clip-x.mp4?ex=1&sig=2"):
    a = MagicMock()
    a.id, a.url = aid, url
    return a


def _archivio(limite=100_000_000, nuovo_id=800):
    canale = fake_text_channel(ARCHIVIO, "archivio-clip")
    canale.guild = MagicMock()
    canale.guild.filesize_limit = limite
    msg = MagicMock()
    msg.id, msg.attachments = nuovo_id, [_allegato()]
    canale.send = AsyncMock(return_value=msg)
    return canale


def _bot(*canali, guilds=()):
    bot = MagicMock()
    bot.get_channel = MagicMock(side_effect=lambda i: next((c for c in canali if c.id == i), None))
    bot.get_guild = MagicMock(side_effect=lambda i: next((g for g in guilds if g.id == i), None))
    bot.guilds = list(guilds)
    return bot


@pytest.fixture
def file_video(tmp_path):
    p = tmp_path / "v.mp4"
    p.write_bytes(mp4_minimo())
    return str(p)


async def _archivia(bot, repo, file_video, user=ME, **kw):
    return await s.archivia(bot, ARCHIVIO, user, file_video, 112, "mp4", kw.get("titolo", "Ace"), "Valorant", 30)


async def test_archivia_salva_solo_gli_id_e_non_pinga(repo, file_video):
    canale = _archivio()
    riga = await _archivia(_bot(canale), repo, file_video)
    assert (riga["channel_id"], riga["message_id"], riga["attachment_id"]) == (ARCHIVIO, 800, 70)
    assert L.codice_valido(riga["codice"]) and riga["filename"] == f"clip-{riga['codice']}.mp4"
    kw = canale.send.call_args.kwargs
    assert kw["allowed_mentions"].everyone is False and kw["allowed_mentions"].users is False
    assert kw["file"].filename == riga["filename"]
    kw["file"].close()


async def test_archivio_spento_o_sparito(repo, file_video):
    with pytest.raises(s.ErroreClip) as e:
        await s.archivia(_bot(), 0, ME, file_video, 112, "mp4", "t", "", 0)
    assert e.value.codice == s.ARCHIVIO_SPENTO
    with pytest.raises(s.ErroreClip) as e:
        await s.archivia(_bot(), ARCHIVIO, ME, file_video, 112, "mp4", "t", "", 0)
    assert e.value.codice == s.ARCHIVIO_NON_RAGGIUNGIBILE


async def test_limite_del_server_meno_boost(repo, file_video):
    with pytest.raises(s.ErroreClip) as e:
        await _archivia(_bot(_archivio(limite=50)), repo, file_video)
    assert e.value.codice == L.ERR_TROPPO_GRANDE


async def test_limite_al_giorno_per_persona(repo, file_video):
    bot = _bot(_archivio())
    for i in range(L.LIMITE_UTENTE_GIORNO):
        await repo.crea(codice=f"{i:010d}", user_id=ME, titolo="t", gioco="", durata_s=0, dimensione=1, tipo="mp4",
                        channel_id=1, message_id=i, attachment_id=i, filename="f")
    with pytest.raises(s.ErroreClip) as e:
        await _archivia(bot, repo, file_video)
    assert e.value.codice == L.ERR_LIMITE_GIORNO


async def test_discord_rifiuta_per_la_dimensione(repo, file_video):
    canale = _archivio()
    canale.send = AsyncMock(side_effect=discord.HTTPException(MagicMock(status=413), "troppo grande"))
    with pytest.raises(s.ErroreClip) as e:
        await _archivia(_bot(canale), repo, file_video)
    assert e.value.codice == L.ERR_TROPPO_GRANDE and await repo.conta_utente(ME) == 0


# ------------------------------------------------------------------ destinazioni e condivisione
def _mondo(utente_puo=True, bot_puo=True):
    me_bot = fake_member(999, "bot", bot=True)
    utente = fake_member(ME, "ann")
    guild = fake_guild(G, "Casa", me=me_bot)
    canale = fake_text_channel(C, "clip")
    canale.position = 1
    canale.permissions_for = MagicMock(side_effect=lambda chi: (SCRIVE if (utente_puo if chi is utente else bot_puo) else MUTO))
    arch = fake_text_channel(ARCHIVIO, "archivio")
    arch.position = 0
    arch.permissions_for = MagicMock(return_value=SCRIVE)
    guild.text_channels = [arch, canale]
    guild.get_member = MagicMock(side_effect=lambda u: utente if u == ME else None)
    guild.get_channel_or_thread = MagicMock(side_effect=lambda i: {C: canale, ARCHIVIO: arch}.get(i))
    return guild, canale, utente


async def test_destinazioni_solo_dove_scrivi_tu_e_il_bot(repo):
    guild, canale, _ = _mondo()
    assert await s.destinazioni(_bot(guilds=[guild]), ME, ARCHIVIO) == [
        {"id": str(G), "nome": "Casa", "canali": [{"id": str(C), "nome": "clip"}]}]  # mai il canale d'archivio
    for senza in ({"utente_puo": False}, {"bot_puo": False}):
        guild2, _, _ = _mondo(**senza)
        assert await s.destinazioni(_bot(guilds=[guild2]), ME, ARCHIVIO) == []


async def test_destinazioni_politica_e_blacklist_chiudono_il_server(repo, monkeypatch):
    guild, _, _ = _mondo()
    monkeypatch.setattr(web_panel_accesso, "policy_blocca", AsyncMock(return_value=True))
    assert await s.destinazioni(_bot(guilds=[guild]), ME, ARCHIVIO) == []
    monkeypatch.setattr(web_panel_accesso, "policy_blocca", AsyncMock(return_value=False))
    s.blacklist_repo.is_guild_blacklisted.return_value = True
    assert await s.destinazioni(_bot(guilds=[guild]), ME, ARCHIVIO) == []


async def _clip_salvata(repo):
    return await repo.crea(codice="abcdefghjk", user_id=ME, titolo="Ace", gioco="", durata_s=1, dimensione=1, tipo="mp4",
                           channel_id=ARCHIVIO, message_id=800, attachment_id=70, filename="clip-abcdefghjk.mp4")


def _sorgente():
    sorg = fake_message(800)
    sorg.attachments = [_allegato()]
    inoltrato = MagicMock()
    inoltrato.id, inoltrato.jump_url = 801, "https://discord.com/channels/500/600/801"
    sorg.forward = AsyncMock(return_value=inoltrato)
    return sorg, inoltrato


async def test_condivide_con_inoltro_e_bottone_sotto(repo):
    guild, canale, _ = _mondo()
    arch = fake_text_channel(ARCHIVIO)
    sorg, inoltrato = _sorgente()
    arch.fetch_message = AsyncMock(return_value=sorg)
    canale.send = AsyncMock(return_value=MagicMock(id=802, jump_url="https://discord.com/channels/500/600/802"))
    clip = await _clip_salvata(repo)
    esito = await s.condividi(_bot(arch, guilds=[guild]), clip, ME, G, C, archivio_id=ARCHIVIO, didascalia="Ace", vista="V")
    sorg.forward.assert_awaited_once_with(canale)
    kw = canale.send.call_args.kwargs
    assert kw["reference"] is inoltrato and kw["view"] == "V" and kw["allowed_mentions"].everyone is False
    assert "cdn.discordapp" not in str(canale.send.call_args)  # mai il link CDN grezzo
    assert esito["link"].endswith("/802")
    assert [r["message_id"] for r in await repo.condivisioni(clip["id"])] == [801, 802]


async def test_se_l_inoltro_non_si_puo_si_ripubblica_il_file(repo):
    guild, canale, _ = _mondo()
    arch = fake_text_channel(ARCHIVIO)
    sorg, _ = _sorgente()
    sorg.forward = AsyncMock(side_effect=discord.HTTPException(MagicMock(status=400), "no"))
    arch.fetch_message = AsyncMock(return_value=sorg)
    canale.send = AsyncMock(return_value=MagicMock(id=803, jump_url="u"))
    visti = []

    async def scarica(url, percorso, massimo):
        visti.append((url, percorso))
        open(percorso, "wb").write(mp4_minimo())

    clip = await _clip_salvata(repo)
    await s.condividi(_bot(arch, guilds=[guild]), clip, ME, G, C, archivio_id=ARCHIVIO, didascalia="Ace", vista="V", scarica=scarica)
    kw = canale.send.call_args.kwargs
    assert kw["file"].filename == clip["filename"] and kw["view"] == "V"
    kw["file"].close()
    assert [r["message_id"] for r in await repo.condivisioni(clip["id"])] == [803]
    assert len(visti) == 1 and not os.path.exists(visti[0][1])  # il file temporaneo è già tolto


async def test_condividere_senza_permessi_veri_e_rifiutato(repo, monkeypatch):
    clip = await _clip_salvata(repo)
    arch = fake_text_channel(ARCHIVIO)
    arch.fetch_message = AsyncMock(return_value=_sorgente()[0])
    for senza, atteso in (({"utente_puo": False}, s.NESSUN_PERMESSO), ({"bot_puo": False}, s.BOT_SENZA_PERMESSI)):
        guild, canale, _ = _mondo(**senza)
        canale.send = AsyncMock()
        with pytest.raises(s.ErroreClip) as e:
            await s.condividi(_bot(arch, guilds=[guild]), clip, ME, G, C, archivio_id=ARCHIVIO, didascalia="x")
        assert e.value.codice == atteso and not canale.send.called
    guild, _, _ = _mondo()
    with pytest.raises(s.ErroreClip) as e:  # il canale d'archivio non è una destinazione
        await s.condividi(_bot(arch, guilds=[guild]), clip, ME, G, ARCHIVIO, archivio_id=ARCHIVIO, didascalia="x")
    assert e.value.codice == s.CANALE_SCONOSCIUTO
    with pytest.raises(s.ErroreClip) as e:
        await s.condividi(_bot(arch, guilds=[guild]), clip, ME, 1234, C, archivio_id=ARCHIVIO, didascalia="x")
    assert e.value.codice == s.SERVER_SCONOSCIUTO
    monkeypatch.setattr(web_panel_accesso, "policy_blocca", AsyncMock(return_value=True))
    with pytest.raises(s.ErroreClip) as e:
        await s.condividi(_bot(arch, guilds=[guild]), clip, ME, G, C, archivio_id=ARCHIVIO, didascalia="x")
    assert e.value.codice == s.POLITICA


# ------------------------------------------------------------------ link fresco, rimozione, segnalazioni
async def test_link_fresco_letto_dal_messaggio_e_solo_della_cdn(repo):
    arch = fake_text_channel(ARCHIVIO)
    clip = await _clip_salvata(repo)
    msg = MagicMock()
    msg.attachments = [_allegato(1, "https://cdn.discordapp.com/x"), _allegato(70, "https://cdn.discordapp.com/attachments/1/70/f.mp4?sig=new")]
    arch.fetch_message = AsyncMock(return_value=msg)
    assert await s.link_fresco(_bot(arch), clip) == "https://cdn.discordapp.com/attachments/1/70/f.mp4?sig=new"
    msg.attachments = [_allegato(70, "https://evil.example/f.mp4")]
    assert await s.link_fresco(_bot(arch), clip) is None
    msg.attachments = [_allegato(70, "http://cdn.discordapp.com/f.mp4")]
    assert await s.link_fresco(_bot(arch), clip) is None
    arch.fetch_message = AsyncMock(side_effect=discord.NotFound(MagicMock(status=404), "x"))
    assert await s.link_fresco(_bot(arch), clip) is None


async def test_rimuovi_toglie_archivio_condivisioni_e_riga(repo):
    arch = fake_text_channel(ARCHIVIO)
    msg = MagicMock()
    msg.delete = AsyncMock()
    arch.fetch_message = AsyncMock(return_value=msg)
    server_canale = fake_text_channel(C)
    parziale = MagicMock()
    parziale.delete = AsyncMock(side_effect=discord.NotFound(MagicMock(status=404), "gia"))
    server_canale.get_partial_message = MagicMock(return_value=parziale)
    clip = await _clip_salvata(repo)
    await repo.aggiungi_condivisione(clip["id"], G, C, 801)
    assert await s.rimuovi(_bot(arch, server_canale), clip) is True
    msg.delete.assert_awaited_once()
    parziale.delete.assert_awaited_once()
    assert await repo.per_codice(clip["codice"]) is None


async def test_rimozione_rifiutata_da_discord_lascia_la_riga(repo):
    arch = fake_text_channel(ARCHIVIO)
    msg = MagicMock()
    msg.delete = AsyncMock(side_effect=discord.Forbidden(MagicMock(status=403), "no"))
    arch.fetch_message = AsyncMock(return_value=msg)
    clip = await _clip_salvata(repo)
    assert await s.rimuovi(_bot(arch), clip) is False and await repo.per_codice(clip["codice"]) is not None


async def test_segnalazione_e_clip_sparita(repo):
    clip = await _clip_salvata(repo)
    assert await s.segnala_qualita(clip["id"], 1) == (True, 1)
    assert await s.segnala_qualita(clip["id"], 1) == (False, 1)
    assert await s.segnala_qualita(99999, 1) is None


async def test_lo_scaricamento_scrive_il_file_solo_in_un_thread(tmp_path, monkeypatch):
    """#150: aprire, scrivere e chiudere il video (fino a centinaia di MB) non fermano il ciclo degli eventi."""
    from aiohttp import web
    from aiohttp.test_utils import TestServer

    video = b"v" * 200_000

    async def gestore(_request):
        return web.Response(body=video)

    app = web.Application()
    app.router.add_get("/clip.mp4", gestore)
    monkeypatch.setattr(s, "link_cdn_valido", lambda _url: True)  # solo per il server di prova
    percorso = tmp_path / "clip.mp4"
    async with TestServer(app) as server:
        url = f"http://127.0.0.1:{server.port}/clip.mp4"
        nomi = spia_to_thread(monkeypatch)
        await s._scarica_in_file(url, str(percorso), len(video))
        assert percorso.read_bytes() == video
        assert {"open", "write", "close"} <= set(nomi)
        with pytest.raises(s.ErroreClip) as e:
            await s._scarica_in_file(url, str(tmp_path / "grande.mp4"), len(video) - 1)
    assert e.value.codice == L.ERR_TROPPO_GRANDE
