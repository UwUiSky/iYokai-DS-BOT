"""
tests/test_desktop_gui_tornei.py
================================
TM voce 2 (#108, D166): la pagina «Tornei» di iYokai Desktop (PySide6, offscreen) contro il servizio finto. Moduli spenti di base;
i documenti si leggono fino in fondo prima di «Accetto»; scelta della durata; elenco dei tornei o codice, documenti del torneo (con
il consenso al servizio), regolamento, match attivo, classifica; indicatore sempre visibile (anche nel tray) con scadenza e «Registrazione in corso»; spegnimento automatico;
registrazioni su questo PC (si caricano solo se il servizio le chiede, non si cancellano prima della fine della revisione); punteggio
(dal gioco, o scritto dal capitano con l'indirizzo della schermata su Discord), conferma e contestazione.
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
from desktop.iyokai_desktop.servizio import ErroreServizio  # noqa: E402
from desktop.iyokai_desktop.tornei import Tornei  # noqa: E402
from desktop.iyokai_desktop.tornei_registrazione import Registrazione  # noqa: E402
from tests.support.tornei_finto import AVVERSARIO, IO, ServizioTorneiFinto, iso, torneo  # noqa: E402

T0 = 1_000_000.0


def lunghi() -> dict:
    """Documenti lunghi: serve scorrere davvero."""
    return {"regolamento": "\n".join(f"Riga {i} del regolamento" for i in range(400)), "privacy": "\n".join(f"Riga {i} della privacy" for i in range(400))}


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
    servizio = ServizioTorneiFinto(lambda: ora[0], tornei=[torneo(documenti=lunghi())])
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


def _accendi_tornei(amb, durata=3600):
    amb.p.righe["tornei"]["bottone"].click()
    amb.p.durata.setCurrentIndex(amb.p.durata.findData(durata))
    _leggi_tutto(amb)
    amb.p.btn_accetto.click()


def _dentro(amb, durata=3600):
    """Modulo acceso, torneo scelto dall'elenco, documenti del torneo accettati."""
    _accendi_tornei(amb, durata)
    amb.p.elenco_tornei.setCurrentRow(0)
    amb.p.btn_scegli.click()
    _leggi_tutto(amb)
    amb.p.btn_accetto.click()


def _accendi_registrazione(amb, durata=3600):
    amb.p.righe["registrazione"]["bottone"].click()
    amb.p.durata.setCurrentIndex(amb.p.durata.findData(durata))
    _leggi_tutto(amb)
    amb.p.btn_accetto.click()


def _match(amb, id=42):
    amb.servizio.tornei[0]["match_attivo"] = id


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
    assert amb.servizio.chiamate == []


def test_il_documento_del_programma_dice_cosa_fa_e_cosa_non_fa(amb):
    amb.p.righe["tornei"]["bottone"].click()
    assert amb.p.elenco_documenti.count() == 1 and amb.p.consenso_titolo.text() == "Documenti da leggere: Tornei"
    assert "NON fa" in amb.p.testo.toPlainText() and "non legge la memoria del gioco" in amb.p.testo.toPlainText()
    amb.p.btn_annulla.click()
    amb.p.righe["tornei"]["bottone"].click()
    amb.p.btn_annulla.click()
    assert amb.servizio.chiamate == [] and amb.t.moduli.attivi() == []  # leggere non accende e non chiama il servizio


def test_i_documenti_del_torneo_si_mostrano_come_testo_semplice(amb):
    amb.servizio.tornei[0]["dichiarazione"]["documenti"] = {"regolamento": "<b>grassetto</b><script>x</script>"}
    _accendi_tornei(amb)
    amb.p.elenco_tornei.setCurrentRow(0)
    amb.p.btn_scegli.click()
    assert isinstance(amb.p.testo, QPlainTextEdit) and amb.p.testo.toPlainText() == "<b>grassetto</b><script>x</script>" and amb.p.testo.isReadOnly()
    assert amb.p.elenco_documenti.item(0).text() == "Regolamento" and amb.p.elenco_documenti.item(1).text() == "Chi riceve i dati"
    amb.p.elenco_documenti.setCurrentRow(1)
    assert "Partner che ricevono dati: Acme." in amb.p.testo.toPlainText() and "90 giorni" in amb.p.testo.toPlainText()


# ------------------------------------------------------------ consenso: leggere fino in fondo
def test_accetto_si_sblocca_solo_dopo_aver_scorso_ogni_documento(amb):
    _accendi_tornei(amb)
    amb.p.elenco_tornei.setCurrentRow(0)
    amb.p.btn_scegli.click()
    assert amb.p.pannello_consenso.isVisible() and amb.p.elenco_documenti.count() == 3 and not amb.p.btn_accetto.isEnabled()
    amb.p.btn_accetto.click()
    assert amb.t.torneo is None  # nemmeno forzando il clic
    amb.qtbot.wait(20)
    barra = amb.p.testo.verticalScrollBar()
    assert barra.maximum() > 0 and not amb.p.btn_accetto.isEnabled()
    barra.setValue(barra.maximum())
    assert not amb.p.btn_accetto.isEnabled()  # il primo letto, mancano gli altri
    amb.p.elenco_documenti.setCurrentRow(1)
    amb.qtbot.wait(20)
    barra = amb.p.testo.verticalScrollBar()
    barra.setValue(barra.maximum() // 2)
    assert not amb.p.btn_accetto.isEnabled()
    barra.setValue(barra.maximum())
    assert not amb.p.btn_accetto.isEnabled()  # manca l'informativa
    amb.p.elenco_documenti.setCurrentRow(2)
    amb.qtbot.wait(20)
    amb.p.testo.verticalScrollBar().setValue(amb.p.testo.verticalScrollBar().maximum())
    assert amb.p.btn_accetto.isEnabled()


def test_il_modulo_si_accende_con_la_durata_scelta_e_poi_si_sceglie_il_torneo(amb):
    _accendi_tornei(amb, durata=7200)
    assert amb.t.moduli.acceso("tornei") and amb.t.moduli.restante("tornei") == 7200
    assert amb.servizio.chiamate[0] == ("tornei",) and not [c for c in amb.servizio.chiamate if c[0] == "consenso"]  # il consenso del servizio è col torneo
    assert amb.p.righe["tornei"]["stato"].text() == f"Acceso, si spegne alle {ora_locale(T0 + 7200)}" and amb.p.righe["tornei"]["bottone"].text() == "Spegni"
    assert amb.p.pannello_codice.isVisible() and amb.p.elenco_tornei.count() == 1 and "Coppa Volpe (CS2)" in amb.p.elenco_tornei.item(0).text()
    assert not amb.p.righe["registrazione"]["bottone"].isEnabled() and not amb.p.pannello_consenso.isVisible()


def test_scelto_il_torneo_il_servizio_riceve_la_versione_dei_documenti_letti(amb):
    _dentro(amb)
    assert [c for c in amb.servizio.chiamate if c[0] == "consenso"] == [("consenso", 5, "v7", "tornei", 60, False)]
    assert amb.t.torneo["id"] == 5 and amb.p.pannello_torneo.isVisible() and not amb.p.pannello_codice.isVisible()
    assert amb.p.righe["registrazione"]["bottone"].isEnabled()


def test_annullare_non_accende_niente_e_ogni_accensione_richiede_di_nuovo_i_documenti(amb):
    amb.p.righe["tornei"]["bottone"].click()
    amb.p.btn_annulla.click()
    assert not amb.t.moduli.acceso("tornei") and not amb.p.pannello_consenso.isVisible()
    _dentro(amb)
    amb.p.righe["tornei"]["bottone"].click()  # spegne
    assert not amb.t.moduli.acceso("tornei")
    _dentro(amb)
    assert [c[0] for c in amb.servizio.chiamate].count("consenso") == 2


def test_spegnere_dalla_pagina_avvisa_anche_il_servizio(amb):
    _dentro(amb)
    amb.p.righe["tornei"]["bottone"].click()
    assert amb.servizio.revocati == [(5, "tornei")] and amb.t.torneo is None and not amb.p.pannello_torneo.isVisible()


def test_l_anticheat_non_si_accende_dalla_pagina(amb):
    amb.p.righe["anticheat"]["bottone"].click()
    assert not amb.p.pannello_consenso.isVisible() and amb.t.moduli.attivi() == [] and amb.servizio.chiamate == []


# ------------------------------------------------------------ registrazione: consenso proprio
def test_la_registrazione_ha_i_suoi_documenti_e_il_suo_consenso(amb):
    _dentro(amb, 7200)
    amb.p.righe["registrazione"]["bottone"].click()
    assert amb.p.elenco_documenti.count() == 4 and amb.p.elenco_documenti.item(0).text() == "Registrazione delle partite"  # programma, regolamento, privacy, informativa
    assert "restano SUL TUO PC" in amb.p.testo.toPlainText() and amb.p.durata.isVisible() and not amb.p.btn_accetto.isEnabled()
    amb.p.btn_annulla.click()
    _accendi_registrazione(amb, 3600)
    assert amb.t.moduli.acceso("registrazione") and amb.t.moduli.restante("registrazione") == 3600
    assert ("consenso", 5, "v7", "registrazione", 60, False) in amb.servizio.chiamate


# ------------------------------------------------------------ indicatori sempre visibili
def test_l_indicatore_e_nella_barra_della_finestra_e_dice_quando_si_spegne(amb):
    assert amb.p.indicatore.parent() is not None and amb.f.statusBar().isAncestorOf(amb.p.indicatore)
    _accendi_tornei(amb, durata=1800)
    assert amb.p.indicatore.isVisible() and amb.p.indicatore.text() == f"Modulo Tornei attivo — si spegne alle {ora_locale(T0 + 1800)}"
    amb.f.vai("home")  # visibile su ogni pagina
    assert amb.p.indicatore.isVisible()


def test_registrazione_in_corso_si_vede(amb):
    _dentro(amb)
    _accendi_registrazione(amb)
    assert amb.p.indicatore.text().endswith(f"Registrazione attiva — si spegne alle {ora_locale(T0 + 3600)}")
    _match(amb)
    amb.p.giro_match()
    assert amb.t.registrazione_in_corso() and "Registrazione in corso" in amb.p.indicatore.text() and "Registrazione attiva" not in amb.p.indicatore.text()


def test_il_tray_mostra_gli_stessi_moduli_anche_a_finestra_chiusa(amb):
    tray = Tray(amb.ctx)
    amb.p.indicatori_cambiati.connect(tray.imposta_moduli)
    _accendi_tornei(amb, durata=1800)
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
    _accendi_tornei(amb)
    amb.p.ferma()
    assert amb.t.moduli.attivi() == []


def _con_torneo(amb):
    amb.t.accendi("tornei", 1800)
    amb.t.tornei_della_persona()
    amb.t.scegli_torneo(5)
    amb.t.conferma_torneo("v7")


def test_all_uscita_le_revoche_partono(amb):
    _con_torneo(amb)
    amb.p.ferma()
    assert amb.servizio.revocati == [(5, "tornei")] and amb.imp.revoche_in_coda() == []


def test_all_uscita_con_il_servizio_lento_non_si_resta_appesi_e_la_revoca_resta_salvata(amb, monkeypatch):
    import time as tempo

    from desktop.iyokai_desktop.gui.pagine import tornei as pagina

    _con_torneo(amb)
    monkeypatch.setattr(pagina, "ATTESA_USCITA_S", 0.1)
    originale = amb.servizio.ac_revoca
    amb.servizio.ac_revoca = lambda *a: (tempo.sleep(1.0), originale(*a))[1]
    inizio = tempo.monotonic()
    amb.p.ferma()
    assert tempo.monotonic() - inizio < 0.8
    assert amb.imp.revoche_in_coda() == [(5, "tornei")]  # al prossimo avvio si riprova


# ------------------------------------------------------------ codice, documenti del torneo, dashboard
def test_codice_sbagliato_mostra_l_errore_e_resta_fuori(amb):
    _accendi_tornei(amb)
    amb.p.codice.setText("ZZZZ-9999")
    amb.p.btn_codice.click()
    assert "Il codice non è valido, è scaduto o il torneo è chiuso" in amb.p.esito.text() and amb.t.torneo is None and not amb.p.pannello_consenso.isVisible()
    amb.p.codice.setText("a b")
    amb.p.btn_codice.click()
    assert "codice del torneo non è scritto bene" in amb.p.esito.text()


def test_codice_giusto_documenti_del_torneo_poi_dashboard(amb):
    _accendi_tornei(amb)
    amb.p.codice.setText("VOLPE-2026")
    amb.p.btn_codice.click()
    assert amb.p.pannello_consenso.isVisible() and amb.p.consenso_titolo.text() == "Torneo: Coppa Volpe (CS2)" and not amb.p.durata.isVisible()
    assert amb.p.elenco_documenti.count() == 3 and not amb.p.pannello_torneo.isVisible()
    _leggi_tutto(amb)
    amb.p.btn_accetto.click()
    assert amb.t.torneo is not None and amb.p.pannello_torneo.isVisible() and not amb.p.pannello_codice.isVisible()
    assert amb.p.torneo_nome.text() == "Torneo: Coppa Volpe (CS2)" and "Riga 3 del regolamento" in amb.p.regolamento.toPlainText()
    assert amb.p.match_testo.text() == "Nessun match per ora." and amb.p.classifica.item(0).text() == f"1. {IO} — 6 punti (2 giocate, differenza 4)"


def test_il_match_attivo_si_vede_e_si_aggiorna(amb):
    _dentro(amb)
    _match(amb, 42)
    amb.p.btn_aggiorna.click()
    assert amb.p.match_testo.text() == "Match in corso: n. 42"
    _match(amb, None)
    amb.p.btn_aggiorna.click()
    assert amb.p.match_testo.text() == "Nessun match per ora."


def test_la_classifica_mostra_i_nomi_e_l_avversario_dato_dal_servizio_non_si_scrive_a_mano(amb):
    _dentro(amb)
    amb.servizio.classifica_dati = {"righe": [{"giocatore": str(IO), "nome": "Volpe", "giocati": 2, "vittorie": 2, "pareggi": 0, "sconfitte": 0, "punti": 6, "differenza": 4}]}
    amb.servizio.dettagli = {"match": 42, "microfono": "facoltativo", "previsto_il": None, "avversari": [{"id": "222222222222222222", "nome": "Kitsune"}],
                             "revisione": {"giorni": 30, "fine": "2030-01-01T00:00:00+00:00", "definitiva": False}}
    _match(amb, 42)
    amb.ora[0] += 31
    amb.p.btn_aggiorna.click()
    assert amb.p.classifica.item(0).text().startswith("1. Volpe")
    assert amb.p.match_testo.text() == "Match in corso: n. 42, contro Kitsune"
    assert not amb.p.avversario.isVisible() and not amb.p.btn_avversario.isVisible()


def test_classifica_vuota(amb):
    _dentro(amb)
    amb.servizio.classifica_dati = {"righe": []}
    amb.ora[0] += 31  # la classifica non si chiede più di ogni 30 secondi
    amb.p.btn_aggiorna.click()
    assert amb.p.classifica.count() == 1 and amb.p.classifica.item(0).text() == "Ancora niente."


# ------------------------------------------------------------ registrazioni su questo PC
def _una_registrazione(amb, richiesta=None):
    _dentro(amb)
    _accendi_registrazione(amb)
    _match(amb, 1)
    amb.p.giro_match()
    cartella = amb.t.archivio().cartella("1")
    for n in range(2):
        (cartella / f"pezzo_{n:06d}.ts").write_bytes(b"x" * 2000)
    _match(amb, None)
    amb.servizio.richiesta = richiesta
    amb.p.giro_match()


def test_le_registrazioni_si_vedono_non_si_cancellano_e_non_si_caricano_senza_richiesta(amb):
    _una_registrazione(amb)
    assert amb.p.elenco_registrazioni.count() == 1 and "1: 0/2 pezzi caricati" in amb.p.elenco_registrazioni.item(0).text()
    assert "protetta fino al" in amb.p.elenco_registrazioni.item(0).text()
    amb.p.elenco_registrazioni.setCurrentRow(0)
    assert not amb.p.btn_elimina.isEnabled() and not amb.p.btn_carica.isEnabled()
    amb.p._elimina()  # anche forzando il clic
    assert "resta qui fino alla fine della revisione" in amb.p.esito.text() and amb.t.archivio().cartella("1").exists()


def test_se_il_servizio_chiede_si_carica_dalla_pagina(amb):
    _una_registrazione(amb, richiesta={"match": 1, "stato": "in_attesa", "problema": "", "scade_il": iso(T0 + 7200), "motivo": "Controllo"})
    amb.t.controlla_richiesta("1")
    amb.p.giro_match()
    amb.p.elenco_registrazioni.setCurrentRow(0)
    assert "il servizio chiede la registrazione" in amb.p.elenco_registrazioni.item(0).text() and amb.p.btn_carica.isEnabled()
    amb.p.btn_carica.click()
    assert len(amb.servizio.caricati) == 2 and "2/2 pezzi caricati" in amb.p.elenco_registrazioni.item(0).text()
    assert any("Registrazione caricata" in m for m in amb.messaggi)


def test_una_registrazione_segnalata_si_vede_e_non_si_carica(amb):
    _una_registrazione(amb, richiesta={"match": 1, "stato": "segnalata", "problema": "scaduta", "scade_il": iso(T0 - 5), "motivo": "x"})
    amb.t.controlla_richiesta("1")
    amb.p.giro_match()
    amb.p.elenco_registrazioni.setCurrentRow(0)
    assert "segnalata ai moderatori" in amb.p.elenco_registrazioni.item(0).text() and not amb.p.btn_carica.isEnabled()


def test_il_caricamento_senza_destinazione_dice_chiaro_che_i_pezzi_restano(amb):
    _una_registrazione(amb, richiesta={"match": 1, "stato": "in_attesa", "problema": "", "scade_il": iso(T0 + 7200), "motivo": "Controllo"})
    amb.t.controlla_richiesta("1")
    amb.p.giro_match()
    amb.p.elenco_registrazioni.setCurrentRow(0)
    amb.servizio.ac_destinazione = lambda *a: (_ for _ in ()).throw(ErroreServizio("destinazione_non_disponibile", 404))
    amb.p.btn_carica.click()
    assert "non ha ancora un indirizzo" in amb.p.esito.text() and "i pezzi restano sul tuo PC" in amb.p.esito.text() and amb.t.archivio().cartella("1").exists()


def test_il_microfono_si_registra_solo_se_la_persona_lo_spunta(amb):
    _dentro(amb)
    assert amb.p.chk_microfono.isVisible() and not amb.p.chk_microfono.isChecked() and amb.t.microfono_accettato is False
    amb.p.chk_microfono.setChecked(True)
    assert amb.t.microfono_accettato is True
    amb.p.chk_microfono.setChecked(False)
    assert amb.t.microfono_accettato is False


# ------------------------------------------------------------ punteggio
def test_punteggio_a_mano_serve_l_avversario_e_l_indirizzo_della_schermata(amb):
    _dentro(amb)
    assert not amb.p.btn_invia_punteggio.isVisible()  # senza un match mai visto non c'è niente da inviare
    _match(amb)
    amb.servizio.tornei[0]["gioco"] = "Valorant"
    amb.t.tornei_della_persona()
    amb.t.torneo["gioco"] = "Valorant"
    amb.p.giro_match()
    assert amb.p.btn_invia_punteggio.isVisible() and not amb.p.btn_gsi.isVisible()
    amb.p.mio.setValue(13)
    amb.p.loro.setValue(9)
    amb.p.btn_invia_punteggio.click()
    assert "Scrivi l'ID Discord dell'avversario" in amb.p.esito.text() and amb.servizio.risultati == []
    amb.p.avversario.setText(str(AVVERSARIO))
    amb.p.link_schermata.setText("https://cdn.discordapp.com/attachments/1/2/s.png")
    amb.p.btn_invia_punteggio.click()
    assert amb.servizio.risultati[0]["punteggi"] == {str(IO): 13, str(AVVERSARIO): 9} and amb.servizio.risultati[0]["screenshot"].endswith("s.png")


def test_punteggio_dal_gioco_mostra_il_file_da_copiare_e_chiede_l_avversario(amb):
    _dentro(amb)
    _match(amb)
    amb.p.giro_match()
    try:
        assert amb.p.btn_gsi.isVisible() and not amb.p.btn_invia_punteggio.isVisible() and "gamestate_integration_iyokai.cfg" in amb.p.btn_gsi.text()
        copiati = []
        amb.ctx.appunti = SimpleNamespace(testo=lambda: "", imposta=copiati.append)
        amb.p.btn_gsi.click()
        assert copiati and "127.0.0.1" in copiati[0] and amb.imp.tornei()["gsi_token"] in copiati[0]
        assert amb.p.avversario.isVisible() and amb.p.btn_avversario.isVisible()
        amb.t._punteggio_ufficiale({"nome_fonte": "cs2_gsi", "lato": "ct", "mio": 13, "avversario": 9, "payload": {"map": {}}})
        amb.p.giro_match()
        assert "Scrivi l'ID Discord dell'avversario" in amb.p.punteggio_testo.text()
        amb.p.avversario.setText(str(AVVERSARIO))
        amb.p.btn_avversario.click()
        assert amb.servizio.risultati[0]["squadre"] == {"ct": IO, "t": AVVERSARIO}
    finally:
        amb.t._ferma_ricevitore()


def test_l_avversario_conferma_o_contesta(amb):
    _dentro(amb)
    _match(amb)
    amb.p.giro_match()
    amb.p.btn_conferma.click()
    assert ("conferma", 42) in amb.servizio.chiamate and any("Punteggio confermato" in m for m in amb.messaggi)
    amb.p.btn_contesta.click()
    assert "Scrivi il motivo della contestazione" in amb.p.esito.text()
    amb.p.motivo.setText("Non era 13 a 9")
    amb.p.btn_contesta.click()
    assert ("contesta", 42, "Non era 13 a 9") in amb.servizio.chiamate and any("Contestazione inviata" in m for m in amb.messaggi)


# ------------------------------------------------------------ lingue
@pytest.mark.parametrize("lingua", LINGUE)
def test_tutti_i_testi_della_pagina_esistono_in_ogni_lingua(amb, lingua):
    amb.ctx.cambia_lingua(lingua)
    testi = Testi(lingua)
    for chiave in ("nav_tornei", "tornei_titolo", "tornei_intro", "tornei_modulo_anticheat", "tornei_desc_anticheat", "tornei_stato_scaduto", "err_pezzo_modificato", "err_registrazione_protetta"):
        assert testi(chiave) != chiave
    assert amb.p.titolo.text() and amb.p.righe["anticheat"]["bottone"].text()


# ------------------------------------------------------------ iYokai AC (driver firmato): consenso, pulsante, avviso «Riavvia ora», rapporto
def _con_ac(amb, monkeypatch):
    from desktop.iyokai_desktop import ac_avvio, moduli
    from tests.test_desktop_ac_avvio import PipeFinta, _rapporto_testo

    monkeypatch.setattr(moduli, "ANTICHEAT_DISPONIBILE", True)
    pipe = PipeFinta()
    amb.t.ac = ac_avvio.ClientAc(pipe=pipe, piattaforma="win32", ora=lambda: amb.ora[0])
    _dentro(amb)
    amb.p.righe["anticheat"]["bottone"].click()
    amb.p.durata.setCurrentIndex(amb.p.durata.findData(3600))
    _leggi_tutto(amb)
    amb.p.btn_accetto.click()
    return pipe, _rapporto_testo


def test_l_anticheat_si_accende_con_i_documenti_e_il_consenso_del_servizio(amb, monkeypatch):
    monkeypatch.setattr("desktop.iyokai_desktop.moduli.ANTICHEAT_DISPONIBILE", True)
    _dentro(amb)
    assert amb.p.righe["anticheat"]["bottone"].isEnabled() and amb.p.righe["anticheat"]["bottone"].text() == "Accendi…"
    assert not amb.p.pannello_ac.isVisible()
    amb.p.righe["anticheat"]["bottone"].click()
    titoli = [amb.p.elenco_documenti.item(i).text() for i in range(amb.p.elenco_documenti.count())]
    assert titoli[0] == "Anticheat" and "NON fa" in amb.p._consenso["documenti"][0]["testo"] and amb.p._consenso["fase"] == "anticheat"
    amb.p.btn_annulla.click()
    assert [c for c in amb.servizio.chiamate if c[0] == "consenso" and c[3] == "anticheat"] == [] and not amb.t.moduli.acceso("anticheat")


def test_il_pannello_ac_mostra_il_pulsante_poi_l_avviso_e_manda_il_rapporto(amb, monkeypatch):
    pipe, _ = _con_ac(amb, monkeypatch)
    assert amb.t.moduli.acceso("anticheat") and amb.p.pannello_ac.isVisible()
    assert [c[3] for c in amb.servizio.chiamate if c[0] == "consenso"] == ["tornei", "anticheat"]
    assert amb.p.btn_ac_avvia.isVisible() and not amb.p.btn_ac_ora.isVisible() and "ac_" not in amb.p.ac_stato.text()
    assert "iYokai AC" in amb.p.indicatore.text()
    pipe.risposte += [{"avvio": "ok", "copertura": {"torneo_aperto": True, "partito_con_windows": False, "riavvio_necessario": True, "rinvii": 0}}]
    amb.p.btn_ac_avvia.click()
    assert not amb.p.btn_ac_avvia.isVisible() and amb.p.btn_ac_ora.isVisible() and amb.p.btn_ac_5.isVisible() and not amb.p.btn_ac_rimanda.isVisible()
    assert amb.p.btn_ac_ora.text() == "Riavvia ora" and amb.p.btn_ac_5.text() == "Riavvia tra 5 minuti"
    pipe.risposte += [{"riavvio": "ok", "copertura": {"torneo_aperto": True, "partito_con_windows": False, "riavvio_necessario": True, "rinvii": 0}}]
    amb.p.btn_ac_5.click()
    assert amb.p.btn_ac_rimanda.isVisible() and "300" in amb.p.ac_avviso.text() and pipe.richieste[-1] == b"RIAVVIO attesa"


def test_il_rapporto_dalla_pagina_e_un_errore_del_servizio_ac_si_legge_nella_lingua(amb, monkeypatch):
    pipe, rapporto = _con_ac(amb, monkeypatch)
    _match(amb)
    amb.t.match_corrente()
    pipe.risposte += [lambda richiesta: rapporto(nonce=richiesta.split()[1].decode())]
    amb.t.ac_rapporto_ora()
    amb.p.aggiorna()
    assert amb.p.ac_rapporto.isVisible() and "accettato" in amb.p.ac_rapporto.text()
    pipe.risposte += [OSError("pipe")]
    amb.p.btn_ac_avvia.setVisible(True)
    amb.p.btn_ac_avvia.click()
    assert "non risponde" in amb.p.esito.text()
