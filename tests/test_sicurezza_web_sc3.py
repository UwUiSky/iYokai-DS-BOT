"""
tests/test_sicurezza_web_sc3.py
===============================
Correzioni di sicurezza di pannello, API e Desktop (caccia SC3, campagna «sicurezza 10», #150).
"""
from core import desktop_staff as ds
from tests.test_desktop_staff import CANALE, G, ME, _mondo, repo  # noqa: F401 - fixture


async def test_blocca_dal_desktop_vuole_il_livello_mod(repo):
    # «Gestisci canali» nel canale ma né «Modera membri» né ruolo mod: /mod-canali lock lo rifiuta (Livello.MOD).
    m = _mondo(moderate=False, admin=False)
    for azione in ("blocca_canale", "sblocca_canale"):
        assert await ds.esegui(m.bot, ME, G, azione, {"channel_id": CANALE}) == ds.NESSUN_PERMESSO
    assert not m.canale.set_permissions.await_count


async def test_timeout_dal_desktop_vuole_il_livello_mod(repo):
    m = _mondo(moderate=False, admin=False)
    assert await ds.esegui(m.bot, ME, G, "timeout", {"target_id": 20, "minuti": 5}) == ds.NESSUN_PERMESSO
    assert not m.altro.timeout.await_count


async def test_il_ruolo_mod_basta_per_bloccare(repo, monkeypatch):
    from core import command_access
    from core.command_access import TipoRuolo

    m = _mondo(moderate=False, admin=False)
    m.io.roles = [SimpleNamespaceRuolo(5)]
    monkeypatch.setattr(command_access, "leggi_ruolo", _ruolo_mod(5))
    m.guild.get_role = lambda r: object() if r == 5 else None
    assert await ds.esegui(m.bot, ME, G, "blocca_canale", {"channel_id": CANALE}) == ds.OK
    assert TipoRuolo.MOD


def SimpleNamespaceRuolo(i):
    from types import SimpleNamespace
    return SimpleNamespace(id=i)


def _ruolo_mod(rid):
    async def _f(guild_id, tipo):
        from core.command_access import TipoRuolo
        return rid if tipo is TipoRuolo.MOD else None
    return _f


# ------------------------------------------------------------------ SC3-2, SC3-3: numeri e JSON fuori misura
import pytest  # noqa: E402

from core.json_sicuro import carica_json  # noqa: E402
from tests.test_desktop_api import _auth, mondo  # noqa: E402,F401 - fixture
from tests.test_iyokai_ac_api import ac  # noqa: E402,F401 - fixture


def test_carica_json_rifiuta_con_un_solo_errore():
    assert carica_json(b'{"a": [1, 2]}') == {"a": [1, 2]}
    for storto in (b"[" * 4000 + b"]" * 4000, b'{"a": 99999999999999999999}', b"\xff\xfe", b"{", "[" * 100000):
        with pytest.raises(ValueError):
            carica_json(storto)


async def test_stato_sessione_con_numero_enorme(ac, monkeypatch):
    from core import tornei_sessione_servizio as V
    from core.repositories.tornei_sessioni_repo import SessioniRepository

    monkeypatch.setattr(V, "sessioni", SessioniRepository(pool_provider=lambda: ac.ac_repo._pool))
    for brutto in ("99999999999999999999", "0", "-3", "1e3"):
        r = await ac.client.get(f"/api/ac/sessione-reg/stato/{brutto}", headers=_auth(ac))
        assert r.status in (400, 404), (brutto, r.status)


async def test_json_annidato_e_numeri_enormi_danno_400(mondo):
    corpo = b"[" * 4000 + b"]" * 4000  # 8000 byte: sotto MAX_CORPO
    for percorso, intest in (("/api/desktop/accoppia", {}), ("/api/desktop/traduci", _auth(mondo))):
        r = await mondo.client.post(percorso, data=corpo, headers={"Content-Type": "application/json", **intest})
        assert r.status in (400, 413, 429), (percorso, r.status)
    r = await mondo.client.post("/api/ac/consenso", data=b'{"torneo": 99999999999999999999999, "versione": "x"}',
                                headers={"Content-Type": "application/json", **_auth(mondo)})
    assert r.status in (400, 413, 404, 429), r.status


async def test_query_con_numero_enorme_non_da_500(mondo):
    for percorso in ("/api/desktop/staff/azioni?server=99999999999999999999", "/api/desktop/comandi?server=1&canale=99999999999999999999"):
        r = await mondo.client.get(percorso, headers=_auth(mondo))
        assert r.status in (400, 403, 404, 429), (percorso, r.status)


# ------------------------------------------------------------------ SC3-4: intestazioni e token non ASCII
import asyncio  # noqa: E402

from aiohttp.test_utils import TestServer  # noqa: E402

from core import patreon_logic, voto_logic, web_panel_logic as wpl  # noqa: E402
from core.confronto_sicuro import uguali  # noqa: E402


def test_uguali_non_cade_mai():
    assert uguali("abc", "abc") and not uguali("abc", "abd") and not uguali("abc", None)
    for brutto in ("\udcff\udcfe", "è" * 5, "\x00", ""):
        assert uguali("segreto", brutto) is False
        assert uguali(brutto, brutto) is True or brutto == ""


def test_csrf_e_state_non_ascii_valgono_diverso():
    for brutto in ("\udcff", "è", "٣"):
        assert wpl.csrf_valido("k" * 32, "sessione", brutto) is False
        nonce, cookie = wpl.nuovo_state("k" * 32)
        assert wpl.state_valido("k" * 32, cookie, brutto) is False
        assert wpl.state_valido("k" * 32, brutto + cookie, nonce) is False
        assert wpl.state_valido("k" * 32, cookie.rsplit(".", 1)[0] + "." + brutto, nonce) is False


def test_firme_con_byte_strani_sono_rifiutate():
    assert voto_logic.verifica("s" * 12, "\udcff\udcfe", None, b"{}") is False
    assert voto_logic.verifica("s" * 12, None, "t=1,v1=\udcff", b"{}") is False
    assert patreon_logic.firma_valida("w" * 12, b"{}", "\udcff\udcfe") is False


async def _manda(porta, percorso, intestazione):
    r, w = await asyncio.open_connection("127.0.0.1", porta)
    w.write(b"POST " + percorso + b" HTTP/1.1\r\nHost: x\r\nContent-Length: 2\r\n" + intestazione + b"\r\nConnection: close\r\n\r\n{}")
    await w.drain()
    dati = await r.read()
    w.close()
    return int(dati.split(b"\r\n", 1)[0].split()[1])


async def test_voto_e_patreon_con_intestazione_non_utf8_danno_401_e_contano(monkeypatch):
    from core import patreon_server, voto_server
    from core.webhook_rate_tracker import WebhookRateTracker

    nuovo = WebhookRateTracker()
    monkeypatch.setattr(voto_server, "webhook_rate_tracker", nuovo)
    monkeypatch.setattr(patreon_server, "webhook_rate_tracker", nuovo)

    app = voto_server.build_app(segreto="s" * 32, registra=lambda *a: None)
    s = TestServer(app)
    await s.start_server()
    try:
        stati = [await _manda(s.port, b"/voto", b"Authorization: \xff\xfe") for _ in range(voto_server.MAX_TENTATIVI_SBAGLIATI + 2)]
        assert stati[0] == 401 and stati[-1] == 429, stati  # il contatore dei tentativi sale anche così
    finally:
        await s.close()
    app = patreon_server.build_app(client_id="c", client_secret="s" * 10, webhook_secret="w" * 10, applica_evento=None, completa_collegamento=None)
    s = TestServer(app)
    await s.start_server()
    try:
        stati = [await _manda(s.port, b"/patreon/webhook", b"X-Patreon-Signature: \xff\xfe") for _ in range(patreon_server.MAX_TENTATIVI_SBAGLIATI + 2)]
        assert stati[0] == 401 and stati[-1] == 429, stati
    finally:
        await s.close()


def test_didit_con_firma_non_ascii_e_rifiutata():
    from core.verifica_eta_didit import DiditFornitore

    f = DiditFornitore.__new__(DiditFornitore)
    f._segreto = "s" * 16
    import time
    for brutto in ("\udcff\udcfe", "è" * 64):
        assert f.firma_valida(b"{}", {"X-Timestamp": str(int(time.time())), "X-Signature": brutto}) is False
