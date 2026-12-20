"""
tests/test_clip_esterna.py
==========================
D181 (#181): clip oltre il limite di Discord su una piattaforma (account della persona o del bot). Solo piattaforme con
caricamento ufficiale che restituiscono un link; tutto spento finché la piattaforma non è approvata; il file temporaneo
si toglie sempre; mai una richiesta a un indirizzo non sicuro.
"""

import glob
import os
import tempfile
from types import SimpleNamespace

import aiohttp
import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

import core.desktop_api as api
from core import clip_connettori as c
from core import clip_esterna as ce
from core.oauth_crypto import generate_key
from core.repositories.clip_repo import ClipRepository
from tests.test_clip_connettori import FintoHttp, _r
from tests.test_desktop_api import ME, _auth, mondo  # noqa: F401 - `mondo` è una fixture
from tests.test_desktop_clip_api import MP4, _temporanei
from tests.support.spia_thread import spia_to_thread

CLIP = c.ClipDaPubblicare(percorso="/tmp/x.mp4", tipo="mp4", dimensione=1000, titolo="Ace")


@pytest.fixture
def archivio(clean_db, monkeypatch):
    repo = ClipRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr(c, "clip_repo", repo)
    monkeypatch.setattr(c, "config_bot", SimpleNamespace(OAUTH_ENCRYPTION_KEY=generate_key()))
    return repo


@pytest.fixture
def acceso(monkeypatch):
    monkeypatch.setattr(c, "APPROVATE", frozenset(c.CONNETTORI))


async def test_da_spento_non_ci_sono_opzioni_e_non_si_carica(archivio):
    assert await ce.opzioni(5) == []
    with pytest.raises(c.ErroreConnettore) as e:
        await ce.carica(FintoHttp(), 5, "youtube", "mio", CLIP)
    assert e.value.codice == c.M_SPENTO


async def test_le_opzioni_sono_solo_le_piattaforme_con_link_e_gli_account_collegati(archivio, acceso):
    assert await ce.opzioni(5) == []  # niente collegato
    await c.collega(5, "youtube", {"access_token": "A"})
    await c.collega(5, "tiktok", {"access_token": "A"})  # niente link nella risposta: non si offre
    await c.collega(ce.BOT_UTENTE, "x", {"access_token": "B"})
    assert await ce.opzioni(5) == [{"piattaforma": "youtube", "chi": "mio"}, {"piattaforma": "x", "chi": "bot"}]
    assert await ce.opzioni(6) == [{"piattaforma": "x", "chi": "bot"}]  # l'account del bot c'è per tutti


async def test_carica_con_l_account_della_persona_o_del_bot_e_torna_un_link(archivio, acceso):
    await c.collega(5, "youtube", {"access_token": "MIO"})
    await c.collega(ce.BOT_UTENTE, "youtube", {"access_token": "DEL_BOT"})
    for chi, segreto in (("mio", "MIO"), ("bot", "DEL_BOT")):
        http = FintoHttp(_r(200, Location="https://up"), _r(200, {"id": "V1"}))
        assert await ce.carica(http, 5, "youtube", chi, CLIP) == "https://www.youtube.com/watch?v=V1"
        assert http.chiamate[0][2]["intestazioni"]["Authorization"] == f"Bearer {segreto}"
    with pytest.raises(c.ErroreConnettore) as e:
        await ce.carica(FintoHttp(), 6, "youtube", "mio", CLIP)  # la persona 6 non ha collegato niente
    assert e.value.codice == c.M_NON_COLLEGATO
    for storto in (("youtube", "tutti"), ("instagram", "mio"), ("tiktok", "mio"), ("boh", "mio"), ("twitch", "mio")):
        with pytest.raises(c.ErroreConnettore) as e:
            await ce.carica(FintoHttp(), 5, *storto, CLIP)
        assert e.value.codice == "piattaforma_non_valida", storto


async def test_una_risposta_senza_https_non_e_un_link(archivio, acceso, monkeypatch):
    await c.collega(5, "x", {"access_token": "A"})
    monkeypatch.setattr(c.CONNETTORI["x"], "pubblica", lambda *a, **k: _async("javascript:alert(1)"))
    with pytest.raises(c.ErroreConnettore) as e:
        await ce.carica(FintoHttp(), 5, "x", "mio", CLIP)
    assert e.value.codice == "nessun_link"


async def _async(valore):
    return valore


# ---------------------------------------------------------------- http vero verso un server locale
async def test_http_reale_manda_il_file_a_pezzi_e_rifiuta_gli_indirizzi_non_sicuri(tmp_path, monkeypatch):
    ricevuti = {}

    async def gestore(request):
        ricevuti["corpo"] = await request.read()
        ricevuti["auth"] = request.headers.get("Authorization")
        return web.json_response({"id": "OK"}, headers={"Location": "https://x.example/u"})

    file = tmp_path / "v.mp4"
    file.write_bytes(b"0123456789" * 1000)
    app = web.Application()
    app.router.add_put("/su", gestore)
    async with TestServer(app) as server:
        url = f"http://127.0.0.1:{server.port}/su"
        with pytest.raises(c.ErroreConnettore) as e:
            await ce.http_reale("PUT", url, intestazioni={}, corpo=str(file))  # locale: non ammesso
        assert e.value.codice == "indirizzo_non_sicuro" and not ricevuti
        async def si(_url):
            return True

        monkeypatch.setattr(ce, "url_e_sicuro", si)
        monkeypatch.setattr(ce, "SCHEMI_AMMESSI", ("http", "https"))  # solo per il server di prova
        monkeypatch.setattr(ce, "nuovo_resolver", aiohttp.resolver.DefaultResolver)
        nomi = spia_to_thread(monkeypatch)
        r = await ce.http_reale("PUT", url, intestazioni={"Authorization": "Bearer t"}, corpo=str(file))
    assert {"open", "close"} <= set(nomi)  # #150: il file si apre e si chiude fuori dal ciclo degli eventi
    assert r.status == 200 and r.dati == {"id": "OK"} and r.intestazioni["Location"] == "https://x.example/u"
    assert ricevuti["corpo"] == file.read_bytes() and ricevuti["auth"] == "Bearer t"


# ---------------------------------------------------------------- la rotta
def _form(video=MP4, titolo="Ace", tipo="video/mp4"):
    f = aiohttp.FormData()
    f.add_field("titolo", titolo)
    f.add_field("clip", video, filename="x.exe", content_type=tipo)
    return f


@pytest.fixture
def rotta(mondo, archivio, monkeypatch):
    monkeypatch.setattr(api, "clip_repo", archivio)
    chiamate = []

    async def finto(http, user_id, piattaforma, chi, clip):
        chiamate.append((user_id, piattaforma, chi, clip.titolo, os.path.exists(clip.percorso), clip.dimensione))
        return "https://www.youtube.com/watch?v=ZZ"

    monkeypatch.setattr(ce, "carica", finto)
    return SimpleNamespace(m=mondo, chiamate=chiamate, repo=archivio)


async def _manda(r, query="?piattaforma=youtube&chi=mio", **kw):
    return await r.m.client.post("/api/desktop/clip/esterna" + query, headers=_auth(r.m), data=_form(**kw))


async def test_la_rotta_da_spenta_dice_perche_e_non_legge_il_file(rotta):
    prima = set(_temporanei())
    r = await _manda(rotta)
    assert r.status == 409 and (await r.json())["errore"] == "piattaforma_non_disponibile"
    assert not rotta.chiamate and set(_temporanei()) == prima


async def test_la_rotta_carica_poi_toglie_il_file_e_non_archivia(rotta, acceso):
    prima = set(_temporanei())
    r = await _manda(rotta)
    assert r.status == 200 and await r.json() == {"link": "https://www.youtube.com/watch?v=ZZ"}
    assert rotta.chiamate == [(ME, "youtube", "mio", "Ace", True, len(MP4))]  # il file c'era durante l'invio
    assert set(_temporanei()) == prima
    assert await rotta.repo._pool.fetchval("SELECT count(*) FROM clip") == 0  # nessuna copia nell'archivio del bot


async def test_la_rotta_rifiuta_dati_storti_e_file_non_video(rotta, acceso):
    for query in ("", "?piattaforma=youtube", "?piattaforma=youtube&chi=tutti", "?piattaforma=twitch&chi=mio", "?piattaforma=tiktok&chi=mio"):
        r = await _manda(rotta, query)
        assert r.status == 400 and (await r.json())["errore"] == "dati_non_validi", query
    r = await _manda(rotta, video=b"MZ" + b"\x00" * 3000)
    assert r.status == 415 and not rotta.chiamate


async def test_la_rotta_ha_un_tetto_di_dimensione_e_un_solo_invio_alla_volta(rotta, acceso, monkeypatch):
    monkeypatch.setattr(ce, "MAX_BYTE_ESTERNA", 1000)
    r = await _manda(rotta)
    assert r.status == 413 and not rotta.chiamate
    monkeypatch.setattr(ce, "MAX_BYTE_ESTERNA", 10 ** 6)
    r = await _manda(rotta)
    assert r.status == 200


async def test_gli_errori_del_connettore_hanno_il_loro_codice_e_il_file_si_toglie(rotta, acceso, monkeypatch):
    async def rotto(http, user_id, piattaforma, chi, clip):
        raise c.ErroreConnettore(c.M_NON_COLLEGATO)

    monkeypatch.setattr(ce, "carica", rotto)
    prima = set(_temporanei())
    r = await _manda(rotta)
    assert r.status == 409 and (await r.json())["errore"] == c.M_NON_COLLEGATO and set(_temporanei()) == prima


async def test_i_social_dicono_anche_le_opzioni(rotta, acceso):
    await c.collega(ME, "youtube", {"access_token": "A"})
    dati = await (await rotta.m.client.get("/api/desktop/clip/social", headers=_auth(rotta.m))).json()
    assert dati["opzioni"] == [{"piattaforma": "youtube", "chi": "mio"}] and len(dati["social"]) == 6
