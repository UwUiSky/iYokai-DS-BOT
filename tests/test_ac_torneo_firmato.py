"""
tests/test_ac_torneo_firmato.py
===============================
«Torneo aperto» deciso dal server (D210, SC4-2, W2, W6): il server firma l'apertura e le autorizzazioni per il servizio AC solo per
la build e la sessione della persona, con la sfida del servizio; mai le azioni che tolgono copertura a torneo in corso; ogni
rapporto si confronta con lo stato vero del torneo (aperto, sonde accese) e le differenze sono un segnale per lo staff, una volta
ogni mezz'ora. Nessuna esclusione.
"""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

from core import ac_build_servizio as B
from core import ac_controllo as C
from core import ac_torneo_logic as TL
from core import iyokai_ac_servizio as S
from core.iyokai_ac_logic import ErroreAC
from tests.support.ac_firma_finta import PC, PREDEFINITA, firmato, prepara_build, prepara_sessione, variante_di_prova
from tests.test_ac_build import _torneo_ac, segnali  # noqa: F401
from tests.test_ac_rapporto import _abi2
from tests.test_iyokai_ac import AMB, repo  # noqa: F401

CHIAVE = ec.derive_private_key(0xC0FFEE1234, ec.SECP256R1())
AMB_T = {TL.VARIABILE_CHIAVE: CHIAVE.private_numbers().private_value.to_bytes(32, "big").hex()}
SFIDA = "5a" * 32
RADICE = Path(__file__).resolve().parents[1]


def _corpo(torneo_id, azione="apri", build=PREDEFINITA, sessione=TL.SESSIONE_VUOTA, sfida=SFIDA):
    return {"torneo": torneo_id, "azione": azione, "sfida": sfida, "build": build, "sessione": sessione}


def _verifica(messaggio: str) -> list[str]:
    """Il messaggio come lo legge il servizio: sette righe, firma P-256 sul SHA-256 delle righe, con la chiave pubblica del server."""
    corpo, firma = messaggio.rsplit("\nFIRMA ", 1)
    der = encode_dss_signature(int(firma[:64], 16), int(firma[64:], 16))
    CHIAVE.public_key().verify(der, corpo.encode("ascii"), ec.ECDSA(hashes.SHA256()))
    return corpo.split("\n")


async def test_l_apertura_si_firma_solo_per_la_build_della_persona(repo):  # noqa: F811
    t, _ = await _torneo_ac(repo)
    await prepara_build(t["id"], 11)
    esito = await B.autorizza_torneo(11, _corpo(t["id"]), AMB_T)
    righe = _verifica(esito["messaggio"])
    adesso = int(datetime.now(timezone.utc).timestamp())
    assert righe[:5] == ["IYAC-TORNEO 1", "apri", str(t["id"]), PREDEFINITA, TL.SESSIONE_VUOTA] and righe[6] == SFIDA
    assert abs(int(righe[5]) - (adesso + TL.APRI_S)) <= 5 and esito["scadenza"] == int(righe[5])
    for corpo, chiave in ((_corpo(t["id"], build=variante_di_prova(40)), "ac_autorizzazione_non_valida"),   # build di nessuno
                          ({**_corpo(t["id"]), "azione": "spegni_tutto"}, "ac_autorizzazione_non_valida"),
                          ({**_corpo(t["id"]), "sfida": "XY" * 32}, "ac_autorizzazione_non_valida")):
        with pytest.raises(ErroreAC) as e:
            await B.autorizza_torneo(11, corpo, AMB_T)
        assert e.value.chiave == chiave
    with pytest.raises(ErroreAC) as e:   # la build è di 11, non di 12
        await B.autorizza_torneo(12, _corpo(t["id"]), AMB_T)
    assert e.value.chiave in ("ac_autorizzazione_non_valida", "ac_build_non_ammessa")
    with pytest.raises(ErroreAC) as e:
        await B.autorizza_torneo(11, _corpo(t["id"]), {})
    assert e.value.chiave == "ac_torneo_chiave_mancante"


async def test_la_sessione_se_c_e_deve_essere_quella_registrata(repo):  # noqa: F811
    t, _ = await _torneo_ac(repo)
    await prepara_sessione(t["id"], 11)
    giusta = hashlib.sha256(bytes.fromhex(PC.chiave)).hexdigest()
    assert TL.impronta_sessione(PC.chiave) == giusta
    esito = await B.autorizza_torneo(11, _corpo(t["id"], "riavvio", sessione=giusta), AMB_T)
    righe = _verifica(esito["messaggio"])
    assert righe[1] == "riavvio" and righe[4] == giusta
    assert int(righe[5]) - int(datetime.now(timezone.utc).timestamp()) <= TL.AUTORIZZAZIONE_S
    with pytest.raises(ErroreAC) as e:
        await B.autorizza_torneo(11, _corpo(t["id"], "riavvio", sessione="77" * 32), AMB_T)
    assert e.value.chiave == "ac_autorizzazione_non_valida"


@pytest.mark.parametrize("azione", TL.AZIONI_DI_CHIUSURA)
async def test_a_torneo_in_corso_nessuno_spegne_il_controllo(repo, azione):  # noqa: F811
    t, _ = await _torneo_ac(repo)
    await prepara_build(t["id"], 11)
    with pytest.raises(ErroreAC) as e:
        await B.autorizza_torneo(11, _corpo(t["id"], azione), AMB_T)
    assert e.value.chiave == "ac_torneo_in_corso"
    await repo._pool.execute("UPDATE tornei SET stato = 'chiuso', chiuso_il = now() WHERE id = $1", t["id"])
    assert _verifica((await B.autorizza_torneo(11, _corpo(t["id"], azione), AMB_T))["messaggio"])[1] == azione
    with pytest.raises(ErroreAC) as e:   # a torneo chiuso non si riapre e non si riavvia
        await B.autorizza_torneo(11, _corpo(t["id"], "riavvio"), AMB_T)
    assert e.value.chiave == "ac_build_non_ammessa"


async def test_senza_consenso_niente_apertura(repo):  # noqa: F811
    t, _ = await _torneo_ac(repo)
    await prepara_build(t["id"], 11)
    await S.revoca_consenso(11, t["id"], "anticheat")
    with pytest.raises(ErroreAC) as e:
        await B.autorizza_torneo(11, _corpo(t["id"]), AMB_T)
    assert e.value.chiave == "ac_consenso_mancante"


def test_differenze_dal_torneo():
    r = {"copertura": {"torneo_aperto": False}, "sonde_accese": False}
    assert TL.differenze_dal_torneo(r, True) == ["torneo_chiuso_nel_servizio", "sonde_spente"]
    assert TL.differenze_dal_torneo(r, False) == []
    assert TL.differenze_dal_torneo({"copertura": {"torneo_aperto": True}, "sonde_accese": True}, True) == []
    assert TL.differenze_dal_torneo({}, True) == []   # sezioni assenti (ABI 1): non è una differenza


async def test_un_rapporto_che_dice_torneo_chiuso_a_torneo_in_corso_e_un_segnale(repo, segnali, monkeypatch):  # noqa: F811
    from tests.test_ac_rischio import _in_corso
    monkeypatch.setattr(C, "_ricordati", {})
    m = await _in_corso(repo)
    await repo._pool.execute("UPDATE tornei SET ac_richiesto = TRUE WHERE id = $1", m["torneo_id"])
    r = _abi2()
    r["copertura"]["torneo_aperto"] = False
    esito = await S.registra_rapporto(11, await firmato(m["id"], r), AMB)
    assert esito["non_firmato"] is None
    diversi = [d for tipo, d in segnali if tipo == "stato_torneo_diverso"]
    assert diversi == [{"differenze": ["torneo_chiuso_nel_servizio", "sonde_spente"], "match": m["id"]}]
    await S.registra_rapporto(11, await firmato(m["id"], r), AMB)   # lo stesso avviso non si ripete subito
    assert len([1 for tipo, _ in segnali if tipo == "stato_torneo_diverso"]) == 1
    assert await repo.manomissione(m["torneo_id"], 11) is None      # mai un'esclusione


def test_la_rotta_e_i_testi_ci_sono_in_tutte_le_lingue():
    api = (RADICE / "core" / "anticheat" / "iyokai_ac_api.py").read_text(encoding="utf-8")
    assert 'app.router.add_post("/api/ac/torneo", protetta(autorizza_torneo))' in api
    chiavi = [f"ac_staff_segnale_{s}" for s in C.SEGNALI] + ["ac_autorizzazione_non_valida", "ac_torneo_chiave_mancante",
                                                             "ac_torneo_in_corso"]
    for cat in (RADICE / "locales").glob("*/testi.json"):
        testi = json.loads(cat.read_text(encoding="utf-8"))
        assert [k for k in chiavi if k not in testi] == [], cat.parent.name


# ------------------------------------------------------------------ W4: elenco firmato vecchio
PUBBLICATO = ("2026-12-01", "aa" * 32)


def test_differenze_elenco():
    assert TL.elenco_pubblicato({"AC_ELENCO_ULTIMO": "2026-12-01 " + "aa" * 32}) == PUBBLICATO
    assert TL.elenco_pubblicato({"AC_ELENCO_ULTIMO": "ieri"}) is None and TL.elenco_pubblicato({}) is None
    e = lambda **k: {"elenco": {"stato": "ok", "data": "2026-12-01", "sha256": "aa" * 32, **k}}  # noqa: E731
    assert TL.differenze_elenco(e(), PUBBLICATO) == []
    assert TL.differenze_elenco(e(data="2026-11-01"), PUBBLICATO) == ["elenco_vecchio 2026-11-01 < 2026-12-01"]
    assert TL.differenze_elenco(e(sha256="bb" * 32), PUBBLICATO) == ["elenco_diverso 2026-12-01"]
    assert TL.differenze_elenco(e(data="2027-01-01", sha256="bb" * 32), PUBBLICATO) == []   # più nuovo del server: va bene
    assert TL.differenze_elenco(e(stato="vecchio"), PUBBLICATO) == ["elenco_rimandato_vecchio"]
    assert TL.differenze_elenco(e(data="2026-11-01"), None) == [] and TL.differenze_elenco({}, PUBBLICATO) == []


async def test_un_rapporto_con_un_elenco_vecchio_e_un_segnale(repo, segnali, monkeypatch):  # noqa: F811
    from tests.test_ac_rischio import _in_corso
    monkeypatch.setattr(C, "_ricordati", {})
    monkeypatch.setenv("AC_ELENCO_ULTIMO", "2026-12-01 " + "aa" * 32)
    m = await _in_corso(repo)
    r = _abi2()
    r["elenco"] = {"stato": "ok", "data": "2026-10-03", "sha256": "cc" * 32}
    r["sonde_accese"] = True
    await S.registra_rapporto(11, await firmato(m["id"], r), AMB)
    assert [d["differenze"] for tipo, d in segnali if tipo == "stato_torneo_diverso"] == [["elenco_vecchio 2026-10-03 < 2026-12-01"]]


def test_il_servizio_rifiuta_un_elenco_piu_vecchio_e_tiene_quello_di_prima():
    import re as _re
    testo = (RADICE / "ac_driver" / "servizio" / "elenco.c").read_text(encoding="utf-8")
    corpo = testo[testo.index("IYAC_ELENCO_STATO IyacElencoCarica(IYAC_ELENCO *e, const BYTE *data, size_t len)"):]
    assert "IyacElencoCaricaIn(&nuovo, data, len)" in corpo
    assert corpo.index("return IYAC_ELENCO_VECCHIO;") < corpo.index("IyacElencoLibera(e);")   # l'elenco in uso non si tocca
    assert "strcmp(nuovo.data, e->data) < 0" in corpo and "strcmp(nuovo.data, vista) < 0" in corpo
    assert "IyacElencoSalvaData(nuovo.data)" in corpo and _re.search(r'case IYAC_ELENCO_VECCHIO: return "vecchio";', testo)
