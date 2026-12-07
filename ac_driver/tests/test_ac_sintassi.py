"""
ac_driver/tests/test_ac_sintassi.py
===================================
Senza WDK non si compila: qui si controlla almeno che i sorgenti C siano scritti bene.
Il driver si controlla con gcc e uno stub del kernel (tests/stub_kernel), il servizio con mingw.
I test si saltano dove il compilatore non c'è.
Funzioni coperte: SPEC D.18, D187-D192.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import compilatori as cc  # noqa: E402

pytestmark = pytest.mark.skipif(not cc.SU_LINUX, reason="controllo di sintassi solo su Linux")


@pytest.mark.skipif(cc.GCC is None, reason="gcc non installato")
def test_i_sorgenti_del_driver_hanno_la_sintassi_giusta():
    errori = cc.controlla_driver()
    assert not errori, "\n".join(errori)


@pytest.mark.skipif(cc.MINGW is None, reason="mingw non installato (apt install gcc-mingw-w64-x86-64)")
def test_i_sorgenti_del_servizio_hanno_la_sintassi_giusta():
    errori = cc.controlla_servizio()
    assert not errori, "\n".join(errori)
