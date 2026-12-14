"""
desktop/iyokai_desktop/gui/pagine/clip.py
=========================================
Pagina «Clip»: registrazione in memoria (durata, fotogrammi, fonte, codificatore, audio del PC e microfono su tracce
separate), buffer lungo su disco (fino a 15 minuti, con stima dello spazio), tasto «clip rapida» e tasto dei «momenti
salienti» (congela il buffer e apre l'editor, oppure segna soltanto), elenco delle sessioni congelate, galleria locale con
editor semplice (titolo, taglio, miniatura) e condivisione tramite il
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
from .editor_clip import EditorClip, minuti_secondi

VISTE = ("registrazione", "galleria", "sessioni")
GIRO_BUFFER_MS = 10_000  # ogni quanto si tolgono i segmenti vecchi del buffer
MB = 1024 * 1024


class PaginaClip(Pagina):
    avanzato = Signal(int)  # percentuale di invio, dal filo di lavoro alla finestra
    salvata = Signal(dict)  # una clip nuova è nella galleria (dal tasto rapido o dal bottone)
    segnata = Signal(dict)  # un momento è stato segnato senza aprire l'editor (il tasto dei momenti salienti sopra un gioco)
    buffer_cambiato = Signal()  # il buffer si è acceso o spento: i tasti F10 e F11 si registrano o si liberano

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self.clip_elenco: list[dict] = []
        self.sessioni_elenco: list[dict] = []
        self.cerca_conferma_sessione: str | None = None
        self.editor = EditorClip(ctx)
        self.editor.salvate.connect(lambda _clip: self._carica_elenco())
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
        self.durata_rapida, self.salienti, self.giorni, self.tetto = (QComboBox() for _ in range(4))
        for secondi in clip.DURATE:
            self.durata.addItem("", secondi)
        for secondi in clip.DURATE_RAPIDE:
            self.durata_rapida.addItem("", secondi)
        for modo in clip.MODI_SALIENTI:
            self.salienti.addItem("", modo)
        for g in clip.GIORNI_SESSIONI:
            self.giorni.addItem("", g)
        for gb in clip.TETTI_SESSIONI_GB:
            self.tetto.addItem("", gb)
        self.stima, self.nota_ssd, self.nota_tasto_salienti, self.cartella_buffer = (etichetta("secondario") for _ in range(4))
        self.l_durata_rapida, self.l_salienti, self.l_giorni, self.l_tetto = (etichetta("secondario") for _ in range(4))
        self.btn_cartella_buffer = QPushButton()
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
            if scelta is self.fps:  # la stima sta accanto alla durata e agli fps che la fanno cambiare
                r.addWidget(self.stima)
        r.addWidget(self.nota_ssd)
        r.addWidget(self.nota_audio)
        for etichetta_, scelta in ((self.l_durata_rapida, self.durata_rapida), (self.l_salienti, self.salienti), (self.l_giorni, self.giorni), (self.l_tetto, self.tetto)):
            r.addWidget(etichetta_)
            r.addWidget(scelta)
        r.addWidget(self.cartella_buffer)
        r.addWidget(self.btn_cartella_buffer)
        r.addWidget(self.cartella)
        r.addWidget(self.btn_cartella)
        r.addWidget(self.nota_tasto)
        r.addWidget(self.nota_tasto_salienti)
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
        self.btn_condividi, self.btn_copia, self.btn_sposta = QPushButton(), QPushButton(), QPushButton()
        self.btn_sposta.setVisible(False)  # D200: solo per una clip fatta in modalità torneo
        self.esterna, self.btn_esterna, self.l_esterna = QComboBox(), QPushButton(), etichetta("secondario")  # D181: oltre i 100 MB, su una piattaforma
        self.opzioni_esterne: list[dict] = []
        for w in (self.esterna, self.btn_esterna, self.l_esterna):
            w.setVisible(False)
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
        g.addWidget(self.l_esterna)
        g.addWidget(self.esterna)
        g.addWidget(self.btn_esterna)
        g.addWidget(self.progresso)
        g.addWidget(self.l_link)
        riga_link = QHBoxLayout()
        riga_link.addWidget(self.link, 1)
        riga_link.addWidget(self.btn_copia)
        g.addLayout(riga_link)
        g.addWidget(self.btn_sposta)

        # ---- sessioni dei momenti salienti
        self.elenco_sessioni = QListWidget()
        self.nota_sessioni = etichetta("secondario")
        self.btn_apri_sessione, self.btn_elimina_sessione = QPushButton(), QPushButton()
        sessioni = QWidget()
        se = QVBoxLayout(sessioni)
        se.setContentsMargins(0, 8, 0, 0)
        se.addWidget(self.elenco_sessioni, 1)
        se.addWidget(self.nota_sessioni)
        azioni_sessione = QHBoxLayout()
        azioni_sessione.addWidget(self.btn_apri_sessione)
        azioni_sessione.addWidget(self.btn_elimina_sessione)
        se.addLayout(azioni_sessione)

        from PySide6.QtWidgets import QStackedWidget

        self.corpo = QStackedWidget()
        self.corpo.addWidget(registrazione)
        self.corpo.addWidget(galleria)
        self.corpo.addWidget(sessioni)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        for w in (self.titolo, self.viste, self.corpo, self.esito):
            layout.addWidget(w)

        self.viste.currentChanged.connect(self.corpo.setCurrentIndex)
        self.avanzato.connect(self._avanzato)
        self.btn_avvia.clicked.connect(self.accendi_o_spegni)
        self.btn_salva_ora.clicked.connect(self.salva_ora)
        self.btn_cartella.clicked.connect(self.cambia_cartella)
        for scelta in (self.durata, self.fps, self.fonte, self.codificatore, self.audio_pc, self.microfono, self.durata_rapida, self.salienti, self.giorni, self.tetto):
            scelta.activated.connect(self._impostazione_cambiata)
        self.btn_cartella_buffer.clicked.connect(self.cambia_cartella_buffer)
        self.btn_apri_sessione.clicked.connect(self.apri_sessione)
        self.btn_elimina_sessione.clicked.connect(self.elimina_sessione)
        self.elenco_sessioni.currentRowChanged.connect(self._sessione_scelta)
        self.elenco.currentRowChanged.connect(self._selezionata)
        self.btn_titolo.clicked.connect(self.salva_titolo)
        self.btn_taglia.clicked.connect(self.taglia)
        self.btn_miniatura.clicked.connect(self.aggiorna_miniatura)
        self.btn_apri.clicked.connect(self.apri_cartella)
        self.btn_elimina.clicked.connect(self.elimina)
        self.server.activated.connect(self._riempi_canali)
        self.btn_condividi.clicked.connect(self.condividi)
        self.btn_esterna.clicked.connect(self.carica_esterna)
        self.btn_copia.clicked.connect(self.copia_link)
        self.btn_sposta.clicked.connect(self.sposta_da_torneo)
        self.ritraduci()

    # ------------------------------------------------ testi
    def ritraduci(self) -> None:
        t = self.ctx.t
        self.titolo.setText(t("clip_titolo"))
        for i, vista in enumerate(VISTE):
            self.viste.setTabText(i, t(f"clip_vista_{vista}"))
        for i, secondi in enumerate(clip.DURATE):
            self.durata.setItemText(i, self._testo_durata(secondi))
        for i, secondi in enumerate(clip.DURATE_RAPIDE):
            self.durata_rapida.setItemText(i, self._testo_durata(secondi))
        for i, modo in enumerate(clip.MODI_SALIENTI):
            self.salienti.setItemText(i, t(f"clip_salienti_{modo}"))
        for i, g in enumerate(clip.GIORNI_SESSIONI):
            self.giorni.setItemText(i, t("clip_giorni_valore", n=g))
        for i, gb in enumerate(clip.TETTI_SESSIONI_GB):
            self.tetto.setItemText(i, t("clip_tetto_valore", n=gb))
        for i, fonte in enumerate(clip.FONTI):
            self.fonte.setItemText(i, t(f"clip_fonte_{fonte}"))
        for e, chiave in ((self.l_durata, "clip_durata"), (self.l_fps, "clip_fps"), (self.l_fonte, "clip_fonte"), (self.l_codificatore, "clip_codificatore"),
                          (self.l_audio, "clip_audio_pc"), (self.l_microfono, "clip_microfono"), (self.l_titolo_clip, "clip_modifica_titolo"),
                          (self.l_inizio, "clip_inizio"), (self.l_fine, "clip_fine"), (self.l_miniatura, "clip_miniatura_sec"), (self.l_server, "clip_server"),
                          (self.l_canale, "clip_canale"), (self.l_link, "clip_link_etichetta"), (self.l_durata_rapida, "clip_durata_rapida"),
                          (self.l_salienti, "clip_salienti_modo"), (self.l_giorni, "clip_giorni_sessioni"), (self.l_tetto, "clip_tetto_sessioni")):
            e.setText(t(chiave))
        for b, chiave in ((self.btn_salva_ora, "clip_salva_ora"), (self.btn_cartella, "clip_cartella_cambia"), (self.btn_titolo, "clip_salva_titolo"),
                          (self.btn_taglia, "clip_taglia"), (self.btn_miniatura, "clip_aggiorna_miniatura"), (self.btn_apri, "clip_apri_cartella"),
                          (self.btn_condividi, "clip_condividi"), (self.btn_copia, "clip_copia"), (self.btn_sposta, "clip_sposta_da_torneo"), (self.btn_cartella_buffer, "clip_cartella_buffer_cambia"),
                          (self.btn_apri_sessione, "clip_sessione_apri")):
            b.setText(t(chiave))
        self.btn_elimina.setText(t("clip_elimina"))
        self.btn_esterna.setText(t("clip_esterna_carica"))
        self.l_esterna.setText(t("clip_esterna_titolo"))
        self._riempi_esterna()
        self.titolo_condividi.setText(t("clip_condividi_titolo"))
        self.nota_audio.setText(t("clip_nota_audio"))
        self.nota_windows.setText("" if e_windows() else t("clip_solo_windows_nota"))
        self.nota_tasto.setText(t("clip_nota_tasto", tasto=self.ctx.imp.tasti()["clip"]))
        self.nota_tasto_salienti.setText(t("clip_nota_tasto_salienti", tasto=self.ctx.imp.tasti()["salienti"]))
        self.nota_ssd.setText(t("clip_nota_ssd"))
        self.nota_sessioni.setText(t("clip_sessioni_nota"))
        self.btn_elimina_sessione.setText(t("clip_sessione_elimina"))
        self._mostra_stima()
        self._disegna_sessioni()
        self._riempi_codificatori(self._codificatori_correnti())
        self._riempi_destinazioni()
        self._mostra_stato()
        self._disegna_elenco()

    def _testo_durata(self, secondi: int) -> str:
        return self.ctx.t("clip_durata_minuti", n=secondi // 60) if secondi >= 300 else self.ctx.t("clip_durata_valore", n=secondi)

    def _mostra_stima(self) -> None:
        """Quanto pesa il buffer pieno, quanto scrive sul disco ogni secondo e quanti GB in un'ora (con le impostazioni scelte)."""
        stima = self.ctx.programma.clip_stima(self.durata.currentData() or self.ctx.imp.clip()["durata"])
        self.stima.setText(self.ctx.t("clip_stima", gb=stima["gb"], mb=stima["mb_s"], ora=stima["gb_ora"]))

    # ------------------------------------------------ caricamento
    def mostra(self) -> None:
        """La pagina diventa visibile: impostazioni, galleria, dispositivi audio, codificatori e destinazioni."""
        self._carica_impostazioni()
        self._carica_elenco()
        self._carica_sessioni()
        self.ctx.esecutore.esegui(self.ctx.programma.clip_dispositivi_audio, self._dispositivi_arrivati, lambda _e: self._dispositivi_arrivati([]))
        self.ctx.esecutore.esegui(self.ctx.programma.clip_codificatori, self._riempi_codificatori, lambda _e: self._riempi_codificatori(["auto"]))
        if self.ctx.e_collegato():
            self.ctx.esecutore.esegui(self.ctx.programma.clip_destinazioni, self._destinazioni_arrivate, lambda _e: self._destinazioni_arrivate([]))
            self.ctx.esecutore.esegui(self.ctx.programma.clip_opzioni_esterne, self._opzioni_esterne_arrivate, lambda _e: self._opzioni_esterne_arrivate([]))

    def _carica_impostazioni(self) -> None:
        i = self.ctx.imp.clip()
        for scelta, valore in ((self.durata, i["durata"]), (self.fps, i["fps"]), (self.fonte, i["fonte"]), (self.durata_rapida, i["durata_rapida"]),
                               (self.salienti, i["salienti"]), (self.giorni, i["giorni_sessioni"]), (self.tetto, i["tetto_sessioni_gb"])):
            scelta.setCurrentIndex(max(0, scelta.findData(valore)))
        self.cartella.setText(self.ctx.t("clip_cartella", cartella=self.ctx.programma.clip_cartella()))
        self.cartella_buffer.setText(self.ctx.t("clip_cartella_buffer", cartella=self.ctx.programma.clip_base_buffer()))
        self._mostra_stima()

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
            riga = f"[{t('clip_del_torneo')}] {riga}" if c.get("da_torneo") else riga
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
        self.buffer_cambiato.emit()
        self.ctx.esecutore.esegui(self.ctx.programma.clip_sessioni_pulisci, lambda _t: self._carica_sessioni(), lambda _e: None)

    def _avvio_fallito(self, errore: Exception) -> None:
        self.ctx.imp.imposta_clip(attiva=False)
        self._errore(errore)
        self._mostra_stato()
        self.buffer_cambiato.emit()

    def ferma(self) -> None:
        self.timer_buffer.stop()
        self.ctx.programma.clip_ferma()
        self._mostra_stato()
        self.buffer_cambiato.emit()

    def _giro_buffer(self) -> None:
        self.ctx.esecutore.esegui(self.ctx.programma.clip_ruota, None, lambda _e: None)

    def _impostazione_cambiata(self, _indice: int = 0) -> None:
        try:
            self.ctx.imp.imposta_clip(
                durata=self.durata.currentData(), fps=self.fps.currentData(), fonte=self.fonte.currentData(),
                codificatore=self.codificatore.currentData() or "auto", audio_pc=self.audio_pc.currentData() or "", microfono=self.microfono.currentData() or "",
                durata_rapida=self.durata_rapida.currentData(), salienti=self.salienti.currentData(), giorni_sessioni=self.giorni.currentData(),
                tetto_sessioni_gb=self.tetto.currentData(),
            )
        except Exception as errore:  # noqa: BLE001 - un valore storto non rompe la pagina
            self._errore(errore)
            return
        self._mostra_stima()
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

    def cambia_cartella_buffer(self) -> None:
        """Un altro disco per il buffer e le sessioni (con il buffer acceso riparte da capo)."""
        scelta = self.chiedi_cartella()
        if not scelta:
            return
        self.ctx.imp.imposta_clip(cartella_buffer=str(scelta))
        self._carica_impostazioni()
        if self.ctx.programma.clip_attiva():
            self.ferma()
            self.riprendi()

    def _chiedi_cartella(self) -> str:
        return QFileDialog.getExistingDirectory(self, self.ctx.t("clip_cartella_scelta_titolo"), str(self.ctx.programma.clip_cartella()))

    def salva_ora(self) -> None:
        """Il tasto rapido e il bottone: gli ultimi secondi diventano una clip; il gioco non si ferma."""
        self.ctx.esecutore.esegui(self.ctx.programma.clip_salva, self._clip_salvata, self._errore)

    def salienti_premuto(self) -> None:
        """Il tasto dei momenti salienti: congela il buffer e apre l'editor, o segna soltanto (sopra un gioco a schermo intero)."""
        self.ctx.esecutore.esegui(self.ctx.programma.clip_saliente, self._saliente_fatto, self._errore)

    def _saliente_fatto(self, esito: dict) -> None:
        self._carica_sessioni()
        if esito["editor"]:
            self.apri_editor(esito["sessione"])
        else:
            self.segnata.emit(esito["sessione"])
            self.esito.setText(self.ctx.t("clip_saliente_segnato", n=len(esito["sessione"]["segnalibri"])))

    def apri_editor(self, sessione: dict) -> None:
        """L'editor in primo piano sulla sessione; da ora i momenti nuovi aprono un'altra sessione."""
        self.ctx.esecutore.esegui(lambda: self.ctx.programma.clip_sessione_chiudi(sessione["id"]), None, lambda _e: None)
        self.editor.carica(sessione)
        self.editor.show()
        self.editor.raise_()
        self.editor.activateWindow()

    # ------------------------------------------------ sessioni congelate
    def _carica_sessioni(self) -> None:
        self.ctx.esecutore.esegui(self.ctx.programma.clip_sessioni_elenco, self._sessioni_arrivate, lambda _e: None)

    def _sessioni_arrivate(self, elenco: list[dict]) -> None:
        self.sessioni_elenco = list(elenco)
        self._disegna_sessioni()

    def _disegna_sessioni(self) -> None:
        t = self.ctx.t
        self.elenco_sessioni.blockSignals(True)
        self.elenco_sessioni.clear()
        for s in self.sessioni_elenco:
            self.elenco_sessioni.addItem(QListWidgetItem(t("clip_sessione_riga", data=s["creata"][:16].replace("T", " "), gioco=s["gioco"], durata=minuti_secondi(s["durata"]),
                                                          n=len(s["segnalibri"]), gb=round(s["byte"] / 1024**3, 1))))
        self.elenco_sessioni.blockSignals(False)
        if not self.sessioni_elenco:
            self.elenco_sessioni.addItem(QListWidgetItem(t("clip_sessioni_vuote")))

    def _sessione_scelta(self, _riga: int) -> None:
        self.cerca_conferma_sessione = None
        self.btn_elimina_sessione.setText(self.ctx.t("clip_sessione_elimina"))

    def _sessione_selezionata(self) -> dict | None:
        riga = self.elenco_sessioni.currentRow()
        if 0 <= riga < len(self.sessioni_elenco):
            return self.sessioni_elenco[riga]
        self.esito.setText(self.ctx.t("clip_sessione_nessuna"))
        return None

    def apri_sessione(self) -> None:
        sessione = self._sessione_selezionata()
        if sessione:
            self.apri_editor(sessione)

    def elimina_sessione(self) -> None:
        """Due clic, come per le clip: il primo chiede conferma, il secondo cancella la sessione e i suoi segmenti."""
        sessione = self._sessione_selezionata()
        if not sessione:
            return
        if self.cerca_conferma_sessione != sessione["id"]:
            self.cerca_conferma_sessione = sessione["id"]
            self.btn_elimina_sessione.setText(self.ctx.t("clip_elimina_conferma"))
            return
        self.cerca_conferma_sessione = None
        self.btn_elimina_sessione.setText(self.ctx.t("clip_sessione_elimina"))
        id_ = sessione["id"]
        self.ctx.esecutore.esegui(lambda: self.ctx.programma.clip_sessione_elimina(id_), lambda _r: self._sessione_eliminata(), self._errore)

    def _sessione_eliminata(self) -> None:
        self.esito.setText(self.ctx.t("clip_sessione_eliminata"))
        self._carica_sessioni()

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
        self._aggiorna_esterna()
        self.btn_sposta.setVisible(0 <= riga < len(self.clip_elenco) and bool(self.clip_elenco[riga].get("da_torneo")))
        if not 0 <= riga < len(self.clip_elenco):
            return
        c = self.clip_elenco[riga]
        self.titolo_clip.setText(c["titolo"])
        self.inizio.setValue(0)
        self.fine.setValue(float(c["durata"]))
        self.fine.setMaximum(max(1.0, float(c["durata"])))
        self.secondo_miniatura.setValue(0)
        self.link.setText(c.get("link", ""))

    # ------------------------------------------------ oltre il limite di Discord (D181)
    def _opzioni_esterne_arrivate(self, opzioni: list[dict]) -> None:
        self.opzioni_esterne = list(opzioni)
        self._riempi_esterna()
        self._aggiorna_esterna()

    def _nome_esterno(self, o: dict) -> str:
        return self.ctx.t(f"clip_esterna_chi_{o['chi']}", nome=clip.NOMI_ESTERNE.get(o["piattaforma"], o["piattaforma"]))

    def _riempi_esterna(self) -> None:
        corrente = self.esterna.currentData()
        self.esterna.clear()
        for o in self.opzioni_esterne:
            self.esterna.addItem(self._nome_esterno(o), f"{o['piattaforma']}|{o['chi']}")
        self.esterna.setCurrentIndex(max(0, self.esterna.findData(corrente)))

    def _aggiorna_esterna(self) -> None:
        """Il bottone c'è solo se una piattaforma è accesa e la clip scelta è più grande di quanto Discord accetta."""
        riga = self.elenco.currentRow()
        grande = 0 <= riga < len(self.clip_elenco) and self.clip_elenco[riga]["byte"] > clip.INVIO_BYTE
        for w in (self.esterna, self.btn_esterna, self.l_esterna):
            w.setVisible(bool(self.opzioni_esterne) and grande)

    def carica_esterna(self) -> None:
        """Carica l'ORIGINALE sulla piattaforma scelta, poi mostra il link e lo copia negli appunti (l'originale resta sul PC)."""
        percorso = self._serve_una_clip()
        scelta = self.esterna.currentData()
        if not percorso or not scelta:
            return
        piattaforma, chi = scelta.split("|")
        titolo = self.titolo_clip.text()
        self.btn_esterna.setEnabled(False)
        self.progresso.setValue(0)
        self.progresso.setVisible(True)
        self.link.setText("")
        self.esito.setText(self.ctx.t("clip_preparo"))
        self.ctx.esecutore.esegui(
            lambda: self.ctx.programma.clip_carica_esterna(
                percorso, piattaforma, chi, titolo, lambda inviati, totale: self.avanzato.emit(int(inviati * 100 / max(1, totale)))
            ),
            self._esterna_fatta, self._esterna_fallita,
        )

    def _esterna_fatta(self, esito: dict) -> None:
        self.btn_esterna.setEnabled(True)
        self.progresso.setVisible(False)
        self.link.setText(esito["link"])
        self.ctx.appunti.imposta(esito["link"])
        self.esito.setText(self.ctx.t("clip_esterna_fatta"))
        self._carica_elenco()

    def _esterna_fallita(self, errore: Exception) -> None:
        self.btn_esterna.setEnabled(True)
        self.progresso.setVisible(False)
        self._errore(errore)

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

    def sposta_da_torneo(self) -> None:
        """D200: la clip fatta in modalità torneo passa nella cartella delle clip della persona (dal programma non elevato)."""
        percorso = self._serve_una_clip()
        if percorso:
            self.ctx.esecutore.esegui(lambda: self.ctx.programma.clip_sposta_da_torneo(percorso), lambda _r: self._carica_elenco(), self._errore)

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
            testo = self.spiega_limite(errore.extra)
            if self.opzioni_esterne:  # D181: una piattaforma è accesa, si propone l'originale
                nomi = ", ".join(dict.fromkeys(clip.NOMI_ESTERNE.get(o["piattaforma"], o["piattaforma"]) for o in self.opzioni_esterne))
                testo += "\n" + self.ctx.t("clip_oltre_limite_piattaforma", piattaforme=nomi)
            self.esito.setText(testo)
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
        if getattr(errore, "codice", None) == "spazio_insufficiente":
            extra = getattr(errore, "extra", {})
            self.esito.setText(self.ctx.t("clip_spazio_insufficiente", gb=extra.get("gb", 0), liberi=extra.get("liberi_gb", 0)))
            self.ctx.mostra_errore(errore)
            return
        self.esito.setText(self.ctx.testo_errore(errore))
        self.ctx.mostra_errore(errore)
