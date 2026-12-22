"""
desktop/iyokai_desktop/gui/pagine/collegamento.py
=================================================
La prima apertura: indirizzo del servizio, nome del PC, poi il codice breve da scrivere nell'app iYokai. Il codice
lungo del dispositivo lo crea il programma e non lascia il PC (lo fa `Programma.accoppia`).
Funzioni coperte: SPEC D.1
Dipende da: libreria.py
"""

from __future__ import annotations

from threading import Event

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QPushButton, QVBoxLayout

from ..testo import Etichetta
from ...libreria import MAX_NOME, nome_del_computer
from . import Pagina, etichetta


class PaginaCollegamento(Pagina):
    collegato = Signal(str)  # il nome del dispositivo
    _codice_pronto = Signal(str, int)  # dal filo di lavoro alla finestra: (codice breve, secondi di validità)
    _avviso_pronto = Signal(str)  # dal filo di lavoro alla finestra: il servizio ha un avviso sul codice (D179)

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._fermati: Event | None = None
        self.titolo = etichetta("titolo")
        self.spiegazione = etichetta("secondario")
        self.l_servizio, self.l_nome = Etichetta(), Etichetta()
        self.servizio = QLineEdit()
        self.servizio.setPlaceholderText("https://")
        self.nome = QLineEdit()
        self.nome.setMaxLength(MAX_NOME)
        self.bottone = QPushButton()
        self.bottone.setProperty("ruolo", "primario")
        self.annulla = QPushButton()
        self.codice = etichetta("codice")
        self.istruzioni = etichetta()
        self.esito = etichetta("errore")
        righe = QHBoxLayout()
        righe.addWidget(self.bottone)
        righe.addWidget(self.annulla)
        righe.addStretch(1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        for w in (self.titolo, self.spiegazione, self.l_servizio, self.servizio, self.l_nome, self.nome):
            layout.addWidget(w)
        layout.addLayout(righe)
        for w in (self.codice, self.istruzioni, self.esito):
            layout.addWidget(w)
        layout.addStretch(1)
        self.bottone.clicked.connect(self.collega)
        self.annulla.clicked.connect(self.ferma)
        self.annulla.setVisible(False)
        self._codice_pronto.connect(self._mostra_codice)
        self._avviso_pronto.connect(self._mostra_avviso)
        self.ritraduci()

    def ritraduci(self) -> None:
        t = self.ctx.t
        self.titolo.setText(t("coll_titolo"))
        self.spiegazione.setText(t("coll_spiegazione"))
        self.l_servizio.setText(t("coll_servizio"))
        self.l_nome.setText(t("coll_nome"))
        self.bottone.setText(t("coll_collega"))
        self.annulla.setText(t("coll_annulla"))

    def mostra(self) -> None:
        self.servizio.setText(self.ctx.imp.leggi("servizio") or "")
        if not self.nome.text():
            self.nome.setText(nome_del_computer())

    def collega(self) -> None:
        """Salva l'indirizzo e chiede il codice breve; il resto è nel filo di lavoro finché la persona non conferma."""
        self.esito.clear()
        try:
            self.ctx.programma.configura(servizio=self.servizio.text().strip())
        except Exception as e:  # noqa: BLE001 - ErroreImpostazioni: indirizzo storto
            self.esito.setText(self.ctx.testo_errore(e))
            return
        self._fermati = Event()
        self.bottone.setEnabled(False)
        self.annulla.setVisible(True)
        programma, fermati, nome = self.ctx.programma, self._fermati, self.nome.text().strip() or None

        def lavoro():
            return programma.accoppia(nome, self._mostra_codice_da_filo, fermati, avvisa=self._avviso_pronto.emit)

        self.ctx.esecutore.esegui(lavoro, self._fatto, self._fallito)

    def _mostra_codice_da_filo(self, codice: str, secondi: int) -> None:
        """Chiamata dal filo di lavoro: il testo si scrive col segnale della finestra, mai da qui."""
        self._codice_pronto.emit(codice, secondi)

    def _mostra_avviso(self, avviso: str) -> None:
        """Due PC Windows già collegati (D179): si dice come toglierne uno; il codice resta valido e si continua ad aspettare."""
        if avviso == "troppi_dispositivi":
            self.esito.setText(self.ctx.t("coll_troppi"))

    def _mostra_codice(self, codice: str, secondi: int) -> None:
        self.codice.setText(codice)
        self.istruzioni.setText(self.ctx.t("coll_istruzioni", codice=codice, minuti=max(1, secondi // 60)))

    def ferma(self) -> None:
        if self._fermati:
            self._fermati.set()

    def _riposo(self) -> None:
        self.bottone.setEnabled(True)
        self.annulla.setVisible(False)
        self.codice.clear()
        self.istruzioni.clear()

    def _fatto(self, nome: str) -> None:
        self._riposo()
        self.esito.clear()
        self.collegato.emit(nome)

    def _fallito(self, errore: Exception) -> None:
        self._riposo()
        if getattr(errore, "codice", "") != "annullato":
            self.esito.setText(self.ctx.testo_errore(errore))
