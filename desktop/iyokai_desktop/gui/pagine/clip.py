"""
desktop/iyokai_desktop/gui/pagine/clip.py
=========================================
Pagina «Clip»: registrazione in memoria (durata, fotogrammi, fonte, codificatore, audio del PC e microfono su tracce
separate), tasto «salva clip», galleria locale con editor semplice (titolo, taglio, miniatura) e condivisione tramite il
bot (server e canale scelti tra quelli dove si può scrivere, compressione sotto 100 MB, link da copiare). Oltre il limite
spiega perché e propone le alternative invece di caricare. Nessuna rete e nessun ffmpeg qui: tutto passa da `Programma`.
Funzioni coperte: SPEC D.14
Dipende da: libreria.py, clip.py
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QComboBox, QDoubleSpinBox, QFileDialog, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem, QProgressBar, QPushButton, QTabBar, QVBoxLayout, QWidget,
)

from ... import clip
from ...clip import ErroreClip
from ...clip_windows import e_windows
from . import Pagina, etichetta

VISTE = ("registrazione", "galleria")
GIRO_BUFFER_MS = 10_000  # ogni quanto si tolgono i segmenti vecchi del buffer
MB = 1024 * 1024


class PaginaClip(Pagina):
    avanzato = Signal(int)  # percentuale di invio, dal filo di lavoro alla finestra
    salvata = Signal(dict)  # una clip nuova è nella galleria (dal tasto rapido o dal bottone)

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self.clip_elenco: list[dict] = []
        self.destinazioni: list[dict] = []
        self.cerca_conferma: str | None = None  # la clip per cui «Elimina» attende il secondo clic
        self.chiedi_cartella = self._chiedi_cartella
        self.apri_nel_sistema = lambda percorso: QDesktopServices.openUrl(QUrl.fromLocalFile(str(percorso)))
        self.timer_buffer = QTimer(self)
        self.timer_buffer.setInterval(GIRO_BUFFER_MS)
        self.timer_buffer.timeout.connect(self._giro_buffer)

        self.titolo = etichetta("titolo")
        self.viste = QTabBar()
        for _ in VISTE:
            self.viste.addTab("")
        self.esito = etichetta("secondario")

        # ---- registrazione
        self.stato = etichetta()
        self.nota_windows = etichetta("secondario")
        self.btn_avvia, self.btn_salva_ora, self.btn_cartella = QPushButton(), QPushButton(), QPushButton()
        self.durata, self.fps, self.fonte, self.codificatore, self.audio_pc, self.microfono = (QComboBox() for _ in range(6))
        for secondi in clip.DURATE:
            self.durata.addItem("", secondi)
        for f in clip.FPS_AMMESSI:
            self.fps.addItem(str(f), f)
        for fonte in clip.FONTI:
            self.fonte.addItem("", fonte)
        self.cartella = etichetta("secondario")
        self.nota_tasto, self.nota_audio = etichetta("secondario"), etichetta("secondario")
        self.l_durata, self.l_fps, self.l_fonte, self.l_codificatore, self.l_audio, self.l_microfono = (etichetta("secondario") for _ in range(6))
        registrazione = QWidget()
        r = QVBoxLayout(registrazione)
        r.setContentsMargins(0, 8, 0, 0)
        for w in (self.stato, self.nota_windows):
            r.addWidget(w)
        riga = QHBoxLayout()
        riga.addWidget(self.btn_avvia)
        riga.addWidget(self.btn_salva_ora)
        riga.addStretch(1)
        r.addLayout(riga)
        for etichetta_, scelta in ((self.l_durata, self.durata), (self.l_fps, self.fps), (self.l_fonte, self.fonte), (self.l_codificatore, self.codificatore),
                                   (self.l_audio, self.audio_pc), (self.l_microfono, self.microfono)):
            r.addWidget(etichetta_)
            r.addWidget(scelta)
        r.addWidget(self.nota_audio)
        r.addWidget(self.cartella)
        r.addWidget(self.btn_cartella)
        r.addWidget(self.nota_tasto)
        r.addStretch(1)

        # ---- galleria, editor e condivisione
        self.elenco = QListWidget()
        self.titolo_clip = QLineEdit()
        self.titolo_clip.setMaxLength(100)
        self.inizio, self.fine, self.secondo_miniatura = (QDoubleSpinBox() for _ in range(3))
        for spin in (self.inizio, self.fine, self.secondo_miniatura):
            spin.setDecimals(1)
            spin.setRange(0, 100000)
        self.l_titolo_clip, self.l_inizio, self.l_fine, self.l_miniatura = (etichetta("secondario") for _ in range(4))
        self.btn_titolo, self.btn_taglia, self.btn_miniatura, self.btn_apri, self.btn_elimina = (QPushButton() for _ in range(5))
        self.titolo_condividi = etichetta("titolo")
        self.server, self.canale = QComboBox(), QComboBox()
        self.l_server, self.l_canale = etichetta("secondario"), etichetta("secondario")
        self.btn_condividi, self.btn_copia = QPushButton(), QPushButton()
        self.progresso = QProgressBar()
        self.progresso.setRange(0, 100)
        self.progresso.setVisible(False)
        self.link = QLineEdit()
        self.link.setReadOnly(True)
        self.l_link = etichetta("secondario")
        galleria = QWidget()
        g = QVBoxLayout(galleria)
        g.setContentsMargins(0, 8, 0, 0)
        g.addWidget(self.elenco, 1)
        for e, w in ((self.l_titolo_clip, self.titolo_clip),):
            g.addWidget(e)
            g.addWidget(w)
        tempi = QHBoxLayout()
        for e, w in ((self.l_inizio, self.inizio), (self.l_fine, self.fine), (self.l_miniatura, self.secondo_miniatura)):
            tempi.addWidget(e)
            tempi.addWidget(w)
        g.addLayout(tempi)
        azioni = QHBoxLayout()
        for w in (self.btn_titolo, self.btn_taglia, self.btn_miniatura, self.btn_apri, self.btn_elimina):
            azioni.addWidget(w)
        g.addLayout(azioni)
        g.addWidget(self.titolo_condividi)
        scelte = QHBoxLayout()
        for e, w in ((self.l_server, self.server), (self.l_canale, self.canale)):
            scelte.addWidget(e)
            scelte.addWidget(w, 1)
        g.addLayout(scelte)
        g.addWidget(self.btn_condividi)
        g.addWidget(self.progresso)
        g.addWidget(self.l_link)
        riga_link = QHBoxLayout()
        riga_link.addWidget(self.link, 1)
        riga_link.addWidget(self.btn_copia)
        g.addLayout(riga_link)

        from PySide6.QtWidgets import QStackedWidget

        self.corpo = QStackedWidget()
        self.corpo.addWidget(registrazione)
        self.corpo.addWidget(galleria)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        for w in (self.titolo, self.viste, self.corpo, self.esito):
            layout.addWidget(w)

        self.viste.currentChanged.connect(self.corpo.setCurrentIndex)
        self.avanzato.connect(self._avanzato)
        self.btn_avvia.clicked.connect(self.accendi_o_spegni)
        self.btn_salva_ora.clicked.connect(self.salva_ora)
        self.btn_cartella.clicked.connect(self.cambia_cartella)
        for scelta in (self.durata, self.fps, self.fonte, self.codificatore, self.audio_pc, self.microfono):
            scelta.activated.connect(self._impostazione_cambiata)
        self.elenco.currentRowChanged.connect(self._selezionata)
        self.btn_titolo.clicked.connect(self.salva_titolo)
        self.btn_taglia.clicked.connect(self.taglia)
        self.btn_miniatura.clicked.connect(self.aggiorna_miniatura)
        self.btn_apri.clicked.connect(self.apri_cartella)
        self.btn_elimina.clicked.connect(self.elimina)
        self.server.activated.connect(self._riempi_canali)
        self.btn_condividi.clicked.connect(self.condividi)
        self.btn_copia.clicked.connect(self.copia_link)
        self.ritraduci()

    # ------------------------------------------------ testi
    def ritraduci(self) -> None:
        t = self.ctx.t
        self.titolo.setText(t("clip_titolo"))
        for i, vista in enumerate(VISTE):
            self.viste.setTabText(i, t(f"clip_vista_{vista}"))
        for i, secondi in enumerate(clip.DURATE):
            self.durata.setItemText(i, t("clip_durata_valore", n=secondi))
        for i, fonte in enumerate(clip.FONTI):
            self.fonte.setItemText(i, t(f"clip_fonte_{fonte}"))
        for e, chiave in ((self.l_durata, "clip_durata"), (self.l_fps, "clip_fps"), (self.l_fonte, "clip_fonte"), (self.l_codificatore, "clip_codificatore"),
                          (self.l_audio, "clip_audio_pc"), (self.l_microfono, "clip_microfono"), (self.l_titolo_clip, "clip_modifica_titolo"),
                          (self.l_inizio, "clip_inizio"), (self.l_fine, "clip_fine"), (self.l_miniatura, "clip_miniatura_sec"), (self.l_server, "clip_server"),
                          (self.l_canale, "clip_canale"), (self.l_link, "clip_link_etichetta")):
            e.setText(t(chiave))
        for b, chiave in ((self.btn_salva_ora, "clip_salva_ora"), (self.btn_cartella, "clip_cartella_cambia"), (self.btn_titolo, "clip_salva_titolo"),
                          (self.btn_taglia, "clip_taglia"), (self.btn_miniatura, "clip_aggiorna_miniatura"), (self.btn_apri, "clip_apri_cartella"),
                          (self.btn_condividi, "clip_condividi"), (self.btn_copia, "clip_copia")):
            b.setText(t(chiave))
        self.btn_elimina.setText(t("clip_elimina"))
        self.titolo_condividi.setText(t("clip_condividi_titolo"))
        self.nota_audio.setText(t("clip_nota_audio"))
        self.nota_windows.setText("" if e_windows() else t("clip_solo_windows_nota"))
        self.nota_tasto.setText(t("clip_nota_tasto", tasto=self.ctx.imp.tasti()["clip"]))
        self._riempi_codificatori(self._codificatori_correnti())
        self._riempi_destinazioni()
        self._mostra_stato()
        self._disegna_elenco()

    # ------------------------------------------------ caricamento
    def mostra(self) -> None:
        """La pagina diventa visibile: impostazioni, galleria, dispositivi audio, codificatori e destinazioni."""
        self._carica_impostazioni()
        self._carica_elenco()
        self.ctx.esecutore.esegui(self.ctx.programma.clip_dispositivi_audio, self._dispositivi_arrivati, lambda _e: self._dispositivi_arrivati([]))
        self.ctx.esecutore.esegui(self.ctx.programma.clip_codificatori, self._riempi_codificatori, lambda _e: self._riempi_codificatori(["auto"]))
        if self.ctx.e_collegato():
            self.ctx.esecutore.esegui(self.ctx.programma.clip_destinazioni, self._destinazioni_arrivate, lambda _e: self._destinazioni_arrivate([]))

    def _carica_impostazioni(self) -> None:
        i = self.ctx.imp.clip()
        for scelta, valore in ((self.durata, i["durata"]), (self.fps, i["fps"]), (self.fonte, i["fonte"])):
            scelta.setCurrentIndex(max(0, scelta.findData(valore)))
        self.cartella.setText(self.ctx.t("clip_cartella", cartella=self.ctx.programma.clip_cartella()))

    def _carica_elenco(self) -> None:
        self.ctx.esecutore.esegui(self.ctx.programma.clip_elenco, self._elenco_arrivato, self.ctx.mostra_errore)

    def _elenco_arrivato(self, elenco: list[dict]) -> None:
        self.clip_elenco = list(elenco)
        self._disegna_elenco()

    def _disegna_elenco(self) -> None:
        t = self.ctx.t
        corrente = self._percorso_selezionato()
        self.elenco.blockSignals(True)
        self.elenco.clear()
        for c in self.clip_elenco:
            riga = " · ".join([c["titolo"], c["gioco"], t("clip_secondi_breve", n=int(c["durata"])), t("clip_mb", n=round(c["byte"] / MB, 1))])
            voce = QListWidgetItem(t("clip_riga_condivisa", riga=riga) if c.get("link") else riga)
            self.elenco.addItem(voce)
        self.elenco.blockSignals(False)
        indice = next((i for i, c in enumerate(self.clip_elenco) if c["percorso"] == corrente), -1)
        self.elenco.setCurrentRow(indice)
        if not self.clip_elenco and not self.esito.text():
            self.esito.setText(t("clip_vuota"))
        elif self.clip_elenco and self.esito.text() == t("clip_vuota"):
            self.esito.setText("")

    def _dispositivi_arrivati(self, nomi: list[str]) -> None:
        i = self.ctx.imp.clip()
        for scelta, salvato in ((self.audio_pc, i["audio_pc"]), (self.microfono, i["microfono"])):
            scelta.clear()
            scelta.addItem(self.ctx.t("clip_nessuno"), "")
            for nome in nomi:
                scelta.addItem(nome, nome)
            if salvato and scelta.findData(salvato) < 0:
                scelta.addItem(salvato, salvato)  # un dispositivo scelto e non più in elenco resta visibile
            scelta.setCurrentIndex(max(0, scelta.findData(salvato)))

    def _codificatori_correnti(self) -> list[str]:
        return [self.codificatore.itemData(i) for i in range(self.codificatore.count())] or ["auto"]

    def _riempi_codificatori(self, nomi: list[str]) -> None:
        scelto = self.ctx.imp.clip()["codificatore"]
        self.codificatore.clear()
        for nome in nomi:
            self.codificatore.addItem(self.ctx.t("clip_codificatore_auto") if nome == "auto" else nome, nome)
        self.codificatore.setCurrentIndex(max(0, self.codificatore.findData(scelto)))

    def _destinazioni_arrivate(self, server: list[dict]) -> None:
        self.destinazioni = [s for s in server if isinstance(s, dict) and s.get("canali")]
        self._riempi_destinazioni()

    def _riempi_destinazioni(self) -> None:
        self.server.clear()
        self.server.addItem(self.ctx.t("clip_solo_link"), None)
        for s in self.destinazioni:
            self.server.addItem(str(s.get("nome", "?")), s.get("id"))
        self._riempi_canali()

    def _riempi_canali(self, _indice: int = 0) -> None:
        self.canale.clear()
        scelto = self.server.currentData()
        for s in self.destinazioni:
            if s.get("id") == scelto:
                for c in s.get("canali", []):
                    self.canale.addItem("#" + str(c.get("nome", "?")), c.get("id"))
        self.canale.setEnabled(scelto is not None)

    # ------------------------------------------------ registrazione
    def _mostra_stato(self) -> None:
        t = self.ctx.t
        attiva = self.ctx.programma.clip_attiva()
        self.stato.setText(t("clip_stato_attivo", n=self.ctx.imp.clip()["durata"]) if attiva else t("clip_stato_spento"))
        self.btn_avvia.setText(t("clip_ferma" if attiva else "clip_avvia"))
        self.btn_salva_ora.setEnabled(attiva)

    def accendi_o_spegni(self) -> None:
        programma = self.ctx.programma
        if programma.clip_attiva():
            self.ferma()
            self.ctx.imp.imposta_clip(attiva=False)
            return
        self.ctx.imp.imposta_clip(attiva=True)
        self.riprendi()

    def riprendi(self) -> None:
        """Accende il buffer se è scelto (all'avvio del programma e dopo un cambio di impostazione)."""
        if not self.ctx.imp.clip()["attiva"] or self.ctx.programma.clip_attiva():
            self._mostra_stato()
            return
        self.ctx.esecutore.esegui(self.ctx.programma.clip_avvia, lambda _r: self._buffer_acceso(), self._avvio_fallito)

    def _buffer_acceso(self) -> None:
        self.timer_buffer.start()
        self.esito.setText("")
        self._mostra_stato()

    def _avvio_fallito(self, errore: Exception) -> None:
        self.ctx.imp.imposta_clip(attiva=False)
        self._errore(errore)
        self._mostra_stato()

    def ferma(self) -> None:
        self.timer_buffer.stop()
        self.ctx.programma.clip_ferma()
        self._mostra_stato()

    def _giro_buffer(self) -> None:
        self.ctx.esecutore.esegui(self.ctx.programma.clip_ruota, None, lambda _e: None)

    def _impostazione_cambiata(self, _indice: int = 0) -> None:
        try:
            self.ctx.imp.imposta_clip(
                durata=self.durata.currentData(), fps=self.fps.currentData(), fonte=self.fonte.currentData(),
                codificatore=self.codificatore.currentData() or "auto", audio_pc=self.audio_pc.currentData() or "", microfono=self.microfono.currentData() or "",
            )
        except Exception as errore:  # noqa: BLE001 - un valore storto non rompe la pagina
            self._errore(errore)
            return
        if self.ctx.programma.clip_attiva():  # il buffer riparte con le impostazioni nuove
            self.ferma()
            self.riprendi()
        else:
            self._mostra_stato()

    def cambia_cartella(self) -> None:
        scelta = self.chiedi_cartella()
        if scelta:
            self.ctx.imp.imposta_clip(cartella=str(scelta))
            self._carica_impostazioni()
            self._carica_elenco()

    def _chiedi_cartella(self) -> str:
        return QFileDialog.getExistingDirectory(self, self.ctx.t("clip_cartella_scelta_titolo"), str(self.ctx.programma.clip_cartella()))

    def salva_ora(self) -> None:
        """Il tasto rapido e il bottone: gli ultimi secondi diventano una clip; il gioco non si ferma."""
        self.ctx.esecutore.esegui(self.ctx.programma.clip_salva, self._clip_salvata, self._errore)

    def _clip_salvata(self, dati: dict) -> None:
        self.clip_elenco.insert(0, dati)
        self._disegna_elenco()
        self.ctx.messaggio.emit(self.ctx.t("clip_salvata", titolo=dati["titolo"]))
        self.salvata.emit(dati)

    # ------------------------------------------------ galleria e editor
    def _percorso_selezionato(self) -> str | None:
        riga = self.elenco.currentRow()
        return self.clip_elenco[riga]["percorso"] if 0 <= riga < len(self.clip_elenco) else None

    def _selezionata(self, riga: int) -> None:
        self.cerca_conferma = None
        self.btn_elimina.setText(self.ctx.t("clip_elimina"))
        if not 0 <= riga < len(self.clip_elenco):
            return
        c = self.clip_elenco[riga]
        self.titolo_clip.setText(c["titolo"])
        self.inizio.setValue(0)
        self.fine.setValue(float(c["durata"]))
        self.fine.setMaximum(max(1.0, float(c["durata"])))
        self.secondo_miniatura.setValue(0)
        self.link.setText(c.get("link", ""))

    def _serve_una_clip(self) -> str | None:
        percorso = self._percorso_selezionato()
        if percorso is None:
            self.esito.setText(self.ctx.t("clip_nessuna_selezione"))
        return percorso

    def salva_titolo(self) -> None:
        percorso = self._serve_una_clip()
        if percorso:
            self.ctx.esecutore.esegui(lambda: self.ctx.programma.clip_titolo(percorso, self.titolo_clip.text()), lambda _d: self._carica_elenco(), self._errore)

    def taglia(self) -> None:
        percorso = self._serve_una_clip()
        if percorso:
            inizio, fine, titolo = self.inizio.value(), self.fine.value(), self.titolo_clip.text()
            self.ctx.esecutore.esegui(lambda: self.ctx.programma.clip_taglia(percorso, inizio, fine, titolo), self._tagliata, self._errore)

    def _tagliata(self, _dati: dict) -> None:
        self.esito.setText(self.ctx.t("clip_tagliata"))
        self._carica_elenco()

    def aggiorna_miniatura(self) -> None:
        percorso = self._serve_una_clip()
        if percorso:
            secondo = self.secondo_miniatura.value()
            self.ctx.esecutore.esegui(lambda: self.ctx.programma.clip_miniatura_di(percorso, secondo), lambda _r: self._carica_elenco(), self._errore)

    def apri_cartella(self) -> None:
        percorso = self._percorso_selezionato()
        self.apri_nel_sistema(Path(percorso).parent if percorso else self.ctx.programma.clip_cartella())

    def elimina(self) -> None:
        """Due clic: il primo chiede conferma, il secondo elimina clip, dati e miniatura."""
        percorso = self._serve_una_clip()
        if not percorso:
            return
        if self.cerca_conferma != percorso:
            self.cerca_conferma = percorso
            self.btn_elimina.setText(self.ctx.t("clip_elimina_conferma"))
            return
        self.cerca_conferma = None
        self.btn_elimina.setText(self.ctx.t("clip_elimina"))
        self.ctx.esecutore.esegui(lambda: self.ctx.programma.clip_elimina(percorso), lambda _r: self._carica_elenco(), self._errore)

    # ------------------------------------------------ condivisione
    def condividi(self) -> None:
        percorso = self._serve_una_clip()
        if not percorso:
            return
        titolo, server, canale = self.titolo_clip.text(), self.server.currentData(), self.canale.currentData()
        self.btn_condividi.setEnabled(False)
        self.progresso.setValue(0)
        self.progresso.setVisible(True)
        self.link.setText("")
        self.esito.setText(self.ctx.t("clip_preparo"))
        self.ctx.esecutore.esegui(
            lambda: self.ctx.programma.clip_condividi(percorso, titolo, server, canale, lambda inviati, totale: self.avanzato.emit(int(inviati * 100 / max(1, totale)))),
            lambda esito: self._condivisa(esito, server is not None), self._condivisione_fallita,
        )

    def _avanzato(self, percentuale: int) -> None:
        self.progresso.setValue(percentuale)
        self.esito.setText(self.ctx.t("clip_invio", perc=percentuale))

    def _fine_invio(self) -> None:
        self.btn_condividi.setEnabled(True)
        self.progresso.setVisible(False)

    def _condivisa(self, esito: dict, con_server: bool) -> None:
        t = self.ctx.t
        self._fine_invio()
        self.link.setText(esito["link"])
        if esito.get("errore"):
            motivo = self.ctx.testo_errore(ErroreClip(esito["errore"]))
            self.esito.setText(t("clip_inoltro_fallito", motivo=motivo))
        else:
            self.esito.setText(t("clip_fatto_nel_canale" if con_server else "clip_fatto"))
        self._carica_elenco()

    def _condivisione_fallita(self, errore: Exception) -> None:
        self._fine_invio()
        if getattr(errore, "codice", None) == "oltre_limite":
            self.esito.setText(self.spiega_limite(errore.extra))
            return
        self._errore(errore)

    def spiega_limite(self, extra: dict) -> str:
        """Perché non si carica e cosa si può fare (accorcia, abbassa la qualità, YouTube quando sarà attivo)."""
        t = self.ctx.t
        massimo = int(extra.get("durata_massima") or 0)
        frase = t("clip_oltre_limite_spiega", max=massimo) if massimo > 0 else t("clip_oltre_limite_generico")
        return "\n".join([frase, *("- " + t(f"clip_alt_{a}") for a in extra.get("alternative", clip.ALTERNATIVE))])

    def copia_link(self) -> None:
        if self.link.text():
            self.ctx.appunti.imposta(self.link.text())
            self.esito.setText(self.ctx.t("clip_copiato"))

    def _errore(self, errore: Exception) -> None:
        self.esito.setText(self.ctx.testo_errore(errore))
        self.ctx.mostra_errore(errore)
