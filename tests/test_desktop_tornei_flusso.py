"""
tests/test_desktop_tornei_flusso.py
===================================
Il flusso del torneo con l'AC nel Desktop (D197, voci 3 e 4 di TR1): riavvio forzato a T-5 (una volta), uscita dal torneo, popup di fine con
pulizia e riavvio. Contro un servizio AC finto; l'ora è quella del bot.
"""

import pytest

from desktop.iyokai_desktop.ac_avvio import ErroreAc
from desktop.iyokai_desktop.tornei import Tornei, flusso_valido, torneo_valido
from desktop.iyokai_desktop.tornei_flusso import Flusso
from tests.support.tornei_finto import torneo as torneo_finto

INIZIO = 10_000.0


class AcFinto:
    def __init__(self, copertura=None, disponibile=True, con_forzato=True, errore_forzato=None) -> None:
        self.disponibile = disponibile
        self.copertura = copertura or {"torneo_aperto": True, "partito_con_windows": False, "riavvio_necessario": True, "rinvii": 0}
        self.chiamate: list[str] = []
        self.errore_forzato = errore_forzato
        self.azioni = ["ora", "tra_5_minuti", "rimanda"]
        if con_forzato:
            self.riavvio_forzato = self._forzato

    def stato(self):
        return {"copertura": self.copertura}

    def _forzato(self):
        self.chiamate.append("forzato")
        if self.errore_forzato:
            raise ErroreAc(self.errore_forzato)

    def riavvio_tra_5_minuti(self):
        self.chiamate.append("attesa")

    def avviso(self):
        return {"azioni": self.azioni, "scade_tra_s": 300}

    def rimanda_riavvio(self):
        self.chiamate.append("rimanda")
        return {"riavvio": "ok"}

    def pulizia(self):
        self.chiamate.append("pulizia")

    def riavvio_ora(self):
        self.chiamate.append("ora")


def t5(id=5, ac=True, inizio=INIZIO):
    return {"id": id, "nome": "Coppa", "ac_richiesto": ac, "inizio_previsto": inizio, "riavvio_alle": inizio - 300}


def flusso(ac, ora, **kw):
    return Flusso(ac, lambda: ora[0], **kw)


def test_il_riavvio_forzato_parte_a_t_meno_5_e_una_sola_volta():
    ac, ora = AcFinto(), [INIZIO - 301]
    f = flusso(ac, ora)
    assert f.aggiorna([t5()], [], [], INIZIO - 301) == [] and ac.chiamate == []
    ora[0] = INIZIO - 300
    nuovi = f.aggiorna([t5()], [], [], INIZIO - 300)
    assert ac.chiamate == ["forzato"] and nuovi[0]["tipo"] == "riavvio" and nuovi[0]["scade_tra_s"] == 300 and nuovi[0]["rimandabile"] is True
    assert f.aggiorna([t5()], [], [], INIZIO - 290) == [] and ac.chiamate == ["forzato"]  # una volta sola


def test_si_usa_l_ora_del_bot_non_quella_del_pc():
    ac, ora = AcFinto(), [5.0]  # il PC è indietro di tanto
    f = flusso(ac, ora)
    assert len(f.aggiorna([t5()], [], [], INIZIO - 100)) == 1 and ac.chiamate == ["forzato"]


def test_senza_ac_o_senza_servizio_o_gia_coperto_non_si_riavvia():
    for torneo, ac in ((t5(ac=False), AcFinto()), (t5(), AcFinto(disponibile=False)),
                       (t5(), AcFinto({"torneo_aperto": True, "partito_con_windows": True, "riavvio_necessario": False}))):
        f = flusso(ac, [INIZIO - 200])
        assert f.aggiorna([torneo], [], [], INIZIO - 200) == [] and ac.chiamate == []


def test_dopo_l_inizio_oltre_la_finestra_non_si_riavvia_piu():
    ac = AcFinto()
    assert flusso(ac, [INIZIO + 700]).aggiorna([t5()], [], [], INIZIO + 700) == [] and ac.chiamate == []


def test_un_errore_del_servizio_diventa_un_evento_e_non_si_ripete():
    ac = AcFinto(errore_forzato="servizio_non_raggiungibile")
    f = flusso(ac, [INIZIO - 200])
    nuovi = f.aggiorna([t5()], [], [], INIZIO - 200)
    assert nuovi == [{"tipo": "riavvio_errore", "torneo": 5, "nome": "Coppa", "codice": "servizio_non_raggiungibile"}]


def test_senza_il_comando_forzato_di_ac5_si_usa_l_attesa_di_5_minuti():
    ac = AcFinto(con_forzato=False)
    flusso(ac, [INIZIO - 200]).aggiorna([t5()], [], [], INIZIO - 200)
    assert ac.chiamate == ["attesa"]


def test_il_rinvio_passa_al_servizio():
    ac = AcFinto()
    assert flusso(ac, [0]).rimanda_riavvio() == {"riavvio": "ok"} and ac.chiamate == ["rimanda"]


def test_l_uscita_dal_torneo_si_dice_una_volta():
    f = flusso(AcFinto(), [0])
    uscite = [{"torneo": 5, "nome": "Coppa", "con_la_squadra": True}]
    assert f.aggiorna([], uscite, [], None) == [{"tipo": "escluso", "torneo": 5, "nome": "Coppa", "con_la_squadra": True}]
    assert f.aggiorna([], uscite, [], None) == []


def test_fine_del_torneo_popup_pulizia_e_riavvio_una_volta_sola():
    ac, segnati = AcFinto(), []
    f = flusso(ac, [0], segna=segnati.append)
    chiusi = [{"id": 5, "nome": "Coppa"}]
    assert f.aggiorna([], [], chiusi, None)[0]["tipo"] == "fine"
    assert f.aggiorna([], [], chiusi, None) == []            # lo stesso popup non si accumula
    assert [e["tipo"] for e in f.prendi_eventi()] == ["fine"] and [e["tipo"] for e in f.prendi_eventi()] == ["fine"]  # resta finché non conferma
    assert f.conferma_fine(5) == ["pulizia", "riavvio"] and ac.chiamate == ["pulizia", "ora"] and segnati == [5]
    assert f.prendi_eventi() == [] and f.aggiorna([], [], chiusi, None) == []


def test_se_la_pulizia_non_va_il_riavvio_non_parte_e_il_torneo_non_si_segna():
    ac, segnati = AcFinto(), []

    def storta():
        raise ErroreAc("servizio_non_raggiungibile")

    ac.pulizia = storta
    f = flusso(ac, [0], segna=segnati.append)
    f.aggiorna([], [], [{"id": 5, "nome": "Coppa"}], None)
    with pytest.raises(ErroreAc):
        f.conferma_fine(5)
    assert "ora" not in ac.chiamate and segnati == [] and f.eventi


def test_un_torneo_gia_gestito_su_questo_pc_non_rifa_il_popup():
    f = flusso(AcFinto(), [0], gestiti=[5])
    assert f.aggiorna([], [], [{"id": 5, "nome": "Coppa"}], None) == []


def test_i_tornei_seguiti_si_ricordano_fino_alla_fine():
    salvati = []
    f = flusso(AcFinto(), [INIZIO - 200], segna_seguiti=lambda ids: salvati.append(sorted(ids)))
    f.aggiorna([t5()], [], [], INIZIO - 200)
    f.aggiorna([], [], [{"id": 5, "nome": "Coppa"}], None)
    f.conferma_fine(5)
    assert salvati == [[5], []]


def test_la_risposta_del_bot_si_pulisce():
    g = torneo_finto()
    g.update({"ac_richiesto": True, "inizio_previsto": "2026-12-20T18:00:00+00:00", "riavvio_alle": "2026-12-20T17:55:00+00:00", "fine_prevista": None})
    t = torneo_valido(g)
    assert t["ac_richiesto"] is True and t["riavvio_alle"] == t["inizio_previsto"] - 300 and t["fine_prevista"] is None
    assert torneo_valido(torneo_finto())["ac_richiesto"] is False  # un bot più vecchio non manda i campi
    esclusi, chiusi, ora = flusso_valido({"esclusi": [{"torneo": 5, "nome": "C", "con_la_squadra": True}], "chiusi": [{"id": 6, "nome": "D"}],
                                          "ora_server": "2026-12-20T17:55:00+00:00"})
    assert esclusi == [{"torneo": 5, "nome": "C", "con_la_squadra": True}] and chiusi == [{"id": 6, "nome": "D"}] and ora > 0
    assert flusso_valido({"tornei": []}) == ([], [], None) and flusso_valido({"esclusi": "x", "chiusi": []}) == ([], [], None)
    with pytest.raises(Exception):
        flusso_valido({"esclusi": [{"torneo": "x", "nome": "C"}], "chiusi": []})


# ---------------------------------------------------------------- dentro Tornei (servizio finto, giro `tick`)
from desktop.iyokai_desktop import moduli  # noqa: E402
from desktop.iyokai_desktop.moduli import GestoreModuli  # noqa: E402
from tests.test_desktop_tornei_moduli import amb  # noqa: E402,F401


def _tornei_con_flusso(amb, ac, risposta):  # noqa: F811
    amb.servizio.ac_tornei_completo = lambda: risposta()
    return Tornei(amb.programma, GestoreModuli(amb.ora), amb.ora, client_ac=ac)


def test_il_giro_chiede_al_bot_e_a_t_meno_5_riavvia(amb):  # noqa: F811
    inizio = amb.ora() + 200
    torneo = {**torneo_finto(), "ac_richiesto": True, "inizio_previsto": _iso(inizio), "riavvio_alle": _iso(inizio - 300)}
    ac = AcFinto()
    t = _tornei_con_flusso(amb, ac, lambda: {"tornei": [torneo], "esclusi": [], "chiusi": [], "ora_server": _iso(amb.ora())})
    t.accendi("tornei", 3600)
    t.tick()
    assert ac.chiamate == ["forzato"] and t.flusso.seguiti == {5}
    assert [e["tipo"] for e in t.flusso_eventi()] == ["riavvio"]


def test_dopo_il_riavvio_i_moduli_sono_spenti_ma_il_torneo_si_segue_fino_alla_fine(amb):  # noqa: F811
    stato = {"chiusi": []}
    ac = AcFinto()
    t = _tornei_con_flusso(amb, ac, lambda: {"tornei": [], "esclusi": [], "chiusi": stato["chiusi"], "ora_server": _iso(amb.ora())})
    t.flusso.seguiti.add(5)  # ricordato dal prima del riavvio
    assert not t.moduli.attivi()
    stato["chiusi"] = [{"id": 5, "nome": "Coppa", "chiuso_il": _iso(amb.ora())}]
    t.tick()
    assert [e["tipo"] for e in t.flusso_eventi()] == ["fine"]
    assert t.flusso_fine(5) == ["pulizia", "riavvio"] and ac.chiamate == ["pulizia", "ora"] and t.flusso.seguiti == set()
    assert amb.programma.imp.tornei_finiti_gestiti() == [5] and amb.programma.imp.tornei_ac_seguiti() == []


def _iso(secondi):
    from datetime import datetime, timezone
    return datetime.fromtimestamp(secondi, timezone.utc).isoformat()
