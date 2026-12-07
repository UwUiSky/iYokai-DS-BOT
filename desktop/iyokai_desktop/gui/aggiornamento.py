"""
desktop/iyokai_desktop/gui/aggiornamento.py
===========================================
La barra degli aggiornamenti in cima alla finestra (AG, D163, #108): nuova versione con le novità («Aggiorna ora» / «Più tardi»),
versione sotto la minima (solo «Aggiorna»), scaricamento con avanzamento, «Installazione danneggiata o modificata: reinstalla»
e firma non valida (l'aggiornamento offerto si ignora e si avvisa). Controlla all'avvio e ogni 6 ore. Nessuna logica propria:
tutto passa da `Programma`; l'installatore parte solo dopo i controlli di firma, dimensione e SHA-256.
Funzioni coperte: SPEC D.16
Dipende da: contesto.py, libreria.py, aggiornamenti.py
"""

from __future__ import annotations

from pathlib import Path
from threading import Event

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QProgressBar, QPushButton

from ..aggiornamenti import INTERVALLO_SECONDI
from .pagine import etichetta

PRIMO_CONTROLLO_MS = 5000
CODICI_DI_RETE = ("rete_non_raggiungibile", "nessun_servizio", "http_404", "nessun_rilascio", "troppe_richieste")  # offline o niente da offrire: in silenzio


class _Avanzamento(QObject):
    cambiato = Signal(int)


class BarraAggiornamento(QFrame):
    chiudi_programma = Signal()  # l'installatore è partito: la finestra chiude il programma

    def __init__(self, ctx, timer: bool = True) -> None:
        super().__init__()
        self.ctx = ctx
        self.setProperty("ruolo", "scheda")
        self.esito = None
        self.modo = "nascosta"  # nascosta, disponibile, obbligatorio, scarico, pronto, danneggiata, firma
        self._percorso = None
        self._pronto_per: str | None = None  # la versione dell'installatore già scaricato (resta anche dopo «Più tardi»)
        self._manuale = False  # il controllo l'ha chiesto la persona: anche «sei aggiornato» si dice
        self._ripara = False  # «Reinstalla» premuto: appena arriva l'installatore si scarica
        self._fermati = Event()
        self._avanza = _Avanzamento()
        self.testo = etichetta()
        self.avanzamento = QProgressBar()
        self.avanzamento.setRange(0, 100)
        self.principale, self.secondario = QPushButton(), QPushButton()
        self.principale.setProperty("ruolo", "primario")
        riga = QHBoxLayout(self)
        riga.addWidget(self.testo, 1)
        riga.addWidget(self.avanzamento)
        riga.addWidget(self.principale)
        riga.addWidget(self.secondario)
        self.principale.clicked.connect(self._principale)
        self.secondario.clicked.connect(self.nascondi)
        self._avanza.cambiato.connect(self.avanzamento.setValue)
        ctx.lingua_cambiata.connect(self._disegna)
        ctx.problema_installazione.connect(self._problema)
        ctx.controlla_aggiornamenti.connect(lambda: self.controlla(manuale=True))
        self.timer = QTimer(self)
        self.timer.setInterval(INTERVALLO_SECONDI * 1000)
        self.timer.timeout.connect(self.controlla)
        if timer:
            self.timer.start()
            QTimer.singleShot(PRIMO_CONTROLLO_MS, self.avvio)
        self._disegna()

    # ------------------------------------------------ stato
    def _imposta(self, modo: str) -> None:
        self.modo = modo
        self._disegna()

    def nascondi(self) -> None:
        self._imposta("nascosta")

    def _disegna(self) -> None:
        t = self.ctx.t
        modo, e = self.modo, self.esito
        self.setVisible(modo != "nascosta")
        self.avanzamento.setVisible(modo == "scarico")
        self.principale.setVisible(modo in ("disponibile", "obbligatorio", "pronto", "danneggiata"))
        self.secondario.setVisible(modo in ("disponibile", "pronto", "firma"))
        self.secondario.setText(t("agg_piu_tardi") if modo != "firma" else t("agg_chiudi"))
        versione = e.versione if e else ""
        note = f"\n{e.note}" if e and e.note else ""
        if modo == "disponibile":
            self.testo.setText(t("agg_disponibile", versione=versione) + note)
            self.principale.setText(t("agg_aggiorna"))
        elif modo == "obbligatorio":
            self.testo.setText(t("agg_obbligatorio", versione=versione) + note)
            self.principale.setText(t("agg_aggiorna"))
        elif modo == "scarico":
            self.testo.setText(t("agg_scarico"))
        elif modo == "pronto":
            self.testo.setText(t("agg_pronto", versione=versione))
            self.principale.setText(t("agg_installa"))
        elif modo == "danneggiata":
            self.testo.setText(t("agg_danneggiata"))
            self.principale.setText(t("agg_ripara"))
        elif modo == "firma":
            self.testo.setText(t("agg_firma_non_valida"))

    # ------------------------------------------------ controlli
    def avvio(self) -> None:
        """All'avvio: prima i file installati, poi la nuova versione."""
        self.ctx.esecutore.esegui(self.ctx.programma.verifica_installazione, self._integrita, self.ctx.mostra_errore)

    def _integrita(self, esito) -> None:
        if not esito.ok:
            self._imposta("danneggiata")
        self.controlla()

    def controlla(self, reinstalla: bool = False, manuale: bool = False) -> None:
        if self.modo in ("scarico", "pronto"):
            return
        self._manuale = manuale
        self.ctx.esecutore.esegui(lambda: self.ctx.programma.controlla_aggiornamento(reinstalla), self._esito, self._errore_controllo)

    def _esito(self, esito) -> None:
        if esito.stato == "aggiornato":
            if self._manuale:
                self.ctx.messaggio.emit(self.ctx.t("agg_aggiornato", versione=esito.versione))
            if self.modo in ("disponibile", "obbligatorio"):
                self._imposta("nascosta")
            return
        self.esito = esito
        if self._ripara:
            self._ripara = False
            self._scarica()
            return
        if esito.stato == "obbligatorio":
            self._imposta("obbligatorio")
        elif self.modo != "danneggiata":
            self._imposta("disponibile")
            if self.ctx.imp.aggiornamenti()["automatico"]:
                self._scarica()  # automatico: lo scarica subito, l'installazione parte solo con «Installa e riavvia»

    def _errore_controllo(self, errore: Exception) -> None:
        codice = getattr(errore, "codice", "")
        if codice in ("firma_non_valida", "manifesto_non_valido", "manifesto_vecchio"):
            self._imposta("firma")  # un aggiornamento che non si può controllare si ignora, ma si dice
        elif codice not in CODICI_DI_RETE or self._manuale:
            self.ctx.mostra_errore(errore)

    def _problema(self, codice: str) -> None:
        """Il servizio ha rifiutato questa versione (426, 403) o i file non tornano: si cerca l'installatore giusto."""
        if codice == "aggiornamento_richiesto":
            self.controlla()
        else:
            self._imposta("danneggiata")

    # ------------------------------------------------ scarico e installazione
    def _principale(self) -> None:
        if self.modo == "pronto" and self._percorso:
            self._installa()
        elif self.modo == "danneggiata" and (self.esito is None or self.esito.file is None or self.esito.stato == "aggiornato"):
            self._ripara = True
            self.controlla(reinstalla=True)
        else:
            self._scarica()

    def _scarica(self) -> None:
        if self.esito is None or self.esito.file is None:
            return
        self._fermati.clear()
        self._avanza.cambiato.emit(0)
        precedente = self.modo
        self._imposta("scarico")
        esito = self.esito

        def avanza(fatti: int, totale: int) -> None:
            self._avanza.cambiato.emit(int(fatti * 100 / max(1, totale)))

        def fatto(percorso) -> None:
            self._percorso, self._pronto_per = percorso, esito.versione
            obbligatorio = esito.stato == "obbligatorio" or precedente == "danneggiata"
            self._imposta("pronto")
            if obbligatorio:
                self._installa()  # sotto la minima, o da riparare: nessuna scelta da fare

        def fallito(errore: Exception) -> None:
            self._imposta(precedente if precedente != "scarico" else "disponibile")
            self.ctx.mostra_errore(errore)

        if self._percorso is not None and self._pronto_per == esito.versione and Path(self._percorso).is_file():
            fatto(self._percorso)  # dopo «Più tardi» il file pronto c'è già: non si riscarica
            return
        self.ctx.esecutore.esegui(lambda: self.ctx.programma.scarica_aggiornamento(esito, avanza, self._fermati), fatto, fallito)

    def _installa(self) -> None:
        percorso, self._percorso = self._percorso, None
        if percorso is None:
            return
        try:
            self.ctx.programma.installa_aggiornamento(percorso)
        except OSError as errore:
            self._imposta("danneggiata")
            self.ctx.mostra_errore(errore)
            return
        self.chiudi_programma.emit()

    def ferma(self) -> None:
        self._fermati.set()
        self.timer.stop()
