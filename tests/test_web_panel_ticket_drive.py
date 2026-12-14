"""
tests/test_web_panel_ticket_drive.py
====================================
TKT-073 (#157): «Collega Google Drive» e «Scollega» nella pagina «Ticket: impostazioni» e il ritorno da Google. CSRF sui POST,
stato legato alla sessione, esiti solo come codici nell'indirizzo, pagina che dice cosa manca. Sessioni e database veri,
Google finto.
"""

from urllib.parse import parse_qs, urlparse

import pytest

from core import ticket_archivio_drive as drive
from core.repositories.ticket_drive_repo import ticket_drive_repo as repo
from tests.test_ticket_archivio_drive import CHIAVE, Finto, _cfg
from tests.test_web_panel_server import ADMIN, GUILD, _client, _csrf, _entra, ambiente  # noqa: F401

IMPOSTAZIONI = f"/server/{GUILD}/ticket/impostazioni"


@pytest.fixture
def con_drive(ambiente, monkeypatch):
    monkeypatch.setattr(drive, "config", _cfg())
    monkeypatch.setattr(drive, "ClienteGoogle", Finto)
    return ambiente


async def _inizia(client, csrf):
    r = await client.post(f"/server/{GUILD}/ticket/drive/collega", data={"csrf": csrf}, allow_redirects=False)
    return r, (parse_qs(urlparse(r.headers["Location"]).query).get("state") or [""])[0]


async def test_la_pagina_dice_cosa_manca_senza_chiavi(ambiente, monkeypatch):
    monkeypatch.setattr(drive, "config", _cfg(GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET=""))
    client = await _client(ambiente.app)
    try:
        await _entra(client)
        testo = await (await client.get(IMPOSTAZIONI)).text()
        assert "GOOGLE_CLIENT_ID" in testo and f"/server/{GUILD}/ticket/drive/collega" not in testo
        csrf = await _csrf(client, IMPOSTAZIONI)
        r = await client.post(f"/server/{GUILD}/ticket/drive/collega", data={"csrf": csrf}, allow_redirects=False)
        assert r.status == 302 and r.headers["Location"].endswith("?e=drive_spento")
    finally:
        await client.close()


async def test_collega_ha_csrf_e_manda_a_google_con_stato_legato_alla_sessione(con_drive):
    client = await _client(con_drive.app)
    try:
        assert (await client.post(f"/server/{GUILD}/ticket/drive/collega", data={}, allow_redirects=False)).status in (302, 403)  # senza accesso
        await _entra(client)
        csrf = await _csrf(client, IMPOSTAZIONI)
        assert (await client.post(f"/server/{GUILD}/ticket/drive/collega", data={}, allow_redirects=False)).status == 403  # senza CSRF
        r, stato = await _inizia(client, csrf)
        assert r.status == 302 and urlparse(r.headers["Location"]).netloc == "accounts.google.com" and stato
        riga = await con_drive.pool.fetchrow("SELECT guild_id, discord_user_id, sessione_impronta FROM ticket_drive_stati")
        assert (riga["guild_id"], riga["discord_user_id"]) == (GUILD, ADMIN) and len(riga["sessione_impronta"]) == 64
    finally:
        await client.close()


async def test_il_ritorno_da_google_collega_e_la_pagina_lo_mostra(con_drive):
    client = await _client(con_drive.app)
    try:
        await _entra(client)
        _, stato = await _inizia(client, await _csrf(client, IMPOSTAZIONI))
        r = await client.get(f"/ticket/drive/callback?state={stato}&code=codice-ok", allow_redirects=False)
        assert r.status == 302 and r.headers["Location"] == IMPOSTAZIONI + "?e=ok_drive"
        assert (await repo.leggi(GUILD)).attiva
        assert f"/server/{GUILD}/ticket/drive/scollega" in await (await client.get(IMPOSTAZIONI)).text()
        r = await client.get(f"/ticket/drive/callback?state={stato}&code=codice-ok", allow_redirects=False)  # stato monouso
        assert r.headers["Location"] == "/"
    finally:
        await client.close()


async def test_il_ritorno_senza_accesso_manda_ad_accedere(con_drive):
    client = await _client(con_drive.app)
    try:
        r = await client.get("/ticket/drive/callback?state=x&code=y", allow_redirects=False)
        assert r.status == 302 and r.headers["Location"] == "/accedi"
    finally:
        await client.close()


async def test_chi_dice_no_a_google_torna_alla_pagina(con_drive):
    client = await _client(con_drive.app)
    try:
        await _entra(client)
        _, stato = await _inizia(client, await _csrf(client, IMPOSTAZIONI))
        r = await client.get(f"/ticket/drive/callback?state={stato}&error=access_denied", allow_redirects=False)
        assert r.headers["Location"] == IMPOSTAZIONI + "?e=drive_annullato" and await repo.leggi(GUILD) is None
    finally:
        await client.close()


async def test_un_admin_che_perde_il_ruolo_prima_del_ritorno_non_collega(con_drive):
    client = await _client(con_drive.app)
    try:
        await _entra(client)
        _, stato = await _inizia(client, await _csrf(client, IMPOSTAZIONI))
        con_drive.membri.clear()  # nel frattempo non e' piu' nel server
        r = await client.get(f"/ticket/drive/callback?state={stato}&code=codice-ok", allow_redirects=False)
        assert r.headers["Location"] == "/" and await repo.leggi(GUILD) is None
    finally:
        await client.close()


async def test_scollega_ha_csrf_e_cancella(con_drive):
    await repo.salva(GUILD, "cifrato-finto", "c1", ADMIN)
    client = await _client(con_drive.app)
    try:
        await _entra(client)
        csrf = await _csrf(client, IMPOSTAZIONI)
        assert (await client.post(f"/server/{GUILD}/ticket/drive/scollega", data={}, allow_redirects=False)).status == 403
        assert await repo.leggi(GUILD) is not None
        r = await client.post(f"/server/{GUILD}/ticket/drive/scollega", data={"csrf": csrf}, allow_redirects=False)
        assert r.headers["Location"] == IMPOSTAZIONI + "?e=ok_drive_tolto" and await repo.leggi(GUILD) is None
        r = await client.post(f"/server/{GUILD}/ticket/drive/scollega", data={"csrf": csrf}, allow_redirects=False)
        assert r.headers["Location"].endswith("?e=drive_niente")
    finally:
        await client.close()
