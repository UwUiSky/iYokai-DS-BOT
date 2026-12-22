"""
desktop/iyokai_desktop/gui/testo.py
===================================
Testo scritto da altri (titoli delle dirette, nomi, descrizioni) mostrato sempre com'è, mai come HTML. Con il formato
automatico di Qt un titolo come `<img src="…">` caricherebbe da solo un file remoto: su Windows basta quello
per spedire a `host` l'impronta della password. Nella finestra si usa solo `Etichetta`, mai `QLabel` (lo controlla un test).
Funzioni coperte: SPEC D.1
"""

from __future__ import annotations

import html

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QWidget


class Etichetta(QLabel):
    """Una QLabel che non interpreta mai il testo come HTML."""

    def __init__(self, testo: str = "", genitore: QWidget | None = None) -> None:
        super().__init__(genitore)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setText(testo)


def testo_tooltip(testo) -> str:
    """Il testo per `setToolTip`: lì il formato non si può scegliere, quindi ciò che Qt leggerebbe come HTML si neutralizza."""
    testo = str(testo or "")
    return f"<qt>{html.escape(testo)}</qt>".replace("\n", "<br>") if "<" in testo else testo
