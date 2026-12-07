"""
tests/test_desktop_caccia.py
============================
Correzioni dalla caccia al programma per PC (DK1, #178): consenso per torneo, spegnimento senza rete, giri, rete.
Funzioni coperte: SPEC D.19
"""
from desktop.iyokai_desktop.impostazioni import Impostazioni
from desktop.iyokai_desktop.libreria import Programma
from desktop.iyokai_desktop.moduli import GestoreModuli
from desktop.iyokai_desktop.tornei import Tornei
from tests.support.tornei_finto import ORA, ServizioTorneiFinto, torneo


def _amb(tmp_path, ora=lambda: ORA, **kw):
    servizio = ServizioTorneiFinto(ora, tornei=[torneo(5), torneo(6, nome="Altra coppa")])
    imp = Impostazioni(tmp_path / "cfg", None)
    imp.imposta_servizio("https://p.example")
    imp.salva_codice("dsk_prova")
    p = Programma(imp, lambda b, c: servizio)
    p.clip_base_buffer = lambda: tmp_path / "buf"
    t = Tornei(p, GestoreModuli(ora), ora)
    t.accendi("tornei", 7200)
    t.tornei_della_persona()
    return servizio, t


# ---------------------------------------------------------------- voci 1 e 2: il consenso vale per un torneo
def test_cambio_torneo_spegne_la_registrazione_e_il_microfono(tmp_path):
    servizio, t = _amb(tmp_path)
    t.scegli_torneo(5); t.conferma_torneo("v7")
    t.accendi_registrazione("v7", 3600)
    t.microfono_accettato = True
    t.scegli_torneo(6); t.conferma_torneo("v7")
    assert not t.moduli.acceso("registrazione")
    assert t.microfono_accettato is False
    avviate = []
    t.registrazione_avvia = lambda match_id, mic=False: avviate.append(match_id)
    servizio.tornei[1]["match_attivo"] = 99
    t.match_corrente()
    assert avviate == []  # niente consenso alla registrazione per il 6


def test_stesso_torneo_riconfermato_non_spegne_la_registrazione(tmp_path):
    _, t = _amb(tmp_path)
    t.scegli_torneo(5); t.conferma_torneo("v7")
    t.accendi_registrazione("v7", 3600)
    t.scegli_torneo(5); t.conferma_torneo("v7")
    assert t.moduli.acceso("registrazione")


def test_cambio_torneo_revoca_i_consensi_del_vecchio(tmp_path):
    servizio, t = _amb(tmp_path)
    t.scegli_torneo(5); t.conferma_torneo("v7")
    t.accendi_registrazione("v7", 3600)
    t.scegli_torneo(6); t.conferma_torneo("v7")
    t.revoca_pendenti()
    assert sorted(servizio.revocati) == [(5, "registrazione"), (5, "tornei")]
    t.spegni("tornei")
    t.revoca_pendenti()
    assert (6, "tornei") in servizio.revocati
