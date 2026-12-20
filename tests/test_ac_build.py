"""
tests/test_ac_build.py
======================
iYokai AC immacolato (#179, D172, D197): riserva di varianti del driver (scelta a caso, ritiro immediato), una build per download,
chiave del torneo registrata con il segreto della build, impronte di quel torneo e di quel giocatore soltanto, manomissione distinta
dalla copia trovata, rapporto finale della pulizia.
"""

import base64
import json

import pytest

from core import ac_build_logic as BL
from core import ac_build_servizio as B
from core import ac_controllo as C
from core import iyokai_ac_servizio as S
from core import rilasci
from core.iyokai_ac_logic import ErroreAC
from tests.support.ac_firma_finta import (AMB_BUILD, OWNER, PC, PREDEFINITA, VARIANTI_PROVA, PcFinto, firma_sessione, firmato,
                                          manifesto_build, prepara_build, prepara_sessione, variante_di_prova)
from tests.test_ac_rapporto import _abi2
from tests.test_ac_rischio import _in_corso
from tests.test_iyokai_ac import AMB, _pronto, repo  # noqa: F401

D0 = VARIANTI_PROVA[PREDEFINITA][0]


# ------------------------------------------------------------------ regole pure
def test_variante_come_il_servizio_e_manifesto_valido():
    m, f = manifesto_build(5, 11, PREDEFINITA)
    assert BL.manifesto_valido(m) and rilasci.firma_valida(m, f, rilasci.chiave_da_testo(AMB_BUILD["RILASCI_CHIAVE_PUBBLICA"]))
    assert m["variante"] == BL.variante(m["driver"], m["servizio"])
    for guasto in ({"variante": "00" * 32}, {"utente": "0"}, {"tipo": "altro"}, {"chiave_build": "x"}, {"data": "2026-13-01"},
                   {"installati": {"a": "00" * 32, "b": "11" * 32}}, {"build": "00" * 32},
                   {"contenuto": None}, {"contenuto": {"iyac.sys": "00" * 32}}, {"contenuto": {**m["contenuto"], "iyac.sys": "ff" * 32}},
                   {"contenuto": {k: v for k, v in m["contenuto"].items() if k != "installa.ps1"}}, {"contenuto": {**m["contenuto"], "../x": "00" * 32}}):
        assert not BL.manifesto_valido({**m, **guasto})


def test_lettura_della_pulizia():
    buona = {"pulizia": {"copie_trovate": [{"percorso": "D:\\Users\\*\\iyac.sys", "sha256": "ab" * 32}], "file_rimossi": 4, "al_riavvio": 1}}
    assert BL.leggi_pulizia(buona)["copie_trovate"][0]["percorso"] == "D:\\Users\\*\\iyac.sys"
    for storta in ({}, {"pulizia": {"copie_trovate": [], "file_rimossi": -1, "al_riavvio": 0}},
                   {"pulizia": {"copie_trovate": [{"percorso": "/etc/x", "sha256": "ab" * 32}], "file_rimossi": 0, "al_riavvio": 0}},
                   {"pulizia": {"copie_trovate": [{"percorso": "C:\\a\x01", "sha256": "ab" * 32}], "file_rimossi": 0, "al_riavvio": 0}}):
        assert BL.leggi_pulizia(storta) is None
    tante = {"pulizia": {"copie_trovate": [{"percorso": f"C:\\x{i}", "sha256": "ab" * 32} for i in range(BL.MAX_COPIE + 3)],
                         "file_rimossi": 0, "al_riavvio": 0}}
    assert BL.leggi_pulizia(tante)["copie_omesse"] == 3


# ------------------------------------------------------------------ riserva del driver
async def test_la_riserva_sceglie_a_caso_tra_le_attive_e_il_ritiro_e_immediato(repo):  # noqa: F811
    with pytest.raises(ErroreAC) as e:
        await B.scegli_driver()
    assert e.value.chiave == "ac_riserva_vuota"
    from datetime import datetime, timezone
    shas = [f"{i:064x}" for i in range(1, 6)]
    for s in shas:
        assert await B.registra_variante_driver(s, "2027-01", datetime.now(timezone.utc))
    assert not await B.registra_variante_driver(shas[0], "2027-01", datetime.now(timezone.utc))
    scelte = {await B.scegli_driver() for _ in range(60)}
    assert len(scelte) >= 3 and scelte <= set(shas)
    assert await B.ritira_variante_driver(shas[0], "studiata")
    assert shas[0] not in {await B.scegli_driver() for _ in range(40)}
    with pytest.raises(ErroreAC):
        await B.registra_variante_driver("xyz", "2027-01", datetime.now(timezone.utc))


# ------------------------------------------------------------------ download: una build nuova ogni volta
async def _torneo_ac(repo, utente=11):  # noqa: F811
    t, m = await _pronto()
    await repo._pool.execute("UPDATE tornei SET ac_richiesto = TRUE WHERE id = $1", t["id"])
    await S.accetta_consenso(utente, t["id"], t["versione_informativa"], False, modulo="anticheat", ambiente=AMB)
    return t, m


async def test_il_pacchetto_mette_in_coda_poi_da_la_build_una_volta_sola(repo):  # noqa: F811
    from datetime import datetime, timezone
    t, _ = await _torneo_ac(repo)
    await B.registra_variante_driver(D0, "2026-12", datetime.now(timezone.utc))
    with pytest.raises(ErroreAC) as e:
        await B.pacchetto(11, t["id"])
    assert e.value.chiave == "ac_build_non_pronta"
    coda = await repo.richieste_build_in_coda()
    assert [(r["torneo_id"], r["user_id"], r["sha_driver"]) for r in coda] == [(t["id"], 11, D0)]
    m, f = manifesto_build(t["id"], 11, PREDEFINITA)
    await B.registra_build(m, f, AMB_BUILD)
    p = await B.pacchetto(11, t["id"])
    assert p["manifesto"] == m and p["firma"] == f and len(p["nonce"]) == 64
    with pytest.raises(ErroreAC) as e:  # il secondo download vuole una build nuova
        await B.pacchetto(11, t["id"])
    assert e.value.chiave == "ac_build_non_pronta"


async def test_una_build_non_richiesta_o_storta_o_di_un_driver_ritirato_non_entra(repo):  # noqa: F811
    from datetime import datetime, timezone
    t, _ = await _torneo_ac(repo)
    await B.registra_variante_driver(D0, "2026-12", datetime.now(timezone.utc))
    m, f = manifesto_build(t["id"], 11, PREDEFINITA)
    with pytest.raises(ErroreAC) as e:
        await B.registra_build(m, f, AMB_BUILD)
    assert e.value.chiave == "ac_build_non_richiesta"
    await repo.chiedi_build(t["id"], 11, D0)
    for manifesto, firma_, amb in ((m, f, {}), ({**m, "data": "2026-01-02"}, f, AMB_BUILD),
                                   (m, base64.b64encode(OWNER.sign(b"altro")).decode(), AMB_BUILD)):
        with pytest.raises(ErroreAC) as e:
            await B.registra_build(manifesto, firma_, amb)
        assert e.value.chiave == "ac_build_non_valida"
    await B.ritira_variante_driver(D0, "aggirata")
    with pytest.raises(ErroreAC) as e:
        await B.registra_build(m, f, AMB_BUILD)
    assert e.value.chiave == "ac_variante_ritirata"


async def test_senza_consenso_o_senza_ac_niente_pacchetto(repo):  # noqa: F811
    t, _ = await _pronto(consenso=False)
    with pytest.raises(ErroreAC) as e:
        await B.pacchetto(11, t["id"])
    assert e.value.chiave == "ac_build_non_ammessa"   # il torneo non chiede l'AC
    await repo._pool.execute("UPDATE tornei SET ac_richiesto = TRUE WHERE id = $1", t["id"])
    with pytest.raises(ErroreAC) as e:
        await B.pacchetto(11, t["id"])
    assert e.value.chiave == "ac_consenso_mancante"
    with pytest.raises(ErroreAC) as e:
        await B.pacchetto(99, t["id"])   # non iscritto
    assert e.value.chiave == "ac_build_non_ammessa"


# ------------------------------------------------------------------ chiave del torneo e manomissione
@pytest.fixture
def segnali(monkeypatch):
    chiamate = []

    async def avvisa(torneo_id, user_id, tipo, dati):
        chiamate.append((tipo, dati))

    monkeypatch.setattr(C, "_segnali", [])
    C.al_segnale(avvisa)
    return chiamate


@pytest.fixture
def escluse(monkeypatch):
    chiamate = []

    async def escludi(man):
        chiamate.append(man)

    monkeypatch.setattr(C, "_esclusioni", [])
    C.al_manomissione(escludi)
    return chiamate


async def test_la_sessione_vuole_la_firma_del_segreto_della_build(repo, escluse):  # noqa: F811
    t, _ = await _torneo_ac(repo)
    await prepara_build(t["id"], 11)
    sfida = (await S.emetti_nonce(11))["nonce"]
    corpo = {"torneo": t["id"], "sfida": sfida, "chiave": PC.chiave, "fornitore": "tpm", "build": PREDEFINITA,
             "firma_build": firma_sessione(PREDEFINITA, t["id"], sfida, PcFinto().chiave)}   # firma su un'altra chiave
    with pytest.raises(ErroreAC) as e:
        await B.registra_sessione(11, corpo)
    assert e.value.chiave == "ac_manomissione" and escluse[0].causa == "firma_non_valida" and escluse[0].nuova
    assert escluse[0].motivo == C.MOTIVO_FISSO
    await prepara_sessione(t["id"], 11)   # dopo, con la firma giusta, la chiave si registra; l'esclusione non riparte
    assert (await repo.sessione_ac(t["id"], 11))["chiave"] == PC.chiave and len(escluse) == 1


async def test_la_sfida_vale_una_volta(repo, escluse):  # noqa: F811
    t, _ = await _torneo_ac(repo)
    await prepara_sessione(t["id"], 11)
    sfida = (await S.emetti_nonce(11))["nonce"]
    corpo = {"torneo": t["id"], "sfida": sfida, "chiave": PC.chiave, "fornitore": "tpm", "build": PREDEFINITA,
             "firma_build": firma_sessione(PREDEFINITA, t["id"], sfida, PC.chiave)}
    await B.registra_sessione(11, corpo)
    with pytest.raises(ErroreAC) as e:
        await B.registra_sessione(11, corpo)
    assert e.value.chiave == "ac_sessione_non_valida" and escluse == []


@pytest.mark.parametrize("caso,causa", [("altro_giocatore", "altro_giocatore"), ("sconosciuta", "file_alterato"),
                                        ("altro_torneo", "altro_torneo")])
async def test_impronte_che_non_sono_della_build_in_uso_sono_manomissioni(repo, escluse, caso, causa):  # noqa: F811
    m = await _in_corso(repo)
    torneo_id = m["torneo_id"]
    await prepara_sessione(torneo_id, 11)
    r = _abi2()
    if caso == "altro_giocatore":
        await prepara_build(torneo_id, 12, variante_di_prova(31))
        r["driver"]["variante"] = variante_di_prova(31)
    elif caso == "sconosciuta":
        r["driver"]["variante"] = "ee" * 32
    else:
        t2, _ = await _pronto()
        await prepara_build(t2["id"], 11, variante_di_prova(34))
        r["driver"]["variante"] = variante_di_prova(34)
    r["nonce"] = (await S.emetti_nonce(11))["nonce"]
    with pytest.raises(ErroreAC) as e:
        await S.registra_rapporto(11, {"match": m["id"], "risposta": PC.risposta(r)}, AMB)
    assert e.value.chiave == "ac_manomissione" and [x.causa for x in escluse] == [causa]
    assert await repo.verdetti_match(m["id"]) == []   # niente si salva
    assert (await repo.manomissione(torneo_id, 11))["causa"] == causa


async def test_una_firma_rotta_sul_rapporto_e_manomissione_una_chiave_vecchia_no(repo, escluse):  # noqa: F811
    m = await _in_corso(repo)
    dati = await firmato(m["id"], _abi2())
    dati["risposta"] = dati["risposta"].replace("1780000000", "1780000009", 1)
    esito = await S.registra_rapporto(11, dati, AMB)
    assert esito["non_firmato"] == "firma" and escluse[0].causa == "firma_non_valida"
    nonce = (await S.emetti_nonce(11))["nonce"]
    esito = await S.registra_rapporto(11, {"match": m["id"], "risposta": PcFinto().risposta({**_abi2(), "nonce": nonce})}, AMB)
    assert esito["non_firmato"] == "chiave" and len(escluse) == 1   # chiave non registrata (PC riavviato): si registra di nuovo


async def test_a_torneo_chiuso_la_sessione_non_si_registra(repo):  # noqa: F811
    t, _ = await _torneo_ac(repo)
    await prepara_build(t["id"], 11)
    await repo._pool.execute("UPDATE tornei SET stato = 'chiuso' WHERE id = $1", t["id"])
    sfida = (await S.emetti_nonce(11))["nonce"]
    with pytest.raises(ErroreAC) as e:
        await B.registra_sessione(11, {"torneo": t["id"], "sfida": sfida, "chiave": PC.chiave, "fornitore": "tpm", "build": PREDEFINITA,
                                       "firma_build": firma_sessione(PREDEFINITA, t["id"], sfida, PC.chiave)})
    assert e.value.chiave == "ac_build_non_ammessa"


# ------------------------------------------------------------------ pulizia finale
def _pulizia(copie=()):
    return {**_abi2(), "pulizia": {"copie_trovate": list(copie), "file_rimossi": 7, "al_riavvio": 1, "riavvio_necessario": True}}


async def test_la_pulizia_vale_a_torneo_chiuso_toglie_la_chiave_e_conta_una_volta(repo):  # noqa: F811
    t, _ = await _torneo_ac(repo)
    await prepara_sessione(t["id"], 11)
    await repo._pool.execute("UPDATE tornei SET stato = 'chiuso' WHERE id = $1", t["id"])
    copia = {"percorso": "D:\\giochi\\iyac.sys", "sha256": D0}
    in_uso = {"percorso": "D:\\Users\\*\\a.bin", "sha256": D0}
    r = _pulizia([copia])
    r["pulizia"]["copie_non_tolte"] = [in_uso]
    r["driver"]["variante"] = PREDEFINITA
    r["nonce"] = (await S.emetti_nonce(11))["nonce"]
    esito = await B.registra_pulizia(11, {"torneo": t["id"], "risposta": PC.risposta(r)})
    attese = [{**copia, "tolta": True}, {**in_uso, "tolta": False}]
    assert esito["nuova"] and esito["esito"] == C.ESITO_COPIA and esito["copie_trovate"] == attese and esito["copie_non_tolte"] == 1
    assert await repo.sessione_ac(t["id"], 11) is None    # la chiave del torneo non vale più
    riga = await repo._pool.fetchrow("SELECT * FROM ac_pulizie WHERE torneo_id = $1", t["id"])
    assert json.loads(riga["copie_trovate"]) == attese and riga["file_rimossi"] == 7
    r["nonce"] = (await S.emetti_nonce(11))["nonce"]
    with pytest.raises(ErroreAC):   # chiave cancellata: un secondo rapporto non entra
        await B.registra_pulizia(11, {"torneo": t["id"], "risposta": PC.risposta(r)})


async def test_una_pulizia_senza_sezione_o_con_un_altra_chiave_si_rifiuta(repo):  # noqa: F811
    t, _ = await _torneo_ac(repo)
    await prepara_sessione(t["id"], 11)
    r = _abi2()
    r["driver"]["variante"] = PREDEFINITA
    r["nonce"] = (await S.emetti_nonce(11))["nonce"]
    with pytest.raises(ErroreAC) as e:
        await B.registra_pulizia(11, {"torneo": t["id"], "risposta": PC.risposta(r)})
    assert e.value.chiave == "ac_pulizia_non_valida"
    r = _pulizia()
    r["nonce"] = (await S.emetti_nonce(11))["nonce"]
    with pytest.raises(ErroreAC) as e:
        await B.registra_pulizia(11, {"torneo": t["id"], "risposta": PcFinto().risposta(r)})
    assert e.value.chiave == "ac_pulizia_non_valida"


# ------------------------------------------------------------------ rotte
from tests.test_desktop_api import ME, _auth  # noqa: E402
from tests.test_iyokai_ac_api import _post, ac, mondo  # noqa: E402,F401


async def test_le_rotte_nuove_vogliono_il_token_e_rispondono_coi_codici(ac):  # noqa: F811
    for metodo, percorso in (("get", "/api/ac/pacchetto?torneo=1"), ("post", "/api/ac/sessione"), ("post", "/api/ac/pulizia")):
        assert (await getattr(ac.client, metodo)(percorso)).status == 401
    r = await ac.client.get("/api/ac/pacchetto?torneo=abc", headers=_auth(ac))
    assert r.status == 400
    r = await ac.client.get(f"/api/ac/pacchetto?torneo={ac.t['id']}", headers=_auth(ac))
    assert r.status == 409 and (await r.json())["errore"] == "ac_build_non_ammessa"
    r = await _post(ac, "/api/ac/sessione", {"torneo": ac.t["id"]})
    assert r.status == 400 and (await r.json())["errore"] == "ac_sessione_non_valida"
    r = await _post(ac, "/api/ac/pulizia", {"torneo": ac.t["id"], "risposta": "x"})
    assert r.status == 400 and (await r.json())["errore"] == "ac_pulizia_non_valida"
    assert ME


# ------------------------------------------------------------------ D187: ricambio del servizio e domande a sorpresa
async def test_dopo_la_sessione_la_prossima_build_e_in_coda_con_lo_stesso_driver(repo):  # noqa: F811
    t, _ = await _torneo_ac(repo)
    await prepara_sessione(t["id"], 11)
    coda = [r for r in await repo.richieste_build_in_coda(50) if r["torneo_id"] == t["id"] and r["user_id"] == 11]
    assert [r["sha_driver"] for r in coda] == [D0]


async def test_una_build_non_ricambiata_in_tempo_non_vale_piu_ma_non_e_manomissione(repo, escluse):  # noqa: F811
    t, _ = await _torneo_ac(repo)
    await prepara_sessione(t["id"], 11)
    sessione = await repo.sessione_ac(t["id"], 11)
    await B.controlla_impronta(t["id"], 11, sessione, PREDEFINITA)
    await repo._pool.execute("UPDATE ac_build SET scaricata_il = now() - make_interval(secs => $2) WHERE id = $1", sessione["build_id"],
                             float(B.ROTAZIONE_S + B.TOLLERANZA_ROTAZIONE_S + 60))
    with pytest.raises(ErroreAC) as e:
        await B.controlla_impronta(t["id"], 11, await repo.sessione_ac(t["id"], 11), PREDEFINITA)
    assert e.value.chiave == "ac_build_scaduta" and escluse == []


async def test_la_domanda_a_sorpresa_vuole_la_build_della_sessione_e_arriva_a_caso(repo, escluse):  # noqa: F811
    from tests.support.ac_firma_finta import firma_domanda
    t, _ = await _torneo_ac(repo)
    with pytest.raises(ErroreAC) as e:
        await B.domanda(11, t["id"])
    assert e.value.chiave == "ac_sessione_assente"
    await prepara_sessione(t["id"], 11)
    d = (await B.domanda(11, t["id"]))["domanda"]
    assert d["entro_ms"] == B.RISPOSTA_MAX_MS and len(d["sfida"]) == 64
    attesa = await B.domanda(11, t["id"])
    assert attesa["domanda"] is None and 0 < attesa["tra"] <= B.DOMANDA_MAX_S + 1
    esito = await B.risposta(11, {"id": d["id"], "firma": firma_domanda(PREDEFINITA, t["id"], d["sfida"])})
    assert esito["esito"] == "giusta" and esito["ms"] >= 0 and escluse == []
    with pytest.raises(ErroreAC):   # una volta sola
        await B.risposta(11, {"id": d["id"], "firma": firma_domanda(PREDEFINITA, t["id"], d["sfida"])})


async def test_una_risposta_sbagliata_e_manomissione(repo, escluse):  # noqa: F811
    from tests.support.ac_firma_finta import firma_domanda
    t, _ = await _torneo_ac(repo)
    await prepara_sessione(t["id"], 11)
    d = (await B.domanda(11, t["id"]))["domanda"]
    with pytest.raises(ErroreAC) as e:   # firmata da un'altra build (un servizio emulato senza il segreto vero)
        await B.risposta(11, {"id": d["id"], "firma": firma_domanda(variante_di_prova(2), t["id"], d["sfida"])})
    assert e.value.chiave == "ac_manomissione" and escluse[0].causa == "firma_non_valida"


async def test_le_risposte_tardive_sono_un_segnale_allo_staff_mai_un_esclusione(repo, escluse, segnali):  # noqa: F811
    from tests.support.ac_firma_finta import firma_domanda
    t, _ = await _torneo_ac(repo)
    await prepara_sessione(t["id"], 11)
    for giro in range(3):   # rete persa, PC sospeso, lag: può capitare più volte in un torneo di ore
        await repo._pool.execute("UPDATE ac_domande SET emessa_il = now() - interval '1 hour' WHERE torneo_id = $1", t["id"])
        d = (await B.domanda(11, t["id"]))["domanda"]
        await repo._pool.execute("UPDATE ac_domande SET emessa_il = now() - make_interval(secs => $2) WHERE id = $1", d["id"],
                                 B.RISPOSTA_MAX_MS / 1000 + 5)
        esito = await B.risposta(11, {"id": d["id"], "firma": firma_domanda(PREDEFINITA, t["id"], d["sfida"])})
        assert esito["esito"] == "tardiva"
    assert escluse == [] and await repo.manomissione(t["id"], 11) is None
    assert [tipo for tipo, _ in segnali] == ["risposte_tardive"] * 3
    assert segnali[-1][1]["volte"] == 3 and len(segnali[-1][1]["quando"]) == 3 and segnali[-1][1]["quando"][0]["ms"] > B.RISPOSTA_MAX_MS


async def test_una_build_vecchia_della_stessa_persona_non_e_manomissione(repo, escluse, segnali):  # noqa: F811
    """Finestra del ricambio: nuova build scaricata, sessione non ancora registrata, rapporti della vecchia ancora in arrivo."""
    m = await _in_corso(repo)
    torneo_id = m["torneo_id"]
    vecchia, nuova = variante_di_prova(32), variante_di_prova(33)
    await prepara_build(torneo_id, 11, vecchia)
    await prepara_sessione(torneo_id, 11, variante=vecchia)
    await prepara_build(torneo_id, 11, nuova)          # scaricata: la sessione è ancora della vecchia
    sessione = await repo.sessione_ac(torneo_id, 11)
    await B.controlla_impronta(torneo_id, 11, sessione, vecchia)     # i rapporti della vecchia valgono ancora
    with pytest.raises(ErroreAC) as e:                 # la sessione con la vecchia non si rifà: si installa la nuova
        sfida = (await S.emetti_nonce(11))["nonce"]
        await B.registra_sessione(11, {"torneo": torneo_id, "sfida": sfida, "chiave": PC.chiave, "fornitore": "tpm", "build": vecchia,
                                       "firma_build": firma_sessione(vecchia, torneo_id, sfida, PC.chiave)})
    assert e.value.chiave == "ac_build_scaduta"
    await prepara_sessione(torneo_id, 11, variante=nuova)
    for _ in range(B.TOLLERANZA_SCADUTE):              # rapporto della vecchia arrivato dopo il ricambio: scaduta, non manomissione
        with pytest.raises(ErroreAC) as e:
            await B.controlla_impronta(torneo_id, 11, await repo.sessione_ac(torneo_id, 11), vecchia)
        assert e.value.chiave == "ac_build_scaduta"
    assert escluse == [] and await repo.manomissione(torneo_id, 11) is None
    assert segnali == [("build_scaduta", {"volte": B.TOLLERANZA_SCADUTE})]   # 1 sessione rifiutata + 5 rapporti: un solo segnale


async def test_dopo_una_manomissione_certa_il_pacchetto_resta_bloccato(repo, escluse):  # noqa: F811
    from datetime import datetime, timezone
    t, _ = await _torneo_ac(repo)
    await B.registra_variante_driver(D0, "2026-12", datetime.now(timezone.utc))
    await repo.registra_manomissione(t["id"], 11, "file_alterato", {})
    with pytest.raises(ErroreAC) as e:
        await B.pacchetto(11, t["id"])
    assert e.value.chiave == "ac_manomissione" and await repo.richieste_build_in_coda() == []


async def test_coda_e_riserva_per_lo_script_del_costruttore(repo):  # noqa: F811
    from datetime import datetime, timezone
    t, _ = await _torneo_ac(repo)
    await B.registra_variante_driver(D0, "2026-12", datetime.now(timezone.utc))
    with pytest.raises(ErroreAC):
        await B.pacchetto(11, t["id"])
    assert [(r["torneo_id"], r["user_id"], r["sha_driver"]) for r in await B.coda_richieste_build()] == [(t["id"], 11, D0)]
    assert [(r["lotto"], r["stato"], r["quante"]) for r in await B.riserva_driver()] == [("2026-12", "attiva", 1)]


# ------------------------------------------------------------------ attivazione della AIK del TPM (D205)
def _corpo_con_aik(torneo_id: int, sfida: str, area: bytes) -> dict:
    from tests import test_ac_tpm as TT

    return {"torneo": torneo_id, "sfida": sfida, "chiave": PC.chiave, "fornitore": "tpm", "build": PREDEFINITA,
            "firma_build": firma_sessione(PREDEFINITA, torneo_id, sfida, PC.chiave),
            "aik": (TT.b2b(area) + TT.b2b(b"creazione")).hex(), "ek_pub": TT.ek_blob()}


async def test_la_aik_si_attiva_solo_con_il_tpm_giusto_e_una_volta(repo):  # noqa: F811
    from core import ac_tpm_attivazione as AT
    from tests import test_ac_tpm as TT

    t, _ = await _torneo_ac(repo)
    await prepara_build(t["id"], 11)
    area = TT.tpmt_public(TT.AIK)
    esito = await B.registra_sessione(11, _corpo_con_aik(t["id"], (await S.emetti_nonce(11))["nonce"], area))
    credenziale = bytes.fromhex(esito["attivazione"])
    assert await AT.legame(t["id"], 11, PC.chiave, repo._pool) is None          # non ancora attivata
    with pytest.raises(ErroreAC):
        await B.attiva_aik(11, {"torneo": t["id"], "segreto": "0" * 64})         # segreto sbagliato
    segreto = TT._attiva_in_software(TT.EK, credenziale, TT.nome(area))        # quello che fa il TPM con l'EK
    assert await B.attiva_aik(11, {"torneo": t["id"], "segreto": segreto.hex()}) == {"aik": "attivata"}
    with pytest.raises(ErroreAC):
        await B.attiva_aik(11, {"torneo": t["id"], "segreto": segreto.hex()})    # monouso
    legata = await AT.legame(t["id"], 11, PC.chiave, repo._pool)
    assert (legata.aik_nome, legata.ek_sha256, legata.chiave) == (TT.LEGAME.aik_nome, TT.LEGAME.ek_sha256, PC.chiave)
    assert TT.valuta(TT.rapporto(), legame=legata).quote == "valida"
    riga = dict(await repo._pool.fetchrow("SELECT * FROM ac_tpm_attivazioni WHERE user_id = 11"))
    assert riga["segreto_sha256"] is None and segreto.hex() not in repr(riga)    # del segreto resta solo l'impronta, poi niente
    assert await AT.legame(t["id"], 11, "f" * 128, repo._pool) is None          # un'altra chiave del torneo: un'altra sessione
    await prepara_sessione(t["id"], 11)                                          # sessione nuova senza TPM
    assert await AT.legame(t["id"], 11, PC.chiave, repo._pool) is None


async def test_attivazione_scaduta_o_aik_che_non_e_del_tpm(repo):  # noqa: F811
    from core import ac_tpm_logic as T
    from tests import test_ac_tpm as TT

    t, _ = await _torneo_ac(repo)
    await prepara_build(t["id"], 11)
    finta = TT.tpmt_public(TT.AIK, attributi=T.ATTR_SIGN | T.ATTR_SENSITIVE_ORIGIN)   # esportabile, non ristretta
    esito = await B.registra_sessione(11, _corpo_con_aik(t["id"], (await S.emetti_nonce(11))["nonce"], finta))
    assert "attivazione" not in esito and esito["sessione"] == "registrata"
    area = TT.tpmt_public(TT.AIK)
    esito = await B.registra_sessione(11, _corpo_con_aik(t["id"], (await S.emetti_nonce(11))["nonce"], area))
    segreto = TT._attiva_in_software(TT.EK, bytes.fromhex(esito["attivazione"]), TT.nome(area))
    await repo._pool.execute("UPDATE ac_tpm_attivazioni SET scade = now() - interval '1 second' WHERE user_id = 11")
    with pytest.raises(ErroreAC):
        await B.attiva_aik(11, {"torneo": t["id"], "segreto": segreto.hex()})    # scaduta
    with pytest.raises(ErroreAC):
        await B.attiva_aik(11, "segreto")
