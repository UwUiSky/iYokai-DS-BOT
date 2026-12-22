"""
tests/test_automod_file_pericolosi.py
=====================================
B3: ogni allegato (anche inoltrato, oltre il quarto, sopra il tetto) si giudica dal nome e dai primi byte; il file
trappola si toglie, ciò che non si è potuto analizzare si dice allo staff.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from tests.support.area import area
automod_module = area("cogs.automod.automod")
from cogs.automod.automod import AutomodCog
from core import automod_file_logic as logica
from core import automod_file_service as servizio
from core.automod_advanced_logic import AutomodAdvancedConfig, VIOLATION_FILE_PERICOLOSI
from core.repositories.automod_advanced_repo import _default_settings, _from_json, _to_json
from tests.test_automod_advanced_behavior import (  # noqa: F401
    GUILD_ID,
    _FakeGuild,
    _FakeMember,
    _FakeMessage,
    _FakeTextChannel,
    _salva_config,
    contesto,
)

PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 40


@pytest.fixture(autouse=True)
def _conti_puliti():
    servizio.azzera()
    yield
    servizio.azzera()


def _file(nome, dati=PNG, size=None):
    return SimpleNamespace(filename=nome, size=len(dati) if size is None else size, read=AsyncMock(return_value=dati))


@pytest.mark.parametrize("nome", [
    "foto.png.exe", "foto\u202egnp.scr", "foto.png.lnk", "foto.jpg.html", "a.exe.", "a.e\u200bxe", "a.\uff45\uff58\uff45",
    "pagina.htm", "x.PS1",
])
def test_nomi_pericolosi(nome):
    assert logica.motivo_nome(nome)


@pytest.mark.parametrize("nome", ["foto.png", "archivio.zip", "note.txt", "logo.svg", "senza", "documento.pdf"])
def test_nomi_innocui(nome):
    assert logica.motivo_nome(nome) is None


@pytest.mark.parametrize("nome,dati,atteso", [
    ("foto.png", b"MZ\x90\x00" + b"\0" * 20, "eseguibile"),
    ("dati.bin", b"\x7fELF" + b"\0" * 20, "eseguibile"),
    ("foto.jpg", b"<!DOCTYPE html><html></html>", "pagina_attiva"),
    ("foto.png", b"PK\x03\x04" + b"\0" * 30, "archivio_travestito"),
    ("logo.svg", b'<svg xmlns="x" onload="alert(1)"></svg>', "svg_attivo"),
    ("logo.svg", b'<svg xmlns="x"><rect/></svg>', None),
    ("vero.zip", b"PK\x03\x04" + b"\0" * 30, None),
    ("foto.png", PNG, None),
    ("modello.psd", b"8BPS\x00\x01" + b"\0" * 30, None),
])
def test_primi_byte(nome, dati, atteso):
    assert logica.motivo_byte(dati, nome) == atteso


def test_link_al_cdn():
    testo = "[x](https://cdn.discordapp.com/attachments/1/2/foto.png.exe?ex=1) https://media.discordapp.net/a/b.zip"
    assert logica.nomi_dai_link(testo) == ("foto.png.exe", "b.zip")
    assert logica.nomi_dai_link("https://esempio.example/a.exe") == ()


def test_acceso_di_base_senza_cambiare_chi_aveva_un_elenco():
    assert AutomodAdvancedConfig().file_pericolosi
    assert _from_json(1, "{}").config.file_pericolosi
    assert _from_json(1, '{"estensioni_vietate": []}').config.file_pericolosi
    assert not _from_json(1, '{"estensioni_vietate": ["pdf"]}').config.file_pericolosi
    spento = _from_json(1, '{"file_pericolosi": false}')
    assert not _from_json(1, _to_json(spento)).config.file_pericolosi
    assert _from_json(1, _to_json(_default_settings(1))).config.file_pericolosi


async def test_nome_che_basta_non_scarica(contesto):
    allegato = _file("foto.png.exe")
    esito = await servizio.analizza(_msg_con(allegato))
    assert [n for n, _ in esito.pericolosi] == ["foto.png.exe"]
    allegato.read.assert_not_awaited()


def _msg_con(*allegati, **kw):
    guild = _FakeGuild(GUILD_ID)
    m = _FakeMessage(guild, _FakeMember(42, guild), _FakeTextChannel(5), attachments=allegati, content=kw.pop("content", ""))
    for k, v in kw.items():
        setattr(m, k, v)
    return m


async def test_inoltrati_e_dopo_il_quarto():
    inoltro = SimpleNamespace(content="", attachments=[_file("z.scr")], embeds=[])
    buoni = [_file(f"{i}.png") for i in range(5)]
    esito = await servizio.analizza(_msg_con(*buoni, _file("6.png", b"MZ\0\0"), message_snapshots=[inoltro]))
    assert {n for n, _ in esito.pericolosi} == {"z.scr"} or {n for n, _ in esito.pericolosi} == {"z.scr", "6.png"}
    esito = await servizio.analizza(_msg_con(*buoni, _file("6.png", b"MZ\0\0")))
    assert [n for n, _ in esito.pericolosi] == ["6.png"]


async def test_sopra_il_tetto_e_oltre_il_limite_si_dice(monkeypatch):
    senza_link = _file("film.mp4", size=servizio.MAX_BYTE + 1)
    rotto = SimpleNamespace(filename="x.png", size=3, read=AsyncMock(side_effect=AttributeError))
    esito = await servizio.analizza(_msg_con(senza_link, rotto))
    assert not esito.pericolosi and [p for _, p in esito.non_analizzati] == ["lettura", "lettura"]
    senza_link.read.assert_not_awaited()

    monkeypatch.setattr(servizio, "MAX_SCARICHI_UTENTE", 2)
    servizio.azzera()
    esito = await servizio.analizza(_msg_con(*[_file(f"{i}.png") for i in range(4)]))
    assert [p for _, p in esito.non_analizzati] == ["limite", "limite"]


def _scena():
    guild = _FakeGuild(GUILD_ID)
    return guild, _FakeMember(4242, guild), _FakeTextChannel(1)


async def test_il_file_trappola_si_toglie_di_base_anche_allo_staff(contesto):
    guild, autore, canale = _scena()
    esente = _FakeMember(7, guild, roles=(SimpleNamespace(id=55),))
    await _salva_config(contesto, exempt_role_ids=(55,))
    cog = AutomodCog(bot=None)
    for chi in (autore, esente):
        m = _FakeMessage(guild, chi, canale, attachments=(_file("foto.png.exe"),))
        await cog.on_message(m)
        assert m.deleted
    innocuo = _FakeMessage(guild, autore, canale, attachments=(_file("foto.png"), _file("mio.zip", b"PK\x03\x04")))
    await cog.on_message(innocuo)
    assert not innocuo.deleted
    righe = await contesto.pool.fetch("SELECT violation FROM automod_action_log WHERE guild_id = $1", GUILD_ID)
    assert [r["violation"] for r in righe] == [VIOLATION_FILE_PERICOLOSI] * 2


async def test_link_al_cdn_si_toglie_e_il_server_puo_spegnere(contesto):
    guild, autore, canale = _scena()
    cog = AutomodCog(bot=None)
    m = _FakeMessage(guild, autore, canale, content="https://cdn.discordapp.com/attachments/1/2/x.exe")
    await cog.on_message(m)
    assert m.deleted
    await _salva_config(contesto, config=AutomodAdvancedConfig(file_pericolosi=False))
    m = _FakeMessage(guild, autore, canale, attachments=(_file("x.exe"),))
    await cog.on_message(m)
    assert not m.deleted


async def test_non_analizzato_arriva_allo_staff(contesto, monkeypatch):
    guild, autore, canale = _scena()
    log = SimpleNamespace(send=AsyncMock())
    monkeypatch.setattr(automod_module.router, "destinazione", AsyncMock(return_value=log))
    m = _FakeMessage(guild, autore, canale, attachments=(_file("film.mp4", size=servizio.MAX_BYTE + 1),))
    await AutomodCog(bot=None).on_message(m)
    assert not m.deleted
    log.send.assert_awaited_once()
    assert "film.mp4" in str(log.send.await_args.kwargs["embed"].to_dict())


def test_estensione_vietata_vede_punto_finale_e_invisibili():
    from core.automod_advanced_logic import estensione

    assert estensione("a.exe.") == "exe" and estensione("a.e\u200bxe") == "exe"


MP4 = b"\0\0\0\x18ftypisom" + b"\0" * 100


@pytest.mark.parametrize("nome,size,inizio,pericolosi,non_analizzati", [
    ("video.mp4", 9 * 1024 * 1024, b"MZ\x90\0" + b"\0" * 100, [("video.mp4", "eseguibile")], []),
    ("vero.mp4", 20 * 1024 * 1024, MP4, [], []),
    ("foto.png", 9 * 1024 * 1024, b"PK\x03\x04" + b"\0" * 100, [("foto.png", "archivio_travestito")], []),
    ("logo.svg", 9 * 1024 * 1024, b"<svg xmlns='x'><rect/></svg>", [], [("logo.svg", "troppo_grande")]),
    ("boh.mp4", 9 * 1024 * 1024, b"\0\1\2\3" * 30, [], [("boh.mp4", "troppo_grande")]),
    ("rotto.mp4", 9 * 1024 * 1024, None, [], [("rotto.mp4", "lettura")]),
])
async def test_file_grandi_si_legge_solo_l_inizio(monkeypatch, nome, size, inizio, pericolosi, non_analizzati):
    leggi = AsyncMock(return_value=inizio)
    monkeypatch.setattr(servizio.safe_http, "safe_primi_byte", leggi)
    allegato = _file(nome, size=size)
    allegato.url = "https://cdn.discordapp.com/attachments/1/2/" + nome
    esito = await servizio.analizza(_msg_con(allegato))
    assert (esito.pericolosi, esito.non_analizzati) == (pericolosi, non_analizzati)
    leggi.assert_awaited_once_with(allegato.url, servizio.BYTE_INIZIO)
    allegato.read.assert_not_awaited()


async def test_i_file_grandi_contano_negli_stessi_limiti(monkeypatch):
    monkeypatch.setattr(servizio, "MAX_SCARICHI_UTENTE", 1)
    leggi = AsyncMock(return_value=MP4)
    monkeypatch.setattr(servizio.safe_http, "safe_primi_byte", leggi)
    grandi = [_file(f"{i}.mp4", size=servizio.MAX_BYTE + 1) for i in range(3)]
    for a in grandi:
        a.url = "https://cdn.discordapp.com/a/" + a.filename
    esito = await servizio.analizza(_msg_con(*grandi))
    assert leggi.await_count == 1 and [p for _, p in esito.non_analizzati] == ["limite", "limite"]


class _Risposta:
    """Un server che ignora Range: risponde 200 con un file da 100 MiB, a blocchi."""

    status = 200

    def __init__(self) -> None:
        self.dati = 0
        self.content = self

    async def iter_chunked(self, n):
        for _ in range(100 * 1024 * 1024 // n):
            self.dati += n
            yield b"x" * n

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        return False


async def test_un_server_che_ignora_range_non_fa_leggere_oltre_il_tetto(monkeypatch):
    from core import safe_http

    risposta, viste = _Risposta(), {}

    def richiesta(url, **kw):
        viste.update(kw)
        return risposta

    monkeypatch.setattr(safe_http, "_sessione_condivisa", AsyncMock(return_value=SimpleNamespace(get=richiesta)))
    dati = await safe_http.safe_primi_byte("https://cdn.discordapp.com/a/b", 65536)
    assert len(dati) == 65536 == risposta.dati
    assert viste["headers"]["Range"] == "bytes=0-65535" and viste["allow_redirects"] is False


async def test_l_inizio_rifiuta_le_reti_private():
    from core import safe_http

    assert await safe_http.safe_primi_byte("http://127.0.0.1/a", 10) is None
