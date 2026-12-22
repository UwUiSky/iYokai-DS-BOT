"""
tests/support/area.py
=====================
Un cog grande è diviso in più file (`leveling.py` + `_negozio.py`, `_gilde.py`, …). `area("cogs.leveling.leveling")` li fa
vedere ai test come un modulo solo: si legge un nome da qualunque file lo abbia, e sostituirlo (`monkeypatch.setattr`) lo
cambia in tutti i file che lo usano, così un finto non resta a metà.
"""

import importlib
import pkgutil


class _Area:
    def __init__(self, moduli: list) -> None:
        vars(self).update(_moduli=moduli, _prima=[])  # _prima: i valori veri, dal più vecchio, per rimetterli a posto

    def _chi_ha(self, nome: str) -> list:
        trovati = [m for m in self._moduli if nome in vars(m)]
        if not trovati:
            raise AttributeError(f"{nome} non c'è in {[m.__name__ for m in self._moduli]}")
        return trovati

    def __getattr__(self, nome: str):
        return vars(self._chi_ha(nome)[0])[nome]

    def __setattr__(self, nome: str, valore) -> None:
        trovati = self._chi_ha(nome)
        self._prima.append((nome, [(m, vars(m)[nome]) for m in trovati]))
        for m in trovati:
            setattr(m, nome, valore)

    def __delattr__(self, nome: str) -> None:
        """`monkeypatch` e `patch.object` tolgono così il finto: torna quello che c'era prima dell'ultima sostituzione."""
        i = max(i for i, (n, _valori) in enumerate(self._prima) if n == nome)
        for m, valore in self._prima.pop(i)[1]:
            setattr(m, nome, valore)


def area(principale: str) -> _Area:
    """Il modulo del cog più i file `_*.py` della stessa cartella."""
    modulo = importlib.import_module(principale)
    cartella = principale.rsplit(".", 1)[0]
    pacchetto = importlib.import_module(cartella)
    fratelli = [importlib.import_module(f"{cartella}.{m.name}") for m in pkgutil.iter_modules(pacchetto.__path__) if m.name.startswith("_")]
    return _Area([modulo, *fratelli])
