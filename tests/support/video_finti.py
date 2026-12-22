"""
tests/support/video_finti.py
============================
Video e immagini animate piccoli ma veri, fatti con ffmpeg una volta sola, per i test delle clip e delle emoji.
"""

import functools
import subprocess
import tempfile
from pathlib import Path


@functools.cache
def _fatto(estensione: str, *argomenti: str) -> bytes:
    with tempfile.TemporaryDirectory() as cartella:
        uscita = Path(cartella) / f"v.{estensione}"
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", *argomenti, "-y", str(uscita)], check=True)
        return uscita.read_bytes()


_SORGENTE = ("-f", "lavfi", "-i", "testsrc=size=64x64:rate=10:duration=1", "-f", "lavfi", "-i", "sine=duration=1")


def mp4() -> bytes:
    return _fatto("mp4", *_SORGENTE, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
                  "-metadata", "comment=SEGRETO-NEI-METADATI")


def webm() -> bytes:
    return _fatto("webm", *_SORGENTE, "-c:v", "libvpx", "-c:a", "libopus", "-shortest")


def gif() -> bytes:
    return _fatto("gif", "-f", "lavfi", "-i", "testsrc=size=64x64:rate=5:duration=1")


def scatola(tipo: bytes, dentro: bytes) -> bytes:
    """Un box MP4 di primo livello."""
    return (len(dentro) + 8).to_bytes(4, "big") + tipo + dentro


def mp4_minimo() -> bytes:
    """Il contenitore più piccolo che il bot accetta, senza ffmpeg: non è un video da guardare."""
    return scatola(b"ftyp", b"isom" + b"\x00" * 4) + scatola(b"moov", scatola(b"mvhd", b"\x00" * 20)) + scatola(b"mdat", b"\x00" * 60)
