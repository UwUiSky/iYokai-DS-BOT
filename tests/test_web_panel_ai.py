"""
tests/test_web_panel_ai.py
==========================
Pagine AI del pannello (§25.91, §25.92, §25.93): altre scelte (lore, limiti, parole vietate, canali spenti), ultimo
riepilogo e «Uso dell'AI». Sessioni e database veri, Discord finto.
"""

import pytest

from core import ai_impostazioni as impostazioni
from core.ai_pannello_logic import numeri, righe_uso
from core.repositories.ai_repo import ai_repo
from core.repositories.ai_riepilogo_repo import ai_riepilogo_repo
from tests.support.discord_fakes import fake_text_channel
from tests.test_web_panel_server import ADMIN, GUILD, _client, _csrf, _entra, ambiente  # noqa: F401


@pytest.fixture
def ai(ambiente, clean_db, monkeypatch):
    for r in (ai_repo, ai_riepilogo_repo):
        monkeypatch.setattr(r, "_pool_provider", lambda: clean_db)
    guild = ambiente.bot.guilds[0]
    canale = fake_text_channel(7701, "generale")
    guild.text_channels = [canale]
    guild.get_channel = lambda i: canale if i == 7701 else None
    return ambiente


def test_pulizia_parole_vietate():
    assert impostazioni.pulisci_parole_vietate("Politica\n  politica \nx\nbanana, mela") == ("politica", "banana", "mela")
    assert len(impostazioni.pulisci_parole_vietate("\n".join(f"parola{i}" for i in range(80)))) == 50
    assert numeri(["12", "x", "-3", "9" * 30]) == [12]


def test_uso_elenca_solo_tabelle_ai_con_conservazione():
    righe = righe_uso()
    assert righe and all(r.nome.startswith("ai_") for r in righe)
    assert any(r.nome == "ai_vocali" and r.quanto == "90 giorni" for r in righe)


@pytest.mark.asyncio
async def test_salva_lore_limiti_vietate_e_canali(ai):
    client = await _client(ai.app)
    try:
        await _entra(client)
        csrf = await _csrf(client, f"/server/{GUILD}/ai/altro")
        base = f"/server/{GUILD}/ai/altro"
        senza = await client.post(base, data={"azione": "vietate", "parole": "x"})
        assert senza.status == 403
        await client.post(base, data={"csrf": csrf, "azione": "vietate", "parole": "politica\nsoldi"})
        await client.post(base, data={"csrf": csrf, "azione": "lore", "tema": "pirati", "testo": "Siamo pirati"})
        await client.post(base, data={
            "csrf": csrf, "azione": "limiti", "tetto_mensile_cent": "500", "quota_utente_giorno": "7",
            "quota_utente_30g": "50", "quota_funzione_giorno": "100", "quota_immagini_settimana": "2",
        })
        await client.post(base, data=[("csrf", csrf), ("azione", "canali"), ("spenti", "7701"), ("spenti", "999")])
        cfg = await ai_repo.get_config(GUILD)
        assert cfg.parole_vietate == ("politica", "soldi") and cfg.lore_tema == "pirati"
        assert (cfg.tetto_mensile_cent, cfg.quota_utente_giorno) == (500, 7)
        assert cfg.canali_spenti == (7701,)  # il canale 999 non è del server
        sbagliato = await client.post(base, data={"csrf": csrf, "azione": "limiti", "tetto_mensile_cent": "x"}, allow_redirects=False)
        assert sbagliato.headers["Location"].endswith("esito=non_valido")
        pagina = await (await client.get(base)).text()
        assert "politica" in pagina and "Siamo pirati" in pagina
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_riepilogo_e_uso_si_leggono(ai):
    await ai_riepilogo_repo.imposta(GUILD, attivo=True, canale_id=7701)
    await ai_riepilogo_repo.salva_testo(GUILD, "Oggi 120 messaggi <script>")
    client = await _client(ai.app)
    try:
        await _entra(client)
        r = await (await client.get(f"/server/{GUILD}/ai/riepilogo")).text()
        assert "Oggi 120 messaggi" in r and "<script>" not in r and "generale" in r
        u = await (await client.get(f"/server/{GUILD}/ai/uso")).text()
        assert "Cosa conserva l&#39;AI" in u or "Cosa conserva l'AI" in u
        assert "90 giorni" in u
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_estraneo_non_vede_le_pagine_ai(ai):
    from tests.test_web_panel_server import ESTRANEO

    ai.oauth.utente_id = ESTRANEO
    client = await _client(ai.app)
    try:
        await _entra(client)
        for p in ("altro", "riepilogo", "uso"):
            assert (await client.get(f"/server/{GUILD}/ai/{p}")).status == 403
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_interruttori_per_funzione_dal_punto_unico(ai):
    """AI-017: la pagina usa `imposta_interruttore`; CSRF, funzione sconosciuta e senza accesso sono rifiutati."""
    base = f"/server/{GUILD}/ai/interruttori"
    client = await _client(ai.app)
    try:
        assert (await client.get(base, allow_redirects=False)).status == 302
        await _entra(client)
        pagina = await (await client.get(base)).text()
        for nome in ("scrivi", "ricerca", "giochi"):
            assert f'value="{nome}"' in pagina
        csrf = await _csrf(client, base)
        assert (await client.post(base, data={"funzione": "scrivi", "acceso": "0"})).status == 403
        r = await client.post(base, data={"csrf": csrf, "funzione": "scrivi", "acceso": "0"}, allow_redirects=False)
        assert r.headers["Location"].endswith("esito=salvato")
        assert (await ai_repo.get_config(GUILD)).funzioni_spente == ("scrivi",)
        assert "spenta" in await (await client.get(base)).text()
        await client.post(base, data={"csrf": csrf, "funzione": "scrivi", "acceso": "1"})
        assert (await ai_repo.get_config(GUILD)).funzioni_spente == ()
        for male in ({"funzione": "boh", "acceso": "1"}, {"funzione": "scrivi", "acceso": "forse"}, {"acceso": "1"}):
            r = await client.post(base, data={"csrf": csrf, **male}, allow_redirects=False)
            assert r.headers["Location"].endswith("esito=non_valido"), male
        assert (await ai_repo.get_config(GUILD)).funzioni_spente == ()
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_interruttori_chi_non_gestisce_non_scrive(ai):
    ai.oauth.utente_id = 99  # non è nel server
    client = await _client(ai.app)
    try:
        await _entra(client)
        r = await client.post(f"/server/{GUILD}/ai/interruttori", data={"funzione": "scrivi", "acceso": "0"})
        assert r.status == 403
        assert (await client.get(f"/server/{GUILD}/ai/interruttori")).status == 403
        assert (await ai_repo.get_config(GUILD)).funzioni_spente == ()
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_modifiche_dal_sito_lasciano_l_autore_nello_storico(ai):
    from core.database import db

    client = await _client(ai.app)
    try:
        await _entra(client)
        base = f"/server/{GUILD}/ai/altro"
        csrf = await _csrf(client, base)
        await client.post(base, data={"csrf": csrf, "azione": "vietate", "parole": "politica"})
        await client.post(base, data={"csrf": csrf, "azione": "lore", "tema": "pirati", "testo": "Siamo pirati"})
        await client.post(base, data={
            "csrf": csrf, "azione": "limiti", "tetto_mensile_cent": "500", "quota_utente_giorno": "7",
            "quota_utente_30g": "50", "quota_funzione_giorno": "100", "quota_immagini_settimana": "2",
        })
        await client.post(base, data=[("csrf", csrf), ("azione", "canali"), ("spenti", "7701")])
        righe = [(r.key_name, r.changed_by) for r in await db.get_config_history(GUILD, 50)]
        for chiave in ("ai_lore", "ai_limiti", "ai_parole_vietate", "ai_canali_spenti"):
            assert (chiave, ADMIN) in righe, (chiave, righe)
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_canale_spento_oltre_il_200_resta_nell_elenco_e_non_si_perde_salvando(ai):
    guild = ai.bot.guilds[0]
    canali = [fake_text_channel(8000 + i, f"c{i}") for i in range(205)]
    guild.text_channels = canali
    spento = canali[204].id  # oltre il 200°
    await impostazioni.imposta_canali_spenti(GUILD, [spento], {c.id for c in canali})
    client = await _client(ai.app)
    try:
        await _entra(client)
        base = f"/server/{GUILD}/ai/altro"
        pagina = await (await client.get(base)).text()
        assert f'value="{spento}" checked' in pagina  # c'è, già spuntato
        assert f'value="{canali[203].id}"' not in pagina  # gli altri oltre il 200° no
        # salvando l'elenco com'è nella pagina, il canale spento resta spento
        csrf = await _csrf(client, base)
        await client.post(base, data=[("csrf", csrf), ("azione", "canali"), ("spenti", str(spento))])
        assert (await ai_repo.get_config(GUILD)).canali_spenti == (spento,)
    finally:
        await client.close()
