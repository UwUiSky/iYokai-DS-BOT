"""
desktop/iyokai_desktop/gui/pagine/avvisi.py
===========================================
Centro avvisi: l'elenco degli ultimi avvisi (menzioni, risposte, parole chiave, promemoria, assistenza, staff, dirette dei
preferiti) con filtro per tipo, «Apri messaggio» (solo link di Discord; per una diretta apre il lettore) e «Segna letto». I letti si ricordano su questo PC.
Funzioni coperte: SPEC D.5, D.6, D.13
Dipende da: libreria.py, impostazioni.py (letti)
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout

from ...notifiche import canale_dall_avviso
from . import Pagina, etichetta

TIPI = ("menzione", "risposta", "parola", "promemoria", "assistenza", "staff", "streamer", "giveaway")
RUOLO_EVENTO = Qt.ItemDataRole.UserRole


class PaginaAvvisi(Pagina):
    cambiati = Signal(int, list)  # (non letti, titoli dei primi non letti)

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self.eventi: list[dict] = []
        self.titolo = etichetta("titolo")
        self.filtro = QComboBox()
        self.elenco = QListWidget()
        self.vuoto = etichetta("secondario")
        self.aggiorna, self.apri, self.letto, self.tutti = (QPushButton() for _ in range(4))
        barra = QHBoxLayout()
        barra.addWidget(self.filtro)
        barra.addStretch(1)
        for b in (self.aggiorna, self.apri, self.letto, self.tutti):
            barra.addWidget(b)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        for w in (self.titolo,):
            layout.addWidget(w)
        layout.addLayout(barra)
        layout.addWidget(self.elenco, 1)
        layout.addWidget(self.vuoto)
        self.filtro.currentIndexChanged.connect(lambda _i: self._disegna())
        self.aggiorna.clicked.connect(self.mostra)
        self.apri.clicked.connect(self.apri_selezionato)
        self.letto.clicked.connect(self.segna_selezionato)
        self.tutti.clicked.connect(self.segna_tutti)
        self.elenco.itemDoubleClicked.connect(lambda _i: self.apri_selezionato())
        self.ritraduci()

    # ------------------------------------------------ testi
    def ritraduci(self) -> None:
        t = self.ctx.t
        self.titolo.setText(t("avvisi_titolo"))
        corrente = self.filtro.currentData()
        self.filtro.blockSignals(True)
        self.filtro.clear()
        self.filtro.addItem(t("avvisi_tutti"), "")
        for tipo in TIPI:
            self.filtro.addItem(t(f"tipo_{tipo}"), tipo)
        self.filtro.setCurrentIndex(max(0, self.filtro.findData(corrente or "")))
        self.filtro.blockSignals(False)
        self.aggiorna.setText(t("avvisi_aggiorna"))
        self.apri.setText(t("avvisi_apri"))
        self.letto.setText(t("avvisi_letto"))
        self.tutti.setText(t("avvisi_tutti_letti"))
        self._disegna()

    # ------------------------------------------------ dati
    def mostra(self) -> None:
        self.ctx.esecutore.esegui(self.ctx.programma.eventi, self._caricati)

    def _caricati(self, eventi: list[dict]) -> None:
        self.eventi = sorted(eventi, key=lambda e: int(e.get("id", 0)), reverse=True)
        self._disegna()

    def aggiungi(self, evento: dict) -> None:
        """Un avviso appena arrivato (dall'ascolto): in cima, senza doppioni."""
        if any(e.get("id") == evento.get("id") for e in self.eventi):
            return
        self.eventi.insert(0, evento)
        self._disegna()

    def non_letti(self) -> list[dict]:
        letti = self.ctx.imp.letti()
        return [e for e in self.eventi if int(e.get("id", 0)) not in letti]

    def _riga(self, evento: dict) -> str:
        quando = str(evento.get("quando", ""))[:16].replace("T", " ")
        testo = (evento.get("testo") or "").strip()
        return f"{quando}  {self.ctx.titolo_avviso(evento)}" + (f"\n{testo[:160]}" if testo else "")

    def _disegna(self) -> None:
        letti = self.ctx.imp.letti()
        tipo = self.filtro.currentData() or ""
        self.elenco.clear()
        for e in self.eventi:
            if tipo and e.get("tipo") != tipo:
                continue
            voce = QListWidgetItem(self._riga(e))
            voce.setData(RUOLO_EVENTO, e)
            carattere = QFont(voce.font())
            carattere.setBold(int(e.get("id", 0)) not in letti)
            voce.setFont(carattere)
            self.elenco.addItem(voce)
        self.vuoto.setText(self.ctx.t("avvisi_vuoto") if self.elenco.count() == 0 else "")
        non_letti = self.non_letti()
        self.ctx.imposta_non_letti(len(non_letti))
        self.cambiati.emit(len(non_letti), [self.ctx.titolo_avviso(e) for e in non_letti])

    # ------------------------------------------------ azioni
    def _scelto(self) -> dict | None:
        voce = self.elenco.currentItem()
        return voce.data(RUOLO_EVENTO) if voce else None

    def apri_selezionato(self) -> None:
        evento = self._scelto()
        if evento is not None:
            self.apri_avviso(evento)

    def apri_avviso(self, evento: dict) -> bool:
        """Apre il messaggio nel client Discord (solo link di Discord) e lo segna letto. False se il link non c'è."""
        canale = canale_dall_avviso(evento)
        if canale is not None:  # una diretta: si guarda nel lettore, non c'è un messaggio di Discord
            self.segna([evento])
            self.ctx.guarda_streamer.emit(*canale)
            return True
        aperto = self.ctx.programma.apri_messaggio(evento)
        if aperto:
            self.segna([evento])
        else:
            self.ctx.messaggio.emit(self.ctx.t("avvisi_senza_link"))
        return aperto

    def segna_selezionato(self) -> None:
        evento = self._scelto()
        if evento is not None:
            self.segna([evento])

    def segna_tutti(self) -> None:
        self.segna(self.eventi)

    def segna(self, eventi: list[dict]) -> None:
        self.ctx.imp.segna_letti(int(e["id"]) for e in eventi)
        self._disegna()

    def segna_per_numero(self, numero: int) -> None:
        """Dal pulsante «Segna letto» della notifica del sistema."""
        self.ctx.imp.segna_letti([numero])
        self._disegna()
