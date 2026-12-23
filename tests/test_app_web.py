"""
tests/test_app_web.py
=====================
L'app web (D230): cifratura e firma delle notifiche (esempio dell'RFC 8291), indirizzi ammessi, invio a un servizio vero in locale,
pagine `/app`, dispositivi legati alla persona e alla sessione.
Funzioni coperte: SPEC D.21
"""

from __future__ import annotations

import asyncio
import base64
import json
import re
from types import SimpleNamespace

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

import core.database as database_module
from core import desktop_eventi, web_push
from core import web_push_logic as logica
from core.repositories.desktop_repo import DesktopRepository, desktop_repo
from core.repositories.tornei_repo import tornei_repo
from core.repositories.web_push_repo import MAX_ISCRIZIONI, web_push_repo
from tests.test_web_panel_server import ADMIN, GUILD, _client, _csrf, _entra, ambiente  # noqa: F401

APPLE = "https://web.push.apple.com/QOabc"
SEGRETO = "s" * 40


def _telefono():
    chiave = ec.generate_private_key(ec.SECP256R1())
    return chiave, logica.b64(logica.punto_pubblico(chiave)), logica.b64(b"0123456789abcdef")


def _privata(testo: str):
    return ec.derive_private_key(int.from_bytes(base64.urlsafe_b64decode(testo + "="), "big"), ec.SECP256R1())


def _decifra(corpo: bytes, chiave, segreto: bytes) -> bytes:
    """Quello che fa il telefono."""
    sale, lunga = corpo[:16], corpo[20]
    suo = corpo[21:21 + lunga]
    comune = chiave.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), suo))
    base = HKDF(hashes.SHA256(), 32, segreto, b"WebPush: info\0" + logica.punto_pubblico(chiave) + suo).derive(comune)
    k = HKDF(hashes.SHA256(), 16, sale, b"Content-Encoding: aes128gcm\0").derive(base)
    n = HKDF(hashes.SHA256(), 12, sale, b"Content-Encoding: nonce\0").derive(base)
    chiaro = AESGCM(k).decrypt(n, corpo[21 + lunga:], None)
    assert chiaro.endswith(b"\x02")
    return chiaro[:-1]


@pytest.fixture
def acceso(monkeypatch):
    monkeypatch.setattr(web_push, "config", SimpleNamespace(WEB_PANEL_SECRET_KEY=SEGRETO, WEB_PANEL_PUBLIC_URL="https://pannello.test"))


# ------------------------------------------------------------ regole
def test_la_cifratura_e_quella_dell_esempio_dello_standard():
    corpo = logica.cifra(
        b"When I grow up, I want to be a watermelon",
        "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4", "BTBZMqHH6r4Tts7J_aSIgg",
        sale=logica.da_b64("DGv6ra1nlYgDCS1FRnbzlw", 16), effimera=_privata("yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw"),
    )
    assert logica.b64(corpo) == (
        "DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A_"
        "yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN"
    )


@pytest.mark.parametrize("indirizzo", [
    "http://web.push.apple.com/x", "https://127.0.0.1/x", "https://apple.com/x", "https://push.apple.com.cattivo.it/x",
    "https://cattivopush.apple.com/x", "https://web.push.apple.com:8443/x", "https://web.push.apple.com@cattivo.it/x",
    "https://cattivo.it/web.push.apple.com", "https://cattivo.it\\@web.push.apple.com/x", "https://web.push.apple.com/\nx",
    "https://web.push.apple.com/" + "a" * 1000, "", None, 5, "https://[::1", "file:///etc/passwd",
])
def test_si_scrive_solo_ai_servizi_conosciuti(indirizzo):
    assert not logica.indirizzo_valido(indirizzo)


def test_gli_indirizzi_veri_vanno_bene():
    for buono in (APPLE, "https://fcm.googleapis.com/fcm/send/x:y", "https://updates.push.services.mozilla.com/wpush/v2/x",
                  "https://wns2-am3p.notify.windows.com/w/?token=x"):
        assert logica.indirizzo_valido(buono)


def test_una_iscrizione_con_chiavi_storte_si_rifiuta():
    _, chiave, segreto = _telefono()
    assert logica.iscrizione_valida(APPLE, chiave, segreto)
    fuori_curva = logica.b64(b"\x04" + b"\x01" * 64)
    for c, s in ((fuori_curva, segreto), (chiave[:-4], segreto), (chiave, "abc"), (None, segreto), (chiave, "€" * 22), ("", "")):
        assert not logica.iscrizione_valida(APPLE, c, s)


def test_la_firma_si_verifica_con_la_chiave_data_al_telefono():
    chiave = logica.chiave_del_bot(SEGRETO)
    assert logica.punto_pubblico(chiave) == logica.punto_pubblico(logica.chiave_del_bot(SEGRETO))
    assert logica.punto_pubblico(chiave) != logica.punto_pubblico(logica.chiave_del_bot("t" * 40))
    testo = logica.intestazione_firma(chiave, APPLE, "https://pannello.test", adesso=1000)
    gettone, pubblica = re.fullmatch(r"vapid t=(\S+), k=(\S+)", testo).groups()
    assert pubblica == logica.b64(logica.punto_pubblico(chiave))
    testa, corpo, firma = gettone.split(".")
    grezza = base64.urlsafe_b64decode(firma + "==")
    chiave.public_key().verify(
        encode_dss_signature(int.from_bytes(grezza[:32], "big"), int.from_bytes(grezza[32:], "big")),
        f"{testa}.{corpo}".encode(), ec.ECDSA(hashes.SHA256()),
    )
    dati = json.loads(base64.urlsafe_b64decode(corpo + "=="))
    assert dati == {"aud": "https://web.push.apple.com", "exp": 1000 + logica.DURATA_FIRMA, "sub": "https://pannello.test"}


def test_il_testo_della_notifica_e_corto_e_pulito():
    dati = json.loads(logica.messaggio("A" * 80, "generale", "ciao\x00\x1b[31m\u202e" + "x" * 300))
    assert len(dati["titolo"]) == logica.MAX_TITOLO and len(dati["testo"]) == logica.MAX_TESTO
    assert dati["testo"].startswith("ciao[31mx")
    assert json.loads(logica.messaggio(None, None, None)) == {"titolo": "iYokai", "testo": ""}
    assert len(logica.messaggio("😀" * 60, "😀" * 60, "😀" * 200)) < 4096 - 103


# ------------------------------------------------------------ invio
@pytest.fixture
async def servizio(monkeypatch, acceso, clean_db):
    """Un servizio di notifiche vero, in locale: tiene ciò che arriva e risponde come gli si dice."""
    monkeypatch.setattr(database_module.db, "_pool", clean_db)
    arrivate, stati = [], {}

    async def ricevi(request):
        arrivate.append((request.path, dict(request.headers), await request.read()))
        return web.Response(status=stati.get(request.path, 201), headers={"Location": "/altrove"})

    app = web.Application()
    app.router.add_post("/{nome}", ricevi)
    server = TestServer(app)
    await server.start_server()
    monkeypatch.setattr(logica, "indirizzo_valido", lambda i: str(i).startswith(str(server.make_url("/"))))
    yield server, arrivate, stati
    await server.close()


async def _finito():
    for _ in range(100):
        if not web_push._in_corso:
            return
        await asyncio.sleep(0.02)
    raise AssertionError("invio mai finito")


async def test_un_avviso_arriva_cifrato_a_ogni_dispositivo_della_persona(servizio):
    server, arrivate, _ = servizio
    chiave, pubblica, segreto = _telefono()
    for nome, chi in (("a", 5), ("b", 5), ("altro", 6)):
        await web_push_repo.salva(chi, str(server.make_url(f"/{nome}")), pubblica, segreto, "sess")
    assert await desktop_eventi.avvisa_utente(5, "promemoria", "bevi l'acqua")  # basta l'app web, senza programma collegato
    await _finito()
    assert sorted(p for p, _, _ in arrivate) == ["/a", "/b"]
    _, testate, corpo = arrivate[0]
    assert testate["Content-Encoding"] == "aes128gcm" and testate["TTL"] == "86400" and testate["Authorization"].startswith("vapid t=")
    assert b"acqua" not in corpo
    assert json.loads(_decifra(corpo, chiave, b"0123456789abcdef")) == {"titolo": "iYokai", "testo": "bevi l'acqua"}
    assert await desktop_repo.ultimo_evento_id(5)  # e resta nella pagina «Avvisi»


async def test_un_dispositivo_sparito_si_toglie_e_un_guasto_no(servizio):
    server, arrivate, stati = servizio
    _, pubblica, segreto = _telefono()
    stati.update({"/sparito": 410, "/guasto": 500, "/rimando": 302})
    for nome in ("sparito", "guasto", "rimando"):
        await web_push_repo.salva(5, str(server.make_url(f"/{nome}")), pubblica, segreto, "sess")
    assert web_push.manda(5, testo="x")
    await _finito()
    assert len(arrivate) == 3  # il rimando non si segue
    assert {r["indirizzo"].rsplit("/", 1)[1] for r in await web_push_repo.della_persona(5)} == {"guasto", "rimando"}


async def test_senza_https_o_con_troppi_invii_non_si_manda(servizio, monkeypatch):
    monkeypatch.setattr(web_push, "_in_corso", {object() for _ in range(web_push.MAX_IN_CORSO)})
    assert not web_push.manda(5, testo="x")
    monkeypatch.setattr(web_push, "_in_corso", set())
    monkeypatch.setattr(web_push.config, "WEB_PANEL_PUBLIC_URL", "http://pannello.test")
    assert not web_push.manda(5, testo="x")


# ------------------------------------------------------------ dispositivi
async def test_tetto_dispositivi_e_passaggio_a_un_altra_persona(clean_db, monkeypatch):
    monkeypatch.setattr(database_module.db, "_pool", clean_db)
    repo = DesktopRepository(pool_provider=lambda: clean_db)
    for n in range(MAX_ISCRIZIONI + 2):
        await web_push_repo.salva(5, f"{APPLE}{n}", "c", "s", "sess")
        await clean_db.execute("UPDATE app_web_iscrizioni SET vista_il = vista_il - interval '1 minute'")
    rimasti = {r["indirizzo"] for r in await web_push_repo.della_persona(5)}
    assert len(rimasti) == MAX_ISCRIZIONI and f"{APPLE}0" not in rimasti
    ultimo = f"{APPLE}{MAX_ISCRIZIONI + 1}"
    await web_push_repo.salva(6, ultimo, "c", "s", "sess")  # sullo stesso telefono entra un'altra persona
    assert ultimo not in {r["indirizzo"] for r in await web_push_repo.della_persona(5)}
    assert await repo.riceve_avvisi(6) and await repo.tutti_i_collegati() == {5, 6}
    await repo.imposta_menzioni(6, True)
    assert await repo.utenti_con_avvisi() == {6: []}
    await clean_db.execute("UPDATE app_web_iscrizioni SET vista_il = now() - interval '91 days'")
    assert not await repo.riceve_avvisi(6) and await web_push_repo.della_persona(6) == [] and await repo.utenti_con_avvisi() == {}


# ------------------------------------------------------------ pagine
async def test_manifesto_script_e_icone_sono_pubblici(ambiente):  # noqa: F811
    client = await _client(ambiente.app)
    try:
        r = await client.get("/manifest.webmanifest")
        dati = json.loads(await r.text())
        assert r.content_type == "application/manifest+json" and dati["start_url"] == "/app" and dati["display"] == "standalone"
        for icona in dati["icons"]:
            i = await client.get(icona["src"])
            assert i.status == 200 and i.content_type == "image/png"
        sw = await client.get("/sw.js")
        assert sw.content_type == "text/javascript" and sw.headers["Cache-Control"] == "no-cache"
        pagina = await client.get("/app")
        testo = await pagina.text()
        assert 'rel="manifest"' in testo and "apple-touch-icon" in testo and "Safari" in testo and "/accedi?da=app" in testo
        assert "manifest-src 'self'" in pagina.headers["Content-Security-Policy"] and "script-src" not in pagina.headers["Content-Security-Policy"]
    finally:
        await client.close()


async def test_chi_entra_dall_app_torna_nell_app(ambiente):  # noqa: F811
    from urllib.parse import parse_qs, urlparse

    client = await _client(ambiente.app)
    try:
        for percorso in ("/app/avvisi", "/app/clip", "/app/tornei"):
            assert (await client.get(percorso, allow_redirects=False)).headers["Location"] == "/accedi?da=app"
        r = await client.get("/accedi?da=app", allow_redirects=False)
        state = parse_qs(urlparse(r.headers["Location"]).query)["state"][0]
        assert (await client.get(f"/callback?code=abc&state={state}", allow_redirects=False)).headers["Location"] == "/app"
        assert (await _entra(client)).headers["Location"] == "/"
    finally:
        await client.close()


async def test_avvisi_mostra_i_miei_e_mai_quelli_che_non_posso_piu_vedere(ambiente, acceso):  # noqa: F811
    await desktop_repo.aggiungi_evento(ADMIN, "promemoria", testo="<b>bevi</b>")
    await desktop_repo.aggiungi_evento(ADMIN, "menzione", guild_id=GUILD + 9, channel_id=7, message_id=70, testo="segreto")
    await desktop_repo.aggiungi_evento(77, "promemoria", testo="di un altro")
    client = await _client(ambiente.app)
    try:
        await _entra(client)
        r = await client.get("/app/avvisi")
        testo = await r.text()
        assert "&lt;b&gt;bevi" in testo and "segreto" not in testo and "di un altro" not in testo
        assert "script-src 'self'; connect-src 'self'" in r.headers["Content-Security-Policy"]
        assert f'data-chiave="{web_push.chiave_pubblica()}"' in testo
        csrf = await _csrf(client, "/app/avvisi")
        r = await client.post("/app/avvisi/menzioni", data={"csrf": csrf, "acceso": "1"}, allow_redirects=False)
        assert r.status == 302 and (await desktop_repo.preferenze(ADMIN)).menzioni
        assert (await client.post("/app/avvisi/menzioni", data={"acceso": "0"})).status == 403
        assert (await desktop_repo.preferenze(ADMIN)).menzioni
    finally:
        await client.close()


async def test_un_dispositivo_si_iscrive_si_toglie_e_sparisce_con_esci(ambiente, acceso):  # noqa: F811
    _, chiave, segreto = _telefono()
    client = await _client(ambiente.app)
    try:
        await _entra(client)
        csrf = await _csrf(client, "/app/avvisi")
        buono = {"csrf": csrf, "azione": "salva", "indirizzo": APPLE, "chiave": chiave, "segreto": segreto}
        for storto in ({"csrf": "x"}, {"indirizzo": "https://127.0.0.1/x"}, {"chiave": "AAAA"}, {"segreto": ""}):
            assert (await client.post("/app/notifiche", data={**buono, **storto})).status in (400, 403)
        assert await web_push_repo.della_persona(ADMIN) == []
        assert (await client.post("/app/notifiche", data=buono)).status == 204
        assert (await client.post("/app/notifiche", data=buono)).status == 204  # si rinnova, non si raddoppia
        assert len(await web_push_repo.della_persona(ADMIN)) == 1
        await web_push_repo.togli(77, APPLE)  # un'altra persona non può toglierlo
        assert len(await web_push_repo.della_persona(ADMIN)) == 1
        assert (await client.post("/app/notifiche", data={"csrf": csrf, "azione": "togli", "indirizzo": APPLE})).status == 204
        assert await web_push_repo.della_persona(ADMIN) == []
        await client.post("/app/notifiche", data=buono)
        await client.post("/esci", data={"csrf": csrf}, allow_redirects=False)
        assert await web_push_repo.della_persona(ADMIN) == []
    finally:
        await client.close()


async def test_tornei_con_codice_consenso_e_classifica(ambiente):  # noqa: F811
    from core import iyokai_ac_servizio as servizio

    torneo = await servizio.crea_torneo(GUILD, 1, "Coppa <i>", "Scacchi", "Regole", None)
    await servizio.imposta_stato(torneo["id"], GUILD, "aperto")
    codice = await servizio.crea_codice(torneo["id"], GUILD, 1, 24)
    client = await _client(ambiente.app)
    try:
        await _entra(client)
        classifica = f"/app/tornei/{torneo['id']}/classifica"
        assert (await client.get(classifica)).status == 404  # chi non è iscritto non sa nemmeno che c'è
        csrf = await _csrf(client, "/app/tornei")
        r = await client.post("/app/tornei/codice", data={"csrf": csrf, "codice": "SBAGLIATO"}, allow_redirects=False)
        assert r.headers["Location"].endswith("esito=ac_codice_non_valido")
        r = await client.post("/app/tornei/codice", data={"csrf": csrf, "codice": codice}, allow_redirects=False)
        assert r.headers["Location"].endswith("esito=iscritto")
        testo = await (await client.get("/app/tornei")).text()
        assert "Coppa &lt;i&gt;" in testo and "ac_raccolta_" not in testo
        versione = re.search(r'name="versione" value="([^"]*)"', testo).group(1)
        strada = f"/app/tornei/{torneo['id']}/consenso"
        r = await client.post(strada, data={"csrf": csrf, "azione": "accetta", "versione": "vecchia"}, allow_redirects=False)
        assert r.headers["Location"].endswith("esito=ac_informativa_cambiata")
        r = await client.post(strada, data={"csrf": csrf, "azione": "accetta", "versione": versione}, allow_redirects=False)
        riga = await tornei_repo.torneo(torneo["id"])
        assert r.headers["Location"].endswith("esito=consenso") and (await servizio.stato_consenso(ADMIN, riga))["stato"] == "valido"
        assert (await servizio.stato_consenso(ADMIN, riga, "anticheat"))["stato"] == "da_dare"  # mai i moduli del PC
        r = await client.post(strada, data={"csrf": csrf, "azione": "revoca"}, allow_redirects=False)
        assert (await servizio.stato_consenso(ADMIN, riga))["stato"] == "da_dare"
        assert (await client.get(classifica)).status == 200
    finally:
        await client.close()


async def test_le_clip_sono_solo_le_mie(ambiente):  # noqa: F811
    client = await _client(ambiente.app)
    try:
        await _entra(client)
        assert "Non hai ancora clip" in await (await client.get("/app/clip")).text()
    finally:
        await client.close()
