"""
desktop/iyokai_desktop/gui/lettore.py
=====================================
La finestra del lettore: carica una pagina https del pannello (`/hub/guarda/...` o `/hub/griglia`) con QtWebView (su
Windows il motore è WebView2). Niente altro sopra il lettore (regola di Twitch). Se QtWebView manca o non parte, la
stessa pagina si apre nel browser. Mai file://, mai localhost: l'indirizzo passa da `pagina_del_pannello`.
Funzioni coperte: SPEC D.13
Dipende da: libreria.py (pagina_del_pannello)
"""

from __future__ import annotations

import logging

from PySide6.QtWidgets import QVBoxLayout, QWidget

logger = logging.getLogger("iyokai_desktop")

LARGHEZZA_MIN, ALTEZZA_MIN = 480, 360  # Twitch: il video almeno 400x300
QML = b"""
import QtQuick
import QtWebView
Item {
    property url indirizzo: ""
    WebView { anchors.fill: parent; url: parent.indirizzo }
}
"""


def prepara_webview() -> bool:
    """Da chiamare PRIMA di creare l'applicazione Qt (lo vuole QtWebView). True se il motore c'è."""
    try:
        from PySide6.QtCore import QCoreApplication, Qt
        from PySide6.QtWebView import QtWebView

        QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
        QtWebView.initialize()
        return True
    except (ImportError, RuntimeError):
        return False


def vista_webview(url: str, genitore: QWidget) -> QWidget | None:
    """Il widget con il lettore dentro, o None se QtWebView manca o non parte (si ripiega sul browser)."""
    try:
        from PySide6.QtCore import QUrl as _Url
        from PySide6.QtQml import QQmlComponent
        from PySide6.QtQuickWidgets import QQuickWidget
        import PySide6.QtWebView  # noqa: F401 - se manca, ImportError: ripiego

        widget = QQuickWidget(genitore)
        widget.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
        componente = QQmlComponent(widget.engine())
        componente.setData(QML, _Url())
        radice = componente.create()
        if radice is None:
            return None
        radice.setProperty("indirizzo", _Url(url))
        widget.setContent(_Url(), componente, radice)
        return widget
    except (ImportError, RuntimeError):
        logger.info("QtWebView non disponibile: il lettore si apre nel browser.", exc_info=True)
        return None


class Lettore(QWidget):
    """Una finestra del lettore. `apri(url, titolo)` ritorna `webview` o `browser`. `crea_vista` si sostituisce nelle prove."""

    def __init__(self, ctx, crea_vista=None) -> None:
        super().__init__()
        self.ctx = ctx
        self._crea_vista = crea_vista or vista_webview
        self.vista: QWidget | None = None
        self.url = ""
        self.setMinimumSize(LARGHEZZA_MIN, ALTEZZA_MIN)
        self.resize(1100, 680)
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)  # niente sopra il lettore

    def apri(self, url: str, titolo: str) -> str:
        """Carica la pagina nel lettore integrato, o la apre nel browser se non c'è. Solleva se l'indirizzo non è del pannello."""
        self.url = self.ctx.programma.verifica_pagina(url)
        self.setWindowTitle(titolo)
        self._togli_vista()
        vista = self._crea_vista(self.url, self)
        if vista is None:
            self.ctx.programma.apri_pagina_nel_browser(self.url)
            self.ctx.messaggio.emit(self.ctx.t("str_lettore_browser"))
            return "browser"
        self.vista = vista
        self._layout.addWidget(vista)
        self.show()
        self.raise_()
        self.activateWindow()
        return "webview"

    def _togli_vista(self) -> None:
        if self.vista is not None:
            self._layout.removeWidget(self.vista)
            self.vista.deleteLater()
            self.vista = None

    def closeEvent(self, evento) -> None:  # noqa: N802
        self._togli_vista()  # chiudere la finestra ferma il video
        super().closeEvent(evento)
