"""
desktop/iyokai_desktop/gui/pagine/streamer.py
=============================================
Pagina «Streamer»: le dirette di Twitch e Kick in schede (anteprima, titolo, categoria, spettatori, da quanto), nelle
sezioni iYokai, Popolari (con categorie), Preferiti e Ricerca (una ogni 2 secondi). «Guarda» apre il lettore con la
pagina del pannello; «Apri su Twitch» / «Apri su Kick» c'è sempre. «In griglia» sceglie fino a 6 canali per la griglia.
Nessuna rete qui: tutto passa da `Programma`.
Funzioni coperte: SPEC D.13
Dipende da: libreria.py, lettore.py
"""

from __future__ import annotations

import threading

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFrame, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem, QPushButton, QTabBar, QVBoxLayout,
)

from ..testo import Etichetta
from ...libreria import MAX_GRIGLIA, LimiteRicerca, link_canale, link_piattaforma_valido, minuti_in_onda
from ..lettore import Lettore
from . import Pagina, etichetta

VISTE = ("iyokai", "popolari", "preferiti", "ricerca")
SITI = {"twitch": "Twitch", "kick": "Kick"}
MAX_ANTEPRIME_INSIEME = 4  # scaricamenti d'anteprima contemporanei
_SEMAFORO = threading.Semaphore(MAX_ANTEPRIME_INSIEME)
LARGHEZZA_ANTEPRIMA, ALTEZZA_ANTEPRIMA = 160, 90


class SchedaDiretta(QFrame):
    """Una diretta (o un preferito non in onda): anteprima, testi e i bottoni «Guarda», «Apri su…», stella e griglia."""

    guarda = Signal(str, str)
    apri = Signal(str, str)
    preferito_cambiato = Signal(str, str, bool)
    griglia_cambiata = Signal(str, str, bool)

    def __init__(self, ctx, dati: dict, preferito: bool, in_griglia: bool) -> None:
        super().__init__()
        self.setProperty("ruolo", "scheda")
        self.ctx, self.dati = ctx, dati
        p, c = dati["piattaforma"], dati["canale"]
        t = ctx.t
        self.anteprima = Etichetta(t("str_senza_anteprima"))
        self.anteprima.setFixedSize(LARGHEZZA_ANTEPRIMA, ALTEZZA_ANTEPRIMA)
        self.anteprima.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.anteprima.setWordWrap(True)
        self.nome = Etichetta(str(dati.get("nome") or c))
        self.nome.setProperty("ruolo", "titolo")
        self.titolo = etichetta()
        self.titolo.setText(str(dati.get("titolo") or ""))
        self.meta = etichetta("secondario")
        self.meta.setText(self._riga_meta(dati))
        self.btn_guarda = QPushButton(t("str_guarda"))
        self.btn_apri = QPushButton(t("str_apri_su", sito=SITI.get(p, p)))
        self.stella = QPushButton("★" if preferito else "☆")
        self.stella.setCheckable(True)
        self.stella.setChecked(preferito)
        self.stella.setToolTip(t("str_preferito_togli" if preferito else "str_preferito_aggiungi"))
        self.griglia = QCheckBox(t("str_griglia_scelta"))
        self.griglia.setChecked(in_griglia)
        testi = QVBoxLayout()
        for w in (self.nome, self.titolo, self.meta):
            testi.addWidget(w)
        testi.addStretch(1)
        bottoni = QVBoxLayout()
        riga = QHBoxLayout()
        riga.addWidget(self.btn_guarda)
        riga.addWidget(self.stella)
        bottoni.addLayout(riga)
        for w in (self.btn_apri, self.griglia):
            bottoni.addWidget(w)
        bottoni.addStretch(1)
        layout = QHBoxLayout(self)
        layout.addWidget(self.anteprima)
        layout.addLayout(testi, 1)
        layout.addLayout(bottoni)
        self.btn_guarda.clicked.connect(lambda: self.guarda.emit(p, c))
        self.btn_apri.clicked.connect(lambda: self.apri.emit(p, c))
        self.stella.clicked.connect(lambda acceso: self.preferito_cambiato.emit(p, c, bool(acceso)))
        self.griglia.clicked.connect(lambda acceso: self.griglia_cambiata.emit(p, c, bool(acceso)))

    def _riga_meta(self, dati: dict) -> str:
        t = self.ctx.t
        if dati.get("in_diretta") is False:
            return t("str_non_in_diretta")
        pezzi = [str(dati.get("categoria") or "")]
        if int(dati.get("spettatori") or 0) > 0:
            pezzi.append(t("str_spettatori", n=int(dati["spettatori"])))
        minuti = minuti_in_onda(dati.get("iniziata"))
        if minuti is not None:
            pezzi.append(t("str_da_minuti", n=minuti) if minuti < 60 else t("str_da_ore", ore=minuti // 60, min=minuti % 60))
        return " · ".join(p for p in pezzi if p)

    def metti_anteprima(self, immagine: bytes) -> None:
        pixmap = QPixmap()
        if pixmap.loadFromData(immagine):
            self.anteprima.setPixmap(pixmap.scaled(LARGHEZZA_ANTEPRIMA, ALTEZZA_ANTEPRIMA, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))


class PaginaStreamer(Pagina):
    def __init__(self, ctx) -> None:
        super().__init__(ctx)
        self.lettore = Lettore(ctx)
        self.limite_ricerca = LimiteRicerca()
        self.piattaforma = "twitch"
        self.categoria = ""
        self.vista = "iyokai"
        self.iyokai: list[dict] = []
        self.popolari: list[dict] = []
        self.risultati: list[dict] = []
        self.preferiti: list[dict] = []
        self.pagina_n, self.altre = 1, False
        self._categorie_correnti: list[dict] = []
        self.griglia_scelta: list[tuple[str, str]] = []
        self._giro = 0  # le risposte di un giro vecchio si buttano
        self._ricerca_attesa: str | None = None
        self.timer_ricerca = QTimer(self)
        self.timer_ricerca.setSingleShot(True)
        self.timer_ricerca.timeout.connect(self._ricerca_differita)

        self.titolo = etichetta("titolo")
        self.sito = QComboBox()
        for chiave, nome in SITI.items():
            self.sito.addItem(nome, chiave)
        self.viste = QTabBar()
        for _ in VISTE:
            self.viste.addTab("")
        self.categorie = QComboBox()
        self.testo_ricerca = QLineEdit()
        self.testo_ricerca.setMaxLength(50)
        self.btn_cerca, self.btn_aggiorna, self.btn_griglia, self.btn_altre = (QPushButton() for _ in range(4))
        self.elenco = QListWidget()
        self.elenco.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.esito = etichetta("secondario")
        controlli = QHBoxLayout()
        for w in (self.sito, self.categorie, self.testo_ricerca, self.btn_cerca):
            controlli.addWidget(w)
        controlli.setStretch(2, 1)
        piede = QHBoxLayout()
        for w in (self.btn_aggiorna, self.btn_altre):
            piede.addWidget(w)
        piede.addStretch(1)
        piede.addWidget(self.btn_griglia)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        for w in (self.titolo, self.viste):
            layout.addWidget(w)
        layout.addLayout(controlli)
        layout.addWidget(self.elenco, 1)
        layout.addWidget(self.esito)
        layout.addLayout(piede)

        self.sito.currentIndexChanged.connect(self._cambia_sito)
        self.viste.currentChanged.connect(self._cambia_vista)
        self.categorie.activated.connect(self._cambia_categoria)
        self.btn_cerca.clicked.connect(self.cerca)
        self.testo_ricerca.returnPressed.connect(self.cerca)
        self.btn_aggiorna.clicked.connect(self.mostra)
        self.btn_altre.clicked.connect(self.carica_altre)
        self.btn_griglia.clicked.connect(self.apri_griglia)
        ctx.guarda_streamer.connect(self.guarda)
        self.ritraduci()

    # ------------------------------------------------ testi
    def ritraduci(self) -> None:
        t = self.ctx.t
        self.titolo.setText(t("str_titolo"))
        for i, vista in enumerate(VISTE):
            self.viste.setTabText(i, t(f"str_vista_{vista}"))
        self.testo_ricerca.setPlaceholderText(t("str_cerca_segnaposto"))
        self.btn_cerca.setText(t("str_cerca"))
        self.btn_aggiorna.setText(t("str_aggiorna"))
        self.btn_altre.setText(t("str_altre"))
        self._riempi_categorie(self._categorie_correnti)
        self._disegna()

    # ------------------------------------------------ caricamento
    def mostra(self) -> None:
        """La pagina diventa visibile o si preme «Aggiorna»: elenco della piattaforma, categorie e preferiti."""
        self._carica_elenco()
        self._carica_preferiti()
        if not self._categorie_correnti:
            self.ctx.esecutore.esegui(lambda: self.ctx.programma.streamer_categorie(self.piattaforma), self._categorie_arrivate, self._errore)

    def _nuovo_giro(self) -> int:
        self._giro += 1
        return self._giro

    def _carica_elenco(self, pagina: int = 1) -> None:
        giro, p, c = self._giro if pagina > 1 else self._nuovo_giro(), self.piattaforma, self.categoria
        self.ctx.esecutore.esegui(
            lambda: self.ctx.programma.streamer_elenco(p, c, pagina), lambda d: self._elenco_arrivato(giro, pagina, d), self._errore
        )

    def _elenco_arrivato(self, giro: int, pagina: int, dati: dict) -> None:
        if giro != self._giro:
            return
        nuove = list(dati.get("dirette", []))
        self.popolari = self.popolari + nuove if pagina > 1 else nuove
        self.pagina_n, self.altre = pagina, bool(dati.get("altre"))
        if "iyokai" in dati:
            self.iyokai = list(dati["iyokai"])
        self.esito.setText("")
        self._disegna()

    def _carica_preferiti(self) -> None:
        self.ctx.esecutore.esegui(self.ctx.programma.streamer_preferiti, self._preferiti_arrivati, self._errore)

    def _preferiti_arrivati(self, elenco: list[dict]) -> None:
        self.preferiti = list(elenco)
        self._disegna()

    def _categorie_arrivate(self, elenco: list[dict]) -> None:
        self._categorie_correnti = list(elenco)
        self._riempi_categorie(self._categorie_correnti)

    def _riempi_categorie(self, elenco: list[dict]) -> None:
        self.categorie.blockSignals(True)
        self.categorie.clear()
        self.categorie.addItem(self.ctx.t("str_categoria_tutte"), "")
        for categoria in elenco:
            self.categorie.addItem(str(categoria.get("nome", "?")), str(categoria.get("id", "")))
        self.categorie.setCurrentIndex(max(0, self.categorie.findData(self.categoria)))
        self.categorie.blockSignals(False)

    def carica_altre(self) -> None:
        if self.altre:
            self._carica_elenco(self.pagina_n + 1)

    def _errore(self, errore: Exception) -> None:
        self.esito.setText(self.ctx.testo_errore(errore))
        self.ctx.mostra_errore(errore)

    # ------------------------------------------------ scelte della persona
    def _cambia_sito(self) -> None:
        self.piattaforma = self.sito.currentData() or "twitch"
        self.categoria, self.popolari, self.iyokai, self._categorie_correnti = "", [], [], []
        self.altre = False
        self._riempi_categorie([])
        self.mostra()

    def _cambia_vista(self, indice: int) -> None:
        self.vista = VISTE[indice] if 0 <= indice < len(VISTE) else "iyokai"
        self._disegna()

    def _cambia_categoria(self, _indice: int) -> None:
        self.categoria = self.categorie.currentData() or ""
        self.viste.setCurrentIndex(VISTE.index("popolari"))
        self._carica_elenco()

    # ------------------------------------------------ ricerca (una ogni 2 secondi)
    def cerca(self) -> None:
        testo = self.testo_ricerca.text()
        self.viste.setCurrentIndex(VISTE.index("ricerca"))
        manca = self.limite_ricerca.manca()
        if manca > 0:
            self._ricerca_attesa = testo
            self.esito.setText(self.ctx.t("str_attesa_ricerca"))
            if not self.timer_ricerca.isActive():
                self.timer_ricerca.start(int(manca * 1000) + 50)
            return
        self._cerca_ora(testo)

    def _ricerca_differita(self) -> None:
        manca = self.limite_ricerca.manca()
        if manca > 0:  # l'orologio dice che non è ancora ora: si riprova
            self.timer_ricerca.start(int(manca * 1000) + 50)
            return
        testo, self._ricerca_attesa = self._ricerca_attesa, None
        if testo is not None:
            self._cerca_ora(testo)

    def _cerca_ora(self, testo: str) -> None:
        self.limite_ricerca.segna()
        giro = self._nuovo_giro()
        self.ctx.esecutore.esegui(lambda: self.ctx.programma.streamer_cerca(testo), lambda r: self._risultati_arrivati(giro, r), self._errore)

    def _risultati_arrivati(self, giro: int, risultati: list[dict]) -> None:
        if giro != self._giro:
            return
        self.risultati = list(risultati)
        self.esito.setText("")
        self._disegna()

    # ------------------------------------------------ disegno
    def _preferiti_chiavi(self) -> set[tuple[str, str]]:
        return {(str(p.get("piattaforma")), str(p.get("canale"))) for p in self.preferiti}

    def _dirette_della_vista(self) -> list[dict]:
        if self.vista == "iyokai":
            return self.iyokai
        if self.vista == "popolari":
            return self.popolari
        if self.vista == "ricerca":
            return self.risultati
        return [
            {**(p.get("diretta") or {}), "piattaforma": p["piattaforma"], "canale": p["canale"], "in_diretta": bool(p.get("in_diretta")),
             "link": p.get("link", ""), "nome": (p.get("diretta") or {}).get("nome") or p["canale"]}
            for p in self.preferiti
        ]

    def _disegna(self) -> None:
        t = self.ctx.t
        chiavi = self._preferiti_chiavi()
        self.elenco.clear()
        for dati in self._dirette_della_vista():
            if "piattaforma" not in dati or "canale" not in dati:
                continue  # una voce storta del servizio non rompe la pagina
            scheda = SchedaDiretta(self.ctx, dati, (dati["piattaforma"], dati["canale"]) in chiavi, (dati["piattaforma"], dati["canale"]) in self.griglia_scelta)
            scheda.guarda.connect(self.guarda)
            scheda.apri.connect(self.apri_su)
            scheda.preferito_cambiato.connect(self.cambia_preferito)
            scheda.griglia_cambiata.connect(self.cambia_griglia)
            voce = QListWidgetItem()
            voce.setSizeHint(scheda.sizeHint())
            self.elenco.addItem(voce)
            self.elenco.setItemWidget(voce, scheda)
            self._scarica_anteprima(scheda, str(dati.get("anteprima") or ""))
        vuoto = t("str_vuoto")
        if self.elenco.count() == 0 and not self.esito.text():
            self.esito.setText(vuoto)
        elif self.elenco.count() > 0 and self.esito.text() == vuoto:
            self.esito.setText("")
        self.btn_altre.setVisible(self.vista == "popolari" and self.altre)
        self.btn_griglia.setText(t("str_griglia_apri", n=len(self.griglia_scelta)))

    def _scarica_anteprima(self, scheda: SchedaDiretta, url: str) -> None:
        if not url:
            return

        def scarica() -> bytes:
            with _SEMAFORO:
                return self.ctx.programma.anteprima(url)

        self.ctx.esecutore.esegui(scarica, scheda.metti_anteprima, lambda _e: None)  # l'anteprima è un di più: un errore non si mostra

    # ------------------------------------------------ azioni
    def guarda(self, piattaforma: str, canale: str) -> None:
        """Apre il lettore con la pagina del pannello (o il browser se QtWebView manca)."""
        self.ctx.esecutore.esegui(
            lambda: self.ctx.programma.streamer_guarda(piattaforma, canale),
            lambda d: self._apri_pagina(d["pagina"], f"{canale} · {self.ctx.t('app_nome')}"),
            self._errore,
        )

    def _apri_pagina(self, url: str, titolo: str) -> None:
        try:
            self.lettore.apri(url, titolo)
        except Exception as errore:  # noqa: BLE001 - indirizzo non valido o lettore rotto: si dice, la finestra resta
            self._errore(errore)

    def apri_su(self, piattaforma: str, canale: str) -> None:
        dati = next((d for d in self._dirette_della_vista() if d.get("piattaforma") == piattaforma and d.get("canale") == canale), {})
        self.ctx.programma.apri_link_piattaforma(link_piattaforma_valido(dati.get("link")) or link_canale(piattaforma, canale))

    def cambia_preferito(self, piattaforma: str, canale: str, acceso: bool) -> None:
        programma = self.ctx.programma
        lavoro = (lambda: programma.streamer_aggiungi_preferito(piattaforma, canale)) if acceso else (lambda: programma.streamer_togli_preferito(piattaforma, canale))
        self.ctx.esecutore.esegui(lavoro, lambda _r: self._carica_preferiti(), self._preferito_fallito)

    def _preferito_fallito(self, errore: Exception) -> None:
        self._errore(errore)
        self._carica_preferiti()  # la stella torna com'è davvero sul servizio

    def cambia_griglia(self, piattaforma: str, canale: str, acceso: bool) -> None:
        voce = (piattaforma, canale)
        if acceso and voce not in self.griglia_scelta:
            if len(self.griglia_scelta) >= MAX_GRIGLIA:
                self.esito.setText(self.ctx.t("str_griglia_piena", max=MAX_GRIGLIA))
                self._disegna()  # la casella torna spenta
                return
            self.griglia_scelta.append(voce)
        elif not acceso and voce in self.griglia_scelta:
            self.griglia_scelta.remove(voce)
        self._disegna()

    def apri_griglia(self) -> None:
        if not self.griglia_scelta:
            self.esito.setText(self.ctx.t("str_griglia_vuota"))
            return
        scelti = list(self.griglia_scelta)
        self.ctx.esecutore.esegui(
            lambda: self.ctx.programma.streamer_url_griglia(scelti), lambda url: self._apri_pagina(url, self.ctx.t("str_titolo")), self._errore
        )
