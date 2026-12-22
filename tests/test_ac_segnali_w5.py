"""
tests/test_ac_segnali_w5.py
===========================
W5 (SCF4b, D210): segnali per lo staff, mai esclusioni. Stessa EK del TPM attivata da due persone in tornei aperti, EK o HWID
cambiati durante il torneo, risposta giusta ma lenta alla domanda a sorpresa. PostgreSQL vero, TPM finto in software.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from core import ac_build_servizio as B
from core import ac_confronti
from core import ac_controllo as C
from core import ac_hwid
from core import iyokai_ac_servizio as S
from core.repositories.ac_hwid_repo import HwidRepository
from tests.support.ac_firma_finta import PC, PREDEFINITA, firma_sessione, prepara_build, prepara_sessione
from tests.test_ac_build import _torneo_ac, escluse, segnali  # noqa: F401
from tests.test_ac_hwid import _dati
from tests.test_iyokai_ac import repo  # noqa: F401

pytestmark = pytest.mark.asyncio
RADICE = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _dimentica(monkeypatch):
    monkeypatch.setattr(C, "_ricordati", {})


async def _attiva(torneo_id: int, utente: int) -> None:
    """Sessione con la AIK del TPM finto (stesso EK per tutti) e attivazione come la fa il servizio."""
    from tests import test_ac_tpm as TT

    await prepara_build(torneo_id, utente)
    area = TT.tpmt_public(TT.AIK)
    sfida = (await S.emetti_nonce(utente))["nonce"]
    esito = await B.registra_sessione(utente, {
        "torneo": torneo_id, "sfida": sfida, "chiave": PC.chiave, "fornitore": "tpm", "build": PREDEFINITA,
        "firma_build": firma_sessione(PREDEFINITA, torneo_id, sfida, PC.chiave, utente=utente),
        "aik": (TT.b2b(area) + TT.b2b(b"creazione")).hex(), "ek_pub": TT.ek_blob()})
    segreto = TT._attiva_in_software(TT.EK, bytes.fromhex(esito["attivazione"]), TT.nome(area))
    assert await B.attiva_aik(utente, {"torneo": torneo_id, "segreto": segreto.hex()}) == {"aik": "attivata"}


async def test_la_stessa_ek_per_due_persone_nello_stesso_torneo_e_un_segnale(repo, segnali, escluse):  # noqa: F811
    t, _ = await _torneo_ac(repo)
    await _attiva(t["id"], 11)
    assert segnali == []                                    # da sola non dice niente
    await _attiva(t["id"], 12)
    assert [tipo for tipo, _ in segnali] == ["ek_condivisa"] and segnali[0][1] == {"volte": 1, "dettaglio": ["<@11>"]}
    await _attiva(t["id"], 12)                              # la stessa cosa entro mezz'ora non si ripete
    assert len(segnali) == 1 and escluse == []


async def test_la_stessa_ek_in_un_altro_torneo_avvisa_entrambi_senza_nomi_di_fuori(repo, segnali, monkeypatch):  # noqa: F811
    arrivati = []

    async def avvisa(torneo_id, user_id, tipo, dati):
        arrivati.append((torneo_id, user_id, tipo, dati))

    monkeypatch.setattr(C, "_segnali", [])
    C.al_segnale(avvisa)
    t1, _ = await _torneo_ac(repo)
    t2, _ = await _torneo_ac(repo, utente=12)
    await _attiva(t1["id"], 11)
    await _attiva(t2["id"], 12)
    assert arrivati == [(t2["id"], 12, "ek_condivisa", {"volte": 1, "dettaglio": []}),
                        (t1["id"], 11, "ek_condivisa", {"volte": 1, "dettaglio": []})]


async def test_un_torneo_chiuso_non_conta(repo, segnali):  # noqa: F811
    t, _ = await _torneo_ac(repo)
    await _attiva(t["id"], 11)
    await repo._pool.execute("UPDATE tornei SET stato = 'chiuso' WHERE id = $1", t["id"])
    t2, _ = await _torneo_ac(repo, utente=12)
    await _attiva(t2["id"], 12)
    assert segnali == []


async def test_ek_o_hwid_cambiati_durante_il_torneo(clean_db, monkeypatch):
    monkeypatch.setenv(ac_confronti.VARIABILE_CHIAVE, "c" * 40)
    monkeypatch.setattr("core.ac_tpm_logic.certificati.archivio_dei_costruttori",
                        __import__("core.ac_tpm_certificati", fromlist=["x"]).Archivio)
    r = HwidRepository(pool_provider=lambda: clean_db)
    inizio = await clean_db.fetchval("SELECT now() - interval '1 minute'")
    assert await ac_hwid.cambi_in_torneo(_dati(), 5, inizio, clean_db) == []          # niente prima: niente da confrontare
    await ac_hwid.segnali(_dati(), 5, clean_db)                                       # la prima sessione del torneo
    assert await ac_hwid.cambi_in_torneo(_dati(), 5, inizio, clean_db) == []          # stesso PC
    altro = _dati(uuid="9" * 64, machine_guid="8" * 64)
    altro["tpm"]["ek_pub"] = "dd" * 40
    assert await ac_hwid.cambi_in_torneo(altro, 5, inizio, clean_db) == ["ek", "uuid", "machine_guid"]
    senza_tpm = _dati()
    del senza_tpm["tpm"]
    assert await ac_hwid.cambi_in_torneo(senza_tpm, 5, inizio, clean_db) == ["ek"]   # il TPM sparito conta
    cambiati_dischi = _dati()
    cambiati_dischi["identita"]["dischi"] = [{"seriale_sha256": "a" * 64}]
    assert await ac_hwid.cambi_in_torneo(cambiati_dischi, 5, inizio, clean_db) == []  # dischi e MAC si collegano e staccano
    dopo = await clean_db.fetchval("SELECT now() + interval '1 minute'")
    assert await ac_hwid.cambi_in_torneo(altro, 5, dopo, clean_db) == []              # visto prima del torneo: non è «durante»
    assert await ac_hwid.cambi_in_torneo(altro, 5, None, clean_db) == []
    monkeypatch.delenv(ac_confronti.VARIABILE_CHIAVE)
    assert await ac_hwid.cambi_in_torneo(altro, 5, inizio, clean_db) == []            # senza chiave niente impronte
    assert (await r.ultimo_visto(5))["valori"] == await r.ultimo(5)


async def test_il_servizio_avvisa_lo_staff_dei_cambi_durante_il_torneo(repo, segnali, monkeypatch):  # noqa: F811
    monkeypatch.setenv(ac_confronti.VARIABILE_CHIAVE, "c" * 40)
    monkeypatch.setattr("core.ac_tpm_logic.certificati.archivio_dei_costruttori",
                        __import__("core.ac_tpm_certificati", fromlist=["x"]).Archivio)
    t, _ = await _torneo_ac(repo)
    await S._cambi_in_torneo(t["id"], 11, _dati())                    # senza build del torneo: niente
    await prepara_sessione(t["id"], 11)
    await ac_hwid.segnali(_dati(), 11, repo._pool)
    await S._cambi_in_torneo(t["id"], 11, _dati())
    assert segnali == []
    await S._cambi_in_torneo(t["id"], 11, _dati(scheda_seriale="f" * 64))
    assert segnali == [("hwid_cambiati_in_torneo", {"dettaglio": ["scheda_seriale"]})]
    src = (RADICE / "core" / "anticheat" / "iyokai_ac_servizio.py").read_text(encoding="utf-8")
    corpo = src[src.index("async def registra_rapporto"):src.index("async def _confronta_col_torneo")]
    assert corpo.index("await _cambi_in_torneo(") < corpo.index("await _valuta_rischio(")   # prima che si salvino le impronte nuove


async def test_una_risposta_giusta_ma_lenta_e_un_segnale_una_volta(repo, segnali, escluse):  # noqa: F811
    from tests.support.ac_firma_finta import firma_domanda

    assert 1_000 < B.RISPOSTA_LENTA_MS <= 10_000 < B.RISPOSTA_MAX_MS     # pochi secondi, sotto il tetto della «tardiva»
    t, _ = await _torneo_ac(repo)
    await prepara_sessione(t["id"], 11)
    for lenta in (False, True, True):
        await repo._pool.execute("UPDATE ac_domande SET emessa_il = now() - interval '1 hour' WHERE torneo_id = $1", t["id"])
        d = (await B.domanda(11, t["id"]))["domanda"]
        if lenta:
            await repo._pool.execute("UPDATE ac_domande SET emessa_il = now() - make_interval(secs => $2) WHERE id = $1", d["id"],
                                     B.RISPOSTA_LENTA_MS / 1000 + 2)
        esito = await B.risposta(11, {"id": d["id"], "firma": firma_domanda(PREDEFINITA, t["id"], d["sfida"])})
        assert esito["esito"] == "giusta"
    assert [tipo for tipo, _ in segnali] == ["risposta_lenta"] and segnali[0][1]["dettaglio"][0].endswith(" ms")
    assert escluse == [] and await repo.manomissione(t["id"], 11) is None


def test_ogni_segnale_nuovo_ha_il_testo_per_lo_staff_in_tutte_le_lingue():
    import json

    for nome in ("risposta_lenta", "ek_condivisa", "hwid_cambiati_in_torneo"):
        assert nome in C.SEGNALI
        for cartella in filter(Path.is_dir, (RADICE / "locales").iterdir()):  # accanto può esserci RIEPILOGO.md
            testi = json.loads((cartella / "testi.json").read_text(encoding="utf-8"))
            frase = testi[f"ac_staff_segnale_{nome}"]
            assert "{utente}" in frase and "{torneo}" in frase and "{dettaglio}" in frase, (cartella.name, nome)
    migrazione = (RADICE / "core" / "migrations" / "1093_ac_ek_condivisa.sql").read_text(encoding="utf-8")
    assert "ON ac_tpm_attivazioni (ek_sha256)" in migrazione
