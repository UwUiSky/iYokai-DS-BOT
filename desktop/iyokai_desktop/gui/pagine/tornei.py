"""
desktop/iyokai_desktop/gui/pagine/tornei.py
===========================================
Pagina «Tornei» (D166): i tre moduli (Tornei, Registrazione delle partite, Anticheat) tutti spenti di base; ogni accensione mostra
i documenti da leggere (si scorre fino in fondo, poi «Accetto») e chiede per quanto tempo; poi il codice del torneo, i documenti
del server e del torneo, il regolamento, il match corrente, la classifica, le registrazioni su questo PC (si caricano solo su
richiesta di un moderatore; prima della fine della finestra di revisione non si cancellano) e il punteggio. In basso, sempre
visibile, l'indicatore dei moduli accesi e della registrazione in corso. Niente rete qui: tutto passa da `Programma.tornei`.
Funzioni coperte: SPEC D.17
Dipende da: tornei.py, moduli.py
"""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget, QPlainTextEdit, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from ...moduli import DURATE_S, MODULI
from . import Pagina, etichetta

GIRO_SECONDO_MS = 1000
GIRO_REGISTRAZIONE_MS = 5000
GIRO_MATCH_MS = 10_000
MB = 1024 * 1024


def ora_locale(secondi: float | None) -> str:
    return datetime.fromtimestamp(secondi).strftime("%H:%M") if secondi else "-"


def data_locale(secondi: float | None) -> str:
    return datetime.fromtimestamp(secondi).strftime("%d/%m %H:%M") if secondi else "-"


class IndicatoreModuli(QLabel):
    """La riga SEMPRE visibile (barra in basso della finestra): quali moduli sono accesi, fino a quando, e se si sta registrando."""

    def __init__(self, ctx) -> None:
        super().__init__()
        self.ctx = ctx
        self.setProperty("ruolo", "indicatore")
        self.setVisible(False)

    def testo(self) -> str:
        t, ind = self.ctx.t, self.ctx.programma.tornei.indicatori()
        parti = []
        if ind["tornei"]["stato"] == "acceso":
            parti.append(t("tornei_ind_modulo", ora=ora_locale(ind["tornei"]["scadenza"])))
        if ind["registrazione"]["in_corso"]:
            parti.append(t("tornei_ind_registrazione"))
        elif ind["registrazione"]["stato"] == "acceso":
            parti.append(t("tornei_ind_reg_modulo", ora=ora_locale(ind["registrazione"]["scadenza"])))
        return "  |  ".join(parti)

    def aggiorna(self) -> str:
        testo = self.testo()
        self.setText(testo)
        self.setVisible(bool(testo))
        return testo


class PaginaTornei(Pagina):
    avanzato = Signal(int, int)  # caricamento: pezzi fatti, pezzi totali (dal filo di lavoro alla finestra)
    indicatori_cambiati = Signal(str)  # il testo dell'indicatore, anche per il tray

    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self.tornei = ctx.programma.tornei
        self.indicatore = IndicatoreModuli(ctx)
        self._ultimo_testo = ""
        self._consenso: dict | None = None  # il consenso in corso: modulo, documenti, letti, se è del torneo
        self._registrazioni: list[dict] = []
        self.scegli_screenshot = self._scegli_screenshot
        self.timer_secondo, self.timer_registrazione, self.timer_match = QTimer(self), QTimer(self), QTimer(self)
        for timer, ms, azione in ((self.timer_secondo, GIRO_SECONDO_MS, self.giro_secondo), (self.timer_registrazione, GIRO_REGISTRAZIONE_MS, self.giro_registrazione),
                                  (self.timer_match, GIRO_MATCH_MS, self.giro_match)):
            timer.setInterval(ms)
            timer.timeout.connect(azione)

        self.titolo, self.intro, self.esito = etichetta("titolo"), etichetta("secondario"), etichetta("secondario")
        # ---- i tre moduli
        self.righe: dict[str, dict] = {}
        pannello_moduli = QWidget()
        lm = QVBoxLayout(pannello_moduli)
        lm.setContentsMargins(0, 0, 0, 0)
        for nome in MODULI:
            riga = {"nome": etichetta(), "descrizione": etichetta("secondario"), "stato": etichetta("secondario"), "bottone": QPushButton()}
            riga["nome"].setProperty("ruolo", "sezione")
            riga["bottone"].clicked.connect(lambda _c=False, n=nome: self._premuto(n))
            self.righe[nome] = riga
            for w in (riga["nome"], riga["descrizione"], riga["stato"], riga["bottone"]):
                lm.addWidget(w)
        # ---- consenso (documenti da leggere)
        self.pannello_consenso = QWidget()
        lc = QVBoxLayout(self.pannello_consenso)
        lc.setContentsMargins(0, 8, 0, 0)
        self.consenso_titolo, self.consenso_aiuto, self.l_durata = etichetta("sezione"), etichetta("secondario"), etichetta("secondario")
        self.elenco_documenti = QListWidget()
        self.elenco_documenti.setMaximumHeight(90)
        self.testo = QPlainTextEdit()  # testo semplice: un documento non può mai portare HTML
        self.testo.setReadOnly(True)
        self.durata = QComboBox()
        for s in DURATE_S:
            self.durata.addItem("", s)
        self.btn_accetto, self.btn_annulla = QPushButton(), QPushButton()
        for w in (self.consenso_titolo, self.consenso_aiuto, self.elenco_documenti, self.testo, self.l_durata, self.durata):
            lc.addWidget(w)
        r = QHBoxLayout()
        r.addWidget(self.btn_accetto)
        r.addWidget(self.btn_annulla)
        r.addStretch(1)
        lc.addLayout(r)
        self.pannello_consenso.setVisible(False)
        # ---- codice del torneo
        self.pannello_codice = QWidget()
        lk = QVBoxLayout(self.pannello_codice)
        lk.setContentsMargins(0, 8, 0, 0)
        self.codice_titolo, self.codice_aiuto = etichetta("sezione"), etichetta("secondario")
        self.codice = QLineEdit()
        self.codice.setMaxLength(40)
        self.btn_codice = QPushButton()
        for w in (self.codice_titolo, self.codice_aiuto, self.codice, self.btn_codice):
            lk.addWidget(w)
        self.pannello_codice.setVisible(False)
        # ---- torneo: match, regolamento, classifica, registrazioni, punteggio
        self.pannello_torneo = QWidget()
        lt = QVBoxLayout(self.pannello_torneo)
        lt.setContentsMargins(0, 8, 0, 0)
        self.torneo_nome, self.match_titolo, self.match_testo = etichetta("sezione"), etichetta("sezione"), etichetta()
        self.regolamento_titolo, self.classifica_titolo = etichetta("sezione"), etichetta("sezione")
        self.regolamento = QPlainTextEdit()
        self.regolamento.setReadOnly(True)
        self.regolamento.setMaximumHeight(110)
        self.classifica = QListWidget()
        self.classifica.setMaximumHeight(120)
        self.chk_microfono = QCheckBox()
        self.chk_microfono.toggled.connect(lambda v: setattr(self.tornei, "microfono_accettato", bool(v)))
        self.registrazioni_titolo, self.registrazioni_vuote, self.stato_caricamento = etichetta("sezione"), etichetta("secondario"), etichetta("secondario")
        self.elenco_registrazioni = QListWidget()
        self.elenco_registrazioni.setMaximumHeight(110)
        self.btn_carica, self.btn_elimina, self.btn_aggiorna = QPushButton(), QPushButton(), QPushButton()
        self.punteggio_titolo, self.punteggio_testo = etichetta("sezione"), etichetta("secondario")
        self.btn_gsi = QPushButton()
        self.mio, self.loro = QSpinBox(), QSpinBox()
        for c in (self.mio, self.loro):
            c.setRange(0, 999)
        self.l_mio, self.l_loro = etichetta("secondario"), etichetta("secondario")
        self.btn_schermata, self.btn_invia_punteggio = QPushButton(), QPushButton()
        self.btn_conferma, self.btn_contesta = QPushButton(), QPushButton()
        self.schermata: str | None = None
        self.nome_schermata = etichetta("secondario")
        for w in (self.torneo_nome, self.match_titolo, self.match_testo, self.regolamento_titolo, self.regolamento, self.classifica_titolo, self.classifica,
                  self.chk_microfono, self.registrazioni_titolo, self.registrazioni_vuote, self.elenco_registrazioni, self.stato_caricamento):
            lt.addWidget(w)
        rr = QHBoxLayout()
        for b in (self.btn_carica, self.btn_elimina, self.btn_aggiorna):
            rr.addWidget(b)
        rr.addStretch(1)
        lt.addLayout(rr)
        for w in (self.punteggio_titolo, self.punteggio_testo, self.btn_gsi):
            lt.addWidget(w)
        rp = QHBoxLayout()
        for w in (self.l_mio, self.mio, self.l_loro, self.loro, self.btn_schermata, self.btn_invia_punteggio):
            rp.addWidget(w)
        lt.addLayout(rp)
        lt.addWidget(self.nome_schermata)
        rc = QHBoxLayout()
        rc.addWidget(self.btn_conferma)
        rc.addWidget(self.btn_contesta)
        rc.addStretch(1)
        lt.addLayout(rc)
        self.pannello_torneo.setVisible(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        for w in (self.titolo, self.intro, self.esito, pannello_moduli, self.pannello_consenso, self.pannello_codice, self.pannello_torneo):
            layout.addWidget(w)
        layout.addStretch(1)

        self.elenco_documenti.currentRowChanged.connect(self._documento_scelto)
        barra = self.testo.verticalScrollBar()
        barra.valueChanged.connect(lambda _v: self._controlla_lettura())
        barra.rangeChanged.connect(lambda _a, _b: self._controlla_lettura())
        self.btn_accetto.clicked.connect(self._accetta)
        self.btn_annulla.clicked.connect(self._annulla)
        self.btn_codice.clicked.connect(self._cerca_codice)
        self.codice.returnPressed.connect(self._cerca_codice)
        self.btn_aggiorna.clicked.connect(self.giro_match)
        self.btn_carica.clicked.connect(self._carica)
        self.btn_elimina.clicked.connect(self._elimina)
        self.elenco_registrazioni.currentRowChanged.connect(lambda _r: self._abilita_registrazione())
        self.btn_gsi.clicked.connect(self._copia_gsi)
        self.btn_schermata.clicked.connect(self._scelta_schermata)
        self.btn_invia_punteggio.clicked.connect(self._invia_punteggio)
        self.btn_conferma.clicked.connect(lambda: self._conferma("conferma"))
        self.btn_contesta.clicked.connect(lambda: self._conferma("contesta"))
        self.avanzato.connect(lambda fatti, tot: self.stato_caricamento.setText(self.ctx.t("tornei_caricamento", fatti=fatti, tot=tot)))
        self.tornei.moduli.osserva(self._modulo_spento)
        self.ritraduci()
        self.aggiorna()

    # ------------------------------------------------ timer (si avviano solo nel programma vero)
    def avvia_timer(self) -> None:
        for timer in (self.timer_secondo, self.timer_registrazione, self.timer_match):
            timer.start()

    def ferma(self) -> None:
        for timer in (self.timer_secondo, self.timer_registrazione, self.timer_match):
            timer.stop()
        self.tornei.spegni_tutto()  # all'uscita tutto spento; i pezzi già registrati restano sul disco

    def giro_secondo(self) -> None:
        self.tornei.controlla()  # spegne i moduli scaduti (l'osservatore avvisa la persona)
        self.aggiorna_indicatore()

    def giro_registrazione(self) -> None:
        if self.tornei.moduli.attivi():
            self.ctx.esecutore.esegui(self.tornei.tick, None, self.ctx.mostra_errore)

    def giro_match(self) -> None:
        if self.tornei.torneo is None or not self.tornei.moduli.acceso("tornei"):
            return

        def lavoro():
            return self.tornei.match_corrente(), self.tornei.classifica(), self.tornei.registrazioni()

        self.ctx.esecutore.esegui(lavoro, self._disegna_torneo, self.ctx.mostra_errore)

    def _modulo_spento(self, modulo: str, motivo: str) -> None:
        self.ctx.messaggio.emit(self.ctx.t("tornei_scaduto_msg" if motivo == "scaduto" else "tornei_spento_msg", modulo=self.ctx.t(f"tornei_modulo_{modulo}")))
        self.aggiorna()

    # ------------------------------------------------ testi
    def ritraduci(self) -> None:
        t = self.ctx.t
        self.titolo.setText(t("tornei_titolo"))
        self.intro.setText(t("tornei_intro"))
        for nome, riga in self.righe.items():
            riga["nome"].setText(t(f"tornei_modulo_{nome}"))
            riga["descrizione"].setText(t(f"tornei_desc_{nome}"))
        self.consenso_aiuto.setText(t("tornei_consenso_leggi"))
        self.l_durata.setText(t("tornei_consenso_durata"))
        for i, s in enumerate(DURATE_S):
            self.durata.setItemText(i, t("tornei_durata_min", n=s // 60))
        self.btn_accetto.setText(t("tornei_accetto"))
        self.btn_annulla.setText(t("tornei_annulla"))
        self.codice_titolo.setText(t("tornei_codice_titolo"))
        self.codice_aiuto.setText(t("tornei_codice_aiuto"))
        self.btn_codice.setText(t("tornei_codice_cerca"))
        self.regolamento_titolo.setText(t("tornei_regolamento"))
        self.classifica_titolo.setText(t("tornei_classifica"))
        self.chk_microfono.setText(t("tornei_microfono"))
        self.registrazioni_titolo.setText(t("tornei_registrazioni"))
        self.registrazioni_vuote.setText(t("tornei_reg_vuota"))
        self.btn_carica.setText(t("tornei_reg_carica"))
        self.btn_elimina.setText(t("tornei_reg_elimina"))
        self.btn_aggiorna.setText(t("tornei_aggiorna"))
        self.punteggio_titolo.setText(t("tornei_punteggio_titolo"))
        self.l_mio.setText(t("tornei_mio"))
        self.l_loro.setText(t("tornei_loro"))
        self.btn_schermata.setText(t("tornei_schermata"))
        self.btn_invia_punteggio.setText(t("tornei_punteggio_invia"))
        self.btn_conferma.setText(t("tornei_conferma"))
        self.btn_contesta.setText(t("tornei_contesta"))
        self.match_titolo.setText(t("tornei_match_titolo"))
        self.aggiorna()

    def mostra(self) -> None:
        self.aggiorna()
        self.giro_match()

    # ------------------------------------------------ i moduli
    def aggiorna(self) -> None:
        t, ind = self.ctx.t, self.tornei.indicatori()
        for nome, riga in self.righe.items():
            stato = ind[nome]["stato"]
            if nome == "anticheat" and not ind["anticheat"]["disponibile"]:
                riga["stato"].setText(t("tornei_stato_spento"))
                riga["bottone"].setText(t("tornei_in_arrivo"))
                riga["bottone"].setEnabled(False)
                continue
            riga["stato"].setText(t("tornei_stato_acceso", ora=ora_locale(ind[nome]["scadenza"])) if stato == "acceso" else t(f"tornei_stato_{stato}"))
            riga["bottone"].setText(t("tornei_spegni") if stato == "acceso" else t("tornei_accendi"))
            riga["bottone"].setEnabled(nome != "registrazione" or ind["tornei"]["stato"] == "acceso" or stato == "acceso")
        tornei_acceso = ind["tornei"]["stato"] == "acceso"
        self.pannello_codice.setVisible(tornei_acceso and self.tornei.torneo is None and not (self._consenso and self._consenso["torneo"]))
        self.pannello_torneo.setVisible(tornei_acceso and self.tornei.torneo is not None)
        self.aggiorna_indicatore()

    def aggiorna_indicatore(self) -> None:
        testo = self.indicatore.aggiorna()
        if testo != self._ultimo_testo:
            self._ultimo_testo = testo
            self.indicatori_cambiati.emit(testo)

    def _premuto(self, nome: str) -> None:
        if self.tornei.moduli.acceso(nome):
            self.tornei.spegni(nome)  # l'osservatore aggiorna e avvisa
            return
        self.tornei.moduli.visto(nome)
        self.ctx.esecutore.esegui(lambda: self.tornei.documenti_modulo(nome), lambda docs: self._mostra_consenso(nome, docs, False), self._errore)

    def _errore(self, errore: Exception) -> None:
        self.esito.setText(self.ctx.testo_errore(errore))
        self.ctx.mostra_errore(errore)
        self.aggiorna()

    # ------------------------------------------------ consenso: documenti da leggere fino in fondo
    def _mostra_consenso(self, modulo: str, documenti: list[dict], torneo: bool) -> None:
        t = self.ctx.t
        self._consenso = {"modulo": modulo, "documenti": documenti, "letti": set(), "torneo": torneo}
        self.consenso_titolo.setText(t("tornei_consenso_titolo", modulo=t(f"tornei_modulo_{modulo}")))
        self.elenco_documenti.blockSignals(True)
        self.elenco_documenti.clear()
        for d in documenti:
            self.elenco_documenti.addItem(f"{d['titolo']} ({d['versione']})")
        self.elenco_documenti.blockSignals(False)
        self.l_durata.setVisible(not torneo)
        self.durata.setVisible(not torneo)
        self.pannello_consenso.setVisible(True)
        self.btn_accetto.setEnabled(False)
        self.elenco_documenti.setCurrentRow(0)
        self._documento_scelto(0)
        self.aggiorna()

    def _documento_scelto(self, riga: int) -> None:
        if not self._consenso or not 0 <= riga < len(self._consenso["documenti"]):
            return
        barra = self.testo.verticalScrollBar()
        barra.blockSignals(True)  # il vecchio punto di scorrimento non conta come «letto» per il documento nuovo
        self.testo.setPlainText(self._consenso["documenti"][riga]["testo"])
        barra.setValue(0)
        barra.blockSignals(False)
        QTimer.singleShot(0, self._controlla_lettura)

    def _controlla_lettura(self) -> None:
        """Un documento è letto quando la barra è in fondo (o il testo sta tutto nella vista). «Accetto» serve TUTTI i documenti letti."""
        if not self._consenso:
            return
        riga = self.elenco_documenti.currentRow()
        barra = self.testo.verticalScrollBar()
        if riga >= 0 and barra.value() >= barra.maximum():
            self._consenso["letti"].add(riga)
        self.btn_accetto.setEnabled(len(self._consenso["letti"]) == len(self._consenso["documenti"]))

    def _annulla(self) -> None:
        self._consenso = None
        self.pannello_consenso.setVisible(False)
        self.aggiorna()

    def _accetta(self) -> None:
        c = self._consenso
        if not c or len(c["letti"]) != len(c["documenti"]):
            return
        accettati = [(d["tipo"], d["versione"]) for d in c["documenti"]]
        durata = self.durata.currentData()
        if c["torneo"]:
            lavoro = lambda: self.tornei.conferma_torneo(accettati)  # noqa: E731
        else:
            lavoro = lambda: self.tornei.accendi(c["modulo"], c["documenti"], accettati, durata)  # noqa: E731
        self.btn_accetto.setEnabled(False)
        self.ctx.esecutore.esegui(lavoro, lambda _r: self._consenso_dato(), self._errore)

    def _consenso_dato(self) -> None:
        self._consenso = None
        self.pannello_consenso.setVisible(False)
        self.esito.setText("")
        self.aggiorna()
        self.giro_match()

    # ------------------------------------------------ codice del torneo
    def _cerca_codice(self) -> None:
        codice = self.codice.text()
        self.ctx.esecutore.esegui(lambda: self.tornei.entra_con_codice(codice), self._torneo_trovato, self._errore)

    def _torneo_trovato(self, proposto: dict) -> None:
        t = self.ctx.t
        self.regolamento.setPlainText(proposto["regolamento"])
        self._mostra_consenso("tornei", proposto["documenti"], True)
        self.consenso_titolo.setText(t("tornei_torneo_trovato", nome=proposto["torneo"]["nome"], gioco=proposto["torneo"]["gioco"]))

    # ------------------------------------------------ dashboard
    def _disegna_torneo(self, dati) -> None:
        t, match = self.ctx.t, dati[0]
        torneo = self.tornei.torneo
        if torneo is None:
            return
        self.torneo_nome.setText(t("tornei_torneo_trovato", nome=torneo["torneo"]["nome"], gioco=torneo["torneo"]["gioco"]))
        self.regolamento.setPlainText(torneo["regolamento"])
        if match:
            testo = t("tornei_match_riga", turno=match["turno"] or "-", avversari=", ".join(match["avversari"]) or "-") + "\n" + t(f"tornei_match_{match['stato']}")
            if match["inizio"]:
                testo += "\n" + t("tornei_match_inizio", ora=data_locale(match["inizio"]))
        else:
            testo = t("tornei_match_nessuno")
        self.match_testo.setText(testo)
        self.chk_microfono.setVisible(bool(match and match["registrazione"]["microfono"]))
        self.classifica.clear()
        righe = (dati[1] or {}).get("righe") if isinstance(dati[1], dict) else None
        for r in (righe if isinstance(righe, list) else [])[:50]:
            if isinstance(r, dict):
                self.classifica.addItem(f"{str(r.get('posizione', ''))[:4]}  {str(r.get('nome', ''))[:60]}  {str(r.get('punti', ''))[:10]}")
        if not self.classifica.count():
            self.classifica.addItem(t("tornei_classifica_vuota"))
        self._registrazioni = dati[2]
        self._disegna_registrazioni()
        self._disegna_punteggio(match)
        self.aggiorna_indicatore()  # la registrazione può essere partita o finita con questo match

    def _disegna_registrazioni(self) -> None:
        t = self.ctx.t
        self.elenco_registrazioni.clear()
        for r in self._registrazioni:
            riga = t("tornei_reg_riga", match=r["match_id"], caricati=r["caricati"], pezzi=r["pezzi"], mb=r["byte"] // MB)
            if r["protetta"]:
                riga += " | " + t("tornei_reg_protetta", data=data_locale(r["finestra_fino"]))
            if r["richiesta"]:
                riga += " | " + t("tornei_reg_richiesta", data=data_locale(r["richiesta"]["scadenza"]))
            self.elenco_registrazioni.addItem(riga)
        self.registrazioni_vuote.setVisible(not self._registrazioni)
        self._abilita_registrazione()

    def _selezionata(self) -> dict | None:
        riga = self.elenco_registrazioni.currentRow()
        return self._registrazioni[riga] if 0 <= riga < len(self._registrazioni) else None

    def _abilita_registrazione(self) -> None:
        r = self._selezionata()
        self.btn_carica.setEnabled(bool(r and r["richiesta"] and r["caricati"] < r["pezzi"] and r["stato"] == "chiusa" and self.tornei.moduli.acceso("registrazione")))
        self.btn_elimina.setEnabled(bool(r and not r["protetta"] and r["stato"] != "in_corso"))  # prima della fine della finestra di revisione: mai

    def _carica(self) -> None:
        r = self._selezionata()
        if not r:
            return
        self.btn_carica.setEnabled(False)
        self.ctx.esecutore.esegui(
            lambda: self.tornei.carica(r["match_id"], avanzamento=lambda fatti, tot: self.avanzato.emit(fatti, tot)),
            lambda _e: (self.ctx.messaggio.emit(self.ctx.t("tornei_reg_caricata")), self.giro_match()), self._errore,
        )

    def _elimina(self) -> None:
        r = self._selezionata()
        if r:
            self.ctx.esecutore.esegui(lambda: self.tornei.elimina_registrazione(r["match_id"]), lambda _e: self.giro_match(), self._errore)

    # ------------------------------------------------ punteggio
    def _disegna_punteggio(self, match: dict) -> None:
        t = self.ctx.t
        gsi = bool(match and match["punteggio"]["fonte"] == "gsi_cs2")
        manuale = bool(match) and not gsi and match["stato"] != "in_attesa"
        self.punteggio_testo.setText(t("tornei_punteggio_gsi") if gsi else t("tornei_punteggio_manuale"))
        self.btn_gsi.setText(t("tornei_gsi_copia", nome=self.tornei.configurazione_gsi()[0] if gsi else ""))
        self.btn_gsi.setVisible(gsi)
        for w in (self.mio, self.loro, self.l_mio, self.l_loro, self.btn_schermata, self.btn_invia_punteggio, self.nome_schermata):
            w.setVisible(manuale)
        proposto = match["punteggio"]["proposto"] if match else None
        da_confermare = bool(match and match["punteggio"]["da_confermare"] and proposto)
        self.btn_conferma.setVisible(da_confermare)
        self.btn_contesta.setVisible(da_confermare)
        if proposto:
            self.punteggio_testo.setText(t("tornei_punteggio_proposto", mio=proposto[0], loro=proposto[1]))
        elif self.tornei.punteggio_inviato:
            p = self.tornei.punteggio_inviato
            self.punteggio_testo.setText(t("tornei_punteggio_inviato", mio=p["mio"], loro=p["avversario"]))

    def _copia_gsi(self) -> None:
        _nome, testo = self.tornei.configurazione_gsi()
        self.ctx.appunti.imposta(testo)
        self.ctx.messaggio.emit(self.ctx.t("tornei_gsi_copiata"))

    def _scegli_screenshot(self) -> str:
        percorso, _filtro = QFileDialog.getOpenFileName(self, self.ctx.t("tornei_schermata"), "", "*.png *.jpg *.jpeg")
        return percorso

    def _scelta_schermata(self) -> None:
        percorso = self.scegli_screenshot()
        if percorso:
            self.schermata = percorso
            self.nome_schermata.setText(percorso.replace("\\", "/").rsplit("/", 1)[-1])

    def _invia_punteggio(self) -> None:
        mio, loro, schermata = self.mio.value(), self.loro.value(), self.schermata
        if not schermata:
            self.esito.setText(self.ctx.t("tornei_schermata_manca"))
            return
        self.ctx.esecutore.esegui(lambda: self.tornei.punteggio_manuale(mio, loro, schermata), lambda _e: (self.giro_match(), self.ctx.messaggio.emit(self.ctx.t("tornei_punteggio_partito"))), self._errore)

    def _conferma(self, esito: str) -> None:
        self.ctx.esecutore.esegui(lambda: self.tornei.punteggio_conferma(esito), lambda _e: self.giro_match(), self._errore)
