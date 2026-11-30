"""
desktop/iyokai_desktop/gui/istanza.py
=====================================
Istanza unica: se il programma è già aperto, la seconda copia lo dice alla prima («apri») ed esce. Usa un canale locale
di Qt (named pipe su Windows, socket locale altrove), con un nome diverso per ogni persona del computer. Funziona anche
se l'altra copia è rimasta bloccata a metà: se nessuno risponde, il canale vecchio si toglie e si riparte.
Funzioni coperte: SPEC D.1
"""

from __future__ import annotations

import getpass

from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket

ATTESA_MS = 800


def nome_canale(persona: str | None = None) -> str:
    try:
        persona = persona or getpass.getuser()
    except Exception:  # noqa: BLE001 - nessun nome utente (container): un nome fisso
        persona = "utente"
    return "iyokai-desktop-" + "".join(c for c in persona if c.isalnum())[:40]


class IstanzaUnica(QObject):
    apri_richiesto = Signal()

    def __init__(self, nome: str | None = None) -> None:
        super().__init__()
        self.nome = nome or nome_canale()
        self._server: QLocalServer | None = None

    def sono_la_prima(self) -> bool:
        """True se questa è la prima copia (resta in ascolto). False se un'altra c'è già: le è stato detto di aprirsi."""
        socket = QLocalSocket()
        socket.connectToServer(self.nome)
        if socket.waitForConnected(ATTESA_MS):
            socket.write(b"apri")
            socket.waitForBytesWritten(ATTESA_MS)
            socket.disconnectFromServer()
            return False
        QLocalServer.removeServer(self.nome)  # un canale rimasto da una chiusura storta
        self._server = QLocalServer(self)
        self._server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)  # solo la persona che lo apre
        if not self._server.listen(self.nome):
            return True  # non si riesce ad ascoltare: meglio partire che non partire
        self._server.newConnection.connect(self._connessione)
        return True

    def _connessione(self) -> None:
        while self._server and self._server.hasPendingConnections():
            socket = self._server.nextPendingConnection()
            socket.waitForReadyRead(200)
            if bytes(socket.read(16)) == b"apri":
                self.apri_richiesto.emit()
            socket.disconnectFromServer()
            socket.deleteLater()

    def chiudi(self) -> None:
        if self._server:
            self._server.close()
            self._server = None
