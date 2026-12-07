"""
tests/test_security_segnali_account.py
======================================
D183 (#182): IP e impronta del dispositivo si raccolgono nella verifica dal sito e nel Desktop. L'IP e l'impronta
si salvano cifrati (chiave fuori dal database) con un'impronta per il confronto; li legge solo il proprietario.
"""

import logging

import pytest

import core.database as database_module
from core import account_segnali, oauth_crypto, panel_bridge
from core.repositories.account_segnali_repo import AccountSegnaliRepository
from tests.test_desktop_api import ME, _auth, mondo  # noqa: F401 - `mondo` è una fixture
from tests.test_verify_vpn_flusso import (  # noqa: F401
    CHIAVE, GUILD, IP_PULITO, _ambiente, _prepara, _verifica,
)

CHIAVE_CIFRA = oauth_crypto.generate_key()
DISPOSITIVO = "ab12" * 16
UTENTE = 810001


@pytest.fixture
def repo(monkeypatch, clean_db):
    r = AccountSegnaliRepository(pool_provider=lambda: clean_db)
    monkeypatch.setattr("core.repositories.account_segnali_repo.account_segnali_repo", r)
    monkeypatch.setattr(account_segnali, "_chiave_cifratura", lambda: CHIAVE_CIFRA)
    from core.repositories.ban_vita_repo import BanVitaRepository

    monkeypatch.setattr("core.repositories.ban_vita_repo.ban_vita_repo", BanVitaRepository(pool_provider=lambda: clean_db))
    return r


def test_l_impronta_e_la_stessa_ovunque_ma_cambia_con_il_tipo():
    a = account_segnali.impronta_globale(CHIAVE, "ip", "9.9.9.9")
    assert a == account_segnali.impronta_globale(CHIAVE, "ip", "9.9.9.9") and len(a) == 64
    assert a != account_segnali.impronta_globale(CHIAVE, "dispositivo", "9.9.9.9")
    assert a != account_segnali.impronta_globale("altra" * 8, "ip", "9.9.9.9")
    assert "9.9.9.9" not in a


def test_l_impronta_del_dispositivo_deve_essere_ben_formata():
    assert account_segnali.dispositivo_pulito(DISPOSITIVO.upper()) == DISPOSITIVO
    for male in (None, "", "x" * 10, "g" * 64, "ab" * 100, 5):
        assert account_segnali.dispositivo_pulito(male) is None


@pytest.mark.asyncio
async def test_si_salva_cifrato_e_non_si_vede_in_chiaro(repo, clean_db):
    tipi = await account_segnali.registra(UTENTE, IP_PULITO, DISPOSITIVO, "verifica_web", CHIAVE)
    assert sorted(tipi) == ["browser", "ip"]  # dalla pagina web l'impronta e' del browser (debole)
    tutto = str(await clean_db.fetch("SELECT * FROM account_segnali"))
    assert IP_PULITO not in tutto and DISPOSITIVO not in tutto
    voci = await account_segnali.per_proprietario(UTENTE)
    assert {(v["tipo"], v["valore"]) for v in voci} == {("ip", IP_PULITO), ("browser", DISPOSITIVO)}


@pytest.mark.asyncio
async def test_senza_chiave_o_con_ip_interno_non_si_salva_niente(repo, clean_db, monkeypatch):
    assert await account_segnali.registra(UTENTE, "10.0.0.5", None, "verifica_web", CHIAVE) == []
    monkeypatch.setattr(account_segnali, "_chiave_cifratura", lambda: "")
    assert await account_segnali.registra(UTENTE, IP_PULITO, DISPOSITIVO, "desktop", CHIAVE) == []
    assert await clean_db.fetchval("SELECT count(*) FROM account_segnali") == 0


@pytest.mark.asyncio
async def test_un_errore_non_fa_trapelare_l_ip_nei_log(repo, monkeypatch, caplog):
    async def rotto(*a, **k):
        raise RuntimeError(f"fallito con {IP_PULITO}")

    monkeypatch.setattr(repo, "salva", rotto)
    with caplog.at_level(logging.DEBUG):
        assert await account_segnali.registra(UTENTE, IP_PULITO, None, "desktop", CHIAVE) == []
    assert IP_PULITO not in caplog.text and all(r.exc_info is None for r in caplog.records)


@pytest.mark.asyncio
async def test_la_verifica_dal_sito_salva_ip_e_impronta(monkeypatch, clean_db, repo):
    amb = _ambiente(monkeypatch, clean_db)
    await _prepara(clean_db)
    ok, _ = await _verifica(amb, UTENTE, IP_PULITO, impronta_dispositivo=DISPOSITIVO)
    assert ok
    voci = await account_segnali.per_proprietario(UTENTE)
    assert {v["tipo"] for v in voci} == {"ip", "browser"} and {v["fonte"] for v in voci} == {"verifica_web"}


@pytest.mark.asyncio
async def test_la_verifica_riuscita_senza_impronta_salva_solo_l_ip(monkeypatch, clean_db, repo):
    amb = _ambiente(monkeypatch, clean_db)
    await _prepara(clean_db)
    await _verifica(amb, UTENTE, IP_PULITO)
    assert [v["tipo"] for v in await account_segnali.per_proprietario(UTENTE)] == ["ip"]


@pytest.mark.asyncio
async def test_la_cancellazione_dei_dati_toglie_i_segnali_ma_non_quelli_dei_bannati(repo, clean_db):
    from core import ban_vita
    from core.forget_user_service import dimentica_utente

    await account_segnali.registra(UTENTE, IP_PULITO, DISPOSITIVO, "desktop", CHIAVE)
    await account_segnali.registra(UTENTE + 1, "9.9.9.10", DISPOSITIVO, "desktop", CHIAVE)
    await ban_vita.segna(UTENTE + 1, "motivo valido qui")
    await dimentica_utente(clean_db, UTENTE)
    await dimentica_utente(clean_db, UTENTE + 1)
    assert await account_segnali.per_proprietario(UTENTE) == []
    assert len(await account_segnali.per_proprietario(UTENTE + 1)) == 2


def test_l_informativa_privacy_dice_ip_e_impronta_in_tutte_le_lingue():
    import json
    from pathlib import Path

    radice = Path(__file__).resolve().parents[1] / "locales"
    mancanti = []
    for cartella in sorted(p for p in radice.iterdir() if p.is_dir()):
        testi = json.loads((cartella / "testi.json").read_text(encoding="utf-8"))
        if not str(testi.get("pw_verifica_ip_e_impronta_del_dispositivo", "")).strip():
            mancanti.append(cartella.name)
    assert not mancanti
    pagine = radice.parent / "pannello_web" / "templates"
    assert "impronta del dispositivo" in (pagine / "privacy_it.html").read_text(encoding="utf-8")
    assert "device fingerprint" in (pagine / "privacy_en.html").read_text(encoding="utf-8")


# ------------------------------------------------------------------ Desktop
def test_l_impronta_del_pc_e_stabile_e_non_contiene_l_identificativo(monkeypatch):
    from desktop.iyokai_desktop import impronta_pc as modulo

    monkeypatch.setattr(modulo, "_identificativo", lambda: "id-segreto-del-pc")
    a = modulo.impronta_pc()
    assert a == modulo.impronta_pc() and account_segnali.dispositivo_pulito(a) == a
    assert "id-segreto" not in a
    monkeypatch.setattr(modulo, "_identificativo", lambda: "un-altro-pc")
    assert modulo.impronta_pc() != a


def test_il_servizio_manda_l_impronta_con_il_token_del_dispositivo():
    from desktop.iyokai_desktop.servizio import Servizio

    visto = {}

    class Risposta:
        status = 200
        headers = {}

        def read(self, n=-1):
            return b'{"esito": "ok"}'

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def apri(richiesta, tempo):
        visto["url"], visto["metodo"], visto["corpo"] = richiesta.full_url, richiesta.get_method(), richiesta.data
        visto["auth"] = richiesta.get_header("Authorization")
        return Risposta()

    Servizio("http://127.0.0.1:8080", "codice-del-pc", apri).invia_impronta(DISPOSITIVO)
    assert visto["url"].endswith("/api/desktop/segnali") and visto["metodo"] == "POST"
    assert visto["auth"] == "Bearer codice-del-pc" and DISPOSITIVO.encode() in visto["corpo"]


async def test_la_rotta_desktop_salva_ip_e_impronta_con_fonte_desktop(mondo, repo):
    r = await mondo.client.post("/api/desktop/segnali", json={"impronta": DISPOSITIVO}, headers=_auth(mondo))
    assert r.status == 200
    voci = await account_segnali.per_proprietario(ME)
    assert [v["tipo"] for v in voci if v["fonte"] == "desktop"] == ["dispositivo"]  # 127.0.0.1 non e' un IP pubblico


async def test_la_rotta_desktop_rifiuta_un_impronta_storta(mondo, repo):
    for corpo in ({"impronta": "ciao"}, {}, {"impronta": 5}):
        r = await mondo.client.post("/api/desktop/segnali", json=corpo, headers=_auth(mondo))
        assert r.status == 400 and (await r.json())["errore"] == "dati_non_validi"
