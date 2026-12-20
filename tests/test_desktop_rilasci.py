"""
tests/test_desktop_rilasci.py
=============================
AG voci 1, 2 e 4 lato servizio (#108, D163): rilasci ospitati, manifesto firmato Ed25519 (firma vera: buona, alterata, di un'altra
chiave), download con Range, percorsi strani rifiutati, 426 e 403 delle versioni, licenza (limite dispositivi, revoca, blacklist)
e gli strumenti dell'owner (`firma_rilascio.py`, `ospita_ffmpeg.py`).
"""

import base64
import importlib.util
import json
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiohttp.test_utils import TestClient, TestServer

import core.desktop_api as api
import core.desktop_staff as staff
from core import desktop_licenze as licenze
from core import desktop_logic as dl
from core import hub_streamer_servizio as hub_streamer
from core import rilasci
from core.repositories.desktop_repo import DesktopRepository
from core.repositories.hub_streamer_repo import HubStreamerRepository
from core.web_panel_server import build_app
from tests.support import desktop_aiuti as _aiuti
from tests.test_desktop_api import ME, _guild

RADICE = Path(__file__).resolve().parent.parent


def _carica(nome):
    spec = importlib.util.spec_from_file_location(nome, RADICE / "scripts" / f"{nome}.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


firma_rilascio = _carica("firma_rilascio")
ospita_ffmpeg = _carica("ospita_ffmpeg")


def _chiavi(tmp_path, nome="chiave"):
    firma_rilascio.cmd_genera(SimpleNamespace(privata=str(tmp_path / nome), scrivi_pubblica=None))
    privata = firma_rilascio.carica_privata(str(tmp_path / nome))
    return privata, firma_rilascio.pubblica_di(privata)


def _pubblica(tmp_path, privata, versione="0.2.0", canale="stabile", minima=None, contenuto=b"MZ installatore " * 100, authenticode=False):
    """Una build finta, il suo rilascio firmato e la cartella dei rilasci pronta (come la copierebbe l'owner)."""
    dist = tmp_path / f"dist-{versione}"
    dist.mkdir(exist_ok=True)
    (dist / "iYokaiDesktop.exe").write_bytes(b"exe " + versione.encode())
    (dist / "ffmpeg").mkdir(exist_ok=True)
    (dist / "ffmpeg" / "ffmpeg.exe").write_bytes(b"ff")
    installati = firma_rilascio.elenco_installati(dist)
    integrita = {"versione": versione, "build": firma_rilascio.build_id(installati), "installati": installati}
    firma_rilascio.scrivi_firmato(dist, "integrita", integrita, privata)
    setup = tmp_path / f"setup-{versione}.exe"
    setup.write_bytes(contenuto + versione.encode())
    radice = tmp_path / "rilasci"
    firma_rilascio.cmd_rilascio(SimpleNamespace(
        versione=versione, canale=canale, minima=minima, installatore=str(setup), integrita=str(dist / "integrita.json"),
        uscita=str(radice), nota=["it=Novità", "en-US=News"], privata=None, authenticode=authenticode,
    ))
    return radice, integrita


@pytest.fixture
def privata(tmp_path, monkeypatch):
    p, pubblica = _chiavi(tmp_path)
    monkeypatch.setenv("IYOKAI_CHIAVE_PRIVATA", base64.b64encode(p.private_bytes_raw()).decode())
    return SimpleNamespace(sign=p.sign, pubblica=pubblica)


# ---------------------------------------------------------------- firma
def test_firma_buona_alterata_e_di_un_altra_chiave(tmp_path, privata):
    radice, _ = _pubblica(tmp_path, privata)
    chiave = rilasci.chiave_da_testo(privata.pubblica)
    stato = rilasci.leggi_stato(radice, chiave)
    assert stato.correnti["stabile"].manifesto["versione"] == "0.2.0"
    alterato = json.loads((radice / "stabile" / "manifesto.json").read_text())
    alterato["minima"] = "0.1.0"
    alterato["versione"] = "9.9.9"
    assert not rilasci.firma_valida(alterato, stato.correnti["stabile"].firma, chiave)
    (radice / "stabile" / "manifesto.json").write_bytes(rilasci.canonico(alterato))
    assert rilasci.leggi_stato(radice, chiave).correnti == {}  # il bot non serve un manifesto con la firma sbagliata
    _, altra = _chiavi(tmp_path, "altra")
    assert rilasci.leggi_stato(radice, rilasci.chiave_da_testo(altra)).correnti == {}
    assert rilasci.leggi_stato(radice, None).correnti == {}  # senza chiave non si fida di niente


def test_le_tre_forme_canoniche_sono_uguali():
    dati = {"b": [1, "è"], "a": {"z": 1, "y": "ü"}}
    assert rilasci.canonico(dati) == firma_rilascio.canonico(dati)


def test_la_chiave_privata_non_va_in_un_repository(tmp_path):
    (tmp_path / ".git").mkdir()
    with pytest.raises(SystemExit):
        firma_rilascio.cmd_genera(SimpleNamespace(privata=str(tmp_path / "k"), scrivi_pubblica=None))
    assert not (tmp_path / "k").exists()


def test_la_chiave_privata_ha_permessi_solo_del_proprietario_e_non_si_sovrascrive(tmp_path):
    _chiavi(tmp_path)
    assert (tmp_path / "chiave").stat().st_mode & 0o077 == 0
    with pytest.raises(SystemExit):
        firma_rilascio.cmd_genera(SimpleNamespace(privata=str(tmp_path / "chiave"), scrivi_pubblica=None))


@pytest.mark.parametrize("modifica", [
    lambda m: m.update(minima="9.0.0"), lambda m: m.update(canale="x"), lambda m: m.update(build="abc"),
    lambda m: m["file"][0].update(percorso="desktop/../x/iyokai-desktop-setup.exe"), lambda m: m["file"][0].update(sha256="g" * 64),
    lambda m: m["file"][0].update(dimensione=0), lambda m: m.update(file=[]), lambda m: m["installati"].update({"../x": "a" * 64}),
    lambda m: m["note"].update({"it": "x" * 601}), lambda m: m.update(data="oggi"),
])
def test_manifesto_storto_si_rifiuta(tmp_path, privata, modifica):
    radice, _ = _pubblica(tmp_path, privata)
    m = json.loads((radice / "stabile" / "manifesto.json").read_text())
    assert rilasci.manifesto_valido(m)
    modifica(m)
    assert not rilasci.manifesto_valido(m)


# ---------------------------------------------------------------- stato, versioni
async def test_archivio_rilegge_solo_se_cambia_e_controlla_le_versioni(tmp_path, privata):
    radice, integrita = _pubblica(tmp_path, privata, "0.2.0", minima="0.2.0")
    ora = [0.0]
    archivio = rilasci.Archivio(radice, privata.pubblica, ora=lambda: ora[0])
    stato = await archivio.stato()
    assert stato.attivo and stato.minima == (0, 2, 0)
    build = integrita["build"]
    assert rilasci.controlla_versione(stato, "0.2.0", build) is None
    assert rilasci.controlla_versione(stato, "0.1.9", build) == (426, "aggiornamento_richiesto")
    assert rilasci.controlla_versione(stato, None, build) == (426, "aggiornamento_richiesto")
    assert rilasci.controlla_versione(stato, "0.2.0", "f" * 64) == (403, "build_sconosciuta")
    assert rilasci.controlla_versione(stato, "0.2.0", None) == (403, "build_sconosciuta")
    assert rilasci.controlla_versione(stato, "0.3.0", build) == (403, "build_sconosciuta")  # la build è di un'altra versione
    # un rilascio nuovo: la build vecchia resta nello storico, ma la minima sale
    _pubblica(tmp_path, privata, "0.3.0", minima="0.3.0")
    assert (await archivio.stato()).minima == (0, 2, 0)  # non rilegge prima del tempo
    ora[0] = 100
    stato = await archivio.stato()
    assert stato.minima == (0, 3, 0) and stato.build[build] == "0.2.0"
    assert rilasci.controlla_versione(stato, "0.2.0", build) == (426, "aggiornamento_richiesto")


async def test_senza_chiave_o_senza_rilasci_nessun_rifiuto(tmp_path, privata):
    assert not (await rilasci.Archivio(tmp_path / "vuota", privata.pubblica).stato()).attivo
    radice, _ = _pubblica(tmp_path, privata)
    stato = await rilasci.Archivio(radice, "").stato()
    assert not stato.attivo and rilasci.controlla_versione(stato, None, None) is None
    (tmp_path / "x").mkdir()
    solo_prova, _ = _pubblica(tmp_path / "x", privata, "0.2.0", canale="prova")
    assert not (await rilasci.Archivio(solo_prova, privata.pubblica).stato()).attivo  # la minima conta solo sul canale stabile


# ---------------------------------------------------------------- rotte
@pytest.fixture
async def servizio(monkeypatch, clean_db, tmp_path, privata):
    radice, integrita = _pubblica(tmp_path, privata, "0.2.0", minima="0.2.0")
    repo = DesktopRepository(pool_provider=lambda: clean_db)
    for modulo in (api, staff):
        monkeypatch.setattr(modulo, "desktop_repo", repo)
    monkeypatch.setattr(licenze, "desktop_repo", repo)
    monkeypatch.setattr(hub_streamer, "hub_streamer_repo", HubStreamerRepository(pool_provider=lambda: clean_db))
    token = dl.nuovo_token()
    await repo.imposta_token(ME, dl.impronta(token))
    bot = MagicMock()
    bot.guilds = [_guild()]
    ponte = SimpleNamespace(server_gestibili=AsyncMock(return_value=[]), e_proprietario=lambda u: False)
    archivio = rilasci.Archivio(radice, privata.pubblica)
    app = build_app(
        bot=bot, sessioni=SimpleNamespace(utente_della_sessione=AsyncMock(return_value=None)), oauth=MagicMock(), client_id="1",
        client_secret="s" * 8, url_pubblico="https://pannello.test", chiave="k" * 48, ponte=ponte, archivio_rilasci=archivio,
    )
    async with TestClient(TestServer(app)) as client:
        yield SimpleNamespace(client=client, archivio=archivio, repo=repo, token=token, radice=radice, build=integrita["build"], clean_db=clean_db)


def _ok(s, **extra):
    return {"Authorization": f"Bearer {s.token}", "X-Iyokai-Versione": "0.2.0", "X-Iyokai-Build": s.build, **extra}


async def test_versione_serve_il_manifesto_firmato_e_l_etag(servizio, privata):
    r = await servizio.client.get("/api/desktop/versione?canale=stabile")
    dati = await r.json()
    assert r.status == 200 and rilasci.firma_valida(dati["manifesto"], dati["firma"], rilasci.chiave_da_testo(privata.pubblica))
    assert dati["manifesto"]["file"][0]["url"] if "url" in dati["manifesto"]["file"][0] else True
    r2 = await servizio.client.get("/api/desktop/versione", headers={"If-None-Match": r.headers["ETag"]})
    assert r2.status == 304
    assert (await servizio.client.get("/api/desktop/versione?canale=prova")).status == 404
    assert (await servizio.client.get("/api/desktop/versione?canale=../x")).status == 400


async def test_versione_ha_un_limite_per_indirizzo(servizio):
    stati = [(await servizio.client.get("/api/desktop/versione")).status for _ in range(32)]
    assert stati[-1] == 429 and stati[0] == 200


async def test_download_con_range_etag_e_content_length(servizio):
    manifesto = (await (await servizio.client.get("/api/desktop/versione")).json())["manifesto"]
    voce = manifesto["file"][0]
    r = await servizio.client.get("/scarica/" + voce["percorso"])
    corpo = await r.read()
    assert r.status == 200 and len(corpo) == voce["dimensione"] == int(r.headers["Content-Length"])
    import hashlib
    assert hashlib.sha256(corpo).hexdigest() == voce["sha256"] == r.headers["X-Iyokai-Sha256"]
    assert r.headers["Accept-Ranges"] == "bytes" and "attachment" in r.headers["Content-Disposition"]
    r = await servizio.client.get("/scarica/" + voce["percorso"], headers={"Range": "bytes=10-19"})
    assert r.status == 206 and await r.read() == corpo[10:20] and r.headers["Content-Range"] == f"bytes 10-19/{len(corpo)}"
    r = await servizio.client.get("/scarica/" + voce["percorso"], headers={"Range": f"bytes={len(corpo) - 5}-"})
    assert r.status == 206 and await r.read() == corpo[-5:]


@pytest.mark.parametrize("percorso", [
    "desktop/0.2.0/altro.exe", "desktop/%2e%2e/0.2.0/iyokai-desktop-setup.exe",
    "..%2f..%2f.env", "desktop", "desktop/0.2.0/iyokai-desktop-setup.exe/x", "ffmpeg/ffmpeg.json", "stabile/manifesto.json",
    "storico/0.2.0-stabile.json", "desktop/0.2.0/.", "desktop/0.2.0/iyokai-desktop-setup.exe%00.txt",
])
async def test_percorsi_fuori_dall_elenco_si_rifiutano(servizio, percorso):
    r = await servizio.client.get("/scarica/" + percorso)
    assert r.status in (404, 400, 403)
    assert r.status != 200


async def test_file_di_peso_diverso_dal_manifesto_non_si_serve(servizio):
    voce = (await (await servizio.client.get("/api/desktop/versione")).json())["manifesto"]["file"][0]
    (servizio.radice / voce["percorso"]).write_bytes(b"cambiato")
    assert (await servizio.client.get("/scarica/" + voce["percorso"])).status == 404


async def test_ffmpeg_ospitato_solo_se_nell_elenco(servizio):
    cartella = servizio.radice / "ffmpeg"
    cartella.mkdir()
    (cartella / "ffmpeg-x.zip").write_bytes(b"zip!")
    (cartella / "segreto.txt").write_bytes(b"no")
    elenco = {"file": [{"nome": "ffmpeg-x.zip", "percorso": "ffmpeg/ffmpeg-x.zip", "sha256": "a" * 64, "dimensione": 4}]}
    (cartella / "ffmpeg.json").write_text(json.dumps(elenco))
    servizio.archivio._ultimo = -1e9  # noqa: SLF001
    assert (await (await servizio.client.get("/scarica/ffmpeg/ffmpeg-x.zip")).read()) == b"zip!"
    assert (await servizio.client.get("/scarica/ffmpeg/segreto.txt")).status == 404


async def test_il_download_ha_un_limite_per_indirizzo(servizio):
    stati = [(await servizio.client.get("/scarica/desktop/0.2.0/iyokai-desktop-setup.exe", headers={"Range": "bytes=0-1"})).status for _ in range(22)]
    assert stati[0] == 206 and stati[-1] == 429


# ---------------------------------------------------------------- 426 / 403 sulle rotte del programma
async def test_versione_vecchia_426_build_sconosciuta_403_e_giusta_200(servizio):
    c = servizio.client
    assert (await c.get("/api/desktop/io", headers=_ok(servizio))).status == 200
    r = await c.get("/api/desktop/io", headers={**_ok(servizio), "X-Iyokai-Versione": "0.1.0"})
    assert r.status == 426 and (await r.json())["errore"] == "aggiornamento_richiesto"
    r = await c.get("/api/desktop/io", headers={"Authorization": f"Bearer {servizio.token}"})
    assert r.status == 426  # un programma senza le intestazioni è vecchio
    r = await c.get("/api/desktop/io", headers={**_ok(servizio), "X-Iyokai-Build": "e" * 64})
    assert r.status == 403 and (await r.json())["errore"] == "build_sconosciuta"
    r = await c.get("/api/desktop/io", headers={**_ok(servizio), "X-Iyokai-Build": "x" * 5000})
    assert r.status == 403
    # il controllo viene prima del token: chi deve aggiornarsi lo sa anche col token vecchio
    assert (await c.get("/api/desktop/io", headers={"Authorization": "Bearer sbagliato"})).status == 426
    # le rotte pubbliche restano aperte: serve per aggiornarsi
    assert (await c.get("/api/desktop/versione")).status == 200


# ---------------------------------------------------------------- licenza
async def test_limite_di_tre_dispositivi_e_limite_della_licenza(servizio):
    repo = servizio.repo
    for n in range(dl.MAX_DISPOSITIVI - 1):
        assert await _aiuti.aggiungi_dispositivo(repo, ME, f"{n:064x}", f"D{n}") is not None
    assert await _aiuti.aggiungi_dispositivo(repo, ME, "f" * 64, "In più") is None
    await licenze.imposta_limite(ME, 1, 4)
    assert await _aiuti.aggiungi_dispositivo(repo, ME, "f" * 64, "In più") is not None
    with pytest.raises(licenze.ErroreLicenza):
        await licenze.imposta_limite(ME, 1, 11)
    with pytest.raises(licenze.ErroreLicenza):
        await licenze.imposta_limite(ME, 1, 0)
    with pytest.raises(licenze.ErroreLicenza):
        await licenze.imposta_piano(ME, 1, "oro")
    assert (await licenze.imposta_piano(ME, 1, "premium"))["piano"] == "premium"


async def test_revoca_spegne_tutti_i_dispositivi_e_il_ripristino_li_lascia_da_rifare(servizio):
    assert (await servizio.client.get("/api/desktop/io", headers=_ok(servizio))).status == 200
    lic = await licenze.revoca(ME, 1, "abuso")
    assert lic["stato"] == "revocata" and lic["motivo"] == "abuso"
    assert await servizio.repo.dispositivi(ME) == []
    r = await servizio.client.get("/api/desktop/io", headers=_ok(servizio))
    assert r.status == 401  # il token non c'è più
    assert await _aiuti.aggiungi_dispositivo(servizio.repo, ME, "a" * 64, "Nuovo") is None  # e non ne nascono di nuovi
    assert (await licenze.ripristina(ME, 1))["stato"] == "attiva"
    assert await _aiuti.aggiungi_dispositivo(servizio.repo, ME, "a" * 64, "Nuovo") is not None


async def test_licenza_revocata_con_token_vivo_403(servizio):
    await servizio.clean_db.execute("INSERT INTO desktop_licenze (user_id, stato) VALUES ($1, 'revocata')", ME)
    r = await servizio.client.get("/api/desktop/io", headers=_ok(servizio))
    assert r.status == 403 and (await r.json())["errore"] == "licenza_revocata"


async def test_account_in_blacklist_403(servizio):
    await servizio.clean_db.execute("INSERT INTO user_blacklist (user_id, added_by) VALUES ($1, 1)", ME)
    r = await servizio.client.get("/api/desktop/io", headers=_ok(servizio))
    assert r.status == 403 and (await r.json())["errore"] == "account_bloccato"


async def test_una_revoca_non_si_cancella_con_l_oblio():
    from core.data_registry import REGISTRO
    voce = next(t for t in REGISTRO if t.nome == "desktop_licenze")
    assert voce.utente == "conserva"


# ---------------------------------------------------------------- ospita_ffmpeg
def test_ospita_ffmpeg_controlla_lo_sha_e_scrive_l_elenco(tmp_path):
    script = (RADICE / "desktop" / "costruzione" / "costruisci.ps1").read_text(encoding="utf-8")
    c = ospita_ffmpeg.leggi_costanti(script)
    assert ospita_ffmpeg.commit_dal_nome(c["ffmpegZip"]) == "fc652537fd"
    chiamate = []

    def finto(url, dest):
        chiamate.append(url)
        dest.write_bytes(b"x")
        return "0" * 64 if "BtbN" in url else "1" * 64

    argv = ["--cartella", str(tmp_path / "f"), "--costruzione", str(RADICE / "desktop" / "costruzione" / "costruisci.ps1")]
    assert ospita_ffmpeg.main(argv, scarica_file=finto) == 1  # SHA della build diverso: buttata
    assert not (tmp_path / "f" / c["ffmpegZip"]).exists() and not (tmp_path / "f" / "ffmpeg.json").exists()
    assert all(u.startswith("https://github.com/") for u in chiamate)

    def buono(url, dest):
        dest.write_bytes(b"y")
        return c["ffmpegSha256"] if "BtbN" in url else "2" * 64

    assert ospita_ffmpeg.main(argv, scarica_file=buono) == 0
    elenco = json.loads((tmp_path / "f" / "ffmpeg.json").read_text())["file"]
    assert [v["percorso"] for v in elenco] == [f"ffmpeg/{c['ffmpegZip']}", "ffmpeg/ffmpeg-sorgente-fc652537fd.tar.gz"]
    assert elenco[0]["sha256"] == c["ffmpegSha256"] and all(rilasci._voce_file_valida(v) for v in elenco)  # noqa: SLF001
    # un file già presente ma diverso da quello fissato non si ripubblica
    assert ospita_ffmpeg.main(argv, scarica_file=buono) == 1


def test_ospita_ffmpeg_prova_prima_la_copia_fissa_e_passa_oltre_se_manca(tmp_path):
    c = ospita_ffmpeg.leggi_costanti((RADICE / "desktop" / "costruzione" / "costruisci.ps1").read_text(encoding="utf-8"))
    chiamate = []

    def copia_assente(url, dest):
        chiamate.append(url)
        if url.startswith(c["ffmpegCopia"]):
            raise OSError("404")  # copia non ancora creata: si passa alla fonte dopo
        dest.write_bytes(b"z")
        return c["ffmpegSha256"] if "BtbN" in url else "3" * 64

    argv = ["--cartella", str(tmp_path / "f"), "--costruzione", str(RADICE / "desktop" / "costruzione" / "costruisci.ps1")]
    assert ospita_ffmpeg.main(argv, scarica_file=copia_assente) == 0
    assert chiamate[0] == f"{c['ffmpegCopia']}/{c['ffmpegZip']}" and "BtbN" in chiamate[1]
    assert chiamate[2].startswith(c["ffmpegCopia"]) and chiamate[3].startswith("https://github.com/FFmpeg/FFmpeg/archive/")


def test_il_flag_authenticode_finisce_nel_manifesto_firmato(tmp_path, privata):
    for flag in (False, True):
        cartella = tmp_path / str(flag)
        cartella.mkdir()
        radice, _ = _pubblica(cartella, privata, authenticode=flag)
        stato = rilasci.leggi_stato(radice, rilasci.chiave_da_testo(privata.pubblica))
        assert stato.correnti["stabile"].manifesto.get("authenticode", False) is flag


async def test_cache_dei_rilasci_non_e_sovrascritta_da_no_store(servizio):
    """Caccia al pannello (#177, WB1) voce 7: `/scarica` e `/api/desktop/versione` tengono la loro Cache-Control."""
    r = await servizio.client.get("/api/desktop/versione")
    assert r.headers["Cache-Control"] == "public, max-age=60"
    voce = (await r.json())["manifesto"]["file"][0]
    r = await servizio.client.get("/scarica/" + voce["percorso"])
    assert r.headers["Cache-Control"] == "public, max-age=3600"
    r = await servizio.client.get("/privacy")
    assert r.headers["Cache-Control"] == "no-store"  # le altre pagine restano senza cache
