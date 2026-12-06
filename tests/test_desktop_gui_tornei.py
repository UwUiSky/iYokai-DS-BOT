"""
tests/test_desktop_gui_tornei.py
================================
TM voce 2 (#108, D166): la pagina «Tornei» di iYokai Desktop (PySide6, offscreen) contro il servizio finto. Moduli spenti di base;
i documenti si leggono fino in fondo prima di «Accetto»; scelta della durata; codice del torneo, documenti del torneo, regolamento,
match, classifica; indicatore sempre visibile (anche nel tray) con scadenza e «Registrazione in corso»; spegnimento automatico;
registrazioni su questo PC (si caricano solo su richiesta, non si cancellano prima della fine della revisione); punteggio.
"""

import os
from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pytestqt")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QPlainTextEdit  # noqa: E402

from desktop.iyokai_desktop.gui.contesto import Contesto  # noqa: E402
from desktop.iyokai_desktop.gui.esecutore import EsecutoreSincrono  # noqa: E402
from desktop.iyokai_desktop.gui.finestra import PAGINE, FinestraPrincipale  # noqa: E402
from desktop.iyokai_desktop.gui.pagine.tornei import ora_locale  # noqa: E402
from desktop.iyokai_desktop.gui.tray import Tray  # noqa: E402
from desktop.iyokai_desktop.impostazioni import LINGUE, Impostazioni  # noqa: E402
from desktop.iyokai_desktop.libreria import Programma  # noqa: E402
from desktop.iyokai_desktop.moduli import GestoreModuli  # noqa: E402
from desktop.iyokai_desktop.testi import Testi  # noqa: E402
from desktop.iyokai_desktop.tornei import Tornei  # noqa: E402
from desktop.iyokai_desktop.tornei_registrazione import Registrazione  # noqa: E402
from tests.support.tornei_finto import ServizioTorneiFinto  # noqa: E402

T0 = 1_000_000.0


class Lunga:
    """Documenti lunghi: serve scorrere davvero."""

    DOCUMENTI = [
        {"tipo": "eula", "versione": "3", "titolo": "EULA del modulo", "testo": "\n".join(f"Riga {i} dell'EULA" for i in range(400))},
        {"tipo": "privacy", "versione": "2", "titolo": "Privacy del modulo", "testo": "\n".join(f"Riga {i} della privacy" for i in range(400))},
    ]


class Processo:
    def poll(self):
        return None

    def terminate(self):
        pass

    def wait(self, timeout=None):
        return 0


@pytest.fixture
def amb(tmp_path, qtbot):
    ora = [T0]
    servizio = ServizioTorneiFinto(lambda: ora[0], documenti_modulo=Lunga.DOCUMENTI)
    imp = Impostazioni(tmp_path / "cfg", None)
    imp.imposta_servizio("https://p.example")
    imp.salva_codice("dsk_prova")
    imp.imposta_clip(audio_pc="Cuffie")
    programma = Programma(imp, lambda base, codice: servizio)
    programma._clip_strumenti = SimpleNamespace(ffmpeg="ffmpeg", codificatori=lambda: {"libx264"})
    programma._spazio_libero = lambda p: 10 ** 13
    programma.tornei = Tornei(programma, GestoreModuli(lambda: ora[0]), lambda: ora[0])
    programma.tornei._registrazione = Registrazione(programma.tornei.archivio(), "ffmpeg", lancia=lambda c, r: Processo(), spazio=lambda p: 10 ** 13, e_win=True, ora=lambda: ora[0])
    ctx = Contesto(programma, EsecutoreSincrono())
    messaggi = []
    ctx.messaggio.connect(messaggi.append)
    tasti = SimpleNamespace(registrati={}, libera=lambda n: None, libera_tutti=lambda: None, registra=lambda n, t, a: True)
    finestra = FinestraPrincipale(ctx, con_tray=False, ascolta=False, tasti=tasti, toast=SimpleNamespace(mostra=lambda *a, **k: True))
    qtbot.addWidget(finestra)
    finestra.show()
    finestra.vai("tornei")
    return SimpleNamespace(ora=ora, servizio=servizio, ctx=ctx, f=finestra, p=finestra.pagine["tornei"], t=programma.tornei, messaggi=messaggi, qtbot=qtbot, imp=imp)


def _leggi_tutto(amb):
    """Scorre ogni documento fino in fondo, come farebbe la persona."""
    p = amb.p
    for riga in range(p.elenco_documenti.count()):
        p.elenco_documenti.setCurrentRow(riga)
        amb.qtbot.wait(20)
        barra = p.testo.verticalScrollBar()
        barra.setValue(barra.maximum())
        amb.qtbot.wait(20)


def _accendi(amb, nome="tornei", durata=3600):
    amb.p.righe[nome]["bottone"].click()
    amb.p.durata.setCurrentIndex(amb.p.durata.findData(durata))
    _leggi_tutto(amb)
    amb.p.btn_accetto.click()


def _dentro(amb):
    _accendi(amb)
    amb.p.codice.setText("VOLPE-2026")
    amb.p.btn_codice.click()
    _leggi_tutto(amb)
    amb.p.btn_accetto.click()


# ------------------------------------------------------------ la pagina e i moduli spenti di base
def test_la_pagina_c_e_e_i_tre_moduli_sono_spenti(amb):
    assert "tornei" in PAGINE and amb.f.corpo.currentWidget() is amb.p
    assert amb.f.navigazione.item(PAGINE.index("tornei")).text() == "Tornei"
    for nome, riga in amb.p.righe.items():
        assert riga["stato"].text() == "Spento"
    assert amb.p.righe["tornei"]["bottone"].text() == "Accendi…" and amb.p.righe["tornei"]["bottone"].isEnabled()
    assert amb.p.righe["registrazione"]["bottone"].isEnabled() is False  # prima serve Tornei
    assert amb.p.righe["anticheat"]["bottone"].text() == "In arrivo" and not amb.p.righe["anticheat"]["bottone"].isEnabled()
    assert amb.p.indicatore.isHidden() and not amb.p.pannello_codice.isVisible() and not amb.p.pannello_consenso.isVisible()
    assert not amb.p.timer_secondo.isActive()  # i timer partono solo nel programma vero


def test_i_documenti_si_mostrano_come_testo_semplice(amb):
    amb.servizio.documenti_modulo = [{"tipo": "eula", "versione": "1", "titolo": "E", "testo": "<b>grassetto</b><script>x</script>"}]
    amb.p.righe["tornei"]["bottone"].click()
    assert isinstance(amb.p.testo, QPlainTextEdit) and amb.p.testo.toPlainText() == "<b>grassetto</b><script>x</script>" and amb.p.testo.isReadOnly()


# ------------------------------------------------------------ consenso: leggere fino in fondo
def test_accetto_si_sblocca_solo_dopo_aver_scorso_ogni_documento(amb):
    amb.p.righe["tornei"]["bottone"].click()
    assert amb.p.pannello_consenso.isVisible() and amb.p.elenco_documenti.count() == 2 and not amb.p.btn_accetto.isEnabled()
    amb.p.btn_accetto.click()
    assert not amb.t.moduli.acceso("tornei")  # nemmeno forzando il clic
    amb.qtbot.wait(20)
    barra = amb.p.testo.verticalScrollBar()
    assert barra.maximum() > 0 and not amb.p.btn_accetto.isEnabled()
    barra.setValue(barra.maximum())
    assert not amb.p.btn_accetto.isEnabled()  # il primo letto, manca il secondo
    amb.p.elenco_documenti.setCurrentRow(1)
    amb.qtbot.wait(20)
    barra = amb.p.testo.verticalScrollBar()
    barra.setValue(barra.maximum() // 2)
    assert not amb.p.btn_accetto.isEnabled()
    barra.setValue(barra.maximum())
    assert amb.p.btn_accetto.isEnabled()


def test_accendere_chiede_la_durata_e_registra_le_versioni(amb):
    _accendi(amb, durata=7200)
    assert amb.t.moduli.acceso("tornei") and amb.t.moduli.restante("tornei") == 7200
    assert ("consenso", "tornei", (("eula", "3"), ("privacy", "2")), 7200, None) in amb.servizio.chiamate
    assert amb.p.righe["tornei"]["stato"].text() == f"Acceso, si spegne alle {ora_locale(T0 + 7200)}" and amb.p.righe["tornei"]["bottone"].text() == "Spegni"
    assert amb.p.pannello_codice.isVisible() and amb.p.righe["registrazione"]["bottone"].isEnabled() and not amb.p.pannello_consenso.isVisible()


def test_annullare_non_accende_niente_e_ogni_accensione_richiede_di_nuovo_i_documenti(amb):
    amb.p.righe["tornei"]["bottone"].click()
    amb.p.btn_annulla.click()
    assert not amb.t.moduli.acceso("tornei") and not amb.p.pannello_consenso.isVisible()
    _accendi(amb)
    amb.p.righe["tornei"]["bottone"].click()  # spegne
    assert not amb.t.moduli.acceso("tornei")
    _accendi(amb)
    assert [c[0] for c in amb.servizio.chiamate].count("consenso") == 2


def test_l_anticheat_non_si_accende_dalla_pagina(amb):
    amb.p.righe["anticheat"]["bottone"].click()
    assert not amb.p.pannello_consenso.isVisible() and amb.t.moduli.attivi() == [] and amb.servizio.chiamate == []


# ------------------------------------------------------------ indicatori sempre visibili
def test_l_indicatore_e_nella_barra_della_finestra_e_dice_quando_si_spegne(amb):
    assert amb.p.indicatore.parent() is not None and amb.f.statusBar().isAncestorOf(amb.p.indicatore)
    _accendi(amb, durata=1800)
    assert amb.p.indicatore.isVisible() and amb.p.indicatore.text() == f"Modulo Tornei attivo — si spegne alle {ora_locale(T0 + 1800)}"
    amb.f.vai("home")  # visibile su ogni pagina
    assert amb.p.indicatore.isVisible()


def test_registrazione_in_corso_si_vede(amb):
    _dentro(amb)
    _accendi(amb, "registrazione", 3600)
    assert amb.p.indicatore.text().endswith(f"Registrazione attiva — si spegne alle {ora_locale(T0 + 3600)}")
    amb.servizio.match = {"match": {"id": "m1", "stato": "in_corso", "registrazione": {"attiva": True}, "punteggio": {"fonte": "manuale"}}}
    amb.p.giro_match()
    assert amb.t.registrazione_in_corso() and "Registrazione in corso" in amb.p.indicatore.text() and "Registrazione attiva" not in amb.p.indicatore.text()


def test_il_tray_mostra_gli_stessi_moduli_anche_a_finestra_chiusa(amb):
    tray = Tray(amb.ctx)
    amb.p.indicatori_cambiati.connect(tray.imposta_moduli)
    _accendi(amb, durata=1800)
    assert f"Modulo Tornei attivo — si spegne alle {ora_locale(T0 + 1800)}" in tray.toolTip()
    amb.ora[0] += 1800
    amb.p.giro_secondo()
    assert "Modulo Tornei" not in tray.toolTip()


# ------------------------------------------------------------ spegnimento automatico
def test_alla_scadenza_si_spegne_da_solo_avvisa_e_la_dashboard_sparisce(amb):
    _dentro(amb)
    assert amb.p.pannello_torneo.isVisible()
    amb.ora[0] += 3599
    amb.p.giro_secondo()
    assert amb.t.moduli.acceso("tornei") and amb.p.indicatore.isVisible()
    amb.ora[0] += 1
    amb.p.giro_secondo()
    assert not amb.t.moduli.acceso("tornei") and amb.p.indicatore.isHidden() and not amb.p.pannello_torneo.isVisible()
    assert amb.p.righe["tornei"]["stato"].text() == "Si è spento da solo: il tempo è finito" and any("si è spento" in m or "è finito" in m or "tempo" in m for m in amb.messaggi)
    assert amb.t.torneo is None
    amb.p.righe["tornei"]["bottone"].click()  # per riaccendere servono di nuovo i documenti
    assert amb.p.pannello_consenso.isVisible() and not amb.t.moduli.acceso("tornei")


def test_il_programma_che_si_chiude_spegne_tutto(amb):
    _accendi(amb)
    amb.p.ferma()
    assert amb.t.moduli.attivi() == []


# ------------------------------------------------------------ codice, documenti del torneo, dashboard
def test_codice_sbagliato_mostra_l_errore_e_resta_fuori(amb):
    _accendi(amb)
    amb.p.codice.setText("ZZZZ-9999")
    amb.p.btn_codice.click()
    assert "Nessun torneo con questo codice" in amb.p.esito.text() and amb.t.torneo is None and not amb.p.pannello_consenso.isVisible()
    amb.p.codice.setText("a b")
    amb.p.btn_codice.click()
    assert "codice del torneo non è scritto bene" in amb.p.esito.text()


def test_codice_giusto_documenti_del_torneo_poi_dashboard(amb):
    _accendi(amb)
    amb.p.codice.setText("VOLPE-2026")
    amb.p.btn_codice.click()
    assert amb.p.pannello_consenso.isVisible() and amb.p.consenso_titolo.text() == "Torneo: Coppa Volpe (CS2)" and not amb.p.durata.isVisible()
    assert amb.p.elenco_documenti.count() == 1 and "Regolamento del torneo" in amb.p.elenco_documenti.item(0).text() and not amb.p.pannello_torneo.isVisible()
    _leggi_tutto(amb)
    amb.p.btn_accetto.click()
    assert amb.t.torneo is not None and amb.p.pannello_torneo.isVisible() and not amb.p.pannello_codice.isVisible()
    assert amb.p.torneo_nome.text() == "Torneo: Coppa Volpe (CS2)" and "Regola uno" in amb.p.regolamento.toPlainText()
    assert "Quarti — contro Volpi" in amb.p.match_testo.text() and amb.p.classifica.item(0).text().startswith("1  Volpi")


def test_match_nessuno_e_classifica_vuota(amb):
    _dentro(amb)
    amb.servizio.match = {"match": None}
    amb.servizio.classifica_dati = {"righe": []}
    amb.t._classifica = (None, None)
    amb.p.btn_aggiorna.click()
    assert amb.p.match_testo.text() == "Nessun match per ora." and amb.p.classifica.item(0).text() == "Ancora niente."


# ------------------------------------------------------------ registrazioni su questo PC
def _una_registrazione(amb, richiesta=None):
    _dentro(amb)
    _accendi(amb, "registrazione", 3600)
    amb.servizio.match = {"match": {"id": "m1", "stato": "in_corso", "registrazione": {"attiva": True}, "punteggio": {"fonte": "manuale"}}}
    amb.p.giro_match()
    cartella = amb.t.archivio().cartella("m1")
    for n in range(2):
        (cartella / f"pezzo_{n:06d}.ts").write_bytes(b"x" * 2000)
    amb.servizio.match = {"match": {"id": "m1", "stato": "finito", "registrazione": {"attiva": True}, "punteggio": {"fonte": "manuale"}}}
    amb.servizio.richiesta = richiesta
    amb.p.giro_match()


def test_le_registrazioni_si_vedono_non_si_cancellano_e_non_si_caricano_senza_richiesta(amb):
    _una_registrazione(amb)
    assert amb.p.elenco_registrazioni.count() == 1 and "m1: 0/2 pezzi caricati" in amb.p.elenco_registrazioni.item(0).text()
    assert "protetta fino al" in amb.p.elenco_registrazioni.item(0).text()
    amb.p.elenco_registrazioni.setCurrentRow(0)
    assert not amb.p.btn_elimina.isEnabled() and not amb.p.btn_carica.isEnabled()
    amb.p._elimina()  # anche forzando il clic
    assert "resta qui fino alla fine della revisione" in amb.p.esito.text() and amb.t.archivio().cartella("m1").exists()


def test_se_un_moderatore_chiede_si_carica_dalla_pagina(amb):
    _una_registrazione(amb, richiesta={"id": "r1", "scadenza": T0 + 7200, "motivo": "Controllo"})
    amb.t.controlla_richiesta("m1")
    amb.p.giro_match()
    amb.p.elenco_registrazioni.setCurrentRow(0)
    assert "un moderatore l'ha chiesta" in amb.p.elenco_registrazioni.item(0).text() and amb.p.btn_carica.isEnabled()
    amb.p.btn_carica.click()
    assert len(amb.servizio.caricati) == 2 and "2/2 pezzi caricati" in amb.p.elenco_registrazioni.item(0).text()
    assert any("Registrazione caricata" in m for m in amb.messaggi)


def test_il_microfono_chiesto_dal_regolamento_serve_il_consenso_della_persona(amb):
    _dentro(amb)
    amb.servizio.match = {"match": {"id": "m1", "stato": "in_attesa", "registrazione": {"attiva": True, "microfono": True}, "punteggio": {"fonte": "manuale"}}}
    amb.p.giro_match()
    assert amb.p.chk_microfono.isVisible() and not amb.p.chk_microfono.isChecked() and amb.t.microfono_accettato is False
    amb.p.chk_microfono.setChecked(True)
    assert amb.t.microfono_accettato is True


# ------------------------------------------------------------ punteggio
def test_punteggio_a_mano_serve_la_schermata_e_poi_si_invia(amb, tmp_path):
    _dentro(amb)
    amb.servizio.match = {"match": {"id": "m1", "stato": "finito", "registrazione": {"attiva": False}, "punteggio": {"fonte": "manuale"}}}
    amb.p.giro_match()
    assert amb.p.btn_invia_punteggio.isVisible() and not amb.p.btn_gsi.isVisible()
    amb.p.mio.setValue(13)
    amb.p.loro.setValue(9)
    amb.p.btn_invia_punteggio.click()
    assert "scegli la schermata" in amb.p.esito.text().lower() and amb.servizio.punteggi == []
    png = tmp_path / "s.png"
    png.write_bytes(b"\x89PNG\r\n\x1a\n")
    amb.p.scegli_screenshot = lambda: str(png)
    amb.p.btn_schermata.click()
    amb.p.btn_invia_punteggio.click()
    assert amb.servizio.punteggi[0]["mio"] == 13 and amb.servizio.punteggi[0]["avversario"] == 9


def test_punteggio_dal_gioco_mostra_il_file_da_copiare(amb):
    _dentro(amb)
    amb.servizio.match = {"match": {"id": "m1", "stato": "in_attesa", "registrazione": {"attiva": False}, "punteggio": {"fonte": "gsi_cs2"}}}
    amb.p.giro_match()
    try:
        assert amb.p.btn_gsi.isVisible() and not amb.p.btn_invia_punteggio.isVisible() and "gamestate_integration_iyokai.cfg" in amb.p.btn_gsi.text()
        copiati = []
        amb.ctx.appunti = SimpleNamespace(testo=lambda: "", imposta=copiati.append)
        amb.p.btn_gsi.click()
        assert copiati and "127.0.0.1" in copiati[0] and amb.imp.tornei()["gsi_token"] in copiati[0]
    finally:
        amb.t._ferma_ricevitore()


def test_l_avversario_conferma_o_contesta(amb):
    _dentro(amb)
    amb.servizio.match = {"match": {"id": "m1", "stato": "finito", "registrazione": {"attiva": False}, "punteggio": {"fonte": "manuale", "proposto": [13, 9], "da_confermare": True}}}
    amb.p.giro_match()
    assert amb.p.btn_conferma.isVisible() and "Punteggio proposto: 13 a 9" in amb.p.punteggio_testo.text()
    amb.p.btn_contesta.click()
    assert ("conferma", "m1", "contesta") in amb.servizio.chiamate


# ------------------------------------------------------------ lingue
@pytest.mark.parametrize("lingua", LINGUE)
def test_tutti_i_testi_della_pagina_esistono_in_ogni_lingua(amb, lingua):
    amb.ctx.cambia_lingua(lingua)
    testi = Testi(lingua)
    for chiave in ("nav_tornei", "tornei_titolo", "tornei_intro", "tornei_modulo_anticheat", "tornei_desc_anticheat", "tornei_stato_scaduto", "err_pezzo_modificato", "err_registrazione_protetta"):
        assert testi(chiave) != chiave
    assert amb.p.titolo.text() and amb.p.righe["anticheat"]["bottone"].text()
