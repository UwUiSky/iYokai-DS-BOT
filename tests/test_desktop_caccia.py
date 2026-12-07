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


# ---------------------------------------------------------------- voce 3: spegnere non tocca la rete né ffmpeg nel filo che chiama
import threading

import pytest

from desktop.iyokai_desktop.servizio import ErroreServizio


class _Reg:
    def __init__(self, mid):
        self.match_id, self.fermata, self.filo = mid, False, None

    def attiva(self):
        return self.match_id is not None

    def ferma(self):
        self.fermata, self.filo, self.match_id = True, threading.current_thread().name, None

    def tick(self):
        return []


def _con_registrazione(tmp_path, ora=lambda: ORA):
    servizio, t = _amb(tmp_path, ora)
    t.scegli_torneo(5); t.conferma_torneo("v7")
    t.accendi_registrazione("v7", 1800)
    t.archivio().scrivi("424242424242", {"match_id": "424242424242", "pezzi": [{"indice": 0, "sha256": "a" * 64}]})
    t._registrazione = _Reg("424242424242")
    return servizio, t


def test_spegni_non_ferma_ffmpeg_ne_chiama_la_rete(tmp_path):
    servizio, t = _con_registrazione(tmp_path)
    chiamate = len(servizio.chiamate)
    t.spegni("tornei")  # nel filo grafico
    assert not t._registrazione.fermata and len(servizio.chiamate) == chiamate


def test_chiudi_pendenti_ferma_manda_impronte_e_revoca(tmp_path):
    servizio, t = _con_registrazione(tmp_path)
    t.spegni("tornei")
    t.chiudi_pendenti()
    assert t._registrazione.fermata and (424242424242, 0) in servizio.impronte
    assert sorted(servizio.revocati) == [(5, "registrazione"), (5, "tornei")]


def test_errore_del_servizio_sulle_impronte_non_ferma_la_revoca_e_si_riprova(tmp_path):
    servizio, t = _con_registrazione(tmp_path)
    t.spegni("tornei")
    originale = servizio.ac_impronta

    def no(*a):
        raise ErroreServizio("bot_non_pronto", 503)

    servizio.ac_impronta = no
    with pytest.raises(ErroreServizio):
        t.chiudi_pendenti()
    assert t._registrazione.fermata  # ffmpeg è fermo comunque
    assert sorted(servizio.revocati) == [(5, "registrazione"), (5, "tornei")]
    servizio.ac_impronta = originale
    t.chiudi_pendenti()  # le impronte restano da mandare: si riprova
    assert (424242424242, 0) in servizio.impronte


def test_revoca_con_503_o_401_resta_in_coda(tmp_path):
    servizio, t = _amb(tmp_path)
    t.scegli_torneo(5); t.conferma_torneo("v7")
    t.spegni("tornei")
    for codice, stato in (("bot_non_pronto", 503), ("token_non_valido", 401)):
        def no(*a, c=codice, s=stato):
            raise ErroreServizio(c, s)

        servizio.ac_revoca = no
        assert t.revoca_pendenti() == 0 and t._da_revocare == [(5, "tornei")]
    del servizio.ac_revoca
    assert t.revoca_pendenti() == 1 and servizio.revocati == [(5, "tornei")]


def test_chiudi_pendenti_gira_nel_filo_di_lavoro(tmp_path):
    servizio, t = _con_registrazione(tmp_path)
    t.spegni("tornei")
    filo = threading.Thread(target=t.chiudi_pendenti, name="lavoro-prova")
    filo.start(); filo.join()
    assert t._registrazione.filo == "lavoro-prova"
