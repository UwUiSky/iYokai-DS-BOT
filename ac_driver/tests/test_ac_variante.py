"""
ac_driver/tests/test_ac_variante.py
===================================
Il servizio scrive `driver.variante` nel rapporto (D172): SHA-256 dei due file, null se non si leggono.
Funzioni coperte: SPEC D.18, D172.
"""

from __future__ import annotations

import re
from pathlib import Path

RAPPORTO = (Path(__file__).resolve().parents[1] / "servizio" / "rapporto.c").read_text(encoding="utf-8")


def _corpo(nome: str) -> str:
    inizio = RAPPORTO.index(nome)
    return RAPPORTO[inizio : RAPPORTO.index("\n}\n", inizio)]


def test_la_variante_unisce_le_impronte_del_driver_e_del_servizio():
    corpo = _corpo("BOOL IyacVarianteCalcola(BYTE out[32])")
    assert "iyac.sys" in corpo and "GetModuleFileNameW" in corpo
    assert corpo.count("IyacSha256File(") == 2
    assert "IyacSha256(both, sizeof(both), out)" in corpo


def test_la_variante_sta_dentro_l_oggetto_driver_e_senza_lettura_e_null():
    corpo = _corpo("BOOL IyacRapportoCostruisci(")
    driver = corpo[corpo.index('IyacJsonKey(out, "driver")') : corpo.index("IyacScriviSistema(")]
    assert re.search(r'IyacJsonKey\(out, "variante"\)', driver)
    assert "IyacJsonHex(out, variante, 32)" in driver and "IyacJsonNull(out)" in driver
