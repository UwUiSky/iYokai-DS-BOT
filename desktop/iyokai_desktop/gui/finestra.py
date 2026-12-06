"""
desktop/iyokai_desktop/gui/finestra.py
======================================
La finestra principale: barra laterale con le pagine (Home, Avvisi, Streamer, Clip, Tornei, Comandi, Wiki, Stato, Strumenti, Dispositivi, Impostazioni),
pagina di collegamento alla prima apertura, icona nella barra delle notifiche, avvisi in tempo reale con notifiche
(native su Windows, messaggi della barra altrove) e tasti rapidi. Chiudere la finestra la nasconde nella barra; «Esci»
dal menu chiude il programma. Nessuna logica propria: tutto passa da `Programma`.
Funzioni coperte: SPEC D.1-D.10, D.13-D.15
Dipende da: contesto.py, pagine/, tray.py, windows.py, ascolto.py
"""

from __future__ import annotations

from PySide6.QtCore import QTimer, Signal
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QApplication, QHBoxLayout, QListWidget, QMainWindow, QStackedWidget, QVBoxLayout, QWidget

from . import windows
from ..notifiche import canale_dall_avviso
from .aggiornamento import BarraAggiornamento
from .ascolto import AscoltoAvvisi
from .pagine.avvisi import PaginaAvvisi
from .pagine.clip import PaginaClip
from .pagine.collegamento import PaginaCollegamento
from .pagine.comandi import PaginaComandi
from .pagine.dispositivi import PaginaDispositivi
from .pagine.home import PaginaHome
from .pagine.impostazioni import PaginaImpostazioni
from .pagine.stato import PaginaStato
from .pagine.streamer import SITI, PaginaStreamer
from .pagine.strumenti import PaginaStrumenti
from .pagine.tornei import PaginaTornei
from .pagine.wiki import PaginaWiki
from .tray import Tray, icona

PAGINE = ("home", "avvisi", "streamer", "clip", "tornei", "comandi", "wiki", "stato", "strumenti", "dispositivi", "impostazioni")
INTERVALLO_RIEPILOGO_MS = 60_000


class FinestraPrincipale(QMainWindow):
    _toast_clic = Signal(str, int)  # dal filo di Windows alla finestra: (azione, numero dell'avviso)

    def __init__(self, ctx, con_tray: bool = True, ascolta: bool = True, tasti: windows.TastiGlobali | None = None, toast=None) -> None:
        super().__init__()
        self.ctx = ctx
        self.setWindowIcon(icona(0))
        self._esco = False
        self.tray = Tray(ctx, self) if con_tray and Tray.disponibile() else None
        self.tasti = tasti or windows.TastiGlobali()
        self.toast = toast or windows.ToastWindows(lambda azione, numero: self._toast_clic.emit(azione, numero))
        self.ascolto = AscoltoAvvisi(ctx.programma) if ascolta else None

        self.collegamento = PaginaCollegamento(ctx)
        self.pagine = {
            "home": PaginaHome(ctx), "avvisi": PaginaAvvisi(ctx), "streamer": PaginaStreamer(ctx), "clip": PaginaClip(ctx), "tornei": PaginaTornei(ctx),
            "comandi": PaginaComandi(ctx), "wiki": PaginaWiki(ctx), "stato": PaginaStato(ctx), "strumenti": PaginaStrumenti(ctx),
            "dispositivi": PaginaDispositivi(ctx), "impostazioni": PaginaImpostazioni(ctx),
        }
        self.navigazione = QListWidget()
        self.navigazione.setObjectName("navigazione")
        self.navigazione.setFixedWidth(190)
        self.corpo = QStackedWidget()
        for nome in PAGINE:
            self.navigazione.addItem("")
            self.corpo.addWidget(self.pagine[nome])
        guscio = QWidget()
        riga = QHBoxLayout(guscio)
        riga.setContentsMargins(0, 0, 0, 0)
        riga.setSpacing(0)
        riga.addWidget(self.navigazione)
        riga.addWidget(self.corpo, 1)
        self.radice = QStackedWidget()
        self.radice.addWidget(self.collegamento)  # 0
        self.radice.addWidget(guscio)  # 1
        self.aggiornamento = BarraAggiornamento(ctx, timer=ascolta)  # AG: nuova versione, minima, installazione da reinstallare
        centro = QWidget()
        colonna = QVBoxLayout(centro)
        colonna.setContentsMargins(0, 0, 0, 0)
        colonna.setSpacing(0)
        colonna.addWidget(self.aggiornamento)
        colonna.addWidget(self.radice, 1)
        self.setCentralWidget(centro)
        self.aggiornamento.chiudi_programma.connect(self.esci)
        self.resize(980, 640)
        self.timer_riepilogo = QTimer(self)
        self.timer_riepilogo.setInterval(INTERVALLO_RIEPILOGO_MS)
        self.timer_riepilogo.timeout.connect(self.pagine["home"].mostra)

        self.navigazione.currentRowChanged.connect(self._cambia_pagina)
        self.collegamento.collegato.connect(self._collegato)
        self.pagine["dispositivi"].scollegato.connect(lambda: self._collegamento_cambiato(False))
        self.pagine["impostazioni"].tasto_cambiato.connect(lambda nome, testo: self.registra_tasto(nome, testo))
        self.pagine["impostazioni"].servizio_cambiato.connect(self.collegamento.mostra)
        self.pagine["avvisi"].cambiati.connect(lambda _n, titoli: self.pagine["home"].mostra_ultimi(titoli))
        ctx.collegamento_cambiato.connect(self._collegamento_cambiato)
        ctx.messaggio.connect(lambda testo: self.statusBar().showMessage(testo, 8000))
        ctx.lingua_cambiata.connect(self.ritraduci)
        ctx.nuovo_avviso.connect(self.nuovo_avviso)
        ctx.guarda_streamer.connect(lambda _p, _c: self.mostra_finestra("streamer"))
        self._toast_clic.connect(self._azione_toast)
        if self.tray:
            self.tray.apri_richiesto.connect(self.mostra_finestra)
            self.tray.esci_richiesto.connect(self.esci)
            self.tray.messageClicked.connect(lambda: self.mostra_finestra("avvisi"))
            self.tray.show()
        if self.ascolto:
            self.ascolto.arrivato.connect(ctx.nuovo_avviso.emit)
            self.ascolto.fallito.connect(ctx.mostra_errore)
        self.statusBar().addPermanentWidget(self.pagine["tornei"].indicatore)  # moduli accesi e registrazione: sempre sotto gli occhi (D166)
        if self.tray:
            self.pagine["tornei"].indicatori_cambiati.connect(self.tray.imposta_moduli)
        if ascolta:
            self.pagine["tornei"].avvia_timer()
        self.pagine["clip"].salvata.connect(self._clip_salvata)
        self.pagine["clip"].segnata.connect(self._momento_segnato)
        self.pagine["clip"].buffer_cambiato.connect(self.registra_tasti_clip)
        self.ritraduci()
        self.aggiorna_collegamento()
        self.pagine["clip"].riprendi()  # il buffer riparte da solo se la persona l'aveva acceso

    # ------------------------------------------------ testi e pagine
    def ritraduci(self) -> None:
        t = self.ctx.t
        self.setWindowTitle(t("app_nome"))
        for i, nome in enumerate(PAGINE):
            self.navigazione.item(i).setText(t(f"nav_{nome}"))

    def _cambia_pagina(self, riga: int) -> None:
        if 0 <= riga < len(PAGINE):
            self.corpo.setCurrentIndex(riga)
            self.pagine[PAGINE[riga]].mostra()

    def vai(self, nome: str) -> None:
        self.navigazione.setCurrentRow(PAGINE.index(nome))

    def mostra_finestra(self, pagina: str | None = None) -> None:
        if pagina in PAGINE and self.ctx.e_collegato():
            self.vai(pagina)
        self.showNormal()
        self.raise_()
        self.activateWindow()

    # ------------------------------------------------ collegamento
    def aggiorna_collegamento(self) -> None:
        """Pagina di collegamento se manca il codice, altrimenti le pagine; accende o spegne ascolto, riepilogo e tasti."""
        if self.ctx.e_collegato():
            self.radice.setCurrentIndex(1)
            if self.navigazione.currentRow() < 0:
                self.navigazione.setCurrentRow(0)
            else:
                self._cambia_pagina(self.navigazione.currentRow())
            self.pagine["avvisi"].mostra()
            self.timer_riepilogo.start()
            if self.ascolto:
                self.ascolto.avvia()
            self.registra_tutti_i_tasti()
        else:
            self.radice.setCurrentIndex(0)
            self.collegamento.mostra()
            self.timer_riepilogo.stop()
            if self.ascolto:
                self.ascolto.ferma()
            self.tasti.libera_tutti()

    def _collegato(self, nome: str) -> None:
        self.ctx.messaggio.emit(self.ctx.t("coll_collegato", nome=nome))
        self.aggiorna_collegamento()

    def _collegamento_cambiato(self, collegato: bool) -> None:
        if not collegato:
            self.ctx.programma.scollega()  # un codice che non vale più non serve a niente: via dal PC
        self.aggiorna_collegamento()

    # ------------------------------------------------ avvisi e notifiche
    def nuovo_avviso(self, evento: dict) -> None:
        self.pagine["avvisi"].aggiungi(evento)
        if self.ctx.imp.flag("non_disturbare"):
            return
        self.notifica(evento)

    def notifica(self, evento: dict) -> None:
        titolo, testo = self.ctx.titolo_avviso(evento), (evento.get("testo") or "")[:200]
        t = self.ctx.t
        canale = canale_dall_avviso(evento)
        if canale is None:
            fatto = self.toast.mostra(titolo, testo, int(evento.get("id", 0)), t("toast_apri"), t("toast_letto"))
        else:  # una diretta: «Guarda» e «Apri su Twitch/Kick» al posto di «Apri»
            fatto = self.toast.mostra(titolo, testo, int(evento.get("id", 0)), t("toast_guarda"), t("toast_letto"), extra=[(t("toast_apri_su", sito=SITI[canale[0]]), "apri_sito")])
        if fatto:
            return
        if self.tray:
            self.tray.showMessage(titolo, testo, icona(0), 8000)

    def _azione_toast(self, azione: str, numero: int) -> None:
        avvisi = self.pagine["avvisi"]
        if azione == "letto":
            avvisi.segna_per_numero(numero)
            return
        evento = next((e for e in avvisi.eventi if int(e.get("id", 0)) == numero), None)
        canale = canale_dall_avviso(evento) if evento is not None else None
        if canale is not None and azione in ("apri", "apri_sito"):
            avvisi.segna([evento])
            if azione == "apri":
                self.ctx.guarda_streamer.emit(*canale)
            else:
                self.pagine["streamer"].apri_su(*canale)
            return
        if azione == "apri" and evento is not None and avvisi.apri_avviso(evento):
            return
        self.mostra_finestra("avvisi")

    # ------------------------------------------------ tasti rapidi
    def registra_tutti_i_tasti(self) -> None:
        for nome, testo in self.ctx.imp.tasti().items():
            if nome not in windows.TASTI_CLIP:
                self.registra_tasto(nome, testo)
        self.registra_tasti_clip()

    def registra_tasti_clip(self) -> None:
        """
        Clip rapida e momenti salienti (di base F10 e F11, da soli) rubano il tasto a tutto il sistema, F11 serve ai browser: si
        registrano solo mentre il buffer è acceso e si liberano quando si spegne (o se il PC non è collegato).
        """
        accesi = self.ctx.e_collegato() and self.ctx.programma.clip_attiva()
        for nome, testo in self.ctx.imp.tasti().items():
            if nome in windows.TASTI_CLIP:
                if accesi:
                    self.registra_tasto(nome, testo)
                else:
                    self.tasti.libera(nome)

    def registra_tasto(self, nome: str, testo: str) -> bool:
        if nome in windows.TASTI_CLIP and not self.ctx.programma.clip_attiva():
            return False  # cambiato un tasto delle clip a buffer spento: si registrerà all'accensione
        azioni = {"apri": self.mostra_finestra, "traduci": self.traduci_appunti, "clip": self.pagine["clip"].salva_ora, "salienti": self.pagine["clip"].salienti_premuto}
        ok = self.tasti.registra(nome, testo, azioni[nome])
        if not ok and windows.e_windows():
            self.ctx.messaggio.emit(self.ctx.t("tasto_occupato", tasto=testo))
        return ok

    def traduci_appunti(self) -> None:
        """Tasto rapido: traduce il testo degli appunti nella lingua scelta in Strumenti e rimette il risultato negli appunti."""
        testo = self.ctx.appunti.testo().strip()
        if not testo:
            self.ctx.messaggio.emit(self.ctx.t("err_appunti_vuoti"))
            return
        lingua = self.pagine["strumenti"].lingua.currentData()
        self.ctx.esecutore.esegui(lambda: self.ctx.programma.traduci(testo, lingua), self._tradotto_dai_tasti, self.ctx.mostra_errore)

    def _tradotto_dai_tasti(self, testo: str) -> None:
        self.ctx.appunti.imposta(testo)
        titolo = self.ctx.t("tradotto_negli_appunti")
        if self.tray:
            self.tray.showMessage(titolo, testo[:200], icona(0), 5000)
        self.ctx.messaggio.emit(titolo)

    def _clip_salvata(self, dati: dict) -> None:
        """Il tasto rapido «salva clip» lavora a gioco aperto: una notifica discreta dice che è fatta."""
        if self.tray and not self.ctx.imp.flag("non_disturbare"):
            self.tray.showMessage(self.ctx.t("clip_titolo"), self.ctx.t("clip_salvata", titolo=dati["titolo"]), icona(0), 4000)

    def _momento_segnato(self, sessione: dict) -> None:
        """Sopra un gioco a schermo intero l'editor non si apre: una notifica discreta dice che il momento è segnato."""
        if self.tray and not self.ctx.imp.flag("non_disturbare"):
            self.tray.showMessage(self.ctx.t("clip_titolo"), self.ctx.t("clip_saliente_segnato", n=len(sessione["segnalibri"])), icona(0), 4000)

    # ------------------------------------------------ chiusura
    def closeEvent(self, evento: QCloseEvent) -> None:  # noqa: N802
        """Con la barra delle notifiche la X nasconde la finestra; senza barra chiude il programma."""
        if self.tray and self.tray.isVisible() and not self._esco:
            evento.ignore()
            self.hide()
            return
        self._ferma_tutto()
        evento.accept()

    def esci(self) -> None:
        self._esco = True
        self._ferma_tutto()
        self.close()
        QApplication.quit()

    def _ferma_tutto(self) -> None:
        self.timer_riepilogo.stop()
        if self.ascolto:
            self.ascolto.ferma()
        self.pagine["stato"].ferma_la_rotazione()
        self.pagine["clip"].ferma()
        self.pagine["tornei"].ferma()
        self.aggiornamento.ferma()
        self.collegamento.ferma()
        self.tasti.libera_tutti()
        if self.tray:
            self.tray.hide()
