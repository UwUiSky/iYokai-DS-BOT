"""
desktop/iyokai_desktop/gui/pagine/comandi.py
============================================
Pagina «Comandi»: l'indice dei comandi di iYokai per un server (e un canale, se si vuole), con ricerca, famiglie,
Tutti/Preferiti/Recenti e l'interruttore «mostra anche quelli che non posso usare» (in grigio, con il motivo). La scheda
di un comando mostra descrizione, opzioni, alias del server e un modulo che costruisce il testo («/gruppo comando
opzione:valore»), con «Copia», «Incolla in Discord» (spento di base: preme solo Ctrl+V, mai Invio) e il link alla wiki.
Nessuna rete e nessuna regola qui: tutto passa da `Programma`.
Funzioni coperte: SPEC D.15
Dipende da: libreria.py, incolla.py
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFormLayout, QHBoxLayout, QLineEdit, QPushButton, QTabBar, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from ..testo import testo_tooltip
from ...libreria import MOTIVI_CONOSCIUTI, TIPI_OPZIONE, ErroreComando, cerca_comandi, testo_del_comando
from . import Pagina, etichetta

VISTE = ("tutti", "preferiti", "recenti")
RUOLO = Qt.ItemDataRole.UserRole
VERO, FALSO = "true", "false"  # come li scrive Discord nel testo del comando
GRIGIO = QBrush(QColor(128, 128, 128))


def testo_motivo(t, motivo: dict) -> str:
    """Il motivo nella lingua scelta; un codice che il programma non conosce si legge com'è, senza rompere la scheda."""
    codice = str(motivo.get("codice") or "")
    dettaglio = motivo.get("dettaglio")
    dettaglio = ", ".join(str(d) for d in dettaglio) if isinstance(dettaglio, list) else str(dettaglio or "")
    chiave = f"cmd_motivo_{codice}"
    return t(chiave, dettaglio=dettaglio) if codice in MOTIVI_CONOSCIUTI else codice


class PaginaComandi(Pagina):
    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self.server: list[dict] = []
        self.indice: dict = {}
        self.famiglie: list[dict] = []
        self.wiki: dict[str, dict] = {}  # percorso -> pagina della wiki (dalla copia sul PC): la spiegazione lunga
        self.vista = "tutti"
        self.scheda: dict | None = None
        self.campi: dict[str, QWidget] = {}
        self._giro = 0

        self.titolo = etichetta("titolo")
        self.scelta_server = QComboBox()
        self.canale = QLineEdit()
        self.canale.setMaxLength(25)
        self.btn_aggiorna = QPushButton()
        self.ricerca = QLineEdit()
        self.anche_non_usabili = QCheckBox()
        self.viste = QTabBar()
        for _ in VISTE:
            self.viste.addTab("")
        self.albero = QTreeWidget()
        self.albero.setHeaderHidden(True)
        self.esito = etichetta("secondario")

        self.nome = etichetta("titolo")
        self.descrizione = etichetta()
        self.stato = etichetta()
        self.alias = etichetta("secondario")
        self.l_opzioni = etichetta("secondario")
        self.modulo = QFormLayout()
        self.l_testo = etichetta("secondario")
        self.testo = QLineEdit()
        self.testo.setReadOnly(True)
        self.errore = etichetta("errore")
        self.spiegazione = etichetta("secondario")
        self.btn_copia, self.btn_incolla, self.btn_preferito, self.btn_wiki = (QPushButton() for _ in range(4))
        self.btn_preferito.setCheckable(True)

        alto = QHBoxLayout()
        for w in (self.scelta_server, self.canale, self.btn_aggiorna):
            alto.addWidget(w)
        alto.setStretch(0, 1)
        sinistra = QVBoxLayout()
        for w in (self.ricerca, self.anche_non_usabili, self.viste, self.albero):
            sinistra.addWidget(w)
        sinistra.setStretch(3, 1)
        bottoni = QHBoxLayout()
        for w in (self.btn_copia, self.btn_incolla, self.btn_preferito, self.btn_wiki):
            bottoni.addWidget(w)
        destra = QVBoxLayout()
        for w in (self.nome, self.descrizione, self.stato, self.alias, self.l_opzioni):
            destra.addWidget(w)
        destra.addLayout(self.modulo)
        for w in (self.l_testo, self.testo, self.errore):
            destra.addWidget(w)
        destra.addLayout(bottoni)
        destra.addWidget(self.spiegazione)
        destra.addStretch(1)
        corpo = QHBoxLayout()
        corpo.addLayout(sinistra, 2)
        corpo.addLayout(destra, 3)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.addWidget(self.titolo)
        layout.addLayout(alto)
        layout.addLayout(corpo, 1)
        layout.addWidget(self.esito)

        self.scelta_server.activated.connect(lambda _i: self._carica_indice())
        self.canale.editingFinished.connect(self._carica_indice)
        self.btn_aggiorna.clicked.connect(self._carica_indice)
        self.ricerca.textChanged.connect(self._disegna)
        self.anche_non_usabili.toggled.connect(lambda _a: self._disegna())
        self.viste.currentChanged.connect(self._cambia_vista)
        self.albero.currentItemChanged.connect(lambda corrente, _prima: self._scelto(corrente))
        self.btn_copia.clicked.connect(self.copia)
        self.btn_incolla.clicked.connect(self.incolla)
        self.btn_preferito.clicked.connect(self._cambia_preferito)
        self.btn_wiki.clicked.connect(self._apri_wiki)
        self.ritraduci()

    # ------------------------------------------------ testi
    def ritraduci(self) -> None:
        t = self.ctx.t
        self.titolo.setText(t("cmd_titolo"))
        self.canale.setPlaceholderText(t("cmd_canale_segnaposto"))
        self.btn_aggiorna.setText(t("cmd_aggiorna"))
        self.ricerca.setPlaceholderText(t("cmd_cerca_segnaposto"))
        self.anche_non_usabili.setText(t("cmd_anche_non_usabili"))
        for i, vista in enumerate(VISTE):
            self.viste.setTabText(i, t(f"cmd_vista_{vista}"))
        self.l_testo.setText(t("cmd_testo_comando"))
        self.btn_copia.setText(t("cmd_copia"))
        self.btn_incolla.setText(t("cmd_incolla"))
        self.btn_wiki.setText(t("cmd_wiki"))
        self._disegna()

    # ------------------------------------------------ caricamento
    def mostra(self) -> None:
        """La pagina diventa visibile: elenco dei server (una volta) e indice del server scelto."""
        if not self.server:
            self.ctx.esecutore.esegui(self.ctx.programma.server, self._server_arrivati, self._errore)
        else:
            self._carica_indice()
        self.wiki = {c["percorso"]: c for f in (self.ctx.programma.wiki_locale() or {}).get("famiglie", []) for c in f.get("comandi", []) if "percorso" in c}
        self._riempi_scheda()

    def _server_arrivati(self, elenco: list[dict]) -> None:
        self.server = [s for s in elenco if s.get("id")]
        self.scelta_server.clear()
        for s in self.server:
            self.scelta_server.addItem(str(s.get("nome") or s["id"]), str(s["id"]))
        if not self.server:
            self.esito.setText(self.ctx.t("cmd_nessun_server"))
            self.indice, self.famiglie = {}, []
            self._disegna()
            return
        ultimo = self.ctx.imp.ultimo_server_comandi()
        self.scelta_server.setCurrentIndex(max(0, self.scelta_server.findData(ultimo)))
        self._carica_indice()

    def _carica_indice(self) -> None:
        server = self.scelta_server.currentData()
        if not server:
            return
        canale = self.canale.text().strip() or None
        self._giro += 1
        giro = self._giro
        self.ctx.esecutore.esegui(lambda: self.ctx.programma.comandi(server, canale), lambda d: self._indice_arrivato(giro, d), self._errore)

    def _indice_arrivato(self, giro: int, dati: dict) -> None:
        if giro != self._giro:
            return  # un'altra scelta è partita dopo: questa risposta è vecchia
        self.indice, self.famiglie = dati, list(dati.get("famiglie", []))
        self.esito.setText("")
        self._disegna()

    def _errore(self, errore: Exception) -> None:
        self.esito.setText(self.ctx.testo_errore(errore))
        self.ctx.mostra_errore(errore)

    # ------------------------------------------------ elenco
    def _cambia_vista(self, indice: int) -> None:
        self.vista = VISTE[indice] if 0 <= indice < len(VISTE) else "tutti"
        self._disegna()

    def _famiglie_della_vista(self) -> list[dict]:
        imp = self.ctx.imp
        solo_utilizzabili = not self.anche_non_usabili.isChecked()
        testo = self.ricerca.text()
        if self.vista == "preferiti":
            return cerca_comandi(self.famiglie, testo, solo_utilizzabili, imp.comandi_preferiti(), solo_preferiti=True)
        trovate = cerca_comandi(self.famiglie, testo, solo_utilizzabili)
        if self.vista == "recenti":
            ordine = imp.comandi_recenti()
            tutti = {c["percorso"]: c for f in trovate for c in f["comandi"]}
            return [{"nome": "", "nome_mostrato": self.ctx.t("cmd_vista_recenti"), "comandi": [tutti[p] for p in ordine if p in tutti]}] if any(p in tutti for p in ordine) else []
        return trovate

    def _disegna(self, *_args) -> None:
        t = self.ctx.t
        scelto = self.scheda["percorso"] if self.scheda else None
        self.albero.blockSignals(True)
        self.albero.clear()
        da_selezionare = None
        for famiglia in self._famiglie_della_vista():
            radice = QTreeWidgetItem([str(famiglia.get("nome_mostrato") or famiglia.get("nome") or "")])
            self.albero.addTopLevelItem(radice)
            for c in famiglia["comandi"]:
                voce = QTreeWidgetItem([str(c.get("nome") or c.get("percorso"))])
                voce.setData(0, RUOLO, c.get("percorso"))
                if not c.get("puoi", True):
                    voce.setForeground(0, GRIGIO)
                    voce.setToolTip(0, testo_tooltip("; ".join(testo_motivo(t, m) for m in c.get("motivi", []))))
                radice.addChild(voce)
                if c.get("percorso") == scelto:
                    da_selezionare = voce
            radice.setExpanded(bool(self.ricerca.text().strip()) or self.vista != "tutti" or len(self.famiglie) <= 3)
        self.albero.blockSignals(False)
        if da_selezionare is not None:
            self.albero.setCurrentItem(da_selezionare)
        if self.albero.topLevelItemCount() == 0 and not self.esito.text():
            self.esito.setText(t("cmd_vuoto"))
        elif self.albero.topLevelItemCount() > 0 and self.esito.text() == t("cmd_vuoto"):
            self.esito.setText("")
        if da_selezionare is None:
            self.scheda = None
            self._riempi_scheda()

    # ------------------------------------------------ scheda
    def _scelto(self, voce) -> None:
        percorso = voce.data(0, RUOLO) if voce is not None else None
        self.scheda = next((c for f in self.famiglie for c in f.get("comandi", []) if c.get("percorso") == percorso), None)
        self._riempi_scheda()

    def _svuota_modulo(self) -> None:
        while self.modulo.rowCount():
            self.modulo.removeRow(0)
        self.campi = {}

    def _riempi_scheda(self) -> None:
        t = self.ctx.t
        self._svuota_modulo()
        c = self.scheda
        for w in (self.nome, self.descrizione, self.stato, self.alias, self.l_opzioni, self.l_testo, self.testo, self.errore, self.spiegazione):
            w.setVisible(c is not None)
        for w in (self.btn_copia, self.btn_incolla, self.btn_preferito, self.btn_wiki):
            w.setVisible(c is not None)
        if c is None:
            self.descrizione.setVisible(True)
            self.descrizione.setText(t("cmd_scegli"))
            return
        self.nome.setText("/" + str(c.get("nome") or c["percorso"]))
        self.descrizione.setText(str(c.get("descrizione") or ""))
        if c.get("puoi", True):
            self.stato.setText(t("cmd_puoi"))
        else:
            self.stato.setText(t("cmd_non_puoi") + "\n" + "\n".join("• " + testo_motivo(t, m) for m in c.get("motivi", [])))
        prefissi = [str(p) for p in self.indice.get("prefissi", [])]
        self.alias.setVisible(bool(c.get("alias")))
        self.alias.setText(t("cmd_alias", alias=", ".join(p + a for a in c.get("alias", []) for p in prefissi[:1])))
        opzioni = c.get("opzioni", [])
        self.l_opzioni.setVisible(bool(opzioni))
        self.l_opzioni.setText(t("cmd_opzioni"))
        for o in opzioni:
            self._aggiungi_campo(o)
        pagina = self.wiki.get(c["percorso"], {})
        self.spiegazione.setVisible(bool(pagina.get("aiuto")))
        self.spiegazione.setText(t("cmd_spiegazione") + "\n" + str(pagina.get("aiuto") or ""))
        preferito = c["percorso"] in self.ctx.imp.comandi_preferiti()
        self.btn_preferito.setChecked(preferito)
        self.btn_preferito.setText("★" if preferito else "☆")
        self.btn_preferito.setToolTip(t("cmd_preferito_togli" if preferito else "cmd_preferito_aggiungi"))
        self._aggiorna_testo()

    def _aggiungi_campo(self, o: dict) -> None:
        t = self.ctx.t
        nome, tipo = str(o["nome"]), o.get("tipo") if o.get("tipo") in TIPI_OPZIONE else "string"
        if o.get("scelte") or tipo == "boolean":
            campo = QComboBox()
            campo.addItem("", "")
            if tipo == "boolean" and not o.get("scelte"):
                campo.addItem(t("si"), VERO)
                campo.addItem(t("no"), FALSO)
            for scelta in o.get("scelte", []):
                campo.addItem(str(scelta.get("nome")), str(scelta.get("nome")))
            campo.currentIndexChanged.connect(lambda _i: self._aggiorna_testo())
        else:
            campo = QLineEdit()
            campo.setMaxLength(500)
            suggerimento = t(f"cmd_tipo_{tipo}")
            if "minimo" in o or "massimo" in o:
                suggerimento += " · " + t("cmd_intervallo", minimo=o.get("minimo", "…"), massimo=o.get("massimo", "…"))
            campo.setPlaceholderText(suggerimento)
            campo.setEnabled(tipo != "attachment")
            campo.textChanged.connect(lambda _t: self._aggiorna_testo())
        if o.get("descrizione"):
            campo.setToolTip(testo_tooltip(o["descrizione"]))
        etichetta_campo = nome + (" *" if o.get("obbligatoria") else "")
        self.modulo.addRow(etichetta_campo, campo)
        self.campi[nome] = campo

    def valori(self) -> dict[str, str]:
        return {n: (c.currentData() if isinstance(c, QComboBox) else c.text()) or "" for n, c in self.campi.items()}

    def _aggiorna_testo(self) -> None:
        t = self.ctx.t
        c = self.scheda
        if c is None:
            return
        try:
            testo, mancanti = testo_del_comando(c, self.valori())
        except ErroreComando as errore:
            self.testo.setText("")
            self.errore.setText(t("cmd_err_valore", opzione=errore.opzione) if errore.codice == "valore_non_valido" else self.ctx.testo_errore(errore))
            self.btn_copia.setEnabled(False)
            self.btn_incolla.setEnabled(False)
            return
        self.testo.setText(testo)
        self.errore.setText(t("cmd_mancano", nomi=", ".join(mancanti)) if mancanti else "")
        self.btn_copia.setEnabled(True)
        self.btn_incolla.setEnabled(self.ctx.imp.flag("incolla_discord"))
        self.btn_incolla.setToolTip("" if self.ctx.imp.flag("incolla_discord") else t("cmd_incolla_spento"))

    # ------------------------------------------------ azioni
    def copia(self) -> None:
        if self.scheda is None or not self.testo.text():
            return
        try:
            self.ctx.programma.copia_comando(self.testo.text(), self.ctx.appunti.imposta, self.scheda["percorso"])
        except Exception as errore:  # noqa: BLE001 - un errore dei file o degli appunti si dice, la pagina resta
            self.ctx.mostra_errore(errore)
            return
        self.esito.setText(self.ctx.t("cmd_copiato"))
        self._disegna()

    def incolla(self) -> None:
        if self.scheda is None or not self.testo.text():
            return
        testo, percorso = self.testo.text(), self.scheda["percorso"]
        self.ctx.esecutore.esegui(
            lambda: self.ctx.programma.incolla_in_discord(testo, self.ctx.appunti.imposta, self.ctx.incollatore, percorso),
            lambda _r: self.esito.setText(self.ctx.t("cmd_incollato")),
            self._errore,
        )

    def _cambia_preferito(self, acceso: bool) -> None:
        if self.scheda is None:
            return
        try:
            self.ctx.imp.imposta_comando_preferito(self.scheda["percorso"], bool(acceso))
        except Exception as errore:  # noqa: BLE001 - «preferiti pieni» o un file che non scrive: si dice
            self.ctx.mostra_errore(errore)
        self._riempi_scheda()
        if self.vista == "preferiti":
            self._disegna()

    def _apri_wiki(self) -> None:
        if self.scheda is not None:
            self.ctx.programma.pagina_wiki_nel_browser(self.scheda["percorso"])
