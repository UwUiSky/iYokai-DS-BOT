"""
tests/test_panel_sicurezza.py
=============================
Pagina «Sicurezza» del pannello (WP1, D16): ruoli extra e modalità cieca della verifica, ruoli staff e canali trappola in più della Spam Trap,
dalle stesse funzioni dei comandi. Solo admin, CSRF, ruoli che il bot non può dare rifiutati, tetto sui ruoli extra.
"""

import time
from unittest.mock import AsyncMock, MagicMock

import pytest

from core import security_access, verify_opzioni
from core.config_schema import ImpostazioneNonValida
from core.database import db
from tests.support.discord_fakes import fake_text_channel
from tests.test_panel_accesso import ADMIN, GUILD, LETTORE, R_ALTRO, R_LETTURA, R_SCRITTURA, ambiente, _come  # noqa: F401
from tests.test_web_panel_server import _csrf

URL = f"/server/{GUILD}/sicurezza"


@pytest.fixture
def con_ruoli_assegnabili(ambiente, monkeypatch):  # noqa: F811
    monkeypatch.setattr(verify_opzioni, "check_role_assignable", lambda guild, ruolo, autore, **k: None if ruolo.id != R_SCRITTURA else "troppo in alto")
    return ambiente


async def test_ruoli_extra_e_modalita_cieca(con_ruoli_assegnabili):
    client = await _come(con_ruoli_assegnabili, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        base = [("csrf", csrf), ("sospendi_ore", "0")]
        assert (await client.post(URL + "/verifica", data=[("csrf", "no"), *base[1:]], allow_redirects=False)).status in (400, 403)
        r = await client.post(URL + "/verifica", data=[*base, ("ruoli_extra", str(R_ALTRO)), ("ruoli_extra", str(R_LETTURA))], allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok")
        assert sorted(await verify_opzioni.leggi_ruoli_extra(GUILD)) == sorted([R_ALTRO, R_LETTURA])
        r = await client.post(URL + "/verifica", data=[*base, ("ruoli_extra", str(R_SCRITTURA))], allow_redirects=False)  # il bot non può darlo
        assert r.headers["Location"].endswith("impval_testo_pronto")
        assert sorted(await verify_opzioni.leggi_ruoli_extra(GUILD)) == sorted([R_ALTRO, R_LETTURA])
        r = await client.post(URL + "/verifica", data=[*base, ("ruoli_extra", "12345")], allow_redirects=False)
        assert r.headers["Location"].endswith("?e=non_valido")
        r = await client.post(URL + "/verifica", data=[("csrf", csrf), ("sospendi_ore", "2"), ("cambia_cieca", "1"), ("ruoli_extra", str(R_ALTRO))], allow_redirects=False)
        fino = await verify_opzioni.leggi_sospensione(GUILD)
        assert 7000 < fino - time.time() <= 7200 and await verify_opzioni.leggi_ruoli_extra(GUILD) == [R_ALTRO]
        r = await client.post(URL + "/verifica", data=[("csrf", csrf), ("sospendi_ore", "0"), ("cambia_cieca", "1")], allow_redirects=False)
        assert await verify_opzioni.leggi_sospensione(GUILD) == 0 and await verify_opzioni.leggi_ruoli_extra(GUILD) == []
        assert (await client.get(URL)).status == 200
    finally:
        await client.close()


async def test_punti_unici_della_verifica(con_ruoli_assegnabili):
    for ore in (-1, 721, True):
        with pytest.raises(ImpostazioneNonValida):
            await verify_opzioni.imposta_sospensione(GUILD, ore, ADMIN)
    guild = con_ruoli_assegnabili.guild
    ruoli = [MagicMock(id=i) for i in (1, 2, 3, 4)]
    with pytest.raises(ImpostazioneNonValida):
        await verify_opzioni.imposta_ruoli_extra(guild, ruoli, MagicMock(), ADMIN)


async def test_ruoli_staff_e_canali_trappola(con_ruoli_assegnabili):
    amb = con_ruoli_assegnabili
    canali = [fake_text_channel(801, "a"), fake_text_channel(802, "b")]
    for i, c in enumerate(canali):
        c.position = i
    amb.guild.text_channels = canali
    amb.guild.get_channel = MagicMock(side_effect=lambda cid: next((c for c in canali if c.id == cid), None))
    client = await _come(amb, ADMIN)
    try:
        csrf = await _csrf(client, URL)
        r = await client.post(URL + "/trappola", data=[("csrf", csrf), ("ruoli_staff", str(R_ALTRO))], allow_redirects=False)
        assert r.headers["Location"].endswith("?e=ok")
        assert await security_access.modifica_ruoli_staff(GUILD) == [R_ALTRO]
        r = await client.post(URL + "/trappola", data=[("csrf", csrf), ("ruoli_staff", str(R_ALTRO))], allow_redirects=False)
        assert r.headers["Location"].endswith("?e=niente")
        r = await client.post(URL + "/trappola", data=[("csrf", csrf), ("canali_extra", "801")], allow_redirects=False)
        assert r.headers["Location"].endswith("trappola_manca") and await security_access.modifica_ruoli_staff(GUILD) == [R_ALTRO]  # niente è cambiato a metà
        r = await client.post(URL + "/trappola", data=[("csrf", csrf), ("ruoli_staff", "99")], allow_redirects=False)
        assert r.headers["Location"].endswith("?e=non_valido")
    finally:
        await client.close()


async def test_modifica_ruoli_staff_punto_unico(ambiente):  # noqa: F811
    assert await security_access.modifica_ruoli_staff(GUILD, aggiungi=5, changed_by=1) == [5]
    assert await security_access.modifica_ruoli_staff(GUILD, aggiungi=5) == [5]
    assert await security_access.modifica_ruoli_staff(GUILD, togli=5, changed_by=1) == []
    assert await db.get_guild_setting(GUILD, security_access.SETTING_STAFF_ROLES) == []


async def test_solo_admin(ambiente):  # noqa: F811
    client = await _come(ambiente, LETTORE)
    try:
        assert (await client.get(URL)).status == 403
    finally:
        await client.close()
