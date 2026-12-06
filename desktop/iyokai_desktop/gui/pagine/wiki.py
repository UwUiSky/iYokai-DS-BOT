"""
desktop/iyokai_desktop/gui/pagine/wiki.py
=========================================
Pagina «Wiki»: le pagine della wiki dei comandi nella lingua del programma (descrizione, spiegazione, opzioni), con
ricerca. Si apre subito con la copia salvata su questo PC (si legge anche senza rete) e poi si aggiorna dal servizio.
«Apri nel pannello» porta alla stessa pagina nel browser. Nessuna rete qui: tutto passa da `Programma`.
Funzioni coperte: SPEC D.15
Dipende da: libreria.py
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QPushButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout

from ...libreria import TIPI_OPZIONE, cerca_comandi
from . import Pagina, etichetta

RUOLO = Qt.ItemDataRole.UserRole


class PaginaWiki(Pagina):
    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self.famiglie: list[dict] = []
        self.pagina: dict | None = None
        self._giro = 0
        self.titolo = etichetta("titolo")
        self.ricerca = QLineEdit()
        self.albero = QTreeWidget()
        self.albero.setHeaderHidden(True)
        self.nome = etichetta("titolo")
        self.corpo = etichetta()
        self.corpo.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.stato = etichetta("secondario")
        self.btn_pannello = QPushButton()
        sinistra = QVBoxLayout()
        sinistra.addWidget(self.ricerca)
        sinistra.addWidget(self.albero, 1)
        destra = QVBoxLayout()
        for w in (self.nome, self.corpo):
            destra.addWidget(w)
        destra.addWidget(self.btn_pannello)
        destra.addStretch(1)
        corpo = QHBoxLayout()
        corpo.addLayout(sinistra, 2)
        corpo.addLayout(destra, 3)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.addWidget(self.titolo)
        layout.addLayout(corpo, 1)
        layout.addWidget(self.stato)
        self.ricerca.textChanged.connect(self._disegna)
        self.albero.currentItemChanged.connect(lambda corrente, _prima: self._scelta(corrente))
        self.btn_pannello.clicked.connect(self._apri_nel_pannello)
        self.ritraduci()

    def ritraduci(self) -> None:
        t = self.ctx.t
        self.titolo.setText(t("wik_titolo"))
        self.ricerca.setPlaceholderText(t("wik_cerca_segnaposto"))
        self.btn_pannello.setText(t("wik_apri_pannello"))
        self._disegna()
        self._mostra_pagina()

    # ------------------------------------------------ caricamento: prima la copia sul PC, poi il servizio
    def mostra(self) -> None:
        locale = self.ctx.programma.wiki_locale()
        if locale is not None and not self.famiglie:
            self.famiglie = list(locale.get("famiglie", []))
            self._disegna()
        self._giro += 1
        giro = self._giro
        self.ctx.esecutore.esegui(self.ctx.programma.wiki, lambda r: self._arrivata(giro, r), self._errore)

    def _arrivata(self, giro: int, esito: tuple[dict, bool]) -> None:
        if giro != self._giro:
            return
        dati, da_copia = esito
        self.famiglie = list(dati.get("famiglie", []))
        self.stato.setText(self.ctx.t("wik_da_copia" if da_copia else "wik_aggiornata"))
        self._disegna()

    def _errore(self, errore: Exception) -> None:
        senza_copia = not self.famiglie
        self.stato.setText(self.ctx.t("wik_nessuna_copia") if senza_copia else self.ctx.testo_errore(errore))
        self.ctx.mostra_errore(errore)

    # ------------------------------------------------ elenco e pagina
    def _disegna(self, *_args) -> None:
        t = self.ctx.t
        scelto = self.pagina["percorso"] if self.pagina else None
        self.albero.blockSignals(True)
        self.albero.clear()
        da_selezionare = None
        for famiglia in cerca_comandi(self.famiglie, self.ricerca.text(), solo_utilizzabili=False):
            radice = QTreeWidgetItem([str(famiglia.get("nome_mostrato") or famiglia.get("nome") or "")])
            self.albero.addTopLevelItem(radice)
            for c in famiglia["comandi"]:
                voce = QTreeWidgetItem([str(c.get("nome") or c.get("percorso"))])
                voce.setData(0, RUOLO, c.get("percorso"))
                radice.addChild(voce)
                if c.get("percorso") == scelto:
                    da_selezionare = voce
            radice.setExpanded(bool(self.ricerca.text().strip()))
        self.albero.blockSignals(False)
        if da_selezionare is not None:
            self.albero.setCurrentItem(da_selezionare)
        elif self.pagina is not None:
            self.pagina = None
            self._mostra_pagina()
        if self.albero.topLevelItemCount() == 0 and not self.stato.text():
            self.stato.setText(t("wik_vuoto"))

    def _scelta(self, voce) -> None:
        percorso = voce.data(0, RUOLO) if voce is not None else None
        self.pagina = next((c for f in self.famiglie for c in f.get("comandi", []) if c.get("percorso") == percorso), None)
        self._mostra_pagina()

    def testo_pagina(self, pagina: dict) -> str:
        """Descrizione, spiegazione e opzioni di una pagina, come testo semplice (nella lingua del programma)."""
        t = self.ctx.t
        righe = [str(pagina.get("descrizione") or "")]
        if pagina.get("aiuto"):
            righe += ["", str(pagina["aiuto"])]
        if pagina.get("opzioni"):
            righe += ["", t("cmd_opzioni")]
            for o in pagina["opzioni"]:
                tipo = o.get("tipo") if o.get("tipo") in TIPI_OPZIONE else "string"
                sigla = t(f"cmd_tipo_{tipo}") + (", " + t("cmd_obbligatoria") if o.get("obbligatoria") else "")
                righe.append(f"• {o.get('nome')} ({sigla}): {o.get('descrizione') or ''}".rstrip(": "))
        return "\n".join(righe)

    def _mostra_pagina(self) -> None:
        p = self.pagina
        for w in (self.nome, self.btn_pannello):
            w.setVisible(p is not None)
        if p is None:
            self.corpo.setText(self.ctx.t("wik_scegli"))
            return
        self.nome.setText("/" + str(p.get("nome") or p["percorso"]))
        self.corpo.setText(self.testo_pagina(p))

    def _apri_nel_pannello(self) -> None:
        if self.pagina is not None:
            self.ctx.programma.pagina_wiki_nel_browser(self.pagina["percorso"])
