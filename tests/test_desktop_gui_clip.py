"""
tests/test_desktop_gui_clip.py
==============================
Blocco CL1 (#108): la pagina «Clip» di iYokai Desktop (PySide6, QT_QPA_PLATFORM=offscreen) con servizio, registratore e
ffmpeg finti: accendere il buffer, «salva clip» (anche dal tasto rapido), galleria, titolo, taglio, miniatura, eliminazione a
due clic, condivisione (solo link o in un canale), avanzamento, oltre i 100 MB (spiega e non carica), link da copiare,
tutti i testi nelle 10 lingue. Senza PySide6 si salta.
"""

import os
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pytestqt")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from desktop.iyokai_desktop import clip  # noqa: E402
from desktop.iyokai_desktop.clip import MIB, ErroreClip  # noqa: E402
from desktop.iyokai_desktop.gui.contesto import Contesto  # noqa: E402
from desktop.iyokai_desktop.gui.esecutore import EsecutoreSincrono  # noqa: E402
from desktop.iyokai_desktop.gui.finestra import PAGINE, FinestraPrincipale  # noqa: E402
from desktop.iyokai_desktop.impostazioni import LINGUE, Impostazioni  # noqa: E402
from desktop.iyokai_desktop.libreria import Programma  # noqa: E402
from tests.test_desktop_clip_servizio import MP4, RegistratoreFinto, ServizioFinto, StrumentiFinti, _clip_su_disco  # noqa: E402

PANNELLO = "https://p.example"


class RegistratoreGui(RegistratoreFinto):
    def __init__(self):
        super().__init__(vivo=False)

    def ferma(self):
        self.vivo = False


def _con_buffer(amb):
    """Un registratore finto spento; «accendere» lo fa vivo (la cattura vera non gira qui)."""
    reg = RegistratoreGui()
    amb.programma._clip_registratore = reg
    amb.programma.clip_avvia = lambda: setattr(reg, "vivo", True)
    return reg


class ServizioClip(ServizioFinto):
    def clip_destinazioni(self):
        return [{"id": 10, "nome": "Il mio server", "canali": [{"id": 20, "nome": "clip"}, {"id": 21, "nome": "gioco"}]}, {"id": 11, "nome": "Vuoto", "canali": []}]

    def clip_carica(self, percorso, titolo, gioco, durata, avanzamento=None):
        if avanzamento:
            avanzamento(50, 100)
        return super().clip_carica(percorso, titolo, gioco, durata, avanzamento)


@pytest.fixture
def amb(tmp_path, qtbot):
    servizio = ServizioClip("", "")
    imp = Impostazioni(tmp_path / "cfg", None)
    imp.imposta_servizio(PANNELLO)
    imp.salva_codice("dsk_prova")
    imp.imposta_clip(cartella=str(tmp_path / "clip"))
    programma = Programma(imp, lambda base, codice: servizio)
    programma._clip_strumenti = StrumentiFinti()
    programma._ora = lambda: datetime(2026, 12, 6, 21, 0, 0)
    programma._processo_in_primo_piano = lambda: "Gioco.exe"
    ctx = Contesto(programma, EsecutoreSincrono())
    ctx.appunti = SimpleNamespace(testo=lambda: "", imposta=lambda t: ctx.appunti.copiati.append(t), copiati=[])
    tasti = SimpleNamespace(registrati={}, libera=lambda n: None, libera_tutti=lambda: None)
    tasti.registra = lambda n, t, a: tasti.registrati.update({n: (t, a)}) or True
    finestra = FinestraPrincipale(ctx, con_tray=False, ascolta=False, tasti=tasti, toast=SimpleNamespace(mostra=lambda *a, **k: True))
    qtbot.addWidget(finestra)
    finestra.show()
    pagina = finestra.pagine["clip"]
    pagina.apri_nel_sistema = lambda p: pagina.aperti.append(p)
    pagina.aperti = []
    return SimpleNamespace(servizio=servizio, ctx=ctx, f=finestra, p=pagina, imp=imp, programma=programma, tmp=tmp_path)


def _nuova(amb, byte=len(MP4), titolo="Ace"):
    g = amb.programma.clip_galleria()
    p = _clip_su_disco(g.percorso_nuovo("Gioco", titolo, datetime(2026, 12, 6, 20, 0, 0)), byte)
    g.scrivi(p, titolo=titolo, gioco="Gioco", durata=30.0)
    return str(p)


def test_la_pagina_c_e_nell_elenco(amb):
    assert "clip" in PAGINE
    amb.f.vai("clip")
    assert amb.f.corpo.currentWidget() is amb.p and amb.p.titolo.text() == "Clip"
    assert amb.f.navigazione.item(PAGINE.index("clip")).text() == "Clip"


def test_galleria_vuota_dice_cosa_fare(amb):
    amb.f.vai("clip")
    assert amb.p.elenco.count() == 0 and "tasto rapido" in amb.p.esito.text()


def test_la_pagina_mostra_clip_destinazioni_e_dispositivi(amb):
    _nuova(amb, 20 * MIB)
    amb.f.vai("clip")
    assert amb.p.elenco.count() == 1 and "Ace · Gioco · 30 s" in amb.p.elenco.item(0).text()
    assert [amb.p.server.itemText(i) for i in range(amb.p.server.count())] == ["Solo il link (nessun server)", "Il mio server"]  # il server senza canali non c'è
    assert not amb.p.canale.isEnabled()
    amb.p.server.setCurrentIndex(1)
    amb.p.server.activated.emit(1)
    assert [amb.p.canale.itemText(i) for i in range(amb.p.canale.count())] == ["#clip", "#gioco"] and amb.p.canale.isEnabled()
    assert [amb.p.audio_pc.itemText(i) for i in range(amb.p.audio_pc.count())] == ["Nessuno", "Mix"]
    assert amb.p.codificatore.itemData(0) == "auto"


def test_accendere_il_buffer_senza_windows_dice_perche_e_resta_spento(amb):
    amb.f.vai("clip")
    amb.p.btn_avvia.click()  # qui non siamo su Windows
    assert "solo su Windows" in amb.p.esito.text() and amb.imp.clip()["attiva"] is False and not amb.programma.clip_attiva()
    assert not amb.p.btn_salva_ora.isEnabled()


def test_buffer_acceso_salva_clip_dal_bottone_e_dal_tasto_rapido(amb):
    reg = _con_buffer(amb)
    amb.f.vai("clip")
    amb.p.btn_avvia.click()
    assert amb.imp.clip()["attiva"] is True and amb.p.btn_salva_ora.isEnabled() and "60 secondi" in amb.p.stato.text() and amb.p.timer_buffer.isActive()
    visti = []
    amb.p.salvata.connect(visti.append)
    amb.p.btn_salva_ora.click()
    assert amb.p.elenco.count() == 1 and visti[0]["gioco"] == "Gioco" and "Clip salvata" in amb.f.statusBar().currentMessage()
    amb.f.tasti.registrati["clip"][1]()  # il tasto rapido
    assert amb.p.elenco.count() == 2 and reg.salvati == [60, 60]
    amb.p.btn_avvia.click()  # spegne
    assert amb.imp.clip()["attiva"] is False and not amb.p.timer_buffer.isActive()


def test_il_tasto_rapido_clip_e_registrato_solo_a_buffer_acceso(amb):
    amb.f.registra_tutti_i_tasti()
    assert "clip" not in amb.f.tasti.registrati  # spento: F10 resta libero per il sistema
    _con_buffer(amb)
    amb.f.vai("clip")
    amb.p.btn_avvia.click()
    assert amb.f.tasti.registrati["clip"][0] == "F10"


def test_salva_clip_con_buffer_spento_dice_il_motivo(amb):
    amb.f.vai("clip")
    amb.p.salva_ora()
    assert "spenta" in amb.p.esito.text()


def test_le_impostazioni_si_salvano_dalla_pagina(amb):
    amb.f.vai("clip")
    amb.p.durata.setCurrentIndex(2)
    amb.p.durata.activated.emit(2)
    amb.p.fps.setCurrentIndex(0)
    amb.p.fps.activated.emit(0)
    amb.p.audio_pc.setCurrentIndex(1)
    amb.p.audio_pc.activated.emit(1)
    c = amb.imp.clip()
    assert (c["durata"], c["fps"], c["audio_pc"]) == (120, 30, "Mix")


def test_cambia_cartella(amb):
    amb.f.vai("clip")
    nuova = amb.tmp / "altra"
    amb.p.chiedi_cartella = lambda: str(nuova)
    amb.p.btn_cartella.click()
    assert amb.imp.clip()["cartella"] == str(nuova) and str(nuova) in amb.p.cartella.text()
    amb.p.chiedi_cartella = lambda: ""
    amb.p.btn_cartella.click()
    assert amb.imp.clip()["cartella"] == str(nuova)  # annullato: niente cambia


def test_titolo_taglio_e_miniatura(amb):
    percorso = _nuova(amb)
    amb.f.vai("clip")
    amb.p.elenco.setCurrentRow(0)
    assert amb.p.titolo_clip.text() == "Ace" and amb.p.fine.value() == 30.0
    amb.p.titolo_clip.setText("Ace finale")
    amb.p.btn_titolo.click()
    assert amb.programma.clip_galleria().leggi(percorso)["titolo"] == "Ace finale"
    amb.p.elenco.setCurrentRow(0)
    amb.p.inizio.setValue(2)
    amb.p.fine.setValue(12)
    amb.p.btn_taglia.click()
    assert amb.p.elenco.count() == 2 and "originale resta" in amb.p.esito.text() and Path(percorso).exists()
    amb.p.elenco.setCurrentRow(0)
    amb.p.btn_miniatura.click()
    amb.p.titolo_clip.setText("")
    amb.p.btn_titolo.click()
    assert "da 1 a 100" in amb.p.esito.text()
    amb.p.btn_taglia.click()


def test_taglio_non_valido_si_dice(amb):
    _nuova(amb)
    amb.f.vai("clip")
    amb.p.elenco.setCurrentRow(0)
    amb.programma._clip_strumenti.taglia = lambda *a: (_ for _ in ()).throw(ErroreClip("taglio_non_valido"))
    amb.p.btn_taglia.click()
    assert "almeno 1 secondo" in amb.p.esito.text()


def test_senza_selezione_i_bottoni_lo_dicono(amb):
    _nuova(amb)
    amb.f.vai("clip")
    amb.p.elenco.setCurrentRow(-1)
    for b in (amb.p.btn_titolo, amb.p.btn_taglia, amb.p.btn_miniatura, amb.p.btn_elimina, amb.p.btn_condividi):
        amb.p.esito.setText("")
        b.click()
        assert "Scegli prima una clip" in amb.p.esito.text()
    assert not amb.servizio.carichi


def test_elimina_chiede_due_clic(amb):
    percorso = _nuova(amb)
    amb.f.vai("clip")
    amb.p.elenco.setCurrentRow(0)
    amb.p.btn_elimina.click()
    assert Path(percorso).exists() and amb.p.btn_elimina.text() == "Premi ancora per eliminare"
    amb.p.btn_elimina.click()
    assert not Path(percorso).exists() and amb.p.elenco.count() == 0 and amb.p.btn_elimina.text() == "Elimina"


def test_cambiare_clip_annulla_la_conferma(amb):
    _nuova(amb, titolo="Uno")
    amb.f.vai("clip")
    amb.p.elenco.setCurrentRow(0)
    amb.p.btn_elimina.click()
    amb.p.elenco.setCurrentRow(-1)
    amb.p.elenco.setCurrentRow(0)
    assert amb.p.btn_elimina.text() == "Elimina"


def test_condividi_solo_il_link_e_copia(amb):
    _nuova(amb, 20 * MIB)
    amb.f.vai("clip")
    amb.p.elenco.setCurrentRow(0)
    amb.p.btn_condividi.click()
    assert amb.p.link.text() == "https://p.example/clip/abcd1234" and "link della clip" in amb.p.esito.text() and amb.p.btn_condividi.isEnabled()
    assert not amb.servizio.condivisioni and not amb.p.progresso.isVisible()
    assert "condivisa" in amb.p.elenco.item(0).text()
    amb.p.btn_copia.click()
    assert amb.ctx.appunti.copiati == ["https://p.example/clip/abcd1234"]


def test_condividi_in_un_canale_scelto(amb):
    _nuova(amb, 20 * MIB)
    amb.f.vai("clip")
    amb.p.elenco.setCurrentRow(0)
    amb.p.server.setCurrentIndex(1)
    amb.p.server.activated.emit(1)
    amb.p.canale.setCurrentIndex(1)
    amb.p.titolo_clip.setText("Titolo scelto")
    amb.p.btn_condividi.click()
    assert amb.servizio.condivisioni == [("abcd1234", 10, 21)] and amb.servizio.carichi[0][1] == "Titolo scelto" and "nel canale scelto" in amb.p.esito.text()


def test_inoltro_rifiutato_il_link_resta_e_il_motivo_e_in_lingua(amb):
    _nuova(amb, 20 * MIB)
    amb.servizio.errore_condivisione = "permesso_negato"
    amb.f.vai("clip")
    amb.p.elenco.setCurrentRow(0)
    amb.p.server.setCurrentIndex(1)
    amb.p.server.activated.emit(1)
    amb.p.btn_condividi.click()
    assert amb.p.link.text().endswith("/clip/abcd1234") and "Non hai il permesso" in amb.p.esito.text()


def test_oltre_i_100_mb_spiega_e_propone_le_alternative_senza_caricare(amb):
    _nuova(amb, 900 * MIB)
    amb.programma._clip_strumenti.dati = {"durata": 1800.0, "altezza": 1080, "larghezza": 1920, "fps": 60.0, "tracce_audio": 1}
    amb.f.vai("clip")
    amb.p.elenco.setCurrentRow(0)
    amb.p.btn_condividi.click()
    testo = amb.p.esito.text()
    assert "100 MB" in testo and "720p" in testo and "Accorcia" in testo and "Abbassa la qualità" in testo and "YouTube" in testo
    assert not amb.servizio.carichi and amb.p.btn_condividi.isEnabled() and not amb.p.link.text()


def test_errori_del_bot_nella_lingua(amb):
    _nuova(amb, 20 * MIB)
    from desktop.iyokai_desktop.servizio import ErroreServizio

    def spenta(*a, **k):
        raise ErroreServizio("clip_spenta", 503)

    amb.servizio.clip_carica = spenta
    amb.f.vai("clip")
    amb.p.elenco.setCurrentRow(0)
    amb.p.btn_condividi.click()
    assert "non sono attive" in amb.p.esito.text() and amb.p.btn_condividi.isEnabled()


def test_apri_cartella(amb):
    percorso = _nuova(amb)
    amb.f.vai("clip")
    amb.p.elenco.setCurrentRow(0)
    amb.p.btn_apri.click()
    assert amb.p.aperti == [Path(percorso).parent]


def test_il_buffer_riparte_da_solo_se_era_acceso(amb, qtbot):
    amb.imp.imposta_clip(attiva=True)
    _con_buffer(amb)
    amb.p.riprendi()
    assert amb.p.timer_buffer.isActive() and amb.p.btn_salva_ora.isEnabled()
    amb.f._ferma_tutto()
    assert not amb.p.timer_buffer.isActive()


def test_tutti_i_testi_della_pagina_esistono_nelle_10_lingue(amb):
    amb.f.vai("clip")
    for lingua in LINGUE:
        amb.ctx.cambia_lingua(lingua)
        testi = [amb.p.titolo.text(), amb.p.btn_salva_ora.text(), amb.p.btn_condividi.text(), amb.p.nota_audio.text(), amb.p.l_durata.text(), amb.p.stato.text()]
        assert not any(t.startswith(("clip_", "nav_")) or not t for t in testi), (lingua, testi)
        assert amb.p.spiega_limite({"durata_massima": 90, "alternative": list(clip.ALTERNATIVE)}).count("\n") == 3
        assert "{" not in amb.p.spiega_limite({"durata_massima": 90, "alternative": list(clip.ALTERNATIVE)})


# ------------------------------------------------------------ D181: oltre il limite, su una piattaforma
def _grande(amb):
    _nuova(amb, 900 * MIB)
    amb.programma._clip_strumenti.dati = {"durata": 1800.0, "altezza": 1080, "larghezza": 1920, "fps": 60.0, "tracce_audio": 1}


def test_clip_oltre_il_limite_propone_di_caricare_l_originale_su_una_piattaforma(amb):
    _grande(amb)
    amb.f.vai("clip")
    assert amb.p.btn_esterna.isHidden()  # nessuna clip scelta
    amb.p.elenco.setCurrentRow(0)
    assert not amb.p.btn_esterna.isHidden() and not amb.p.esterna.isHidden()
    assert [amb.p.esterna.itemText(i) for i in range(amb.p.esterna.count())] == ["YouTube (il tuo account)", "X (account di iYokai)"]
    amb.p.esterna.setCurrentIndex(0)
    amb.p.btn_esterna.click()
    assert amb.p.link.text() == "https://www.youtube.com/watch?v=ZZ" and amb.ctx.appunti.copiati == ["https://www.youtube.com/watch?v=ZZ"]
    assert "resta sul tuo PC" in amb.p.esito.text() and amb.p.btn_esterna.isEnabled()
    assert amb.servizio.esterne[0][2:] == ("youtube", "mio", True) and not amb.servizio.carichi and not amb.programma._clip_strumenti.compressioni


def test_il_bottone_non_c_e_per_una_clip_piccola(amb):
    _nuova(amb, 20 * MIB)
    amb.f.vai("clip")
    amb.p.elenco.setCurrentRow(0)
    assert amb.p.btn_esterna.isHidden() and amb.p.esterna.isHidden()


def test_il_bottone_non_c_e_se_nessuna_piattaforma_e_accesa(amb):
    amb.servizio.opzioni = []  # nessuna piattaforma approvata: tutto spento
    _grande(amb)
    amb.f.vai("clip")
    amb.p.elenco.setCurrentRow(0)
    assert amb.p.btn_esterna.isHidden()


def test_oltre_il_limite_il_messaggio_nomina_le_piattaforme_e_un_errore_si_spiega(amb):
    _grande(amb)
    amb.f.vai("clip")
    amb.p.elenco.setCurrentRow(0)
    amb.p.btn_condividi.click()
    assert "YouTube" in amb.p.esito.text() and "carica l'originale" in amb.p.esito.text().lower() and not amb.servizio.carichi
    from desktop.iyokai_desktop.servizio import ErroreServizio

    def non_collegato(*a, **k):
        raise ErroreServizio("non_collegato", 409)

    amb.servizio.clip_carica_esterna = non_collegato
    amb.p.btn_esterna.click()
    assert "collegato" in amb.p.esito.text().lower() and not amb.p.link.text() and amb.p.btn_esterna.isEnabled()
