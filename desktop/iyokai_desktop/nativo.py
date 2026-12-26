"""
desktop/iyokai_desktop/nativo.py
================================
Mette la logica in Rust (`desktop/rust`, modulo `iyokai_nativo`) al posto di quella in Python, funzione per funzione. Se il modulo non
c'è, il programma usa il Python: si passa al Rust solo quando chi costruisce lo mette accanto al programma.
Funzioni coperte: D237, #189
"""

from __future__ import annotations

import functools
import importlib
import sys

try:
    MODULO = importlib.import_module("iyokai_nativo")
except ImportError:
    MODULO = None

PYTHON: dict[tuple[str, str], object] = {}  # (file, nome) -> la versione in Python: le prove confrontano le due


def _con_errore(funzione, errore):
    @functools.wraps(funzione)
    def chiama(*argomenti, **nomi):
        try:
            return funzione(*argomenti, **nomi)
        except MODULO.Errore as e:
            raise errore(str(e)) from None

    return chiama


def usa(spazio: dict, *nomi: str, errore=None) -> None:
    """In fondo a un file: `usa(globals(), "funzione", ...)`. `errore`: la classe con cui il file dice i suoi rifiuti (riceve il codice)."""
    file = spazio["__name__"].rpartition(".")[2]
    for nome in nomi:
        PYTHON[file, nome] = spazio[nome]
        if MODULO is not None:
            nativa = getattr(getattr(MODULO, file), nome)
            spazio[nome] = _con_errore(nativa, errore) if errore else nativa


class _Tradotto:
    """Un oggetto del modulo: i rifiuti dei suoi metodi diventano l'errore del file."""

    def __init__(self, classe, errore) -> None:
        self._oggetto, self._errore = classe(), errore

    def __getattr__(self, nome: str):
        return _con_errore(getattr(self._oggetto, nome), self._errore)


def usa_su_windows(spazio: dict, *nomi: str, errore=None) -> None:
    """Come `usa`, per le chiamate a Windows: altrove il modulo non le ha. Una classe raccoglie chiamate: l'errore vale per i suoi metodi."""
    if sys.platform != "win32":
        return
    for nome in nomi:
        una_classe = isinstance(spazio[nome], type)
        usa(spazio, nome, errore=None if una_classe else errore)
        if una_classe and errore and MODULO is not None:
            spazio[nome] = functools.partial(_Tradotto, spazio[nome], errore)
