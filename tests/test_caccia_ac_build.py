"""
tests/test_caccia_ac_build.py
=============================
Caccia ai bug sul lato server di iYokai AC (build, domande a sorpresa, pulizia; #179, D187, D197): ogni test descrive un difetto e oggi fallisce.
Funzioni coperte: SPEC D.19 (#179)
"""

import pytest

from core import ac_build_servizio as B
from core import iyokai_ac_servizio as S
from core.iyokai_ac_logic import ErroreAC
from tests.support.ac_firma_finta import PC, PREDEFINITA, firma_domanda, prepara_build, prepara_sessione, variante_di_prova
from tests.test_ac_build import _pulizia, _torneo_ac, escluse  # noqa: F401 - fixture
from tests.test_iyokai_ac import repo  # noqa: F401 - fixture


# ------------------------------------------------------------------ esclusioni che colpiscono un innocente
async def test_domanda_emessa_prima_del_ricambio_e_firmata_dalla_build_nuova_non_e_manomissione(repo, escluse):  # noqa: F811
    """
    D187+D197: la domanda nasce con la build A della sessione; prima della risposta il servizio si ricambia (build B, stessa persona,
    stesso torneo, sessione registrata). Il servizio nuovo firma con il SUO segreto: il server controlla con la chiave di A e la chiama
    `firma_non_valida` = manomissione certa, esclusione di giocatore e squadra. D197 (precisazione): una build superata da un ricambio
    è un segnale allo staff, mai un'esclusione.
    """
    t, _ = await _torneo_ac(repo)
    vecchia, nuova = variante_di_prova(40), variante_di_prova(41)
    await prepara_sessione(t["id"], 11, variante=vecchia)
    d = (await B.domanda(11, t["id"]))["domanda"]
    await prepara_build(t["id"], 11, nuova)
    await prepara_sessione(t["id"], 11, variante=nuova)          # ricambio completato
    try:
        await B.risposta(11, {"id": d["id"], "firma": firma_domanda(nuova, t["id"], d["sfida"])})
    except ErroreAC:
        pass
    assert escluse == [] and await repo.manomissione(t["id"], 11) is None


# ------------------------------------------------------------------ pulizia finale
async def test_la_pulizia_dopo_qualche_ora_dalla_chiusura_si_registra(repo):  # noqa: F811
    """
    A torneo chiuso non si scarica più una build (niente ricambio). Se l'ultimo download è di oltre 5 ore prima (ricambio ogni 4 ore,
    PC spento la notte dopo la chiusura), `controlla_impronta` dice `ac_build_scaduta` e la pulizia non entra mai: la chiave del
    torneo resta, le copie trovate non arrivano allo staff.
    """
    t, _ = await _torneo_ac(repo)
    await prepara_sessione(t["id"], 11)
    await repo._pool.execute("UPDATE tornei SET stato = 'chiuso', chiuso_il = now() WHERE id = $1", t["id"])
    await repo._pool.execute("UPDATE ac_build SET scaricata_il = now() - interval '6 hours' WHERE torneo_id = $1", t["id"])
    r = _pulizia()
    r["driver"]["variante"] = PREDEFINITA
    r["nonce"] = (await S.emetti_nonce(11))["nonce"]
    esito = await B.registra_pulizia(11, {"torneo": t["id"], "risposta": PC.risposta(r)})
    assert esito["nuova"] and await repo.sessione_ac(t["id"], 11) is None



# ------------------------------------------------------------------ rapporto di pulizia mandato tardi (D199)
async def _pulizia_tardi(repo, ore_dalla_chiusura, chiuso=True):  # noqa: F811
    t, _ = await _torneo_ac(repo)
    await prepara_sessione(t["id"], 11)
    if chiuso:
        await repo._pool.execute("UPDATE tornei SET stato = 'chiuso', chiuso_il = now() - make_interval(hours => $2) WHERE id = $1", t["id"], ore_dalla_chiusura)
    r = _pulizia()
    r["driver"]["variante"] = PREDEFINITA
    r["nonce"] = (await S.emetti_nonce(11))["nonce"]
    await repo._pool.execute("UPDATE ac_nonce SET scade_il = now() - interval '2 hours'")   # il nonce di 10 minuti è scaduto da un pezzo
    return t, {"torneo": t["id"], "risposta": PC.risposta(r)}


async def test_rapporto_di_pulizia_con_nonce_scaduto_si_accetta_a_torneo_chiuso_da_2_ore(repo):  # noqa: F811
    t, dati = await _pulizia_tardi(repo, 2)
    assert (await B.registra_pulizia(11, dati))["nuova"]
    with pytest.raises(ErroreAC):
        await B.registra_pulizia(11, dati)   # una volta sola


async def test_rapporto_di_pulizia_con_nonce_scaduto_si_rifiuta_dopo_8_giorni(repo):  # noqa: F811
    _, dati = await _pulizia_tardi(repo, 8 * 24)
    with pytest.raises(ErroreAC):
        await B.registra_pulizia(11, dati)


async def test_rapporto_di_pulizia_con_nonce_scaduto_si_rifiuta_a_torneo_aperto(repo):  # noqa: F811
    _, dati = await _pulizia_tardi(repo, 0, chiuso=False)
    with pytest.raises(ErroreAC):
        await B.registra_pulizia(11, dati)
