"""
tests/test_panel_altre.py
=========================
Pagina «Altre impostazioni» del pannello (WP1, D16): carte, telefono, eventi casuali, messaggi automatici, risposte globali, voce AI, azioni di un filtro,
testo di un avviso, NSFW e nome di un invito dalle stesse funzioni dei comandi (`core/base/altre_impostazioni_servizio.py`); solo admin; CSRF; valori storti rifiutati.
"""

from unittest.mock import MagicMock

import discord

from core.repositories.ai_voce_repo import ai_voce_repo
from core.repositories.autorisposte_globali_repo import autorisposte_globali_repo
from core.repositories.fun_impostazioni_repo import fun_impostazioni_repo
from core.repositories.messaggi_auto_repo import messaggi_auto_repo
from core.repositories.telefono_repo import telefono_repo
from tests.test_panel_accesso import ADMIN, GUILD, ambiente, _come  # noqa: F401
from tests.test_web_panel_server import _csrf

URL = f"/server/{GUILD}/altre"


async def _post(client, csrf, **dati):
    return (await client.post(URL, data={"csrf": csrf, **dati}, allow_redirects=False)).headers["Location"]


async def test_impostazioni_dalle_funzioni_dei_comandi(ambiente):
    canale = MagicMock(spec=discord.TextChannel)
    canale.id = 11
    canale.permissions_for = MagicMock(return_value=discord.Permissions(view_channel=True, send_messages=True, manage_webhooks=True))
    ambiente.guild.get_channel = MagicMock(side_effect=lambda i: canale if i == 11 else None)
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        assert (await client.post(URL, data={"csrf": "no", "azione": "globali"}, allow_redirects=False)).status in (400, 403)
        assert (await _post(client, csrf, azione="carte", base="1", gamer="1")).endswith("?e=ok")
        assert (await fun_impostazioni_repo.carte(GUILD))[0] == "base,gamer"
        assert (await _post(client, csrf, azione="carte")).endswith("carte_serve_uno")
        assert (await _post(client, csrf, azione="telefono", canale="11")).endswith("?e=ok")
        assert (await _post(client, csrf, azione="telefono", canale="99")).endswith("telefono_permessi")
        assert (await _post(client, csrf, azione="eventi", canale="99", attivi="1")).endswith("neg_canale_no")
        assert (await _post(client, csrf, azione="messaggi", citazioni="1")).endswith("?e=ok")
        assert (await _post(client, csrf, azione="globali")).endswith("?e=ok")
        assert (await _post(client, csrf, azione="voce", evento="boh", acceso="1")).endswith("non_valido")
        assert (await _post(client, csrf, azione="voce", evento="saluti", acceso="1")).endswith("?e=ok")
        assert (await _post(client, csrf, azione="filtro", filtro="inesistente", delete="1")).endswith("non_valido")
        assert (await _post(client, csrf, azione="avviso", id_avviso="XX", testo="ciao")).endswith("feedalerts_formato_id_non_valido_usa_2")
        assert (await _post(client, csrf, azione="nsfw", attivo="1")).endswith("nsfw_ricerca_avviso_attiva")
        assert (await _post(client, csrf, azione="invito", codice="x", testo="")).endswith("non_valido")
        assert (await _post(client, csrf, azione="boh")).endswith("non_valido")
        assert (await client.get(URL)).status == 200
    finally:
        await client.close()
