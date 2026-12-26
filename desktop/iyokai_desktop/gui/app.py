"""
desktop/iyokai_desktop/gui/app.py
=================================
Avvio della finestra (`python -m iyokai_desktop gui`): crea l'applicazione Qt, controlla l'istanza unica, applica
lingua e tema, apre la finestra (o solo l'icona nella barra con `--nascosto`). `--autotest` costruisce ogni pagina con
impostazioni temporanee, la mostra e esce con 0: lo lancia la costruzione su Windows per vedere che l'exe parte.
Funzioni coperte: SPEC D.1
Dipende da: finestra.py, contesto.py, istanza.py
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication, QMessageBox

from .. import nativo, tornei_elevazione, vecchia_installazione
from ..ac_avvio import ErroreAc
from ..impostazioni import Impostazioni, cartella_config
from ..libreria import Programma
from ..tornei import Tornei
from .contesto import Contesto
from .esecutore import Esecutore
from .finestra import PAGINE, FinestraPrincipale
from .istanza import IstanzaUnica
from .lettore import prepara_webview
from .tema import foglio_di_stile, tema_effettivo


def applica_tema(app: QApplication, ctx: Contesto) -> None:
    app.setStyleSheet(foglio_di_stile(tema_effettivo(ctx.imp.tema())))


def costruisci(app: QApplication, imp: Impostazioni, esecutore=None, **opzioni) -> tuple[Contesto, FinestraPrincipale]:
    """Contesto e finestra, con il tema già applicato e il seguito del tema di sistema. `opzioni` va alla finestra."""
    ctx = Contesto(Programma(imp), esecutore or Esecutore())
    applica_tema(app, ctx)
    ctx.tema_cambiato.connect(lambda: applica_tema(app, ctx))
    try:
        QGuiApplication.styleHints().colorSchemeChanged.connect(lambda _s: applica_tema(app, ctx) if imp.tema() == "sistema" else None)
    except AttributeError:
        pass  # Qt più vecchio di 6.5: il tema di sistema si legge solo all'avvio
    return ctx, FinestraPrincipale(ctx, **opzioni)


def autotest() -> int:
    """
    Costruisce e mostra ogni pagina senza rete e senza toccare le impostazioni vere. 0 = tutto è partito. `IYOKAI_PROVA_RUST` (si/no): chi
    costruisce dice se la logica deve essere quella in Rust, così un modulo che non si carica non passa inosservato.
    """
    if os.environ.get("IYOKAI_PROVA_RUST") not in (None, "", "no" if nativo.MODULO is None else "si"):
        print("autotest: la logica non è quella chiesta")
        return 1
    if QApplication.instance() is None:
        prepara_webview()
    app = QApplication.instance() or QApplication(["iyokai-desktop"])
    with tempfile.TemporaryDirectory() as cartella:
        imp = Impostazioni(Path(cartella), None)
        ctx, finestra = costruisci(app, imp, con_tray=False, ascolta=False)
        finestra.show()
        for nome in PAGINE:  # le pagine dopo il collegamento si guardano a finestra "collegata" finta
            finestra.corpo.setCurrentWidget(finestra.pagine[nome])
            finestra.pagine[nome].show()
        for lingua in ("it", "en-US", "ja"):
            ctx.cambia_lingua(lingua)
        app.processEvents()
        finestra.close()
    print("autotest ok")
    return 0


def avvia(nascosto: bool = False, prova: bool = False) -> int:
    if prova:
        return autotest()
    prepara_webview()  # QtWebView va avviato prima dell'applicazione (se manca, il lettore ripiega sul browser)
    app = QApplication(sys.argv[:1])
    app.setApplicationName("iYokai Desktop")
    app.setQuitOnLastWindowClosed(False)
    imp = Impostazioni(cartella_config())
    imp.applica_da_torneo()  # D200: le impostazioni cambiate durante il torneo (da elevati) si applicano al primo avvio normale
    vecchia_installazione.togli_la_vecchia()  # D198: la vecchia installazione per utente la toglie solo il programma non elevato
    installazione_non_sicura = None
    try:
        if Tornei.eleva_se_serve(imp.tornei_ac_seguiti()):  # torneo con l'AC in corso (anche dopo il riavvio): si rilancia con il permesso di amministratore
            return 0  # prima dell'istanza unica: quella elevata deve poterla prendere
    except ErroreAc as e:  # D198: cartella del programma non sicura: niente modalità torneo, il resto del programma funziona
        installazione_non_sicura = e
    istanza = IstanzaUnica()
    if not istanza.sono_la_prima():
        return 0
    ctx, finestra = costruisci(app, imp)
    imp.su_rinviata = lambda: ctx.messaggio.emit(ctx.t("imp_da_applicare_a_fine_torneo"))  # D200
    if installazione_non_sicura is not None:
        testo = ctx.testo_errore(installazione_non_sicura)
        if tornei_elevazione.e_amministratore():  # già elevato da una cartella non sicura: ci si ferma, niente torneo con diritti alti
            QMessageBox.critical(None, "iYokai", testo)
            return 1
        ctx.messaggio.emit(testo)
    app.installNativeEventFilter(finestra.tasti)
    istanza.apri_richiesto.connect(finestra.mostra_finestra)
    if not (nascosto and finestra.tray and ctx.e_collegato()):
        finestra.show()
    if finestra.tray is None:
        app.setQuitOnLastWindowClosed(True)  # senza barra la finestra è l'unico modo di usarlo
    codice = app.exec()
    istanza.chiudi()
    return codice
