"""
desktop/iyokai_desktop/testi.py
===============================
I testi della finestra di iYokai Desktop nelle 10 lingue del bot. Stanno in `lingue/<lingua>.json` (chiave -> testo,
stessi segnaposto in tutte): il programma non usa i file del bot. Una chiave mancante in una lingua si legge in italiano;
una chiave che non esiste ovunque si mostra com'è (si vede subito in prova, non rompe la finestra).
Funzioni coperte: SPEC D.1-D.11
Dipende da: impostazioni.py (elenco delle lingue)
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .impostazioni import LINGUE

CARTELLA = Path(__file__).parent / "lingue"
PREDEFINITA = "it"
NOMI_LINGUE = {
    "it": "Italiano", "en-US": "English", "de": "Deutsch", "es-ES": "Español", "fr": "Français",
    "ja": "日本語", "ko": "한국어", "ru": "Русский", "uk": "Українська", "zh-CN": "简体中文",
}


@lru_cache(maxsize=None)
def carica(lingua: str) -> dict[str, str]:
    """Il file della lingua; se manca o è rotto, un elenco vuoto (si ripiega sull'italiano)."""
    try:
        dati = json.loads((CARTELLA / f"{lingua}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in dati.items() if isinstance(k, str) and isinstance(v, str)} if isinstance(dati, dict) else {}


class Testi:
    """`testi("chiave", nome=valore)`: il testo nella lingua scelta. `cambia` passa a un'altra lingua."""

    def __init__(self, lingua: str = PREDEFINITA) -> None:
        self.lingua = PREDEFINITA
        self.cambia(lingua)

    def cambia(self, lingua: str) -> None:
        self.lingua = lingua if lingua in LINGUE else PREDEFINITA

    def __call__(self, chiave: str, **valori) -> str:
        modello = carica(self.lingua).get(chiave) or carica(PREDEFINITA).get(chiave) or chiave
        try:
            return modello.format(**valori) if valori else modello
        except (KeyError, IndexError, ValueError):
            return modello  # segnaposto storto: meglio il testo grezzo che una finestra rotta
