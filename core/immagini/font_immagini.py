"""
core/immagini/font_immagini.py
==============================
Sceglie il font delle immagini (profili, classifiche, carte) dal testo da disegnare: Noto Sans (OFL) per il
cirillico, Noto Sans CJK per giapponese, coreano e cinese. Un testo latino resta con il font di base. La scelta
parte dalle lettere del testo e non dalla lingua del server; la lingua serve solo per i testi di soli ideogrammi,
che sono uguali in giapponese e in cinese. I font sono sottoinsiemi in `assets/fonts/`, con la licenza accanto.
Funzioni coperte: SPEC §22.8 (D177, #180)
"""

from __future__ import annotations

import pathlib

CARTELLA_FONT = pathlib.Path(__file__).resolve().parent.parent.parent / "assets" / "fonts"

_FILE = {
    "ja": "NotoSansJP-Bold-sottoinsieme.otf",
    "ko": "NotoSansKR-Bold-sottoinsieme.otf",
    "zh": "NotoSansSC-Bold-sottoinsieme.otf",
    "cirillico": "NotoSans-Bold-sottoinsieme.ttf",
}


def script_del_testo(testo: str | None) -> str | None:
    """`ko`, `ja`, `han` (soli ideogrammi), `cirillico`, oppure None per il testo latino. Vince il più «largo»."""
    cirillico = han = False
    for c in testo or "":
        n = ord(c)
        if 0xAC00 <= n <= 0xD7A3 or 0x1100 <= n <= 0x11FF or 0x3130 <= n <= 0x318F:
            return "ko"
        if 0x3040 <= n <= 0x30FF or 0x31F0 <= n <= 0x31FF or 0xFF66 <= n <= 0xFF9F:
            return "ja"
        if 0x4E00 <= n <= 0x9FFF or 0x3400 <= n <= 0x4DBF or 0xF900 <= n <= 0xFAFF:
            han = True
        elif 0x0400 <= n <= 0x052F:
            cirillico = True
    if han:
        return "han"
    return "cirillico" if cirillico else None


def nome_file_font(testo: str | None, lingua: str | None = None) -> str | None:
    """Il nome del file in `assets/fonts` per il testo, o None se basta il font di base."""
    script = script_del_testo(testo)
    if script is None:
        return None
    if script == "han":
        base = (lingua or "").split("-")[0].lower()
        script = base if base in ("ja", "ko") else "zh"
    return _FILE[script]


def percorso_font(testo: str | None, lingua: str | None = None) -> str | None:
    """Il percorso del font Noto adatto al testo, o None (font di base)."""
    nome = nome_file_font(testo, lingua)
    if nome is None:
        return None
    percorso = CARTELLA_FONT / nome
    return str(percorso) if percorso.is_file() else None


def carica(dimensione: int, testo: str | None, lingua: str | None = None):
    """Il font Noto per `testo` a quella misura, o None se basta il font di base di chi chiama."""
    from PIL import ImageFont

    percorso = percorso_font(testo, lingua)
    if percorso is None:
        return None
    try:
        return ImageFont.truetype(percorso, dimensione)
    except OSError:
        return None
