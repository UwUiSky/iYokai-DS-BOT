"""
desktop/iyokai_desktop/gui/pagine/dispositivi.py
================================================
Dispositivi collegati al tuo account iYokai: elenco con ambiti e ultimo uso, «Scollega» per uno qualsiasi (smette di
valere subito) e «Scollega questo PC» (toglie anche il codice dal PC).
Funzioni coperte: SPEC D.1
Dipende da: libreria.py
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout

from . import Pagina, etichetta


class PaginaDispositivi(Pagina):
    scollegato = Signal()  # questo PC non è più collegato

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self.elenco_dati: list[dict] = []
        self.titolo = etichetta("titolo")
        self.elenco = QListWidget()
        self.aggiorna, self.revoca, self.questo = QPushButton(), QPushButton(), QPushButton()
        self.esito = etichetta("secondario")
        barra = QHBoxLayout()
        for b in (self.aggiorna, self.revoca, self.questo):
            barra.addWidget(b)
        barra.addStretch(1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.addWidget(self.titolo)
        layout.addWidget(self.elenco, 1)
        layout.addLayout(barra)
        layout.addWidget(self.esito)
        self.aggiorna.clicked.connect(self.mostra)
        self.revoca.clicked.connect(self.revoca_selezionato)
        self.questo.clicked.connect(self.scollega_questo)
        self.ritraduci()

    def ritraduci(self) -> None:
        t = self.ctx.t
        self.titolo.setText(t("disp_titolo"))
        self.aggiorna.setText(t("avvisi_aggiorna"))
        self.revoca.setText(t("disp_revoca"))
        self.questo.setText(t("disp_questo"))
        self._disegna()

    def mostra(self) -> None:
        self.ctx.esecutore.esegui(self.ctx.programma.dispositivi, self._arrivati, self._errore)

    def _arrivati(self, elenco: list[dict]) -> None:
        self.elenco_dati = elenco
        self._disegna()

    def _errore(self, errore: Exception) -> None:
        self.esito.setText(self.ctx.testo_errore(errore))
        self.ctx.mostra_errore(errore)

    def _disegna(self) -> None:
        t = self.ctx.t
        self.elenco.clear()
        for d in self.elenco_dati:
            ambiti = ", ".join(d.get("ambiti", []))
            testo = f"{d.get('nome', '?')}  [{ambiti}]" + (f"  {t('disp_questo_pc')}" if d.get("questo") else "")
            voce = QListWidgetItem(testo)
            voce.setData(Qt.ItemDataRole.UserRole, d)
            self.elenco.addItem(voce)
        if not self.elenco_dati:
            self.esito.setText(t("disp_nessuno"))

    def revoca_selezionato(self) -> None:
        voce = self.elenco.currentItem()
        if voce is None:
            return
        d = voce.data(Qt.ItemDataRole.UserRole)
        self.ctx.esecutore.esegui(
            lambda: self.ctx.programma.revoca_dispositivo(int(d["id"])), lambda _r: self._revocato(d), self._errore
        )

    def _revocato(self, d: dict) -> None:
        if d.get("questo"):
            self._scollega_locale()
        else:
            self.esito.setText(self.ctx.t("disp_revocato"))
            self.mostra()

    def scollega_questo(self) -> None:
        """Toglie il dispositivo dall'elenco (se ci riesce) e il codice dal PC."""
        proprio = next((d for d in self.elenco_dati if d.get("questo")), None)
        if proprio is None:
            self._scollega_locale()
            return
        self.ctx.esecutore.esegui(
            lambda: self.ctx.programma.revoca_dispositivo(int(proprio["id"])), lambda _r: self._scollega_locale(), self._errore
        )

    def _scollega_locale(self) -> None:
        self.ctx.programma.scollega()
        self.scollegato.emit()
