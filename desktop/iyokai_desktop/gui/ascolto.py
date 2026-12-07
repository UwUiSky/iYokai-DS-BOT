"""
desktop/iyokai_desktop/gui/ascolto.py
=====================================
Ascolta gli avvisi del servizio in un filo a parte (attesa lunga, 3 richieste al minuto) e li passa alla finestra uno
a uno. Se la rete cade riprova dopo 30 secondi; se il codice non vale più, o il servizio rifiuta (403, 426), si ferma e lo dice. Ricorda l'ultimo avviso
visto, così al riavvio non rimostra i vecchi.
Funzioni coperte: SPEC D.5
Dipende da: libreria.py
"""

from __future__ import annotations

import logging
import threading

from PySide6.QtCore import QObject, Signal

from ..servizio import ErroreServizio

logger = logging.getLogger("iyokai_desktop")
ATTESA_RETE = 30.0
ATTESA_SERVIZIO = 20
# il codice non vale più o il servizio ci rifiuta (403: account o licenza; 426: versione troppo vecchia): insistere ogni 30 secondi non serve
CODICI_CHE_FERMANO = ("token_non_valido", "token_revocato", "nessun_codice", "nessun_servizio", "account_bloccato", "licenza_revocata", "aggiornamento_richiesto")


class AscoltoAvvisi(QObject):
    arrivato = Signal(object)  # un avviso (dict)
    fallito = Signal(object)  # ErroreServizio che non si risolve da solo (codice non valido)

    def __init__(self, programma, attesa_rete: float = ATTESA_RETE) -> None:
        super().__init__()
        self._programma = programma
        self._attesa_rete = attesa_rete
        self._fermati = threading.Event()
        self._filo: threading.Thread | None = None

    def avvia(self) -> None:
        if self._filo and self._filo.is_alive():
            return
        self._fermati.clear()
        self._filo = threading.Thread(target=self._ciclo, daemon=True, name="iyokai-avvisi")
        self._filo.start()

    def ferma(self) -> None:
        self._fermati.set()

    def un_giro(self, attesa: int = ATTESA_SERVIZIO) -> int:
        """Chiede gli avvisi nuovi, li emette e segna l'ultimo visto. Ritorna quanti ne sono arrivati."""
        imp = self._programma.imp
        ultimo = imp.ultimo_evento()
        eventi = self._programma.servizio().eventi(dopo=ultimo, attesa=attesa)
        for evento in eventi:
            self.arrivato.emit(evento)
            ultimo = max(ultimo, int(evento["id"]))
        if eventi:
            imp.imposta_ultimo_evento(ultimo)
        return len(eventi)

    def _ciclo(self) -> None:
        while not self._fermati.is_set():
            try:
                self.un_giro()
            except ErroreServizio as errore:
                if errore.codice in CODICI_CHE_FERMANO or errore.stato in (403, 426):
                    self.fallito.emit(errore)
                    return
                self._fermati.wait(self._attesa_rete)
            except Exception:  # noqa: BLE001 - un errore storto non deve fermare per sempre l'ascolto
                logger.warning("Giro degli avvisi non riuscito.", exc_info=True)
                self._fermati.wait(self._attesa_rete)
