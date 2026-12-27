"""
tests/test_desktop_gui_finestra.py
==================================
Blocco DK1 (#108): la finestra di iYokai Desktop (PySide6, QT_QPA_PLATFORM=offscreen) con un servizio finto: pagine che
si aprono nelle 10 lingue, collegamento con codice breve, riepilogo, avvisi, editor dello stato, strumenti, dispositivi,
impostazioni salvate, notifiche, istanza unica, ascolto. Senza PySide6 il file si salta (non è nei requisiti del bot).
"""

import os
import sys
from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pytestqt")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from desktop.iyokai_desktop import cli, nativo, notifiche, registro, tasti  # noqa: E402
from desktop.iyokai_desktop.gui import windows  # noqa: E402
from desktop.iyokai_desktop.gui.ascolto import AscoltoAvvisi  # noqa: E402
from desktop.iyokai_desktop.gui.contesto import Contesto  # noqa: E402
from desktop.iyokai_desktop.gui.esecutore import Esecutore, EsecutoreSincrono  # noqa: E402
from desktop.iyokai_desktop.gui.finestra import PAGINE, FinestraPrincipale  # noqa: E402
from desktop.iyokai_desktop.gui.istanza import IstanzaUnica  # noqa: E402
from desktop.iyokai_desktop.gui.tray import Tray, icona  # noqa: E402
from desktop.iyokai_desktop.impostazioni import LINGUE, Impostazioni  # noqa: E402
from desktop.iyokai_desktop.libreria import Programma  # noqa: E402
from desktop.iyokai_desktop.servizio import ErroreServizio  # noqa: E402

LINK = "https://discord.com/channels/1/2/3"


class Mondo:
    """Ciò che il servizio finto sa e ricorda."""

    def __init__(self):
        self.eventi = [
            {"id": 3, "tipo": "menzione", "autore": "Ann", "canale": "generale", "testo": "ciao a tutti", "quando": "2026-10-28T10:00:00", "link": LINK},
            {"id": 2, "tipo": "promemoria", "autore": None, "canale": None, "testo": "bere", "quando": "2026-10-28T09:00:00", "link": None},
        ]
        self.riepilogo_intero = 0
        self.dispositivi = [{"id": 1, "nome": "Altro PC", "ambiti": ["base"], "questo": False}, {"id": 2, "nome": "Questo", "ambiti": ["base"], "questo": True}]
        self.revocati = []
        self.errore_ritiro = None
        self.avviso_ritiro = False
        self.tradotti = []
        self.risposte = [{"nome": "saluto", "testo": "Ciao, come stai?"}, {"nome": "grazie", "testo": "Grazie mille!"}]


class Falso:
    def __init__(self, mondo, base, codice):
        self.m, self.base, self.codice = mondo, base, codice

    def accoppia(self, impronta, nome):
        return {"id": "abc", "codice": "ABC-DEF", "scade_tra": 300}

    def invia_impronta(self, impronta):  # D183: dopo il collegamento il programma manda l'impronta del PC
        self.m.impronte = getattr(self.m, "impronte", []) + [impronta]

    def ritira_accoppiamento(self, id_, attesa=0):
        if self.m.errore_ritiro:
            raise self.m.errore_ritiro
        if self.m.avviso_ritiro:  # D179: il tetto è pieno, poi la persona toglie un dispositivo e il codice vale
            self.m.avviso_ritiro = False
            return {"stato": "in_attesa", "avviso": "troppi_dispositivi", "piattaforma": "windows"}
        return {"stato": "collegato", "nome": "PC di prova"}

    def riepilogo(self, etag=None):
        if etag == '"e1"':
            return None, etag
        self.m.riepilogo_intero += 1
        return {"api": 2, "avvisi": True, "ultimo_evento": 3, "dispositivi": 2, "server": [{"nome": "Casa", "staff": True}, {"nome": "Bar", "staff": False}]}, '"e1"'

    def eventi(self, dopo=0, tipo=None, attesa=0, limite=50):
        return [e for e in self.m.eventi if e["id"] > dopo]

    def dispositivi(self):
        return list(self.m.dispositivi)

    def revoca_dispositivo(self, numero):
        self.m.revocati.append(numero)
        self.m.dispositivi = [d for d in self.m.dispositivi if d["id"] != numero]

    def risposte(self):
        return self.m.risposte

    def traduci(self, testo, lingua):
        self.m.tradotti.append((testo, lingua))
        return f"[{lingua}] {testo}"

    def io(self):
        return {}


class AppuntiFinti:
    def __init__(self):
        self.valore = ""

    def testo(self):
        return self.valore

    def imposta(self, testo):
        self.valore = testo


class TastiFinti:
    def __init__(self):
        self.registrati = {}

    def registra(self, nome, testo, azione):
        self.registrati[nome] = (testo, azione)
        return True

    def libera(self, nome):
        self.registrati.pop(nome, None)

    def libera_tutti(self):
        self.registrati.clear()


class ToastFinto:
    def __init__(self, ok=True):
        self.ok, self.mostrati = ok, []

    def mostra(self, titolo, testo, numero, apri, letto, extra=()):
        self.mostrati.append((titolo, testo, numero, apri, letto) + ((list(extra),) if extra else ()))
        return self.ok


class ClienteFinto:
    def __init__(self, app_id):
        self.attivita = []

    def connetti(self):
        pass

    def imposta_attivita(self, a):
        self.attivita.append(a)


@pytest.fixture
def amb(tmp_path, qtbot):
    """Una finestra collegata, con servizio, appunti, tasti e notifiche finti, e il lavoro eseguito subito."""
    mondo = Mondo()
    imp = Impostazioni(tmp_path, None)
    imp.imposta_servizio("https://p.example")
    imp.salva_codice("dsk_prova")
    clienti = []
    programma = Programma(imp, lambda base, codice: Falso(mondo, base, codice), lambda app_id: clienti.append(ClienteFinto(app_id)) or clienti[-1])
    ctx = Contesto(programma, EsecutoreSincrono(), AppuntiFinti())
    tasti, toast = TastiFinti(), ToastFinto()
    finestra = FinestraPrincipale(ctx, con_tray=False, ascolta=False, tasti=tasti, toast=toast)
    qtbot.addWidget(finestra)
    finestra.show()
    return SimpleNamespace(mondo=mondo, imp=imp, ctx=ctx, f=finestra, tasti=tasti, toast=toast, clienti=clienti, programma=programma, tmp=tmp_path)


def _scollegata(amb, qtbot):
    amb.imp.dimentica_codice()
    amb.f.aggiorna_collegamento()


# ------------------------------------------------------------ pagine e lingue
def test_ogni_pagina_si_apre(amb):
    for nome in PAGINE:
        amb.f.vai(nome)
        assert amb.f.corpo.currentWidget() is amb.f.pagine[nome] and amb.f.corpo.currentWidget().isVisible()
    assert amb.f.radice.currentIndex() == 1  # collegata: pagine, non collegamento


@pytest.mark.parametrize("lingua", LINGUE)
def test_la_finestra_cambia_lingua_senza_chiavi_a_vista(amb, lingua):
    amb.ctx.cambia_lingua(lingua)
    assert amb.imp.lingua() == lingua and amb.f.windowTitle() == "iYokai Desktop"
    voci = [amb.f.navigazione.item(i).text() for i in range(len(PAGINE))]
    assert not any(v.startswith("nav_") for v in voci) and len(set(voci)) == len(PAGINE)
    for nome in PAGINE:
        for w in amb.f.pagine[nome].findChildren(object):
            testo = getattr(w, "text", None)
            if callable(testo) and not isinstance(w, QApplication):
                try:
                    valore = testo()
                except TypeError:
                    continue
                assert not (isinstance(valore, str) and valore.startswith(("imp_", "stato_", "avvisi_", "home_", "disp_", "strumenti_", "coll_"))), (lingua, nome, valore)


def test_il_tema_scelto_cambia_il_foglio_di_stile(amb, qtbot):
    from desktop.iyokai_desktop.gui.app import applica_tema
    from desktop.iyokai_desktop.gui.tema import CHIARO, SCURO

    app = QApplication.instance()
    amb.ctx.cambia_tema("chiaro")
    applica_tema(app, amb.ctx)
    assert CHIARO["fondo"] in app.styleSheet() and SCURO["fondo"] not in app.styleSheet()
    amb.ctx.cambia_tema("scuro")
    applica_tema(app, amb.ctx)
    assert SCURO["fondo"] in app.styleSheet()
    assert "#ffffff" not in app.styleSheet().lower()  # mai bianco puro
    app.setStyleSheet("")


# ------------------------------------------------------------ collegamento
def test_senza_codice_si_apre_il_collegamento_e_il_codice_breve_si_vede(amb, qtbot):
    _scollegata(amb, qtbot)
    pagina = amb.f.collegamento
    assert amb.f.radice.currentWidget() is pagina and pagina.servizio.text() == "https://p.example"
    pagina.nome.setText("Il mio PC")
    mostrati = []
    pagina._codice_pronto.connect(lambda codice, secondi: mostrati.append((codice, secondi)))
    with qtbot.waitSignal(pagina.collegato) as segnale:
        pagina.collega()
    assert mostrati == [("ABC-DEF", 300)] and segnale.args == ["PC di prova"]
    assert amb.imp.codice().startswith("dsk_")  # il codice lungo l'ha fatto il programma
    assert amb.f.radice.currentIndex() == 1  # ora le pagine


def test_con_due_pc_gia_collegati_la_pagina_dice_come_toglierne_uno(amb, qtbot):
    _scollegata(amb, qtbot)
    amb.mondo.avviso_ritiro = True
    pagina = amb.f.collegamento
    avvisi = []
    pagina._avviso_pronto.connect(avvisi.append)
    with qtbot.waitSignal(pagina.collegato):
        pagina.collega()
    assert avvisi == ["troppi_dispositivi"] and pagina.esito.text() == ""  # a collegamento riuscito l'avviso non resta
    pagina._mostra_avviso("troppi_dispositivi")
    assert pagina.esito.text() == amb.ctx.t("coll_troppi")


def test_collegamento_con_indirizzo_non_sicuro_dice_perche(amb, qtbot):
    _scollegata(amb, qtbot)
    pagina = amb.f.collegamento
    pagina.servizio.setText("http://p.example")
    pagina.collega()
    assert pagina.esito.text() == amb.ctx.t("err_indirizzo_non_sicuro") and amb.imp.codice() is None


def test_collegamento_scaduto_mostra_l_errore_e_si_puo_riprovare(amb, qtbot):
    _scollegata(amb, qtbot)
    amb.mondo.errore_ritiro = ErroreServizio("accoppiamento_scaduto", 410)
    pagina = amb.f.collegamento
    pagina.collega()
    assert pagina.esito.text() == amb.ctx.t("err_accoppiamento_scaduto")
    assert pagina.bottone.isEnabled() and not pagina.annulla.isVisible() and amb.imp.codice() is None


def test_annullare_il_collegamento_non_mostra_errori(amb, qtbot):
    _scollegata(amb, qtbot)
    amb.mondo.errore_ritiro = ErroreServizio("annullato")
    amb.f.collegamento.collega()
    assert amb.f.collegamento.esito.text() == ""


# ------------------------------------------------------------ home
def test_home_mostra_il_riepilogo_e_usa_l_etag(amb):
    home = amb.f.pagine["home"]
    amb.f.vai("home")
    assert [home.server.item(i).text().split("  ")[0] for i in range(home.server.count())] == ["Casa", "Bar"]
    assert "Casa" in home.server.item(0).text() and amb.ctx.t("home_staff") in home.server.item(0).text()
    assert amb.mondo.riepilogo_intero == 1
    home.mostra()
    home.mostra()
    assert amb.mondo.riepilogo_intero == 1  # le altre volte il servizio ha detto «invariato»
    assert home.riga.text().startswith(amb.ctx.t("home_riga", server=2, staff=1, dispositivi=2, non_letti=2, avvisi=amb.ctx.t("si")))


def test_un_codice_non_valido_riporta_al_collegamento(amb, monkeypatch):
    monkeypatch.setattr(Falso, "riepilogo", lambda self, etag=None: (_ for _ in ()).throw(ErroreServizio("token_non_valido", 401)))
    amb.f.pagine["home"]._in_corso = False
    amb.f.pagine["home"].mostra()
    assert amb.f.radice.currentIndex() == 0 and amb.imp.codice() is None  # il codice morto è stato tolto dal PC
    assert amb.f.statusBar().currentMessage() == amb.ctx.t("err_token_non_valido")


# ------------------------------------------------------------ avvisi
def test_avvisi_elenco_filtro_e_non_letti(amb):
    p = amb.f.pagine["avvisi"]
    amb.f.vai("avvisi")
    assert p.elenco.count() == 2 and p.elenco.item(0).text().startswith("2026-10-28 10:00  Ann ti ha menzionato in #generale")
    assert amb.ctx.non_letti == 2
    p.filtro.setCurrentIndex(p.filtro.findData("promemoria"))
    assert p.elenco.count() == 1 and "bere" in p.elenco.item(0).text()
    p.filtro.setCurrentIndex(0)
    assert p.elenco.count() == 2


def test_segna_letto_si_ricorda_e_aggiorna_il_numero(amb):
    p = amb.f.pagine["avvisi"]
    p.elenco.setCurrentRow(0)
    p.segna_selezionato()
    assert amb.imp.letti() == {3} and amb.ctx.non_letti == 1
    assert not p.elenco.item(0).font().bold() and p.elenco.item(1).font().bold()
    p.segna_tutti()
    assert amb.imp.letti() == {2, 3} and amb.ctx.non_letti == 0
    # al riavvio gli stessi avvisi risultano già letti
    nuova = Impostazioni(amb.tmp, None)
    assert nuova.letti() == {2, 3}


def test_apri_messaggio_apre_solo_link_di_discord(amb, monkeypatch):
    aperti = []
    monkeypatch.setattr(notifiche.webbrowser, "open", lambda link: aperti.append(link) or True)
    p = amb.f.pagine["avvisi"]
    p.elenco.setCurrentRow(0)
    p.apri_selezionato()
    assert aperti == [LINK] and 3 in amb.imp.letti()
    p.elenco.setCurrentRow(1)  # senza link
    p.apri_selezionato()
    assert aperti == [LINK] and 2 not in amb.imp.letti()
    assert amb.f.statusBar().currentMessage() == amb.ctx.t("avvisi_senza_link")
    assert not p.apri_avviso({"id": 9, "link": "https://example.com/phishing"}) and aperti == [LINK]


def test_un_avviso_nuovo_arriva_in_cima_e_notifica(amb):
    nuovo = {"id": 4, "tipo": "risposta", "autore": "Bea", "canale": "off", "testo": "ok", "quando": "2026-10-28T11:00:00", "link": LINK}
    amb.ctx.nuovo_avviso.emit(nuovo)
    p = amb.f.pagine["avvisi"]
    assert p.elenco.count() == 3 and "Bea ti ha risposto in #off" in p.elenco.item(0).text()
    assert amb.toast.mostrati == [("Bea ti ha risposto in #off", "ok", 4, "Apri", "Segna letto")]
    amb.ctx.nuovo_avviso.emit(nuovo)  # lo stesso avviso due volte: una riga sola
    assert p.elenco.count() == 3


def test_non_disturbare_tiene_l_avviso_nell_elenco_ma_niente_notifica(amb):
    amb.ctx.imposta_non_disturbare(True)
    amb.ctx.nuovo_avviso.emit({"id": 4, "tipo": "menzione", "autore": "Bea", "canale": "off", "testo": "ok", "quando": "2026-10-28T11:00:00", "link": None})
    assert amb.toast.mostrati == [] and amb.f.pagine["avvisi"].elenco.count() == 3 and amb.ctx.non_letti == 3
    assert amb.imp.flag("non_disturbare")


def test_bottoni_della_notifica_apri_e_segna_letto(amb, monkeypatch):
    aperti = []
    monkeypatch.setattr(notifiche.webbrowser, "open", lambda link: aperti.append(link) or True)
    amb.f._azione_toast("letto", 2)
    assert amb.imp.letti() == {2}
    amb.f._azione_toast("apri", 3)
    assert aperti == [LINK] and 3 in amb.imp.letti()
    amb.f._azione_toast("corpo", 99)  # clic sul testo: apre la finestra sugli avvisi
    assert amb.f.corpo.currentWidget() is amb.f.pagine["avvisi"]


def test_se_la_notifica_nativa_non_c_e_si_usa_la_barra(amb, qtbot):
    amb.f.toast = ToastFinto(ok=False)
    messaggi = []
    amb.f.tray = SimpleNamespace(showMessage=lambda *a: messaggi.append(a))
    try:
        amb.f.notifica({"id": 7, "tipo": "assistenza", "testo": "aiuto"})
    finally:
        amb.f.tray = None
    assert messaggi[0][0] == "Assistenza iYokai" and messaggi[0][1] == "aiuto"


# ------------------------------------------------------------ stato
def test_anteprima_e_blocco_dei_dati_storti(amb):
    p = amb.f.pagine["stato"]
    assert not p.applica.isEnabled() and p.a_errore.text() == amb.ctx.t("err_attivita_vuota")
    p.campi["details"].setText("Gioco")
    p.campi["state"].setText("In partita")
    assert p.applica.isEnabled() and p.salva.isEnabled() and p.a_riga1.text() == "Gioco" and p.a_riga2.text() == "In partita" and not p.a_errore.text()
    p.campi["details"].setText("G")  # troppo corto per Discord
    assert not p.applica.isEnabled() and amb.ctx.t("err_testo_lunghezza") in p.a_errore.text() and amb.ctx.t("stato_details") in p.a_errore.text()
    p.campi["details"].setText("Gioco")
    p.bottoni[0][0].setText("Sito")
    p.bottoni[0][1].setText("http://non-sicuro")
    assert not p.applica.isEnabled() and p.a_errore.text() == amb.ctx.t("err_bottone_non_valido")
    p.bottoni[0][1].setText("https://iyokai.example")
    assert p.applica.isEnabled() and p.a_bottoni.text() == "[ Sito ]"


def test_timer_nel_modulo(amb):
    p = amb.f.pagine["stato"]
    p.campi["details"].setText("Gioco")
    assert "timer" not in p.leggi_campi()
    p.timer.setCurrentIndex(1)
    assert p.leggi_campi()["timer"] == "avvio"
    p.timer.setCurrentIndex(2)
    p.minuti.setValue(5)
    assert p.leggi_campi()["timer"] == "300"


def test_applica_manda_lo_stato_a_discord_e_ferma_lo_toglie(amb):
    p = amb.f.pagine["stato"]
    amb.imp.imposta_app_id("123456789012345678")
    p.campi["details"].setText("Gioco")
    p.applica_stato()
    assert amb.clienti[-1].attivita == [{"details": "Gioco"}] and p.esito.text() == amb.ctx.t("stato_applicato")
    p.ferma_stato()
    assert amb.clienti[-1].attivita[-1] is None


def test_senza_app_id_l_errore_e_chiaro(amb):
    p = amb.f.pagine["stato"]
    p.campi["details"].setText("Gioco")
    p.applica_stato()
    assert p.esito.text() == amb.ctx.t("err_nessun_app_id")


def test_profili_salva_carica_elimina(amb):
    p = amb.f.pagine["stato"]
    p.campi["details"].setText("Gioco")
    p.campi["state"].setText("Livello 3")
    p.bottoni[0][0].setText("Sito")
    p.bottoni[0][1].setText("https://iyokai.example")
    p.timer.setCurrentIndex(1)
    p.nome_profilo.setText("gioco")
    p.salva_profilo()
    assert amb.programma.archivio.nomi() == ["gioco"] and p.profili.count() == 1 and p.esito.text() == amb.ctx.t("stato_salvato")
    p.metti_campi({})
    assert p.campi["details"].text() == "" and p.timer.currentIndex() == 0
    p.profili.setCurrentRow(-1)
    p.profili.setCurrentRow(0)
    assert p.campi["details"].text() == "Gioco" and p.bottoni[0][1].text() == "https://iyokai.example" and p.timer.currentIndex() == 1
    p.elimina_profilo()
    assert amb.programma.archivio.nomi() == [] and p.profili.count() == 0


def test_profilo_con_nome_storto_non_si_salva(amb):
    p = amb.f.pagine["stato"]
    p.campi["details"].setText("Gioco")
    p.nome_profilo.setText("no/slash")
    p.salva_profilo()
    assert amb.programma.archivio.nomi() == [] and p.esito.text() == amb.ctx.t("err_nome_profilo_non_valido")


def test_rotazione_chiede_due_profili_e_parte_con_i_spuntati(amb, monkeypatch):
    p = amb.f.pagine["stato"]
    for nome in ("uno", "due", "tre"):
        amb.programma.archivio.salva(nome, {"details": f"Stato {nome}"})
    p.mostra()
    p.profili.item(0).setCheckState(Qt.CheckState.Checked)
    p.avvia_la_rotazione()
    assert p.esito.text() == amb.ctx.t("err_servono_due_stati")
    p.profili.item(2).setCheckState(Qt.CheckState.Checked)
    chiamate = []
    monkeypatch.setattr(amb.programma, "rotazione", lambda nomi, ogni, fermati: chiamate.append((nomi, ogni, fermati.is_set())))
    p.ogni.setValue(45)
    p.avvia_la_rotazione()
    assert chiamate == [(["due", "uno"], 45, False)]  # i profili spuntati (primo e terzo dell'elenco in ordine alfabetico)
    assert p.ogni.minimum() == 20  # Discord non accetta cambi più rapidi


# ------------------------------------------------------------ strumenti
def test_traduzione_manda_la_lingua_corta_e_copia_negli_appunti(amb):
    p = amb.f.pagine["strumenti"]
    assert p.lingua.count() == 10 and {p.lingua.itemData(i) for i in range(10)} == {"it", "en", "de", "es", "fr", "ja", "ko", "ru", "uk", "zh"}
    p.imposta_lingua_di_arrivo("zh")
    p.originale.setPlainText("  ciao  ")
    p.traduci_testo()
    assert amb.mondo.tradotti == [("ciao", "zh")] and p.tradotto.toPlainText() == "[zh] ciao"
    p._copia_traduzione()
    assert amb.ctx.appunti.valore == "[zh] ciao"


def test_traduzione_senza_testo_non_chiama_il_servizio(amb):
    p = amb.f.pagine["strumenti"]
    p.traduci_testo()
    assert amb.mondo.tradotti == [] and p.esito.text() == amb.ctx.t("err_nessun_testo")


def test_risposte_pronte_ricerca_e_copia(amb):
    p = amb.f.pagine["strumenti"]
    amb.f.vai("strumenti")
    assert p.elenco.count() == 2
    p.cerca.setText("GRAZ")  # senza badare alle maiuscole, nel nome o nel testo
    assert p.elenco.count() == 1
    p.elenco.setCurrentRow(0)
    p.copia_selezionata()
    assert amb.ctx.appunti.valore == "Grazie mille!"
    p.cerca.setText("come stai")
    assert p.elenco.count() == 1 and p.elenco.item(0).text().startswith("saluto")


def test_tasto_rapido_traduci_usa_gli_appunti(amb):
    amb.ctx.appunti.valore = "buongiorno"
    amb.f.pagine["strumenti"].imposta_lingua_di_arrivo("ja")
    amb.f.traduci_appunti()
    assert amb.ctx.appunti.valore == "[ja] buongiorno"
    amb.ctx.appunti.valore = "  "
    amb.f.traduci_appunti()
    assert amb.f.statusBar().currentMessage() == amb.ctx.t("err_appunti_vuoti") and amb.mondo.tradotti == [("buongiorno", "ja")]


# ------------------------------------------------------------ dispositivi
def test_dispositivi_elenco_e_scollega_un_altro(amb):
    p = amb.f.pagine["dispositivi"]
    amb.f.vai("dispositivi")
    assert p.elenco.count() == 2 and amb.ctx.t("disp_questo_pc") in p.elenco.item(1).text()
    p.elenco.setCurrentRow(0)
    p.revoca_selezionato()
    assert amb.mondo.revocati == [1] and p.elenco.count() == 1 and amb.imp.codice()  # questo PC resta collegato


def test_scollegare_questo_pc_toglie_il_codice_e_riporta_al_collegamento(amb):
    p = amb.f.pagine["dispositivi"]
    amb.f.vai("dispositivi")
    p.scollega_questo()
    assert amb.mondo.revocati == [2] and amb.imp.codice() is None and amb.f.radice.currentIndex() == 0


def test_scollega_questo_pc_senza_elenco_caricato_revoca_comunque_sul_servizio(amb):
    p = amb.f.pagine["dispositivi"]
    p.elenco_dati = []  # la rete era giù quando si è aperta la pagina: l'elenco non c'è
    p.scollega_questo()
    assert amb.mondo.revocati == [2] and amb.imp.codice() is None and amb.f.radice.currentIndex() == 0


def test_scollega_questo_pc_con_servizio_che_non_risponde_tiene_il_codice(amb, monkeypatch):
    p = amb.f.pagine["dispositivi"]
    p.elenco_dati = []

    def giu(self):
        raise ErroreServizio("rete_non_raggiungibile")

    monkeypatch.setattr(Falso, "dispositivi", giu)
    p.scollega_questo()
    assert amb.imp.codice() and amb.mondo.revocati == []  # il dispositivo resterebbe valido sul servizio: si riprova


def test_scollega_questo_pc_con_codice_gia_revocato_toglie_solo_il_locale(amb, monkeypatch):
    p = amb.f.pagine["dispositivi"]
    p.elenco_dati = []

    def revocato(self):
        raise ErroreServizio("token_revocato", 401)

    monkeypatch.setattr(Falso, "dispositivi", revocato)
    p.scollega_questo()
    assert amb.imp.codice() is None


# ------------------------------------------------------------ impostazioni
def test_impostazioni_lingua_tema_non_disturbare_si_salvano(amb):
    p = amb.f.pagine["impostazioni"]
    p.lingua.setCurrentIndex(p.lingua.findData("ja"))
    p.lingua.activated.emit(p.lingua.currentIndex())
    assert amb.imp.lingua() == "ja" and amb.f.navigazione.item(0).text() == "ホーム"
    p.tema.setCurrentIndex(p.tema.findData("chiaro"))
    p.tema.activated.emit(p.tema.currentIndex())
    assert amb.imp.tema() == "chiaro"
    p.non_disturbare.setChecked(True)
    assert amb.imp.flag("non_disturbare")
    nuova = Impostazioni(amb.tmp, None)
    assert (nuova.lingua(), nuova.tema(), nuova.flag("non_disturbare")) == ("ja", "chiaro", True)


def test_l_avvio_con_windows_e_spento_e_non_si_accende_fuori_da_windows(amb):
    p = amb.f.pagine["impostazioni"]
    assert not amb.imp.flag("avvio_con_windows") and not p.avvio.isChecked()
    assert not windows.e_windows() and not p.avvio.isEnabled()  # su Linux e macOS il controllo è spento


def test_tasto_rapido_valido_si_salva_e_si_registra(amb):
    from PySide6.QtGui import QKeySequence

    p = amb.f.pagine["impostazioni"]
    amb.f.registra_tutti_i_tasti()
    assert set(amb.tasti.registrati) == {"apri", "traduci"}  # F10 e F11 solo a buffer acceso (CL3)
    p.tasti["traduci"].setKeySequence(QKeySequence("Ctrl+Alt+Y"))
    p.tasti["traduci"].editingFinished.emit()
    assert amb.imp.tasti()["traduci"] == "Ctrl+Alt+Y" and amb.tasti.registrati["traduci"][0] == "Ctrl+Alt+Y"


def test_tasto_senza_modificatore_si_rifiuta_e_torna_il_vecchio(amb):
    from PySide6.QtGui import QKeySequence

    p = amb.f.pagine["impostazioni"]
    p.tasti["traduci"].setKeySequence(QKeySequence("T"))
    p.tasti["traduci"].editingFinished.emit()
    assert amb.imp.tasti()["traduci"] == "Ctrl+Alt+T" and p.esito.text() == amb.ctx.t("imp_tasto_non_valido")
    assert p.tasti["traduci"].keySequence().toString() == "Ctrl+Alt+T"


def test_indirizzo_del_servizio_non_sicuro_non_si_salva(amb):
    p = amb.f.pagine["impostazioni"]
    p.servizio.setText("http://p.example")
    p._salva_collegamento()
    assert p.esito.text() == amb.ctx.t("err_indirizzo_non_sicuro") and amb.imp.leggi("servizio") == "https://p.example"
    p.servizio.setText("https://altro.example/")
    p.app_id.setText("123456789012345678")
    p._salva_collegamento()
    assert amb.imp.leggi("servizio") == "https://altro.example" and amb.imp.leggi("app_id") == "123456789012345678"


# ------------------------------------------------------------ barra delle notifiche
def test_tray_menu_numero_e_non_disturbare(amb):
    amb.ctx.imposta_non_letti(0)
    tray = Tray(amb.ctx)
    assert [a.text() for a in tray.menu.actions() if a.text()] == [amb.ctx.t("tray_apri"), amb.ctx.t("tray_non_disturbare"), amb.ctx.t("tray_esci")]
    assert tray.toolTip() == amb.ctx.t("tray_nessun_avviso")
    amb.ctx.imposta_non_letti(4)
    assert tray.toolTip() == amb.ctx.t("tray_non_letti", n=4) and not tray.icon().isNull()
    tray.azione_non_disturbare.setChecked(True)
    assert amb.imp.flag("non_disturbare") and amb.f.pagine["impostazioni"].non_disturbare.isChecked()
    amb.f.pagine["impostazioni"].non_disturbare.setChecked(False)
    assert not tray.azione_non_disturbare.isChecked() and not amb.imp.flag("non_disturbare")
    amb.ctx.cambia_lingua("de")
    assert tray.azione_esci.text() == "Beenden"


def test_l_icona_porta_il_numero():
    assert not icona(0).isNull() and icona(0).pixmap(64).toImage() != icona(5).pixmap(64).toImage()
    assert icona(12).pixmap(64).toImage() != icona(5).pixmap(64).toImage()  # «9+» oltre nove


def test_chiudere_la_finestra_con_la_barra_la_nasconde_senza_la_barra_esce(amb):
    amb.f.tray = SimpleNamespace(isVisible=lambda: True, hide=lambda: None)
    amb.f.close()
    assert not amb.f.isVisible()
    amb.f.showNormal()
    amb.f.tray = None
    amb.f.close()
    assert not amb.f.isVisible() and amb.f.timer_riepilogo.isActive() is False


def test_tasti_registrati_solo_quando_collegato(amb, qtbot):
    amb.f.aggiorna_collegamento()
    assert set(amb.tasti.registrati) == {"apri", "traduci"} and amb.f.timer_riepilogo.isActive()
    _scollegata(amb, qtbot)
    assert amb.tasti.registrati == {} and not amb.f.timer_riepilogo.isActive()


# ------------------------------------------------------------ Windows (senza Windows)
@pytest.mark.parametrize("testo,atteso", [
    ("Ctrl+Alt+T", (tasti.MOD_CONTROL | tasti.MOD_ALT, ord("T"))),
    ("ctrl+shift+f5", (tasti.MOD_CONTROL | tasti.MOD_SHIFT, 0x74)),
    ("Win+Space", (tasti.MOD_WIN, 0x20)),
    ("Alt+7", (tasti.MOD_ALT, ord("7"))),
    ("Meta+Alt+F24", (tasti.MOD_WIN | tasti.MOD_ALT, 0x87)),
])
def test_tasti_validi(testo, atteso):
    assert windows.analizza_tasto(testo) == atteso


@pytest.mark.parametrize("testo", ["T", "Shift+T", "Ctrl", "Ctrl+", "Ctrl+Alt+Tab", "Ctrl+Ctrl+T", "Ctrl+Foo+T", "", "Ctrl+Alt+F25", "Ctrl+Alt+è", "Ctrl+A+B"])
def test_tasti_che_rubano_la_digitazione_o_sono_storti_si_rifiutano(testo):
    with pytest.raises(Exception) as e:
        windows.analizza_tasto(testo)
    assert getattr(e.value, "codice", None) == "tasto_non_valido"


class User32Finto:
    def __init__(self, accetta=True):
        self.accetta, self.registrati, self.tolti = accetta, [], []

    def RegisterHotKey(self, hwnd, numero, mods, codice):  # noqa: N802 - nome di Windows
        self.registrati.append((hwnd, numero, mods, codice))
        return 1 if self.accetta else 0

    def UnregisterHotKey(self, hwnd, numero):  # noqa: N802
        self.tolti.append(numero)


def test_tasti_globali_usano_register_hot_key_e_si_liberano():
    api = User32Finto()
    t = windows.TastiGlobali(e_win=True, user32=api)
    chiamato = []
    assert t.registra("traduci", "Ctrl+Alt+T", lambda: chiamato.append(1))
    assert api.registrati == [(None, 1, tasti.MOD_CONTROL | tasti.MOD_ALT | tasti.MOD_NOREPEAT, ord("T"))]
    assert t.registra("traduci", "Ctrl+Alt+Y", lambda: None) and api.tolti == [1]  # lo stesso nome: prima libera il vecchio
    t.libera_tutti()
    assert api.tolti == [1, 2] and not t._ids


def test_tasto_occupato_da_un_altro_programma_ritorna_false():
    t = windows.TastiGlobali(e_win=True, user32=User32Finto(accetta=False))
    assert t.registra("apri", "Ctrl+Alt+I", lambda: None) is False and not t._ids
    assert windows.TastiGlobali(e_win=True, user32=User32Finto()).registra("apri", "T", lambda: None) is False  # non valido


def test_fuori_da_windows_i_tasti_non_si_registrano():
    api = User32Finto()
    assert windows.TastiGlobali(e_win=False, user32=api).registra("apri", "Ctrl+Alt+I", lambda: None) is False and api.registrati == []


class RegistroFinto:
    HKEY_CURRENT_USER, KEY_QUERY_VALUE, KEY_SET_VALUE, REG_SZ = "HKCU", 1, 2, 1

    def __init__(self):
        self.valori, self.nata = {}, False  # su un utente di Windows appena creato la chiave non c'è

    class _Chiave:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def OpenKey(self, radice, percorso, riservato, accesso):  # noqa: N802
        assert radice == "HKCU" and percorso == registro.CHIAVE_RUN  # solo l'utente, mai la macchina
        if not self.nata:
            raise FileNotFoundError(percorso)
        return self._Chiave()

    def CreateKeyEx(self, *a):  # noqa: N802
        self.nata = True
        return self.OpenKey(*a)

    def SetValueEx(self, chiave, nome, riservato, tipo, valore):  # noqa: N802
        self.valori[nome] = valore

    def QueryValueEx(self, chiave, nome):  # noqa: N802
        if nome not in self.valori:
            raise FileNotFoundError(nome)
        return self.valori[nome], 1

    def DeleteValue(self, chiave, nome):  # noqa: N802
        if nome not in self.valori:
            raise FileNotFoundError(nome)
        del self.valori[nome]


def test_avvio_con_windows_scrive_solo_la_chiave_dell_utente(monkeypatch):
    finto = RegistroFinto()
    monkeypatch.setitem(sys.modules, "winreg", finto)
    r = nativo.PYTHON.get(("registro", "Registro"), registro.Registro)()
    assert not windows.avvio_attivo(r)
    assert windows.imposta_avvio(True, '"C:\\iYokai\\iYokaiDesktop.exe" gui --nascosto', r) and windows.avvio_attivo(r)
    assert finto.valori == {registro.VALORE_RUN: '"C:\\iYokai\\iYokaiDesktop.exe" gui --nascosto'}
    assert windows.imposta_avvio(False, "", r) and not windows.avvio_attivo(r)
    assert windows.imposta_avvio(False, "", r)  # già spento: nessun errore


def test_avvio_con_windows_fuori_da_windows_non_fa_niente():
    assert windows.avvio_attivo() is False and windows.imposta_avvio(True, "x") is False


def test_comando_di_avvio_e_tra_virgolette_e_nascosto():
    assert windows.comando_di_avvio("C:\\Programmi X\\iYokaiDesktop.exe", congelato=True) == '"C:\\Programmi X\\iYokaiDesktop.exe" gui --nascosto'
    assert windows.comando_di_avvio("C:\\Python\\pythonw.exe", congelato=False) == '"C:\\Python\\pythonw.exe" -m iyokai_desktop gui --nascosto'


def test_notifiche_native_non_disponibili_fuori_da_windows():
    t = windows.ToastWindows(lambda a, n: None, e_win=False)
    assert not t.disponibile() and t.mostra("a", "b", 1, "Apri", "Letto") is False


# ------------------------------------------------------------ istanza unica, ascolto, esecutore, riga di comando
def test_la_seconda_copia_dice_alla_prima_di_aprirsi(qtbot, tmp_path):
    nome = f"iyokai-prova-{os.getpid()}-{tmp_path.name}"[:60]
    prima, seconda = IstanzaUnica(nome), IstanzaUnica(nome)
    try:
        assert prima.sono_la_prima() is True
        with qtbot.waitSignal(prima.apri_richiesto, timeout=5000):
            assert seconda.sono_la_prima() is False
    finally:
        prima.chiudi()
        seconda.chiudi()
    terza = IstanzaUnica(nome)  # chiusa la prima, si può ripartire
    try:
        assert terza.sono_la_prima() is True
    finally:
        terza.chiudi()


def test_ascolto_passa_gli_avvisi_nuovi_e_ricorda_l_ultimo(qtbot, amb):
    ascolto = AscoltoAvvisi(amb.programma, attesa_rete=0)
    visti = []
    ascolto.arrivato.connect(visti.append)
    assert ascolto.un_giro(attesa=0) == 2 and sorted(e["id"] for e in visti) == [2, 3] and amb.imp.ultimo_evento() == 3
    assert ascolto.un_giro(attesa=0) == 0  # al riavvio non rimostra i vecchi


def test_ascolto_si_ferma_se_il_codice_non_vale_piu(qtbot, amb, monkeypatch):
    monkeypatch.setattr(Falso, "eventi", lambda self, **k: (_ for _ in ()).throw(ErroreServizio("token_non_valido", 401)))
    ascolto = AscoltoAvvisi(amb.programma, attesa_rete=0)
    with qtbot.waitSignal(ascolto.fallito, timeout=2000) as s:
        ascolto._ciclo()
    assert s.args[0].codice == "token_non_valido"


@pytest.mark.parametrize("codice,stato", [("account_bloccato", 403), ("licenza_revocata", 403), ("aggiornamento_richiesto", 426), ("proibito_nuovo", 403)])
def test_ascolto_si_ferma_e_lo_dice_su_403_e_426(qtbot, amb, monkeypatch, codice, stato):
    chiamate = []

    def eventi(self, **k):
        chiamate.append(1)
        if len(chiamate) >= 3:
            ascolto.ferma()  # a prova di errore: se non si fermasse da solo il test non resta appeso
        raise ErroreServizio(codice, stato)

    monkeypatch.setattr(Falso, "eventi", eventi)
    ascolto = AscoltoAvvisi(amb.programma, attesa_rete=0)
    with qtbot.waitSignal(ascolto.fallito, timeout=2000) as s:
        ascolto._ciclo()
    assert s.args[0].codice == codice and chiamate == [1]  # una richiesta sola, poi più niente ogni 30 secondi


def test_ascolto_riprova_se_la_rete_cade(qtbot, amb, monkeypatch):
    chiamate = []

    def eventi(self, **k):
        chiamate.append(1)
        if len(chiamate) == 1:
            raise ErroreServizio("rete_non_raggiungibile")
        ascolto.ferma()
        return []

    monkeypatch.setattr(Falso, "eventi", eventi)
    ascolto = AscoltoAvvisi(amb.programma, attesa_rete=0)
    ascolto._ciclo()
    assert len(chiamate) == 2


def test_l_esecutore_vero_consegna_nella_finestra(qtbot):
    esecutore = Esecutore()
    esiti = []
    esecutore.esegui(lambda: 6 * 7, esiti.append)
    esecutore.esegui(lambda: 1 / 0, None, lambda e: esiti.append(type(e).__name__))
    qtbot.waitUntil(lambda: len(esiti) == 2, timeout=5000)
    assert sorted(map(str, esiti)) == ["42", "ZeroDivisionError"]


def test_un_errore_non_previsto_arriva_alla_barra_di_stato(amb):
    amb.ctx.esecutore.esegui(lambda: 1 / 0, None, None)
    assert amb.f.statusBar().currentMessage() == amb.ctx.t("err_generico", codice="division by zero")


def test_gui_dalla_riga_di_comando_con_autotest(qtbot, capsys):
    assert cli.main(["gui", "--autotest"]) == 0
    assert "autotest ok" in capsys.readouterr().out


def test_gui_senza_pyside_lo_dice_e_il_resto_funziona(monkeypatch, tmp_path):
    import sys

    monkeypatch.setitem(sys.modules, "desktop.iyokai_desktop.gui.app", None)  # l'import fallisce come senza PySide6
    righe = []
    assert cli.main(["gui"], uscita=righe.append, impostazioni=Impostazioni(tmp_path, None)) == 1
    assert "PySide6" in righe[0]
