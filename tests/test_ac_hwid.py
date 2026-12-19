"""
tests/test_ac_hwid.py
=====================
HWID cambiati o falsificati (D205): impronte HMAC, reinstallazione pulita normale, cambi senza reinstallazione e identificativi
incoerenti sospetti; salvataggio su PostgreSQL vero (migrazione 1087) e confronto con l'ultima sessione della persona.
Funzioni coperte: SPEC D.19 (#179, D205)
"""

from __future__ import annotations

import pytest

from core import ac_confronti
from core import ac_confronti_logic as CL
from core import ac_hwid
from core import ac_hwid_logic as L
from core import ac_rischio_logic as K
from core.repositories.ac_hwid_repo import MAX_RIGHE_PERSONA, HwidRepository

CHIAVE = b"k" * 32


def _dati(**hwid) -> dict:
    base = {"letto": True, "sistema_seriale": "1" * 64, "scheda_seriale": "2" * 64, "uuid": "3" * 64, "segnaposto": 0,
            "telaio": 3, "machine_guid": "4" * 64, "installazione": "5" * 64}
    base.update(hwid)
    return {"hwid": base, "tpm": {"presente": True, "ek_pub": "ee" * 40},
            "identita": {"dischi": [{"seriale_sha256": "6" * 64}], "mac": [{"sha256": "7" * 64, "locale": False}]}}


def _imp(**hwid):
    return L.impronte(_dati(**hwid), CHIAVE)


def test_impronte_solo_hmac_e_senza_valori_di_fabbrica():
    imp = _imp(segnaposto=L.BIT_SEGNAPOSTO["uuid"])
    assert "uuid" not in imp and set(imp) == {"ek", "sistema_seriale", "scheda_seriale", "machine_guid", "installazione", "dischi", "mac"}
    testo = repr(imp)
    assert "1" * 64 not in testo and "ee" * 40 not in testo                 # mai i valori del PC
    assert L.impronte(_dati(), None) is None and L.impronte({}, CHIAVE) is None
    assert L.impronte(_dati(), b"x" * 32) != imp


def _tutto(prima, ora, tipo="firmware_cpu", stessa=None, **tracce):
    """Segnali di D205 e di D205-bis insieme, come li mette `core/ac_hwid.py`."""
    return sorted(set(L.confronta(prima, ora, tipo)) | set(L.coincidenze(L.punti(prima, ora, stessa, tipo, tracce))))


def test_stessa_macchina_e_reinstallazione_da_sola_sono_normali():
    assert _tutto(_imp(), _imp(), installazione_ore=5000) == []
    reinstallato = _imp(machine_guid="8" * 64, installazione="9" * 64)          # stesso PC, Windows nuovo, niente cambi dopo
    assert _tutto(_imp(), reinstallato, installazione_ore=3, discord_dopo_ore=0) == []
    assert _tutto(_imp(), _imp(installazione="9" * 64), installazione_ore=5000) == []   # aggiornamento di versione di Windows


def test_d205_bis_la_reinstallazione_non_scagiona():
    prima = {**_imp(), "tpm_tipo": "firmware_cpu"}
    nuovo = L.impronte({**_dati(machine_guid="8" * 64, installazione="9" * 64, scheda_seriale="a" * 64, sistema_seriale="b" * 64),
                        "tpm": {"ek_pub": "ff" * 40}}, CHIAVE)
    # TPM nuovo e Windows appena reinstallato: 2 punti
    assert _tutto(prima, nuovo, "firmware_cpu", installazione_ore=3) == [
        "hwid_coincidenze_2", "hwid_punto_tpm_cambiato", "hwid_punto_windows_recente"]
    # fTPM -> modulo esterno, Discord nella prima ora, driver tolto: lo schema intero
    segnali = _tutto(prima, nuovo, "modulo_esterno", installazione_ore=3, discord_dopo_ore=0, driver_senza_file=1)
    assert "hwid_coincidenze_4" in segnali and {f"hwid_punto_{p}" for p in (
        "tpm_cambiato", "tpm_non_di_serie", "windows_recente", "tempi_brevi", "tracce_driver")} <= set(segnali)
    # ID cambiati DOPO l'installazione (rispetto alla prima sessione di quella installazione), Windows recente
    partenza = _imp(installazione="9" * 64)
    dopo = _imp(installazione="9" * 64, scheda_seriale="c" * 64, uuid="d" * 64)
    assert "hwid_punto_id_cambiati_dopo" in _tutto(partenza, dopo, stessa=partenza, installazione_ore=20)
    # tracce sul PC senza storico: TPM installato dopo Windows (setupapi) e MachineGuid riscritto un'ora dopo
    tracce = {"setupapi": {"tpm_dopo": 1, "primo_dopo_ore": 1}, "guid_scritto_dopo_ore": 1, "installazione_ore": 6}
    assert L.coincidenze(L.punti(None, _imp(), None, "discreto", tracce)) == [
        "hwid_coincidenze_4", "hwid_punto_tpm_cambiato", "hwid_punto_windows_recente", "hwid_punto_id_cambiati_dopo",
        "hwid_punto_tempi_brevi"]
    # Windows recente e Discord subito, ma niente TPM né ID cambiati: nessun segnale
    assert L.coincidenze(L.punti(None, _imp(), None, "firmware_cpu", {"installazione_ore": 1, "discord_dopo_ore": 0,
                                                                         "driver_senza_file": 2})) == []
    # dischi o schede di rete fisse comparse o tolte dopo l'installazione
    disp = {"dispositivi": [{"classe": "disco", "presenti": 1, "tolti": 1, "nuovi_dopo": 0, "primo_dopo_ore": None}],
            "installazione_ore": 10}
    assert L.punti(None, _imp(), None, "firmware_cpu", disp) == ["windows_recente", "id_cambiati_dopo"]


def test_cambi_senza_reinstallazione_e_incoerenze():
    assert L.confronta(_imp(), _imp(sistema_seriale="b" * 64), "firmware_cpu") == [
        "hwid_cambiati_senza_reinstallazione", "hwid_incoerenti"]            # seriale nuovo, stesso EK
    assert L.confronta(_imp(), _imp(sistema_seriale="b" * 64), "modulo_esterno") == ["hwid_cambiati_senza_reinstallazione"]
    assert L.confronta(_imp(), _imp(machine_guid="8" * 64), "discreto") == ["hwid_machine_guid_cambiato_da_solo"]
    ek_nuovo = L.impronte({**_dati(), "tpm": {"ek_pub": "ff" * 40}}, CHIAVE)
    assert L.confronta(_imp(), ek_nuovo, "firmware_cpu") == ["hwid_cambiati_senza_reinstallazione", "hwid_incoerenti"]
    assert L.confronta(_imp(), _imp(machine_guid="8" * 64, installazione="9" * 64, scheda_seriale="a" * 64), "firmware_cpu") == [
        "hwid_incoerenti"]                                                  # reinstallato, ma scheda «nuova» con lo stesso TPM
    assert L.confronta(_imp(), ek_nuovo, "discreto") == ["hwid_cambiati_senza_reinstallazione"]


def test_dischi_e_mac_cambiano_da_soli_senza_segnale():
    nuovo = L.impronte({**_dati(), "identita": {"dischi": [{"seriale_sha256": "c" * 64}], "mac": []}}, CHIAVE)
    assert L.confronta(_imp(), nuovo, "firmware_cpu") == []
    assert L.confronta(None, _imp()) == []


def test_ogni_segnale_hwid_pesa_e_i_confronti_hanno_ek():
    assert sorted(set(L.SEGNALI) - set(K.SEGNALI)) == []
    assert sorted(set(CL.SEGNALI) - set(K.SEGNALI)) == []
    voci = CL.voci({"tpm": {"presente": True, "ek_pub": "ee" * 40, "produttore": 0x494E5443},
                    "bios_impronta": {"scheda": {"produttore": "A", "prodotto": "B"}}})
    assert {v.tipo for v in voci} == {"ek", "tpm_produttore"}
    assert [v.tipo for v in CL.proteggi(voci, None)] == ["tpm_produttore"]  # l'EK senza chiave non si confronta


# ------------------------------------------------------------------ PostgreSQL
@pytest.fixture
def repo(clean_db, monkeypatch):
    monkeypatch.setenv(ac_confronti.VARIABILE_CHIAVE, "c" * 40)
    return HwidRepository(pool_provider=lambda: clean_db)


@pytest.mark.asyncio
async def test_salva_solo_quando_cambia_e_con_tetto(repo):
    await repo.salva(1, {"a": "x"}, "firmware_cpu")
    await repo.salva(1, {"a": "x"}, "firmware_cpu")
    assert await repo._pool.fetchval("SELECT count(*) FROM ac_hwid WHERE user_id = 1") == 1
    for i in range(MAX_RIGHE_PERSONA + 5):
        await repo.salva(1, {"a": str(i)}, "firmware_cpu")
    assert await repo._pool.fetchval("SELECT count(*) FROM ac_hwid WHERE user_id = 1") == MAX_RIGHE_PERSONA
    assert await repo.ultimo(1) == {"a": str(MAX_RIGHE_PERSONA + 4)} and await repo.ultimo(2) is None


@pytest.mark.asyncio
async def test_il_servizio_confronta_con_la_sessione_prima(repo, monkeypatch):
    monkeypatch.setattr("core.ac_tpm_logic.certificati.archivio_dei_costruttori", lambda: __import__("core.ac_tpm_certificati", fromlist=["x"]).Archivio())
    pool = repo._pool
    assert "hwid_cambiati_senza_reinstallazione" not in await ac_hwid.segnali(_dati(), 5, pool)
    segnali = await ac_hwid.segnali(_dati(scheda_seriale="f" * 64), 5, pool)
    assert "hwid_cambiati_senza_reinstallazione" in segnali
    valori = await pool.fetchval("SELECT valori::text FROM ac_hwid WHERE user_id = 5 ORDER BY id DESC LIMIT 1")
    assert "f" * 64 not in valori and "2" * 64 not in valori and '"tpm_tipo"' in valori
    assert await repo.prima_di_installazione(5, "x") is None
    assert await ac_hwid.segnali({"nonce": "ab" * 32}, 6, pool) == []        # rapporto senza sezioni nuove


@pytest.mark.asyncio
async def test_la_migrazione_accetta_ek_e_produttore_del_tpm(clean_db):
    await clean_db.execute("INSERT INTO ac_confronti (tipo, chiave, valore, user_id) VALUES ('ek', 'ek', 'x', 1), "
                           "('tpm_produttore', 'k', '494e5443', 1)")


@pytest.mark.asyncio
async def test_il_servizio_somma_i_punti_d205_bis(repo, monkeypatch):
    from core import ac_tpm_certificati

    monkeypatch.setattr("core.ac_tpm_logic.certificati.archivio_dei_costruttori", ac_tpm_certificati.Archivio)
    pool = repo._pool
    assert not [s for s in await ac_hwid.segnali(_dati(), 7, pool) if s.startswith("hwid_coincidenze")]
    dati = _dati(scheda_seriale="9" * 64, installazione_ore=4, discord_dopo_ore=0,
                 setupapi={"sezioni_dopo": 3, "tpm_dopo": 1, "disco_dopo": 0, "primo_dopo_ore": 1})
    segnali = await ac_hwid.segnali(dati, 7, pool)
    assert "hwid_coincidenze_4" in segnali and "hwid_punto_tpm_cambiato" in segnali and "hwid_punto_id_cambiati_dopo" in segnali
