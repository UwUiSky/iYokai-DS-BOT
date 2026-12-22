"""
core/musica/firma_audio.py
==========================
Un link diretto va a Lavalink solo se il file È audio o video. Il nome e il `content-type` li sceglie chi carica: un «.mp3»
che dentro è un elenco M3U farebbe aprire a Lavalink, da dentro la rete del server, un indirizzo scelto da altri.
Si leggono solo i primi byte. Nel dubbio il link si rifiuta.
Funzioni coperte: MUS-009; SICUREZZA.md (SSRF)
"""

from __future__ import annotations

from core.music_sources import link_diretto_ammesso
from core.safe_http import safe_primi_byte, safe_segui_redirect

BYTE_DA_LEGGERE = 64
_INIZI = (
    b"ID3", b"OggS", b"fLaC", b"\x1aE\xdf\xa3",  # mp3 con etichetta, ogg/opus, flac, webm/mkv
    b"#!AMR", b"0&\xb2u\x8ef\xcf\x11", b"FLV\x01",  # amr, wma/wmv, flv
)


def e_audio_o_video(inizio: bytes) -> bool:
    """Vero se i primi byte sono quelli di un contenitore audio o video che Lavalink sa leggere."""
    if inizio.startswith(_INIZI):
        return True
    if inizio[:4] == b"RIFF":
        return inizio[8:12] in (b"WAVE", b"AVI ")
    if inizio[:4] == b"FORM":
        return inizio[8:12] in (b"AIFF", b"AIFC")
    if inizio[4:8] == b"ftyp":  # mp4, m4a, mov
        return True
    # MP3 senza etichetta e AAC (ADTS): 11 bit accesi, poi un livello e una frequenza che esistono davvero.
    # Il primo livello (byte FE/FF) non lo usa nessuno e coincide con l'inizio di un testo UTF-16: si rifiuta.
    return len(inizio) >= 4 and inizio[0] == 0xFF and inizio[1] & 0xE0 == 0xE0 and inizio[1] & 0x06 != 0x06 and inizio[2] & 0xF0 != 0xF0


async def link_audio_vero(url: str) -> bool:
    """Segue i redirect, ricontrolla l'host d'arrivo e guarda i primi byte. Falso anche se il file non si legge."""
    arrivo = await safe_segui_redirect(url)
    if arrivo is None or not (arrivo == url or link_diretto_ammesso(arrivo)):
        return False
    inizio = await safe_primi_byte(arrivo, BYTE_DA_LEGGERE)
    return inizio is not None and e_audio_o_video(inizio)
