"""
tests/test_sicurezza_clip_emoji.py
==================================
B8 (D225): una clip esce solo se il contenitore è davvero quello (inizio esatto, blocchi conosciuti, niente in testa o in
coda) e senza metadati; emoji e sticker si caricano dalla copia rifatta, mai dai byte originali.
Funzioni coperte: SPEC D.14, UTL-209
"""

import io
import random
import shutil
import subprocess
from unittest.mock import AsyncMock, MagicMock

import pytest
from PIL import Image, PngImagePlugin

from core import clip_contenitore as c
from core import clip_logic as L
from core import clip_servizio as s
from core import immagini_rifatte
from tests.support import video_finti as v
from tests.test_clip_servizio import _allegato, _archivio, _bot, repo  # noqa: F401
from tests.test_clip_servizio import _archivia

serve_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="serve ffmpeg")
CARICO = b"MZ-CARICO-NASCOSTO"


def _pulito(dati: bytes, tipo: str = "mp4") -> bytes | None:
    """Il file pulito, o None se è rifiutato."""
    fp = io.BytesIO(dati)
    try:
        c.pulisci(fp, len(dati), tipo)
    except c.ContenitoreNonValido:
        return None
    assert len(fp.getvalue()) == len(dati)
    return fp.getvalue()


def _fotogrammi(dati: bytes, percorso) -> str:
    """L'impronta di immagini e suoni decodificati: uguale prima e dopo la pulizia."""
    percorso.write_bytes(dati)
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(percorso), "-f", "md5", "-"], capture_output=True, text=True, check=True)
    return r.stdout


@serve_ffmpeg
@pytest.mark.parametrize("tipo", ["mp4", "webm"])
def test_il_video_resta_identico_e_i_metadati_spariscono(tipo, tmp_path):
    originale = v.mp4() if tipo == "mp4" else v.webm()
    pulito = _pulito(originale, tipo)
    assert _fotogrammi(originale, tmp_path / "a") == _fotogrammi(pulito, tmp_path / "b")
    assert b"SEGRETO-NEI-METADATI" not in pulito and b"Lavf" not in pulito[-4000:]


@serve_ffmpeg
def test_i_travestimenti_si_rifiutano():
    assert _pulito(b"MZ" + v.mp4()) is None and _pulito(b"MZ" + v.webm(), "webm") is None
    assert _pulito(v.mp4() + CARICO) is None and _pulito(v.webm() + CARICO, "webm") is None
    assert _pulito(v.mp4() + v.scatola(b"evil", CARICO)) is None
    assert _pulito(v.mp4()[:-10]) is None and _pulito(v.webm()[:-10], "webm") is None
    assert _pulito(b"\x00\x00\x00\x20ftypisom" + b"\x00" * 100) is None
    assert _pulito(v.scatola(b"ftyp", b"isom" + b"\x00" * 8) + v.scatola(b"mdat", CARICO)) is None  # senza indice
    assert _pulito(v.scatola(b"free", b"") + v.mp4()) is None  # deve cominciare da ftyp
    assert _pulito(v.mp4(), "webm") is None and _pulito(v.webm(), "mp4") is None


@serve_ffmpeg
def test_gli_spazi_vuoti_non_nascondono_niente():
    for scatola in (b"free", b"skip", b"uuid", b"udta"):
        assert CARICO not in _pulito(v.mp4() + v.scatola(scatola, CARICO))


@serve_ffmpeg
def test_byte_a_caso_danno_solo_un_rifiuto():
    caso = random.Random(8)
    for tipo, base in (("mp4", v.mp4()), ("webm", v.webm())):
        for _ in range(400):
            dati = bytearray(base[: caso.choice([len(base), caso.randrange(1, len(base))])])
            for _ in range(caso.randrange(1, 8)):
                dati[caso.randrange(min(len(dati), caso.choice([64, 1024, len(dati)])))] = caso.randrange(256)
            _pulito(bytes(dati), tipo)  # mai un errore diverso, mai un ciclo senza fine


@serve_ffmpeg
async def test_archivia_e_ripubblica_mandano_la_clip_pulita(repo, tmp_path):  # noqa: F811
    sporca = v.mp4() + v.scatola(b"free", CARICO)
    percorso = tmp_path / "v.mp4"
    percorso.write_bytes(sporca)
    mandati = []
    canale = _archivio()
    messaggio = canale.send.return_value

    async def manda(*a, **k):
        mandati.append(k["file"].fp.read())
        k["file"].close()
        return messaggio

    canale.send = AsyncMock(side_effect=manda)
    riga = await _archivia(_bot(canale), repo, str(percorso))

    async def scarica(url, dove, massimo):  # un archivio di prima della correzione: l'originale
        with open(dove, "wb") as f:
            f.write(sporca)

    sorgente = MagicMock()
    sorgente.attachments = [_allegato()]
    await s._ripubblica(canale, sorgente, riga, "ecco", None, scarica)
    assert len(mandati) == 2 and all(CARICO not in m and len(m) == len(sporca) for m in mandati)


async def test_un_file_travestito_non_si_archivia(repo, tmp_path):  # noqa: F811
    percorso = tmp_path / "v.mp4"
    percorso.write_bytes(b"\x00\x00\x00\x20ftypisom" + CARICO * 20)
    canale = _archivio()
    with pytest.raises(s.ErroreClip) as errore:
        await _archivia(_bot(canale), repo, str(percorso))
    assert errore.value.codice == L.ERR_TIPO
    canale.send.assert_not_awaited()


def _animata(formato: str) -> bytes:
    quadri = [Image.new("RGBA", (40, 40), colore) for colore in ((200, 0, 0, 255), (0, 200, 0, 255), (0, 0, 200, 255))]
    b = io.BytesIO()
    extra = {"comment": CARICO} if formato == "GIF" else {}
    quadri[0].save(b, formato, save_all=True, append_images=quadri[1:], duration=100, loop=0, **extra)
    return b.getvalue()


async def test_immagine_ferma_rifatta_dai_pixel():
    nota = PngImagePlugin.PngInfo()
    nota.add_text("x", CARICO.decode())
    ferma = io.BytesIO()
    Image.new("RGBA", (400, 400), (200, 0, 0, 255)).save(ferma, "PNG", pnginfo=nota)
    dati, nome = await immagini_rifatte.per_discord(ferma.getvalue() + CARICO, "emoji")
    assert CARICO not in dati and nome == "emoji.png" and Image.open(io.BytesIO(dati)).size == (128, 128)


@pytest.mark.parametrize("formato,nome_atteso", [("GIF", "sticker.gif"), ("PNG", "sticker.png")])
async def test_le_animazioni_restano_animate_e_pulite(formato, nome_atteso):
    originale = _animata(formato)
    dati, nome = await immagini_rifatte.per_discord(originale + CARICO, "sticker")
    prima, dopo = Image.open(io.BytesIO(originale)), Image.open(io.BytesIO(dati))
    assert CARICO not in dati and nome == nome_atteso and dopo.n_frames == prima.n_frames == 3
    for n in range(3):
        prima.seek(n)
        dopo.seek(n)
        assert prima.convert("RGBA").tobytes() == dopo.convert("RGBA").tobytes()


async def test_un_immagine_storta_o_una_webp_animata_non_si_carica():
    for dati in (b"GIF89a" + CARICO, _animata("GIF")[:-40], _animata("WEBP")):
        with pytest.raises((ValueError, OSError)):
            await immagini_rifatte.per_discord(dati, "sticker")
