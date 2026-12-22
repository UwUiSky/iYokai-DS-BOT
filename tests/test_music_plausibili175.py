"""
tests/test_music_plausibili175.py
=================================
Plausibili di musica (#175): siti vietati anche per playlist salvate, coda ripristinata e playlist del server.
Funzioni coperte: MUS-064
"""

from __future__ import annotations

import pytest
from types import SimpleNamespace

import cogs.music.playlist as modulo
from core.music_playlist_logic import BranoSalvato
from core.music_settings_logic import MusicSettings


def _payload(i: int, uri: str) -> dict:
    return {
        "encoded": f"QAAA{i}",
        "info": {
            "identifier": uri, "isSeekable": True, "author": "a", "length": 1000, "isStream": False, "position": 0,
            "title": f"Brano {i}", "uri": uri, "artworkUrl": None, "isrc": None, "sourceName": "http",
        },
        "pluginInfo": {}, "userData": {},
    }


def _nodo(uris):
    class _Nodo:
        identifier = "n"

        async def send(self, metodo, *, path, data=None):
            return [_payload(i, u) for i, u in enumerate(uris, start=1)]

    return _Nodo()


URIS = ["https://cdn.discordapp.com/a.mp3", "https://sito-vietato.example.org/b.mp3", "https://sub.soundcloud.com/c"]


@pytest.fixture
def sicuro(monkeypatch):
    async def _s(url):
        return True

    monkeypatch.setattr(modulo, "url_e_sicuro", _s)
    # il filtro dei link diretti non c'entra: qui contano i siti ammessi dal server
    monkeypatch.setattr("core.music_playlist_logic.link_diretto_ammesso", lambda u: True)


@pytest.mark.asyncio
async def test_playlist_salvata_con_solo_siti_conosciuti_toglie_i_link_vietati(sicuro):
    brani = [BranoSalvato(f"B{i}", None, 1, f"QAAA{i}") for i in range(1, 4)]
    lista = await modulo.decodifica_brani(_nodo(URIS), "x", brani, MusicSettings(known_sites_only=True))
    assert [t.uri for t in lista] == [URIS[0], URIS[2]]


@pytest.mark.asyncio
async def test_senza_la_regola_passano_tutti(sicuro):
    brani = [BranoSalvato(f"B{i}", None, 1, f"QAAA{i}") for i in range(1, 4)]
    lista = await modulo.decodifica_brani(_nodo(URIS), "x", brani, MusicSettings(known_sites_only=False))
    assert len(list(lista)) == 3
    lista = await modulo.decodifica_brani(_nodo(URIS), "x", brani)
    assert len(list(lista)) == 3


@pytest.mark.asyncio
async def test_se_tutti_vietati_non_resta_nulla(sicuro):
    brani = [BranoSalvato("B", None, 1, "QAAA1")]
    assert await modulo.decodifica_brani(_nodo([URIS[1]]), "x", brani, MusicSettings(known_sites_only=True)) is None


# ------------------------------------------------------------- voce 14: karaoke, un solo compito per server
import asyncio  # noqa: E402

import cogs.music.controllo as controllo_module  # noqa: E402
from core.music_lyrics_logic import Testi  # noqa: E402
from tests import test_music_controllo as tc  # noqa: E402
from tests.test_music_queue_cmds import _Interazione, _player  # noqa: E402


@pytest.mark.asyncio
async def test_due_karaoke_insieme_fanno_un_solo_compito(monkeypatch):
    monkeypatch.setattr(controllo_module, "KARAOKE_INTERVALLO", 0.01)
    player = _player([], corrente=tc._brano())
    player.position = 0
    c, _m, i = tc._prepara(player, monkeypatch)
    messaggio = tc._Messaggio()
    invii = []

    async def invia_lento(content=None, **kw):
        invii.append(content)
        await asyncio.sleep(0.1)  # il followup lento e' la finestra della corsa
        return messaggio

    i.followup.send = invia_lento
    i2 = _Interazione()
    i2.user, i2.guild = tc._Persona(2, membri=(1, 2, 3)), i.guild
    i2.user._voce = SimpleNamespace(channel=player.channel)
    i2.followup.send = invia_lento

    async def trovato(*a, **k):
        return Testi("C", "A", "x", tc._LRC)

    monkeypatch.setattr(controllo_module, "cerca_testi", trovato)
    await asyncio.gather(c.brano_karaoke.callback(c, i), c.brano_karaoke.callback(c, i2))
    karaoke_partiti = [x for x in invii if x and "♪" in x]
    assert len(karaoke_partiti) == 1, invii
    assert len(c.karaoke) == 1
    compito = c.karaoke[900]
    player.current = None
    await asyncio.wait_for(compito, 1)


# ------------------------------------------------------------- voce 15: radio, si parte prima di risolvere il resto
from cogs.music.player import MusicCog  # noqa: E402
from tests import test_main_radio_commands as tr  # noqa: E402
from tests.test_main_radio_commands import database_e_repo  # noqa: E402,F401  (fixture)
from tests.support.area import area


@pytest.mark.asyncio
async def test_radio_parte_dalla_traccia_corrente_prima_di_risolvere_le_altre(database_e_repo, monkeypatch):
    _database, repo = database_e_repo
    music_module = area("cogs.music.player")

    monkeypatch.setattr(music_module, "main_radio_repo", repo)
    for nome in ("a", "b", "c"):
        await repo.add_track(f"traccia-{nome}", 180_000, nome.upper(), 1)
    eventi: list[str] = []
    cog = MusicCog(bot=tr._BotConNodi())

    async def _risolvi(identifier, nodo=None):
        eventi.append(f"risolvi:{identifier}")
        return tr._FakeTrack(title=identifier, length=180_000)

    cog._resolve_radio_track = _risolvi
    player = tr._FakePlayer()
    originale = player.play

    async def _play(track, start=0):
        eventi.append("play")
        await originale(track, start)

    player.play = _play
    canale = tr._FakeVoiceChannel(player)
    membro = tr._FakeRealMember(voice=type("V", (), {"channel": canale})())
    interaction = tr._FakeInteraction(guild_id=100, user=membro, voice_client=None)

    await cog.nonstop_main_start.callback(cog, interaction)

    assert eventi[:2] == ["risolvi:traccia-a", "play"], eventi
    assert [t.title for t in player.queue.tracce_accodate] == ["traccia-b", "traccia-c"]
    assert player.queue.mode is not None
