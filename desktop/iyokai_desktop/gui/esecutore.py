"""
desktop/iyokai_desktop/gui/esecutore.py
=======================================
Lancia il lavoro lento (rete, Discord) fuori dalla finestra e consegna l'esito alla finestra stessa, così non si
blocca. `EsecutoreSincrono` fa tutto subito: serve alle prove.
Funzioni coperte: SPEC D.1
"""

from __future__ import annotations

import logging
import threading

from PySide6.QtCore import QObject, Signal

logger = logging.getLogger("iyokai_desktop")


class _Consegna(QObject):
    arrivato = Signal(object, object)  # (funzione da chiamare, valore)


class Esecutore(QObject):
    """`esegui(lavoro, ok, errore)`: `lavoro` gira in un filo a parte; `ok(risultato)` o `errore(eccezione)` nella finestra."""

    def __init__(self) -> None:
        super().__init__()
        self.su_errore_non_gestito = None  # chiamata se non c'è `errore`: la finestra mostra l'errore in basso
        self._consegna = _Consegna()
        self._consegna.arrivato.connect(self._chiama)

    def esegui(self, lavoro, ok=None, errore=None) -> None:
        def corpo() -> None:
            try:
                risultato = lavoro()
            except Exception as e:  # noqa: BLE001 - qualunque errore torna alla finestra, che lo mostra
                self._consegna.arrivato.emit(errore or self.su_errore_non_gestito, e)
            else:
                self._consegna.arrivato.emit(ok, risultato)

        threading.Thread(target=corpo, daemon=True, name="iyokai-lavoro").start()

    @staticmethod
    def _chiama(funzione, valore) -> None:
        if funzione is None:
            return
        try:
            funzione(valore)
        except RuntimeError:
            logger.debug("Esito arrivato a una finestra già chiusa.", exc_info=True)  # il pezzo di finestra non c'è più


class EsecutoreSincrono:
    """Come `Esecutore` ma senza fili: il lavoro e l'esito arrivano subito (per le prove)."""

    su_errore_non_gestito = None

    def esegui(self, lavoro, ok=None, errore=None) -> None:
        try:
            risultato = lavoro()
        except Exception as e:  # noqa: BLE001
            gestore = errore or self.su_errore_non_gestito
            if gestore:
                gestore(e)
            return
        if ok:
            ok(risultato)
