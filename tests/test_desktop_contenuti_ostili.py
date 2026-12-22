"""
tests/test_desktop_contenuti_ostili.py
======================================
iYokai Desktop davanti a testo e ambiente scelti da altri (#150): il testo non diventa mai HTML (un'immagine nascosta nel
titolo di una diretta spedirebbe l'impronta della password di Windows), le variabili che caricano codice altrui spariscono,
il ricevitore del punteggio non si blocca.
"""

import re
import socket
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from desktop.iyokai_desktop.ambiente_pulito import pulisci
from desktop.iyokai_desktop.notifiche import comando_notifica
from desktop.iyokai_desktop.tornei_punteggio import MAX_CONNESSIONI, RicevitoreGsi

GUI = Path(__file__).resolve().parent.parent / "desktop" / "iyokai_desktop" / "gui"
OSTILE = '<img src="file://server.cattivo/x.png">ciao'


def test_nella_finestra_non_si_usa_mai_qlabel_ne_html():
    vietato = re.compile(r"\bQLabel\(|setHtml|insertHtml|RichText\b(?!\()|MarkdownText|QTextBrowser|setOpenExternalLinks")
    colpevoli = {
        f"{f.name}:{n}" for f in GUI.rglob("*.py") if f.name != "testo.py"
        for n, riga in enumerate(f.read_text(encoding="utf-8").splitlines(), 1) if vietato.search(riga)
    }
    assert colpevoli == set()


def test_l_etichetta_mostra_il_testo_ostile_com_e(qtbot):
    from PySide6.QtCore import Qt

    from desktop.iyokai_desktop.gui.pagine import etichetta
    from desktop.iyokai_desktop.gui.testo import Etichetta, testo_tooltip

    for e in (Etichetta(OSTILE), etichetta("titolo")):
        qtbot.addWidget(e)
        e.setText(OSTILE)
        assert e.textFormat() == Qt.TextFormat.PlainText and e.text() == OSTILE
    assert "<img" not in testo_tooltip(OSTILE) and testo_tooltip("a\nb") == "a\nb" and testo_tooltip(None) == ""


def test_le_notifiche_di_linux_non_ricevono_html():
    argomenti, _ = comando_notifica("titolo", OSTILE, "linux")
    assert argomenti[-1].startswith("&lt;img")


def test_su_windows_spariscono_le_variabili_che_caricano_codice_altrui():
    ambiente = {"QT_PLUGIN_PATH": "C:/male", "SslKeyLogFile": "C:/chiavi", "PATH": "C:/Windows", "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS": "--x"}
    assert len(pulisci(ambiente, "win32")) == 3 and ambiente == {"PATH": "C:/Windows"}
    assert pulisci({"SSL_CERT_FILE": "/etc/x"}, "linux") == []


def test_avvio_pulisce_l_ambiente_prima_di_caricare_il_programma():
    for file in ("avvio_exe.py", "iyokai_desktop/__main__.py"):
        testo = (GUI.parent.parent / file).read_text(encoding="utf-8")
        assert testo.index("pulisci()") < testo.index("cli import main")


# ------------------------------------------------------------ ricevitore del punteggio
@pytest.fixture
def ricevitore():
    r = RicevitoreGsi("segreto", lambda dati: None)
    r.avvia()
    yield r
    r.ferma()


def _manda(r, **intestazioni) -> int:
    richiesta = urllib.request.Request(f"http://127.0.0.1:{r.porta}/", b'{"auth": {"token": "segreto"}}', intestazioni)
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(richiesta, timeout=3) as risposta:
            return risposta.status
    except urllib.error.HTTPError as errore:
        return errore.code


def test_una_connessione_muta_non_blocca_il_punteggio_ne_la_chiusura(ricevitore):
    with socket.create_connection(("127.0.0.1", ricevitore.porta)):
        assert _manda(ricevitore) == 200
        ricevitore.ferma()  # prima restava bloccata finché la connessione non si chiudeva
        ricevitore.avvia = lambda: None
    ricevitore.ferma = lambda: None


def test_una_pagina_web_non_puo_parlare_col_ricevitore(ricevitore):
    assert _manda(ricevitore, Origin="https://sito.cattivo") == 403


def test_le_connessioni_insieme_hanno_un_tetto(ricevitore):
    mute = [socket.create_connection(("127.0.0.1", ricevitore.porta)) for _ in range(MAX_CONNESSIONI)]
    try:
        with pytest.raises((urllib.error.URLError, ConnectionError, TimeoutError)):
            for _ in range(3):  # l'ultima può arrivare un attimo prima che le mute occupino i posti
                _manda(ricevitore)
    finally:
        for s in mute:
            s.close()
