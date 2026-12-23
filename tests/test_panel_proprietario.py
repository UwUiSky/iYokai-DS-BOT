"""
tests/test_panel_proprietario.py
================================
Pagine legali pubbliche (privacy e termini, §24.6 e C.5) e pagina del proprietario
del bot (C.4): moduli premium, server, AI in manutenzione. Stessi punti unici dei comandi, dietro il secondo codice.
"""

import pytest

from core import panel_bridge
from core.premium import registry
from core.repositories.ai_repo import AiRepository
from core.web_panel_logic import voci_privacy
from core.data_registry import REGISTRO
from tests.test_web_panel_server import ADMIN, ESTRANEO, _client, _csrf, _entra, ambiente  # noqa: F401


def _proprietario(monkeypatch, user_id):
    """`OWNER_ID` è congelato: si sostituisce il controllo del ponte."""
    monkeypatch.setattr(panel_bridge, "e_proprietario", lambda uid: uid == user_id)


CODICE = "123456"


@pytest.fixture
def owner(monkeypatch):
    _proprietario(monkeypatch, ADMIN)
    codice_finto(monkeypatch)


def codice_finto(monkeypatch):
    async def giusto(_bot, codice):
        return codice == CODICE

    monkeypatch.setattr(panel_bridge, "codice_owner_configurato", lambda: True)
    monkeypatch.setattr(panel_bridge, "codice_owner_giusto", giusto)


async def entra_owner(client, codice=CODICE):
    """Accesso con Discord e poi il secondo codice."""
    await _entra(client)
    csrf = await _csrf(client, "/proprietario/codice")
    return await client.post("/proprietario/codice", data={"csrf": csrf, "codice": codice}, allow_redirects=False)


@pytest.mark.asyncio
async def test_privacy_e_termini_sono_pubbliche(ambiente):  # noqa: F811
    client = await _client(ambiente.app)
    try:
        r = await client.get("/privacy")
        testo = await r.text()
        assert r.status == 200 and "non addestra modelli" in testo and "I miei dati" in testo
        # l'elenco viene dal registro dei dati: una tabella con dati dell'utente c'è
        assert "Casi di moderazione" in testo
        t = await client.get("/termini")
        assert t.status == 200 and "informativa sulla privacy" in await t.text()
        assert "/privacy" in await (await client.get("/")).text()
    finally:
        await client.close()


def test_voci_privacy_solo_dati_di_persone_e_dichiarano_la_cancellazione():
    voci = voci_privacy(REGISTRO, 90)
    assert voci and all(v["se_chiedi"] and v["durata"] for v in voci)
    assert len(voci) < len(REGISTRO)  # le impostazioni dei server non sono dati personali


@pytest.mark.asyncio
async def test_privacy_elenca_i_fornitori_ai(ambiente, monkeypatch):  # noqa: F811
    monkeypatch.setattr(panel_bridge, "info_legali", lambda lingua="it": {
        "voci": [], "giorni_dopo_uscita": 90, "fornitori_ai": ["alfa", "beta"], "supporto": "https://discord.gg/x",
    })
    client = await _client(ambiente.app)
    try:
        testo = await (await client.get("/privacy")).text()
        assert "alfa, beta" in testo and "https://discord.gg/x" in testo
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_proprietario_solo_per_l_owner(ambiente, owner, monkeypatch):  # noqa: F811
    client = await _client(ambiente.app)
    try:
        r = await client.get("/proprietario", allow_redirects=False)
        assert r.status == 302 and r.headers["Location"] == "/accedi"
        _proprietario(monkeypatch, ESTRANEO)
        await _entra(client)
        assert (await client.get("/proprietario")).status == 403
        csrf = await _csrf(client, "/")
        r = await client.post("/proprietario/premium", data={"csrf": csrf, "nome": "modulo_web", "attivo": "1"})
        assert r.status == 403 and not registry.is_module_premium("modulo_web")
        assert "/proprietario" not in await (await client.get("/")).text()
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_proprietario_cambia_il_premium_come_il_comando(ambiente, owner):  # noqa: F811
    client = await _client(ambiente.app)
    try:
        await entra_owner(client)
        pagina = await (await client.get("/proprietario")).text()
        assert "modulo_web" in pagina and "Server di prova" not in pagina and "Nessun server" not in pagina
        csrf = await _csrf(client, "/proprietario")
        senza = await client.post("/proprietario/premium", data={"nome": "modulo_web", "attivo": "1"})
        assert senza.status == 403
        r = await client.post(
            "/proprietario/premium", data={"csrf": csrf, "nome": "modulo_web", "attivo": "1"}, allow_redirects=False
        )
        assert r.headers["Location"].endswith("esito=salvato")
        assert registry.is_module_premium("modulo_web")
        stato = await ambiente.pool.fetchrow("SELECT is_active, updated_by FROM premium_module_flags WHERE module_name = 'modulo_web'")
        assert (stato["is_active"], stato["updated_by"]) == (True, ADMIN)
        assert await ambiente.pool.fetchval("SELECT count(*) FROM premium_toggle_history WHERE module_name = 'modulo_web'") == 1
        # un modulo che non esiste e un valore strano non cambiano niente
        for dati in ({"nome": "inesistente", "attivo": "1"}, {"nome": "modulo_web", "attivo": "forse"}):
            r = await client.post("/proprietario/premium", data={"csrf": csrf, **dati}, allow_redirects=False)
            assert r.headers["Location"].endswith("esito=non_valido")
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_proprietario_mette_l_ai_in_manutenzione(ambiente, owner, monkeypatch):  # noqa: F811
    from core.ai_servizio import imposta_servizio_ai
    from tests.support.ai_finto import servizio_finto

    repo = AiRepository(lambda: ambiente.pool)
    servizio, _ = servizio_finto(repo)
    imposta_servizio_ai(servizio)
    client = await _client(ambiente.app)
    try:
        await entra_owner(client)
        csrf = await _csrf(client, "/proprietario")
        r = await client.post(
            "/proprietario/ai", data={"csrf": csrf, "attivo": "1", "messaggio": "Torno alle 18"}, allow_redirects=False
        )
        assert r.headers["Location"].endswith("esito=salvato")
        assert await repo.manutenzione() == "Torno alle 18"
        assert "Torno alle 18" in await (await client.get("/proprietario")).text()
        await client.post("/proprietario/ai", data={"csrf": csrf, "attivo": "0"}, allow_redirects=False)
        assert await repo.manutenzione() is None
    finally:
        imposta_servizio_ai(None)
        await client.close()


def test_e_proprietario_confronta_con_owner_id():
    from core.config import config as cfg

    assert panel_bridge.e_proprietario(cfg.OWNER_ID) and not panel_bridge.e_proprietario(cfg.OWNER_ID + 1)
    assert not panel_bridge.e_proprietario(None)


@pytest.mark.asyncio
async def test_proprietario_vede_lo_storico_vpn_con_i_nomi_dei_server(ambiente, owner, monkeypatch):  # noqa: F811
    """D65: l'owner del bot vede i nomi dei server anche nel pannello, come con `/owner system storico-vpn`."""
    from core.repositories.verify_vpn_repo import verify_vpn_repo
    from tests.test_web_panel_server import GUILD

    await verify_vpn_repo.lascia_passare(GUILD, 777)
    await verify_vpn_repo.lascia_passare(GUILD + 99, 777)  # server che il bot non vede più
    client = await _client(ambiente.app)
    try:
        r = await client.get("/proprietario/storico-vpn?utente=777", allow_redirects=False)
        assert r.status == 302  # senza accesso
        await entra_owner(client)
        pagina = await (await client.get("/proprietario")).text()
        assert pagina.count('action="/proprietario/storico-vpn"') == 1
        assert pagina.index("<title>") < pagina.index("</title>") < pagina.index("Storico VPN/proxy")
        testo = await (await client.get("/proprietario/storico-vpn?utente=777")).text()
        assert "Server &lt;b&gt;di&lt;/b&gt; prova" in testo and str(GUILD + 99) in testo
        vuoto = await (await client.get("/proprietario/storico-vpn?utente=778")).text()
        assert "Nessun server" in vuoto
        for storto in ("abc", "²", "9" * 20):  # né lettere, né cifre strane, né oltre BIGINT
            assert (await client.get(f"/proprietario/storico-vpn?utente={storto}")).status == 400
        _proprietario(monkeypatch, ESTRANEO)
        assert (await client.get("/proprietario/storico-vpn?utente=777")).status == 403
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_proprietario_vede_gli_ip_cifrati_nella_pagina_e_nessun_altro(ambiente, owner, monkeypatch):  # noqa: F811
    """D67: gli IP della verifica li vede solo l'owner del bot, in /proprietario/storico-vpn."""
    from core import oauth_crypto, verify_ip
    from tests.test_web_panel_server import GUILD

    chiave = oauth_crypto.generate_key()
    monkeypatch.setattr(verify_ip, "_chiave_cifratura", lambda: chiave)
    assert await verify_ip.salva(GUILD, 779, "8.8.4.4", "bloccato", "k" * 40)
    client = await _client(ambiente.app)
    try:
        await entra_owner(client)
        testo = await (await client.get("/proprietario/storico-vpn?utente=779")).text()
        assert "8.8.4.4" in testo and "bloccato" in testo
        _proprietario(monkeypatch, ESTRANEO)
        r = await client.get("/proprietario/storico-vpn?utente=779")
        assert r.status == 403 and "8.8.4.4" not in await r.text()
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_proprietario_gestisce_le_licenze_desktop_come_il_comando(ambiente, owner, monkeypatch):  # noqa: F811
    from core import desktop_licenze as dl
    from core.repositories.desktop_repo import DesktopRepository

    repo = DesktopRepository(pool_provider=lambda: ambiente.pool)
    monkeypatch.setattr(dl, "desktop_repo", repo)
    await repo.imposta_token(55, "a" * 64)
    client = await _client(ambiente.app)
    try:
        await entra_owner(client)
        csrf = await _csrf(client, "/proprietario")
        assert "Licenze di iYokai Desktop" in await (await client.get("/proprietario")).text()
        senza = await client.post("/proprietario/desktop-licenza", data={"utente": "55", "azione": "revoca"})
        assert senza.status == 403 and await dl.motivo_di_blocco(55) is None
        r = await client.post(
            "/proprietario/desktop-licenza", data={"csrf": csrf, "utente": "55", "azione": "revoca", "motivo": "abuso"}, allow_redirects=False
        )
        assert r.headers["Location"] == "/proprietario?esito=salvato&licenza=55"
        assert await dl.motivo_di_blocco(55) == "licenza_revocata" and not await repo.collegato(55)
        assert "abuso" in await (await client.get(r.headers["Location"])).text()
        for dati in ({"utente": "x", "azione": "revoca"}, {"utente": "55", "azione": "boh"}, {"utente": "55", "azione": "limite"},
                     {"utente": "55", "azione": "limite", "numero": "99"}, {"utente": "55", "azione": "piano", "piano": "oro"}):
            r = await client.post("/proprietario/desktop-licenza", data={"csrf": csrf, **dati}, allow_redirects=False)
            assert r.headers["Location"].endswith("esito=non_valido"), dati
        r = await client.post("/proprietario/desktop-licenza", data={"csrf": csrf, "utente": "55", "azione": "ripristina"}, allow_redirects=False)
        assert r.status == 302 and await dl.motivo_di_blocco(55) is None
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_licenze_desktop_rifiutate_a_chi_non_e_owner(ambiente, owner, monkeypatch):  # noqa: F811
    client = await _client(ambiente.app)
    try:
        _proprietario(monkeypatch, ESTRANEO)
        await _entra(client)
        csrf = await _csrf(client, "/")
        r = await client.post("/proprietario/desktop-licenza", data={"csrf": csrf, "utente": "55", "azione": "revoca"})
        assert r.status == 403
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_proprietario_cambia_il_livello_di_una_funzione_come_il_comando(ambiente, owner, monkeypatch):  # noqa: F811
    from core import livelli_funzione as lf

    monkeypatch.setattr(lf, "_livelli", {})
    client = await _client(ambiente.app)
    try:
        await entra_owner(client)
        pagina = await (await client.get("/proprietario")).text()
        assert "ai_immagini" in pagina and 'action="/proprietario/livello"' in pagina and "livfun_" not in pagina
        csrf = await _csrf(client, "/proprietario")
        assert (await client.post("/proprietario/livello", data={"funzione": "ai_voce", "livello": "vip"})).status == 403
        r = await client.post("/proprietario/livello", data={"csrf": csrf, "funzione": "ai_voce", "livello": "vip"}, allow_redirects=False)
        assert r.headers["Location"].endswith("esito=salvato")
        assert lf.livello_di("ai_voce") == "vip"  # vale subito, come `/owner premium piano`
        assert await ambiente.pool.fetchval("SELECT livello FROM livelli_funzione WHERE funzione = 'ai_voce'") == "vip"
        for dati in ({"funzione": "inesistente", "livello": "vip"}, {"funzione": "ai_voce", "livello": "oro"}, {"funzione": "", "livello": ""}):
            r = await client.post("/proprietario/livello", data={"csrf": csrf, **dati}, allow_redirects=False)
            assert r.headers["Location"].endswith("esito=non_valido")
        assert lf.livello_di("ai_voce") == "vip"
        await client.post("/proprietario/livello", data={"csrf": csrf, "funzione": "ai_voce", "livello": "gratuito"}, allow_redirects=False)
        assert lf.livello_di("ai_voce") == "gratuito"
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_il_livello_delle_funzioni_e_solo_del_proprietario(ambiente, monkeypatch):  # noqa: F811
    client = await _client(ambiente.app)
    try:
        await _entra(client)
        _proprietario(monkeypatch, ESTRANEO)
        r = await client.post("/proprietario/livello", data={"csrf": "x", "funzione": "ai_voce", "livello": "vip"}, allow_redirects=False)
        assert r.status in (302, 403, 404)
        from core import livelli_funzione as lf

        assert lf.livello_di("ai_voce") == "gratuito"
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_proprietario_cambia_tetto_e_modello_dello_stesso_punto_del_comando(ambiente, owner):  # noqa: F811
    from core.ai_servizio import imposta_servizio_ai
    from tests.support.ai_finto import servizio_finto

    repo = AiRepository(lambda: ambiente.pool)
    servizio, _ = servizio_finto(repo)
    imposta_servizio_ai(servizio)
    client = await _client(ambiente.app)
    try:
        await entra_owner(client)
        csrf = await _csrf(client, "/proprietario")
        r = await client.post("/proprietario/ai-modello", data={"csrf": csrf, "tetto_token": "900"}, allow_redirects=False)
        assert r.headers["Location"].endswith("esito=salvato") and (await repo.globali(("tetto_token",))).get("tetto_token") == "900"
        r = await client.post("/proprietario/ai-modello", data={"csrf": csrf, "tetto_token": "5"}, allow_redirects=False)
        assert r.headers["Location"].endswith("esito=non_valido") and (await repo.globali(("tetto_token",))).get("tetto_token") == "900"
        r = await client.post("/proprietario/ai-modello", data={"csrf": csrf, "tetto_token": "abc"}, allow_redirects=False)
        assert r.headers["Location"].endswith("esito=non_valido")
        r = await client.post("/proprietario/ai-modello", data={"csrf": csrf, "fornitore": "non-esiste", "fascia": "alta"}, allow_redirects=False)
        assert r.headers["Location"].endswith("esito=non_valido")
        await client.post("/proprietario/ai-modello", data={"csrf": csrf, "togli_tetto": "1"}, allow_redirects=False)
        assert (await repo.globali(("tetto_token",))).get("tetto_token") in (None, "")
    finally:
        imposta_servizio_ai(None)
        await client.close()


@pytest.mark.asyncio
async def test_proprietario_musica_dagli_stessi_punti_dei_comandi(ambiente, owner):  # noqa: F811
    from core import music_owner_servizio as servizio
    from core.repositories.music_owner_repo import music_owner_repo

    client = await _client(ambiente.app)
    try:
        await entra_owner(client)
        csrf = await _csrf(client, "/proprietario")
        post = lambda **d: client.post("/proprietario/musica", data={"csrf": csrf, **d}, allow_redirects=False)  # noqa: E731
        r = await post(cosa="parola", valore="Spoiler", extra="aggiungi")
        assert r.headers["Location"].endswith("esito=salvato") and "spoiler" in await music_owner_repo.parole()
        r = await post(cosa="parola", valore="spoiler", extra="togli")
        assert "spoiler" not in await music_owner_repo.parole()
        r = await post(cosa="parola", valore="x", extra="aggiungi")
        assert r.headers["Location"].endswith("esito=non_valido")
        r = await post(cosa="paese", valore="it")
        assert r.headers["Location"].endswith("esito=salvato")
        assert (await post(cosa="paese", valore="zzzz")).headers["Location"].endswith("esito=non_valido")
        assert (await post(cosa="fonte", valore="inesistente", extra="acceso")).headers["Location"].endswith("esito=non_valido")
        assert (await post(cosa="altro", valore="x", extra="y")).headers["Location"].endswith("esito=non_valido")
        assert servizio.STATI_FONTE
    finally:
        await client.close()


# ------------------------------------------------------------ il secondo codice
@pytest.mark.asyncio
async def test_senza_il_secondo_codice_ogni_pagina_e_ogni_azione_e_chiusa(ambiente, owner):  # noqa: F811
    from core import web_panel_accesso as regole

    client = await _client(ambiente.app)
    try:
        await _entra(client)
        csrf = await _csrf(client, "/")
        rotte = [v.split(" ", 1) for v in regole._VOCI[regole.PROPRIETARIO] if not v.endswith("/codice")]
        assert len(rotte) >= 12
        for metodo, percorso in rotte:
            url = percorso.replace("{modello}", "1") + "?utente=777"
            r = await client.request(metodo, url, data={"csrf": csrf, "nome": "modulo_web", "attivo": "1"} if metodo == "POST" else None, allow_redirects=False)
            assert (r.status, r.headers.get("Location")) == (302, "/proprietario/codice"), percorso
        assert not registry.is_module_premium("modulo_web")
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_il_codice_sbagliato_non_apre_e_quello_giusto_vale_solo_in_quella_sessione(ambiente, owner):  # noqa: F811
    client = await _client(ambiente.app)
    try:
        r = await entra_owner(client, "000000")
        assert r.status == 403 and "Codice sbagliato" in await r.text()
        assert (await client.get("/proprietario", allow_redirects=False)).status == 302
        senza = await client.post("/proprietario/codice", data={"codice": CODICE}, allow_redirects=False)
        assert senza.status == 403  # senza il codice del modulo (CSRF) non si prova nemmeno
        r = await entra_owner(client)
        assert r.headers["Location"] == "/proprietario" and (await client.get("/proprietario")).status == 200
        await _entra(client)  # un accesso nuovo è una sessione nuova: si richiede
        assert (await client.get("/proprietario", allow_redirects=False)).headers["Location"] == "/proprietario/codice"
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_dopo_dieci_minuti_il_codice_si_richiede(ambiente, owner, monkeypatch):  # noqa: F811
    from types import SimpleNamespace

    from core import web_panel_server as server

    ora = {"adesso": 1000.0}
    monkeypatch.setattr(server, "time", SimpleNamespace(monotonic=lambda: ora["adesso"]))
    client = await _client(ambiente.app)
    try:
        await entra_owner(client)
        ora["adesso"] += server.SECONDI_PROPRIETARIO - 1
        assert (await client.get("/proprietario", allow_redirects=False)).status == 200
        ora["adesso"] += 2
        assert (await client.get("/proprietario", allow_redirects=False)).status == 302
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_senza_il_segreto_le_pagine_restano_chiuse(ambiente, monkeypatch):  # noqa: F811
    _proprietario(monkeypatch, ADMIN)
    monkeypatch.setattr(panel_bridge, "codice_owner_configurato", lambda: False)
    client = await _client(ambiente.app)
    try:
        await _entra(client)
        testo = await (await client.get("/proprietario")).text()
        assert "OWNER_TOTP_SECRET" in testo and 'name="codice"' not in testo
        csrf = await _csrf(client, "/")
        r = await client.post("/proprietario/codice", data={"csrf": csrf, "codice": CODICE}, allow_redirects=False)
        assert r.status == 403 and (await client.get("/proprietario", allow_redirects=False)).status == 302
    finally:
        await client.close()
