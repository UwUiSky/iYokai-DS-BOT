"""
tests/test_desktop_gui_streamer.py
==================================
Blocco DK2 (#108): la pagina «Streamer» di iYokai Desktop (PySide6, QT_QPA_PLATFORM=offscreen) con un servizio finto:
sezioni iYokai e Popolari, categorie, ricerca con attesa (una ogni 2 secondi), preferiti, griglia (al massimo 6), apertura
della pagina del pannello (https, mai file://), ripiego sul browser, avviso `streamer` con le notifiche. Senza PySide6 si salta.
"""

import os
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pytestqt")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QBuffer, QByteArray, QIODevice  # noqa: E402
from PySide6.QtGui import QColor, QImage  # noqa: E402
from PySide6.QtWidgets import QWidget  # noqa: E402

from desktop.iyokai_desktop import libreria  # noqa: E402
from desktop.iyokai_desktop.gui.contesto import Contesto  # noqa: E402
from desktop.iyokai_desktop.gui.esecutore import EsecutoreSincrono  # noqa: E402
from desktop.iyokai_desktop.gui.finestra import PAGINE, FinestraPrincipale  # noqa: E402
from desktop.iyokai_desktop.gui.lettore import Lettore  # noqa: E402
from desktop.iyokai_desktop.gui.pagine.streamer import SchedaDiretta  # noqa: E402
from desktop.iyokai_desktop.impostazioni import LINGUE, Impostazioni  # noqa: E402
from desktop.iyokai_desktop.libreria import Programma  # noqa: E402
from desktop.iyokai_desktop.servizio import ErroreServizio  # noqa: E402

PANNELLO = "https://p.example"
ANTEPRIMA = "https://static-cdn.jtvnw.net/previews/uno-440x248.jpg"


def _diretta(p, c, **extra):
    inizio = (datetime.now(timezone.utc) - timedelta(minutes=95)).isoformat()
    return {"piattaforma": p, "canale": c, "nome": c.capitalize(), "titolo": f"Titolo di {c}", "categoria": "Giochi", "spettatori": 1234,
            "anteprima": "", "iniziata": inizio, "link": libreria.link_canale(p, c), **extra}


class FalsoStreamer:
    def __init__(self):
        self.richieste, self.preferiti, self.errore_pref = [], [], None
        self.pagina_guarda = None  # se impostata, il servizio risponde con questa pagina
        self.dati = {
            "twitch": {"iyokai": [_diretta("twitch", "uno", anteprima=ANTEPRIMA)], "dirette": [_diretta("twitch", "due"), _diretta("twitch", "tre")], "altre": True},
            "kick": {"dirette": [_diretta("kick", "kappa")], "altre": False},
        }

    def streamer(self, piattaforma, categoria="", pagina=1):
        self.richieste.append(("elenco", piattaforma, categoria, pagina))
        d = dict(self.dati[piattaforma], piattaforma=piattaforma, pagina=pagina)
        if pagina > 1:
            d = {"dirette": [_diretta(piattaforma, f"pag{pagina}")], "altre": False, "piattaforma": piattaforma, "pagina": pagina}
        if categoria:
            d.pop("iyokai", None)
        return d

    def streamer_categorie(self, piattaforma):
        self.richieste.append(("categorie", piattaforma))
        return [{"id": "7", "nome": "Giochi"}, {"id": "9", "nome": "Musica"}]

    def streamer_cerca(self, testo):
        self.richieste.append(("cerca", testo))
        return [_diretta("twitch", "trovato", spettatori=0)]

    def streamer_preferiti(self):
        self.richieste.append(("preferiti",))
        return [{"piattaforma": p, "canale": c, "link": libreria.link_canale(p, c), "in_diretta": False, "diretta": None} for p, c in self.preferiti]

    def streamer_aggiungi_preferito(self, p, c):
        if self.errore_pref:
            raise self.errore_pref
        self.preferiti.append((p, c))
        return "ok"

    def streamer_togli_preferito(self, p, c):
        self.preferiti.remove((p, c))

    def streamer_guarda(self, p, c):
        return {"piattaforma": p, "canale": c, "pagina": self.pagina_guarda or f"{PANNELLO}/hub/guarda/{p}/{c}", "apri": libreria.link_canale(p, c)}


class Orologio:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


@pytest.fixture
def amb(tmp_path, qtbot, monkeypatch):
    servizio = FalsoStreamer()
    imp = Impostazioni(tmp_path, None)
    imp.imposta_servizio(PANNELLO)
    imp.salva_codice("dsk_prova")
    programma = Programma(imp, lambda base, codice: servizio)
    programma._scarica_anteprima = lambda url: b""
    ctx = Contesto(programma, EsecutoreSincrono())
    browser = []
    monkeypatch.setattr(libreria.webbrowser, "open", lambda url: browser.append(url) or True)
    toast = SimpleNamespace(mostrati=[], mostra=lambda *a, **k: toast.mostrati.append((a, k)) or True)
    finestra = FinestraPrincipale(ctx, con_tray=False, ascolta=False, tasti=SimpleNamespace(registra=lambda *a: True, libera=lambda n: None, libera_tutti=lambda: None), toast=toast)
    qtbot.addWidget(finestra)
    finestra.show()
    pagina = finestra.pagine["streamer"]
    pagina.limite_ricerca = libreria.LimiteRicerca(ora=Orologio())
    aperti = []
    pagina.lettore.apri = lambda url, titolo: aperti.append((url, titolo)) or "webview"
    return SimpleNamespace(servizio=servizio, ctx=ctx, f=finestra, p=pagina, browser=browser, toast=toast, aperti=aperti, imp=imp, programma=programma)


def _schede(pagina):
    return [pagina.elenco.itemWidget(pagina.elenco.item(i)) for i in range(pagina.elenco.count())]


def _canali(pagina):
    return [s.dati["canale"] for s in _schede(pagina)]


# ------------------------------------------------------------ elenco e sezioni
def test_la_pagina_c_e_si_apre_con_iyokai_e_popolari(amb):
    assert "streamer" in PAGINE
    amb.f.vai("streamer")
    assert amb.f.corpo.currentWidget() is amb.p
    assert _canali(amb.p) == ["uno"]  # prima la sezione iYokai
    amb.p.viste.setCurrentIndex(1)
    assert _canali(amb.p) == ["due", "tre"]
    assert amb.p.btn_altre.isVisibleTo(amb.p)
    assert [r[0] for r in amb.servizio.richieste].count("elenco") == 1


def test_la_scheda_mostra_titolo_categoria_spettatori_da_quanto_e_i_due_bottoni(amb):
    amb.f.vai("streamer")
    scheda = _schede(amb.p)[0]
    assert scheda.titolo.text() == "Titolo di uno" and "Giochi" in scheda.meta.text()
    assert "1234" in scheda.meta.text() and "1 h 35 min" in scheda.meta.text()
    assert scheda.btn_guarda.text() == "Guarda" and scheda.btn_apri.text() == "Apri su Twitch"
    amb.p.sito.setCurrentIndex(1)
    kick = _schede(amb.p)
    assert _canali(amb.p) == []  # Kick non ha sezione iYokai in questo mondo
    amb.p.viste.setCurrentIndex(1)
    assert _schede(amb.p)[0].btn_apri.text() == "Apri su Kick" and ("elenco", "kick", "", 1) in amb.servizio.richieste
    assert kick == []


def test_le_categorie_filtrano_i_popolari(amb):
    amb.f.vai("streamer")
    assert [amb.p.categorie.itemText(i) for i in range(amb.p.categorie.count())][1:] == ["Giochi", "Musica"]
    amb.p.categorie.setCurrentIndex(2)
    amb.p.categorie.activated.emit(2)
    assert ("elenco", "twitch", "9", 1) in amb.servizio.richieste and amb.p.vista == "popolari"


def test_carica_altre_aggiunge_la_pagina_dopo(amb):
    amb.f.vai("streamer")
    amb.p.viste.setCurrentIndex(1)
    amb.p.btn_altre.click()
    assert _canali(amb.p) == ["due", "tre", "pag2"] and not amb.p.btn_altre.isVisibleTo(amb.p)


def test_una_voce_storta_del_servizio_non_rompe_la_pagina(amb):
    amb.servizio.dati["twitch"]["iyokai"] = [{"titolo": "senza canale"}, _diretta("twitch", "buono")]
    amb.f.vai("streamer")
    assert _canali(amb.p) == ["buono"]


def test_un_errore_della_piattaforma_si_dice_nella_lingua(amb):
    def giu(*a, **k):
        raise ErroreServizio("piattaforma_non_disponibile", 503)

    amb.servizio.streamer = giu
    amb.f.vai("streamer")
    assert "non risponde" in amb.p.esito.text() and not amb.p.esito.text().startswith("err_")


# ------------------------------------------------------------ ricerca con attesa
def test_la_ricerca_aspetta_due_secondi_tra_una_e_l_altra(amb, qtbot):
    amb.f.vai("streamer")
    orologio = amb.p.limite_ricerca._ora
    amb.p.testo_ricerca.setText("primo")
    amb.p.cerca()
    assert amb.p.vista == "ricerca" and _canali(amb.p) == ["trovato"]
    orologio.t += 1.95  # sono passati 1,95 secondi: ne mancano 0,05
    amb.p.testo_ricerca.setText("secondo")
    amb.p.cerca()  # troppo presto: non parte, aspetta
    assert [r for r in amb.servizio.richieste if r[0] == "cerca"] == [("cerca", "primo")]
    assert amb.p.timer_ricerca.isActive() and "2 secondi" in amb.p.esito.text()
    orologio.t += 0.1  # il tempo passa: allo scatto del timer la ricerca parte
    qtbot.waitUntil(lambda: [r for r in amb.servizio.richieste if r[0] == "cerca"] == [("cerca", "primo"), ("cerca", "secondo")], timeout=3000)


def test_ricerca_corta_si_rifiuta_senza_chiamare_il_servizio(amb):
    amb.f.vai("streamer")
    amb.p.testo_ricerca.setText("ab")
    amb.p.cerca()
    assert not [r for r in amb.servizio.richieste if r[0] == "cerca"] and "da 3 a 50" in amb.p.esito.text()


# ------------------------------------------------------------ preferiti
def test_la_stella_aggiunge_e_toglie_un_preferito(amb):
    amb.f.vai("streamer")
    scheda = _schede(amb.p)[0]
    scheda.stella.click()
    assert amb.servizio.preferiti == [("twitch", "uno")] and _schede(amb.p)[0].stella.isChecked()
    amb.p.viste.setCurrentIndex(2)
    assert _canali(amb.p) == ["uno"] and "Non in diretta" in _schede(amb.p)[0].meta.text()
    assert _schede(amb.p)[0].btn_guarda.isEnabled() and _schede(amb.p)[0].btn_apri.text() == "Apri su Twitch"
    _schede(amb.p)[0].stella.click()
    assert amb.servizio.preferiti == [] and amb.p.elenco.count() == 0


def test_con_50_preferiti_la_stella_torna_spenta_e_lo_dice(amb):
    amb.servizio.errore_pref = ErroreServizio("preferiti_pieni", 409)
    amb.f.vai("streamer")
    _schede(amb.p)[0].stella.click()
    assert "50 preferiti" in amb.p.esito.text() and not _schede(amb.p)[0].stella.isChecked()


# ------------------------------------------------------------ il lettore
def test_guarda_apre_la_pagina_https_del_pannello(amb):
    amb.f.vai("streamer")
    _schede(amb.p)[0].btn_guarda.click()
    url, titolo = amb.aperti[0]
    assert url == f"{PANNELLO}/hub/guarda/twitch/uno" and url.startswith("https://") and "uno" in titolo


def test_una_pagina_non_del_pannello_non_si_apre(amb):
    amb.p.lettore = Lettore(amb.ctx, crea_vista=lambda url, g: pytest.fail("il lettore non deve partire"))
    for storta in ("file:///C:/pagina.html", "https://player.twitch.tv/?channel=uno&parent=localhost", "http://p.example/hub/guarda/twitch/uno"):
        amb.servizio.pagina_guarda = storta
        amb.p.esito.setText("")
        amb.p.guarda("twitch", "uno")
        assert "non è valido" in amb.p.esito.text()
    assert amb.browser == []


def test_senza_qtwebview_la_pagina_si_apre_nel_browser(amb):
    amb.p.lettore = Lettore(amb.ctx, crea_vista=lambda url, genitore: None)
    amb.f.vai("streamer")
    amb.p.guarda("kick", "kappa")
    assert amb.browser == [f"{PANNELLO}/hub/guarda/kick/kappa"] and "browser" in amb.f.statusBar().currentMessage()


def test_con_il_lettore_c_e_solo_il_lettore(amb, qtbot):
    vista = QWidget()
    lettore = Lettore(amb.ctx, crea_vista=lambda url, genitore: vista)
    qtbot.addWidget(lettore)
    assert lettore.apri(f"{PANNELLO}/hub/griglia?c=twitch%3Auno", "Titolo") == "webview"
    assert lettore.layout().count() == 1 and lettore.layout().itemAt(0).widget() is vista
    assert lettore.minimumWidth() >= 400 and lettore.minimumHeight() >= 300 and amb.browser == []
    lettore.close()
    assert lettore.vista is None


def test_il_lettore_rifiuta_un_indirizzo_che_non_e_del_pannello(amb, qtbot):
    lettore = Lettore(amb.ctx, crea_vista=lambda url, genitore: pytest.fail("non deve partire"))
    qtbot.addWidget(lettore)
    for storto in ("file:///x.html", "https://evil.example/hub/guarda/twitch/uno", "https://p.example/admin"):
        with pytest.raises(ErroreServizio):
            lettore.apri(storto, "x")


def test_apri_su_apre_solo_il_sito_della_piattaforma(amb):
    amb.f.vai("streamer")
    _schede(amb.p)[0].btn_apri.click()
    assert amb.browser == ["https://www.twitch.tv/uno"]
    amb.p.viste.setCurrentIndex(1)
    amb.servizio.dati["twitch"]["dirette"][0]["link"] = "https://evil.example/uno"
    amb.p._carica_elenco()
    amb.p.viste.setCurrentIndex(1)
    _schede(amb.p)[0].btn_apri.click()  # link del servizio non valido: si usa quello costruito qui
    assert amb.browser[-1] == "https://www.twitch.tv/due"


# ------------------------------------------------------------ griglia
def test_la_griglia_ha_al_massimo_6_canali(amb):
    amb.servizio.dati["twitch"]["iyokai"] = [_diretta("twitch", f"c{i}") for i in range(8)]
    amb.f.vai("streamer")
    for i in range(6):
        _schede(amb.p)[i].griglia.click()
    assert len(amb.p.griglia_scelta) == 6 and "Griglia (6)" in amb.p.btn_griglia.text()
    _schede(amb.p)[6].griglia.click()
    assert len(amb.p.griglia_scelta) == 6 and "al massimo 6" in amb.p.esito.text() and not _schede(amb.p)[6].griglia.isChecked()
    amb.p.btn_griglia.click()
    url, _t = amb.aperti[0]
    assert url.startswith(f"{PANNELLO}/hub/griglia?") and url.count("c=") == 6 and "c6" not in url


def test_griglia_vuota_non_apre_niente(amb):
    amb.f.vai("streamer")
    amb.p.btn_griglia.click()
    assert amb.aperti == [] and "almeno un canale" in amb.p.esito.text()


# ------------------------------------------------------------ anteprima
def test_l_anteprima_si_mette_nella_scheda(amb):
    immagine = QImage(40, 20, QImage.Format.Format_RGB32)
    immagine.fill(QColor("#C24A3A"))
    dati, buf = QByteArray(), None
    buf = QBuffer(dati)
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    immagine.save(buf, "PNG")
    chiamate = []
    amb.programma._scarica_anteprima = lambda url: chiamate.append(url) or bytes(dati)
    amb.f.vai("streamer")
    scheda = _schede(amb.p)[0]
    assert chiamate == [ANTEPRIMA] and not scheda.anteprima.pixmap().isNull()


# ------------------------------------------------------------ avvisi «streamer»
EVENTO = {"id": 9, "tipo": "streamer", "autore": None, "canale": None, "testo": "uno è in diretta su Twitch · Giochi: https://www.twitch.tv/uno", "quando": "2026-12-06T10:00:00", "link": None}


def test_l_avviso_streamer_ha_titolo_filtro_e_notifica_con_guarda_e_apri_su(amb):
    amb.ctx.cambia_lingua("it")
    assert amb.ctx.titolo_avviso(EVENTO) == "uno è in diretta"
    filtro = amb.f.pagine["avvisi"].filtro
    assert any("streamer" in (filtro.itemData(n) or "") for n in range(filtro.count()))
    amb.f.nuovo_avviso(EVENTO)
    (args, kwargs) = amb.toast.mostrati[0]
    assert args[0] == "uno è in diretta" and args[3] == "Guarda" and args[4] == "Segna letto"
    assert kwargs["extra"] == [("Apri su Twitch", "apri_sito")]
    assert not amb.f.pagine["avvisi"].non_letti() == []  # è tra gli avvisi non letti


def test_il_clic_sul_toast_guarda_apre_il_lettore_e_apri_su_il_sito(amb):
    amb.f.nuovo_avviso(EVENTO)
    amb.f._azione_toast("apri", 9)
    assert amb.f.corpo.currentWidget() is amb.p and amb.aperti[0][0] == f"{PANNELLO}/hub/guarda/twitch/uno"
    amb.f._azione_toast("apri_sito", 9)
    assert amb.browser == ["https://www.twitch.tv/uno"] and 9 in amb.imp.letti()


def test_dalla_pagina_avvisi_una_diretta_si_guarda(amb):
    amb.f.nuovo_avviso(EVENTO)
    assert amb.f.pagine["avvisi"].apri_avviso(EVENTO) is True
    assert amb.aperti and amb.aperti[0][0].endswith("/hub/guarda/twitch/uno")


def test_senza_notifiche_native_la_diretta_passa_dalla_barra(amb):
    amb.toast.mostra = lambda *a, **k: False
    amb.f.tray = SimpleNamespace(showMessage=lambda *a: amb.browser.append(("barra", a[0])))
    try:
        amb.f.nuovo_avviso(EVENTO)
    finally:
        amb.f.tray = None
    assert ("barra", "uno è in diretta") in amb.browser


# ------------------------------------------------------------ lingue
@pytest.mark.parametrize("lingua", LINGUE)
def test_la_pagina_non_mostra_chiavi_in_nessuna_lingua(amb, lingua):
    amb.ctx.cambia_lingua(lingua)
    amb.servizio.preferiti.append(("kick", "kappa"))
    amb.f.vai("streamer")
    amb.p.testo_ricerca.setText("uno")
    amb.p.cerca()
    visti = [amb.f.navigazione.item(i).text() for i in range(len(PAGINE))]
    for scheda in _schede(amb.p):
        visti += [scheda.btn_guarda.text(), scheda.btn_apri.text(), scheda.griglia.text(), scheda.meta.text(), scheda.stella.toolTip()]
    visti += [amb.p.viste.tabText(i) for i in range(4)] + [amb.p.btn_cerca.text(), amb.p.btn_aggiorna.text(), amb.p.btn_griglia.text(), amb.p.testo_ricerca.placeholderText(), amb.p.esito.text()]
    assert not [v for v in visti if v.startswith(("str_", "nav_", "toast_", "err_", "avviso_", "tipo_"))], (lingua, visti)
    assert isinstance(_schede(amb.p)[0], SchedaDiretta)
