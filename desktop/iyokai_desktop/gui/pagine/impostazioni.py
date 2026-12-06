"""
desktop/iyokai_desktop/gui/pagine/impostazioni.py
=================================================
Impostazioni: lingua del programma (le 10 del bot), tema chiaro/scuro/sistema, avvio con Windows (spento di base),
tasti rapidi (RegisterHotKey, solo con Ctrl, Alt o Win), non disturbare, indirizzo del servizio e ID della rich
presence. Ogni cambio si salva subito.
Funzioni coperte: SPEC D.1, D.5
Dipende da: impostazioni.py, windows.py
"""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QCheckBox, QComboBox, QFormLayout, QHBoxLayout, QKeySequenceEdit, QLabel, QLineEdit, QPushButton, QVBoxLayout

from ...impostazioni import LINGUE, TEMI, ErroreImpostazioni
from ...testi import NOMI_LINGUE
from .. import windows
from . import Pagina, etichetta

NOMI_TASTI = ("apri", "traduci", "clip", "salienti")


class PaginaImpostazioni(Pagina):
    tasto_cambiato = Signal(str, str)  # (nome del tasto, testo come «Ctrl+Alt+T»): la finestra lo registra
    servizio_cambiato = Signal()

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self.titolo = etichetta("titolo")
        self.lingua = QComboBox()
        for codice in LINGUE:
            self.lingua.addItem(NOMI_LINGUE[codice], codice)
        self.tema = QComboBox()
        for tema in TEMI:
            self.tema.addItem("", tema)
        self.avvio = QCheckBox()
        self.non_disturbare = QCheckBox()
        self.incolla = QCheckBox()
        self.nota_incolla = etichetta("secondario")
        self.tasti = {nome: QKeySequenceEdit() for nome in NOMI_TASTI}
        for edit in self.tasti.values():
            if hasattr(edit, "setMaximumSequenceLength"):
                edit.setMaximumSequenceLength(1)  # un solo tasto rapido, non una sequenza
        self.servizio = QLineEdit()
        self.app_id = QLineEdit()
        self.app_id.setMaxLength(25)
        self.salva_collegamento = QPushButton()
        self.nota_tasti = etichetta("secondario")
        self.esito = etichetta("secondario")
        self.l_lingua, self.l_tema, self.l_servizio, self.l_app_id = (QLabel() for _ in range(4))
        self.l_tasti = {nome: QLabel() for nome in NOMI_TASTI}
        form = QFormLayout()
        form.addRow(self.l_lingua, self.lingua)
        form.addRow(self.l_tema, self.tema)
        form.addRow("", self.avvio)
        form.addRow("", self.non_disturbare)
        form.addRow("", self.incolla)
        form.addRow("", self.nota_incolla)
        for nome in NOMI_TASTI:
            form.addRow(self.l_tasti[nome], self.tasti[nome])
        form.addRow("", self.nota_tasti)
        form.addRow(self.l_servizio, self.servizio)
        form.addRow(self.l_app_id, self.app_id)
        riga = QHBoxLayout()
        riga.addWidget(self.salva_collegamento)
        riga.addStretch(1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.addWidget(self.titolo)
        layout.addLayout(form)
        layout.addLayout(riga)
        layout.addWidget(self.esito)
        layout.addStretch(1)

        self.lingua.activated.connect(lambda _i: ctx.cambia_lingua(self.lingua.currentData()))
        self.tema.activated.connect(lambda _i: ctx.cambia_tema(self.tema.currentData()))
        self.avvio.toggled.connect(self._avvio)
        self.non_disturbare.toggled.connect(ctx.imposta_non_disturbare)
        self.incolla.toggled.connect(self._incolla)
        ctx.non_disturbare_cambiato.connect(self._non_disturbare_fuori)
        for nome, edit in self.tasti.items():
            edit.editingFinished.connect(lambda n=nome: self._tasto(n))
        self.salva_collegamento.clicked.connect(self._salva_collegamento)
        self.ritraduci()
        self.mostra()

    def ritraduci(self) -> None:
        t = self.ctx.t
        self.titolo.setText(t("imp_titolo"))
        self.l_lingua.setText(t("imp_lingua"))
        self.l_tema.setText(t("imp_tema"))
        for i, nome in enumerate(TEMI):
            self.tema.setItemText(i, t(f"tema_{nome}"))
        self.avvio.setText(t("imp_avvio") if windows.e_windows() else t("imp_avvio_solo_windows"))
        self.avvio.setEnabled(windows.e_windows())
        self.non_disturbare.setText(t("imp_non_disturbare"))
        self.incolla.setText(t("imp_incolla") if windows.e_windows() else t("imp_incolla_solo_windows"))
        self.incolla.setEnabled(windows.e_windows())
        self.nota_incolla.setText(t("imp_incolla_nota"))
        for nome in NOMI_TASTI:
            self.l_tasti[nome].setText(t(f"imp_tasto_{nome}"))
        self.nota_tasti.setText((t("imp_nota_tasti") + " " + t("imp_nota_tasti_clip")) if windows.e_windows() else t("imp_tasti_solo_windows"))
        self.l_servizio.setText(t("imp_servizio"))
        self.l_app_id.setText(t("imp_app_id"))
        self.salva_collegamento.setText(t("imp_salva"))

    def mostra(self) -> None:
        """Rilegge i valori salvati nei controlli (senza riscriverli)."""
        imp = self.ctx.imp
        widget = [self.lingua, self.tema, self.avvio, self.non_disturbare, self.incolla, *self.tasti.values()]
        for w in widget:
            w.blockSignals(True)
        self.lingua.setCurrentIndex(max(0, self.lingua.findData(imp.lingua())))
        self.tema.setCurrentIndex(max(0, self.tema.findData(imp.tema())))
        self.avvio.setChecked(windows.avvio_attivo())
        self.non_disturbare.setChecked(imp.flag("non_disturbare"))
        self.incolla.setChecked(imp.flag("incolla_discord"))
        for nome, edit in self.tasti.items():
            edit.setKeySequence(QKeySequence(imp.tasti()[nome]))
        for w in widget:
            w.blockSignals(False)
        self.servizio.setText(imp.leggi("servizio") or "")
        self.app_id.setText(imp.leggi("app_id") or "")

    # ------------------------------------------------ cambi
    def _non_disturbare_fuori(self, acceso: bool) -> None:
        self.non_disturbare.blockSignals(True)
        self.non_disturbare.setChecked(acceso)
        self.non_disturbare.blockSignals(False)

    def _incolla(self, acceso: bool) -> None:
        """«Incolla in Discord» (spento di base): lo accende solo la persona, qui."""
        self.ctx.imp.imposta_flag("incolla_discord", acceso)

    def _avvio(self, acceso: bool) -> None:
        """Accende o spegne l'avvio con Windows; se il registro non risponde il controllo torna com'era."""
        if windows.imposta_avvio(acceso, windows.comando_di_avvio()):
            self.ctx.imp.imposta_flag("avvio_con_windows", acceso)
            self.esito.clear()
            return
        self.avvio.blockSignals(True)
        self.avvio.setChecked(not acceso)
        self.avvio.blockSignals(False)
        self.esito.setText(self.ctx.t("imp_avvio_errore"))

    def _tasto(self, nome: str) -> None:
        testo = self.tasti[nome].keySequence().toString(QKeySequence.SequenceFormat.PortableText)
        try:
            windows.analizza_tasto(testo, nome in windows.TASTI_CLIP)
            self.ctx.imp.imposta_tasto(nome, testo)
        except ErroreImpostazioni:
            self.esito.setText(self.ctx.t("imp_tasto_non_valido"))
            self.tasti[nome].setKeySequence(QKeySequence(self.ctx.imp.tasti()[nome]))
            return
        self.esito.clear()
        self.tasto_cambiato.emit(nome, testo)

    def _salva_collegamento(self) -> None:
        try:
            self.ctx.programma.configura(servizio=self.servizio.text().strip() or None, app_id=self.app_id.text().strip() or None)
        except ErroreImpostazioni as e:
            self.esito.setText(self.ctx.testo_errore(e))
            return
        self.esito.setText(self.ctx.t("imp_salvato"))
        self.servizio_cambiato.emit()
