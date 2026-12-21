"""
tests/test_panel_ticket_pannelli.py
===================================
Pagina «Pannelli dei ticket» del pannello (WP1, D16): aspetto, chiusura automatica, voto, risposte standard e sollecito dalle stesse funzioni dei
comandi (`core/ticket/ticket_pannello_opzioni.py`); solo admin; CSRF; un pannello di un altro server o un valore fuori limite è rifiutato.
"""

from unittest.mock import MagicMock

import discord
import pytest

from core import ticket_pannello_opzioni as opzioni
from core.i18n import ErroreTesto
from core.repositories.ai_ticket_repo import ai_ticket_repo
from core.repositories.modmail_repo import modmail_repo
from core.repositories.ticket_form_repo import ticket_form_repo
from core.repositories.ticket_opzioni_repo import ticket_opzioni_repo
from tests.test_panel_accesso import ADMIN, GUILD, R_ALTRO, ambiente, _come  # noqa: F401
from tests.test_web_panel_server import _csrf

URL = f"/server/{GUILD}/ticket/pannelli"


async def _pannello(guild_id=GUILD, nome="supporto"):
    return await ticket_form_repo.crea_pannello(guild_id, nome, 5, "Apri")


async def test_salva_le_opzioni_dalle_funzioni_dei_comandi(ambiente):
    p = await _pannello()
    altro = await _pannello(GUILD + 1, "altro")
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        dati = {
            "csrf": csrf, "pannello_id": str(p.id), "colore": "verde", "segnaposto": "Scegli", "embed": "", "chiusura": "60", "voto": "1",
            "questionario": "Com'è andata?", "standard": "1", "sollecito": "30", "ruolo": str(R_ALTRO), "ai_prima": "1", "ai_riassunto": "1",
        }
        assert (await client.post(URL, data={**dati, "csrf": "no"}, allow_redirects=False)).status in (400, 403)
        r = await client.post(URL, data=dati, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok")
        s = await ticket_form_repo.pannello_per_id(p.id)
        assert (s.button_style, s.menu_segnaposto, s.autoclose_minutes, s.rating_enabled) == ("success", "Scegli", 60, True)
        assert (s.questionario, s.standard_attive, s.sollecito_minuti, s.ruolo_escalation) == ("Com'è andata?", True, 30, R_ALTRO)
        assert await ai_ticket_repo.prima_risposta_attiva(GUILD, p.id) and await ai_ticket_repo.riassunto_attivo(GUILD, p.id)
        for cambio, codice in (
            ({"chiusura": "3"}, "ticket_form_chiusura_auto"), ({"sollecito": "5000"}, "non_valido"), ({"colore": "viola"}, "non_valido"), ({"ruolo": "999"}, "non_valido"),
            ({"embed": "nonesiste"}, "tickets_embed_non_trovato"), ({"ruolo": str(GUILD)}, "risposte_everyone_non_si_puo_chiamare"),
            ({"pannello_id": str(altro.id)}, "tickets_nessun_pannello_chiamato_vedi_admin"),
        ):
            r = await client.post(URL, data={**dati, **cambio}, allow_redirects=False)
            assert r.headers["Location"].endswith(codice), cambio
        assert (await ticket_form_repo.pannello_per_id(altro.id)).autoclose_minutes is None
        r = await client.post(URL, data={**dati, "chiusura": "0", "sollecito": "0", "voto": "0", "questionario": "nessuno"}, allow_redirects=False)
        s = await ticket_form_repo.pannello_per_id(p.id)
        assert (s.autoclose_minutes, s.sollecito_minuti, s.rating_enabled, s.questionario) == (None, None, False, None)
        assert "supporto" in await (await client.get(URL)).text()
    finally:
        await client.close()


async def test_punto_unico_del_sollecito_e_del_pannello_altrui(ambiente):
    p = await _pannello()
    with pytest.raises(ErroreTesto):
        await opzioni.imposta_sollecito_pannello(p, 10, GUILD, GUILD)
    with pytest.raises(ErroreTesto):
        await opzioni.pannello_del_server(GUILD + 1, p.id)


async def test_accesso_e_modmail_dalle_stesse_funzioni_dei_comandi(ambiente):
    categoria = MagicMock(spec=discord.CategoryChannel)
    categoria.id, categoria.name = 8801, "Staff"
    ambiente.guild.categories = [categoria]
    ambiente.guild.get_channel = MagicMock(side_effect=lambda i: {8801: categoria}.get(i))
    p = await _pannello()
    client = await _come(ambiente, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        dati = {"csrf": csrf, "azione": "accesso", "pannello_id": str(p.id), "solo_admin": "1", "ruolo": str(R_ALTRO), "regola": "nega"}
        r = await client.post(URL, data=dati, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok")
        assert (await ticket_opzioni_repo.opzioni(p.id)).solo_admin is True
        assert await ticket_opzioni_repo.regole(p.id) == [(R_ALTRO, False)]
        r = await client.post(URL, data={**dati, "regola": "storta"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=non_valido")
        r = await client.post(URL, data={**dati, "solo_admin": "0", "regola": "togli"}, allow_redirects=False)
        assert await ticket_opzioni_repo.regole(p.id) == [] and (await ticket_opzioni_repo.opzioni(p.id)).solo_admin is False
        r = await client.post(URL, data={"csrf": csrf, "azione": "modmail", "categoria": "8801"}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok") and await modmail_repo.categoria(GUILD) == 8801
        r = await client.post(URL, data={"csrf": csrf, "azione": "modmail", "categoria": "999"}, allow_redirects=False)
        assert r.headers["Location"].endswith("modmail_per_accendere_il_modmail_scegli") and await modmail_repo.categoria(GUILD) == 8801
        r = await client.post(URL, data={"csrf": csrf, "azione": "modmail", "categoria": ""}, allow_redirects=False)
        assert await modmail_repo.categoria(GUILD) is None
        assert "Staff" in await (await client.get(URL)).text()
    finally:
        await client.close()
