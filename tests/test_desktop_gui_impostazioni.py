"""
tests/test_desktop_gui_impostazioni.py
======================================
Blocco DK1 (#108): le impostazioni nuove del programma (lingua tra le 10, tema, interruttori, tasti rapidi, avvisi letti)
e i testi della finestra. Senza PySide6: provano solo file e dati.
"""

import json

import pytest

from desktop.iyokai_desktop import impostazioni as imp
from desktop.iyokai_desktop import notifiche, testi
from desktop.iyokai_desktop.impostazioni import ErroreImpostazioni, Impostazioni


@pytest.fixture
def i(tmp_path):
    return Impostazioni(tmp_path, None)


def test_le_10_lingue_del_bot():
    assert imp.LINGUE == ("it", "en-US", "de", "es-ES", "fr", "ja", "ko", "ru", "uk", "zh-CN")


def test_lingua_predefinita_e_scelta(i):
    assert i.lingua() == "it"
    for lingua in imp.LINGUE:
        i.imposta_lingua(lingua)
        assert i.lingua() == lingua
    with pytest.raises(ErroreImpostazioni) as e:
        i.imposta_lingua("xx")
    assert e.value.codice == "lingua_non_valida"


def test_il_vecchio_codice_en_diventa_en_us(i):
    i.imposta_lingua("en")
    assert i.leggi("lingua") == "en" and i.lingua() == "en-US"  # il file resta com'era, la finestra lo legge come en-US
    (i.cartella / "impostazioni.json").write_text(json.dumps({"lingua": "en"}), encoding="utf-8")
    assert i.lingua() == "en-US"
    (i.cartella / "impostazioni.json").write_text(json.dumps({"lingua": "klingon"}), encoding="utf-8")
    assert i.lingua() == "it"  # un valore storto non rompe l'avvio


def test_la_riga_di_comando_capisce_le_lingue_lunghe():
    assert imp.lingua_base("en-US") == "en" and imp.lingua_base("it") == "it" and imp.lingua_base(None) == "it"
    assert notifiche.titolo_evento({"tipo": "menzione", "autore": "A", "canale": "c"}, "en-US").startswith("A mentioned")
    assert notifiche.titolo_evento({"tipo": "menzione", "autore": "A", "canale": "c"}, "de").startswith("A ti ha")  # il resto: italiano


def test_tema(i):
    assert i.tema() == "sistema"
    for tema in ("chiaro", "scuro", "sistema"):
        i.imposta_tema(tema)
        assert i.tema() == tema
    with pytest.raises(ErroreImpostazioni):
        i.imposta_tema("rosa")


def test_interruttori_spenti_di_base(i):
    assert not i.flag("non_disturbare") and not i.flag("avvio_con_windows")
    i.imposta_flag("avvio_con_windows", True)
    assert i.flag("avvio_con_windows") and not i.flag("non_disturbare")
    (i.cartella / "impostazioni.json").write_text(json.dumps({"non_disturbare": "si"}), encoding="utf-8")
    assert not i.flag("non_disturbare")  # solo `true` vero accende


def test_tasti_rapidi(i):
    assert i.tasti() == {"apri": "Ctrl+Alt+I", "traduci": "Ctrl+Alt+T", "clip": "F10", "salienti": "F11"}
    i.imposta_tasto("traduci", "Ctrl+Shift+F5")
    assert i.tasti() == {"apri": "Ctrl+Alt+I", "traduci": "Ctrl+Shift+F5", "clip": "F10", "salienti": "F11"}
    for nome, tasto in (("altro", "Ctrl+A"), ("apri", ""), ("apri", "Ctrl+Alt+<script>")):
        with pytest.raises(ErroreImpostazioni):
            i.imposta_tasto(nome, tasto)
    (i.cartella / "impostazioni.json").write_text(json.dumps({"tasti": {"apri": 5, "traduci": "Ctrl+Alt+Q"}}), encoding="utf-8")
    assert i.tasti() == {"apri": "Ctrl+Alt+I", "traduci": "Ctrl+Alt+Q", "clip": "F10", "salienti": "F11"}


def test_avvisi_letti_si_ricordano_e_hanno_un_tetto(i):
    assert i.letti() == set()
    i.segna_letti([3, 5])
    i.segna_letti([5, 9])
    assert i.letti() == {3, 5, 9}
    i.segna_letti(range(1000, 1000 + imp.MAX_LETTI + 50))
    letti = i.letti()
    assert len(letti) == imp.MAX_LETTI and max(letti) == 1000 + imp.MAX_LETTI + 49 and 3 not in letti  # restano i più recenti


# ------------------------------------------------------------ testi
def test_testi_nella_lingua_scelta_e_ripiego():
    t = testi.Testi("en-US")
    assert t("tray_esci") == "Quit"
    assert t("tray_non_letti", n=3) == "iYokai: 3 unread alerts"
    t.cambia("de")
    assert t("tray_esci") == "Beenden"
    t.cambia("klingon")
    assert t.lingua == "it" and t("tray_esci") == "Esci"
    assert t("chiave_che_non_esiste") == "chiave_che_non_esiste"  # si vede in prova, non rompe la finestra


def test_segnaposto_storto_non_rompe(monkeypatch):
    monkeypatch.setattr(testi, "carica", lambda lingua: {"x": "ciao {nome}"})
    assert testi.Testi("it")("x") == "ciao {nome}"
    assert testi.Testi("it")("x", altro=1) == "ciao {nome}"
    assert testi.Testi("it")("x", nome="Ann") == "ciao Ann"
