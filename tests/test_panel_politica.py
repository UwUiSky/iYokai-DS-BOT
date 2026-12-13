"""
tests/test_panel_politica.py
============================
Pagina «Politica dei comandi» del pannello (WP1, D16, CFG-012): le stesse funzioni di `/admin-bot comando|canali|ignora|ruolo-richiesto`;
gli elenchi a selezione multipla si confrontano con quelli salvati (una chiamata per voce che cambia), con tetto; solo admin; CSRF.
"""

import pytest

from core import command_policy as pol
from core import web_panel_politica as pagina
from tests.support.discord_fakes import fake_text_channel
from tests.test_panel_accesso import ADMIN, GUILD, LETTORE, R_ALTRO, ambiente, _come  # noqa: F401
from tests.test_web_panel_server import _albero, _csrf

URL = f"/server/{GUILD}/politica"


@pytest.fixture
def con_albero(ambiente):  # noqa: F811
    ambiente.bot.tree.get_commands.return_value = _albero()
    canali = [fake_text_channel(701, "uno"), fake_text_channel(702, "due")]
    for i, c in enumerate(canali):
        c.position = i
    ambiente.guild.channels = canali
    return ambiente


def test_differenze_e_ids():
    assert pagina.differenze({1, 2}, {2, 3}) == ([3], [1])
    assert pagina.ids_dal_modulo(["5", "6"], {5, 6, 7}) == {5, 6}
    assert pagina.ids_dal_modulo(["5", "x"], {5}) is None and pagina.ids_dal_modulo(["8"], {5}) is None
    assert pagina.ids_dal_testo("123456789012345678, 223456789012345678\n") == {123456789012345678, 223456789012345678}
    assert pagina.ids_dal_testo("12") is None


async def test_elenchi_a_selezione_multipla(con_albero):
    client = await _come(con_albero, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        presenti = {f"presente_{n}": "1" for n in pagina.ELENCHI}
        dati = [("csrf", csrf), *presenti.items(), ("canali_ok", "701"), ("canali_ok", "702"), ("canali_no", "701"),
                ("ruoli_ignorati", str(R_ALTRO)), ("utenti_ignorati", "123456789012345678")]
        assert (await client.post(URL + "/elenchi", data=[("csrf", "no"), *dati[1:]], allow_redirects=False)).status in (400, 403)
        r = await client.post(URL + "/elenchi", data=dati, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok")
        p = await pol.leggi_politica(GUILD)
        assert (p.canali_ok, p.canali_no, p.ruoli_ignorati, p.utenti_ignorati) == (
            frozenset({701, 702}), frozenset({701}), frozenset({R_ALTRO}), frozenset({123456789012345678}))
        r = await client.post(URL + "/elenchi", data=dati, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=niente")
        # togliere dalla scelta toglie dall'elenco; un elenco senza «presente_» non si tocca
        r = await client.post(URL + "/elenchi", data=[("csrf", csrf), ("presente_canali_ok", "1"), ("canali_ok", "702")], allow_redirects=False)
        p = await pol.leggi_politica(GUILD)
        assert p.canali_ok == frozenset({702}) and p.canali_no == frozenset({701})
        for storto in ([("presente_canali_ok", "1"), ("canali_ok", "999")], [("presente_utenti_ignorati", "1"), ("utenti_ignorati", "abc")]):
            r = await client.post(URL + "/elenchi", data=[("csrf", csrf), *storto], allow_redirects=False)
            assert r.headers["Location"].endswith("?e=non_valido")
        assert (await client.get(URL)).status == 200
    finally:
        await client.close()


async def test_comando_spento_e_ruolo_richiesto(con_albero):
    client = await _come(con_albero, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        r = await client.post(URL + "/comando", data={"csrf": csrf, "azione": "spegni", "percorso": "moderazione ban"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok") and (await pol.leggi_politica(GUILD)).comandi_off == frozenset({"moderazione ban"})
        r = await client.post(URL + "/comando", data={"csrf": csrf, "azione": "spegni", "percorso": "non esiste"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=non_valido")
        r = await client.post(URL + "/comando", data={"csrf": csrf, "azione": "spegni", "percorso": "admin-bot comando"}, allow_redirects=False)
        assert r.headers["Location"].endswith("pol_sempre_aperto")  # i comandi che servono a rimettere a posto non si spengono
        r = await client.post(URL + "/comando", data={"csrf": csrf, "azione": "riaccendi", "percorso": "moderazione ban"}, allow_redirects=False)
        assert (await pol.leggi_politica(GUILD)).comandi_off == frozenset()
        r = await client.post(URL + "/richiesto", data={"csrf": csrf, "azione": "aggiungi", "percorso": "moderazione", "ruolo": str(R_ALTRO)}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok")
        assert (await pol.leggi_politica(GUILD)).ruoli_richiesti == {"moderazione": frozenset({R_ALTRO})}
        r = await client.post(URL + "/richiesto", data={"csrf": csrf, "azione": "aggiungi", "percorso": "moderazione", "ruolo": "1"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=non_valido")  # un ruolo che il server non ha
        r = await client.post(URL + "/richiesto", data={"csrf": csrf, "azione": "togli", "percorso": "moderazione", "ruolo": str(R_ALTRO)}, allow_redirects=False)
        assert (await pol.leggi_politica(GUILD)).ruoli_richiesti == {}
    finally:
        await client.close()


async def test_solo_admin(con_albero):
    client = await _come(con_albero, LETTORE)
    try:
        assert (await client.get(URL)).status == 403
    finally:
        await client.close()
