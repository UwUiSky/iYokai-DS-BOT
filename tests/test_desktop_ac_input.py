"""
tests/test_desktop_ac_input.py
==============================
Tempi e movimento di mouse e controller misurati dal Desktop in modalità torneo (AC6, D197): forma della struttura fissa,
invio con INPUT al servizio, giro in un filo a parte solo per i tornei seguiti, mai su sistemi diversi da Windows.
Funzioni coperte: SPEC D.19 (#179, D197, AC6 voce 2)
"""

from __future__ import annotations

import pytest

from desktop.iyokai_desktop import ac_avvio as A
from desktop.iyokai_desktop import ac_input as I
from tests.test_desktop_ac_avvio import _client
from tests.test_desktop_tornei_flusso import AcFinto, _tornei_con_flusso, torneo_finto, torneo_valido
from tests.test_desktop_tornei_moduli import amb  # noqa: F401


def test_la_struttura_ha_la_forma_del_servizio():
    dati = I.impacchetta(10_000, [{"vid": 1, "pid": 2, "id": 3, "tipo": I.T_MOUSE, **I.Movimento().stat()}], scartati=2)
    assert len(dati) == I.DIMENSIONE == 20 + 8 * 64
    assert dati[:4] == I.MAGIC.to_bytes(4, "little") and dati[-64:] == bytes(64)
    with pytest.raises(ValueError):
        I.impacchetta(0, [])
    with pytest.raises(ValueError):
        I.impacchetta(10_000, [{}] * 9)


def test_raccolta_con_tetto_e_input_iniettato():
    r = I.Raccolta()
    for k in range(10):
        r.voce(k, I.T_MOUSE, f"HID#VID_000{k}&PID_0001")
    assert len(r.voci) == I.DISP_MAX and r.scartati == 2
    r = I.Raccolta()
    assert r.voce(None, I.T_MOUSE, None)["id"] == 0                      # senza dispositivo: un programma (SendInput)
    assert r.voce(1, I.T_GAMEPAD, "x")["id"] != 0


def test_input_va_al_servizio_e_il_rifiuto_ha_il_suo_codice():
    dati = I.impacchetta(10_000, [])
    c, pipe = _client({"input": "ok"}, {"input": "rifiutato"})
    assert c.input(dati) == {"input": "ok"} and pipe.richieste == [b"INPUT " + dati]
    with pytest.raises(A.ErroreAc) as e:
        c.input(dati)
    assert e.value.codice == "input_rifiutato"
    with pytest.raises(A.ErroreAc):
        c.input(b"")
    with pytest.raises(A.ErroreAc):
        c.giro_input(0)
    with pytest.raises(OSError):                                        # qui non c'è Windows: il giro non arriva alla pipe
        c.giro_input(10_000)
    assert len(pipe.richieste) == 2


def test_il_giro_parte_solo_per_i_tornei_seguiti_e_mai_due_insieme(amb):  # noqa: F811
    ac = AcFinto()
    ac.giro_input = lambda: ac.chiamate.append("input") or {"input": "ok"}
    t = _tornei_con_flusso(amb, ac, lambda: {"tornei": [], "esclusi": [], "chiusi": []})
    t.elenco = [{**torneo_valido(torneo_finto()), "gioco": "CS2"}]
    fili = []
    assert t.invia_input(fili.append) is False and fili == []          # torneo non seguito
    t.flusso.seguiti.add(5)
    assert t.invia_input(fili.append) is True and len(fili) == 1
    assert t.invia_input(fili.append) is False                         # il primo giro non è finito
    fili[0]()
    assert ac.chiamate == ["input"] and t.errore_input is None
    ac.giro_input = lambda: (_ for _ in ()).throw(A.ErroreAc("input_rifiutato"))
    assert t.invia_input(fili.append) is True
    fili[1]()
    assert isinstance(t.errore_input, A.ErroreAc) and t.invia_input(fili.append) is True
