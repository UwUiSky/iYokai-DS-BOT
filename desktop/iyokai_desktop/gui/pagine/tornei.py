"""
desktop/iyokai_desktop/gui/pagine/tornei.py
===========================================
Pagina «Tornei» (D166): i tre moduli (Tornei, Registrazione delle partite, Anticheat) tutti spenti di base; ogni accensione mostra
i documenti da leggere (si scorre fino in fondo, poi «Accetto») e chiede per quanto tempo. Prima il modulo Tornei (documenti del
programma), poi la scelta del torneo (codice o elenco) con i documenti del torneo, poi, se si vuole, la registrazione. Poi il
regolamento, il match attivo, la classifica, le registrazioni su questo PC (si caricano solo su richiesta del servizio; prima
della fine della finestra di revisione non si cancellano) e il punteggio (dal gioco, o scritto dal capitano con l'indirizzo della
schermata su Discord). In basso, sempre visibile, l'indicatore dei moduli accesi e della registrazione in corso. Niente rete
qui: tutto passa da `Programma.tornei`.
Funzioni coperte: SPEC D.19
Dipende da: tornei.py, moduli.py
"""

from __future__ import annotations

import threading
from datetime import datetime

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QMessageBox, QHBoxLayout, QLabel, QLineEdit, QListWidget, QPlainTextEdit, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from ...ac_avvio import ErroreAc
from ...tornei import Tornei
from ...moduli import DURATE_S, MODULI, ErroreModulo
from . import Pagina, etichetta

GIRO_SECONDO_MS = 1000
GIRO_REGISTRAZIONE_MS = 5000
GIRO_MATCH_MS = 10_000
ATTESA_USCITA_S = 5.0  # all'uscita: tempo massimo per fermare ffmpeg e mandare le revoche (il resto resta in coda)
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
        if ind["anticheat"]["stato"] == "acceso":
            parti.append(t("tornei_ind_anticheat", ora=ora_locale(ind["anticheat"]["scadenza"])))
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
        self._consenso: dict | None = None  # il consenso in corso: fase, modulo, documenti, letti, versione
        self._registrazioni: list[dict] = []
        self._uscendo = False
        self._popup_aperto: int | None = None
        self._pacchetti_in_corso: set[int] = set()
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
        # ---- iYokai AC: pulsante del torneo, avviso del riavvio, ultimo rapporto (solo con il modulo acceso)
        self.pannello_ac = QWidget()
        la = QVBoxLayout(self.pannello_ac)
        la.setContentsMargins(0, 8, 0, 0)
        self.ac_titolo, self.ac_stato, self.ac_avviso, self.ac_rapporto = etichetta("sezione"), etichetta("secondario"), etichetta(), etichetta("secondario")
        self.btn_ac_avvia, self.btn_ac_ora, self.btn_ac_5, self.btn_ac_rimanda = QPushButton(), QPushButton(), QPushButton(), QPushButton()
        for w in (self.ac_titolo, self.ac_stato, self.btn_ac_avvia, self.ac_avviso):
            la.addWidget(w)
        ra_ac = QHBoxLayout()
        for b in (self.btn_ac_ora, self.btn_ac_5, self.btn_ac_rimanda):
            ra_ac.addWidget(b)
        ra_ac.addStretch(1)
        la.addLayout(ra_ac)
        la.addWidget(self.ac_rapporto)
        self.pannello_ac.setVisible(False)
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
        self.elenco_titolo, self.elenco_vuoto = etichetta("sezione"), etichetta("secondario")
        self.elenco_tornei = QListWidget()
        self.elenco_tornei.setMaximumHeight(110)
        self.btn_scegli = QPushButton()
        self._elenco: list[dict] = []
        for w in (self.codice_titolo, self.codice_aiuto, self.codice, self.btn_codice, self.elenco_titolo, self.elenco_vuoto, self.elenco_tornei, self.btn_scegli):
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
        self.btn_invia_punteggio = QPushButton()
        self.btn_conferma, self.btn_contesta = QPushButton(), QPushButton()
        self.link_schermata, self.avversario, self.motivo = QLineEdit(), QLineEdit(), QLineEdit()
        self.link_schermata.setMaxLength(500)
        self.avversario.setMaxLength(20)
        self.motivo.setMaxLength(200)
        self.btn_avversario = QPushButton()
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
        ra = QHBoxLayout()
        ra.addWidget(self.avversario)
        ra.addWidget(self.btn_avversario)
        lt.addLayout(ra)
        rp = QHBoxLayout()
        for w in (self.l_mio, self.mio, self.l_loro, self.loro, self.btn_invia_punteggio):
            rp.addWidget(w)
        lt.addLayout(rp)
        lt.addWidget(self.link_schermata)
        lt.addWidget(self.motivo)
        rc = QHBoxLayout()
        rc.addWidget(self.btn_conferma)
        rc.addWidget(self.btn_contesta)
        rc.addStretch(1)
        lt.addLayout(rc)
        self.pannello_torneo.setVisible(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        for w in (self.titolo, self.intro, self.esito, pannello_moduli, self.pannello_ac, self.pannello_consenso, self.pannello_codice, self.pannello_torneo):
            layout.addWidget(w)
        layout.addStretch(1)

        self.elenco_documenti.currentRowChanged.connect(self._documento_scelto)
        barra = self.testo.verticalScrollBar()
        barra.valueChanged.connect(lambda _v: self._controlla_lettura())
        barra.rangeChanged.connect(lambda _a, _b: self._controlla_lettura())
        self.btn_ac_avvia.clicked.connect(lambda: self._ac_azione(self.tornei.ac_avvia))
        self.btn_ac_ora.clicked.connect(lambda: self._ac_azione(lambda: self.tornei.ac_riavvio("ora")))
        self.btn_ac_5.clicked.connect(lambda: self._ac_azione(lambda: self.tornei.ac_riavvio("tra_5_minuti")))
        self.btn_ac_rimanda.clicked.connect(lambda: self._ac_azione(lambda: self.tornei.ac_riavvio("rimanda")))
        self.btn_accetto.clicked.connect(self._accetta)
        self.btn_annulla.clicked.connect(self._annulla)
        self.btn_codice.clicked.connect(self._cerca_codice)
        self.codice.returnPressed.connect(self._cerca_codice)
        self.btn_aggiorna.clicked.connect(self.giro_match)
        self.btn_carica.clicked.connect(self._carica)
        self.btn_elimina.clicked.connect(self._elimina)
        self.elenco_registrazioni.currentRowChanged.connect(lambda _r: self._abilita_registrazione())
        self.btn_gsi.clicked.connect(self._copia_gsi)
        self.btn_scegli.clicked.connect(self._scelto_dall_elenco)
        self.btn_avversario.clicked.connect(self._imposta_avversario)
        self.btn_invia_punteggio.clicked.connect(self._invia_punteggio)
        self.btn_conferma.clicked.connect(self._conferma)
        self.btn_contesta.clicked.connect(self._contesta)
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
        self._uscendo = True  # la chiusura la fa sotto, con un tempo massimo: non la rimanda anche l'osservatore
        self.tornei.spegni_tutto()  # all'uscita tutto spento; i pezzi già registrati restano sul disco
        # ffmpeg si ferma e le revoche partono, ma con un tempo massimo: quelle non arrivate restano salvate e ripartono al prossimo avvio
        lavoro = threading.Thread(target=self._chiudi_uscendo, name="tornei-uscita", daemon=True)
        lavoro.start()
        lavoro.join(ATTESA_USCITA_S)

    def _chiudi_uscendo(self) -> None:
        try:
            self.tornei.chiudi_pendenti()
        except Exception:  # noqa: BLE001 - uscendo non c'è nessuno a cui dirlo; le revoche restano in coda
            pass

    def giro_secondo(self) -> None:
        self.tornei.controlla()  # spegne i moduli scaduti (l'osservatore avvisa la persona)
        self.aggiorna_indicatore()

    def giro_registrazione(self) -> None:
        if self.tornei.moduli.attivi() or self.tornei.in_sospeso() or self.tornei.flusso.seguiti:
            self.ctx.esecutore.esegui(self.tornei.tick, lambda _r: self.giro_flusso(), self.ctx.mostra_errore)

    def giro_flusso(self) -> None:
        """Gli avvisi del torneo con l'AC (D197): riavvio a 5 minuti, uscita dal torneo, popup di fine con pulizia e riavvio."""
        t = self.ctx.t
        self._installa_pacchetti()  # dopo un riavvio elevato il pacchetto si prende da qui
        for e in self.tornei.flusso_eventi():
            if e["tipo"] == "riavvio":
                self.ctx.messaggio.emit(t("tornei_flusso_riavvio_msg", nome=e["nome"]))
            elif e["tipo"] == "riavvio_errore":
                self.ctx.messaggio.emit(t("tornei_flusso_errore_msg", nome=e["nome"], errore=self.ctx.testo_errore(ErroreAc(e["codice"]))))
            elif e["tipo"] == "bannato":
                self.ctx.messaggio.emit(t("err_ac_hardware_bannato"))
            elif e["tipo"] == "escluso":
                self.ctx.messaggio.emit(t("tornei_flusso_escluso_squadra_msg" if e["con_la_squadra"] else "tornei_flusso_escluso_msg", nome=e["nome"]))
            elif e["tipo"] == "fine":
                self._popup_fine(e)

    def _popup_fine(self, evento: dict) -> None:
        """«Il torneo è finito, ora puoi riavviare il PC. Buon game»: un solo popup per torneo, finché non lo si conferma."""
        if self._popup_aperto == evento["torneo"]:
            return
        self._popup_aperto = evento["torneo"]
        t = self.ctx.t
        finestra = QMessageBox(self)
        finestra.setWindowTitle(t("tornei_flusso_fine_titolo"))
        finestra.setText(t("tornei_flusso_fine_testo"))
        finestra.addButton(t("tornei_flusso_fine_bottone"), QMessageBox.ButtonRole.AcceptRole)
        finestra.setModal(True)
        finestra.buttonClicked.connect(lambda _b, ev=evento: self._fine_confermata(ev))
        finestra.show()

    def _fine_confermata(self, evento: dict) -> None:
        self._popup_aperto = None
        self.ctx.esecutore.esegui(lambda: self.tornei.flusso_fine(evento["torneo"]), lambda _r: self.aggiorna(), self._errore)

    def giro_match(self) -> None:
        if self.tornei.torneo is None or not self.tornei.moduli.acceso("tornei"):
            return

        def lavoro():
            return self.tornei.match_corrente(), self.tornei.classifica(), self.tornei.registrazioni()

        self.ctx.esecutore.esegui(lavoro, self._disegna_torneo, self.ctx.mostra_errore)

    def _modulo_spento(self, modulo: str, motivo: str) -> None:
        self.ctx.messaggio.emit(self.ctx.t("tornei_scaduto_msg" if motivo == "scaduto" else "tornei_spento_msg", modulo=self.ctx.t(f"tornei_modulo_{modulo}")))
        self.aggiorna()
        if not self._uscendo:
            self.ctx.esecutore.esegui(self.tornei.chiudi_pendenti, None, self.ctx.mostra_errore)  # ffmpeg, impronte e revoche: fuori dal filo grafico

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
        self.link_schermata.setPlaceholderText(t("tornei_schermata_link"))
        self.avversario.setPlaceholderText(t("tornei_avversario"))
        self.motivo.setPlaceholderText(t("tornei_motivo"))
        self.btn_avversario.setText(t("tornei_avversario_imposta"))
        self.elenco_titolo.setText(t("tornei_elenco_titolo"))
        self.elenco_vuoto.setText(t("tornei_elenco_vuoto"))
        self.btn_scegli.setText(t("tornei_scegli"))
        self.btn_invia_punteggio.setText(t("tornei_punteggio_invia"))
        self.btn_conferma.setText(t("tornei_conferma"))
        self.btn_contesta.setText(t("tornei_contesta"))
        self.match_titolo.setText(t("tornei_match_titolo"))
        self.ac_titolo.setText(t("tornei_ac_titolo"))
        self.btn_ac_avvia.setText(t("tornei_ac_avvia"))
        self.btn_ac_ora.setText(t("tornei_ac_riavvia_ora"))
        self.btn_ac_5.setText(t("tornei_ac_riavvia_5"))
        self.btn_ac_rimanda.setText(t("tornei_ac_rimanda"))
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
            if nome == "anticheat":
                riga["descrizione"].setText(t("tornei_desc_anticheat_ok"))
            riga["stato"].setText(t("tornei_stato_acceso", ora=ora_locale(ind[nome]["scadenza"])) if stato == "acceso" else t(f"tornei_stato_{stato}"))
            riga["bottone"].setText(t("tornei_spegni") if stato == "acceso" else t("tornei_accendi"))
            riga["bottone"].setEnabled(nome not in ("registrazione", "anticheat") or (ind["tornei"]["stato"] == "acceso" and self.tornei.torneo is not None) or stato == "acceso")
        self._disegna_ac()
        tornei_acceso = ind["tornei"]["stato"] == "acceso"
        self.pannello_codice.setVisible(tornei_acceso and self.tornei.torneo is None and self._consenso is None)
        self.pannello_torneo.setVisible(tornei_acceso and self.tornei.torneo is not None)
        self.aggiorna_indicatore()

    def _disegna_ac(self) -> None:
        """Il pannello di iYokai AC: visibile solo con il modulo acceso. Mai pipe o rete qui: lo stato è quello già letto dal client."""
        t, ac = self.ctx.t, self.tornei.ac_stato()
        self.pannello_ac.setVisible(self.tornei.ac_attivo())
        pulsante = ac["pulsante"]
        self.ac_stato.setText(t(f"tornei_ac_stato_{pulsante}"))
        self.btn_ac_avvia.setVisible(pulsante == "avvia")
        avviso = ac["avviso"]
        self.ac_avviso.setVisible(avviso is not None)
        self.ac_avviso.setText(t("tornei_ac_scade_tra", s=avviso["scade_tra_s"]) if avviso and avviso["scade_tra_s"] is not None else "")
        azioni = avviso["azioni"] if avviso else []
        self.btn_ac_ora.setVisible("ora" in azioni)
        self.btn_ac_5.setVisible("tra_5_minuti" in azioni)
        self.btn_ac_rimanda.setVisible("rimanda" in azioni)
        esito = ac["rapporto"]
        self.ac_rapporto.setVisible(esito is not None)
        if esito is not None:
            self.ac_rapporto.setText(t("tornei_ac_rapporto_no" if esito.get("esito") == "non_firmato" else "tornei_ac_rapporto_ok"))

    def _ac_azione(self, azione) -> None:
        """Un comando alla pipe del servizio AC, da un filo di lavoro (mai quello grafico)."""
        self.ctx.esecutore.esegui(azione, lambda _r: self.aggiorna(), self._errore)

    def aggiorna_indicatore(self) -> None:
        testo = self.indicatore.aggiorna()
        if testo != self._ultimo_testo:
            self._ultimo_testo = testo
            self.indicatori_cambiati.emit(testo)

    def _premuto(self, nome: str) -> None:
        if self.tornei.moduli.acceso(nome):
            self.tornei.spegni(nome)  # l'osservatore aggiorna, avvisa e manda a un filo di lavoro la chiusura e le revoche
            return
        self.tornei.moduli.visto(nome)
        if nome == "tornei":
            self._mostra_consenso("locale", nome, self._documenti_locali(nome), None)
        else:
            torneo = self.tornei.torneo
            self._mostra_consenso("anticheat" if nome == "anticheat" else "registrazione", nome, self._documenti_locali(nome) + self._documenti_torneo(torneo), torneo["dichiarazione"]["versione"])

    def _errore(self, errore: Exception) -> None:
        self.esito.setText(self.ctx.testo_errore(errore))
        self.ctx.mostra_errore(errore)
        self.aggiorna()

    # ------------------------------------------------ documenti da leggere
    def _documenti_locali(self, modulo: str) -> list[dict]:
        t = self.ctx.t
        return [{"titolo": t(f"tornei_modulo_{modulo}"), "testo": t(f"tornei_doc_{modulo}")}]

    def _documenti_torneo(self, torneo: dict) -> list[dict]:
        """I documenti del torneo come li dà il servizio, più l'informativa su chi riceve i dati e per quanto tempo."""
        t, d = self.ctx.t, torneo["dichiarazione"]
        docs = []
        for doc in d["documenti"]:
            chiave = f"tornei_doc_{doc['tipo']}"
            titolo = t(chiave)
            docs.append({"titolo": doc["tipo"].capitalize() if titolo == chiave else titolo, "testo": doc["testo"]})
        partner = ", ".join(d["partner"]) or t("tornei_partner_nessuno")
        docs.append({"titolo": t("tornei_doc_informativa"), "testo": t("tornei_informativa", partner=partner, giorni=d["giorni"] or "-")})
        return docs

    def _mostra_consenso(self, fase: str, modulo: str, documenti: list[dict], versione: str | None) -> None:
        t = self.ctx.t
        self._consenso = {"fase": fase, "modulo": modulo, "documenti": documenti, "letti": set(), "versione": versione}
        self.consenso_titolo.setText(t("tornei_consenso_titolo", modulo=t(f"tornei_modulo_{modulo}")))
        self.elenco_documenti.blockSignals(True)
        self.elenco_documenti.clear()
        for d in documenti:
            self.elenco_documenti.addItem(d["titolo"])
        self.elenco_documenti.blockSignals(False)
        con_durata = fase != "torneo"
        self.l_durata.setVisible(con_durata)
        self.durata.setVisible(con_durata)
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
        durata, versione = self.durata.currentData(), c["versione"]
        if c["fase"] == "locale":
            lavoro = lambda: self.tornei.accendi(c["modulo"], durata)  # noqa: E731
        elif c["fase"] == "torneo":
            lavoro = lambda: self.tornei.conferma_torneo(versione)  # noqa: E731
        elif c["fase"] == "anticheat":
            lavoro = lambda: self.tornei.accendi_anticheat(versione, durata)  # noqa: E731
        else:
            lavoro = lambda: self.tornei.accendi_registrazione(versione, durata)  # noqa: E731
        self.btn_accetto.setEnabled(False)
        self.ctx.esecutore.esegui(lavoro, lambda _r: self._consenso_dato(c["fase"]), self._errore)

    def _consenso_dato(self, fase: str) -> None:
        self._consenso = None
        self.pannello_consenso.setVisible(False)
        self.esito.setText("")
        self.aggiorna()
        if fase == "locale":
            self.ctx.esecutore.esegui(self.tornei.tornei_della_persona, self._disegna_elenco, self._errore)
        if fase == "anticheat" and self.tornei.torneo and self.tornei.torneo.get("ac_richiesto"):
            self._modalita_torneo(self.tornei.torneo["id"])
        self.giro_match()

    def _modalita_torneo(self, torneo: int) -> None:
        """Torneo con l'AC (D197): il programma si rilancia con il permesso di amministratore, poi scarica e installa il pacchetto."""
        try:
            if self.tornei.modalita_torneo(torneo):
                if Tornei.eleva_se_serve({torneo}):
                    QApplication.instance().quit()  # quello elevato parte da solo
                return
        except ErroreAc as e:  # D198: installazione non sicura, niente modalità torneo («Reinstalla iYokai con l'installatore ufficiale»)
            self._errore(e)
            return
        self._installa_pacchetti()

    def _installa_pacchetti(self) -> None:
        for torneo in self.tornei.pacchetti_dovuti():
            if torneo not in self._pacchetti_in_corso:
                self._pacchetti_in_corso.add(torneo)
                self.ctx.esecutore.esegui(lambda t=torneo: self.tornei.installa_pacchetto(t), lambda _r, t=torneo: self._pacchetto_fatto(t),
                                          lambda e, t=torneo: (self._pacchetti_in_corso.discard(t), self._errore(e)))

    def _pacchetto_fatto(self, torneo: int) -> None:
        self._pacchetti_in_corso.discard(torneo)
        self.ctx.messaggio.emit(self.ctx.t("tornei_flusso_pacchetto_msg"))
        self.aggiorna()

    # ------------------------------------------------ codice del torneo e tornei della persona
    def _cerca_codice(self) -> None:
        codice = self.codice.text()
        self.ctx.esecutore.esegui(lambda: self.tornei.entra_con_codice(codice), self._torneo_scelto, self._errore)

    def _disegna_elenco(self, elenco: list[dict]) -> None:
        self._elenco = elenco
        self.elenco_tornei.clear()
        for torneo in elenco:
            self.elenco_tornei.addItem(self.ctx.t("tornei_torneo_trovato", nome=torneo["nome"], gioco=torneo["gioco"]))
        self.elenco_vuoto.setVisible(not elenco)
        self.btn_scegli.setEnabled(bool(elenco))
        self.aggiorna()

    def _scelto_dall_elenco(self) -> None:
        riga = self.elenco_tornei.currentRow()
        if 0 <= riga < len(self._elenco):
            torneo_id = self._elenco[riga]["id"]
            self.ctx.esecutore.esegui(lambda: self.tornei.scegli_torneo(torneo_id), self._torneo_scelto, self._errore)

    def _torneo_scelto(self, torneo: dict) -> None:
        """Il torneo c'è (dal codice o dall'elenco): si leggono i suoi documenti, poi «Accetto» dà il consenso al servizio."""
        self._mostra_consenso("torneo", "tornei", self._documenti_torneo(torneo), torneo["dichiarazione"]["versione"])
        self.consenso_titolo.setText(self.ctx.t("tornei_torneo_trovato", nome=torneo["nome"], gioco=torneo["gioco"]))

    # ------------------------------------------------ dashboard
    def _disegna_torneo(self, dati) -> None:
        t, match = self.ctx.t, dati[0]
        torneo = self.tornei.torneo
        if torneo is None:
            return
        self.torneo_nome.setText(t("tornei_torneo_trovato", nome=torneo["nome"], gioco=torneo["gioco"]))
        self.regolamento.setPlainText(self.tornei.regolamento())
        contro = self.tornei.nome_avversario()
        self.match_testo.setText((t("tornei_match_contro", id=match["id"], nome=contro) if contro else t("tornei_match_attivo", id=match["id"])) if match else t("tornei_match_nessuno"))
        self.chk_microfono.setVisible(True)
        self.classifica.clear()
        righe = (dati[1] or {}).get("righe") if isinstance(dati[1], dict) else None
        for posto, r in enumerate((righe if isinstance(righe, list) else [])[:50], 1):
            if isinstance(r, dict):
                self.classifica.addItem(t("tornei_class_riga", pos=posto, giocatore=str(r.get("nome") or r.get("giocatore", ""))[:24], punti=str(r.get("punti", ""))[:10],
                                          giocati=str(r.get("giocati", ""))[:6], diff=str(r.get("differenza", ""))[:8]))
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
                riga += " | " + t(f"tornei_reg_{r['richiesta']['stato']}", data=data_locale(r["richiesta"]["scadenza"]))
            self.elenco_registrazioni.addItem(riga)
        self.registrazioni_vuote.setVisible(not self._registrazioni)
        self._abilita_registrazione()

    def _selezionata(self) -> dict | None:
        riga = self.elenco_registrazioni.currentRow()
        return self._registrazioni[riga] if 0 <= riga < len(self._registrazioni) else None

    def _abilita_registrazione(self) -> None:
        r = self._selezionata()
        self.btn_carica.setEnabled(bool(r and r["richiesta"] and r["richiesta"]["stato"] == "in_attesa" and r["caricati"] < r["pezzi"] and r["stato"] == "chiusa" and self.tornei.moduli.acceso("registrazione")))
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
        t, tornei = self.ctx.t, self.tornei
        gsi = tornei.fonte_ufficiale()
        conosciuto = tornei.ultimo_match is not None
        self.punteggio_testo.setText(t("tornei_punteggio_gsi") if gsi else t("tornei_punteggio_manuale"))
        self.btn_gsi.setText(t("tornei_gsi_copia", nome=tornei.configurazione_gsi()[0] if gsi else ""))
        self.btn_gsi.setVisible(gsi)
        for w in (self.mio, self.loro, self.l_mio, self.l_loro, self.link_schermata, self.btn_invia_punteggio, self.avversario, self.btn_avversario, self.motivo,
                  self.btn_conferma, self.btn_contesta):
            w.setVisible(conosciuto)
        for w in (self.avversario, self.btn_avversario):
            w.setVisible(conosciuto and tornei.avversario_id is None)  # l'ID a mano solo se il servizio non ha dato l'avversario
        for w in (self.mio, self.loro, self.l_mio, self.l_loro, self.link_schermata, self.btn_invia_punteggio):
            w.setVisible(conosciuto and not (gsi and bool(match)))  # col gioco che manda il punteggio, quello scritto a mano non serve
        if tornei.errore_punteggio:
            self.punteggio_testo.setText(self.ctx.testo_errore(ErroreModulo(tornei.errore_punteggio)))
        elif tornei.punteggio_inviato:
            p = tornei.punteggio_inviato
            self.punteggio_testo.setText(t("tornei_punteggio_inviato", mio=p["mio"], loro=p["avversario"]))

    def _copia_gsi(self) -> None:
        _nome, testo = self.tornei.configurazione_gsi()
        self.ctx.appunti.imposta(testo)
        self.ctx.messaggio.emit(self.ctx.t("tornei_gsi_copiata"))

    def _imposta_avversario(self) -> None:
        testo = self.avversario.text()
        self.ctx.esecutore.esegui(lambda: self.tornei.imposta_avversario(testo), lambda _e: self.giro_match(), self._errore)

    def _invia_punteggio(self) -> None:
        mio, loro, link, avversario = self.mio.value(), self.loro.value(), self.link_schermata.text(), self.avversario.text()

        def lavoro():
            if avversario.strip():
                self.tornei.imposta_avversario(avversario)
            return self.tornei.punteggio_manuale(mio, loro, link)

        self.ctx.esecutore.esegui(lavoro, lambda _e: (self.giro_match(), self.ctx.messaggio.emit(self.ctx.t("tornei_punteggio_partito"))), self._errore)

    def _conferma(self) -> None:
        self.ctx.esecutore.esegui(self.tornei.punteggio_conferma, lambda _e: self.ctx.messaggio.emit(self.ctx.t("tornei_punteggio_confermato")), self._errore)

    def _contesta(self) -> None:
        motivo = self.motivo.text()
        self.ctx.esecutore.esegui(lambda: self.tornei.punteggio_contesta(motivo), lambda _e: self.ctx.messaggio.emit(self.ctx.t("tornei_punteggio_contestato")), self._errore)
