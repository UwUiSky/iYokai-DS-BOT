"""
tests/test_iyokai_ac_api.py
===========================
iYokai AC (D164): le rotte `/api/ac/` con il token del dispositivo: senza token 401, consenso per modulo con scadenza, codice del
torneo, verdetto rifiutato senza consenso o fuori da un match in corso, limiti di frequenza e di corpo, avviso all'owner sul sospetto.
"""

import pytest

import core.iyokai_ac_api as api_ac
from core import iyokai_ac_servizio as S
from core.repositories.tornei_repo import TorneiRepository
from core.web_panel_logic import LimiteFrequenza
from tests.test_desktop_api import G, ME, _auth, mondo  # noqa: F401 - `mondo` è una fixture

AMB = {"AC_PARTNER_ALFA_NOME": "Casa Alfa", "AC_PARTNER_ALFA_URL": "https://alfa.example/ac", "AC_PARTNER_ALFA_SEGRETO": "s"}
ALTRO = 77


@pytest.fixture
async def ac(mondo, monkeypatch):
    repo = TorneiRepository(pool_provider=lambda: mondo.repo._pool)
    monkeypatch.setenv("AC_MODULO_DISPONIBILE", "1")
    for nome, valore in AMB.items():
        monkeypatch.setenv(nome, valore)
    monkeypatch.setattr(S, "repo", repo)
    monkeypatch.setattr(S.build, "repo", repo)
    monkeypatch.setattr(S.controllo, "repo", repo)
    monkeypatch.setattr(api_ac, "repo", repo)
    monkeypatch.setattr(api_ac.registrazioni, "repo", repo)
    monkeypatch.setattr(api_ac.spazio, "repo", repo)
    monkeypatch.setattr(S, "_tentativi_codice", LimiteFrequenza(5, 600))
    monkeypatch.setattr(S, "_tentativi_codice_ip", LimiteFrequenza(20, 600))
    avvisi = []

    async def avvisa(bot, testo):
        avvisi.append(testo)
        return True

    monkeypatch.setattr(S, "avvisa_sospetto", avvisa)
    t = await S.crea_torneo(G, 1, "Coppa", "Gioco", "Regole", "ALFA")
    await S.imposta_stato(t["id"], G, "aperto")
    t = await repo.torneo(t["id"])
    mondo.t, mondo.ac_repo, mondo.avvisi = t, repo, avvisi
    return mondo


async def _post(m, percorso, dati, token=None):
    return await m.client.post(percorso, json=dati, headers=_auth(m, token))


async def _consenso(m, durata=60, invio=True):
    await S.iscrivi(m.t["id"], G, ME)
    await S.accetta_consenso(ME, m.t["id"], m.t["versione_informativa"], False)  # per far partire il match serve il modulo tornei
    return await _post(m, "/api/ac/consenso", {"torneo": m.t["id"], "versione": m.t["versione_informativa"], "invio_partner": invio,
                                               "modulo": "anticheat", "durata_minuti": durata})


async def _match_in_corso(m):
    await S.iscrivi(m.t["id"], G, ME)
    await S.iscrivi(m.t["id"], G, ALTRO)
    await S.accetta_consenso(ALTRO, m.t["id"], m.t["versione_informativa"], False)
    match = await S.crea_match(m.t["id"], G, "Finale", [ME, ALTRO])
    return match


async def test_senza_token_401_e_la_rotta_e_nella_tabella_dei_permessi(ac):
    for metodo, percorso in (("get", "/api/ac/tornei"), ("post", "/api/ac/verdetto"), ("post", "/api/ac/codice"),
                             ("post", "/api/ac/consenso"), ("delete", "/api/ac/consenso/1")):
        assert (await getattr(ac.client, metodo)(percorso)).status == 401


async def test_consenso_dichiara_scadenza_e_si_vede_nell_elenco(ac):
    r = await _consenso(ac, durata=45)
    dati = await r.json()
    assert r.status == 200 and "invio_partner" in dati["cosa"] and dati["scade_il"]
    elenco = (await (await ac.client.get("/api/ac/tornei", headers=_auth(ac))).json())["tornei"][0]
    assert elenco["consenso"]["anticheat"]["stato"] == "valido" and elenco["consenso"]["registrazione"]["stato"] == "da_dare"
    assert elenco["dichiarazione"]["partner"] == ["Casa Alfa"] and elenco["dichiarazione"]["documenti"] == {"regolamento": "Regole"}
    assert "dma" in elenco["dichiarazione"]["non_rileva"]


async def test_consenso_con_dati_storti_o_versione_vecchia(ac):
    await S.iscrivi(ac.t["id"], G, ME)
    for dati, stato in (({"torneo": "1", "versione": "x"}, 400), ({"torneo": ac.t["id"], "versione": "vecchia"}, 409),
                        ({"torneo": ac.t["id"], "versione": ac.t["versione_informativa"], "durata_minuti": 1}, 400),
                        ({"torneo": ac.t["id"], "versione": ac.t["versione_informativa"], "invio_partner": "si"}, 400)):
        assert (await _post(ac, "/api/ac/consenso", dati)).status == stato
    assert await ac.ac_repo.ultimo_consenso(ME, ac.t["id"], "anticheat") is None


async def test_revoca_via_api_spegne_subito(ac):
    await _consenso(ac)
    r = await ac.client.delete(f"/api/ac/consenso/{ac.t['id']}?modulo=anticheat", headers=_auth(ac))
    assert (await r.json()) == {"revocato": True}
    r = await ac.client.delete(f"/api/ac/consenso/{ac.t['id']}?modulo=boh", headers=_auth(ac))
    assert r.status == 400


async def test_codice_iscrive_e_risponde_con_i_documenti(ac):
    codice = await S.crea_codice(ac.t["id"], G, 1)
    r = await _post(ac, "/api/ac/codice", {"codice": codice})
    dati = await r.json()
    assert r.status == 200 and dati["torneo"]["id"] == ac.t["id"] and dati["dichiarazione"]["documenti"]["regolamento"] == "Regole"
    assert await ac.ac_repo.e_iscritto(ac.t["id"], ME)
    r = await _post(ac, "/api/ac/codice", {"codice": "AAAAA-AAAAA"})
    assert r.status == 404 and (await r.json())["errore"] == "ac_codice_non_valido"


async def test_troppi_codici_sbagliati_429(ac):
    stati = [(await _post(ac, "/api/ac/codice", {"codice": "AAAAA-AAAAA"})).status for _ in range(7)]
    assert stati[:5] == [404] * 5 and stati[5:] == [429, 429]


async def test_verdetto_rifiutato_senza_match_in_corso_o_senza_consenso(ac):
    m = await _match_in_corso(ac)
    r = await _post(ac, "/api/ac/verdetto", {"match": m["id"], "segnali": []})
    assert r.status == 409 and (await r.json())["errore"] == "ac_match_non_attivo"
    await _consenso(ac)
    await S.inizia_match(m["id"], G)
    await S.revoca_consenso(ME, ac.t["id"], "anticheat")
    r = await _post(ac, "/api/ac/verdetto", {"match": m["id"], "segnali": []})
    assert r.status == 409 and (await r.json())["errore"] == "ac_consenso_mancante"
    assert await ac.ac_repo.verdetti_match(m["id"]) == []


async def test_verdetto_sospetto_salva_mette_in_coda_e_avvisa_l_owner(ac):
    await _consenso(ac)
    m = await _match_in_corso(ac)
    await S.inizia_match(m["id"], G)
    r = await _post(ac, "/api/ac/verdetto", {"match": m["id"], "versione_client": "1.0",
                                            "segnali": [{"tipo": "firme", "dettaglio": "cheatengine.exe", "gravita": 3}]})
    assert r.status == 200 and (await r.json()) == {"esito": "sospetto", "segnalato": True}
    assert len(ac.avvisi) == 1 and "Coppa" in ac.avvisi[0] and "cheatengine" not in ac.avvisi[0]
    r = await _post(ac, "/api/ac/verdetto", {"match": m["id"], "segnali": [{"tipo": "overlay", "gravita": 1}]})
    assert (await r.json()) == {"esito": "pulito", "segnalato": False} and len(ac.avvisi) == 1


async def test_verdetto_storto_400_corpo_grande_413_e_limite(ac):
    await _consenso(ac)
    m = await _match_in_corso(ac)
    await S.inizia_match(m["id"], G)
    assert (await _post(ac, "/api/ac/verdetto", {"match": m["id"], "segnali": [{"tipo": "tastiera", "gravita": 1}]})).status == 400
    grande = await ac.client.post("/api/ac/verdetto", data=b"{" + b" " * 9000 + b"}", headers=_auth(ac))
    assert grande.status == 413
    stati = [(await _post(ac, "/api/ac/verdetto", {"match": m["id"], "segnali": []})).status for _ in range(14)]
    assert stati.count(429) >= 2


async def _con_registrazione(ac):
    """Un match in corso con il consenso del modulo `registrazione` di ME, che è anche l'organizzatore (quindi moderatore)."""
    await ac.ac_repo._pool.execute("UPDATE tornei SET organizzatore_id = $2 WHERE id = $1", ac.t["id"], ME)
    m = await _match_in_corso(ac)
    await S.accetta_consenso(ME, ac.t["id"], ac.t["versione_informativa"], False, modulo="registrazione", durata_minuti=60)
    await S.accetta_consenso(ME, ac.t["id"], ac.t["versione_informativa"], False)
    await S.inizia_match(m["id"], G)
    return m


async def _oggetto_verificato(ac, m, numero, sha):
    """Il pezzo «caricato e già controllato sull'oggetto» (il controllo vero è in test_ac_spazio)."""
    r = ac.ac_repo
    await r.prenota_oggetto(m["id"], ME, numero, ac.t["id"], "s3", "k", 1, "a" * 64)
    await r.segna_oggetto(m["id"], ME, numero, "verificato", sha)


async def test_registrazione_impronta_richiesta_stato_e_caricamento(ac):
    m = await _con_registrazione(ac)
    sha = "a" * 64
    r = await _post(ac, "/api/ac/registrazione/impronta", {"match": m["id"], "numero": 0, "sha256": sha})
    assert r.status == 200 and (await r.json()) == {"esito": "nuova"}
    r = await _post(ac, "/api/ac/registrazione/impronta", {"match": m["id"], "numero": 0, "sha256": "b" * 64})
    assert r.status == 409 and (await r.json())["errore"] == "ac_impronta_diversa"
    assert (await _post(ac, "/api/ac/registrazione/impronta", {"match": m["id"], "numero": 1, "sha256": "zz"})).status == 400
    assert (await ac.client.get(f"/api/ac/registrazione/richiesta/{m['id']}", headers=_auth(ac))).status == 404
    r = await _post(ac, "/api/ac/registrazione/richiesta", {"match": m["id"], "giocatore": ME, "motivo": "controllo"})
    assert r.status == 200 and (await r.json())["stato"] == "in_attesa"
    st = await (await ac.client.get(f"/api/ac/registrazione/richiesta/{m['id']}", headers=_auth(ac))).json()
    assert st["pezzi_attesi"] == 1 and st["pezzi_mancanti"] == [0] and st["motivo"] == "controllo"
    await _oggetto_verificato(ac, m, 0, sha)
    r = await _post(ac, "/api/ac/registrazione/caricamento", {"match": m["id"], "numero": 0, "sha256": sha})
    assert (await r.json()) == {"esito": "completata"}


async def test_registrazione_pezzo_diverso_avvisa_il_moderatore_e_senza_token_401(ac):
    m = await _con_registrazione(ac)
    await _post(ac, "/api/ac/registrazione/impronta", {"match": m["id"], "numero": 0, "sha256": "a" * 64})
    await _post(ac, "/api/ac/registrazione/richiesta", {"match": m["id"], "giocatore": ME, "motivo": "controllo"})
    inviati = []

    async def fetch_user(uid):
        async def manda(testo, **_):
            inviati.append((uid, testo))
        return type("U", (), {"send": staticmethod(manda)})()

    ac.bot.fetch_user = fetch_user
    await _oggetto_verificato(ac, m, 0, "c" * 64)
    r = await _post(ac, "/api/ac/registrazione/caricamento", {"match": m["id"], "numero": 0, "sha256": "c" * 64})
    assert (await r.json()) == {"esito": "diverso"} and len(inviati) == 1 and inviati[0][0] == ME
    for percorso in ("impronta", "richiesta", "regola", "caricamento"):
        assert (await ac.client.post(f"/api/ac/registrazione/{percorso}", json={})).status == 401
    assert (await ac.client.get(f"/api/ac/registrazione/richiesta/{m['id']}")).status == 401


async def test_registrazione_regola_del_torneo(ac):
    await _con_registrazione(ac)
    r = await _post(ac, "/api/ac/registrazione/regola", {"torneo": ac.t["id"], "da_turno": 2, "giorni": 10})
    assert r.status == 200
    riga = await ac.ac_repo.torneo(ac.t["id"])
    assert (riga["registrazione_da_turno"], riga["registrazione_giorni"]) == (2, 10)
    assert (await _post(ac, "/api/ac/registrazione/regola", {"torneo": ac.t["id"], "da_turno": 0})).status == 400


async def test_modulo_anticheat_non_disponibile_409_e_di_base_il_modulo_tornei(ac, monkeypatch):
    monkeypatch.delenv("AC_MODULO_DISPONIBILE")
    await S.iscrivi(ac.t["id"], G, ME)
    dati = {"torneo": ac.t["id"], "versione": ac.t["versione_informativa"], "invio_partner": False}
    r = await _post(ac, "/api/ac/consenso", {**dati, "modulo": "anticheat"})
    assert r.status == 409 and (await r.json())["errore"] == "ac_modulo_non_disponibile"
    assert (await _post(ac, "/api/ac/consenso", dati)).status == 200  # senza modulo: tornei
    assert await ac.ac_repo.ultimo_consenso(ME, ac.t["id"], "tornei") is not None
    assert (await (await ac.client.delete(f"/api/ac/consenso/{ac.t['id']}", headers=_auth(ac))).json()) == {"revocato": True}
