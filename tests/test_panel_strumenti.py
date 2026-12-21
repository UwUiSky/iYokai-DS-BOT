"""
tests/test_panel_strumenti.py
=============================
Pagina «Strumenti» del pannello (WP1, D16): gruppo di canali del lockdown, pesi dei sondaggi e colore degli embed dalle stesse funzioni dei comandi
(`core/utilita/strumenti_servizio.py`); solo admin; CSRF; valori fuori limite rifiutati.
"""

from unittest.mock import MagicMock

from core.repositories.lockdown_repo import lockdown_repo
from core.repositories.saved_embed_repo import saved_embed_repo
from core.repositories.sondaggi_repo import sondaggi_repo
from tests.test_panel_accesso import ADMIN, GUILD, R_ALTRO, ambiente, _come  # noqa: F401
from tests.test_web_panel_server import _csrf

URL = f"/server/{GUILD}/strumenti"


async def test_blocco_pesi_e_colore_dalle_funzioni_dei_comandi(ambiente):
    ambiente.guild.get_channel = MagicMock(side_effect=lambda i: MagicMock() if i in (11, 12) else None)
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        r = await client.post(URL, data={"csrf": "no", "azione": "colore", "colore": "#aabbcc"}, allow_redirects=False)
        assert r.status in (400, 403)
        r = await client.post(URL, data={"csrf": csrf, "azione": "blocco", "canale": ["11", "12", "99"]}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok")
        assert list((await lockdown_repo.get_config(GUILD)).gruppo_canali) == [11, 12]
        r = await client.post(URL, data={"csrf": csrf, "azione": "blocco", "canale": ["99"]}, allow_redirects=False)
        assert r.headers["Location"].endswith("lockdown_scegli_almeno_un_canale")
        r = await client.post(URL, data={"csrf": csrf, "azione": "peso", "ruolo": str(R_ALTRO), "peso": "5"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok") and (await sondaggi_repo.pesi(GUILD)) == {R_ALTRO: 5}
        r = await client.post(URL, data={"csrf": csrf, "azione": "peso", "ruolo": str(R_ALTRO), "peso": "500"}, allow_redirects=False)
        assert r.headers["Location"].endswith("sb_pesi_manca")
        r = await client.post(URL, data={"csrf": csrf, "azione": "peso_togli", "ruolo": str(R_ALTRO)}, allow_redirects=False)
        assert (await sondaggi_repo.pesi(GUILD)) == {}
        r = await client.post(URL, data={"csrf": csrf, "azione": "peso_togli", "ruolo": str(R_ALTRO)}, allow_redirects=False)
        assert r.headers["Location"].endswith("sb_peso_assente")
        r = await client.post(URL, data={"csrf": csrf, "azione": "colore", "colore": "#aabbcc"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok") and await saved_embed_repo.colore_predefinito(GUILD) is not None
        r = await client.post(URL, data={"csrf": csrf, "azione": "colore", "colore": "rosso"}, allow_redirects=False)
        assert r.headers["Location"].endswith("embedbuilder_colore_non_valido")
        r = await client.post(URL, data={"csrf": csrf, "azione": "colore", "colore": ""}, allow_redirects=False)
        assert await saved_embed_repo.colore_predefinito(GUILD) is None
        assert (await client.get(URL)).status == 200
    finally:
        await client.close()
