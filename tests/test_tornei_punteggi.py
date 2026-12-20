"""
tests/test_tornei_punteggi.py
=============================
Punteggi e classifiche dei tornei (D164): calendario, risultato da tre fonti (ufficiale del gioco, capitano con screenshot e conferma
dell'avversario, decisione dei moderatori), classifica dai soli risultati confermati, avanzamento a eliminazione, diretta.
"""

import json

import pytest

from core import iyokai_ac_servizio as S
from core import tornei_punteggi_servizio as T
from core.iyokai_ac_logic import ErroreAC
from core.repositories.tornei_repo import TorneiRepository

G, ORG = 900, 1
A, B, C, D, E = 21, 22, 23, 24, 25
SHOT = "https://cdn.discordapp.com/attachments/1/2/x.png"
CS2 = {"map": {"phase": "gameover", "team_ct": {"score": 13}, "team_t": {"score": 5}}}


@pytest.fixture
def repo(clean_db, monkeypatch):
    r = TorneiRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr(S, "repo", r)
    monkeypatch.setattr(T, "repo", r)
    monkeypatch.setattr(T, "ascoltatori", [])
    return r


async def _torneo(giocatori):
    t = await S.crea_torneo(G, ORG, "Coppa", "CS2")
    await S.imposta_stato(t["id"], G, "aperto")
    for g in giocatori:
        await S.iscrivi(t["id"], G, g)
    return t


async def _in_corso(repo, t, a=A, b=B):
    m = await repo.crea_match_turno(t["id"], "M", 1, [a, b])
    await repo.cambia_stato_match(m["id"], "programmato", "in_corso")
    return m


def _p(a=3, b=1):
    return {str(A): a, str(B): b}


async def test_calendario_girone_e_eliminazione(repo):
    t = await _torneo([A, B, C, D])
    assert await T.genera_calendario(t["id"], G, "girone") == 6
    with pytest.raises(ErroreAC) as e:
        await T.genera_calendario(t["id"], G, "girone")
    assert e.value.chiave == "ac_calendario_esiste"
    t2 = await _torneo([A, B, C, D, E])
    assert await T.genera_calendario(t2["id"], G, "eliminazione") == 1  # 3 passano di diritto, uno scontro
    assert (await repo.torneo(t2["id"]))["formato"] == "eliminazione"
    for storto, chiave in (("boh", "ac_formato_sconosciuto"),):
        t3 = await _torneo([A, B])
        with pytest.raises(ErroreAC) as e:
            await T.genera_calendario(t3["id"], G, storto)
        assert e.value.chiave == chiave
    t4 = await _torneo([A])
    with pytest.raises(ErroreAC) as e:
        await T.genera_calendario(t4["id"], G, "girone")
    assert e.value.chiave == "ac_pochi_iscritti"
    with pytest.raises(ErroreAC):
        await T.genera_calendario(t["id"], G + 1, "girone")


async def test_dichiarato_dal_capitano_conta_solo_dopo_la_conferma_dell_avversario(repo):
    t = await _torneo([A, B])
    m = await _in_corso(repo, t)
    riga = await T.dichiara_risultato(A, m["id"], _p(), "capitano", SHOT)
    assert riga["stato"] == "in_attesa" and riga["screenshot"] == SHOT
    assert (await T.classifica_torneo(t["id"]))["righe"][0]["giocati"] == 0  # non conta ancora
    with pytest.raises(ErroreAC) as e:  # chi l'ha dichiarato non si conferma da solo
        await T.conferma_risultato(A, m["id"])
    assert e.value.chiave == "ac_niente_da_confermare"
    with pytest.raises(ErroreAC):  # un estraneo non conferma
        await T.conferma_risultato(99, m["id"])
    visti = []

    async def ascolta(torneo_id):
        visti.append(torneo_id)

    T.ascoltatori.append(ascolta)
    await T.conferma_risultato(B, m["id"])
    cl = await T.classifica_torneo(t["id"])
    assert [(r["giocatore"], r["punti"]) for r in cl["righe"]] == [(str(A), 3), (str(B), 0)]
    assert visti == [t["id"]] and (await repo.match(m["id"]))["stato"] == "chiuso"  # iYokai AC si ferma col match
    with pytest.raises(ErroreAC) as e:
        await T.dichiara_risultato(B, m["id"], _p(0, 9), "capitano", SHOT)
    assert e.value.chiave == "ac_risultato_gia_chiuso"


async def test_risultato_chiuso_tra_la_lettura_e_la_scrittura_si_rifiuta(repo, monkeypatch):
    """Se il risultato si chiude mentre si dichiara, la scrittura non passa (RETURNING vuoto): si dice, non si finge riuscita."""
    t = await _torneo([A, B])
    m = await _in_corso(repo, t)
    await T.dichiara_risultato(A, m["id"], _p(), "capitano", SHOT)
    await T.conferma_risultato(B, m["id"])
    vero, letture = repo.risultato, []

    async def letto_prima_della_conferma(match_id):
        letture.append(match_id)
        return None if len(letture) == 1 else await vero(match_id)

    monkeypatch.setattr(repo, "risultato", letto_prima_della_conferma)
    with pytest.raises(ErroreAC) as e:
        await T.dichiara_risultato(B, m["id"], _p(0, 9), "capitano", SHOT)
    assert e.value.chiave == "ac_risultato_gia_chiuso"
    assert json.loads((await vero(m["id"]))["punteggi"]) == {str(k): v for k, v in _p().items()}


async def test_controlli_sulla_dichiarazione(repo):
    t = await _torneo([A, B, C])
    m = await _in_corso(repo, t)
    prog = await repo.crea_match_turno(t["id"], "P", 1, [A, C])
    for kw, chiave in (({"punteggi": _p(), "screenshot": "https://evil.example/x.png"}, "ac_screenshot_mancante"),
                       ({"punteggi": _p(), "screenshot": ""}, "ac_screenshot_mancante"),
                       ({"punteggi": {str(A): 3}, "screenshot": SHOT}, "ac_punteggi_non_validi"),
                       ({"punteggi": {str(A): -1, str(B): 1}, "screenshot": SHOT}, "ac_punteggi_non_validi")):
        with pytest.raises(ErroreAC) as e:
            await T.dichiara_risultato(A, m["id"], kw["punteggi"], "capitano", kw["screenshot"])
        assert e.value.chiave == chiave
    with pytest.raises(ErroreAC) as e:
        await T.dichiara_risultato(C, m["id"], _p(), "capitano", SHOT)  # non gioca in quel match
    assert e.value.chiave == "ac_match_non_attivo"
    with pytest.raises(ErroreAC) as e:
        await T.dichiara_risultato(A, prog["id"], {str(A): 1, str(C): 0}, "capitano", SHOT)  # match non ancora iniziato
    assert e.value.chiave == "ac_match_stato"
    with pytest.raises(ErroreAC):
        await T.dichiara_risultato(A, m["id"], _p(), "inventata", SHOT)
    assert await repo.risultato(m["id"]) is None


async def test_due_rapporti_ufficiali_coincidenti_confermano_da_soli(repo):
    t = await _torneo([A, B])
    m = await _in_corso(repo, t)
    sq = {"ct": A, "t": B}
    r = await T.risultato_ufficiale(A, m["id"], "cs2_gsi", CS2, sq)
    assert r["stato"] == "in_attesa" and r["fonte"] == "ufficiale"
    r = await T.risultato_ufficiale(B, m["id"], "cs2_gsi", CS2, sq)
    assert r["stato"] == "confermato"
    assert (await T.classifica_torneo(t["id"]))["righe"][0]["punti"] == 3


async def test_rapporti_ufficiali_diversi_restano_in_attesa(repo):
    t = await _torneo([A, B])
    m = await _in_corso(repo, t)
    await T.risultato_ufficiale(A, m["id"], "cs2_gsi", CS2, {"ct": A, "t": B})
    r = await T.risultato_ufficiale(B, m["id"], "cs2_gsi", CS2, {"ct": B, "t": A})  # ognuno dice di essere il vincitore
    assert r["stato"] == "in_attesa"
    for payload, sq in (({"map": {"phase": "live"}}, {"ct": A, "t": B}), (CS2, {"ct": A}), (CS2, "x")):
        with pytest.raises(ErroreAC):
            await T.risultato_ufficiale(A, m["id"], "cs2_gsi", payload, sq)
    with pytest.raises(ErroreAC):
        await T.risultato_ufficiale(A, m["id"], "sconosciuta", CS2, {"ct": A, "t": B})


async def test_contestazione_e_decisione_dei_moderatori(repo):
    t = await _torneo([A, B])
    m = await _in_corso(repo, t)
    await T.dichiara_risultato(A, m["id"], _p(), "capitano", SHOT)
    with pytest.raises(ErroreAC):
        await T.contesta_risultato(B, m["id"], "  ")  # senza motivo
    await T.contesta_risultato(B, m["id"], "Non è il punteggio vero `x`")
    riga = await repo.risultato(m["id"])
    assert riga["stato"] == "contestato" and riga["motivo"] == "Non è il punteggio vero 'x'" and riga["contestato_da"] == B
    assert (await T.classifica_torneo(t["id"]))["righe"][0]["giocati"] == 0  # contestato non conta
    with pytest.raises(ErroreAC) as e:
        await T.decidi_risultato(1, m["id"], _p(1, 3), "", G)
    assert e.value.chiave == "ac_motivo_mancante"
    with pytest.raises(ErroreAC):
        await T.decidi_risultato(1, m["id"], _p(1, 3), "Visto il video", G + 1)  # altro server
    await T.decidi_risultato(1, m["id"], _p(1, 3), "Visto il video", G)
    riga = await repo.risultato(m["id"])
    assert (riga["stato"], riga["fonte"], riga["deciso_da"], riga["motivo"]) == ("deciso", "moderatori", 1, "Visto il video")
    assert (await T.classifica_torneo(t["id"]))["righe"][0]["giocatore"] == str(B)
    with pytest.raises(ErroreAC):
        await T.dichiara_risultato(A, m["id"], _p(), "capitano", SHOT)  # una decisione non si sovrascrive


async def test_eliminazione_crea_il_turno_dopo_con_i_vincitori(repo):
    t = await _torneo([A, B, C])
    assert await T.genera_calendario(t["id"], G, "eliminazione") == 1  # A passa di diritto, B contro C
    match = await repo.match_del_torneo(t["id"])
    m = match[0]
    await repo.cambia_stato_match(m["id"], "programmato", "in_corso")
    giocatori = await repo.giocatori_match(m["id"])
    x, y = giocatori
    with pytest.raises(ErroreAC) as e:  # a eliminazione niente pareggio
        await T.dichiara_risultato(x, m["id"], {str(x): 2, str(y): 2}, "capitano", SHOT)
    assert e.value.chiave == "ac_punteggi_non_validi"
    await T.dichiara_risultato(x, m["id"], {str(x): 2, str(y): 0}, "capitano", SHOT)
    await T.conferma_risultato(y, m["id"])
    turno2 = [mm for mm in await repo.match_del_torneo(t["id"]) if mm["turno"] == 2]
    assert len(turno2) == 1 and sorted(await repo.giocatori_match(turno2[0]["id"])) == sorted([x, A])


async def test_la_diretta_manda_la_classifica_agli_ascoltatori_e_ha_un_tetto(repo):
    t = await _torneo([A, B])
    m = await _in_corso(repo, t)
    coda = T.diretta.iscriviti(t["id"])
    await T.dichiara_risultato(A, m["id"], _p(), "capitano", SHOT)
    await T.conferma_risultato(B, m["id"])
    dati = coda.get_nowait()
    assert dati["righe"][0]["punti"] == 3 and json.dumps(dati)
    T.diretta.togli(t["id"], coda)
    assert T.diretta.iscriviti(t["id"]) is not None
    code = [T.diretta.iscriviti(1) for _ in range(T.MAX_ASCOLTATORI)]
    assert None in code[-2:] or T.diretta.iscriviti(2) is None
