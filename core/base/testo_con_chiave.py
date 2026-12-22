"""
core/base/testo_con_chiave.py
=============================
Un testo che si salva come stringa italiana ma sa dire la sua chiave e i suoi valori, così chi lo mostra
può ritradurlo nella lingua di chi legge. Serve alle note e ai riepiloghi che una logica pura costruisce
prima di sapere chi li leggerà (es. le note di un caricamento di backup).
Funzioni coperte: D1-ter (#77)
"""

from __future__ import annotations

from typing import Any

from core.i18n import t


class TestoConChiave(str):
    """È una `str` (in italiano, come prima: `in`, confronti e slicing restano uguali) con `chiave` e `valori`."""

    chiave: str
    valori: dict[str, Any]

    def __new__(cls, chiave: str, **valori: Any) -> "TestoConChiave":
        oggetto = super().__new__(cls, t(chiave, "it", **valori))
        oggetto.chiave = chiave
        oggetto.valori = valori
        return oggetto

    def in_lingua(self, lingua: str | None) -> str:
        """Anche i valori che sono a loro volta testi con chiave si ritraducono."""
        valori = {k: in_lingua(v, lingua) if isinstance(v, TestoConChiave) else v for k, v in self.valori.items()}
        return t(self.chiave, lingua, **valori)


def in_lingua(testo: str, lingua: str | None) -> str:
    """Il testo nella lingua richiesta se ha una chiave, altrimenti com'è."""
    return testo.in_lingua(lingua) if isinstance(testo, TestoConChiave) else str(testo)
