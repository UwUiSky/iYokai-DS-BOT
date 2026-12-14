"""
tests/test_tornei_sessione_api.py
=================================
Rotte `/api/ac/sessione-reg/...` (D197, TR1): avvio, pezzo in catena, indirizzo, deposito in streaming, stato, chiusura e visione dei moderatori.
"""

import base64
import hashlib

from core import ac_registrazioni_servizio as R
from core import ac_spazio_servizio as SPZ
from core import iyokai_ac_servizio as S
from core import tornei_sessione_logic as L
from core import tornei_sessione_servizio as V
from core.oauth_crypto import generate_key
from core.repositories.tornei_sessioni_repo import SessioniRepository
from tests.test_desktop_api import G, ME, _auth, mondo  # noqa: F401 - fixture
from tests.test_iyokai_ac_api import _post, ac  # noqa: F401 - fixture


async def _pronto(ac, monkeypatch, tmp_path):
    chiave = generate_key()
    monkeypatch.setattr(V, "repo", ac.ac_repo)
    monkeypatch.setattr(R, "repo", ac.ac_repo)
    monkeypatch.setattr(V, "sessioni", SessioniRepository(pool_provider=lambda: ac.ac_repo._pool))
    monkeypatch.setattr(V, "_chiave_servizio", lambda: chiave)
    monkeypatch.setattr(SPZ, "_chiave_token", lambda: hashlib.sha256(b"prova").digest())
    monkeypatch.setenv("AC_SESSIONE_DIR", str(tmp_path))
    monkeypatch.setenv("AC_RIPIEGO_MB", "10")
    await S.iscrivi(ac.t["id"], G, ME)
    await ac.ac_repo._pool.execute("UPDATE tornei SET ac_richiesto = TRUE WHERE id = $1", ac.t["id"])
    await S.accetta_consenso(ME, ac.t["id"], ac.t["versione_informativa"], False, G, modulo="registrazione", durata_minuti=120)


async def test_il_giro_intero_dal_pc(ac, monkeypatch, tmp_path):
    await _pronto(ac, monkeypatch, tmp_path)
    r = await _post(ac, "/api/ac/sessione-reg/avvia", {"torneo": ac.t["id"]})
    avvio = await r.json()
    assert r.status == 200 and avvio["ultimo_numero"] == -1
    chiave, sid = base64.b64decode(avvio["chiave"]), avvio["sessione"]
    contenuto = b"pezzo cifrato"
    sha = hashlib.sha256(contenuto).hexdigest()
    catena = L.catena_successiva(avvio["ultima_catena"], 0, sha)
    pezzo = {"sessione": sid, "numero": 0, "byte": len(contenuto), "sha256": sha, "catena": catena, "firma": L.firma_catena(chiave, sid, 0, catena)}
    assert (await (await _post(ac, "/api/ac/sessione-reg/pezzo", pezzo)).json())["esito"] == "ok"
    sbagliato = await _post(ac, "/api/ac/sessione-reg/pezzo", {**pezzo, "numero": 1})
    assert sbagliato.status == 409 and (await sbagliato.json())["errore"] == "ac_sessione_catena"
    falso = await _post(ac, "/api/ac/sessione-reg/pezzo", {**pezzo, "numero": 1, "firma": "ab" * 32, "catena": L.catena_successiva(catena, 1, sha)})
    assert falso.status == 403
    dove = await (await _post(ac, "/api/ac/sessione-reg/destinazione", {"sessione": sid, "numero": 0})).json()
    url = dove["url"]
    r = await ac.client.put(url, data=b"x" * len(contenuto))
    assert r.status == 422
    r = await ac.client.put(url, data=contenuto)
    assert r.status == 200
    stato = await (await ac.client.get(f"/api/ac/sessione-reg/stato/{ac.t['id']}", headers=_auth(ac))).json()
    assert stato["pezzi"] == 1 and stato["caricati"] == 1
    chiusa = await (await _post(ac, "/api/ac/sessione-reg/chiudi", {"sessione": sid})).json()
    assert chiusa["stato"] == "chiusa"
    ac.bot.get_guild = lambda _: None  # nessun permesso da moderatore nel server
    # chi non è moderatore riceve la stessa 404
    assert (await _post(ac, "/api/ac/sessione-reg/visione", {"torneo": ac.t["id"], "giocatore": ME})).status == 404


async def test_senza_token_401_e_il_deposito_con_un_token_falso_e_404(ac):
    for metodo, percorso in (("post", "/api/ac/sessione-reg/avvia"), ("post", "/api/ac/sessione-reg/pezzo"), ("get", "/api/ac/sessione-reg/stato/1")):
        assert (await getattr(ac.client, metodo)(percorso)).status == 401
    assert (await ac.client.put("/api/ac/sessione-reg/deposito/falso.token", data=b"x")).status == 404
    assert (await ac.client.get("/api/ac/sessione-reg/deposito/falso.token")).status == 404
