"""
tests/test_verifica_eta.py
==========================
D204 (#94): verifica dell'età con selfie dietro un'interfaccia unica. Sessione monouso legata alla persona che scade, il
webhook firmato (firma, data, riferimento, tetto), il risultato verificato vince sulla dichiarazione, un minore verificato
resta bloccato, il selfie non lascia tracce, spenta senza chiavi, adattatore Didit (firma, decisione, indirizzi), cancellazione.
"""

import hashlib
import hmac
import json
import time
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from core import nsfw_eta as eta
from core import verifica_eta as ve
from core.repositories.nsfw_eta_repo import NsfwEtaRepository
from core.repositories.nsfw_eta_verifica_repo import NsfwEtaVerificaRepository
from core.verifica_eta import Esito, Risultato
from core.verifica_eta_didit import DiditFornitore, risultato_dalla_decisione
from core.verifica_eta_finta import FornitoreFinto

UTENTE = 111222333444555666  # lunghi come quelli veri: uno corto può capitare in un'impronta casuale
ALTRO = 222333444555666777
STAFF = 5
OGGI = datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc)


@pytest.fixture
async def mondo(clean_db, monkeypatch):
    repo = NsfwEtaRepository(pool_provider=lambda: clean_db)
    ver = NsfwEtaVerificaRepository(pool_provider=lambda: clean_db)
    cfg = SimpleNamespace(OWNER_ID=STAFF, WEB_PANEL_PUBLIC_URL="https://p.test", NSFW_ETA_VERIFICA_RICHIESTA=False)
    for modulo in (eta, ve):
        monkeypatch.setattr(modulo, "config", cfg)
    monkeypatch.setattr(eta, "nsfw_eta_repo", repo)
    monkeypatch.setattr(eta, "nsfw_eta_verifica_repo", ver)
    monkeypatch.setattr(ve, "nsfw_eta_verifica_repo", ver)
    finto = FornitoreFinto()
    monkeypatch.setattr(ve, "fornitore_attivo", lambda: finto)
    return SimpleNamespace(repo=repo, ver=ver, finto=finto, cfg=cfg, db=clean_db)


def _stato(mondo, i=-1):
    return mondo.finto.aperte[i][1].split("s=")[1]


def _webhook(mondo, sessione, riferimento=None, i=-1):
    ref = riferimento or mondo.finto.aperte[i][0]
    corpo = json.dumps({"sessione": sessione, "riferimento": ref}).encode()
    return corpo, {"X-Signature": FornitoreFinto.firma(corpo)}


async def _apri(mondo, utente=UTENTE):
    codice, url = await ve.avvia(utente, "it")
    assert codice == ve.ATTESA and url.startswith("https://finto.example/")
    return mondo.finto.aperte[-1]


# ---------------------------------------------------------------- avvio
@pytest.mark.asyncio
async def test_spenta_senza_fornitore(mondo, monkeypatch):
    monkeypatch.setattr(ve, "fornitore_attivo", lambda: None)
    assert await ve.avvia(UTENTE, "it") == (ve.SPENTA, None)
    assert not ve.e_attiva()
    assert await ve.chiudi_da_ritorno(UTENTE, "x" * 43) == ve.SPENTA
    assert await ve.chiudi_da_webhook("finto", b"{}", {}) == 404


def test_config_senza_chiavi_resta_spenta(monkeypatch):
    for nome in ("didit", "sconosciuto", ""):
        monkeypatch.setattr(ve, "config", SimpleNamespace(
            NSFW_ETA_FORNITORE=nome, DIDIT_API_KEY="", DIDIT_WORKFLOW_ID="w", DIDIT_WEBHOOK_SECRET="s"))
        monkeypatch.setattr("core.verifica_eta_didit.config", ve.config)
        assert ve.fornitore_attivo() is None  # senza la chiave (o con un nome sconosciuto) niente verifica


@pytest.mark.asyncio
async def test_avvio_scrive_solo_impronta_e_riferimento_senza_id_discord(mondo):
    riferimento, ritorno = await _apri(mondo)
    assert str(UTENTE) not in riferimento and str(UTENTE) not in ritorno  # al fornitore non va l'ID Discord
    assert ritorno.startswith("https://p.test/nsfw-eta/ritorno?s=")
    riga = await mondo.db.fetchrow("SELECT * FROM nsfw_eta_sessioni")
    assert riga["user_id"] == UTENTE and not riga["usata"] and _stato(mondo) not in str(dict(riga))  # solo l'impronta
    assert riga["scade_il"] > datetime.now(timezone.utc) + timedelta(minutes=50)


@pytest.mark.asyncio
async def test_avvio_rifiuta_bloccati_gia_verificati_e_troppi_tentativi(mondo):
    await eta.segnala_minorenne(ALTRO, 7, None, "x")
    assert await ve.avvia(ALTRO, "it") == (ve.BLOCCATO, None)
    for _ in range(ve.TENTATIVI_AL_GIORNO):
        await _apri(mondo)
    assert await ve.avvia(UTENTE, "it") == (ve.TROPPE, None)
    mondo.finto.errore = True
    assert await ve.avvia(333, "it") == (ve.ERRORE, None)
    assert await mondo.db.fetchval("SELECT count(*) FROM nsfw_eta_sessioni WHERE user_id = 333") == 0
    mondo.cfg.WEB_PANEL_PUBLIC_URL = ""
    assert await ve.avvia(444, "it") == (ve.SENZA_INDIRIZZO, None)


# ---------------------------------------------------------------- ritorno
@pytest.mark.asyncio
async def test_ritorno_maggiorenne_scrive_solo_esito_e_vince_sulla_dichiarazione(mondo):
    assert await eta.stato_di(UTENTE) == eta.MANCA
    await _apri(mondo)
    assert await ve.chiudi_da_ritorno(UTENTE, _stato(mondo)) == ve.ATTESA  # il fornitore non ha ancora l'esito
    mondo.finto.risultato = Risultato(Esito.MAGGIORENNE, 27)
    assert await ve.chiudi_da_ritorno(UTENTE, _stato(mondo)) == ve.VERIFICATA
    riga = await mondo.ver.verifica_di(UTENTE)
    assert (riga["esito"], riga["eta_stimata"], riga["fornitore"]) == ("maggiorenne", 27, "finto")
    assert set(riga.keys()) == {"user_id", "esito", "eta_stimata", "fornitore", "verificata_il"}  # niente selfie, niente altro
    assert await eta.stato_di(UTENTE) == eta.OK  # senza nessuna data dichiarata
    assert mondo.finto.eliminate  # sessione cancellata presso il fornitore
    assert await ve.avvia(UTENTE, "it") == (ve.GIA, None)


@pytest.mark.asyncio
async def test_stato_monouso_legato_alla_persona(mondo):
    await _apri(mondo)
    stato = _stato(mondo)
    mondo.finto.risultato = Risultato(Esito.MAGGIORENNE, 30)
    assert await ve.chiudi_da_ritorno(ALTRO, stato) == ve.SCADUTA  # lo stato di un altro non vale
    assert await mondo.ver.verifica_di(ALTRO) is None and await mondo.ver.verifica_di(UTENTE) is None
    for storto in ("", "x", "a" * 500, None, 5):
        assert await ve.chiudi_da_ritorno(UTENTE, storto) == ve.SCADUTA
    assert await ve.chiudi_da_ritorno(UTENTE, stato) == ve.VERIFICATA
    mondo.finto.risultato = Risultato(Esito.MINORENNE, 12)  # un secondo uso non cambia niente
    assert await ve.chiudi_da_ritorno(UTENTE, stato) == ve.VERIFICATA
    assert (await mondo.ver.verifica_di(UTENTE))["esito"] == "maggiorenne"


@pytest.mark.asyncio
async def test_sessione_scaduta_non_vale(mondo):
    await _apri(mondo)
    await mondo.db.execute("UPDATE nsfw_eta_sessioni SET scade_il = now() - interval '1 minute'")
    mondo.finto.risultato = Risultato(Esito.MAGGIORENNE, 30)
    assert await ve.chiudi_da_ritorno(UTENTE, _stato(mondo)) == ve.SCADUTA
    assert await mondo.ver.verifica_di(UTENTE) is None


@pytest.mark.asyncio
async def test_minorenne_verificato_resta_bloccato_anche_con_data_dichiarata_adulta(mondo):
    assert await eta.dichiara(UTENTE, "1990-05-01", True, OGGI) == eta.MAGGIORENNE
    assert await eta.stato_di(UTENTE) == eta.OK
    await _apri(mondo)
    mondo.finto.risultato = Risultato(Esito.MINORENNE, 14)
    assert await ve.chiudi_da_ritorno(UTENTE, _stato(mondo)) == ve.MINORENNE
    assert await eta.stato_di(UTENTE) == eta.BLOCCATO
    assert await ve.avvia(UTENTE, "it") == (ve.BLOCCATO, None)  # niente nuovi tentativi
    assert (await mondo.repo.per_utente(UTENTE))["bloccato"]  # blocco scritto anche nel registro dell'età


@pytest.mark.asyncio
async def test_non_conclusa_non_scrive_esito_e_resta_la_dichiarazione(mondo):
    await eta.dichiara(UTENTE, "1990-05-01", True, OGGI)
    await _apri(mondo)
    mondo.finto.risultato = Risultato(Esito.NON_CONCLUSIVO)
    assert await ve.chiudi_da_ritorno(UTENTE, _stato(mondo)) == ve.NON_CONCLUSA
    assert await mondo.ver.verifica_di(UTENTE) is None
    assert await eta.stato_di(UTENTE) == eta.OK  # resta l'età dichiarata
    assert await mondo.db.fetchval("SELECT usata FROM nsfw_eta_sessioni")


@pytest.mark.asyncio
async def test_errore_del_fornitore_lascia_la_sessione_aperta(mondo):
    await _apri(mondo)
    mondo.finto.errore = True
    assert await ve.chiudi_da_ritorno(UTENTE, _stato(mondo)) == ve.ATTESA
    assert not await mondo.db.fetchval("SELECT usata FROM nsfw_eta_sessioni")


@pytest.mark.asyncio
async def test_verifica_richiesta_la_sola_dichiarazione_non_basta(mondo):
    await eta.dichiara(UTENTE, "1990-05-01", True, OGGI)
    assert await eta.stato_di(UTENTE) == eta.OK
    mondo.cfg.NSFW_ETA_VERIFICA_RICHIESTA = True
    assert await eta.stato_di(UTENTE) == eta.MANCA
    await _apri(mondo)
    mondo.finto.risultato = Risultato(Esito.MAGGIORENNE, 25)
    await ve.chiudi_da_ritorno(UTENTE, _stato(mondo))
    assert await eta.stato_di(UTENTE) == eta.OK


@pytest.mark.asyncio
async def test_verifica_richiesta_ma_spenta_vale_la_dichiarazione(mondo, monkeypatch):
    mondo.cfg.NSFW_ETA_VERIFICA_RICHIESTA = True
    monkeypatch.setattr(ve, "fornitore_attivo", lambda: None)
    await eta.dichiara(UTENTE, "1990-05-01", True, OGGI)
    assert await eta.stato_di(UTENTE) == eta.OK


# ---------------------------------------------------------------- webhook
@pytest.mark.asyncio
async def test_webhook_firmato_chiude_la_sessione(mondo):
    await _apri(mondo)
    mondo.finto.risultato = Risultato(Esito.MAGGIORENNE, 33)
    sessione = "00000000-0000-0000-0000-000000000001"
    corpo, intest = _webhook(mondo, sessione)
    assert await ve.chiudi_da_webhook("finto", corpo, intest) == 200
    assert (await mondo.ver.verifica_di(UTENTE))["esito"] == "maggiorenne"
    # il ritorno dopo il webhook riconosce l'esito già scritto, senza riscrivere
    assert await ve.chiudi_da_ritorno(UTENTE, _stato(mondo)) == ve.VERIFICATA
    assert await ve.chiudi_da_webhook("finto", corpo, intest) == 200  # un rinvio è innocuo


@pytest.mark.asyncio
async def test_webhook_firma_sbagliata_o_corpo_enorme_o_fornitore_ignoto(mondo):
    await _apri(mondo)
    mondo.finto.risultato = Risultato(Esito.MAGGIORENNE, 33)
    corpo, _ = _webhook(mondo, "00000000-0000-0000-0000-000000000001")
    assert await ve.chiudi_da_webhook("finto", corpo, {"X-Signature": "00" * 32}) == 401
    assert await ve.chiudi_da_webhook("finto", corpo, {}) == 401
    assert await ve.chiudi_da_webhook("finto", b"x" * (ve.LUNGHEZZA_MASSIMA_CORPO + 1), {}) == 400
    assert await ve.chiudi_da_webhook("didit", corpo, {"X-Signature": FornitoreFinto.firma(corpo)}) == 404
    assert await mondo.ver.verifica_di(UTENTE) is None


@pytest.mark.asyncio
async def test_webhook_con_riferimento_o_sessione_che_non_tornano_non_scrive(mondo):
    await _apri(mondo)
    mondo.finto.risultato = Risultato(Esito.MAGGIORENNE, 33)
    corpo, intest = _webhook(mondo, "00000000-0000-0000-0000-000000000001", riferimento="0" * 32)
    assert await ve.chiudi_da_webhook("finto", corpo, intest) == 200  # niente informazioni a chi prova
    corpo, intest = _webhook(mondo, "00000000-0000-0000-0000-000000000099")
    assert await ve.chiudi_da_webhook("finto", corpo, intest) == 200
    assert await mondo.ver.verifica_di(UTENTE) is None


# ---------------------------------------------------------------- staff e dati
@pytest.mark.asyncio
async def test_lo_staff_toglie_il_minore_verificato_solo_con_sblocco(mondo):
    await _apri(mondo)
    mondo.finto.risultato = Risultato(Esito.MINORENNE, 15)
    await ve.chiudi_da_ritorno(UTENTE, _stato(mondo))
    assert await eta.sblocca(UTENTE, 999, "ok") is None  # non è staff
    assert await eta.stato_di(UTENTE) == eta.BLOCCATO
    assert await eta.sblocca(UTENTE, STAFF, "documento visto") == "tolta"
    assert await mondo.ver.verifica_di(UTENTE) is None
    assert await eta.stato_di(UTENTE) == eta.MANCA


@pytest.mark.asyncio
async def test_cancellazione_dati_e_esportazione(mondo):
    from core.forget_user_service import dimentica_utente, esporta_utente

    for utente, esito, eta_s in ((UTENTE, Esito.MAGGIORENNE, 30), (ALTRO, Esito.MINORENNE, 14)):
        await _apri(mondo, utente)
        mondo.finto.risultato = Risultato(esito, eta_s)
        await ve.chiudi_da_ritorno(utente, _stato(mondo))
    dati = await esporta_utente(mondo.db, UTENTE)
    assert dati["tabelle"]["nsfw_eta_verifica"]["righe"][0]["esito"] == "maggiorenne"
    await _apri(mondo, 333)
    await dimentica_utente(mondo.db, UTENTE)
    await dimentica_utente(mondo.db, ALTRO)
    await dimentica_utente(mondo.db, 333)
    assert await mondo.ver.verifica_di(UTENTE) is None
    minore = await mondo.ver.verifica_di(ALTRO)
    assert minore["esito"] == "minorenne" and minore["eta_stimata"] is None  # resta solo il blocco, senza età
    assert await eta.stato_di(ALTRO) == eta.BLOCCATO
    assert await mondo.db.fetchval("SELECT count(*) FROM nsfw_eta_sessioni WHERE user_id = ANY($1::bigint[])", [UTENTE, 333]) == 0


def test_nessuna_colonna_del_selfie_nelle_tabelle():
    from core.data_registry import REGISTRO

    for nome in ("nsfw_eta_verifica", "nsfw_eta_sessioni"):
        tab = next(t for t in REGISTRO if t.nome == nome)
        assert tab.utente == "cancella" and tab.colonne_utente == ("user_id",)


# ---------------------------------------------------------------- adattatore Didit
def _didit():
    return DiditFornitore("chiave", "wf", "segreto")


def _firmato(corpo: bytes, segreto="segreto", quando=None, nome="X-Signature"):
    firma = hmac.new(segreto.encode(), corpo, hashlib.sha256).hexdigest()
    return {nome: firma, "X-Timestamp": str(int(quando if quando is not None else time.time()))}


def test_didit_firma_e_data():
    d, corpo = _didit(), b'{"session_id": "x"}'
    assert d.firma_valida(corpo, _firmato(corpo))
    assert d.firma_valida(corpo, _firmato(corpo, nome="X-Signature-Previous"))
    assert not d.firma_valida(corpo, _firmato(corpo, segreto="altro"))
    assert not d.firma_valida(corpo + b" ", _firmato(corpo))
    assert not d.firma_valida(corpo, _firmato(corpo, quando=time.time() - 301))  # vecchio: un rinvio
    assert not d.firma_valida(corpo, _firmato(corpo, quando=time.time() + 301))
    assert not d.firma_valida(corpo, {"X-Signature": _firmato(corpo)["X-Signature"]})  # senza data
    assert not d.firma_valida(corpo, {**_firmato(corpo), "X-Timestamp": "abc"})
    assert not DiditFornitore("c", "w", "").firma_valida(corpo, _firmato(corpo, segreto=""))  # senza segreto mai valida


def test_didit_corpo_del_webhook():
    d = _didit()
    ok = {"session_id": "11111111-2222-3333-4444-555555555555", "vendor_data": "a" * 32, "status": "Approved"}
    assert d.sessione_da_webhook(json.dumps(ok).encode()) == (ok["session_id"], "a" * 32)
    for storto in (b"non json", b"[]", b"{}", json.dumps({**ok, "vendor_data": "NO"}).encode(),
                   json.dumps({**ok, "session_id": "../etc"}).encode(), json.dumps({**ok, "vendor_data": 5}).encode()):
        assert d.sessione_da_webhook(storto) is None


def test_didit_decisione():
    r = risultato_dalla_decisione
    assert r({"status": "In Progress"}).esito is Esito.IN_ATTESA
    assert r({"status": "In Review"}).esito is Esito.IN_ATTESA
    ok = r({"status": "Approved", "liveness_checks": [{"age_estimation": 24.6}]})
    assert (ok.esito, ok.eta_stimata) == (Esito.MAGGIORENNE, 24)
    assert r({"status": "Approved"}).esito is Esito.NON_CONCLUSIVO  # approvata ma senza età: mai «maggiorenne»
    assert r({"status": "Approved", "liveness_checks": [{"age_estimation": "venti"}]}).esito is Esito.NON_CONCLUSIVO
    assert r({"status": "Approved", "liveness_checks": [{"age_estimation": 30}], "id_verifications": [{"age": 16}]}).esito is Esito.MINORENNE
    assert r({"status": "Declined", "liveness_checks": [{"age_estimation": 15.2}]}).esito is Esito.MINORENNE
    assert r({"status": "Declined", "liveness_checks": [{"status": "Declined", "age_estimation": None}]}).esito is Esito.NON_CONCLUSIVO
    for fine in ("Expired", "Abandoned", "Kyc Expired"):
        assert r({"status": fine}).esito is Esito.NON_CONCLUSIVO
    assert r({"status": "boh"}).esito is Esito.IN_ATTESA and r({}).esito is Esito.IN_ATTESA


@pytest.mark.asyncio
async def test_didit_avvia_accetta_solo_indirizzi_del_fornitore(monkeypatch):
    d = _didit()
    chiamate = []

    async def finta(metodo, percorso, corpo=None):
        chiamate.append((metodo, percorso, corpo))
        return risposta

    monkeypatch.setattr(d, "_chiama", finta)
    risposta = {"session_id": "11111111-2222-3333-4444-555555555555", "url": "https://verify.didit.me/session/abc"}
    aperta = await d.avvia("r" * 32, "https://p.test/nsfw-eta/ritorno?s=z", "it")
    assert aperta.url == risposta["url"]
    metodo, percorso, corpo = chiamate[0]
    assert (metodo, percorso) == ("POST", "/v3/session/") and corpo["vendor_data"] == "r" * 32 and corpo["workflow_id"] == "wf"
    for cattivo in ("http://verify.didit.me/x", "https://didit.me.evil.test/x", "https://altro.didit.me/x", "https://verify.didit.me.evil.test/x", "https://evil.test/didit.me/", "javascript:alert(1)", 5):
        risposta = {**risposta, "url": cattivo}
        with pytest.raises(ve.ErroreVerificaEta):
            await d.avvia("r" * 32, "https://p.test/x", "it")
    risposta = {"url": "https://verify.didit.me/x"}
    with pytest.raises(ve.ErroreVerificaEta):
        await d.avvia("r" * 32, "https://p.test/x", "it")
    with pytest.raises(ve.ErroreVerificaEta):
        await d.esito("../../x")
