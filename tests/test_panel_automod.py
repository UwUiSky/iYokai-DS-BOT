"""
tests/test_panel_automod.py
===========================
Pagina «AutoMod» del pannello (WP1, D16): emergenza e parole vietate dalle stesse funzioni dei comandi; solo admin; CSRF; soglia 1-4 rifiutata;
il blocco totale solo a chi gestisce il server; la lista di base si spegne solo con la conferma.
"""

from core import automod_emergenza as emergenza
from core import automod_parole_opzioni as parole
from tests.test_panel_accesso import ADMIN, GUILD, LETTORE, ambiente, _come  # noqa: F401
from tests.test_web_panel_server import _csrf

URL = f"/server/{GUILD}/automod"


async def test_emergenza_dal_pannello(ambiente):  # noqa: F811
    ambiente.guild.owner_id = ADMIN
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        dati = {"csrf": csrf, "menzioni_soglia": "40", "menzioni_secondi": "20", "menzioni_minuti": "15", "panico": "1", "panico_utenti": "6"}
        assert (await client.post(URL + "/emergenza", data={**dati, "csrf": "no"}, allow_redirects=False)).status in (400, 403)
        r = await client.post(URL + "/emergenza", data=dati, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok")
        assert await emergenza.leggi_config(GUILD) == {**emergenza.BASE, "menzioni_soglia": 40, "menzioni_secondi": 20, "menzioni_minuti": 15, "panico": True, "panico_utenti": 6}
        r = await client.post(URL + "/emergenza", data={**dati, "menzioni_soglia": "3"}, allow_redirects=False)
        assert r.headers["Location"].endswith("automod_emergenza_soglia_minima")
        r = await client.post(URL + "/emergenza", data={**dati, "menzioni_soglia": "abc"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=numero")
        assert (await emergenza.leggi_config(GUILD))["menzioni_soglia"] == 40
        assert "40" in await (await client.get(URL)).text()
    finally:
        await client.close()


async def test_parole_base_nomi_e_liste(ambiente):  # noqa: F811
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        r = await client.post(URL + "/parole", data={"csrf": csrf, "nick": "1"}, allow_redirects=False)  # spegne la base senza conferma
        assert r.headers["Location"].endswith("errval_base_conferma") and (await parole.leggi(GUILD)).base is True
        r = await client.post(URL + "/parole", data={"csrf": csrf, "conferma": "1", "dehoist": "1"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok")
        letto = await parole.leggi(GUILD)
        assert (letto.base, letto.nick, letto.dehoist, letto.simboli) == (False, False, True, False)
        r = await client.post(URL + "/voce", data={"csrf": csrf, "lista": "proprie", "azione": "aggiungi", "testo": "pippo"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=aggiunta") and (await parole.leggi(GUILD)).proprie == ("pippo",)
        r = await client.post(URL + "/voce", data={"csrf": csrf, "lista": "proprie", "azione": "aggiungi", "testo": "PIPPO"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=gia")
        r = await client.post(URL + "/voce", data={"csrf": csrf, "lista": "proprie", "azione": "aggiungi", "testo": "x"}, allow_redirects=False)
        assert r.headers["Location"].endswith("errval_voce_lunghezza")
        r = await client.post(URL + "/voce", data={"csrf": csrf, "lista": "altra", "azione": "aggiungi", "testo": "pippo"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=numero")
        r = await client.post(URL + "/voce", data={"csrf": csrf, "lista": "proprie", "azione": "rimuovi", "testo": "pippo"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=rimossa") and (await parole.leggi(GUILD)).proprie == ()
        assert (await client.get(URL + "?e=errval_lista_piena")).status == 200
    finally:
        await client.close()


async def test_solo_admin(ambiente):  # noqa: F811
    client = await _come(ambiente, LETTORE)
    try:
        assert (await client.get(URL)).status == 403
    finally:
        await client.close()
