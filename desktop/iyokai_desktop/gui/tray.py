"""
desktop/iyokai_desktop/gui/tray.py
==================================
L'icona nella barra delle notifiche: menu Apri / Non disturbare / Esci, numero degli avvisi non letti disegnato
sull'icona e nel suggerimento. Se il sistema non ha una barra, `disponibile()` è False e la finestra resta l'unico
modo di usare il programma (la chiusura allora esce davvero).
Funzioni coperte: SPEC D.5
Dipende da: contesto.py
"""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QAction, QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from .tema import SCURO


def icona(non_letti: int = 0) -> QIcon:
    """L'icona del marchio (cerchio cinabro su fondo scuro); con avvisi non letti porta il numero (9+ oltre nove)."""
    lato = 64
    quadro = QPixmap(lato, lato)
    quadro.fill(Qt.GlobalColor.transparent)
    p = QPainter(quadro)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor(SCURO["fondo"]))
    p.setPen(QColor(SCURO["accento"]))
    p.drawEllipse(QRectF(4, 4, lato - 8, lato - 8))
    p.setBrush(QColor(SCURO["accento"]))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(QRectF(22, 22, 20, 20))
    if non_letti > 0:
        p.setBrush(QColor(SCURO["accento"]))
        p.drawEllipse(QRectF(30, 0, 34, 34))
        p.setPen(QColor(SCURO["testo"]))
        carattere = QFont()
        carattere.setBold(True)
        carattere.setPixelSize(22)
        p.setFont(carattere)
        p.drawText(QRectF(30, 0, 34, 34), Qt.AlignmentFlag.AlignCenter, str(non_letti) if non_letti < 10 else "9+")
    p.end()
    return QIcon(quadro)


class Tray(QSystemTrayIcon):
    apri_richiesto = Signal()
    esci_richiesto = Signal()

    def __init__(self, ctx, parent=None) -> None:
        super().__init__(icona(0), parent)
        self.ctx = ctx
        self.moduli_testo = ""
        self.menu = QMenu()
        self.azione_apri = QAction(self.menu)
        self.azione_non_disturbare = QAction(self.menu)
        self.azione_non_disturbare.setCheckable(True)
        self.azione_non_disturbare.setChecked(ctx.imp.flag("non_disturbare"))
        self.azione_esci = QAction(self.menu)
        for azione in (self.azione_apri, self.azione_non_disturbare):
            self.menu.addAction(azione)
        self.menu.addSeparator()
        self.menu.addAction(self.azione_esci)
        self.setContextMenu(self.menu)
        self.azione_apri.triggered.connect(self.apri_richiesto.emit)
        self.azione_esci.triggered.connect(self.esci_richiesto.emit)
        self.azione_non_disturbare.toggled.connect(ctx.imposta_non_disturbare)
        ctx.non_disturbare_cambiato.connect(self._non_disturbare)
        self.activated.connect(self._attivata)
        ctx.lingua_cambiata.connect(self.ritraduci)
        ctx.non_letti_cambiati.connect(self.aggiorna_non_letti)
        self.ritraduci()

    @staticmethod
    def disponibile() -> bool:
        return QSystemTrayIcon.isSystemTrayAvailable()

    def ritraduci(self) -> None:
        t = self.ctx.t
        self.azione_apri.setText(t("tray_apri"))
        self.azione_non_disturbare.setText(t("tray_non_disturbare"))
        self.azione_esci.setText(t("tray_esci"))
        self.aggiorna_non_letti(self.ctx.non_letti)

    def aggiorna_non_letti(self, numero: int) -> None:
        self.setIcon(icona(numero))
        t = self.ctx.t
        base = t("tray_non_letti", n=numero) if numero else t("tray_nessun_avviso")
        self.setToolTip(base + ("\n" + self.moduli_testo if self.moduli_testo else ""))  # i moduli accesi si vedono anche con la finestra chiusa (D166)

    def imposta_moduli(self, testo: str) -> None:
        self.moduli_testo = testo
        self.aggiorna_non_letti(self.ctx.non_letti)

    def _non_disturbare(self, acceso: bool) -> None:
        self.azione_non_disturbare.blockSignals(True)
        self.azione_non_disturbare.setChecked(acceso)
        self.azione_non_disturbare.blockSignals(False)

    def _attivata(self, motivo) -> None:
        if motivo in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self.apri_richiesto.emit()
