"""
desktop/iyokai_desktop/gui/pagine/home.py
=========================================
Home: il riepilogo (server dove c'è iYokai, dove sei staff, dispositivi, avvisi) e gli ultimi avvisi non letti. Il
riepilogo si chiede con l'ETag: se non è cambiato il servizio risponde «invariato» e non conta nel limite di richieste.
Funzioni coperte: SPEC D.1, D.10
Dipende da: libreria.py (Programma.riepilogo)
"""

from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QListWidget, QPushButton, QVBoxLayout

from . import Pagina, etichetta


class PaginaHome(Pagina):
    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._in_corso = False
        self._dati: dict | None = None
        self.titolo = etichetta("titolo")
        self.riga = etichetta()
        self.l_server, self.l_ultimi = etichetta("secondario"), etichetta("secondario")
        self.server = QListWidget()
        self.ultimi = QListWidget()
        self.aggiorna = QPushButton()
        barra = QHBoxLayout()
        barra.addWidget(self.aggiorna)
        barra.addStretch(1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        for w in (self.titolo, self.riga, self.l_server, self.server, self.l_ultimi, self.ultimi):
            layout.addWidget(w)
        layout.addLayout(barra)
        self.aggiorna.clicked.connect(self.mostra)
        ctx.non_letti_cambiati.connect(lambda _n: self._riga())
        self.ritraduci()

    def ritraduci(self) -> None:
        t = self.ctx.t
        self.titolo.setText(t("home_titolo"))
        self.l_server.setText(t("home_server"))
        self.l_ultimi.setText(t("home_ultimi"))
        self.aggiorna.setText(t("home_aggiorna"))
        self._disegna()

    def mostra(self) -> None:
        """Chiede il riepilogo (uno alla volta: se uno è in corso non se ne lancia un altro)."""
        if self._in_corso:
            return
        self._in_corso = True
        self.ctx.esecutore.esegui(self.ctx.programma.riepilogo, self._arrivato, self._errore)

    def _arrivato(self, dati: dict) -> None:
        self._in_corso = False
        self._dati = dati
        self._disegna()

    def _errore(self, errore: Exception) -> None:
        self._in_corso = False
        self.ctx.mostra_errore(errore)

    def _riga(self) -> None:
        t, d = self.ctx.t, self._dati or {}
        self.riga.setText(
            t("home_riga", server=len(d.get("server", [])), staff=sum(1 for s in d.get("server", []) if s.get("staff")),
              dispositivi=d.get("dispositivi", 0), non_letti=self.ctx.non_letti, avvisi=t("si" if d.get("avvisi") else "no"))
        )

    def _disegna(self) -> None:
        t = self.ctx.t
        self._riga()
        self.server.clear()
        for s in (self._dati or {}).get("server", []):
            self.server.addItem(f"{s.get('nome', '?')}" + (f"  ·  {t('home_staff')}" if s.get("staff") else ""))
        self.ultimi.clear()

    def mostra_ultimi(self, titoli: list[str]) -> None:
        """Gli ultimi avvisi non letti (li passa la pagina Avvisi)."""
        self.ultimi.clear()
        self.ultimi.addItems(titoli[:5])
