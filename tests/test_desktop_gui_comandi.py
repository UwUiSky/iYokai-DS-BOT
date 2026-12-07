"""
tests/test_desktop_gui_comandi.py
=================================
Pagine «Comandi» e «Wiki» di iYokai Desktop (#108, D160), PySide6 con QT_QPA_PLATFORM=offscreen e un servizio finto:
scelta del server e del canale, ricerca, famiglie, interruttore «anche quelli che non posso usare» (grigi, con il motivo),
Tutti/Preferiti/Recenti, modulo che costruisce il testo, Copia, «Incolla in Discord» spento di base, wiki con copia sul PC.
"""

import json
import os
from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pytestqt")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt  # noqa: E402

from desktop.iyokai_desktop import libreria  # noqa: E402
from desktop.iyokai_desktop.gui.contesto import Contesto  # noqa: E402
from desktop.iyokai_desktop.gui.esecutore import EsecutoreSincrono  # noqa: E402
from desktop.iyokai_desktop.gui.finestra import PAGINE, FinestraPrincipale  # noqa: E402
from desktop.iyokai_desktop.gui.incolla import ErroreIncolla  # noqa: E402
from desktop.iyokai_desktop.impostazioni import Impostazioni  # noqa: E402
from desktop.iyokai_desktop.libreria import Programma  # noqa: E402
from desktop.iyokai_desktop.servizio import ErroreServizio  # noqa: E402

PANNELLO = "https://p.example"
S1, S2 = "111111111111111111", "222222222222222222"
DADO = {
    "percorso": "giochi dado", "nome": "giochi dado", "descrizione": "Tira un dado", "alias": ["tira"], "puoi": True, "motivi": [],
    "opzioni": [
        {"nome": "facce", "tipo": "integer", "obbligatoria": True, "minimo": 2, "massimo": 100, "descrizione": "Quante facce"},
        {"nome": "tipo", "tipo": "string", "obbligatoria": False, "scelte": [{"nome": "classico", "valore": "d6"}, {"nome": "grande", "valore": "d20"}]},
        {"nome": "segreto", "tipo": "boolean", "obbligatoria": False},
    ],
}
SALUTA = {"percorso": "giochi saluta", "nome": "giochi saluta", "descrizione": "Saluta", "alias": [], "puoi": True, "motivi": [],
          "opzioni": [{"nome": "frase", "tipo": "string", "obbligatoria": True}]}
BAN = {"percorso": "mod-ban ban", "nome": "mod-ban ban", "descrizione": "Banna", "alias": [], "puoi": False,
       "motivi": [{"codice": "livello", "dettaglio": "modban"}, {"codice": "permesso_discord", "dettaglio": ["ban_members"]}], "opzioni": []}
WIKI = {"lingua": "it", "famiglie": [
    {"nome": "giochi", "nome_mostrato": "giochi", "comandi": [{**DADO, "aiuto": "Tira un dado a più facce.", "pagina": f"{PANNELLO}/wiki/giochi/dado"}]},
    {"nome": "mod-ban", "nome_mostrato": "mod-ban", "comandi": [{**BAN, "aiuto": "Banna una persona."}]}]}


def indice(server=S1, canale=None):
    return {"lingua": "it", "server": server, "canale": canale, "prefissi": ["!"], "famiglie": [
        {"nome": "giochi", "nome_mostrato": "giochi", "comandi": [DADO, SALUTA]}, {"nome": "mod-ban", "nome_mostrato": "mod-ban", "comandi": [BAN]}]}


class FalsoServizio:
    def __init__(self):
        self.richieste, self.errore_wiki, self.vuoto = [], None, False

    def server(self):
        return [] if self.vuoto else [{"id": S1, "nome": "Casa"}, {"id": S2, "nome": "Altro"}]

    def comandi(self, server, canale=None, lingua=None, etag=None):
        self.richieste.append(("comandi", str(server), canale, lingua))
        return indice(str(server), canale), '"e"'

    def wiki(self, lingua=None, etag=None):
        self.richieste.append(("wiki", lingua))
        if self.errore_wiki:
            raise self.errore_wiki
        return WIKI, '"w"'


class Appunti:
    def __init__(self):
        self.testi = []

    def imposta(self, testo):
        self.testi.append(testo)


class Incollatore:
    def __init__(self):
        self.volte, self.errore = 0, None

    def porta_e_incolla(self):
        self.volte += 1
        if self.errore:
            raise self.errore


@pytest.fixture
def amb(tmp_path, qtbot, monkeypatch):
    servizio = FalsoServizio()
    imp = Impostazioni(tmp_path, None)
    imp.imposta_servizio(PANNELLO)
    imp.salva_codice("dsk_prova")
    programma = Programma(imp, lambda base, codice: servizio)
    appunti, incollatore, browser = Appunti(), Incollatore(), []
    monkeypatch.setattr(libreria.webbrowser, "open", lambda url: browser.append(url) or True)
    ctx = Contesto(programma, EsecutoreSincrono(), appunti=appunti, incollatore=incollatore)
    finestra = FinestraPrincipale(ctx, con_tray=False, ascolta=False, tasti=SimpleNamespace(registra=lambda *a: True, libera=lambda n: None, libera_tutti=lambda: None),
                                  toast=SimpleNamespace(mostra=lambda *a, **k: True))
    qtbot.addWidget(finestra)
    finestra.show()
    return SimpleNamespace(servizio=servizio, ctx=ctx, f=finestra, c=finestra.pagine["comandi"], w=finestra.pagine["wiki"], appunti=appunti, inc=incollatore, browser=browser, imp=imp, programma=programma)


def _voci(pagina):
    """[(famiglia, [nomi dei comandi])] come li mostra l'albero."""
    albero = pagina.albero
    return [(albero.topLevelItem(i).text(0), [albero.topLevelItem(i).child(j).text(0) for j in range(albero.topLevelItem(i).childCount())]) for i in range(albero.topLevelItemCount())]


def _scegli(pagina, percorso):
    for i in range(pagina.albero.topLevelItemCount()):
        radice = pagina.albero.topLevelItem(i)
        for j in range(radice.childCount()):
            if radice.child(j).data(0, Qt.ItemDataRole.UserRole) == percorso:
                pagina.albero.setCurrentItem(radice.child(j))
                return radice.child(j)
    raise AssertionError(f"{percorso} non c'è nell'albero")


def _compila(pagina, **valori):
    for nome, valore in valori.items():
        campo = pagina.campi[nome]
        if hasattr(campo, "setCurrentIndex"):
            campo.setCurrentIndex(max(0, campo.findData(valore)))
        else:
            campo.setText(valore)


# ------------------------------------------------------------ elenco
def test_le_pagine_ci_sono_e_la_pagina_si_apre_con_server_e_indice(amb):
    assert "comandi" in PAGINE and "wiki" in PAGINE
    amb.f.vai("comandi")
    assert amb.f.corpo.currentWidget() is amb.c
    assert [amb.c.scelta_server.itemText(i) for i in range(amb.c.scelta_server.count())] == ["Casa", "Altro"]
    assert ("comandi", S1, None, "it") in amb.servizio.richieste
    assert _voci(amb.c) == [("giochi", ["giochi dado", "giochi saluta"])]  # di base solo quelli che puoi usare


def test_anche_quelli_che_non_posso_usare_in_grigio_con_il_motivo(amb):
    amb.f.vai("comandi")
    amb.c.anche_non_usabili.setChecked(True)
    assert [f for f, _ in _voci(amb.c)] == ["giochi", "mod-ban"]
    voce = amb.c.albero.topLevelItem(1).child(0)
    assert voce.foreground(0).color().red() == 128  # grigio
    assert "livello «modban»" in voce.toolTip(0) and "ban_members" in voce.toolTip(0)
    _scegli(amb.c, "mod-ban ban")
    assert "Non puoi usarlo qui" in amb.c.stato.text() and "ban_members" in amb.c.stato.text()
    amb.c.anche_non_usabili.setChecked(False)
    assert [f for f, _ in _voci(amb.c)] == ["giochi"]


def test_ricerca_per_nome_alias_e_opzione(amb):
    amb.f.vai("comandi")
    amb.c.ricerca.setText("tira")
    assert _voci(amb.c) == [("giochi", ["giochi dado"])]
    amb.c.ricerca.setText("frase")
    assert _voci(amb.c) == [("giochi", ["giochi saluta"])]
    amb.c.ricerca.setText("zzz")
    assert _voci(amb.c) == [] and amb.c.esito.text() == "Nessun comando da mostrare."


def test_cambiare_server_o_canale_richiede_un_altro_indice(amb):
    amb.f.vai("comandi")
    amb.c.scelta_server.setCurrentIndex(1)
    amb.c.scelta_server.activated.emit(1)
    amb.c.canale.setText("333333333333333333")
    amb.c.canale.editingFinished.emit()
    assert ("comandi", S2, None, "it") in amb.servizio.richieste and ("comandi", S2, "333333333333333333", "it") in amb.servizio.richieste
    assert amb.imp.ultimo_server_comandi() == S2


def test_senza_server_lo_dice(amb):
    amb.servizio.vuoto = True
    amb.f.vai("comandi")
    assert amb.c.esito.text() == "Non sei in nessun server con iYokai." and amb.c.albero.topLevelItemCount() == 0


def test_errore_del_servizio_si_dice_nella_lingua(amb):
    def giu(*a, **k):
        raise ErroreServizio("server_sconosciuto", 404)

    amb.servizio.comandi = giu
    amb.f.vai("comandi")
    assert amb.c.esito.text() == "Non sei più in quel server, o non c'è."


# ------------------------------------------------------------ scheda e testo
def test_la_scheda_mostra_descrizione_alias_e_opzioni(amb):
    amb.f.vai("comandi")
    _scegli(amb.c, "giochi dado")
    c = amb.c
    assert c.nome.text() == "/giochi dado" and c.descrizione.text() == "Tira un dado" and c.stato.text() == "Puoi usarlo qui."
    assert "!tira" in c.alias.text() and list(c.campi) == ["facce", "tipo", "segreto"]
    assert c.campi["facce"].placeholderText() == "numero intero · da 2 a 100" and c.campi["facce"].toolTip() == "Quante facce"
    assert [c.campi["tipo"].itemText(i) for i in range(3)] == ["", "classico", "grande"]
    assert c.testo.text() == "/giochi dado facce:" and "facce" in c.errore.text()


def test_il_modulo_costruisce_il_testo_e_copia_lo_mette_negli_appunti(amb):
    amb.f.vai("comandi")
    _scegli(amb.c, "giochi dado")
    _compila(amb.c, facce="20", tipo="grande", segreto="true")
    assert amb.c.testo.text() == "/giochi dado facce:20 tipo:grande segreto:true" and amb.c.errore.text() == ""
    amb.c.btn_copia.click()
    assert amb.appunti.testi == ["/giochi dado facce:20 tipo:grande segreto:true"] and "Copiato" in amb.c.esito.text()
    assert amb.imp.comandi_recenti() == ["giochi dado"]


def test_un_valore_che_non_va_ferma_copia_e_incolla(amb):
    amb.f.vai("comandi")
    _scegli(amb.c, "giochi dado")
    _compila(amb.c, facce="500")
    assert amb.c.errore.text() == "Il valore di «facce» non va bene." and amb.c.testo.text() == ""
    assert not amb.c.btn_copia.isEnabled() and not amb.c.btn_incolla.isEnabled()
    amb.c.btn_copia.click()
    amb.c.btn_incolla.click()
    assert amb.appunti.testi == [] and amb.inc.volte == 0


def test_il_testo_non_ha_mai_un_a_capo_neppure_se_lo_scrive_la_persona(amb):
    amb.f.vai("comandi")
    _scegli(amb.c, "giochi saluta")
    _compila(amb.c, frase="ciao\ncome\r\nstai")
    assert amb.c.testo.text() == "/giochi saluta frase:ciao come stai"
    amb.c.btn_copia.click()
    assert not any(c in amb.appunti.testi[0] for c in "\r\n")


# ------------------------------------------------------------ Incolla in Discord
def test_incolla_in_discord_e_acceso_di_base_e_si_spegne_dalle_impostazioni(amb):
    amb.f.vai("comandi")
    _scegli(amb.c, "giochi dado")
    _compila(amb.c, facce="6")
    assert amb.imp.flag("incolla_discord") is True and amb.c.btn_incolla.isEnabled()
    assert amb.f.pagine["impostazioni"].incolla.isChecked() is True
    amb.f.vai("impostazioni")
    amb.f.pagine["impostazioni"].incolla.setChecked(False)
    assert amb.imp.flag("incolla_discord") is False
    amb.f.vai("comandi")
    _scegli(amb.c, "giochi dado")
    _compila(amb.c, facce="6")
    assert not amb.c.btn_incolla.isEnabled() and "Impostazioni" in amb.c.btn_incolla.toolTip()
    amb.c.btn_incolla.click()  # un clic su un bottone spento non fa niente
    assert amb.inc.volte == 0 and amb.appunti.testi == []


def test_incolla_una_volta_e_non_invia(amb):
    assert amb.imp.flag("incolla_discord") is True
    amb.f.vai("comandi")
    _scegli(amb.c, "giochi dado")
    _compila(amb.c, facce="6")
    assert amb.c.btn_incolla.isEnabled()
    amb.c.btn_incolla.click()
    assert amb.inc.volte == 1 and amb.appunti.testi == ["/giochi dado facce:6"] and "premi Invio tu" in amb.c.esito.text()
    assert amb.imp.comandi_recenti() == ["giochi dado"]


def test_se_discord_non_viene_in_primo_piano_lo_dice_e_il_testo_resta_negli_appunti(amb):
    amb.imp.imposta_flag("incolla_discord", True)
    amb.inc.errore = ErroreIncolla("discord_non_in_primo_piano")
    amb.f.vai("comandi")
    _scegli(amb.c, "giochi dado")
    _compila(amb.c, facce="6")
    amb.c.btn_incolla.click()
    assert "incollalo tu con Ctrl+V" in amb.c.esito.text() and amb.appunti.testi == ["/giochi dado facce:6"]


# ------------------------------------------------------------ preferiti e recenti
def test_preferiti_e_recenti(amb):
    amb.f.vai("comandi")
    _scegli(amb.c, "giochi dado")
    amb.c.btn_preferito.click()
    assert amb.imp.comandi_preferiti() == ["giochi dado"] and amb.c.btn_preferito.text() == "★"
    amb.c.viste.setCurrentIndex(1)
    assert _voci(amb.c) == [("giochi", ["giochi dado"])]
    amb.c.viste.setCurrentIndex(2)
    assert _voci(amb.c) == []  # niente copiato ancora
    amb.c.viste.setCurrentIndex(0)
    for percorso in ("giochi dado", "giochi saluta"):
        _scegli(amb.c, percorso)
        _compila(amb.c, **({"facce": "6"} if percorso.endswith("dado") else {"frase": "x"}))
        amb.c.btn_copia.click()
    amb.c.viste.setCurrentIndex(2)
    assert _voci(amb.c)[0][1] == ["giochi saluta", "giochi dado"]  # il più recente per primo
    amb.c.viste.setCurrentIndex(1)
    _scegli(amb.c, "giochi dado")
    amb.c.btn_preferito.click()  # lo toglie: la vista Preferiti si svuota
    assert amb.imp.comandi_preferiti() == [] and _voci(amb.c) == []


def test_nella_wiki_del_pc_c_e_la_spiegazione_lunga_nella_scheda(amb):
    amb.f.vai("wiki")  # scarica e salva la copia
    amb.f.vai("comandi")
    _scegli(amb.c, "giochi dado")
    assert "Tira un dado a più facce." in amb.c.spiegazione.text()


def test_cambio_lingua_rimette_i_testi(amb):
    amb.f.vai("comandi")
    amb.ctx.cambia_lingua("ja")
    assert amb.c.titolo.text() == "iYokai のコマンド" and amb.c.btn_copia.text() == "コピー"
    amb.ctx.cambia_lingua("it")
    assert amb.c.titolo.text() == "Comandi di iYokai"


# ------------------------------------------------------------ wiki
def test_wiki_scarica_mostra_e_salva_la_copia(amb):
    amb.f.vai("wiki")
    assert _voci(amb.w) == [("giochi", ["giochi dado"]), ("mod-ban", ["mod-ban ban"])]
    assert amb.w.stato.text() == "Copia salvata su questo PC: si legge anche senza rete."
    assert amb.programma.wiki_locale() is not None
    _scegli(amb.w, "giochi dado")
    testo = amb.w.corpo.text()
    assert "Tira un dado a più facce." in testo and "• facce (numero intero, obbligatoria): Quante facce" in testo
    amb.w.btn_pannello.click()
    assert amb.browser == [f"{PANNELLO}/wiki/giochi/dado"]


def test_wiki_senza_rete_mostra_la_copia(amb):
    amb.f.vai("wiki")
    amb.servizio.errore_wiki = ErroreServizio("rete_non_raggiungibile")
    amb.w.famiglie = []  # come se il programma fosse appena stato riaperto
    amb.f.vai("home")
    amb.f.vai("wiki")
    assert _voci(amb.w)[0][0] == "giochi" and amb.w.stato.text() == "Senza rete: ti mostro la copia salvata su questo PC."


def test_wiki_senza_rete_e_senza_copia_lo_dice(amb):
    amb.servizio.errore_wiki = ErroreServizio("rete_non_raggiungibile")
    amb.f.vai("wiki")
    assert amb.w.stato.text() == "Nessuna copia salvata: serve la rete per scaricare la wiki." and _voci(amb.w) == []


def test_wiki_ricerca_e_cambio_lingua(amb):
    amb.f.vai("wiki")
    amb.w.ricerca.setText("banna")
    assert _voci(amb.w) == [("mod-ban", ["mod-ban ban"])]
    amb.ctx.cambia_lingua("de")
    assert amb.w.titolo.text() == "Befehls-Wiki"
    assert ("wiki", "it") in amb.servizio.richieste


# ------------------------------------------------------------ testi nelle 10 lingue
def test_ogni_motivo_e_ogni_tipo_ha_il_suo_testo_in_tutte_le_lingue():
    from desktop.iyokai_desktop.testi import carica

    for lingua in ("it", "en-US", "de", "es-ES", "fr", "ja", "ko", "ru", "uk", "zh-CN"):
        testi = carica(lingua)
        mancanti = [f"cmd_motivo_{m}" for m in libreria.MOTIVI_CONOSCIUTI if f"cmd_motivo_{m}" not in testi]
        mancanti += [f"cmd_tipo_{t}" for t in libreria.TIPI_OPZIONE if f"cmd_tipo_{t}" not in testi]
        mancanti += [f"cmd_vista_{v}" for v in ("tutti", "preferiti", "recenti") if f"cmd_vista_{v}" not in testi]
        assert not mancanti, (lingua, mancanti)


def test_il_programma_conosce_tutti_i_motivi_che_il_bot_manda():
    """Cricchetto tra bot e programma: ogni codice di motivo del bot ha il suo testo nel programma, e viceversa."""
    from core import desktop_comandi as bot

    del_bot = {v for k, v in vars(bot).items() if k.startswith("M_") and isinstance(v, str)} | set(bot.M_POLITICA.values())
    assert del_bot == set(libreria.MOTIVI_CONOSCIUTI)
    assert json.loads(json.dumps(sorted(del_bot)))  # i codici sono semplici parole
