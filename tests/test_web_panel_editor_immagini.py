"""
tests/test_web_panel_editor_immagini.py
=======================================
SPEC §24.5 (#91): editor con anteprima dell'immagine di benvenuto, della rank card del server e delle domande dei ticket.
L'anteprima è un PNG vero, non salva niente; i valori storti si rifiutano; CSRF e livelli come le altre pagine.
"""

import io
import re

import aiohttp
import pytest
from PIL import Image

from core import web_panel_accesso as accesso
from core.repositories.greetings_repo import greetings_repo
from core.repositories.leveling_repo import leveling_repo
from core.repositories.leveling_settings_repo import leveling_settings_repo
from core.repositories.ticket_form_repo import ticket_form_repo
from tests.test_web_panel_server import GUILD, _client, _csrf, _entra, ambiente  # noqa: F401


@pytest.fixture
def mondo(ambiente):  # noqa: F811
    guild = ambiente.bot.guilds[0]
    guild.text_channels, guild.member_count, guild.categories = [], 10, []
    return ambiente


def _png(misura=(300, 120)) -> bytes:
    b = io.BytesIO()
    Image.new("RGB", misura, (200, 40, 40)).save(b, "PNG")
    return b.getvalue()


async def _carica(client, percorso, csrf, dati: bytes):
    modulo = aiohttp.FormData()
    modulo.add_field("csrf", csrf)
    modulo.add_field("immagine", dati, filename="x.png", content_type="image/png")
    return await client.post(percorso, data=modulo, allow_redirects=False)


def _anteprima(html: str) -> str:
    return re.search(r'class="anteprima" src="([^"]+)"', html).group(1).replace("&amp;", "&")


async def test_immagine_di_benvenuto_anteprima_salva_e_sfondo(mondo):
    client = await _client(mondo.app)
    p = f"/server/{GUILD}/editor/benvenuto/immagine"
    try:
        await _entra(client)
        csrf = await _csrf(client, p)
        campi = {"attiva": "1", "modello": "viola", "forma": "quadrato", "colore": "#ff8800", "titolo": "Ciao <b>", "testo": "Su {server}",
                 "ordine": "solo_immagine", "allineamento": "centro", "colore_nome": "", "opacita": "0", "larghezza": "600", "altezza": "300"}
        assert (await client.post(p, data={**campi, "azione": "salva"})).status == 403  # senza CSRF
        r = await client.post(p, data={**campi, "azione": "anteprima", "csrf": csrf})
        html = await r.text()
        assert r.status == 200 and "Ciao &lt;b&gt;" in html and not (await greetings_repo.get_config(GUILD)).welcome_image_enabled
        assert "opacita=0" in _anteprima(html)
        r = await client.get(_anteprima(html))
        assert r.status == 200 and r.content_type == "image/png" and Image.open(io.BytesIO(await r.read())).size == (600, 300)
        r = await client.post(p, data={**campi, "azione": "salva", "csrf": csrf}, allow_redirects=False)
        c = await greetings_repo.get_config(GUILD)
        assert r.status == 302 and c.welcome_image_enabled and c.welcome_image_template == "viola" and c.welcome_image_color == "#FF8800"
        assert (c.welcome_image_opacity, c.welcome_image_text, c.welcome_image_width) == (0, "Su {server}", 600)
        for storto in ({"colore": "rosso"}, {"modello": "../x"}, {"larghezza": "99999"}, {"larghezza": "9999"}, {"opacita": "-1"}):
            r = await client.post(p, data={**campi, **storto, "azione": "salva", "csrf": csrf}, allow_redirects=False)
            assert r.status == 400, storto
        assert (await greetings_repo.get_config(GUILD)).welcome_image_color == "#FF8800"
        su = f"/server/{GUILD}/editor/benvenuto/sfondo"
        assert (await _carica(client, su, "sbagliato", _png())).status == 403
        assert (await _carica(client, su, csrf, b"MZ non una foto")).status == 400
        assert (await _carica(client, su, csrf, _png())).status == 302 and await greetings_repo.get_welcome_background(GUILD)
        await client.post(p, data={"azione": "togli_sfondo", "csrf": csrf})
        assert await greetings_repo.get_welcome_background(GUILD) is None
    finally:
        await client.close()


async def test_rank_card_del_server(mondo):
    client = await _client(mondo.app)
    p = f"/server/{GUILD}/editor/card"
    try:
        await _entra(client)
        csrf = await _csrf(client, p)
        html = await (await client.post(p, data={"colore": "#112233", "sfondi": "1", "azione": "anteprima", "csrf": csrf})).text()
        assert "colore=%23112233" in _anteprima(html)
        r = await client.get(_anteprima(html))
        assert r.status == 200 and Image.open(io.BytesIO(await r.read())).size == (800, 240)
        assert (await leveling_settings_repo.get_config(GUILD, fresco=True)).impostazioni.card_colore == ""  # l'anteprima non salva
        await client.post(p, data={"colore": "auto", "azione": "salva", "csrf": csrf})
        salvate = (await leveling_settings_repo.get_config(GUILD, fresco=True)).impostazioni
        assert salvate.card_colore == "auto" and salvate.card_images is False
        assert (await client.post(p, data={"colore": "rosso", "azione": "salva", "csrf": csrf})).status == 400
        assert (await client.post(p, data={"pronto": "inventato", "azione": "pronto", "csrf": csrf})).status == 400
        await client.post(p, data={"pronto": "oceano", "azione": "pronto", "csrf": csrf})
        assert await leveling_repo.get_sfondo_server(GUILD)
        await client.post(p, data={"azione": "togli_sfondo", "csrf": csrf})
        assert await leveling_repo.get_sfondo_server(GUILD) is None
    finally:
        await client.close()


async def test_le_anteprime_hanno_un_tetto(mondo, monkeypatch):
    from core import web_panel_editor_immagini as pagine

    monkeypatch.setattr(pagine, "run_image_task", lambda *a: _pronto())
    client = await _client(mondo.app)
    try:
        await _entra(client)
        esiti = [(await client.get(f"/server/{GUILD}/editor/card/anteprima.png")).status for _ in range(pagine.ANTEPRIME_AL_MINUTO + 1)]
        assert esiti[-1] == 429 and set(esiti[:-1]) == {200}
    finally:
        await client.close()


async def _pronto():
    return _png()


async def test_domande_del_modulo_dei_ticket(mondo):
    pannello = await ticket_form_repo.crea_pannello(GUILD, "Aiuto", 1, "Apri", None, None)
    altro = await ticket_form_repo.crea_pannello(GUILD + 1, "Altrui", 1, "Apri", None, None)
    client = await _client(mondo.app)
    p = f"/server/{GUILD}/ticket/pannelli"
    try:
        await _entra(client)
        csrf = await _csrf(client, p)

        async def manda(**campi):
            r = await client.post(p, data={"csrf": csrf, "pannello_id": str(pannello.id), "azione": "domanda", **campi}, allow_redirects=False)
            return r.headers["Location"].split("e=")[-1]

        assert await manda(domanda="Che <problema>?", obbligatoria="1", minimo="5", massimo="200") == "ok"
        assert await manda(domanda="Quale?", tipo="scelta", voci="uno; due", scelte_max="2") == "ok"
        assert await manda(domanda="x" * 46) == "ticket_form_domanda_lunga"
        assert await manda(domanda="Quale?", tipo="scelta", voci="uno") == "ticket_form_scelta_minime"
        assert await manda(domanda="Quale?", tipo="inventato") == "non_valido"
        assert await manda(domanda="Di altri", pannello_id=str(altro.id)) != "ok" and not await ticket_form_repo.elenca_domande(altro.id)
        prima, seconda = await ticket_form_repo.elenca_domande(pannello.id)
        assert (prima.min_length, prima.max_length, prima.required) == (5, 200, True) and seconda.opzioni == ("uno", "due")
        html = await (await client.get(p + "?e=ticket_form_domanda_lunga")).text()
        assert "Che &lt;problema&gt;?" in html and "45 caratteri" in html
        assert await manda(azione="togli_domanda", numero="1") == "ok"
        assert [d.label for d in await ticket_form_repo.elenca_domande(pannello.id)] == ["Quale?"]
    finally:
        await client.close()


def test_la_politica_dei_comandi_vale_anche_per_gli_editor():
    assert accesso.percorso_comando("/server/1/editor/benvenuto/immagine") == "admin-benvenuto"
    assert accesso.percorso_comando("/server/1/editor/embed") == "admin-messaggi"
    assert accesso.percorso_comando("/server/1/editor/card") == "admin-livelli"
