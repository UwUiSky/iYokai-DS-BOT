"""
tests/test_ac_spazio_api.py
===========================
Le rotte della destinazione (D167): `POST /api/ac/registrazione/destinazione`, il deposito di ripiego con URL firmato (senza Bearer) e la
visione dei moderatori. Con il token del dispositivo di sempre; il deposito vale solo con il suo URL firmato.
"""

import hashlib

import pytest

from core import ac_spazio_servizio as SV
from core import iyokai_ac_servizio as S
from tests.test_desktop_api import ME, _auth, mondo  # noqa: F401 - `mondo` è una fixture
from tests.test_iyokai_ac_api import _con_registrazione, _post, ac  # noqa: F401 - `ac` è una fixture

DATI = b"video di prova " * 100


@pytest.fixture
async def ripiego(ac, monkeypatch, tmp_path):
    monkeypatch.setenv("AC_RIPIEGO_MB", "5")
    monkeypatch.setenv("AC_RIPIEGO_DIR", str(tmp_path))
    monkeypatch.setattr(SV, "_chiave_token", lambda: hashlib.sha256(b"prova").digest())
    m = await _con_registrazione(ac)
    sha = hashlib.sha256(DATI).hexdigest()
    await _post(ac, "/api/ac/registrazione/impronta", {"match": m["id"], "numero": 0, "sha256": sha})
    await _post(ac, "/api/ac/registrazione/richiesta", {"match": m["id"], "giocatore": ME, "motivo": "controllo"})
    ac.m, ac.sha = m, sha
    return ac


def _chiesta(r):
    return {"match": r.m["id"], "pezzi": [{"numero": 0, "byte": len(DATI), "sha256": r.sha}]}


async def test_senza_token_401(ac):
    assert (await ac.client.post("/api/ac/registrazione/destinazione", json={})).status == 401
    assert (await ac.client.post("/api/ac/registrazione/visione", json={})).status == 401


async def test_ripiego_dal_caricamento_alla_visione(ripiego):
    r = ripiego
    ris = await _post(r, "/api/ac/registrazione/destinazione", _chiesta(r))
    corpo = await ris.json()
    assert ris.status == 200 and corpo["dove"] == "ripiego"
    url = corpo["pezzi"][0]["url"]
    assert (await r.client.put(url, data=b"corto")).status == 400  # peso diverso da quello firmato
    assert (await r.client.put(url, data=b"x" * len(DATI))).status == 422  # stesso peso, impronta diversa
    assert (await r.client.put(url + "0", data=DATI)).status == 404  # firma rotta
    assert (await r.client.put(url, data=DATI)).status == 200  # senza Bearer: l'URL firmato è la credenziale
    esito = await (await _post(r, "/api/ac/registrazione/caricamento", {"match": r.m["id"], "numero": 0, "sha256": r.sha})).json()
    assert esito == {"esito": "completata"}
    visione = await (await _post(r, "/api/ac/registrazione/visione", {"match": r.m["id"], "giocatore": ME})).json()
    percorso = visione["pezzi"][0]["url"].replace("https://pannello.test", "")
    assert percorso.startswith("/api/ac/registrazione/deposito/")
    letto = await r.client.get(percorso)
    assert letto.status == 200 and await letto.read() == DATI
    assert letto.headers["X-Content-Type-Options"] == "nosniff" and "attachment" in letto.headers["Content-Disposition"]
    put_come_get = await r.client.put(percorso, data=DATI)  # il token di lettura non scrive
    assert put_come_get.status == 404


async def test_visione_solo_ai_moderatori(ripiego):
    r = ripiego
    r.bot.get_guild = lambda _: None  # nessun permesso da moderatore nel server
    await r.ac_repo._pool.execute("UPDATE tornei SET organizzatore_id = 999 WHERE id = $1", r.t["id"])
    ris = await _post(r, "/api/ac/registrazione/visione", {"match": r.m["id"], "giocatore": ME})
    assert ris.status == 404 and (await ris.json())["errore"] == "ac_match_sconosciuto"
    assert (await _post(r, "/api/ac/registrazione/visione", {"match": "x", "giocatore": ME})).status == 400


async def test_destinazione_senza_richiesta_o_senza_spazio(ac, monkeypatch):
    monkeypatch.setenv("AC_RIPIEGO_MB", "0")
    m = await _con_registrazione(ac)
    ris = await _post(ac, "/api/ac/registrazione/destinazione", {"match": m["id"], "pezzi": [{"numero": 0, "byte": 5, "sha256": "a" * 64}]})
    assert ris.status == 409 and (await ris.json())["errore"] == "ac_nessuna_richiesta"
    await _post(ac, "/api/ac/registrazione/impronta", {"match": m["id"], "numero": 0, "sha256": "a" * 64})
    await _post(ac, "/api/ac/registrazione/richiesta", {"match": m["id"], "giocatore": ME, "motivo": "x"})
    ris = await _post(ac, "/api/ac/registrazione/destinazione", {"match": m["id"], "pezzi": [{"numero": 0, "byte": 5, "sha256": "a" * 64}]})
    assert ris.status == 409 and (await ris.json())["errore"] == "ac_destinazione_assente"
    assert (await _post(ac, "/api/ac/registrazione/destinazione", {"match": m["id"], "pezzi": "x"})).status == 400
