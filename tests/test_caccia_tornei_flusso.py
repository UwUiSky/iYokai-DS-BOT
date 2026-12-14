"""
tests/test_caccia_tornei_flusso.py
==================================
Caccia ai bug sul flusso dei tornei con l'AC (giro T-10, D197, #179): ogni test descrive un difetto e oggi fallisce.
Funzioni coperte: SPEC D.17 (#179)
"""

from datetime import timedelta

from core import iyokai_ac_servizio as S
from core import tornei_flusso_servizio as F
from core.iyokai_ac_logic import ErroreAC
from tests.test_ac_registrazioni import G
from tests.test_tornei_flusso_consenso import A, B as B_, C, INIZIO, _accetta, _torneo
from tests.test_tornei_flusso_consenso import flusso  # noqa: F401 - fixture
from tests.test_ac_spazio import repo  # noqa: F401 - fixture


# ------------------------------------------------------------------ esclusioni che colpiscono un innocente
async def test_rinvio_del_torneo_non_fa_scadere_il_consenso_gia_dato(flusso):  # noqa: F811
    """
    Il consenso all'AC dura fino alla fine prevista (o inizio + 12 ore) più 2 ore, calcolata QUANDO si accetta. Se lo staff rinvia
    l'inizio prima del giro T-10, il consenso scade prima del nuovo inizio e il giro esclude come «rifiuto dell'anticheat» chi
    aveva accettato.
    """
    t = await _torneo(flusso, giocatori=(A,))
    await _accetta(flusso, t, A)
    nuovo = INIZIO + timedelta(days=3)
    await S.imposta_orari(t["id"], G, nuovo.strftime("%Y-%m-%d %H:%M"), None, None)
    t = await flusso.torneo(t["id"])
    assert t["inizio_previsto"] == nuovo
    await F.giro_consenso(nuovo - timedelta(minutes=10))
    assert await flusso.iscritti(t["id"]) == [A], "A aveva accettato l'AC ed è stato escluso dal giro T-10"


# ------------------------------------------------------------------ controllo aggirato
async def test_chi_si_iscrive_dopo_il_giro_t_meno_10_non_resta_senza_ac(flusso):  # noqa: F811
    """
    Il giro T-10 gira una volta sola. Chi si iscrive DOPO (o si ritira prima e si riscrive dopo) non è mai controllato: gioca nel
    torneo con l'AC senza averlo accettato. L'iscrizione dovrebbe chiudersi o chiedere il consenso subito.
    """
    t = await _torneo(flusso, giocatori=(A,))
    await _accetta(flusso, t, A)
    await S.iscrivi(t["id"], G, B_)
    await S.ritira(t["id"], G, B_)                             # B si toglie prima di T-10 ...
    await F.giro_consenso(INIZIO - timedelta(minutes=10))
    entrato = True
    try:
        await S.iscrivi(t["id"], G, B_)                        # ... e rientra dopo, senza consenso
        await S.iscrivi(t["id"], G, C)
    except ErroreAC:
        entrato = False
    await F.giro_consenso(INIZIO)
    senza = {u for u in await flusso.iscritti(t["id"]) if not await F.ha_accettato_ac(u, t, INIZIO)}
    assert not entrato or senza == set(), f"iscritti al torneo con l'AC senza consenso: {senza}"
