"""
tests/test_desktop_gui_editor_clip.py
=====================================
Blocco CL3 (#108): il tasto dei momenti salienti (sessione congelata, segnalibri, editor o «segna soltanto»), i tasti F10 e F11
che si registrano solo a buffer acceso, l'editor (parti scelte, linea del tempo, salvataggio separato/unito/tutto, taglio
preciso), l'elenco delle sessioni con eliminazione e le impostazioni nuove, con ffmpeg e registratore finti.
Senza PySide6 si salta.
"""

import os
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pytestqt")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from desktop.iyokai_desktop import clip  # noqa: E402
from desktop.iyokai_desktop.clip import GIB, ErroreClip  # noqa: E402
from desktop.iyokai_desktop.clip_windows import gioco_a_schermo_intero  # noqa: E402
from desktop.iyokai_desktop.gui import windows  # noqa: E402
from desktop.iyokai_desktop.gui.pagine.editor_clip import minuti_secondi  # noqa: E402
from tests.test_desktop_clip_servizio import MP4  # noqa: E402
from tests.test_desktop_gui_clip import StrumentiFinti, amb  # noqa: E402,F401 - `amb` è la fixture della pagina Clip


class RegistratoreSegmenti:
    """Un buffer con segmenti veri (file piccoli) e nient'altro."""

    def __init__(self, cartella: Path, quanti: int):
        self.cartella, self.vivo = cartella, True
        cartella.mkdir(parents=True, exist_ok=True)
        self.nomi = []
        self.aggiungi(quanti)

    def aggiungi(self, quanti: int) -> None:
        da = len(self.nomi)
        for n in range(da, da + quanti):
            nome = f"seg_{n:06d}.ts"
            (self.cartella / nome).write_bytes(b"x" * 500)
            self.nomi.append(nome)

    def attivo(self):
        return self.vivo

    def segmenti_completi(self):
        return self.nomi[:-1]  # l'ultimo è ancora in scrittura

    def ruota(self):
        return 0

    def ferma(self):
        self.vivo = False


class StrumentiEditor(StrumentiFinti):
    def __init__(self):
        super().__init__(info={"durata": 12.0, "altezza": 1080, "larghezza": 1920, "fps": 60.0, "tracce_audio": 1})
        self.tagli, self.unioni = [], []

    def taglia_segmenti(self, segmenti, uscita, selezione, preciso, lavoro, codificatore="libx264", kbps=0, fps=60, con_audio=True):
        self.tagli.append((len(segmenti), uscita.name, selezione, preciso, codificatore, kbps, fps, con_audio))
        Path(uscita).write_bytes(MP4)
        return selezione.fine - selezione.inizio

    def unisci_selezioni(self, segmenti, uscita, selezioni, preciso, lavoro, codificatore="libx264", kbps=0, fps=60, con_audio=True):
        self.unioni.append((uscita.name, list(selezioni), preciso))
        Path(uscita).write_bytes(MP4)
        return 0.0

    def miniatura(self, ingresso, uscita, secondo=0.0):
        super().miniatura(ingresso, uscita, secondo)


@pytest.fixture
def ed(amb):  # noqa: F811
    amb.reg = RegistratoreSegmenti(amb.tmp / "buffer", 13)  # 12 segmenti completi = 24 secondi
    amb.programma._clip_registratore = amb.reg
    amb.programma._clip_strumenti = amb.strumenti = StrumentiEditor()
    amb.programma._gioco_a_schermo_intero = lambda: False
    amb.programma._spazio_libero = lambda percorso: 50 * GIB
    amb.imp.imposta_clip(cartella_buffer=str(amb.tmp / "disco"))
    return amb


# ------------------------------------------------------------ Programma: il tasto dei momenti salienti
def test_il_tasto_congela_il_buffer_e_segna_il_momento(ed):
    esito = ed.programma.clip_saliente()
    s = esito["sessione"]
    assert esito["editor"] is True and s["durata"] == 24 and s["segnalibri"] == [24.0] and s["gioco"] == "Gioco" and s["aperta"] is False  # l'editor la apre: si chiude
    assert [p.name for p in ed.programma.clip_sessioni().percorsi(s["id"])] == ed.reg.nomi[:-1]
    assert (ed.tmp / "disco" / "clip_sessioni" / s["id"]).is_dir()  # il disco scelto, in una cartella nostra


def test_sopra_un_gioco_a_schermo_intero_si_segna_soltanto_e_i_momenti_si_accumulano(ed):
    ed.programma._gioco_a_schermo_intero = lambda: True
    primo = ed.programma.clip_saliente()
    assert primo["editor"] is False and primo["sessione"]["aperta"] is True and primo["sessione"]["segnalibri"] == [24.0]
    ed.reg.aggiungi(5)
    secondo = ed.programma.clip_saliente()
    assert secondo["sessione"]["id"] == primo["sessione"]["id"] and secondo["sessione"]["durata"] == 34 and secondo["sessione"]["segnalibri"] == [24.0, 34.0]  # il segmento che era in scrittura ora è finito
    assert len(ed.programma.clip_sessioni_elenco()) == 1
    ed.programma._gioco_a_schermo_intero = lambda: False  # finito il gioco: il prossimo tasto apre l'editor su QUELLA sessione
    ed.reg.aggiungi(2)
    ultimo = ed.programma.clip_saliente()
    assert ultimo["editor"] is True and ultimo["sessione"]["id"] == primo["sessione"]["id"] and ultimo["sessione"]["segnalibri"] == [24.0, 34.0, 38.0]
    ed.reg.aggiungi(2)
    ed.programma._gioco_a_schermo_intero = lambda: True
    assert ed.programma.clip_saliente()["sessione"]["id"] != primo["sessione"]["id"]  # l'editor l'ha chiusa: se ne apre una nuova


@pytest.mark.parametrize("modo,schermo_intero,editor", [("segna", False, False), ("editor", True, True)])
def test_l_impostazione_decide_se_aprire_l_editor(ed, modo, schermo_intero, editor):
    ed.imp.imposta_clip(salienti=modo)
    ed.programma._gioco_a_schermo_intero = lambda: schermo_intero
    assert ed.programma.clip_saliente()["editor"] is editor


def test_senza_buffer_o_con_buffer_vuoto_dice_il_motivo(ed):
    ed.reg.vivo = False
    with pytest.raises(ErroreClip) as e:
        ed.programma.clip_saliente()
    assert e.value.codice == "non_attivo"
    ed.reg.vivo = True
    ed.reg.nomi = ["seg_000000.ts"]  # solo il segmento in scrittura
    with pytest.raises(ErroreClip) as e:
        ed.programma.clip_saliente()
    assert e.value.codice == "buffer_vuoto"


def test_se_fermi_il_buffer_la_sessione_aperta_si_chiude(ed):
    ed.programma._gioco_a_schermo_intero = lambda: True
    s = ed.programma.clip_saliente()["sessione"]
    ed.programma.clip_ferma()
    assert ed.programma.clip_sessione(s["id"])["aperta"] is False and ed.programma._sessione_aperta is None


def test_la_clip_rapida_usa_la_sua_durata_non_quella_del_buffer(ed):
    ed.reg.salva = lambda secondi, uscita: (Path(uscita).write_bytes(MP4), {"durata": secondi})[1]
    ed.imp.imposta_clip(durata=900, durata_rapida=30)
    assert ed.programma.clip_salva()["durata"] == 30.0


# ------------------------------------------------------------ Programma: salvare dalla sessione
def _sessione(ed):
    ed.programma._gioco_a_schermo_intero = lambda: True
    return ed.programma.clip_saliente()["sessione"]


def test_salva_le_parti_come_clip_separate_nella_galleria(ed):
    s = _sessione(ed)
    nuove = ed.programma.clip_sessione_salva(s["id"], [(10, 20), (0, 5)], "separate")
    assert [c["titolo"] for c in nuove] == ["Gioco 1", "Gioco 2"] and len(ed.programma.clip_elenco()) == 2
    assert [(t[2].inizio, t[2].fine, t[3]) for t in ed.strumenti.tagli] == [(0.0, 5.0, False), (10.0, 20.0, False)]  # in ordine di inizio, senza ricodifica
    assert all(t[0] == 12 for t in ed.strumenti.tagli)  # ogni taglio vede tutti i segmenti: sceglie lui quali


def test_una_parte_sola_prende_il_titolo_scelto(ed):
    s = _sessione(ed)
    nuove = ed.programma.clip_sessione_salva(s["id"], [(2, 9)], "separate", titolo="Ace finale")
    assert [c["titolo"] for c in nuove] == ["Ace finale"] and nuove[0]["gioco"] == "Gioco" and nuove[0]["durata"] == 12.0


def test_unisci_fa_una_clip_sola(ed):
    s = _sessione(ed)
    nuove = ed.programma.clip_sessione_salva(s["id"], [(0, 5), (10, 15)], "unisci", preciso=True)
    assert len(nuove) == 1 and ed.strumenti.unioni[0][2] is True and len(ed.strumenti.unioni[0][1]) == 2 and not ed.strumenti.tagli
    assert ed.strumenti.unioni[0][0].endswith(".mp4")
    una = ed.programma.clip_sessione_salva(s["id"], [(0, 5)], "unisci")  # una parte sola: è un taglio semplice
    assert len(una) == 1 and len(ed.strumenti.tagli) == 1


def test_salva_tutto_prende_l_intero_buffer_congelato(ed):
    s = _sessione(ed)
    nuove = ed.programma.clip_sessione_salva(s["id"], [], "tutto")
    assert len(nuove) == 1
    taglio = ed.strumenti.tagli[0]
    assert (taglio[2].inizio, taglio[2].fine) == (0.0, 24.0)


def test_il_taglio_preciso_usa_codificatore_e_bitrate_del_buffer(ed):
    s = _sessione(ed)
    ed.programma.clip_sessione_salva(s["id"], [(0, 5)], "separate", preciso=True)
    t = ed.strumenti.tagli[0]
    assert t[3] is True and t[4] == "libx264" and t[5] == clip.kbps_buffer(60) and t[6] == 60


@pytest.mark.parametrize("parti,codice", [([], "nessuna_selezione"), ([(0, 0.5)], "taglio_non_valido"), ([(20, 40)], "taglio_non_valido"), ([(0, 2)] * 21, "troppe_selezioni")])
def test_selezioni_storte_non_toccano_ffmpeg(ed, parti, codice):
    s = _sessione(ed)
    with pytest.raises(ErroreClip) as e:
        ed.programma.clip_sessione_salva(s["id"], parti, "separate")
    assert e.value.codice == codice and not ed.strumenti.tagli


def test_senza_spazio_nella_galleria_non_salva(ed):
    s = _sessione(ed)
    ed.programma._spazio_libero = lambda percorso: 100
    with pytest.raises(ErroreClip) as e:
        ed.programma.clip_sessione_salva(s["id"], [], "tutto")
    assert e.value.codice == "spazio_insufficiente" and e.value.extra["gb"] >= 0 and not ed.strumenti.tagli


def test_sessione_con_segmenti_mancanti_o_inesistente(ed):
    s = _sessione(ed)
    (ed.programma.clip_sessioni().cartella / s["id"] / s["segmenti"][3]).unlink()
    with pytest.raises(ErroreClip) as e:
        ed.programma.clip_sessione_salva(s["id"], [(0, 5)], "separate")
    assert e.value.codice == "sessione_non_trovata"
    with pytest.raises(ErroreClip):
        ed.programma.clip_sessione_salva("../x", [(0, 5)], "separate")


def test_miniature_della_sessione_si_fanno_una_volta(ed):
    s = _sessione(ed)
    chiamate = []
    ed.strumenti.miniatura = lambda i, o, secondo=0: (chiamate.append((i.name, secondo)), Path(o).write_bytes(b"jpg"))
    p1 = ed.programma.clip_sessione_miniatura(s["id"], 7.3)
    p2 = ed.programma.clip_sessione_miniatura(s["id"], 7.3)
    assert p1 == p2 and chiamate == [("seg_000003.ts", 1.3)] and Path(p1).parent.name == "miniature"


def test_pulizia_con_i_giorni_scelti_non_tocca_la_sessione_aperta(ed):
    from datetime import datetime, timedelta

    ed.programma._gioco_a_schermo_intero = lambda: True
    aperta = ed.programma.clip_saliente()["sessione"]
    ed.programma._ora = lambda: datetime(2026, 12, 6, 21, 0, 0) - timedelta(days=9)
    vecchia = ed.programma.clip_sessioni().crea(ed.reg.cartella, ed.reg.nomi[:-1], "Altro", 60, 0, ed.programma._ora())["id"]
    ed.programma._ora = lambda: datetime(2026, 12, 6, 21, 0, 0) + timedelta(days=30)  # la sessione aperta è vecchia anch'essa, ma protetta
    ed.imp.imposta_clip(giorni_sessioni=7)
    assert ed.programma.clip_sessioni_pulisci() == [vecchia]
    assert [s["id"] for s in ed.programma.clip_sessioni_elenco()] == [aperta["id"]]


def test_la_stima_cambia_con_durata_fps_e_tracce(ed):
    base = ed.programma.clip_stima(900)
    ed.imp.imposta_clip(microfono="Mic", audio_pc="Mix")
    assert ed.programma.clip_stima(900)["byte"] > base["byte"]
    ed.imp.imposta_clip(fps=30)
    assert ed.programma.clip_stima(900)["gb"] < base["gb"]


# ------------------------------------------------------------ Windows: tasti F e schermo intero
@pytest.mark.parametrize("testo,atteso", [("F10", 0x79), ("F11", 0x7A), ("Shift+F11", 0x7A), ("f24", 0x87)])
def test_i_tasti_f_da_soli_valgono_solo_per_le_clip(testo, atteso):
    assert windows.analizza_tasto(testo, f_da_solo=True)[1] == atteso
    with pytest.raises(Exception) as e:
        windows.analizza_tasto(testo)  # per gli altri tasti serve ancora Ctrl, Alt o Win
    assert e.value.codice == "tasto_non_valido"


@pytest.mark.parametrize("testo", ["T", "Shift+T", "F25", "Ctrl+", "", "Shift"])
def test_anche_per_le_clip_le_lettere_da_sole_si_rifiutano(testo):
    with pytest.raises(Exception) as e:
        windows.analizza_tasto(testo, f_da_solo=True)
    assert e.value.codice == "tasto_non_valido"


def test_registra_accetta_f10_solo_ai_tasti_delle_clip():
    class User32:
        def __init__(self):
            self.visti = []

        def RegisterHotKey(self, hwnd, n, mods, codice):  # noqa: N802
            self.visti.append((mods, codice))
            return 1

    u = User32()
    t = windows.TastiGlobali(e_win=True, user32=u)
    assert t.registra("salienti", "F11", lambda: None) is True and t.registra("clip", "F10", lambda: None) is True
    assert t.registra("apri", "F9", lambda: None) is False and [c for _m, c in u.visti] == [0x7A, 0x79]
    assert all(m & windows.MOD_NOREPEAT for m, _c in u.visti)  # tenere premuto non apre dieci editor


class ApiFinta:
    def __init__(self, intero, processo):
        self._intero, self._processo = intero, processo

    def finestra(self):
        return 77

    def a_schermo_intero(self, hwnd):
        return self._intero

    def processo_della_finestra(self, hwnd):
        return 5

    def nome_del_processo(self, pid):
        return self._processo


def test_gioco_a_schermo_intero_non_conta_il_desktop_ne_una_finestra_normale():
    assert gioco_a_schermo_intero(ApiFinta(True, "C:\\Giochi\\Elden Ring.exe"), e_win=True) is True
    assert gioco_a_schermo_intero(ApiFinta(True, "C:\\Windows\\explorer.exe"), e_win=True) is False  # il desktop copre tutto ma non è un gioco
    assert gioco_a_schermo_intero(ApiFinta(False, "C:\\Giochi\\Elden Ring.exe"), e_win=True) is False
    assert gioco_a_schermo_intero(e_win=False) is False  # altrove mai


# ------------------------------------------------------------ pagina Clip: tasti, impostazioni, sessioni
def _accendi(ed):
    ed.f.vai("clip")
    ed.programma.clip_avvia = lambda: setattr(ed.reg, "vivo", True)
    ed.reg.vivo = False
    ed.p.btn_avvia.click()


def test_f10_e_f11_si_registrano_solo_mentre_il_buffer_e_acceso(ed):
    ed.reg.vivo = False
    ed.f.registra_tutti_i_tasti()
    assert set(ed.f.tasti.registrati) == {"apri", "traduci"}
    liberati = []
    ed.f.tasti.libera = liberati.append
    _accendi(ed)
    assert ed.f.tasti.registrati["clip"][0] == "F10" and ed.f.tasti.registrati["salienti"][0] == "F11"
    ed.p.btn_avvia.click()  # spegne
    assert set(liberati) >= {"clip", "salienti"}


def test_un_tasto_delle_clip_cambiato_a_buffer_spento_non_si_registra(ed):
    ed.reg.vivo = False
    assert ed.f.registra_tasto("salienti", "F9") is False and "salienti" not in ed.f.tasti.registrati


def test_nelle_impostazioni_f_da_soli_solo_per_le_clip(ed):
    from PySide6.QtGui import QKeySequence

    p = ed.f.pagine["impostazioni"]
    assert set(p.tasti) == {"apri", "traduci", "clip", "salienti"}
    p.tasti["salienti"].setKeySequence(QKeySequence("F9"))
    p.tasti["salienti"].editingFinished.emit()
    assert ed.imp.tasti()["salienti"] == "F9"
    p.tasti["apri"].setKeySequence(QKeySequence("F9"))
    p.tasti["apri"].editingFinished.emit()
    assert ed.imp.tasti()["apri"] == "Ctrl+Alt+I" and p.esito.text()


def test_le_durate_arrivano_a_15_minuti_con_la_stima_accanto(ed):
    ed.f.vai("clip")
    testi = [ed.p.durata.itemText(i) for i in range(ed.p.durata.count())]
    assert testi == ["30 secondi", "60 secondi", "120 secondi", "5 minuti", "10 minuti", "15 minuti"]
    assert [ed.p.durata_rapida.itemText(i) for i in range(ed.p.durata_rapida.count())] == ["30 secondi", "60 secondi", "120 secondi"]
    ed.p.durata.setCurrentIndex(5)
    ed.p.durata.activated.emit(5)
    stima = ed.programma.clip_stima(900)
    assert ed.imp.clip()["durata"] == 900 and f"{stima['gb']}" in ed.p.stima.text() and f"{stima['mb_s']}" in ed.p.stima.text() and f"{stima['gb_ora']}" in ed.p.stima.text()
    assert "SSD" in ed.p.nota_ssd.text() and "F11" in ed.p.nota_tasto_salienti.text()


def test_le_scelte_dei_momenti_salienti_si_salvano(ed):
    ed.f.vai("clip")
    for scelta, valore in ((ed.p.salienti, "editor"), (ed.p.giorni, 14), (ed.p.tetto, 60), (ed.p.durata_rapida, 120)):
        scelta.setCurrentIndex(scelta.findData(valore))
        scelta.activated.emit(scelta.currentIndex())
    i = ed.imp.clip()
    assert (i["salienti"], i["giorni_sessioni"], i["tetto_sessioni_gb"], i["durata_rapida"]) == ("editor", 14, 60, 120)


def test_cambiare_il_disco_del_buffer(ed, tmp_path):
    ed.f.vai("clip")
    ed.p.chiedi_cartella = lambda: str(tmp_path / "altro")
    ed.p.btn_cartella_buffer.click()
    assert ed.imp.clip()["cartella_buffer"] == str(tmp_path / "altro") and str(tmp_path / "altro") in ed.p.cartella_buffer.text()
    assert ed.programma.clip_base_buffer() == tmp_path / "altro"


def test_spazio_insufficiente_dice_quanti_gb_servono(ed):
    ed.f.vai("clip")
    ed.p._avvio_fallito(ErroreClip("spazio_insufficiente", {"gb": 7.5, "liberi_gb": 2.0}))
    assert "7.5" in ed.p.esito.text() and "2.0" in ed.p.esito.text() and ed.imp.clip()["attiva"] is False


def test_il_tasto_apre_l_editor_in_primo_piano_con_la_sessione(ed):
    _accendi(ed)
    ed.f.tasti.registrati["salienti"][1]()  # il tasto F11
    editor = ed.p.editor
    assert editor.isVisible() and editor.sessione["durata"] == 24 and editor.windowTitle() == "Momenti salienti"
    assert [editor.parti.item(i).text() for i in range(editor.parti.count())] == ["1. da 0:00 a 0:24 (24 s)"]
    assert editor.segnalibri.count() == 1 and editor.linea.durata == 24 and editor.linea.segnalibri == [24.0]
    assert ed.programma._sessione_aperta is None


def test_sopra_un_gioco_segna_soltanto_e_dice_come_aprire_l_editor(ed):
    _accendi(ed)
    ed.programma._gioco_a_schermo_intero = lambda: True
    visti = []
    ed.p.segnata.connect(visti.append)
    ed.f.tasti.registrati["salienti"][1]()
    assert not ed.p.editor.isVisible() and visti[0]["segnalibri"] == [24.0] and "segnalibri: 1" in ed.p.esito.text()
    assert ed.p.elenco_sessioni.count() == 1 and "Gioco" in ed.p.elenco_sessioni.item(0).text()
    ed.p.elenco_sessioni.setCurrentRow(0)
    ed.p.btn_apri_sessione.click()  # l'editor si apre dopo, dalla pagina Clip
    assert ed.p.editor.isVisible() and ed.p.editor.sessione["id"] == visti[0]["id"]


def test_elimina_sessione_a_due_clic_e_la_sessione_sparisce_dal_disco(ed):
    s = _sessione(ed)
    ed.f.vai("clip")
    ed.p.mostra()
    ed.p.viste.setCurrentIndex(2)
    ed.p.elenco_sessioni.setCurrentRow(0)
    ed.p.btn_elimina_sessione.click()
    assert ed.programma.clip_sessioni_elenco() and "ancora" in ed.p.btn_elimina_sessione.text()
    ed.p.btn_elimina_sessione.click()
    assert ed.programma.clip_sessioni_elenco() == [] and not (ed.programma.clip_sessioni().cartella / s["id"]).exists()
    assert "Nessuna sessione" in ed.p.elenco_sessioni.item(0).text() and "eliminata" in ed.p.esito.text()


def test_elimina_senza_scegliere_dice_di_scegliere(ed):
    ed.f.vai("clip")
    ed.p.btn_elimina_sessione.click()
    assert "Scegli" in ed.p.esito.text()


# ------------------------------------------------------------ l'editor
@pytest.fixture
def editor(ed):
    s = _sessione(ed)
    ed.p.apri_editor(ed.programma.clip_sessione(s["id"]))
    ed.sessione = s
    return ed.p.editor


def test_l_editor_parte_con_una_parte_intorno_all_ultimo_segnalibro(ed, editor):
    assert [(s.inizio, s.fine) for s in editor.selezioni] == [(0.0, 24.0)] and editor.parti.currentRow() == 0
    assert editor.inizio.value() == 0.0 and editor.fine.value() == 24.0 and editor.linea.corrente == 0
    assert editor.tempo.text() == "0:24" and "Gioco" in editor.info.text()
    assert editor.miniature.count() == 3  # miniature a 0, 10, 20 secondi


def test_aggiungere_spostare_e_togliere_parti(ed, editor):
    editor.vai_a(15)
    editor.aggiungi()
    assert len(editor.selezioni) == 2 and editor.parti.currentRow() == 1 and (editor.selezioni[1].inizio, editor.selezioni[1].fine) == (0.0, 20.0)
    editor.inizio.setValue(4.0)
    editor.fine.setValue(9.5)
    assert (editor.selezioni[1].inizio, editor.selezioni[1].fine) == (4.0, 9.5) and editor.linea.selezioni[1].fine == 9.5
    editor.fine.setValue(4.5)  # meno di 1 secondo: si ignora e il valore torna
    assert editor.selezioni[1].fine == 9.5 and editor.fine.value() == 9.5
    editor.vai_a(12)
    editor.btn_inizio_qui.click()  # l'inizio oltre la fine lascerebbe meno di 1 secondo: resta com'era
    assert editor.selezioni[1].inizio == 4.0
    editor.btn_fine_qui.click()
    assert (editor.selezioni[1].inizio, editor.selezioni[1].fine) == (4.0, 12.0)
    editor.togli()
    assert len(editor.selezioni) == 1
    editor.togli()
    assert editor.selezioni == [] and not editor.btn_separate.isEnabled() and not editor.btn_unisci.isEnabled() and editor.btn_tutto.isEnabled()


def test_non_si_superano_le_20_parti(ed, editor):
    for _ in range(25):
        editor.aggiungi()
    assert len(editor.selezioni) == 20 and not editor.btn_aggiungi.isEnabled()


def test_clic_sulla_linea_del_tempo_e_sui_segnalibri_sposta_il_cursore(ed, editor):
    editor.linea.cursore_spostato.emit(editor.linea.secondo_di(editor.linea.width() / 2))
    assert editor.cursore == pytest.approx(12.0, abs=0.5)
    editor.vai_a(3)
    editor.segnalibri.itemClicked.emit(editor.segnalibri.item(0))
    assert editor.cursore == 24.0
    editor.miniature.itemClicked.emit(editor.miniature.item(1))
    assert editor.cursore == 10.0 and editor.tempo.text() == "0:10"
    editor.vai_a(999)
    assert editor.cursore == 24.0  # mai oltre la sessione
    assert minuti_secondi(125.7) == "2:05" and minuti_secondi(-3) == "0:00"


def test_salva_separate_unisci_tutto_dai_bottoni(ed, editor):
    salvate = []
    editor.salvate.connect(salvate.append)
    editor.aggiungi()
    editor.btn_separate.click()
    assert len(salvate[0]) == 2 and "2" in editor.esito.text() and len(ed.strumenti.tagli) == 2 and editor.btn_separate.isEnabled()
    editor.btn_unisci.click()
    assert len(ed.strumenti.unioni) == 1 and len(salvate[1]) == 1
    editor.btn_tutto.click()
    assert ed.strumenti.tagli[-1][2].fine == 24.0 and len(ed.programma.clip_elenco()) == 4
    assert ed.p.elenco.count() == 4  # la galleria si aggiorna da sola


def test_taglio_preciso_dal_riquadro(ed, editor):
    editor.preciso.setChecked(True)
    editor.btn_separate.click()
    assert ed.strumenti.tagli[0][3] is True


def test_un_errore_nel_salvataggio_si_spiega_e_i_bottoni_tornano(ed, editor):
    ed.programma._spazio_libero = lambda p: 10
    editor.btn_tutto.click()
    assert "GB" in editor.esito.text() and editor.btn_tutto.isEnabled()
    ed.programma._spazio_libero = lambda p: 50 * GIB
    editor.togli()
    ed.strumenti.taglia_segmenti = lambda *a, **k: (_ for _ in ()).throw(ErroreClip("codifica_fallita"))
    editor.aggiungi()
    editor.btn_separate.click()
    assert editor.esito.text() == ed.ctx.t("err_codifica_fallita") and editor.btn_separate.isEnabled()


def test_tutti_i_testi_nuovi_ci_sono_nelle_10_lingue(ed, editor):
    import json

    chiavi = [k for k in json.loads((Path(clip.__file__).parent / "lingue" / "it.json").read_text(encoding="utf-8")) if k.startswith(("ed_", "clip_sessione", "clip_salienti_"))]
    assert len(chiavi) >= 20
    for lingua in ("it", "en-US", "de", "es-ES", "fr", "ja", "ko", "ru", "uk", "zh-CN"):
        ed.ctx.cambia_lingua(lingua)
        assert editor.windowTitle() and editor.btn_tutto.text() and ed.p.btn_apri_sessione.text() and ed.p.salienti.itemText(0)
        assert ed.p.stima.text() and not ed.p.stima.text().startswith("clip_")
