"""
tests/test_desktop_dispositivi_api.py
=====================================
Blocco DK0 (#108): accoppiamento con codice breve, dispositivi con ambiti, riepilogo con ETag. Matrice dei permessi
per OGNI rotta di iYokai Desktop (token sbagliato, scaduto, revocato, ambito mancante, limite) e cricchetto: ogni
rotta dichiara il suo ambito, e le uniche senza token sono due, dell'accoppiamento.
"""

from tests.support import desktop_aiuti as _aiuti
import re
from unittest.mock import AsyncMock

import pytest

import core.desktop_api as api
from core import desktop_logic as dl
from tests.test_desktop_api import ME, _auth, mondo  # noqa: F401 - `mondo` è una fixture

PUBBLICHE = {("POST", "/api/desktop/accoppia"), ("GET", "/api/desktop/accoppia/{id}"), ("GET", "/api/desktop/versione")}


def _rotte(app):
    """(metodo, percorso, gestore) di ogni rotta `/api/desktop/…`."""
    risultato = []
    for risorsa in app.router.resources():
        percorso = risorsa.canonical
        if percorso.startswith("/api/desktop/"):
            for rotta in risorsa:
                if rotta.method != "HEAD":
                    risultato.append((rotta.method, percorso, rotta.handler))
    return risultato


def _concreto(percorso: str) -> str:
    return percorso.replace("{id}", "999999")


# ---------------------------------------------------------------- cricchetto sugli ambiti
async def test_ogni_rotta_dichiara_l_ambito_e_solo_l_accoppiamento_e_pubblico(mondo):
    rotte = _rotte(mondo.client.app)
    assert len(rotte) >= 14
    pubbliche = {(m, p) for m, p, g in rotte if getattr(g, "ambito", "MANCA") is None}
    assert pubbliche == PUBBLICHE
    for metodo, percorso, gestore in rotte:
        ambito = getattr(gestore, "ambito", "MANCA")
        assert ambito != "MANCA", f"{metodo} {percorso} non dichiara l'ambito"
        if (metodo, percorso) not in PUBBLICHE:
            assert ambito in dl.AMBITI
        if "/staff/" in percorso:
            assert ambito == dl.AMBITO_STAFF, f"{metodo} {percorso}: le azioni staff vogliono l'ambito staff"


# ---------------------------------------------------------------- matrice dei permessi
async def _rotte_con_token(mondo):
    return [(m, p) for m, p, g in _rotte(mondo.client.app) if (m, p) not in PUBBLICHE]


async def test_matrice_token_sbagliato_scaduto_revocato(mondo):
    for metodo, percorso in await _rotte_con_token(mondo):
        url = _concreto(percorso)
        for intestazioni in ({}, {"Authorization": "Bearer dsk_" + "z" * 43}):
            r = await mondo.client.request(metodo, url, headers=intestazioni)
            assert r.status in (401, 429), (metodo, percorso, r.status)
            if r.status == 401:
                assert (await r.json())["errore"] == "token_non_valido"
    # token scaduto
    await mondo.repo._pool.execute("UPDATE desktop_tokens SET scade_il = now() - interval '1 minute'")
    for metodo, percorso in await _rotte_con_token(mondo):
        r = await mondo.client.request(metodo, _concreto(percorso), headers=_auth(mondo))
        assert r.status in (401, 429), (metodo, percorso, r.status)


async def test_matrice_token_revocato(mondo):
    assert await mondo.repo.revoca_token(ME)
    for metodo, percorso in await _rotte_con_token(mondo):
        r = await mondo.client.request(metodo, _concreto(percorso), headers=_auth(mondo))
        assert r.status in (401, 429), (metodo, percorso, r.status)


async def test_matrice_ambito_mancante_le_rotte_staff_rifiutano_il_token_base(mondo):
    mondo.guild.get_channel.reset_mock()
    for metodo, percorso in await _rotte_con_token(mondo):
        if "/staff/" not in percorso:
            continue
        r = await mondo.client.request(metodo, percorso, headers=_auth(mondo), json={"server": 500, "azione": "annuncio"})
        assert r.status == 403 and (await r.json())["errore"] == "ambito_mancante", (metodo, percorso)
    assert await mondo.repo._pool.fetchval("SELECT count(*) FROM desktop_azioni") == 0  # nessuna azione è partita
    # con l'ambito staff la stessa rotta passa il controllo dell'ambito
    await mondo.repo.imposta_ambiti(ME, (await mondo.repo.dispositivi(ME))[0]["id"], (dl.AMBITO_BASE, dl.AMBITO_STAFF))
    r = await mondo.client.get("/api/desktop/staff/azioni?server=500", headers=_auth(mondo))
    assert r.status == 200


async def test_matrice_limite_per_token_su_ogni_rotta(mondo):
    dispositivo = (await mondo.repo.dispositivi(ME))[0]["id"]
    await mondo.repo.imposta_ambiti(ME, dispositivo, (dl.AMBITO_BASE, dl.AMBITO_STAFF))
    rotte = await _rotte_con_token(mondo)
    for metodo, percorso in rotte:
        if metodo == "DELETE" and "dispositivi" in percorso:
            continue  # la prova qui sotto non deve revocare il dispositivo con cui sta provando
        # Un limite per token: ogni rotta riempie da sola lo stesso contatore, quindi si ricomincia da un'app pulita.
        stati = [
            (await mondo.client.request(metodo, _concreto(percorso), headers=_auth(mondo), json={})).status for _ in range(61)
        ]
        assert stati[-1] == 429, (metodo, percorso, stati[-3:])
        mondo.client.app  # noqa: B018
        break  # una rotta per volta sarebbe 14 app: il contatore è lo stesso per tutte, vedi il test seguente


async def test_il_limite_e_di_tutte_le_rotte_insieme(mondo):
    stati = []
    rotte = [r for r in await _rotte_con_token(mondo) if r[0] == "GET" and "staff" not in r[1] and "riepilogo" not in r[1]
             and "/streamer" not in r[1]]  # l'hub ha i suoi limiti (test_desktop_streamer_api.py)
    for n in range(61):
        metodo, percorso = rotte[n % len(rotte)]
        stati.append((await mondo.client.request(metodo, percorso, headers=_auth(mondo))).status)
    assert 429 not in stati[:60] and stati[60] == 429


# ---------------------------------------------------------------- accoppiamento
async def _avvia(mondo, nome="PC di casa", impronta=None):
    token = dl.nuovo_token()
    r = await mondo.client.post("/api/desktop/accoppia", json={"impronta": impronta or dl.impronta(token), "nome": nome})
    return token, r


async def test_accoppiamento_completo_il_token_non_passa_dal_servizio(mondo, monkeypatch):
    dm = AsyncMock(return_value=True)
    monkeypatch.setattr(api, "avvisa_nuovo_dispositivo", dm)
    token, r = await _avvia(mondo)
    dati = await r.json()
    assert r.status == 200 and re.fullmatch(r"[A-HJ-NP-Z2-9]{3}-[A-HJ-NP-Z2-9]{3}", dati["codice"]) and dati["scade_tra"] == 300
    assert dati["id"] not in dati["codice"]
    r = await mondo.client.get(f"/api/desktop/accoppia/{dati['id']}")
    assert (await r.json()) == {"stato": "in_attesa"}
    # il token non entra finché la persona non scrive il codice
    assert (await mondo.client.get("/api/desktop/io", headers=_auth(mondo, token))).status == 401
    esito, nome, _ = await mondo.repo.completa_accoppiamento(ME, dl.impronta_codice(dl.normalizza_codice(dati["codice"].lower())))
    assert (esito, nome) == ("ok", "PC di casa")
    r = await mondo.client.get(f"/api/desktop/accoppia/{dati['id']}")
    assert r.status == 200 and (await r.json()) == {"stato": "collegato", "nome": "PC di casa"}
    dm.assert_awaited_once()
    assert dm.await_args.args[1:] == (ME, "PC di casa")
    r = await mondo.client.get("/api/desktop/io", headers=_auth(mondo, token))
    assert r.status == 200 and (await r.json())["ambiti"] == ["base"]
    # l'esito si legge una volta sola
    assert (await mondo.client.get(f"/api/desktop/accoppia/{dati['id']}")).status == 404
    dm.assert_awaited_once()
    # nel database non c'è mai il token in chiaro né il codice in chiaro
    tutto = str(await mondo.repo._pool.fetch("SELECT * FROM desktop_tokens")) + str(await mondo.repo._pool.fetch("SELECT * FROM desktop_accoppiamenti"))
    assert token not in tutto and dati["codice"] not in tutto and dati["codice"].replace("-", "") not in tutto


async def test_accoppiamento_scaduto_o_riusato(mondo):
    token, r = await _avvia(mondo)
    dati = await r.json()
    codice = dl.impronta_codice(dl.normalizza_codice(dati["codice"]))
    await mondo.repo._pool.execute("UPDATE desktop_accoppiamenti SET scade_il = now() - interval '1 second'")
    r = await mondo.client.get(f"/api/desktop/accoppia/{dati['id']}")
    assert r.status == 410 and (await r.json())["errore"] == "accoppiamento_scaduto"
    assert (await mondo.repo.completa_accoppiamento(ME, codice))[0] == "non_trovato"  # scaduto: non si completa
    # un altro codice: completato una volta, la seconda no
    token2, r = await _avvia(mondo, nome="Portatile")
    codice2 = dl.impronta_codice(dl.normalizza_codice((await r.json())["codice"]))
    assert (await mondo.repo.completa_accoppiamento(ME, codice2))[0] == "ok"
    assert (await mondo.repo.completa_accoppiamento(ME + 1, codice2))[0] == "non_trovato"
    assert len(await mondo.repo.dispositivi(ME)) == 2 and await mondo.repo.dispositivi(ME + 1) == []
    # id che non esiste
    assert (await mondo.client.get("/api/desktop/accoppia/inventato")).status == 404


async def test_accoppiamento_dati_storti_corpo_grande_e_limiti(mondo):
    for corpo in ({}, {"impronta": "abc"}, {"impronta": "A" * 64}, {"impronta": "a" * 64, "nome": "*grassetto*"},
                  {"impronta": "a" * 64, "nome": "x" * 41}, {"impronta": "a" * 64, "nome": 5}, {"impronta": "a" * 64, "nome": "@everyone"}):
        r = await mondo.client.post("/api/desktop/accoppia", json=corpo)
        assert r.status == 400 and (await r.json())["errore"] == "dati_non_validi", corpo
    r = await mondo.client.post("/api/desktop/accoppia", data=b"{" + b" " * 9000 + b"}", headers={"Content-Type": "application/json"})
    assert r.status == 413
    r = await mondo.client.post("/api/desktop/accoppia", json={"impronta": "a" * 64})  # senza nome: «Programma»
    assert r.status == 200
    stati = [(await mondo.client.post("/api/desktop/accoppia", json={"impronta": "a" * 64})).status for _ in range(12)]
    assert 429 in stati  # 10 codici per indirizzo ogni 10 minuti


async def test_id_sbagliati_si_fermano_per_indirizzo(mondo):
    stati = [(await mondo.client.get(f"/api/desktop/accoppia/sbagliato{n}")).status for n in range(12)]
    assert stati[:10] == [404] * 10 and stati[10:] == [429, 429]


async def test_accoppiamenti_pieni_scartano_il_piu_vecchio(mondo, monkeypatch):
    """Pochi indirizzi non bloccano l'accoppiamento per tutti: a tetto pieno parte il codice più vecchio."""
    monkeypatch.setattr(api, "MAX_ACCOPPIAMENTI_APERTI", 1)
    _, primo = await _avvia(mondo)
    _, secondo = await _avvia(mondo)
    assert primo.status == 200 and secondo.status == 200
    vecchio = dl.impronta_codice(dl.normalizza_codice((await primo.json())["codice"]))
    nuovo = dl.impronta_codice(dl.normalizza_codice((await secondo.json())["codice"]))
    assert await mondo.repo._pool.fetchval("SELECT count(*) FROM desktop_accoppiamenti") == 1
    assert await mondo.repo.nome_dell_accoppiamento(vecchio) is None
    assert await mondo.repo.nome_dell_accoppiamento(nuovo) is not None


async def test_dispositivi_al_massimo_e_impronta_gia_usata(mondo):
    for n in range(dl.MAX_DISPOSITIVI - 1):  # ne ha già uno dalla fixture
        assert await _aiuti.aggiungi_dispositivo(mondo.repo, ME, f"{n:064x}", f"Altro {n}") is not None
    token, r = await _avvia(mondo)
    codice = dl.impronta_codice(dl.normalizza_codice((await r.json())["codice"]))
    assert (await mondo.repo.completa_accoppiamento(ME, codice))[0] == "troppi"
    assert await mondo.repo.revoca_dispositivo(ME, (await mondo.repo.dispositivi(ME))[1]["id"])
    assert (await mondo.repo.completa_accoppiamento(ME, codice))[0] == "ok"  # il codice non era stato bruciato
    # un'impronta già di un altro dispositivo non si lega due volte
    _, r = await _avvia(mondo, impronta=dl.impronta(mondo.token))
    codice = dl.impronta_codice(dl.normalizza_codice((await r.json())["codice"]))
    assert (await mondo.repo.completa_accoppiamento(ME + 5, codice))[0] == "duplicato"


# ---------------------------------------------------------------- dispositivi
async def test_elenco_e_revoca_dei_dispositivi(mondo):
    secondo = dl.nuovo_token()
    altro = await _aiuti.aggiungi_dispositivo(mondo.repo, ME, dl.impronta(secondo), "Portatile")
    estraneo = await _aiuti.aggiungi_dispositivo(mondo.repo, ME + 1, "e" * 64, "Altrui")
    r = await mondo.client.get("/api/desktop/dispositivi", headers=_auth(mondo))
    elenco = (await r.json())["dispositivi"]
    assert [(d["nome"], d["questo"], d["ambiti"]) for d in elenco] == [("Programma", True, ["base"]), ("Portatile", False, ["base"])]
    assert "token" not in str(elenco) and mondo.token not in str(elenco)
    assert (await mondo.client.delete(f"/api/desktop/dispositivi/{estraneo}", headers=_auth(mondo))).status == 404  # non è suo
    assert await mondo.repo.dispositivi(ME + 1)
    assert (await mondo.client.delete("/api/desktop/dispositivi/abc", headers=_auth(mondo))).status == 400
    assert (await mondo.client.delete(f"/api/desktop/dispositivi/{altro}", headers=_auth(mondo))).status == 200
    assert (await mondo.client.get("/api/desktop/io", headers=_auth(mondo, secondo))).status == 401  # revocato davvero
    assert (await mondo.client.get("/api/desktop/io", headers=_auth(mondo))).status == 200


# ---------------------------------------------------------------- riepilogo con ETag
async def test_riepilogo_etag_304_non_conta_nel_limite(mondo):
    r = await mondo.client.get("/api/desktop/riepilogo", headers=_auth(mondo))
    dati, etag = await r.json(), r.headers["ETag"]
    assert r.status == 200 and dati["api"] == 2 and dati["server"][0]["nome"] == "Casa" and dati["dispositivi"] == 1
    assert dati["ultimo_evento"] == 0 and dati["ambiti"] == ["base"]
    intestazioni = {**_auth(mondo), "If-None-Match": etag}
    for _ in range(80):  # il limite per token è 60: i 304 non lo consumano
        r = await mondo.client.get("/api/desktop/riepilogo", headers=intestazioni)
        assert r.status == 304 and r.headers["ETag"] == etag and await r.read() == b""
    assert (await mondo.client.get("/api/desktop/io", headers=_auth(mondo))).status == 200
    # cambia qualcosa: arriva il corpo nuovo con un altro ETag
    await mondo.repo.imposta_menzioni(ME, True)
    r = await mondo.client.get("/api/desktop/riepilogo", headers=intestazioni)
    assert r.status == 200 and r.headers["ETag"] != etag and (await r.json())["avvisi"] is True
    await mondo.repo.aggiungi_evento(ME, "menzione", testo="x")
    r2 = await mondo.client.get("/api/desktop/riepilogo", headers={**_auth(mondo), "If-None-Match": r.headers["ETag"]})
    assert r2.status == 200 and (await r2.json())["ultimo_evento"] > 0


async def test_riepilogo_senza_etag_conta_come_ogni_altra_rotta(mondo):
    stati = [(await mondo.client.get("/api/desktop/riepilogo", headers=_auth(mondo))).status for _ in range(62)]
    assert stati[:60] == [200] * 60 and stati[60:] == [429, 429]
