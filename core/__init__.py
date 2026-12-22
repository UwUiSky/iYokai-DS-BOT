"""
core/__init__.py
================
I moduli di `core` sono divisi in sottocartelle per argomento (moderazione/, musica/, ...),
ma restano importabili come `core.<nome>`: qui sotto il percorso di ricerca del pacchetto
viene esteso a ogni sottocartella. Le vere sotto-librerie (migrations/, repositories/, che
hanno il loro __init__.py) non vengono toccate. Dettagli: core/LEGGIMI.md.
"""
import os as _os

_qui = _os.path.dirname(__file__)
for _nome in sorted(_os.listdir(_qui)):
    _perc = _os.path.join(_qui, _nome)
    if _nome.startswith((".", "__")):
        continue
    if _os.path.isdir(_perc) and not _os.path.exists(_os.path.join(_perc, "__init__.py")):
        if _perc not in __path__:
            __path__.append(_perc)
del _os, _qui

from core import codifiche as _codifiche  # noqa: E402,F401  (limita subito le codifiche pericolose)
