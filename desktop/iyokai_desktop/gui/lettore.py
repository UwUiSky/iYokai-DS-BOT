"""
desktop/iyokai_desktop/gui/lettore.py
=====================================
La finestra del lettore: carica una pagina https del pannello (`/hub/guarda/...` o `/hub/griglia`) con QtWebView (su
Windows il motore è WebView2). Niente altro sopra il lettore (regola di Twitch). Se QtWebView manca o non parte, la
stessa pagina si apre nel browser. Mai file://, mai localhost: l'indirizzo passa da `pagina_del_pannello`. La navigazione
resta sull'origine del pannello: i link che escono si aprono nel browser di sistema (solo https).
Funzioni coperte: SPEC D.13
Dipende da: libreria.py (pagina_del_pannello, origine_del_pannello)
"""

from __future__ import annotations

import logging

from PySide6.QtWidgets import QVBoxLayout, QWidget

from ..libreria import origine_del_pannello

logger = logging.getLogger("iyokai_desktop")

LARGHEZZA_MIN, ALTEZZA_MIN = 480, 360  # Twitch: il video almeno 400x300
# La pagina principale può andare solo sull'origine del pannello (`origine`); ogni altra va all'esterno (segnale `fuori`) e qui si ferma.
# I riquadri interni (il video di Twitch o Kick) non sono la pagina principale: si caricano. Senza `origine` non si naviga.
QML = b"""
import QtQuick
import QtWebView
Item {
    id: radice
    property url indirizzo: ""
    property string origine: ""
    signal fuori(string indirizzo)
    WebView {
        anchors.fill: parent
        url: radice.indirizzo
        onNavigationRequested: function(richiesta) {
            var dove = richiesta.url.toString().toLowerCase()
            if (!richiesta.isMainFrame || (radice.origine !== "" && dove.indexOf(radice.origine) === 0)) {
                richiesta.action = WebView.AcceptRequest
                return
            }
            richiesta.action = WebView.IgnoreRequest
            radice.fuori(richiesta.url.toString())
        }
    }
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


def vista_webview(url: str, genitore: QWidget, origine: str = "", fuori=None) -> QWidget | None:
    """
    Il widget con il lettore dentro, o None se QtWebView manca o non parte (si ripiega sul browser). `origine`: l'unico sito su cui la pagina
    può navigare; `fuori(indirizzo)`: chiamata per ogni altro indirizzo (si apre nel browser di sistema, mai qui dentro).
    """
    try:
        from PySide6.QtCore import QObject, SIGNAL, QUrl as _Url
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
        radice.setProperty("origine", origine)
        if fuori is not None:
            try:
                QObject.connect(radice, SIGNAL("fuori(QString)"), fuori)
            except (TypeError, RuntimeError):  # non si riesce ad ascoltare: i link esterni restano bloccati (nessun danno)
                logger.info("Il lettore non può ascoltare i link esterni: restano bloccati.", exc_info=True)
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
        self._crea_vista = crea_vista or self._vista_vera
        self.vista: QWidget | None = None
        self.url = ""
        self.setMinimumSize(LARGHEZZA_MIN, ALTEZZA_MIN)
        self.resize(1100, 680)
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)  # niente sopra il lettore

    def _vista_vera(self, url: str, genitore: QWidget) -> QWidget | None:
        origine = origine_del_pannello(self.ctx.programma.imp.leggi("servizio") or "")
        return vista_webview(url, genitore, origine, self.link_esterno)

    def link_esterno(self, indirizzo: str) -> bool:
        """La pagina ha provato a uscire dal pannello (un link, un reindirizzamento): resta fuori e, se è https, si apre nel browser di sistema."""
        return self.ctx.programma.apri_link_esterno(indirizzo)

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
