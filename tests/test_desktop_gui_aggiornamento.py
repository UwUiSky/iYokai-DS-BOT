"""
tests/test_desktop_gui_aggiornamento.py
=======================================
AG voce 3 (#108, D163): la barra degli aggiornamenti della finestra (PySide6, offscreen) con un programma finto: nuova versione
con le novità, «Più tardi», versione sotto la minima (solo «Aggiorna», si installa dopo il download), firma non valida ignorata
con avviso, installazione danneggiata con «Reinstalla», rifiuti del servizio (426, 403) e impostazioni di canale e scarico.
"""

import os
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pytestqt")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from desktop.iyokai_desktop import aggiornamenti as ag  # noqa: E402
from desktop.iyokai_desktop import integrita  # noqa: E402
from desktop.iyokai_desktop.gui.aggiornamento import BarraAggiornamento  # noqa: E402
from desktop.iyokai_desktop.gui.contesto import Contesto  # noqa: E402
from desktop.iyokai_desktop.gui.esecutore import EsecutoreSincrono  # noqa: E402
from desktop.iyokai_desktop.gui.pagine.impostazioni import PaginaImpostazioni  # noqa: E402
from desktop.iyokai_desktop.impostazioni import Impostazioni  # noqa: E402
from desktop.iyokai_desktop.servizio import ErroreServizio  # noqa: E402

FILE = {"nome": "iyokai-desktop-setup.exe", "percorso": "desktop/0.9.0/iyokai-desktop-setup.exe", "sha256": "a" * 64, "dimensione": 5}


class ProgrammaFinto:
    def __init__(self, tmp, esito=None, errore=None, integra=True):
        self.imp = Impostazioni(tmp, None)
        self.esito, self.errore, self.integra = esito, errore, integra
        self.scaricati, self.installati, self.richieste = [], [], []

    def verifica_installazione(self, forza=False):
        return integrita.Esito(self.integra, "ok" if self.integra else "modificata")

    def controlla_aggiornamento(self, reinstalla=False):
        self.richieste.append(reinstalla)
        if self.errore:
            raise self.errore
        return self.esito

    def scarica_aggiornamento(self, esito, avanzamento=None, fermati=None):
        self.scaricati.append(esito.versione)
        if avanzamento:
            avanzamento(5, 5)
        return Path("/tmp/setup.exe")

    def installa_aggiornamento(self, percorso, lancia=None):
        self.installati.append(percorso)


@pytest.fixture
def mondo(qtbot, tmp_path):
    def crea(**kw):
        programma = ProgrammaFinto(tmp_path, **kw)
        ctx = Contesto(programma, EsecutoreSincrono())
        messaggi = []
        ctx.messaggio.connect(messaggi.append)
        barra = BarraAggiornamento(ctx, timer=False)
        qtbot.addWidget(barra)
        chiusure = []
        barra.chiudi_programma.connect(lambda: chiusure.append(1))
        return SimpleNamespace(p=programma, ctx=ctx, barra=barra, messaggi=messaggi, chiusure=chiusure)

    return crea


def _e(stato="disponibile", versione="0.9.0", note="Novità"):
    return ag.Esito(stato, versione, note, "0.1.0", FILE)


def test_nuova_versione_con_note_piu_tardi_e_aggiorna(mondo):
    m = mondo(esito=_e())
    m.p.imp.imposta_aggiornamenti(automatico=False)
    m.barra.controlla()
    assert m.barra.modo == "disponibile" and not m.barra.isHidden()
    assert "0.9.0" in m.barra.testo.text() and "Novità" in m.barra.testo.text()
    assert not m.barra.secondario.isHidden() and not m.barra.principale.isHidden()
    m.barra.secondario.click()
    assert m.barra.modo == "nascosta" and m.barra.isHidden()
    m.barra.controlla()
    m.barra.principale.click()  # scarica; non obbligatoria: aspetta «Installa e riavvia»
    assert m.p.scaricati == ["0.9.0"] and m.barra.modo == "pronto" and m.p.installati == []
    m.barra.principale.click()
    assert m.p.installati == [Path("/tmp/setup.exe")] and m.chiusure == [1]


def test_automatico_scarica_subito_ma_non_installa_da_solo(mondo):
    m = mondo(esito=_e())
    m.barra.controlla()
    assert m.p.scaricati == ["0.9.0"] and m.barra.modo == "pronto" and m.p.installati == [] and m.chiusure == []


def test_sotto_la_minima_solo_aggiorna_e_si_installa_dopo_il_download(mondo):
    m = mondo(esito=_e("obbligatorio"))
    m.barra.controlla()
    assert m.barra.modo == "obbligatorio" and m.barra.secondario.isHidden() and not m.barra.principale.isHidden()
    m.barra.principale.click()
    assert m.p.installati == [Path("/tmp/setup.exe")] and m.chiusure == [1]


def test_aggiornato_resta_nascosta_e_dice_solo_se_l_hai_chiesto(mondo):
    m = mondo(esito=ag.Esito("aggiornato", "0.1.0"))
    m.barra.controlla()
    assert m.barra.isHidden() and m.messaggi == []
    ctx = m.ctx
    ctx.controlla_aggiornamenti.emit()
    assert m.messaggi and "0.1.0" in m.messaggi[0]


def test_firma_non_valida_si_ignora_e_si_avvisa(mondo):
    m = mondo(errore=ag.ErroreAggiornamento("firma_non_valida"))
    m.barra.controlla()
    assert m.barra.modo == "firma" and m.p.scaricati == [] and m.p.installati == []
    assert not m.barra.principale.isVisibleTo(m.barra) or m.barra.principale.isHidden()


def test_rete_assente_in_silenzio_ma_se_lo_hai_chiesto_si_dice(mondo):
    m = mondo(errore=ErroreServizio("rete_non_raggiungibile"))
    m.barra.controlla()
    assert m.barra.isHidden() and m.messaggi == []
    m.ctx.controlla_aggiornamenti.emit()
    assert m.messaggi


def test_installazione_danneggiata_si_ripara_scaricando_l_installatore(mondo):
    m = mondo(esito=_e(), integra=False)
    m.barra.avvio()
    assert m.barra.modo == "danneggiata" and "danneggiata" in m.barra.testo.text()
    m2 = mondo(esito=_e("disponibile"), integra=False)
    m2.barra._integrita(integrita.Esito(False, "modificata"))  # noqa: SLF001
    assert m2.p.richieste  # ha cercato l'installatore
    # «Reinstalla» scarica e, trattandosi di una riparazione, installa subito
    m3 = mondo(esito=_e("disponibile"), integra=False)
    m3.barra._imposta("danneggiata")  # noqa: SLF001
    m3.barra.esito = None
    m3.barra.principale.click()
    assert m3.p.richieste[-1] is True and m3.p.installati == [Path("/tmp/setup.exe")] and m3.chiusure == [1]


def test_rifiuti_del_servizio_aprono_la_barra(mondo):
    m = mondo(esito=_e("obbligatorio"))
    m.ctx.mostra_errore(ErroreServizio("aggiornamento_richiesto", 426))
    assert m.barra.modo == "obbligatorio"  # ha cercato la versione e ora la offre
    m2 = mondo(esito=_e())
    m2.ctx.mostra_errore(ErroreServizio("build_sconosciuta", 403))
    assert m2.barra.modo == "danneggiata"
    m3 = mondo()
    m3.ctx.mostra_errore(ErroreServizio("installazione_modificata"))
    assert m3.barra.modo == "danneggiata" and "reinstalla" in m3.messaggi[-1]


@pytest.mark.parametrize("lingua", ["it", "en-US", "de", "es-ES", "fr", "ja", "ko", "ru", "uk", "zh-CN"])
def test_testi_della_barra_in_ogni_lingua(mondo, lingua):
    m = mondo(esito=_e("obbligatorio"))
    m.ctx.cambia_lingua(lingua)
    for modo in ("disponibile", "obbligatorio", "scarico", "pronto", "danneggiata", "firma"):
        m.barra.esito = _e()
        m.barra._imposta(modo)  # noqa: SLF001
        assert m.barra.testo.text() and "agg_" not in m.barra.testo.text()
        assert "agg_" not in m.barra.principale.text() + m.barra.secondario.text()


def test_impostazioni_canale_e_scarico_automatico(qtbot, tmp_path):
    ctx = Contesto(ProgrammaFinto(tmp_path), EsecutoreSincrono())
    pagina = PaginaImpostazioni(ctx)
    qtbot.addWidget(pagina)
    assert pagina.canale.currentData() == "stabile" and pagina.agg_automatico.isChecked()
    pagina.canale.setCurrentIndex(pagina.canale.findData("prova"))
    pagina.canale.activated.emit(pagina.canale.currentIndex())
    pagina.agg_automatico.setChecked(False)
    assert ctx.imp.aggiornamenti() == {"canale": "prova", "automatico": False}
    visti = []
    ctx.controlla_aggiornamenti.connect(lambda: visti.append(1))
    pagina.agg_controlla.click()
    assert visti == [1]
