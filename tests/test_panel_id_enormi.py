"""
tests/test_panel_id_enormi.py
=============================
Caccia al pannello (#177, WB1) voce 4: un numero fuori dal BIGINT nel percorso dà 400 o 404, mai 500.
"""

import pytest

from core.web_panel_logic import id_nel_percorso
from tests.test_desktop_api import _auth, mondo  # noqa: F401 - `mondo` è una fixture
from tests.test_iyokai_ac_api import ac  # noqa: F401 - fixture

ENORME = "99999999999999999999"


@pytest.mark.parametrize("valore,atteso", [("5", 5), ("9223372036854775807", 9223372036854775807), (ENORME, None), ("0", None),
                                           ("-3", None), ("1e3", None), ("", None), ("٣", None), (" 4", None)])
def test_id_nel_percorso(valore, atteso):
    assert id_nel_percorso(valore) == atteso


@pytest.mark.parametrize("metodo,percorso", [
    ("delete", "/api/desktop/dispositivi/{n}"),
    ("get", "/api/ac/classifica/{n}"),
    ("get", "/api/ac/classifica/{n}/diretta"),
    ("get", "/api/ac/match/{n}"),
    ("get", "/api/ac/registrazione/richiesta/{n}"),
    ("post", "/api/ac/risultato/{n}/conferma"),
    ("post", "/api/ac/risultato/{n}/contesta"),
    ("delete", "/api/ac/consenso/{n}"),
])
async def test_numero_enorme_non_e_mai_500(ac, metodo, percorso):
    r = await getattr(ac.client, metodo)(percorso.format(n=ENORME), headers=_auth(ac))
    assert r.status in (400, 404), (percorso, r.status)
