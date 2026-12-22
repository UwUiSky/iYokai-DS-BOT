"""
desktop/iyokai_desktop/gui/pagine/stato.py
==========================================
Editor dello stato (rich presence): testi, immagini, due bottoni, timer; anteprima in tempo reale con gli stessi
controlli che farà Discord (`presenza.costruisci`); profili salvati sul PC; rotazione tra più profili (minimo 20
secondi). Lo stato passa dal canale locale del client Discord, non dall'account.
Funzioni coperte: SPEC D.2, D.3, D.4
Dipende da: presenza.py, libreria.py
"""

from __future__ import annotations

from threading import Event

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QFormLayout, QFrame, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem, QPushButton,
    QSpinBox, QVBoxLayout,
)

from ..testo import Etichetta
from ... import presenza
from . import Pagina, etichetta

CAMPI_TESTO = ("details", "state", "large_image", "large_text", "small_image", "small_text")
TIMER_NESSUNO, TIMER_AVVIO, TIMER_FINE = 0, 1, 2


class PaginaStato(Pagina):
    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self._fermati_rotazione: Event | None = None
        self.titolo = etichetta("titolo")
        self.campi = {nome: QLineEdit() for nome in CAMPI_TESTO}
        for nome, campo in self.campi.items():
            campo.setMaxLength(presenza.MAX_CHIAVE_IMMAGINE if "image" in nome else presenza.MAX_TESTO)
        self.bottoni = [(QLineEdit(), QLineEdit()) for _ in range(presenza.MAX_BOTTONI)]
        for etichetta_b, url in self.bottoni:
            etichetta_b.setMaxLength(presenza.MAX_ETICHETTA)
            url.setMaxLength(presenza.MAX_URL)
        self.timer = QComboBox()
        self.minuti = QSpinBox()
        self.minuti.setRange(1, 7 * 24 * 60)
        self.minuti.setValue(30)
        self.anteprima = QFrame()
        self.anteprima.setProperty("ruolo", "scheda")
        self.a_titolo, self.a_riga1, self.a_riga2, self.a_bottoni = (Etichetta() for _ in range(4))
        self.a_errore = etichetta("errore")
        scheda = QVBoxLayout(self.anteprima)
        for w in (self.a_titolo, self.a_riga1, self.a_riga2, self.a_bottoni):
            w.setWordWrap(True)
            scheda.addWidget(w)
        self.profili = QListWidget()
        self.nome_profilo = QLineEdit()
        self.nome_profilo.setMaxLength(presenza.MAX_NOME_PROFILO)
        self.salva, self.elimina, self.applica, self.ferma = (QPushButton() for _ in range(4))
        self.applica.setProperty("ruolo", "primario")
        self.ogni = QSpinBox()
        self.ogni.setRange(presenza.MIN_INTERVALLO, 3600)
        self.ogni.setValue(30)
        self.avvia_rotazione, self.ferma_rotazione = QPushButton(), QPushButton()
        self.suggerimento_rotazione = etichetta("secondario")
        self.l_profili = etichetta("secondario")
        self.esito = etichetta("secondario")
        self.form = QFormLayout()
        self.l_campi = {nome: Etichetta() for nome in CAMPI_TESTO}
        for nome in CAMPI_TESTO:
            self.form.addRow(self.l_campi[nome], self.campi[nome])
        self.l_bottoni = [Etichetta() for _ in self.bottoni]
        for l, (e, u) in zip(self.l_bottoni, self.bottoni):
            riga = QHBoxLayout()
            riga.addWidget(e, 1)
            riga.addWidget(u, 2)
            self.form.addRow(l, riga)
        self.l_timer = Etichetta()
        riga_timer = QHBoxLayout()
        riga_timer.addWidget(self.timer)
        riga_timer.addWidget(self.minuti)
        self.l_minuti = Etichetta()
        riga_timer.addWidget(self.l_minuti)
        self.form.addRow(self.l_timer, riga_timer)

        sinistra = QVBoxLayout()
        sinistra.addLayout(self.form)
        sinistra.addWidget(self.anteprima)
        sinistra.addWidget(self.a_errore)
        azioni = QHBoxLayout()
        azioni.addWidget(self.applica)
        azioni.addWidget(self.ferma)
        azioni.addStretch(1)
        sinistra.addLayout(azioni)
        destra = QVBoxLayout()
        destra.addWidget(self.l_profili)
        destra.addWidget(self.profili, 1)
        destra.addWidget(self.nome_profilo)
        riga_p = QHBoxLayout()
        riga_p.addWidget(self.salva)
        riga_p.addWidget(self.elimina)
        destra.addLayout(riga_p)
        destra.addWidget(self.suggerimento_rotazione)
        riga_r = QHBoxLayout()
        riga_r.addWidget(self.ogni)
        riga_r.addWidget(self.avvia_rotazione)
        riga_r.addWidget(self.ferma_rotazione)
        destra.addLayout(riga_r)
        corpo = QHBoxLayout()
        corpo.addLayout(sinistra, 3)
        corpo.addLayout(destra, 2)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.addWidget(self.titolo)
        layout.addLayout(corpo, 1)
        layout.addWidget(self.esito)

        for campo in self.campi.values():
            campo.textChanged.connect(self.aggiorna_anteprima)
        for e, u in self.bottoni:
            e.textChanged.connect(self.aggiorna_anteprima)
            u.textChanged.connect(self.aggiorna_anteprima)
        self.timer.currentIndexChanged.connect(self.aggiorna_anteprima)
        self.minuti.valueChanged.connect(self.aggiorna_anteprima)
        self.profili.currentItemChanged.connect(self._profilo_scelto)
        self.salva.clicked.connect(self.salva_profilo)
        self.elimina.clicked.connect(self.elimina_profilo)
        self.applica.clicked.connect(self.applica_stato)
        self.ferma.clicked.connect(self.ferma_stato)
        self.avvia_rotazione.clicked.connect(self.avvia_la_rotazione)
        self.ferma_rotazione.clicked.connect(self.ferma_la_rotazione)
        self.ritraduci()

    # ------------------------------------------------ testi
    def ritraduci(self) -> None:
        t = self.ctx.t
        self.titolo.setText(t("stato_titolo"))
        for nome in CAMPI_TESTO:
            self.l_campi[nome].setText(t(f"stato_{nome}"))
        for i, l in enumerate(self.l_bottoni, 1):
            l.setText(t("stato_bottone", n=i))
        for e, u in self.bottoni:
            e.setPlaceholderText(t("stato_bottone_testo"))
            u.setPlaceholderText("https://")
        self.l_timer.setText(t("stato_timer"))
        self.l_minuti.setText(t("stato_minuti"))
        scelto = self.timer.currentIndex()
        self.timer.blockSignals(True)
        self.timer.clear()
        self.timer.addItems([t("stato_timer_nessuno"), t("stato_timer_avvio"), t("stato_timer_fine")])
        self.timer.setCurrentIndex(max(0, scelto))
        self.timer.blockSignals(False)
        self.l_profili.setText(t("stato_profili"))
        self.nome_profilo.setPlaceholderText(t("stato_nome_profilo"))
        self.salva.setText(t("stato_salva"))
        self.elimina.setText(t("stato_elimina"))
        self.applica.setText(t("stato_applica"))
        self.ferma.setText(t("stato_ferma"))
        self.suggerimento_rotazione.setText(t("stato_rotazione", min=presenza.MIN_INTERVALLO))
        self.avvia_rotazione.setText(t("stato_rotazione_avvia"))
        self.ferma_rotazione.setText(t("stato_rotazione_ferma"))
        self.aggiorna_anteprima()

    # ------------------------------------------------ i campi
    def leggi_campi(self) -> dict:
        """Ciò che c'è nel modulo, come lo vuole `presenza.costruisci` (campi vuoti omessi)."""
        campi: dict = {nome: c.text().strip() for nome, c in self.campi.items() if c.text().strip()}
        bottoni = [(e.text().strip(), u.text().strip()) for e, u in self.bottoni if e.text().strip() or u.text().strip()]
        if bottoni:
            campi["bottoni"] = bottoni
        if self.timer.currentIndex() == TIMER_AVVIO:
            campi["timer"] = "avvio"
        elif self.timer.currentIndex() == TIMER_FINE:
            campi["timer"] = str(self.minuti.value() * 60)
        return campi

    def metti_campi(self, campi: dict) -> None:
        for widget in [*self.campi.values(), self.timer, *(w for coppia in self.bottoni for w in coppia)]:
            widget.blockSignals(True)
        for nome, campo in self.campi.items():
            campo.setText(str(campi.get(nome, "")))
        bottoni = list(campi.get("bottoni") or [])
        for i, (e, u) in enumerate(self.bottoni):
            e.setText(str(bottoni[i][0]) if i < len(bottoni) else "")
            u.setText(str(bottoni[i][1]) if i < len(bottoni) else "")
        timer = campi.get("timer")
        self.timer.setCurrentIndex(TIMER_AVVIO if timer == "avvio" else TIMER_FINE if timer else TIMER_NESSUNO)
        if timer and timer != "avvio":
            try:
                self.minuti.setValue(max(1, int(timer) // 60))
            except (TypeError, ValueError):
                pass
        for widget in [*self.campi.values(), self.timer, *(w for coppia in self.bottoni for w in coppia)]:
            widget.blockSignals(False)
        self.aggiorna_anteprima()

    # ------------------------------------------------ anteprima
    def aggiorna_anteprima(self) -> None:
        """Disegna la scheda come la vedrà Discord; se i dati non vanno mostra perché e blocca «Applica» e «Salva»."""
        campi = self.leggi_campi()
        try:
            attivita = presenza.costruisci(campi)
        except presenza.ErrorePresenza as e:
            self.a_errore.setText(self.ctx.testo_errore(e) + (f" ({self.ctx.t('stato_' + e.campo)})" if e.campo in CAMPI_TESTO else ""))
            for w in (self.a_titolo, self.a_riga1, self.a_riga2, self.a_bottoni):
                w.clear()
            self.applica.setEnabled(False)
            self.salva.setEnabled(False)
            return
        self.a_errore.clear()
        self.a_titolo.setText(self.ctx.t("stato_anteprima"))
        self.a_riga1.setText(attivita.get("details", ""))
        self.a_riga2.setText(attivita.get("state", ""))
        self.a_bottoni.setText("   ".join(f"[ {b['label']} ]" for b in attivita.get("buttons", [])))
        self.applica.setEnabled(True)
        self.salva.setEnabled(True)

    # ------------------------------------------------ profili
    def mostra(self) -> None:
        scelto = self.nome_profilo.text()
        self.profili.blockSignals(True)
        self.profili.clear()
        for nome in self.ctx.programma.archivio.nomi():
            voce = QListWidgetItem(nome)
            voce.setFlags(voce.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            voce.setCheckState(Qt.CheckState.Unchecked)
            self.profili.addItem(voce)
            if nome == scelto:
                self.profili.setCurrentItem(voce)
        self.profili.blockSignals(False)

    def _profilo_scelto(self, voce, _prima=None) -> None:
        if voce is None:
            return
        campi = self.ctx.programma.archivio.carica(voce.text())
        if campi is not None:
            self.nome_profilo.setText(voce.text())
            self.metti_campi(campi)

    def salva_profilo(self) -> None:
        try:
            self.ctx.programma.archivio.salva(self.nome_profilo.text().strip(), self.leggi_campi())
        except presenza.ErrorePresenza as e:
            self.esito.setText(self.ctx.testo_errore(e))
            return
        self.esito.setText(self.ctx.t("stato_salvato"))
        self.mostra()

    def elimina_profilo(self) -> None:
        voce = self.profili.currentItem()
        if voce and self.ctx.programma.archivio.elimina(voce.text()):
            self.esito.setText(self.ctx.t("stato_eliminato"))
            self.nome_profilo.clear()
            self.mostra()

    # ------------------------------------------------ Discord
    def _esito(self, chiave: str):
        return lambda _r: self.esito.setText(self.ctx.t(chiave))

    def _errore(self, errore: Exception) -> None:
        self.esito.setText(self.ctx.testo_errore(errore))

    def applica_stato(self) -> None:
        campi = self.leggi_campi()
        self.ctx.esecutore.esegui(lambda: self.ctx.programma.presenza(campi), self._esito("stato_applicato"), self._errore)

    def ferma_stato(self) -> None:
        self.ctx.esecutore.esegui(lambda: self.ctx.programma.presenza(ferma=True), self._esito("stato_fermato"), self._errore)

    def profili_per_rotazione(self) -> list[str]:
        return [self.profili.item(i).text() for i in range(self.profili.count()) if self.profili.item(i).checkState() == Qt.CheckState.Checked]

    def avvia_la_rotazione(self) -> None:
        nomi, ogni = self.profili_per_rotazione(), self.ogni.value()
        if len(nomi) < 2:
            self.esito.setText(self.ctx.testo_errore(presenza.ErrorePresenza("servono_due_stati")))
            return
        self.ferma_la_rotazione()
        self._fermati_rotazione = fermati = Event()
        self.esito.setText(self.ctx.t("stato_rotazione_attiva"))
        self.ctx.esecutore.esegui(lambda: self.ctx.programma.rotazione(nomi, ogni, fermati), self._esito("stato_rotazione_finita"), self._errore)

    def ferma_la_rotazione(self) -> None:
        if self._fermati_rotazione:
            self._fermati_rotazione.set()
            self._fermati_rotazione = None
