"""
tests/test_tornei_ritardatari.py
================================
Ritardatari (D201): dopo T-10 le iscrizioni da sé restano chiuse, ma lo staff può ammettere a mano; l'ammesso deve comunque accettare l'anticheat,
il giro T-10 non lo tocca, lo storico dice chi e quando, lo staff lo vede «AC non pronto».
Funzioni coperte: SPEC D.17 (#179, D201)
"""

from datetime import timedelta

import pytest

from core import ac_build_servizio as B_
from core import iyokai_ac_servizio as S
from core import tornei_flusso_servizio as F
from core.iyokai_ac_logic import ErroreAC
from tests.test_ac_registrazioni import G, ORG
from tests.test_tornei_flusso_consenso import A, B, C, INIZIO, _accetta, _torneo
from tests.test_tornei_flusso_consenso import flusso  # noqa: F401 - fixture
from tests.test_ac_spazio import repo  # noqa: F401 - fixture

STAFF = 900


async def test_dopo_t_meno_10_lo_staff_ammette_un_ritardatario_e_resta_lo_storico(flusso):  # noqa: F811
    t = await _torneo(flusso, giocatori=(A,))
    await _accetta(flusso, t, A)
    await F.giro_consenso(INIZIO - timedelta(minutes=10))
    with pytest.raises(ErroreAC) as e:
        await S.iscrivi(t["id"], G, B, INIZIO - timedelta(minutes=5))   # da sé: chiuso
    assert e.value.chiave == "ac_iscrizione_senza_consenso"
    esito = await S.ammetti_ritardatario(t["id"], G, B, STAFF, e_staff=True)
    assert esito["user_id"] == B and await flusso.e_iscritto(t["id"], B)
    storico = (await flusso.ammessi_a_mano(t["id"]))[B]
    assert storico["staff_id"] == STAFF and storico["created_at"] is not None
    with pytest.raises(ErroreAC) as e:
        await S.ammetti_ritardatario(t["id"], G, B, STAFF, e_staff=True)
    assert e.value.chiave == "ac_gia_iscritto"


async def test_chi_non_e_staff_non_ammette(flusso):  # noqa: F811
    t = await _torneo(flusso, giocatori=(A,))
    with pytest.raises(ErroreAC) as e:
        await S.ammetti_ritardatario(t["id"], G, B, A, e_staff=False)
    assert e.value.chiave == "ac_non_staff" and not await flusso.e_iscritto(t["id"], B)


async def test_l_ammissione_vale_solo_a_torneo_aperto_con_l_ac_e_del_proprio_server(flusso):  # noqa: F811
    t = await _torneo(flusso, giocatori=(A,))
    with pytest.raises(ErroreAC) as e:
        await S.ammetti_ritardatario(t["id"], G + 1, B, STAFF, e_staff=True)
    assert e.value.chiave == "ac_torneo_sconosciuto"
    senza = await _torneo(flusso, ac=False, giocatori=())
    with pytest.raises(ErroreAC) as e:
        await S.ammetti_ritardatario(senza["id"], G, B, STAFF, e_staff=True)
    assert e.value.chiave == "ac_ammissione_senza_ac"
    await S.imposta_stato(t["id"], G, "chiuso")
    with pytest.raises(ErroreAC) as e:
        await S.ammetti_ritardatario(t["id"], G, B, STAFF, e_staff=True)
    assert e.value.chiave == "ac_torneo_non_aperto"


async def test_l_ammissione_rispetta_i_tornei_sovrapposti(flusso):  # noqa: F811
    primo = await _torneo(flusso, giocatori=(B,))
    secondo = await S.crea_torneo(G, ORG, "Altra", "CS2")
    await S.imposta_stato(secondo["id"], G, "aperto")
    await flusso._pool.execute("UPDATE tornei SET ac_richiesto = TRUE, inizio_previsto = $2 WHERE id = $1", secondo["id"], INIZIO + timedelta(hours=2))
    with pytest.raises(ErroreAC) as e:
        await S.ammetti_ritardatario(secondo["id"], G, B, STAFF, e_staff=True)
    assert e.value.chiave == "ac_torneo_sovrapposto" and primo["id"] != secondo["id"]


async def test_chi_e_uscito_dal_torneo_non_si_ammette(flusso):  # noqa: F811
    t = await _torneo(flusso, giocatori=(A, B))
    await _accetta(flusso, t, A)
    await F.giro_consenso(INIZIO)   # B non ha accettato: esce
    with pytest.raises(ErroreAC) as e:
        await S.ammetti_ritardatario(t["id"], G, B, STAFF, e_staff=True)
    assert e.value.chiave == "ac_ammissione_escluso"


async def test_il_giro_t_meno_10_non_esclude_l_ammesso_a_mano(flusso):  # noqa: F811
    t = await _torneo(flusso, giocatori=(A,))
    await _accetta(flusso, t, A)
    await S.ammetti_ritardatario(t["id"], G, B, STAFF, e_staff=True)
    await F.giro_consenso(INIZIO)
    assert sorted(await flusso.iscritti(t["id"])) == [A, B] and not await flusso.e_escluso(t["id"], B)


async def test_l_ammesso_non_riceve_il_pacchetto_finche_non_accetta_e_lo_staff_lo_vede_non_pronto(flusso, monkeypatch):  # noqa: F811
    monkeypatch.setattr(B_, "repo", flusso)
    t = await _torneo(flusso, giocatori=(A,))
    await _accetta(flusso, t, A)
    await F.giro_consenso(INIZIO)
    await S.ammetti_ritardatario(t["id"], G, B, STAFF, e_staff=True)
    with pytest.raises(ErroreAC) as e:
        await B_.pacchetto(B, t["id"])
    assert e.value.chiave == "ac_consenso_mancante"
    righe = {r["user_id"]: r for r in await F.stato_iscritti(t["id"], G)}
    assert righe[B]["ac_pronto"] is False and righe[B]["ammesso_da"] == STAFF and righe[A]["ammesso_da"] is None
    await S.accetta_consenso(B, t["id"], t["versione_informativa"], False, G, modulo="anticheat", durata_minuti=180)
    righe = {r["user_id"]: r for r in await F.stato_iscritti(t["id"], G)}
    assert righe[B]["ac_pronto"] is False   # ha accettato ma il pacchetto non è ancora stato scaricato


async def test_il_messaggio_privato_dell_ammesso_e_nelle_10_lingue_e_non_alza_errori():
    import json
    from pathlib import Path

    for lingua in ("it", "en-US", "de", "es-ES", "fr", "ja", "ko", "ru", "uk", "zh-CN"):
        dati = json.loads((Path(__file__).resolve().parent.parent / "locales" / lingua / "testi.json").read_text(encoding="utf-8"))
        for chiave in ("ac_ammissione_dm", "ac_ammesso_ok", "ac_non_staff", "ac_iscritto_non_pronto", "pw_tornei_ok_ammesso", "pw_tornei_err_sovrapposto"):
            assert dati.get(chiave), (lingua, chiave)

    class BotRotto:
        async def fetch_user(self, _):
            raise RuntimeError("chiuso")

    class Torneo(dict):
        pass

    assert await F.avvisa_ammesso(BotRotto(), Torneo(guild_id=1, nome="Coppa"), 5) is False


async def test_ammissione_rifiutata_non_lascia_lo_storico(flusso):  # noqa: F811
    """D201: `ammetti` non scrive tornei_ammissioni se l'iscrizione esisteva già (la persona non salta il giro T-10)."""
    t = await _torneo(flusso, giocatori=(B,))
    assert await flusso.ammetti(t["id"], B, STAFF) is False
    assert B not in await flusso.ammessi_a_mano(t["id"])


async def test_ritiro_toglie_l_ammissione_a_mano(flusso):  # noqa: F811
    """D201: chi è ammesso a mano, si ritira e si riscrive da solo non resta esente dal giro T-10."""
    t = await _torneo(flusso, giocatori=())
    await S.ammetti_ritardatario(t["id"], G, A, STAFF, e_staff=True)
    await S.ritira(t["id"], G, A)
    assert A not in await flusso.ammessi_a_mano(t["id"])


async def test_il_compagno_di_chi_non_ha_accettato_non_esce_se_e_ammesso_a_mano(flusso):  # noqa: F811
    """D201: l'ammesso a mano non ha esclusione automatica nemmeno come compagno di squadra di chi esce."""
    t = await _torneo(flusso, giocatori=(A,))
    await S.ammetti_ritardatario(t["id"], G, B, STAFF, e_staff=True)
    await S.crea_match(t["id"], G, "Duo", [A, B], {A: 1, B: 1})
    await F.giro_consenso(INIZIO)
    assert await flusso.e_escluso(t["id"], A) and not await flusso.e_escluso(t["id"], B)
    assert B in await flusso.iscritti(t["id"])
