"""
tests/test_ac_dettagli.py
=========================
Dettagli del match per il client e classifica con i nomi (D167): avversari e squadre con il nome visibile (con ripiego), orario previsto,
regola del microfono, fine della revisione, ETag con 304, diretta in SSE con `Last-Event-ID` e limite di connessioni per persona.
"""

import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from core import ac_dettagli_servizio as D
from core import iyokai_ac_logic as L
from core import iyokai_ac_servizio as S
from core import tornei_punteggi_servizio as T
from core.iyokai_ac_logic import ErroreAC
from tests.test_ac_registrazioni import A, B, ESTRANEO, G, ORG
from tests.test_ac_spazio import repo  # noqa: F401 - fixture: stesso repository in tutti i servizi
from tests.test_desktop_api import G as GD, ME, _auth, mondo  # noqa: F401 - `mondo` è una fixture
from tests.test_iyokai_ac_api import _match_in_corso, ac, ALTRO  # noqa: F401 - `ac` è una fixture

I1, I2, I3 = 111111111111111111, 222222222222222222, 333333333333333333


def bot_con_nomi(nomi: dict[int, str], utenti: dict[int, str] | None = None):
    membri = {u: SimpleNamespace(display_name=n) for u, n in nomi.items()}
    guild = SimpleNamespace(get_member=lambda u: membri.get(u))
    persone = {u: SimpleNamespace(global_name=None, name=n) for u, n in (utenti or {}).items()}
    return SimpleNamespace(get_guild=lambda g: guild, get_user=lambda u: persone.get(u))


# ---------------------------------------------------------------- testo dei comandi
def test_squadre_da_testo():
    assert L.squadre_da_testo(f"<@{I1}> {I2}") == ([I1, I2], {})
    assert L.squadre_da_testo(f"{I1} {I2} | {I3}") == ([I1, I2, I3], {I1: 1, I2: 1, I3: 2})
    with pytest.raises(ErroreAC):  # lo stesso giocatore in due squadre
        L.squadre_da_testo(f"{I1} | {I1}")
    with pytest.raises(ErroreAC):
        L.squadre_da_testo("|".join([str(I1)] * 17))


def test_orario_da_testo():
    ora = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
    assert L.orario_da_testo("", ora) is None and L.orario_da_testo(None, ora) is None
    assert L.orario_da_testo("2026-12-07 18:30", ora) == datetime(2026, 12, 7, 18, 30, tzinfo=timezone.utc)
    assert L.orario_da_testo("2026-12-07T20:30+02:00", ora) == datetime(2026, 12, 7, 18, 30, tzinfo=timezone.utc)
    for storto in ("domani", "2020-01-01 10:00", "2040-01-01 10:00", "07/12/2026"):
        with pytest.raises(ErroreAC) as e:
            L.orario_da_testo(storto, ora)
        assert e.value.chiave == "ac_orario_non_valido"


# ---------------------------------------------------------------- dettagli del match
async def _torneo_e_match(repo_, squadre=None, previsto=None):
    t = await S.crea_torneo(G, ORG, "Coppa", "CS2")
    await S.imposta_stato(t["id"], G, "aperto")
    for g in (A, B):
        await S.iscrivi(t["id"], G, g)
    m = await S.crea_match(t["id"], G, "Finale", [A, B], squadre, previsto)
    return t, m


async def test_regole_del_torneo_microfono_e_revisione(repo):
    t, _ = await _torneo_e_match(repo)
    assert (t["microfono"], t["revisione_giorni"]) == ("facoltativo", 30)
    r = await S.imposta_regole(t["id"], G, "vietato", None)
    assert (r["microfono"], r["revisione_giorni"]) == ("vietato", 30)
    r = await S.imposta_regole(t["id"], G, None, 45)
    assert (r["microfono"], r["revisione_giorni"]) == ("vietato", 45)
    for mic, giorni in (("forse", None), (None, 0), (None, 366), (None, True), (None, "9")):
        with pytest.raises(ErroreAC) as e:
            await S.imposta_regole(t["id"], G, mic, giorni)
        assert e.value.chiave == "ac_regola_non_valida"
    with pytest.raises(ErroreAC):  # un altro server non tocca il torneo
        await S.imposta_regole(t["id"], G + 1, "richiesto", None)


async def test_dettagli_per_il_giocatore_con_nomi_e_ripiego(repo):
    previsto = datetime(2026, 12, 7, 18, 30, tzinfo=timezone.utc)
    t, m = await _torneo_e_match(repo, {A: 1, B: 2}, previsto)
    d = await D.dettagli_match(bot_con_nomi({A: "Aki"}, {B: "kitsune_b"}), A, m["id"])
    assert d["avversari"] == [{"id": str(B), "nome": "kitsune_b"}]  # B non è nel server: ripiego sul nome utente
    assert d["previsto_il"] == previsto.isoformat() and d["microfono"] == "facoltativo" and d["turno"] == 1
    assert [(s["numero"], [g["nome"] for g in s["giocatori"]]) for s in d["squadre"]] == [(1, ["Aki"]), (2, ["kitsune_b"])]
    ignoto = await D.dettagli_match(bot_con_nomi({}), A, m["id"])
    assert ignoto["avversari"] == [{"id": str(B), "nome": f"#{str(B)[-4:]}"}]
    sporco = await D.dettagli_match(bot_con_nomi({B: "`x`\u200b[a](http://x) " + "z" * 80}), A, m["id"])
    nome = sporco["avversari"][0]["nome"]
    assert "`" not in nome and "](" not in nome and "\u200b" not in nome and len(nome) <= D.MAX_NOME


async def test_con_le_squadre_gli_avversari_sono_solo_quelli_dell_altra(repo):
    t = await S.crea_torneo(G, ORG, "Coppa", "CS2")
    await S.imposta_stato(t["id"], G, "aperto")
    for u in (I1, I2, I3):
        await S.iscrivi(t["id"], G, u)
    m = await S.crea_match(t["id"], G, "Duo", [I1, I2, I3], {I1: 1, I2: 1, I3: 2})
    d = await D.dettagli_match(bot_con_nomi({}), I1, m["id"])
    assert [a["id"] for a in d["avversari"]] == [str(I3)]  # il compagno di squadra non è un avversario
    assert [a["id"] for a in (await D.dettagli_match(bot_con_nomi({}), I3, m["id"]))["avversari"]] == [str(I1), str(I2)]
    senza = await S.crea_match(t["id"], G, "Libero", [I1, I2, I3])
    assert len((await D.dettagli_match(bot_con_nomi({}), I1, senza["id"]))["avversari"]) == 2


async def test_dettagli_senza_squadre_e_per_chi_non_gioca(repo):
    t, m = await _torneo_e_match(repo)
    d = await D.dettagli_match(bot_con_nomi({}), A, m["id"])
    assert d["squadre"] == [] and d["previsto_il"] is None
    for chi in (ESTRANEO, 0):
        with pytest.raises(ErroreAC) as e:
            await D.dettagli_match(bot_con_nomi({}), chi, m["id"])
        assert e.value.chiave == "ac_match_sconosciuto"
    assert (await D.dettagli_match(bot_con_nomi({}), ORG, m["id"]))["avversari"][0]["id"] in (str(A), str(B))  # l'organizzatore vede il match
    with pytest.raises(ErroreAC):
        await D.dettagli_match(bot_con_nomi({}), A, 987654)


async def test_fine_della_revisione_provvisoria_poi_definitiva(repo, clean_db):
    t, m = await _torneo_e_match(repo)
    ora = datetime.now(timezone.utc)
    prima = (await D.dettagli_match(bot_con_nomi({}), A, m["id"]))["revisione"]
    assert prima["giorni"] == 30 and prima["definitiva"] is False
    assert abs(datetime.fromisoformat(prima["fine"]) - (ora + timedelta(days=30))) < timedelta(minutes=1)
    await S.imposta_regole(t["id"], G, None, 10)
    await S.imposta_stato(t["id"], G, "chiuso")
    chiuso = (await repo.torneo(t["id"]))["chiuso_il"]
    dopo = (await D.dettagli_match(bot_con_nomi({}), A, m["id"]))["revisione"]
    assert dopo == {"giorni": 10, "fine": (chiuso + timedelta(days=10)).isoformat(), "definitiva": True}


# ---------------------------------------------------------------- classifica con i nomi
async def test_classifica_con_nomi_ed_etag(repo):
    t, m = await _torneo_e_match(repo)
    bot = bot_con_nomi({A: "Aki", B: "Bao"})
    uno = await D.classifica_con_nomi(bot, t)
    assert {r["giocatore"]: r["nome"] for r in uno["righe"]} == {str(A): "Aki", str(B): "Bao"}
    assert uno["etag"] == (await D.classifica_con_nomi(bot, t))["etag"]  # stesso contenuto, stesso ETag
    assert (await D.classifica_con_nomi(bot_con_nomi({A: "Altro", B: "Bao"}), t))["etag"] != uno["etag"]
    assert D.etag_di(uno) == uno["etag"]


def test_diretta_limita_le_connessioni_per_persona():
    d = T.Diretta()
    code = [d.iscriviti(1, 42) for _ in range(T.MAX_PER_UTENTE)]
    assert all(c is not None for c in code) and d.iscriviti(1, 42) is None and d.iscriviti(1, 43) is not None
    d.togli(1, code[0])
    assert d.iscriviti(2, 42) is not None  # libera un posto e la persona può riprovare


# ---------------------------------------------------------------- rotte
async def _api(ac_, monkeypatch):
    ac_.bot.get_guild = lambda _: None
    ac_.bot.get_user = lambda _: None
    await S.iscrivi(ac_.t["id"], GD, ME)
    monkeypatch.setattr(D, "repo", ac_.ac_repo)
    monkeypatch.setattr(T, "repo", ac_.ac_repo)
    return ac_


async def test_rotta_match_e_classifica_con_304(ac, monkeypatch):
    await _api(ac, monkeypatch)
    m = await _match_in_corso(ac)
    await ac.ac_repo._pool.execute("UPDATE tornei SET microfono = 'richiesto' WHERE id = $1", ac.t["id"])
    r = await ac.client.get(f"/api/ac/match/{m['id']}", headers=_auth(ac))
    d = await r.json()
    assert r.status == 200 and d["microfono"] == "richiesto" and d["avversari"][0]["id"] == str(ALTRO) and d["avversari"][0]["nome"].startswith("#")
    assert (await ac.client.get("/api/ac/match/999999", headers=_auth(ac))).status == 404
    assert (await ac.client.get("/api/ac/match/x", headers=_auth(ac))).status == 400
    assert (await ac.client.get(f"/api/ac/match/{m['id']}")).status == 401
    elenco = (await (await ac.client.get("/api/ac/tornei", headers=_auth(ac))).json())["tornei"][0]
    assert elenco["microfono"] == "richiesto" and elenco["revisione_giorni"] == 30
    r = await ac.client.get(f"/api/ac/classifica/{ac.t['id']}", headers=_auth(ac))
    assert r.status == 200 and r.headers["ETag"] == f'"{(await r.json())["etag"]}"'
    assert all("nome" in riga for riga in (await r.json())["righe"])
    uguale = await ac.client.get(f"/api/ac/classifica/{ac.t['id']}", headers={**_auth(ac), "If-None-Match": r.headers["ETag"]})
    assert uguale.status == 304 and await uguale.read() == b""
    diverso = await ac.client.get(f"/api/ac/classifica/{ac.t['id']}", headers={**_auth(ac), "If-None-Match": '"altro"'})
    assert diverso.status == 200


async def test_diretta_con_last_event_id_e_limite(ac, monkeypatch):
    await _api(ac, monkeypatch)
    url = f"/api/ac/classifica/{ac.t['id']}/diretta"
    aperte = []
    try:
        prima = await ac.client.get(url, headers=_auth(ac))
        aperte.append(prima)
        assert prima.status == 200 and prima.headers["Content-Type"].startswith("text/event-stream")
        riga_id = (await asyncio.wait_for(prima.content.readline(), 5)).decode()
        assert riga_id.startswith("id: ")
        dati = (await asyncio.wait_for(prima.content.readline(), 5)).decode()
        assert dati.startswith("data: ") and '"nome"' in dati
        etag = riga_id[4:].strip()
        seconda = await ac.client.get(url, headers={**_auth(ac), "Last-Event-ID": etag})
        aperte.append(seconda)
        assert (await asyncio.wait_for(seconda.content.readline(), 5)).decode().startswith(": uguale")  # già aggiornata: niente doppioni
        aperte.append(await ac.client.get(url, headers=_auth(ac)))
        quarta = await ac.client.get(url, headers=_auth(ac))
        assert quarta.status == 429 and (await quarta.json())["errore"] == "troppe_connessioni"
        estraneo = await ac.client.get(f"/api/ac/classifica/9999/diretta", headers=_auth(ac))
        assert estraneo.status == 404
    finally:
        for r in aperte:
            r.close()
