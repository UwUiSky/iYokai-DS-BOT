"""
desktop/iyokai_desktop/gui/pagine/strumenti.py
==============================================
Strumenti: traduzione di un testo (negli appunti torna la traduzione: la incolli tu) e risposte pronte con ricerca
veloce (un clic le copia negli appunti). Non scrive mai nei programmi degli altri né a nome tuo.
Funzioni coperte: SPEC D.8
Dipende da: libreria.py
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QGroupBox, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem, QPlainTextEdit, QPushButton, QVBoxLayout

from ...impostazioni import LINGUE, lingua_base
from ...testi import NOMI_LINGUE
from . import Pagina, etichetta

MAX_TESTO_TRADUZIONE = 3000  # lo stesso tetto del servizio


class PaginaStrumenti(Pagina):
    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self.risposte: list[dict] = []
        self.titolo = etichetta("titolo")
        self.g_traduzione, self.g_risposte = QGroupBox(), QGroupBox()
        self.originale = QPlainTextEdit()
        self.tradotto = QPlainTextEdit()
        self.tradotto.setReadOnly(True)
        self.lingua = QComboBox()
        for codice in LINGUE:
            self.lingua.addItem(NOMI_LINGUE[codice], lingua_base(codice))
        self.traduci, self.copia_traduzione = QPushButton(), QPushButton()
        self.traduci.setProperty("ruolo", "primario")
        self.cerca = QLineEdit()
        self.elenco = QListWidget()
        self.copia_risposta, self.ricarica = QPushButton(), QPushButton()
        self.esito = etichetta("secondario")

        riga_t = QHBoxLayout()
        for w in (self.lingua, self.traduci, self.copia_traduzione):
            riga_t.addWidget(w)
        riga_t.addStretch(1)
        lt = QVBoxLayout(self.g_traduzione)
        lt.addWidget(self.originale)
        lt.addLayout(riga_t)
        lt.addWidget(self.tradotto)
        riga_r = QHBoxLayout()
        riga_r.addWidget(self.copia_risposta)
        riga_r.addWidget(self.ricarica)
        riga_r.addStretch(1)
        lr = QVBoxLayout(self.g_risposte)
        lr.addWidget(self.cerca)
        lr.addWidget(self.elenco, 1)
        lr.addLayout(riga_r)
        corpo = QHBoxLayout()
        corpo.addWidget(self.g_traduzione, 1)
        corpo.addWidget(self.g_risposte, 1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.addWidget(self.titolo)
        layout.addLayout(corpo, 1)
        layout.addWidget(self.esito)

        self.traduci.clicked.connect(self.traduci_testo)
        self.copia_traduzione.clicked.connect(self._copia_traduzione)
        self.cerca.textChanged.connect(self._filtra)
        self.copia_risposta.clicked.connect(self.copia_selezionata)
        self.elenco.itemDoubleClicked.connect(lambda _v: self.copia_selezionata())
        self.ricarica.clicked.connect(self.mostra)
        self.ritraduci()

    def ritraduci(self) -> None:
        t = self.ctx.t
        self.titolo.setText(t("strumenti_titolo"))
        self.g_traduzione.setTitle(t("strumenti_traduzione"))
        self.g_risposte.setTitle(t("strumenti_risposte"))
        self.originale.setPlaceholderText(t("strumenti_scrivi"))
        self.traduci.setText(t("strumenti_traduci"))
        self.copia_traduzione.setText(t("strumenti_copia"))
        self.cerca.setPlaceholderText(t("strumenti_cerca"))
        self.copia_risposta.setText(t("strumenti_copia"))
        self.ricarica.setText(t("avvisi_aggiorna"))

    def imposta_lingua_di_arrivo(self, codice: str) -> None:
        indice = self.lingua.findData(codice)
        if indice >= 0:
            self.lingua.setCurrentIndex(indice)

    # ------------------------------------------------ traduzione
    def traduci_testo(self) -> None:
        testo = self.originale.toPlainText().strip()[:MAX_TESTO_TRADUZIONE]
        if not testo:
            self.esito.setText(self.ctx.t("err_nessun_testo"))
            return
        lingua = self.lingua.currentData()
        self.esito.setText(self.ctx.t("strumenti_attendi"))
        self.ctx.esecutore.esegui(lambda: self.ctx.programma.traduci(testo, lingua), self._tradotto, self._errore)

    def _tradotto(self, testo: str) -> None:
        self.tradotto.setPlainText(testo)
        self.esito.clear()

    def _errore(self, errore: Exception) -> None:
        self.esito.setText(self.ctx.testo_errore(errore))

    def _copia_traduzione(self) -> None:
        testo = self.tradotto.toPlainText()
        if testo:
            self.ctx.appunti.imposta(testo)
            self.esito.setText(self.ctx.t("strumenti_copiato"))

    # ------------------------------------------------ risposte pronte
    def mostra(self) -> None:
        self.ctx.esecutore.esegui(self.ctx.programma.risposte, self._risposte, self._errore)

    def _risposte(self, righe: list[dict]) -> None:
        self.risposte = righe
        self._filtra()

    def _filtra(self) -> None:
        """Mostra le risposte il cui nome o testo contiene ciò che hai scritto (senza badare alle maiuscole)."""
        chiave = self.cerca.text().strip().lower()
        self.elenco.clear()
        for r in self.risposte:
            if chiave in r["nome"].lower() or chiave in r["testo"].lower():
                voce = QListWidgetItem(f"{r['nome']}: {r['testo'][:80]}")
                voce.setData(Qt.ItemDataRole.UserRole, r["testo"])
                self.elenco.addItem(voce)

    def copia_selezionata(self) -> None:
        voce = self.elenco.currentItem()
        if voce:
            self.ctx.appunti.imposta(voce.data(Qt.ItemDataRole.UserRole))
            self.esito.setText(self.ctx.t("strumenti_copiato"))
