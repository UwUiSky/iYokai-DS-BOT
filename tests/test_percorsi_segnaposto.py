"""
tests/test_percorsi_segnaposto.py
=================================
Il segnaposto `{cmd:percorso}` nei testi diventa il percorso nella lingua di chi legge, o la menzione cliccabile
se l'ID è noto (D1, #77). Prova la funzione `t()` e il modulo `core/percorsi_comandi.py`.
"""

import pytest

from core import i18n, percorsi_comandi as pc


@pytest.fixture(autouse=True)
def _senza_id():
    prima = pc.id_comandi()
    pc.imposta_id_comandi({})
    yield
    pc.imposta_id_comandi(prima)


@pytest.fixture
def catalogo(monkeypatch):
    voci = {"it": {"k": "Usa {cmd:admin-livelli config} ora {x}"}, "en-US": {"k": "Use {cmd:admin-livelli config} now {x}"}}
    monkeypatch.setattr(i18n, "carica_catalogo", lambda forza=False: voci)
    return voci


def test_percorso_nella_lingua_di_chi_legge(catalogo):
    en = i18n.t("k", "en-US", x="1")
    it = i18n.t("k", "it", x="1")
    assert "{cmd:" not in en and "{cmd:" not in it
    assert it == "Usa `/admin-livelli config` ora 1"
    # l'inglese ha i nomi tradotti ma il prefisso admin- resta (D60)
    assert en.startswith("Use `/admin-") and "config" in en and "livelli" not in en


def test_senza_valori_e_con_valori_uguali(catalogo):
    assert "{cmd:" not in i18n.t("k", "en-US")


def test_con_id_noto_menzione_cliccabile(catalogo):
    pc.imposta_id_comandi({"admin-livelli": 42})
    assert i18n.t("k", "en-US", x="1") == "Use </admin-livelli config:42> now 1"


def test_nome_senza_traduzione_resta_italiano():
    assert pc.percorso_localizzato("nome-che-non-esiste cosa", "de") == "nome-che-non-esiste cosa"


def test_comando_diretto_non_si_traduce():
    assert pc.percorso_localizzato("play", "ja") == "play"


def test_testo_dell_utente_non_diventa_segnaposto(monkeypatch):
    voci = {"it": {"k": "Ciao {nome}"}}
    monkeypatch.setattr(i18n, "carica_catalogo", lambda forza=False: voci)
    assert i18n.t("k", "it", nome="{cmd:owner}") == "Ciao {cmd:owner}"
