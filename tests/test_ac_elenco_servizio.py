"""
tests/test_ac_elenco_servizio.py
================================
L'elenco firmato di iYokai AC arriva al servizio (#179, D165, W4): il bot lo legge da un file scelto dall'owner, ne controlla forma e
firma e lo serve su `GET /api/ac/elenco`; data e impronta per W4 si ricavano dal file.
"""

import hashlib

import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from ac_driver.strumenti import elenco as E
from core import ac_elenco_file as F
from core import ac_torneo_logic as TL
from tests.test_desktop_api import _auth
from tests.test_iyokai_ac_api import ac, mondo  # noqa: F401
from tests.test_iyokai_ac import AMB, repo  # noqa: F401

CORPO = b"IYAC-ELENCO 1\ndata 2026-12-01\ndev 10EE 0666 xilinx\nven 10EE xilinx\n"


@pytest.fixture(autouse=True)
def _pulito(monkeypatch):
    for nome in ("AC_ELENCO_FILE", "AC_ELENCO_PUBBLICA", "AC_ELENCO_ULTIMO"):
        monkeypatch.delenv(nome, raising=False)
    F._pulisci_cache()


def _chiave():
    return ec.generate_private_key(ec.SECP256R1())


def _ambiente(tmp_path, chiave, contenuto=None, nome="elenco.txt"):
    percorso = tmp_path / nome
    percorso.write_bytes(E.costruisci(CORPO, chiave) if contenuto is None else contenuto)
    return {"AC_ELENCO_FILE": str(percorso), "AC_ELENCO_PUBBLICA": E.chiave_pubblica_xy(chiave.public_key()).hex()}


def test_un_elenco_buono_si_serve_e_porta_data_e_impronta(tmp_path):
    chiave = _chiave()
    amb = _ambiente(tmp_path, chiave)
    servito = F.servito(amb)
    dati = (tmp_path / "elenco.txt").read_bytes()
    assert servito.testo == dati and servito.data == "2026-12-01" and servito.sha256 == hashlib.sha256(dati).hexdigest()


@pytest.mark.parametrize("togli", ["AC_ELENCO_FILE", "AC_ELENCO_PUBBLICA"])
def test_senza_file_o_senza_chiave_nessun_elenco(tmp_path, togli):
    amb = _ambiente(tmp_path, _chiave())
    del amb[togli]
    assert F.servito(amb) is None


def test_file_assente_storto_troppo_grande_o_con_chiave_storta_non_si_servono(tmp_path):
    chiave = _chiave()
    amb = _ambiente(tmp_path, chiave)
    assert F.servito({**amb, "AC_ELENCO_FILE": str(tmp_path / "non_c_e.txt")}) is None
    assert F.servito({**amb, "AC_ELENCO_PUBBLICA": "zz" * 64}) is None
    assert F.servito({**amb, "AC_ELENCO_PUBBLICA": "00" * 64}) is None   # un punto che non sta sulla curva
    storto = tmp_path / "storto.txt"
    storto.write_bytes(b"non e un elenco\n")
    assert F.servito({**amb, "AC_ELENCO_FILE": str(storto)}) is None
    grande = tmp_path / "grande.txt"
    grande.write_bytes(b"x" * (E.MAX_BYTE + 1))
    assert F.servito({**amb, "AC_ELENCO_FILE": str(grande)}) is None


def test_una_firma_di_un_altro_o_un_corpo_cambiato_non_si_servono(tmp_path):
    amb = _ambiente(tmp_path, _chiave())
    altro = tmp_path / "altro.txt"
    altro.write_bytes(E.costruisci(CORPO, _chiave()))        # firmato da un'altra chiave
    assert F.servito({**amb, "AC_ELENCO_FILE": str(altro)}) is None
    cambiato = tmp_path / "cambiato.txt"
    cambiato.write_bytes((tmp_path / "elenco.txt").read_bytes().replace(b"xilinx", b"altrox", 1))
    assert F.servito({**amb, "AC_ELENCO_FILE": str(cambiato)}) is None


def test_un_file_riscritto_si_rilegge_senza_riavvio(tmp_path):
    chiave = _chiave()
    amb = _ambiente(tmp_path, chiave)
    assert F.servito(amb).data == "2026-12-01"
    (tmp_path / "elenco.txt").write_bytes(E.costruisci(CORPO.replace(b"2026-12-01", b"2026-12-15"), chiave))
    assert F.servito(amb).data == "2026-12-15"
    (tmp_path / "elenco.txt").write_bytes(b"rotto\n")
    assert F.servito(amb) is None


def test_un_file_rifiutato_non_mette_il_suo_contenuto_nel_log(tmp_path, caplog):
    amb = _ambiente(tmp_path, _chiave(), contenuto=b"SEGRETO-DI-PROVA\n")
    with caplog.at_level("DEBUG"):
        assert F.servito(amb) is None
    assert "SEGRETO-DI-PROVA" not in caplog.text and str(tmp_path) not in caplog.text


# ------------------------------------------------------------------ W4 senza lavoro a mano
def test_w4_ricava_data_e_impronta_dal_file_e_ripiega_su_ultimo(tmp_path):
    amb = _ambiente(tmp_path, _chiave())
    dati = (tmp_path / "elenco.txt").read_bytes()
    assert TL.elenco_pubblicato(amb) == ("2026-12-01", hashlib.sha256(dati).hexdigest())
    ripiego = "2026-11-01 " + "aa" * 32
    assert TL.elenco_pubblicato({"AC_ELENCO_ULTIMO": ripiego}) == ("2026-11-01", "aa" * 32)
    assert TL.elenco_pubblicato({**amb, "AC_ELENCO_FILE": str(tmp_path / "no.txt"), "AC_ELENCO_ULTIMO": ripiego}) == ("2026-11-01", "aa" * 32)
    assert TL.elenco_pubblicato({**amb, "AC_ELENCO_ULTIMO": ripiego})[0] == "2026-12-01"   # il file vince


# ------------------------------------------------------------------ rotta
async def test_la_rotta_elenco_vuole_il_token_e_dà_il_testo_cosi_com_e(ac, tmp_path, monkeypatch):  # noqa: F811
    assert (await ac.client.get("/api/ac/elenco")).status == 401
    r = await ac.client.get("/api/ac/elenco", headers=_auth(ac))
    assert r.status == 404 and (await r.json())["errore"] == "ac_elenco_assente"
    amb = _ambiente(tmp_path, _chiave())
    for k, v in amb.items():
        monkeypatch.setenv(k, v)
    r = await ac.client.get("/api/ac/elenco", headers=_auth(ac))
    assert r.status == 200 and r.content_type == "text/plain"
    assert await r.read() == (tmp_path / "elenco.txt").read_bytes()
    assert r.headers["X-Elenco-Sha256"] == hashlib.sha256((tmp_path / "elenco.txt").read_bytes()).hexdigest()


async def test_la_rotta_elenco_ha_un_limite_di_frequenza(ac, tmp_path, monkeypatch):  # noqa: F811
    for k, v in _ambiente(tmp_path, _chiave()).items():
        monkeypatch.setenv(k, v)
    stati = [(await ac.client.get("/api/ac/elenco", headers=_auth(ac))).status for _ in range(12)]
    assert stati[0] == 200 and 429 in stati


async def test_il_nonce_dice_l_impronta_dell_elenco_servito(ac, tmp_path, monkeypatch):  # noqa: F811
    assert "elenco" not in await (await ac.client.get("/api/ac/nonce", headers=_auth(ac))).json()
    for k, v in _ambiente(tmp_path, _chiave()).items():
        monkeypatch.setenv(k, v)
    dati = await (await ac.client.get("/api/ac/nonce", headers=_auth(ac))).json()
    assert dati["elenco"] == hashlib.sha256((tmp_path / "elenco.txt").read_bytes()).hexdigest()
