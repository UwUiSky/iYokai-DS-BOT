"""
tests/test_sicurezza_web_id.py
==============================
W14: gli ID Discord (17-20 cifre) passano dai moduli del pannello; il tetto sul valore resta.
Funzioni coperte: SPEC §24.1
"""

import pytest

from core import web_panel_negozio, web_panel_ticket_pannelli


@pytest.mark.parametrize("modulo", [web_panel_negozio, web_panel_ticket_pannelli])
def test_un_id_di_ruolo_vero_passa(modulo):
    assert modulo._numero("1234567890123456789", 2**63 - 1) == 1234567890123456789
    assert modulo._numero("18446744073709551615", 2**63 - 1) is None  # non sta nel database
    assert modulo._numero("9" * 21, 2**63 - 1) is None
    assert modulo._numero("11", 10) is None
