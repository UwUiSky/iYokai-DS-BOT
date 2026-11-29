"""
tests/test_import_interni.py
============================
Ogni `from cogs... import X` e `from core... import X` del progetto, anche dentro una funzione, trova davvero X.
Un import dentro una funzione si rompe solo quando la funzione gira (per esempio il bonus della serie del daily):
questo test lo scopre subito, senza aspettare che qualcuno usi il comando.
Funzioni coperte: igiene del codice (#77)
"""

from __future__ import annotations

import ast
import importlib
import pathlib

RADICE = pathlib.Path(__file__).resolve().parent.parent


def _import_del_progetto():
    file = list((RADICE / "cogs").rglob("*.py")) + list((RADICE / "core").rglob("*.py")) + [RADICE / "main.py"]
    for percorso in file:
        for nodo in ast.walk(ast.parse(percorso.read_text(encoding="utf-8"))):
            if isinstance(nodo, ast.ImportFrom) and nodo.module and nodo.level == 0:
                if nodo.module.split(".")[0] in ("cogs", "core"):
                    yield percorso.relative_to(RADICE), nodo


def test_ogni_import_interno_trova_il_suo_nome():
    moduli: dict[str, object] = {}
    rotti = []
    for percorso, nodo in _import_del_progetto():
        if nodo.module not in moduli:
            try:
                moduli[nodo.module] = importlib.import_module(nodo.module)
            except Exception as errore:  # noqa: BLE001 - si riporta nel messaggio del test
                moduli[nodo.module] = errore
        modulo = moduli[nodo.module]
        if isinstance(modulo, Exception):
            rotti.append(f"{percorso}:{nodo.lineno} {nodo.module}: {type(modulo).__name__}")
            continue
        for alias in nodo.names:
            if alias.name == "*" or hasattr(modulo, alias.name):
                continue
            try:
                importlib.import_module(f"{nodo.module}.{alias.name}")
            except ImportError:
                rotti.append(f"{percorso}:{nodo.lineno} {nodo.module}.{alias.name} non esiste")
    assert not rotti, "Import che si rompono quando il codice gira:\n" + "\n".join(sorted(set(rotti)))
