"""
desktop/iyokai_desktop/gui/pagine/editor_clip.py
================================================
L'editor dei momenti salienti: una finestra a parte che si apre con il tasto dei momenti salienti (o dalla pagina Clip).
Mostra la sessione congelata come linea del tempo con i segnalibri e miniature ogni N secondi (QtMultimedia non c'è nel
pacchetto: niente riproduzione), permette di scegliere una o più parti (aggiungi, sposta inizio e fine, togli), salvarle
come clip separate, unirle in una clip sola o salvare tutto il buffer congelato. Taglio senza ricodifica al segmento di 2
secondi più vicino, oppure preciso. Nessun ffmpeg né disco qui: tutto passa da `Programma`.
Funzioni coperte: SPEC D.14
Dipende da: libreria.py, clip_editor.py
"""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QDoubleSpinBox, QHBoxLayout, QListWidget, QListWidgetItem, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from ..testo import Etichetta
from ... import clip_editor
from ...clip_editor import Selezione
from . import Pagina, etichetta

ALTEZZA_LINEA = 56
LATO_MINIATURA = QSize(160, 90)


def minuti_secondi(secondi: float) -> str:
    s = int(max(0, secondi))
    return f"{s // 60}:{s % 60:02d}"


class LineaTempo(QWidget):
    """La linea del tempo: barra della sessione, segnalibri (tacche), parti scelte (riquadri), cursore. Un clic sposta il cursore."""

    cursore_spostato = Signal(float)

    def __init__(self) -> None:
        super().__init__()
        self.durata, self.cursore = 1.0, 0.0
        self.segnalibri: list[float] = []
        self.selezioni: list[Selezione] = []
        self.corrente = -1
        self.setMinimumHeight(ALTEZZA_LINEA)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def imposta(self, durata: float, segnalibri: list[float], selezioni: list[Selezione], corrente: int, cursore: float) -> None:
        self.durata, self.segnalibri, self.selezioni, self.corrente, self.cursore = max(1.0, durata), segnalibri, selezioni, corrente, cursore
        self.update()

    def _x(self, secondo: float) -> float:
        return secondo / self.durata * max(1, self.width() - 1)

    def secondo_di(self, x: float) -> float:
        return min(self.durata, max(0.0, x / max(1, self.width() - 1) * self.durata))

    def mousePressEvent(self, evento) -> None:  # noqa: N802
        self.cursore_spostato.emit(self.secondo_di(evento.position().x()))

    def paintEvent(self, _evento) -> None:  # noqa: N802
        p = QPainter(self)
        palette = self.palette()
        p.fillRect(QRectF(0, 18, self.width(), ALTEZZA_LINEA - 28), palette.alternateBase())
        evidenza = QColor(palette.highlight().color())
        for n, s in enumerate(self.selezioni):
            colore = QColor(evidenza)
            colore.setAlpha(170 if n == self.corrente else 90)
            p.fillRect(QRectF(self._x(s.inizio), 18, max(2.0, self._x(s.fine) - self._x(s.inizio)), ALTEZZA_LINEA - 28), colore)
        p.setPen(QPen(palette.text().color(), 2))
        for segnalibro in self.segnalibri:
            p.drawLine(QPointF(self._x(segnalibro), 6), QPointF(self._x(segnalibro), ALTEZZA_LINEA - 6))
        p.setPen(QPen(evidenza, 3))
        p.drawLine(QPointF(self._x(self.cursore), 0), QPointF(self._x(self.cursore), ALTEZZA_LINEA))
        p.end()


class EditorClip(Pagina):
    """La finestra dell'editor. `carica(sessione)` la riempie; `salvate(list)` dice quali clip sono entrate nella galleria."""

    salvate = Signal(list)
    _miniature_pronte = Signal(list)

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self.setWindowFlag(Qt.WindowType.Window, True)
        self.resize(900, 640)
        self.sessione: dict | None = None
        self.selezioni: list[Selezione] = []
        self.cursore = 0.0
        self.titolo = etichetta("titolo")
        self.info = etichetta("secondario")
        self.nota_anteprima = etichetta("secondario")
        self.anteprima = Etichetta()
        self.anteprima.setFixedSize(QSize(320, 180))
        self.anteprima.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.tempo = etichetta()
        self.linea = LineaTempo()
        self.miniature = QListWidget()
        self.miniature.setViewMode(QListWidget.ViewMode.IconMode)
        self.miniature.setIconSize(LATO_MINIATURA)
        self.miniature.setFlow(QListWidget.Flow.LeftToRight)
        self.miniature.setWrapping(False)
        self.miniature.setFixedHeight(LATO_MINIATURA.height() + 40)
        self.l_segnalibri, self.l_parti = etichetta("secondario"), etichetta("secondario")
        self.segnalibri = QListWidget()
        self.segnalibri.setMaximumHeight(110)
        self.parti = QListWidget()
        self.inizio, self.fine = QDoubleSpinBox(), QDoubleSpinBox()
        for spin in (self.inizio, self.fine):
            spin.setDecimals(1)
            spin.setSingleStep(0.5)
        self.l_inizio, self.l_fine = etichetta("secondario"), etichetta("secondario")
        self.btn_aggiungi, self.btn_togli, self.btn_inizio_qui, self.btn_fine_qui = (QPushButton() for _ in range(4))
        self.preciso = QCheckBox()
        self.nota_taglio = etichetta("secondario")
        self.btn_separate, self.btn_unisci, self.btn_tutto = (QPushButton() for _ in range(3))
        self.esito = etichetta("secondario")

        in_alto = QHBoxLayout()
        in_alto.addWidget(self.anteprima)
        colonna = QVBoxLayout()
        for w in (self.titolo, self.info, self.tempo, self.nota_anteprima):
            colonna.addWidget(w)
        colonna.addStretch(1)
        in_alto.addLayout(colonna, 1)
        mezzo = QHBoxLayout()
        sinistra, destra = QVBoxLayout(), QVBoxLayout()
        for w in (self.l_segnalibri, self.segnalibri):
            sinistra.addWidget(w)
        for w in (self.l_parti, self.parti):
            destra.addWidget(w)
        tempi = QHBoxLayout()
        for w in (self.l_inizio, self.inizio, self.btn_inizio_qui, self.l_fine, self.fine, self.btn_fine_qui):
            tempi.addWidget(w)
        destra.addLayout(tempi)
        riga = QHBoxLayout()
        riga.addWidget(self.btn_aggiungi)
        riga.addWidget(self.btn_togli)
        destra.addLayout(riga)
        mezzo.addLayout(sinistra, 1)
        mezzo.addLayout(destra, 2)
        salva = QHBoxLayout()
        for w in (self.btn_separate, self.btn_unisci, self.btn_tutto):
            salva.addWidget(w)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.addLayout(in_alto)
        for w in (self.linea, self.miniature):
            layout.addWidget(w)
        layout.addLayout(mezzo, 1)
        for w in (self.preciso, self.nota_taglio):
            layout.addWidget(w)
        layout.addLayout(salva)
        layout.addWidget(self.esito)

        self._miniature_pronte.connect(self._riempi_miniature)
        self.linea.cursore_spostato.connect(self.vai_a)
        self.segnalibri.itemClicked.connect(lambda voce: self._segnalibro_scelto(self.segnalibri.row(voce)))  # un clic, non il focus che sceglie da solo la prima voce
        self.miniature.itemClicked.connect(lambda voce: self._miniatura_scelta(self.miniature.row(voce)))
        self.parti.currentRowChanged.connect(self._parte_scelta)
        self.inizio.valueChanged.connect(self._limite_cambiato)
        self.fine.valueChanged.connect(self._limite_cambiato)
        self.btn_aggiungi.clicked.connect(self.aggiungi)
        self.btn_togli.clicked.connect(self.togli)
        self.btn_inizio_qui.clicked.connect(lambda: self.inizio.setValue(self.cursore))
        self.btn_fine_qui.clicked.connect(lambda: self.fine.setValue(self.cursore))
        self.btn_separate.clicked.connect(lambda: self.salva("separate"))
        self.btn_unisci.clicked.connect(lambda: self.salva("unisci"))
        self.btn_tutto.clicked.connect(lambda: self.salva("tutto"))
        self.ritraduci()

    # ------------------------------------------------ testi
    def ritraduci(self) -> None:
        t = self.ctx.t
        self.setWindowTitle(t("ed_titolo"))
        self.titolo.setText(t("ed_titolo"))
        self.l_segnalibri.setText(t("ed_segnalibri"))
        self.l_parti.setText(t("ed_parti"))
        self.l_inizio.setText(t("clip_inizio"))
        self.l_fine.setText(t("clip_fine"))
        for b, chiave in ((self.btn_aggiungi, "ed_aggiungi"), (self.btn_togli, "ed_togli"), (self.btn_inizio_qui, "ed_inizio_qui"), (self.btn_fine_qui, "ed_fine_qui"),
                          (self.btn_separate, "ed_salva_separate"), (self.btn_unisci, "ed_unisci"), (self.btn_tutto, "ed_tutto")):
            b.setText(t(chiave))
        self.preciso.setText(t("ed_preciso"))
        self.nota_taglio.setText(t("ed_nota_taglio"))
        self.nota_anteprima.setText(t("ed_nota_anteprima"))
        self._disegna()

    # ------------------------------------------------ caricamento
    def carica(self, sessione: dict) -> None:
        """Mostra una sessione: linea del tempo, segnalibri e una parte di partenza intorno al primo segnalibro."""
        self.sessione = sessione
        self.selezioni = []
        self.esito.setText("")
        self.miniature.clear()
        self.segnalibri.blockSignals(True)  # riempire le liste non è una scelta della persona
        self.segnalibri.clear()
        for n, s in enumerate(sessione["segnalibri"], 1):
            self.segnalibri.addItem(f"{n}. {minuti_secondi(s)}")
        self.segnalibri.blockSignals(False)
        self.cursore = sessione["segnalibri"][-1] if sessione["segnalibri"] else 0.0
        if sessione["segnalibri"]:
            self.selezioni.append(clip_editor.selezione_predefinita(sessione["segnalibri"][-1], sessione["durata"]))
        self.info.setText(self.ctx.t("ed_info", gioco=sessione["gioco"], durata=minuti_secondi(sessione["durata"]), n=len(sessione["segnalibri"])))
        for spin in (self.inizio, self.fine):
            spin.setRange(0, float(sessione["durata"]))
        self._disegna(corrente=0 if self.selezioni else -1)
        self.ctx.esecutore.esegui(lambda: self._crea_miniature(sessione["id"], sessione["durata"]), self._miniature_pronte.emit, lambda _e: None)
        self.vai_a(self.cursore)

    def _crea_miniature(self, id_: str, durata: float) -> list:
        trovate = []
        for secondo in clip_editor.secondi_delle_miniature(durata):
            try:
                trovate.append((secondo, self.ctx.programma.clip_sessione_miniatura(id_, secondo)))
            except Exception:  # noqa: BLE001 - una miniatura che manca non ferma le altre
                continue
        return trovate

    def _riempi_miniature(self, trovate: list) -> None:
        self.miniature.blockSignals(True)
        self.miniature.clear()
        for secondo, percorso in trovate:
            voce = QListWidgetItem(QIcon(QPixmap(percorso)), minuti_secondi(secondo))
            voce.setData(Qt.ItemDataRole.UserRole, secondo)
            self.miniature.addItem(voce)
        self.miniature.blockSignals(False)

    # ------------------------------------------------ cursore e miniatura
    def vai_a(self, secondo: float) -> None:
        self.cursore = max(0.0, min(float(secondo), float(self.sessione["durata"]) if self.sessione else 0.0))
        self.tempo.setText(minuti_secondi(self.cursore))
        self._disegna()
        if self.sessione:
            id_ = self.sessione["id"]
            self.ctx.esecutore.esegui(lambda: self.ctx.programma.clip_sessione_miniatura(id_, self.cursore), self._mostra_anteprima, lambda _e: None)

    def _mostra_anteprima(self, percorso: str) -> None:
        pixmap = QPixmap(percorso)
        self.anteprima.setPixmap(pixmap.scaled(self.anteprima.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))

    def _segnalibro_scelto(self, riga: int) -> None:
        if self.sessione and 0 <= riga < len(self.sessione["segnalibri"]):
            self.vai_a(self.sessione["segnalibri"][riga])

    def _miniatura_scelta(self, riga: int) -> None:
        voce = self.miniature.item(riga)
        if voce is not None:
            self.vai_a(float(voce.data(Qt.ItemDataRole.UserRole)))

    # ------------------------------------------------ parti
    def _corrente(self) -> int:
        return self.parti.currentRow()

    def _disegna(self, corrente: int | None = None) -> None:
        t = self.ctx.t
        riga = self._corrente() if corrente is None else corrente
        self.parti.blockSignals(True)
        self.parti.clear()
        for n, s in enumerate(self.selezioni, 1):
            self.parti.addItem(t("ed_parte_riga", n=n, inizio=minuti_secondi(s.inizio), fine=minuti_secondi(s.fine), durata=int(s.fine - s.inizio)))
        self.parti.setCurrentRow(riga if 0 <= riga < len(self.selezioni) else -1)
        self.parti.blockSignals(False)
        self._valori_in_cima(self._corrente())
        durata = float(self.sessione["durata"]) if self.sessione else 1.0
        self.linea.imposta(durata, list(self.sessione["segnalibri"]) if self.sessione else [], self.selezioni, self._corrente(), self.cursore)
        for b in (self.btn_togli, self.btn_inizio_qui, self.btn_fine_qui, self.inizio, self.fine):
            b.setEnabled(self._corrente() >= 0)
        for b in (self.btn_separate, self.btn_unisci):
            b.setEnabled(bool(self.selezioni))
        self.btn_tutto.setEnabled(self.sessione is not None)
        self.btn_aggiungi.setEnabled(self.sessione is not None and len(self.selezioni) < clip_editor.MAX_SELEZIONI)

    def _valori_in_cima(self, riga: int) -> None:
        for spin in (self.inizio, self.fine):
            spin.blockSignals(True)
        if 0 <= riga < len(self.selezioni):
            self.inizio.setValue(self.selezioni[riga].inizio)
            self.fine.setValue(self.selezioni[riga].fine)
        for spin in (self.inizio, self.fine):
            spin.blockSignals(False)

    def _parte_scelta(self, _riga: int) -> None:
        self._disegna()

    def aggiungi(self) -> None:
        """Una parte nuova intorno al segnalibro scelto, o al cursore."""
        if not self.sessione or len(self.selezioni) >= clip_editor.MAX_SELEZIONI:
            return
        riga = self.segnalibri.currentRow()
        centro = self.sessione["segnalibri"][riga] if 0 <= riga < len(self.sessione["segnalibri"]) else self.cursore
        self.selezioni.append(clip_editor.selezione_predefinita(centro, self.sessione["durata"]))
        self._disegna(corrente=len(self.selezioni) - 1)

    def togli(self) -> None:
        riga = self._corrente()
        if 0 <= riga < len(self.selezioni):
            del self.selezioni[riga]
            self._disegna(corrente=min(riga, len(self.selezioni) - 1))

    def _limite_cambiato(self, _valore: float) -> None:
        """Si sposta l'inizio o la fine della parte scelta; una parte che resterebbe sotto 1 secondo si ignora."""
        riga = self._corrente()
        if not 0 <= riga < len(self.selezioni):
            return
        inizio, fine = self.inizio.value(), self.fine.value()
        if fine - inizio < 1:
            self._valori_in_cima(riga)
            return
        self.selezioni[riga] = Selezione(inizio, fine)
        self._disegna(corrente=riga)

    # ------------------------------------------------ salvataggio
    def salva(self, modo: str) -> None:
        if not self.sessione:
            return
        id_, preciso = self.sessione["id"], self.preciso.isChecked()
        parti = [(s.inizio, s.fine) for s in self.selezioni]
        for b in (self.btn_separate, self.btn_unisci, self.btn_tutto):
            b.setEnabled(False)
        self.esito.setText(self.ctx.t("ed_lavoro"))
        self.ctx.esecutore.esegui(lambda: self.ctx.programma.clip_sessione_salva(id_, parti, modo, preciso), self._salvato, self._salvataggio_fallito)

    def _salvato(self, clip_nuove: list) -> None:
        self.esito.setText(self.ctx.t("ed_salvato", n=len(clip_nuove)))
        self._disegna()
        self.salvate.emit(clip_nuove)

    def _salvataggio_fallito(self, errore: Exception) -> None:
        extra = getattr(errore, "extra", {})
        if getattr(errore, "codice", None) == "spazio_insufficiente":
            self.esito.setText(self.ctx.t("clip_spazio_insufficiente", gb=extra.get("gb", 0), liberi=extra.get("liberi_gb", 0)))
        else:
            self.esito.setText(self.ctx.testo_errore(errore))
        self._disegna()
