"""
tests/test_percorsi_segnaposto.py
=================================
Il segnaposto `{cmd:percorso}` nei testi diventa il percorso nella lingua di chi legge, o la menzione cliccabile
se l'ID è noto (D1, #77). Prova la funzione `t()` e il modulo `core/comandi/percorsi_comandi.py`.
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
    pc.imposta_id_comandi({"admin-livelli": 42}, {"admin-livelli config"})
    assert i18n.t("k", "en-US", x="1") == "Use </admin-livelli config:42> now 1"


def test_un_gruppo_non_diventa_menzione():
    """Discord non rende cliccabile un gruppo: resta il nome nella lingua."""
    pc.imposta_id_comandi({"admin-livelli": 42}, {"admin-livelli config"})
    try:
        assert pc.sostituisci_percorsi("{cmd:admin-livelli}", "it") == "`/admin-livelli`"
    finally:
        pc.imposta_id_comandi({})


async def test_foglie_lette_da_discord():
    from types import SimpleNamespace as N

    import discord

    sub = discord.AppCommandOptionType.subcommand
    gruppo = discord.AppCommandOptionType.subcommand_group
    comandi = [
        N(name="admin-livelli", id=7, type=discord.AppCommandType.chat_input,
          options=[N(type=sub, name="config", options=[]), N(type=gruppo, name="ruoli", options=[N(type=sub, name="aggiungi", options=[])])]),
        N(name="play", id=8, type=discord.AppCommandType.chat_input, options=[N(type=discord.AppCommandOptionType.string, name="brano")]),
        N(name="Profilo", id=9, type=discord.AppCommandType.user, options=[]),
    ]

    async def fetch(guild=None):
        return comandi

    bot = N(tree=N(fetch_commands=fetch))
    try:
        assert await pc.carica_id_comandi(bot) == 2
        assert pc.sostituisci_percorsi("{cmd:admin-livelli ruoli aggiungi} {cmd:play} {cmd:admin-livelli ruoli}", "it") == (
            "</admin-livelli ruoli aggiungi:7> </play:8> `/admin-livelli ruoli`"
        )
    finally:
        pc.imposta_id_comandi({})


def test_nome_senza_traduzione_resta_italiano():
    assert pc.percorso_localizzato("nome-che-non-esiste cosa", "de") == "nome-che-non-esiste cosa"


def test_comando_diretto_non_si_traduce():
    assert pc.percorso_localizzato("play", "ja") == "play"


def test_testo_dell_utente_non_diventa_segnaposto(monkeypatch):
    voci = {"it": {"k": "Ciao {nome}"}}
    monkeypatch.setattr(i18n, "carica_catalogo", lambda forza=False: voci)
    assert i18n.t("k", "it", nome="{cmd:owner}") == "Ciao {cmd:owner}"
