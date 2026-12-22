"""
core/immagini/immagini_rifatte.py
=================================
La copia pulita di un'immagine che il bot carica su Discord come emoji o sticker: mai i byte originali. Un'immagine ferma
si rifà dai soli pixel che la sandbox ha decodificato (PNG); un'animazione GIF o PNG, dopo lo stesso controllo della
sandbox, si ricopia blocco per blocco tenendo solo quelli che servono a disegnarla: commenti, metadati e tutto ciò che
sta dopo la fine restano fuori.
Funzioni coperte: UTL-209, sicurezza B8 (D225)
Dipende da: core/immagini/safe_image.py (sandbox), core/immagini/immagini_byte_logic.py (tipo dai byte)
"""

from __future__ import annotations

import io

from core.immagini_byte_logic import riconosci_tipo
from core.safe_image import apri_in_sandbox, run_image_task

LATO = {"emoji": 128, "sticker": 320}
_FIRMA_PNG = b"\x89PNG\r\n\x1a\n"
_PNG_TENUTI = frozenset({b"IHDR", b"PLTE", b"tRNS", b"gAMA", b"sRGB", b"cHRM", b"sBIT", b"acTL", b"fcTL", b"IDAT", b"fdAT", b"IEND"})
_ANIMAZIONI_GIF = (b"NETSCAPE2.0", b"ANIMEXTS1.0")  # le uniche estensioni «applicazione» utili: quante volte ripetere


def _png_animato(dati: bytes) -> bytes:
    uscita, p = bytearray(_FIRMA_PNG), len(_FIRMA_PNG)
    while p + 12 <= len(dati):
        fine = p + 12 + int.from_bytes(dati[p : p + 4], "big")
        if fine > len(dati):
            break
        tipo = dati[p + 4 : p + 8]
        if tipo in _PNG_TENUTI:
            uscita += dati[p:fine]
        if tipo == b"IEND":
            return bytes(uscita)
        p = fine
    raise ValueError("png_tronco")


def _tavolozza(segno: int) -> int:
    return 3 * (2 << (segno & 7)) if segno & 0x80 else 0


def _sotto_blocchi(dati: bytes, p: int) -> int:
    """La posizione dopo una fila di sotto-blocchi (l'ultimo ha lunghezza zero)."""
    while dati[p]:
        p += 1 + dati[p]
    return p + 1


def _gif(dati: bytes) -> bytes:
    p = 13 + _tavolozza(dati[10])
    uscita = bytearray(dati[:p])
    while True:  # ogni giro avanza; fuori dai dati = IndexError, cioè file tronco
        inizio, blocco = p, dati[p]
        if blocco == 0x3B:
            return bytes(uscita + b";")
        if blocco == 0x2C:
            p = _sotto_blocchi(dati, p + 10 + _tavolozza(dati[p + 9]) + 1)
            tenere = True
        elif blocco == 0x21:
            etichetta = dati[p + 1]
            p = _sotto_blocchi(dati, p + 2)
            tenere = etichetta == 0xF9 or (etichetta == 0xFF and dati[inizio + 3 : inizio + 14] in _ANIMAZIONI_GIF)
        else:
            raise ValueError("gif_non_valida")
        if p > len(dati):
            raise ValueError("gif_tronca")
        if tenere:
            uscita += dati[inizio:p]


def _rifai(dati: bytes, genere: str) -> tuple[bytes, str]:
    ferma = apri_in_sandbox(dati, LATO[genere])  # rifiuta file storti, enormi o non ammessi
    tipo = riconosci_tipo(dati)
    try:
        if tipo == "gif":
            return _gif(dati), "gif"
        if tipo == "png" and b"acTL" in dati:
            return _png_animato(dati), "png"
    except IndexError as errore:
        raise ValueError("immagine_tronca") from errore
    if tipo == "webp" and dati[12:16] == b"VP8X" and dati[20] & 0x02:
        raise ValueError("webp_animata")  # meglio dirlo che fermare l'animazione di nascosto
    uscita = io.BytesIO()
    ferma.save(uscita, "PNG", optimize=True)
    return uscita.getvalue(), "png"


async def per_discord(dati: bytes, genere: str) -> tuple[bytes, str]:
    """(byte puliti, nome del file). `genere`: «emoji» o «sticker». Solleva come `apri_in_sandbox`, o ValueError."""
    puliti, estensione = await run_image_task(_rifai, dati, genere)
    return puliti, f"{genere}.{estensione}"
