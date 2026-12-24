"""
tests/test_ac_monitor.py
========================
Fuser dello schermo lato server (D235): monitor con la stessa struttura e un'altra identità sullo stesso PC, nome e risposta DDC
diversi da tutti gli altri con lo stesso modello, EDID sostituito dal registro. Ogni caso onesto deve restare senza segnali.
Funzioni coperte: SPEC D.19 (#187, D235)
"""

from __future__ import annotations

import pytest

from core import ac_confronti, ac_rischio_logic
from core import ac_confronti_logic as CL
from core import ac_hwid_logic as L
from core.anticheat import ac_ban_logic
from core.anticheat.ac_rapporto_logic import _SPEC, _Conto, _pulisci_valore
from desktop.iyokai_desktop import ac_avvio as A
from tests.test_ac_ban import CHIAVE, _gioca, db, h, pc  # noqa: F401
from tests.test_desktop_ac_avvio import _client
from tests.test_desktop_tornei_flusso import AcFinto, _tornei_con_flusso, torneo_finto, torneo_valido
from tests.test_desktop_tornei_moduli import amb  # noqa: F401

SEGNALE = "monitor_identita_cambiata"


def monitor(modello="GSM5B7F", seriale="vero", struttura="lg", nome="LG ULTRAGEAR", **altro) -> dict:
    return {"modello": modello, "seriale_sha256": seriale and h(f"{modello}{seriale}"), "valido": True, "sostituito": False,
            "nome": nome, "struttura": struttura and h(struttura)} | altro


def con(*monitor_, seme="pc0", ddc=(), **resto) -> dict:
    dati = pc(seme, **resto)
    dati["hwid"]["pezzi"] |= {"monitor": list(monitor_), "ddc": list(ddc)}
    return dati


FUSER = monitor("DEL41D9", "inventato", nome="DELL S2721DGF")


@pytest.mark.asyncio
async def test_il_fuser_che_inventa_modello_e_seriale_si_vede_sullo_stesso_pc(db):  # noqa: F811
    assert SEGNALE not in await _gioca(db, 11, con(monitor()))
    assert SEGNALE in await _gioca(db, 11, con(FUSER))
    assert SEGNALE not in await _gioca(db, 12, con(FUSER, seme="un altro pc", marca="MSI"))       # persona nuova: nessun prima


@pytest.mark.parametrize("prima,ora", [
    ([monitor()], [monitor()]),
    ([monitor()], [monitor("DEL41D9", "nuovo", "dell")]),                              # monitor nuovo davvero
    ([monitor()], [monitor(seriale="sostituito in garanzia")]),                        # stesso modello ricomprato
    ([monitor()], [monitor("GSM5B80")  | {"seriale_sha256": monitor()["seriale_sha256"]}]),   # altra presa: cambia solo il prodotto
    ([monitor(), FUSER], [FUSER]),                                                     # due gemelli insieme, poi uno staccato
    ([monitor()], [monitor(), FUSER]),                                                 # il gemello si aggiunge, il primo resta
    ([monitor()], [monitor("DEL41D9", None)]),                                         # senza seriale non si dice niente
    ([monitor()], [monitor("DEL41D9", "x", None)]),                                    # struttura non letta
])
def test_casi_onesti(prima, ora):
    a, b = L.impronte(con(*prima), CHIAVE), L.impronte(con(*ora), CHIAVE)
    assert not L.monitor_con_altra_identita(a, b)


def test_un_altro_pc_della_persona_non_conta():
    a, b = L.impronte(con(monitor()), CHIAVE), L.impronte(con(FUSER, seme="portatile", marca="Lenovo"), CHIAVE)
    assert not L.monitor_con_altra_identita(a, b)
    vecchio = {k: v for k, v in a.items() if k != "schermi"}                           # impronte salvate prima di D235
    assert not L.monitor_con_altra_identita(vecchio, L.impronte(con(FUSER), CHIAVE))


def test_niente_in_chiaro_e_i_pezzi_del_ban_restano_quelli():
    imp = L.impronte(con(monitor()), CHIAVE)
    assert not any(v in str(imp) for v in ("GSM5B7F", "ULTRAGEAR", h("lg"), monitor()["seriale_sha256"]))
    assert ac_ban_logic.pezzi(imp) == ac_ban_logic.pezzi({k: v for k, v in imp.items() if k != "schermi"})


def test_edid_sostituito_e_un_segnale_leggero():
    dati = con(monitor(sostituito=True))
    assert L.pezzi_incoerenti(dati) == ["monitor_edid_sostituito"] and L.pezzi_incoerenti(con(monitor())) == []


@pytest.mark.asyncio
async def test_nome_e_ddc_diversi_da_tutti_gli_altri_con_lo_stesso_modello(db):  # noqa: F811
    ddc = {"modello": "GSM5B7F", "modello_ddc": 77, "controllore": 9}
    for n in range(10):
        dati = con(monitor(seriale=f"n{n}"), seme=f"p{n}", ddc=[ddc])
        assert not [s for s in await ac_confronti.segnali(dati, 100 + n, db) if s.startswith("monitor_")]
        await ac_confronti.impara(dati, 100 + n, True, db)
    nomi = {"monitor_nome_diverso_dal_modello", "monitor_ddc_diverso_dal_modello"}
    falso = con(monitor(seriale="f", nome="HDMI Fuser"), seme="f", ddc=[ddc | {"modello_ddc": 5}])
    assert nomi <= set(await ac_confronti.segnali(falso, 200, db))
    onesto = con(monitor(seriale="o", nome="LG Ultragear"), seme="o")                  # maiuscole diverse, DDC spento
    assert not nomi & set(await ac_confronti.segnali(onesto, 201, db))


def test_serve_il_90_per_cento_e_i_modelli_senza_prodotto_non_si_confrontano():
    v = [CL.Voce("monitor_nome", "gsm5b7f", "altro")]
    chiave = ("monitor_nome", "gsm5b7f")
    assert CL.segnali(v, {}, {}, {chiave: {"lg": 17, "lg hdr": 3}}) == []
    assert CL.segnali(v, {}, {}, {chiave: {"lg": 18, "lg hdr": 2}}) == ["monitor_nome_diverso_dal_modello"]
    assert not [x for x in CL.voci(con(monitor("AAA0000"))) if x.tipo == "monitor_nome"]
    assert not [x for x in CL.voci(con(monitor(nome=""))) if x.tipo == "monitor_nome"]


def test_da_soli_i_segnali_dei_monitor_non_arrivano_mai_all_avviso_alto():
    nuovi = {"monitor_edid_sostituito", SEGNALE, "monitor_nome_diverso_dal_modello", "monitor_ddc_diverso_dal_modello"}
    pesi = {n: ac_rischio_logic.SEGNALI[n][0] for n in nuovi}
    assert sum(pesi.values()) < ac_rischio_logic.SOGLIA_AVVISO                         # tutti e quattro insieme: ancora sotto


def test_il_rapporto_accetta_i_campi_nuovi_e_anche_quelli_vecchi():
    pezzi = con(monitor(), ddc=[{"modello": "GSM5B7F", "modello_ddc": 1, "controllore": 2}])["hwid"]["pezzi"]
    vecchio = {"monitor": [{"modello": "GSM5B7F", "seriale_sha256": None, "valido": True, "sostituito": False}]}
    for dati in (pezzi, vecchio):
        conto = _Conto()
        assert _pulisci_valore(_SPEC["hwid"][1]["pezzi"], dati, conto) == dati and conto.scartati == 0


# ---------------------------------------------------------------- Desktop
def test_schermi_va_al_servizio_e_il_rifiuto_ha_il_suo_codice():
    c, pipe = _client({"schermi": "ok"}, {"schermi": "rifiutato"})
    assert c.schermi(b"abc") == {"schermi": "ok"} and pipe.richieste == [b"SCHERMI abc"]
    with pytest.raises(A.ErroreAc) as e:
        c.schermi(b"abc")
    assert e.value.codice == "schermi_rifiutati"
    with pytest.raises(A.ErroreAc):
        c.schermi(b"")


class Schermi:
    def __init__(self):
        self.ora, self.letture = ("GSM5B7F",), 0

    def collegati(self):
        return self.ora

    def raccogli(self):
        self.letture += 1
        return b"dati%d" % self.letture


def test_il_ddc_si_legge_una_volta_e_poi_solo_se_cambiano_gli_schermi(amb):  # noqa: F811
    ac, modulo, subito = AcFinto(), Schermi(), lambda f: f()
    mandati, accetta = [], [False]

    def schermi(dati):
        if not accetta[0]:
            raise A.ErroreAc("schermi_rifiutati")
        mandati.append(dati)

    ac.schermi = schermi
    t = _tornei_con_flusso(amb, ac, lambda: {"tornei": [], "esclusi": [], "chiusi": []})
    t.elenco = [{**torneo_valido(torneo_finto()), "gioco": "CS2"}]
    assert t.invia_schermi(subito, modulo) is False and modulo.letture == 0            # torneo non seguito
    t.flusso.seguiti.add(5)
    for _ in range(3):                                                                 # torneo non ancora aperto: si rimanda, senza rileggere
        t.invia_schermi(subito, modulo)
    assert modulo.letture == 1 and mandati == [] and isinstance(t.errore_schermi, A.ErroreAc)
    accetta[0] = True
    for _ in range(3):
        t.invia_schermi(subito, modulo)
    assert modulo.letture == 1 and mandati == [b"dati1"] and t.errore_schermi is None
    modulo.ora = ("DEL41D9",)                                                          # riconnesso o cambiato durante il torneo
    t.invia_schermi(subito, modulo)
    assert modulo.letture == 2 and mandati == [b"dati1", b"dati2"]
