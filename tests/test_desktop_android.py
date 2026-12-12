"""
tests/test_desktop_android.py
=============================
AN1 (#183, #181, D193): i token dei telefoni Android non aprono le funzioni solo Windows (iYokai AC: verdetto,
registrazione, moduli di consenso diversi da `tornei`; impronta del PC). Tornei, hub, clip, profilo restano aperti.
Un telefono non passa per il controllo delle build di Windows, ma solo se il suo token è davvero Android.
"""

from tests.support import desktop_aiuti as _aiuti
import pytest

from core import desktop_logic as dl
from tests.test_desktop_api import ME, _auth, mondo  # noqa: F401 - `mondo` è una fixture
from tests.test_iyokai_ac_api import ac  # noqa: F401 - `ac`: mondo + torneo aperto + repository dei tornei
from tests.test_desktop_rilasci import privata, servizio  # noqa: F401 - fixture e aiuto

IMPRONTA_ANDROID = "ab" * 32


@pytest.fixture
async def telefono(ac):
    """Un token Android della stessa persona (la fixture `mondo` ha già quello Windows)."""
    token = dl.nuovo_token()
    assert await _aiuti.aggiungi_dispositivo(ac.repo, ME, dl.impronta(token), "Telefono", piattaforma="android")
    ac.telefono = token
    return ac


def _tel(m):
    return _auth(m, m.telefono)


SOLO_WINDOWS = [
    ("POST", "/api/ac/verdetto"), ("POST", "/api/ac/registrazione/impronta"), ("POST", "/api/ac/registrazione/richiesta"),
    ("POST", "/api/ac/registrazione/regola"), ("GET", "/api/ac/registrazione/richiesta/1"), ("POST", "/api/ac/registrazione/caricamento"),
    ("POST", "/api/ac/registrazione/destinazione"), ("POST", "/api/ac/registrazione/visione"), ("POST", "/api/desktop/segnali"),
]


@pytest.mark.parametrize("metodo,percorso", SOLO_WINDOWS)
async def test_le_funzioni_solo_windows_rifiutano_il_token_android(telefono, metodo, percorso):
    r = await telefono.client.request(metodo, percorso, headers=_tel(telefono), json={})
    assert r.status == 403 and (await r.json())["errore"] == "solo_windows"


@pytest.mark.parametrize("metodo,percorso", SOLO_WINDOWS)
async def test_le_stesse_rotte_con_il_token_windows_non_dicono_solo_windows(telefono, metodo, percorso):
    r = await telefono.client.request(metodo, percorso, headers=_auth(telefono), json={})
    assert (await r.json()).get("errore") != "solo_windows"


async def test_ogni_rotta_ac_non_elencata_come_ammessa_rifiuta_android(telefono):
    """Cricchetto: una rotta `/api/ac/` nuova è chiusa ai telefoni finché non la si mette in AC_ANDROID_AMMESSE."""
    rotte = {(r.method, risorsa.canonical) for risorsa in telefono.client.app.router.resources() for r in risorsa
             if risorsa.canonical.startswith("/api/ac/") and r.method != "HEAD"}
    assert len(rotte) >= 20
    for metodo, percorso in sorted(rotte):
        if "/deposito/" in percorso:  # l'indirizzo firmato è la credenziale: nessun Bearer
            continue
        concreto = percorso.replace("{match}", "1").replace("{torneo}", "1")
        r = await telefono.client.request(metodo, concreto, headers=_tel(telefono), json={})
        corpo = await r.json() if r.content_type == "application/json" else {}
        rifiutata = r.status == 403 and corpo.get("errore") == "solo_windows"
        assert rifiutata == ((metodo, percorso) not in dl.AC_ANDROID_AMMESSE), f"{metodo} {percorso}"


@pytest.mark.parametrize("modulo", ["anticheat", "registrazione"])
async def test_il_consenso_di_android_vale_solo_per_il_modulo_tornei(telefono, modulo):
    corpo = {"torneo": 1, "versione": "x", "modulo": modulo}
    r = await telefono.client.post("/api/ac/consenso", headers=_tel(telefono), json=corpo)
    assert r.status == 403 and (await r.json())["errore"] == "solo_windows"
    r = await telefono.client.delete(f"/api/ac/consenso/1?modulo={modulo}", headers=_tel(telefono))
    assert r.status == 403 and (await r.json())["errore"] == "solo_windows"


async def test_il_consenso_modulo_tornei_passa_ad_android(telefono):
    r = await telefono.client.post("/api/ac/consenso", headers=_tel(telefono), json={"torneo": 1, "versione": "x", "modulo": "tornei"})
    assert (await r.json()).get("errore") != "solo_windows"
    r = await telefono.client.delete("/api/ac/consenso/1", headers=_tel(telefono))  # senza `modulo` vale `tornei`
    assert r.status == 200


async def test_le_funzioni_comuni_restano_aperte_ad_android(telefono):
    for percorso in ("/api/desktop/io", "/api/desktop/riepilogo", "/api/desktop/dispositivi", "/api/ac/tornei", "/api/desktop/streamer/preferiti"):
        r = await telefono.client.get(percorso, headers=_tel(telefono))
        assert r.status == 200, percorso
    dati = await (await telefono.client.get("/api/desktop/dispositivi", headers=_tel(telefono))).json()
    assert {d["piattaforma"] for d in dati["dispositivi"]} == {"windows", "android"}


# ---------------------------------------------------------------- controllo delle build (solo Windows)
async def test_il_telefono_non_ha_bisogno_della_build_di_windows(servizio):
    token = dl.nuovo_token()
    assert await _aiuti.aggiungi_dispositivo(servizio.repo, ME, dl.impronta(token), "Telefono", piattaforma="android")
    c = servizio.client
    r = await c.get("/api/desktop/io", headers={"Authorization": f"Bearer {token}", "X-Iyokai-Piattaforma": "android"})
    assert r.status == 200
    r = await c.get("/api/desktop/io", headers={"Authorization": f"Bearer {token}"})
    assert r.status == 426  # senza dire che è un telefono vale la regola di Windows


async def test_un_token_windows_non_puo_dirsi_android_per_saltare_il_controllo(servizio):
    r = await servizio.client.get("/api/desktop/io", headers={"Authorization": f"Bearer {servizio.token}", "X-Iyokai-Piattaforma": "android"})
    assert r.status == 403 and (await r.json())["errore"] == "piattaforma_diversa"
    r = await servizio.client.get("/api/desktop/io", headers={"Authorization": "Bearer dsk_" + "a" * 43, "X-Iyokai-Piattaforma": "android"})
    assert r.status == 401  # token sconosciuto: nessun trattamento di favore
