"""
tests/support/moduli_core.py
============================
I file dei moduli di `core` (quelli che si importano come `core.<nome>`), ovunque stiano dopo la
divisione in sottocartelle. È lo stesso insieme del vecchio `core/*.py`: le sotto-librerie vere
(migrations/, repositories/, che hanno il loro __init__.py) restano fuori, come prima.
Funzioni coperte: attrezzi dei test
"""

from pathlib import Path

import core


def moduli_core(schema: str = "*.py") -> list[Path]:
    """I file di `core` che corrispondono a `schema`, cercati solo dove vivono i moduli `core.<nome>`."""
    return sorted(p for cartella in core.__path__ for p in Path(cartella).glob(schema))
