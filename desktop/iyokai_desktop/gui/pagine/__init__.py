"""
desktop/iyokai_desktop/gui/pagine/__init__.py
=============================================
Le pagine della finestra: Collegamento, Home, Avvisi, Streamer, Clip, Stato, Strumenti, Dispositivi, Impostazioni.
Funzioni coperte: SPEC D.1-D.11
"""

from __future__ import annotations

from PySide6.QtWidgets import QLabel, QWidget

from ..testo import Etichetta


class Pagina(QWidget):
    """Base di ogni pagina: tiene il contesto, sa rimettere i testi (`ritraduci`) e ricaricare i dati (`mostra`)."""

    def __init__(self, ctx) -> None:
        super().__init__()
        self.ctx = ctx
        ctx.lingua_cambiata.connect(self.ritraduci)

    def ritraduci(self) -> None:  # noqa: D102 - ogni pagina rimette i suoi testi
        pass

    def mostra(self) -> None:  # noqa: D102 - chiamata quando la pagina diventa visibile
        pass


def etichetta(ruolo: str = "", parole_a_capo: bool = True) -> QLabel:
    """Un'etichetta con il ruolo di stile (`titolo`, `secondario`, `errore`, `codice`)."""
    e = Etichetta()
    if ruolo:
        e.setProperty("ruolo", ruolo)
    e.setWordWrap(parole_a_capo)
    return e
