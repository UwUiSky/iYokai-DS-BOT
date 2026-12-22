"""
tests/support/testi_liberi.py
=============================
Fixture per i test dei comandi che non parlano di filtri: nessuna parola vietata nel server (niente database).
Il filtro vero si prova in tests/test_testo_pubblicato.py.
"""

import pytest

from core import testo_pubblicato


@pytest.fixture(autouse=True)
def testi_liberi(monkeypatch):
    async def mai(_interaction, _testo):
        return False

    monkeypatch.setattr(testo_pubblicato, "_vietato", mai)
