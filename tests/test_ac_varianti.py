"""
tests/test_ac_varianti.py
=========================
Varianti per torneo (D172): il server sa quali impronte dei file valgono per ogni torneo e in quale finestra di tempo; un
rapporto di un'altra variante, scaduta o non ancora valida si rifiuta senza salvare nulla; un torneo senza varianti non
cambia; il numero di varianti per torneo ha un tetto.
"""

from datetime import datetime, timedelta, timezone

import pytest

from core import ac_varianti_logic as V
from core import iyokai_ac_servizio as S
from core.iyokai_ac_logic import ErroreAC
from tests.support.ac_firma_finta import firmato, variante_di_prova
from tests.test_desktop_api import ME
from tests.test_ac_rapporto import _abi2
from tests.test_ac_rischio import _pulito
from tests.test_iyokai_ac import AMB, PULITO, _pronto, _v, repo  # noqa: F401

ORA = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
UNO, DUE = variante_di_prova(1), variante_di_prova(2)  # varianti con la loro build (D197)


def riga(sha, da=-1, a=24):
    return {"sha256": sha, "valida_da": ORA + timedelta(hours=da), "scade_il": ORA + timedelta(hours=a)}


def test_senza_varianti_nel_torneo_non_si_controlla_nulla():
    V.controlla(None, [], ORA)
    V.controlla(UNO, [], ORA)


def test_una_variante_valida_passa_le_altre_no():
    V.controlla(UNO, [riga(UNO), riga(DUE)], ORA)
    with pytest.raises(ErroreAC) as e:
        V.controlla("33" * 32, [riga(UNO)], ORA)
    assert e.value.chiave == "ac_variante_sconosciuta"
    with pytest.raises(ErroreAC) as e:  # un torneo con varianti non accetta un rapporto senza
        V.controlla(None, [riga(UNO)], ORA)
    assert e.value.chiave == "ac_variante_sconosciuta"


def test_una_variante_scaduta_o_non_ancora_valida_si_rifiuta_con_il_suo_errore():
    with pytest.raises(ErroreAC) as e:
        V.controlla(UNO, [riga(UNO, -48, -1)], ORA)
    assert e.value.chiave == "ac_variante_scaduta"
    with pytest.raises(ErroreAC) as e:
        V.controlla(UNO, [riga(UNO, 2, 30)], ORA)
    assert e.value.chiave == "ac_variante_scaduta"
    V.controlla(DUE, [riga(UNO, -48, -1), riga(DUE)], ORA)  # una scaduta e una valida: vale la valida


def test_la_durata_ha_limiti_e_l_impronta_e_di_64_esadecimali():
    assert V.durata_valida(V.DURATA_PREDEFINITA_ORE) == V.DURATA_PREDEFINITA_ORE
    for male in (0, -1, V.DURATA_MAX_ORE + 1, True, "5", None):
        with pytest.raises(ErroreAC):
            V.durata_valida(male)
    assert V.impronta_valida(UNO.upper()) == UNO
    for male in ("xyz", "11" * 31, None, 5):
        with pytest.raises(ErroreAC):
            V.impronta_valida(male)


async def _in_corso():
    t, m = await _pronto()
    await S.inizia_match(m["id"], 700)
    return t, m


def _con_variante(sha):
    r = _pulito()
    r["driver"]["variante"] = sha
    return r


async def test_un_torneo_senza_varianti_accetta_come_prima(repo):  # noqa: F811
    t, m = await _in_corso()
    await S.registra_rapporto(11, await firmato(m["id"], _pulito()), AMB)
    await S.registra_verdetto(11, _v(PULITO, m), AMB)
    assert len(await repo.verdetti_match(m["id"])) == 2


async def test_un_torneo_con_varianti_rifiuta_le_altre_e_non_salva_nulla(repo):  # noqa: F811
    t, m = await _in_corso()
    await S.aggiungi_variante(t["id"], 700, UNO, 24)
    with pytest.raises(ErroreAC) as e:
        await S.registra_rapporto(11, await firmato(m["id"], _con_variante(DUE)), AMB)
    assert e.value.chiave == "ac_variante_sconosciuta"
    with pytest.raises(ErroreAC):  # senza variante nel rapporto
        await S.registra_rapporto(11, await firmato(m["id"], _pulito()), AMB)
    with pytest.raises(ErroreAC):  # il verdetto semplice non ha firma: non basta
        await S.registra_verdetto(11, _v(PULITO, m), AMB)
    assert await repo.verdetti_match(m["id"]) == []
    await S.registra_rapporto(11, await firmato(m["id"], _con_variante(UNO)), AMB)
    assert len(await repo.verdetti_match(m["id"])) == 1


async def test_una_variante_scaduta_si_rifiuta(repo):  # noqa: F811
    t, m = await _in_corso()
    await S.aggiungi_variante(t["id"], 700, UNO, 24)
    await repo._pool.execute("UPDATE ac_varianti_torneo SET valida_da = now() - interval '3 days', scade_il = now() - interval '1 day'")
    with pytest.raises(ErroreAC) as e:
        await S.registra_rapporto(11, await firmato(m["id"], _con_variante(UNO)), AMB)
    assert e.value.chiave == "ac_variante_scaduta"


async def test_aggiungere_varianti_ha_un_tetto_e_un_torneo_e_del_suo_server(repo):  # noqa: F811
    t, _ = await _in_corso()
    with pytest.raises(ErroreAC) as e:
        await S.aggiungi_variante(t["id"], 999, UNO, 24)  # un altro server
    assert e.value.chiave == "ac_torneo_sconosciuto"
    for i in range(V.MAX_VARIANTI_PER_TORNEO):
        await S.aggiungi_variante(t["id"], 700, f"{i:064x}", 24)
    with pytest.raises(ErroreAC) as e:
        await S.aggiungi_variante(t["id"], 700, "ff" * 32, 24)
    assert e.value.chiave == "ac_troppe_varianti"
    await S.aggiungi_variante(t["id"], 700, f"{0:064x}", 48)  # la stessa impronta si rinnova: non conta come nuova
    assert len(await repo.varianti_torneo(t["id"])) == V.MAX_VARIANTI_PER_TORNEO
    assert (await repo.varianti_torneo(t["id"]))[0]["scade_il"] > datetime.now(timezone.utc) + timedelta(hours=30)


from tests.test_iyokai_ac_api import G as G_API, _consenso, _match_in_corso, _post, ac, mondo  # noqa: E402,F401


async def test_la_rotta_risponde_409_a_una_variante_scaduta_o_sconosciuta(ac):  # noqa: F811
    await _consenso(ac)
    m = await _match_in_corso(ac)
    await S.inizia_match(m["id"], G_API)
    await S.aggiungi_variante(ac.t["id"], G_API, UNO, 24)
    r = await _post(ac, "/api/ac/rapporto", await firmato(m["id"], _con_variante(DUE), utente=ME))
    assert r.status == 409 and (await r.json())["errore"] == "ac_variante_sconosciuta"
    await ac.ac_repo._pool.execute("UPDATE ac_varianti_torneo SET valida_da = now() - interval '2 days', scade_il = now() - interval '1 day'")
    r = await _post(ac, "/api/ac/rapporto", await firmato(m["id"], _con_variante(UNO), utente=ME))
    assert r.status == 409 and (await r.json())["errore"] == "ac_variante_scaduta"
    assert await ac.ac_repo.verdetti_match(m["id"]) == []
