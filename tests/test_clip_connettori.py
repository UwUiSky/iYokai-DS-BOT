"""
tests/test_clip_connettori.py
=============================
Clip, invio ai social (CL2, D159): ogni adattatore ha stato e motivo; tutti spenti; nessuna richiesta parte da spento;
con l'adattatore acceso (solo nel test) le richieste hanno la forma della documentazione, con risposte finte. I token si
salvano cifrati e legati a persona e piattaforma.
"""

import json
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest

from core import clip_connettori as c
from core.oauth_crypto import generate_key
from core.repositories.clip_repo import ClipRepository

CLIP = c.ClipDaPubblicare(percorso="/tmp/x.mp4", tipo="mp4", dimensione=1000, titolo="Ace", video_url="https://pub.example/x.mp4")
TOKEN = {"access_token": "AT", "user_id": "u1"}


class FintoHttp:
    def __init__(self, *risposte):
        self.risposte = list(risposte)
        self.chiamate = []

    async def __call__(self, metodo, url, **kw):
        self.chiamate.append((metodo, url, kw))
        return self.risposte.pop(0) if self.risposte else c.Risposta(500, {}, {})


def _r(status=200, dati=None, **intestazioni):
    return c.Risposta(status, dati or {}, intestazioni)


@pytest.fixture
def acceso(monkeypatch):
    monkeypatch.setattr(c, "APPROVATE", frozenset(c.CONNETTORI))


def test_tutti_gli_stati_hanno_un_motivo_e_nessuno_e_acceso():
    stati = {n: x.stato() for n, x in c.CONNETTORI.items()}
    assert set(stati) == {"youtube", "instagram", "tiktok", "x", "twitch", "kick"}
    assert {n for n, s in stati.items() if s.stato == c.IN_ATTESA} == {"youtube", "instagram", "tiktok", "x"}
    assert {n for n, s in stati.items() if s.stato == c.NON_POSSIBILE} == {"twitch", "kick"}
    assert all(s.motivo for s in stati.values()) and not any(s.stato == c.DISPONIBILE for s in stati.values())
    assert c.APPROVATE == frozenset()


@pytest.mark.parametrize("nome", ["youtube", "instagram", "tiktok", "x", "twitch", "kick"])
async def test_da_spento_non_parte_nessuna_richiesta(nome):
    http = FintoHttp()
    with pytest.raises(c.ErroreConnettore):
        await c.CONNETTORI[nome].pubblica(http, TOKEN, CLIP)
    assert http.chiamate == []


async def test_twitch_e_kick_non_possibili_nemmeno_se_approvati(monkeypatch):
    monkeypatch.setattr(c, "APPROVATE", frozenset(c.CONNETTORI))
    for nome in ("twitch", "kick"):
        assert c.CONNETTORI[nome].stato().stato == c.NON_POSSIBILE
        with pytest.raises(c.ErroreConnettore):
            await c.CONNETTORI[nome].pubblica(FintoHttp(), TOKEN, CLIP)


def test_indirizzi_di_collegamento_con_i_parametri_giusti():
    y = parse_qs(urlsplit(c.CONNETTORI["youtube"].url_autorizzazione("CID", "https://r/cb", "ST")).query)
    assert y["scope"] == ["https://www.googleapis.com/auth/youtube.upload"] and y["access_type"] == ["offline"] and y["state"] == ["ST"]
    t = parse_qs(urlsplit(c.CONNETTORI["tiktok"].url_autorizzazione("CK", "https://r/cb", "ST")).query)
    assert t["client_key"] == ["CK"] and t["scope"] == ["video.publish"]
    x = parse_qs(urlsplit(c.CONNETTORI["x"].url_autorizzazione("CID", "https://r/cb", "ST", "verificatore")).query)
    assert x["code_challenge_method"] == ["S256"] and "verificatore" not in x["code_challenge"][0]
    i = parse_qs(urlsplit(c.CONNETTORI["instagram"].url_autorizzazione("CID", "https://r/cb", "ST")).query)
    assert "instagram_business_content_publish" in i["scope"][0]
    assert c.CONNETTORI["twitch"].url_autorizzazione("a", "b", "c") is None


async def test_youtube_avvio_ripresa_e_privato_di_base(acceso):
    http = FintoHttp(_r(200, Location="https://up/session"), _r(200, {"id": "VID"}))
    link = await c.CONNETTORI["youtube"].pubblica(http, TOKEN, CLIP)
    assert link == "https://www.youtube.com/watch?v=VID"
    (m1, u1, k1), (m2, u2, k2) = http.chiamate
    assert (m1, m2, u2) == ("POST", "PUT", "https://up/session") and u1.startswith("https://youtube.googleapis.com/upload/youtube/v3/videos")
    assert k1["json"]["status"]["privacyStatus"] == "private" and k1["intestazioni"]["Authorization"] == "Bearer AT"
    assert k1["intestazioni"]["X-Upload-Content-Length"] == "1000" and k2["corpo"] == "/tmp/x.mp4"


async def test_youtube_errori(acceso):
    with pytest.raises(c.ErroreConnettore) as e:
        await c.CONNETTORI["youtube"].pubblica(FintoHttp(_r(403)), TOKEN, CLIP)
    assert e.value.codice == "avvio_fallito"
    with pytest.raises(c.ErroreConnettore) as e:
        await c.CONNETTORI["youtube"].pubblica(FintoHttp(_r(200, Location="https://up"), _r(500)), TOKEN, CLIP)
    assert e.value.codice == "caricamento_fallito"


async def test_instagram_serve_un_video_pubblico_https(acceso):
    senza = c.ClipDaPubblicare("/tmp/x.mp4", "mp4", 10, "t")
    http = FintoHttp()
    with pytest.raises(c.ErroreConnettore) as e:
        await c.CONNETTORI["instagram"].pubblica(http, TOKEN, senza)
    assert e.value.codice == c.M_VIDEO_PUBBLICO and http.chiamate == []
    http = FintoHttp(_r(200, {"id": "CONT"}), _r(200, {"id": "MEDIA"}))
    assert await c.CONNETTORI["instagram"].pubblica(http, TOKEN, CLIP) == "MEDIA"
    assert http.chiamate[0][2]["dati"]["media_type"] == "REELS" and http.chiamate[1][2]["dati"]["creation_id"] == "CONT"
    assert http.chiamate[1][1].endswith("/u1/media_publish")


async def test_tiktok_privato_di_base_e_carica_sull_indirizzo_dato(acceso):
    http = FintoHttp(_r(200, {"data": {"upload_url": "https://tt/up", "publish_id": "P1"}}), _r(201))
    assert await c.CONNETTORI["tiktok"].pubblica(http, TOKEN, CLIP) == "P1"
    init = http.chiamate[0][2]["json"]
    assert init["post_info"]["privacy_level"] == "SELF_ONLY" and init["source_info"]["source"] == "FILE_UPLOAD"
    assert init["source_info"]["video_size"] == 1000 and init["source_info"]["total_chunk_count"] == 1
    assert http.chiamate[1][:2] == ("PUT", "https://tt/up") and http.chiamate[1][2]["intestazioni"]["Content-Range"] == "bytes 0-999/1000"


async def test_x_media_a_passi_poi_il_post(acceso):
    http = FintoHttp(_r(200, {"data": {"id": "M1"}}), _r(204), _r(200), _r(201, {"data": {"id": "T1"}}))
    assert await c.CONNETTORI["x"].pubblica(http, TOKEN, CLIP) == "https://x.com/i/status/T1"
    assert [u.rsplit("/", 1)[1] for _, u, _ in http.chiamate] == ["initialize", "append", "finalize", "tweets"]
    assert http.chiamate[0][2]["json"]["total_bytes"] == 1000 and http.chiamate[3][2]["json"]["media"] == {"media_ids": ["M1"]}


async def test_scambio_del_codice(acceso):
    http = FintoHttp(_r(200, {"access_token": "A", "refresh_token": "R", "expires_in": 3600, "extra": "no"}))
    assert await c.CONNETTORI["youtube"].scambia_codice(http, "COD", "https://r", "id", "sec") == {"access_token": "A", "refresh_token": "R", "expires_in": 3600}
    with pytest.raises(c.ErroreConnettore):
        await c.CONNETTORI["tiktok"].scambia_codice(FintoHttp(_r(400)), "x", "https://r", "id", "sec")


# ---- token cifrati
@pytest.fixture
def archivio(clean_db, monkeypatch):
    repo = ClipRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr(c, "clip_repo", repo)
    monkeypatch.setattr(c, "config_bot", SimpleNamespace(OAUTH_ENCRYPTION_KEY=generate_key()))
    return repo


async def test_il_token_si_salva_cifrato_e_legato_alla_persona(archivio, acceso):
    await c.collega(5, "youtube", {"access_token": "SEGRETO"})
    grezzo = await archivio.token_connettore(5, "youtube")
    assert "SEGRETO" not in grezzo and grezzo.startswith("v2.")
    assert await c.token_di(5, "youtube") == {"access_token": "SEGRETO"}
    await archivio._pool.execute("UPDATE clip_connettori SET user_id = 6")  # copiato su un'altra persona
    with pytest.raises(Exception):
        await c.token_di(6, "youtube")


async def test_senza_chiave_o_da_spento_non_si_salva_nulla(archivio, monkeypatch):
    with pytest.raises(c.ErroreConnettore):
        await c.collega(5, "youtube", {"access_token": "x"})  # spento
    monkeypatch.setattr(c, "APPROVATE", frozenset({"youtube"}))
    monkeypatch.setattr(c, "config_bot", SimpleNamespace(OAUTH_ENCRYPTION_KEY=""))
    with pytest.raises(c.ErroreConnettore) as e:
        await c.collega(5, "youtube", {"access_token": "x"})
    assert e.value.codice == "senza_chiave" and await archivio.token_connettore(5, "youtube") is None
    with pytest.raises(c.ErroreConnettore):
        await c.collega(5, "twitch", {"access_token": "x"})


async def test_pubblica_serve_il_collegamento_e_lo_stato(archivio, acceso):
    with pytest.raises(c.ErroreConnettore) as e:
        await c.pubblica(FintoHttp(), 5, "youtube", CLIP)
    assert e.value.codice == c.M_NON_COLLEGATO
    await c.collega(5, "youtube", TOKEN)
    http = FintoHttp(_r(200, Location="https://up"), _r(200, {"id": "V"}))
    assert (await c.pubblica(http, 5, "youtube", CLIP)).endswith("V")
    assert await c.elenco(5) == [
        {"piattaforma": n, "stato": x.stato().stato, "motivo": x.stato().motivo, "collegato": n == "youtube"} for n, x in c.CONNETTORI.items()
    ]
    assert await c.scollega(5, "youtube") and not await c.scollega(5, "youtube")
    with pytest.raises(c.ErroreConnettore):
        await c.pubblica(FintoHttp(), 5, "inventata", CLIP)
