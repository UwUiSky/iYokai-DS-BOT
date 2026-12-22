"""
scripts/fuzz_immagini.py
========================
Rovina immagini buone di ogni formato e le dà al programma che le apre (core/immagini/immagini_worker.py). Si ferma se il
programma crolla, se impiega troppo o se un dato nascosto in coda al file arriva nella copia pulita.
Uso: python scripts/fuzz_immagini.py [secondi] [seme]. Il file che ha rotto qualcosa resta nella cartella stampata.
"""

from __future__ import annotations

import io
import random
import resource
import sys
import tempfile
import time
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image  # noqa: E402

from core import immagini_worker  # noqa: E402

FORMATI = ("PNG", "JPEG", "GIF", "WEBP", "BMP", "TIFF", "AVIF", "ICO", "JPEG2000")
MARCA = b"SEGRETO-DA-NON-FAR-PASSARE"
MAX_SECONDI_UNA = 5.0
MEMORIA = 1500 << 20


def semi() -> list[bytes]:
    img = Image.effect_noise((60, 45), 80).convert("RGB")
    trovati = []
    for formato in FORMATI:
        uscita = io.BytesIO()
        img.save(uscita, formato)
        trovati.append(uscita.getvalue() + MARCA)
    animata = io.BytesIO()
    img.save(animata, "GIF", save_all=True, append_images=[img.rotate(9 * n) for n in range(5)])
    return [*trovati, animata.getvalue() + MARCA]


def rovina(dati: bytes, caso: random.Random) -> bytes:
    d = bytearray(dati)
    for _ in range(caso.choice((1, 1, 2, 4, 16))):
        i = caso.randrange(min(len(d), caso.choice((64, 400, len(d)))))  # le intestazioni contano di più
        gesto = caso.random()
        if gesto < 0.5:
            d[i] = caso.choice((0, 127, 128, 255, caso.randrange(256)))
        elif gesto < 0.7:
            d[i:i + 4] = caso.choice((b"\xff\xff\xff\xff", b"\0\0\0\0", b"\x7f\xff\xff\xff", b"\xff\xff\xff\x7f"))
        elif gesto < 0.85 and len(d) > 100:
            del d[i:i + caso.randrange(1, 50)]
        else:
            d[i:i] = d[i:i + caso.randrange(1, 200)]
    return bytes(d)


def main(secondi: float = 60, seme: int = 1) -> int:
    resource.setrlimit(resource.RLIMIT_AS, (MEMORIA, MEMORIA))
    warnings.simplefilter("ignore")
    caso, buoni = random.Random(seme), semi()
    cartella = Path(tempfile.mkdtemp(prefix="fuzz_immagini_"))
    prova, fine, fatte = cartella / "prova", time.monotonic() + secondi, 0
    while time.monotonic() < fine:
        prova.write_bytes(rovina(caso.choice(buoni), caso))  # se il programma crolla, il colpevole è già sul disco
        inizio = time.monotonic()
        _info, png = immagini_worker.analizza(prova)
        fatte += 1
        if MARCA in png or time.monotonic() - inizio > MAX_SECONDI_UNA:
            print(f"GUAIO dopo {fatte} prove: {prova}")
            return 1
    prova.unlink()
    cartella.rmdir()
    print(f"{fatte} prove, nessun problema")
    return 0


if __name__ == "__main__":
    sys.exit(main(float(sys.argv[1]) if len(sys.argv) > 1 else 60, int(sys.argv[2]) if len(sys.argv) > 2 else 1))
