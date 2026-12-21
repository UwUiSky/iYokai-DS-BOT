"""
tests/test_panel_negozio.py
===========================
Pagina «Negozio» del pannello (WP1, D16): rotazione e azione di un oggetto dalle stesse funzioni dei comandi (`core/economia/negozio_servizio.py`); solo admin; CSRF;
un oggetto di un altro server, un valore fuori limite o un ruolo non assegnabile è rifiutato.
"""

from core import negozio_servizio
from core.repositories.negozio_repo import negozio_repo
from core.repositories.shop_repo import shop_repo
from tests.test_panel_accesso import ADMIN, GUILD, R_ALTRO, ambiente, _come  # noqa: F401
from tests.test_web_panel_server import _csrf

URL = f"/server/{GUILD}/negozio"


async def test_rotazione_e_azione_dalle_funzioni_dei_comandi(ambiente, monkeypatch):
    mio = await shop_repo.add_item(GUILD, "Spada", 10)
    altro = await shop_repo.add_item(GUILD + 1, "Altrui", 10)
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        assert (await client.post(URL, data={"csrf": "no", "azione": "rotazione", "quanti": "3"}, allow_redirects=False)).status in (400, 403)
        r = await client.post(URL, data={"csrf": csrf, "azione": "rotazione", "quanti": "3"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok") and await negozio_repo.rotazione_quanti(GUILD) == 3
        r = await client.post(URL, data={"csrf": csrf, "azione": "rotazione", "quanti": "26"}, allow_redirects=False)
        assert r.headers["Location"].endswith("neg_rotazione_range")
        dati = {"csrf": csrf, "azione": "oggetto", "item_id": str(mio), "ruota": "1", "cosa": "monete", "monete": "50"}
        r = await client.post(URL, data=dati, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok")
        oggetto = next(o for o in await shop_repo.list_items(GUILD) if o.id == mio)
        assert (oggetto.azione, oggetto.azione_valore, oggetto.a_rotazione) == ("monete", 50, True)
        r = await client.post(URL, data={**dati, "monete": ""}, allow_redirects=False)
        assert r.headers["Location"].endswith("shop_monete_range")
        r = await client.post(URL, data={**dati, "item_id": str(altro)}, allow_redirects=False)
        assert r.headers["Location"].endswith("neg_oggetto_no")
        r = await client.post(URL, data={**dati, "cosa": "boh"}, allow_redirects=False)
        assert r.headers["Location"].endswith("non_valido")
        monkeypatch.setattr(negozio_servizio, "check_role_assignable", lambda *a, **k: "Ruolo troppo alto.")
        r = await client.post(URL, data={**dati, "cosa": "ruolo_dai", "ruolo": str(R_ALTRO)}, allow_redirects=False)
        assert r.headers["Location"].endswith("impval_testo_pronto")
        assert "Spada" in await (await client.get(URL)).text()
    finally:
        await client.close()
