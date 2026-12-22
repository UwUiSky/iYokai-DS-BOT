"""
tests/test_desktop_clip_api.py
==============================
Clip (CL2, D159, #108): le rotte `/api/desktop/clip…` (ambito base): caricamento a pezzi con tipo controllato dai byte,
dimensione, tetti, un solo caricamento alla volta, file temporaneo sempre tolto; elenco, condivisione e rimozione solo delle
proprie clip, errori con codici.
"""

import asyncio
import glob
import os
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import aiohttp
import discord
import pytest

import core.desktop_api as api
from core import clip_connettori
from core import clip_logic as L
from core import clip_servizio as servizio
from core.allegati_cancello import cancello
from core import desktop_clip
from core.repositories.clip_repo import ClipRepository
from tests.support.discord_fakes import fake_text_channel
from tests.support.video_finti import mp4_minimo, scatola
from tests.test_desktop_api import ME, _auth, mondo  # noqa: F401 - `mondo` è una fixture

ARCH = 900
MP4 = mp4_minimo() + scatola(b"free", b"\x00" * 3000)


@pytest.fixture
def clip(mondo, monkeypatch):
    repo = ClipRepository(pool_provider=lambda: mondo.repo._pool)
    monkeypatch.setattr(servizio, "clip_repo", repo)
    monkeypatch.setattr(api, "clip_repo", repo)
    monkeypatch.setattr(clip_connettori, "clip_repo", repo)
    monkeypatch.setattr(servizio, "config_bot", SimpleNamespace(CLIP_ARCHIVIO_CHANNEL_ID=ARCH))
    arch = fake_text_channel(ARCH)
    arch.guild = MagicMock()
    arch.guild.filesize_limit = 100_000_000
    visti = []

    async def invia(testo, file=None, allowed_mentions=None):
        visti.append((testo, file.fp.name, os.path.exists(file.fp.name)))
        file.close()
        msg = MagicMock()
        msg.id, msg.attachments = 800 + len(visti), [MagicMock(id=70 + len(visti))]
        return msg

    arch.send = AsyncMock(side_effect=invia)
    mondo.bot.get_channel = MagicMock(side_effect=lambda i: arch if i == ARCH else None)
    return SimpleNamespace(repo=repo, arch=arch, visti=visti, m=mondo)


def _corpo(video=MP4, titolo="Ace al 5", gioco="Valorant", durata="42", extra=None, tipo="video/mp4"):
    f = aiohttp.FormData()
    f.add_field("titolo", titolo)
    f.add_field("gioco", gioco)
    f.add_field("durata", durata)
    if extra:
        f.add_field(*extra)
    f.add_field("clip", video, filename="qualunque.exe", content_type=tipo)
    return f


def _temporanei():
    return glob.glob(os.path.join(tempfile.gettempdir(), "iyokai-clip-*"))


async def _carica(c, **kw):
    return await c.m.client.post("/api/desktop/clip", headers=_auth(c.m), data=_corpo(**kw))


async def test_caricamento_ok_archivia_e_toglie_il_file(clip):
    prima = set(_temporanei())
    r = await _carica(clip)
    dati = await r.json()
    assert r.status == 201 and L.codice_valido(dati["codice"]) and dati["titolo"] == "Ace al 5" and dati["durata"] == 42
    assert dati["link"] == f"https://pannello.test/clip/{dati['codice']}" and dati["tipo"] == "mp4"
    testo, percorso, esisteva = clip.visti[0]
    assert esisteva and "<@10>" in testo and not os.path.exists(percorso)  # il file c'era durante il caricamento, ora no
    assert set(_temporanei()) == prima
    riga = await clip.repo.per_codice(dati["codice"])
    assert riga["user_id"] == ME and riga["filename"] == f"clip-{dati['codice']}.mp4"  # il nome del programma non conta


async def test_il_tipo_si_legge_dai_byte_non_dal_nome(clip):
    prima = set(_temporanei())
    r = await _carica(clip, video=b"MZ" + b"\x00" * 3000, tipo="video/mp4")
    assert r.status == 415 and (await r.json())["errore"] == "tipo_non_valido"
    assert not clip.visti and set(_temporanei()) == prima
    r = await _carica(clip, video=b"\x00\x00\x00\x20ftyp")  # troppo corto per dirlo, ma comincia come un mp4 troncato
    assert r.status == 415


async def test_troppo_grande_per_il_server_a_pezzi_e_con_intestazione(clip):
    prima = set(_temporanei())
    clip.arch.guild.filesize_limit = 1000
    r = await _carica(clip)  # 3 KB di video su un limite di 1 KB: si ferma durante la lettura
    assert r.status == 413 and not clip.visti and set(_temporanei()) == prima
    clip.arch.guild.filesize_limit = 10
    r = await _carica(clip, video=MP4 + b"\x00" * 70_000)  # dichiara già più del massimo: rifiutata prima di leggere
    assert r.status == 413


async def test_tetto_al_giorno_prima_di_leggere(clip):
    for i in range(L.LIMITE_UTENTE_GIORNO):
        await clip.repo.crea(codice=f"{i:010d}", user_id=ME, titolo="t", gioco="", durata_s=0, dimensione=1, tipo="mp4",
                             channel_id=1, message_id=i, attachment_id=i, filename="f")
    r = await _carica(clip)
    assert r.status == 429 and (await r.json())["errore"] == "clip_limite" and not clip.visti


async def test_archivio_spento(clip, monkeypatch):
    monkeypatch.setattr(servizio, "config_bot", SimpleNamespace(CLIP_ARCHIVIO_CHANNEL_ID=0))
    r = await _carica(clip)
    assert r.status == 503 and (await r.json())["errore"] == "clip_spenta"
    r = await clip.m.client.get("/api/desktop/clip", headers=_auth(clip.m))
    assert (await r.json())["attiva"] is False


async def test_richieste_storte_400(clip):
    prima = set(_temporanei())
    r = await clip.m.client.post("/api/desktop/clip", headers=_auth(clip.m), json={"titolo": "x"})
    assert r.status == 400 and (await r.json())["errore"] == "richiesta_non_valida"
    assert (await _carica(clip, titolo="   ")).status == 400  # niente titolo
    assert (await _carica(clip, extra=("altro", "x"))).status == 400  # campo che non esiste
    f = aiohttp.FormData()
    f.add_field("titolo", "solo testo")
    r = await clip.m.client.post("/api/desktop/clip", headers=_auth(clip.m), data=f)
    assert r.status == 400 and set(_temporanei()) == prima


async def test_un_solo_caricamento_alla_volta_a_persona(clip):
    via, fermo = asyncio.Event(), asyncio.Event()
    originale = clip.arch.send.side_effect

    async def lenta(*a, **k):
        via.set()
        await fermo.wait()
        return await originale(*a, **k)

    clip.arch.send.side_effect = lenta
    primo = asyncio.ensure_future(_carica(clip))
    await via.wait()
    r = await _carica(clip)
    assert r.status == 429 and (await r.json())["errore"] == "caricamento_in_corso"
    fermo.set()
    assert (await primo).status == 201


async def _lento(clip, pausa, *, pezzi=50):
    """Un caricamento vero che manda l'inizio del video e poi un byte ogni `pausa` secondi (W2)."""
    corpo = _corpo()()
    dati = bytearray()

    class _Raccogli:
        async def write(self, pezzo):
            dati.extend(pezzo)

    await corpo.write(_Raccogli())
    taglio = dati.index(b"ftypisom") + 300

    async def flusso():
        yield bytes(dati[:taglio])
        for _ in range(3):  # il lettore multipart resta un pezzo indietro: qualche pezzo subito lo porta dentro il video
            await asyncio.sleep(0.05)
            yield b"\x00" * 100
        for _ in range(pezzi):
            await asyncio.sleep(pausa)
            yield b"\x00" * 100

    intestazioni = {**_auth(clip.m), "Content-Type": corpo.content_type, "Content-Length": str(len(dati))}
    return await clip.m.client.post("/api/desktop/clip", headers=intestazioni, data=flusso())


async def test_un_caricamento_fermo_non_occupa_il_cancello_e_scade(clip, monkeypatch):
    monkeypatch.setattr(desktop_clip, "ATTESA_PEZZO_S", 1.0)
    prima = set(_temporanei())
    richiesta = asyncio.ensure_future(_lento(clip, 3, pezzi=2))
    await asyncio.sleep(0.7)
    assert cancello.in_attesa == 0 and set(_temporanei()) != prima  # sta ricevendo, senza posto del cancello
    r = await asyncio.wait_for(richiesta, 10)
    assert r.status == 408 and (await r.json())["errore"] == "caricamento_lento"
    assert set(_temporanei()) == prima and not clip.visti


@pytest.mark.parametrize("nome,valore", [("VELOCITA_MINIMA", 10_000_000), ("TEMPO_MASSIMO_S", 0.8)])
async def test_un_caricamento_a_gocce_viene_chiuso(clip, monkeypatch, nome, valore):
    monkeypatch.setattr(desktop_clip, "GRAZIA_S", 0.5)
    monkeypatch.setattr(desktop_clip, nome, valore)
    prima = set(_temporanei())
    r = await asyncio.wait_for(_lento(clip, 0.1), 15)
    assert r.status == 408 and set(_temporanei()) == prima


async def _mia(clip, user=ME, codice="abcdefghjk"):
    return await clip.repo.crea(codice=codice, user_id=user, titolo="Ace", gioco="G", durata_s=3, dimensione=9, tipo="mp4",
                                channel_id=ARCH, message_id=1, attachment_id=2, filename="f")


async def test_elenco_solo_le_proprie_con_le_segnalazioni(clip):
    mia, altra = await _mia(clip), await _mia(clip, user=77, codice="bbbbbbbbbb")
    await clip.repo.segnala_qualita(mia["id"], 5)
    dati = await (await clip.m.client.get("/api/desktop/clip", headers=_auth(clip.m))).json()
    assert [(c["codice"], c["segnalazioni"]) for c in dati["clip"]] == [("abcdefghjk", 1)]
    assert dati["attiva"] is True and dati["massimo"] == L.MAX_BYTE


async def test_condividi_passa_dal_servizio_con_bottone_e_didascalia(clip, monkeypatch):
    await _mia(clip)
    visto = {}

    async def finto(bot, riga, utente, server, canale, **kw):
        visto.update(server=server, canale=canale, **kw)
        return {"link": "https://discord.com/channels/500/600/1"}

    monkeypatch.setattr(api.clip, "condividi", finto)
    r = await clip.m.client.post("/api/desktop/clip/abcdefghjk/condividi", headers=_auth(clip.m), json={"server": "500", "canale": 600})
    dati = await r.json()
    assert r.status == 200 and dati["esito"] == "ok" and dati["link"].endswith("/1")
    assert (visto["server"], visto["canale"], visto["archivio_id"]) == (500, 600, ARCH)
    assert "https://pannello.test/clip/abcdefghjk" in visto["didascalia"] and visto["vista"] is not None


@pytest.mark.parametrize("codice,stato,parola", [(servizio.NESSUN_PERMESSO, 403, "permesso_negato"), (servizio.POLITICA, 403, "permesso_negato"),
                                                 (servizio.BLOCCATO, 403, "permesso_negato"), (servizio.CANALE_SCONOSCIUTO, 404, servizio.CANALE_SCONOSCIUTO),
                                                 (servizio.BOT_SENZA_PERMESSI, 403, servizio.BOT_SENZA_PERMESSI)])
async def test_condividi_errori_del_servizio(clip, monkeypatch, codice, stato, parola):
    await _mia(clip)
    monkeypatch.setattr(api.clip, "condividi", AsyncMock(side_effect=servizio.ErroreClip(codice)))
    r = await clip.m.client.post("/api/desktop/clip/abcdefghjk/condividi", headers=_auth(clip.m), json={"server": "500", "canale": "600"})
    assert r.status == stato and (await r.json())["errore"] == parola


async def test_condividi_dati_storti_e_clip_altrui(clip, monkeypatch):
    await _mia(clip)
    await _mia(clip, user=77, codice="bbbbbbbbbb")
    monkeypatch.setattr(api.clip, "condividi", AsyncMock())
    u = "/api/desktop/clip/abcdefghjk/condividi"
    for corpo in ({}, {"server": "x", "canale": 1}, {"server": 500}, {"server": True, "canale": 2}, {"server": -5, "canale": 2}):
        assert (await clip.m.client.post(u, headers=_auth(clip.m), json=corpo)).status == 400, corpo
    r = await clip.m.client.post("/api/desktop/clip/bbbbbbbbbb/condividi", headers=_auth(clip.m), json={"server": 500, "canale": 600})
    assert r.status == 404  # di un'altra persona: come se non ci fosse
    r = await clip.m.client.post("/api/desktop/clip/zzz/condividi", headers=_auth(clip.m), json={"server": 500, "canale": 600})
    assert r.status == 404 and not api.clip.condividi.called


async def test_rimozione_solo_della_propria(clip, monkeypatch):
    await _mia(clip)
    await _mia(clip, user=77, codice="bbbbbbbbbb")
    rimuovi = AsyncMock(return_value=True)
    monkeypatch.setattr(api.clip, "rimuovi", rimuovi)
    assert (await clip.m.client.delete("/api/desktop/clip/bbbbbbbbbb", headers=_auth(clip.m))).status == 404
    assert (await clip.m.client.delete("/api/desktop/clip/abcdefghjk", headers=_auth(clip.m))).status == 200
    rimuovi.assert_awaited_once()
    rimuovi.return_value = False
    r = await clip.m.client.delete("/api/desktop/clip/abcdefghjk", headers=_auth(clip.m))
    assert r.status == 502 and (await r.json())["errore"] == "non_rimossa"


async def test_destinazioni(clip, monkeypatch):
    monkeypatch.setattr(api.clip, "destinazioni", AsyncMock(return_value=[{"id": "500", "nome": "Casa", "canali": []}]))
    r = await clip.m.client.get("/api/desktop/clip/destinazioni", headers=_auth(clip.m))
    assert (await r.json())["server"][0]["nome"] == "Casa"
    api.clip.destinazioni.assert_awaited_once_with(clip.m.bot, ME, ARCH)


async def test_social_tutti_spenti_e_scollega(clip):
    dati = await (await clip.m.client.get("/api/desktop/clip/social", headers=_auth(clip.m))).json()
    assert {s["piattaforma"]: s["stato"] for s in dati["social"]} == {
        "youtube": "in_attesa_approvazione", "instagram": "in_attesa_approvazione", "tiktok": "in_attesa_approvazione",
        "x": "in_attesa_approvazione", "twitch": "non_possibile", "kick": "non_possibile"}
    await clip.repo.salva_connettore(ME, "youtube", "v2.x.y")
    assert (await clip.m.client.delete("/api/desktop/clip/social/youtube", headers=_auth(clip.m))).status == 200
    assert (await clip.m.client.delete("/api/desktop/clip/social/youtube", headers=_auth(clip.m))).status == 404
    assert (await clip.m.client.delete("/api/desktop/clip/social/inventata", headers=_auth(clip.m))).status == 404
