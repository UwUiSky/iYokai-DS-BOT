"""
tests/test_errori_tradotti.py
=============================
Gli errori mostrati a chi usa un comando escono nella lingua di chi legge (SPEC 21.1, #77): le impostazioni del
sistema unico (D16), i ruoli del bot, le parole dell'automod, i nomi degli animali e le durate dei cog.
Il pannello web resta in italiano (D152): li' si chiede `frase_dell_errore(errore, "it")`.
"""

from unittest.mock import AsyncMock

import pytest

import cogs.utility.poll as poll_modulo
from core import ai_impostazioni as ai_imp
from core import animali_logic, automod_native_logic, command_access as ca, programmati_logic
from core.config_schema import ImpostazioneNonValida, valida_lingua
from core.duration_logic import parse_duration
from core.i18n import ErroreTesto, t
from core.i18n import testo_errore as frase_dell_errore
from tests.support.discord_fakes import fake_interaction


def test_un_valore_con_testo_si_traduce_nella_stessa_lingua():
    """La descrizione di un tipo (`DescrizioneTipo`) dentro un errore segue la lingua dell'errore."""

    class Descrizione:
        def testo(self, lingua):
            return {"it": "un numero", "en": "a number"}[lingua]

    errore = ImpostazioneNonValida("impval_valore", descrizione=Descrizione())
    assert frase_dell_errore(errore, "it") == "Valore non valido: deve essere un numero."
    assert frase_dell_errore(errore, "en") == "Invalid value: it must be a number."


def test_impostazioni_non_valide_escono_in_italiano_e_in_inglese():
    with pytest.raises(ImpostazioneNonValida) as errore:
        valida_lingua("klingon")
    assert frase_dell_errore(errore.value, "it").startswith("Lingua non valida: scegli tra")
    assert frase_dell_errore(errore.value, "en").startswith("Invalid language: choose from")
    assert str(errore.value) == "impval_lingua"  # chi non traduce vede la chiave, mai una frase sbagliata


@pytest.mark.parametrize("campo", sorted(ai_imp.INTERVALLI))
def test_ogni_intervallo_dell_ai_ha_il_suo_testo(campo):
    minimo, massimo = ai_imp.INTERVALLI[campo]
    with pytest.raises(ImpostazioneNonValida) as errore:
        ai_imp.valida_scelte({campo: massimo + 1})
    it, en = frase_dell_errore(errore.value, "it"), frase_dell_errore(errore.value, "en")
    assert str(massimo) in it and str(massimo) in en and it != en


def test_i_ruoli_del_bot_negati_si_traducono():
    admin = ca.RuoloAdminNegato()
    assert frase_dell_errore(admin, "it") == t("impval_ruolo_admin", "it")
    assert "Administrator" in frase_dell_errore(admin, "en")
    mod = ca.RuoloBotNegato(ca.TipoRuolo.MOD)
    assert frase_dell_errore(mod, "en") == t(ca.chiave_messaggio_ruolo_bot(ca.TipoRuolo.MOD), "en") != frase_dell_errore(mod, "it")


@pytest.mark.parametrize(
    "chiamata, parte_inglese",
    [
        (lambda: automod_native_logic.parola_con_modo("***", "dentro"), "empty"),
        (lambda: animali_logic.nome_valido("@everyone"), "name must be"),
        (lambda: programmati_logic.leggi_ora("tardi"), "18:30"),
        (lambda: parse_duration("boh"), ""),
    ],
)
def test_gli_errori_dei_cog_sono_errori_con_chiave(chiamata, parte_inglese):
    with pytest.raises(ValueError) as errore:
        chiamata()
    assert isinstance(errore.value, ErroreTesto)
    assert parte_inglese in frase_dell_errore(errore.value, "en")
    assert frase_dell_errore(errore.value, "en") != frase_dell_errore(errore.value, "it")


@pytest.mark.asyncio
async def test_il_sondaggio_programmato_con_durata_sbagliata_risponde_in_inglese(monkeypatch):
    monkeypatch.setattr(poll_modulo, "lingua_interazione", AsyncMock(return_value="en"))
    cog = poll_modulo.PollCog(bot=None)
    interazione = fake_interaction()
    await cog._programma(interazione, "Domanda?", ["a", "b"], 24, False, False, "boh", False)
    detto = interazione.response.send_message.await_args.args[0]
    assert detto == frase_dell_errore(_errore_durata("boh"), "en")
    assert detto != frase_dell_errore(_errore_durata("boh"), "it")


def _errore_durata(testo):
    try:
        parse_duration(testo)
    except ValueError as errore:
        return errore
    raise AssertionError("la durata doveva essere sbagliata")



def test_il_livello_gratuito_si_traduce_e_i_nomi_dei_piani_no():
    from core import livelli_funzione as lf, piani

    assert lf.etichetta_livello(piani.GRATUITO, "it") == "gratuito"
    assert lf.etichetta_livello(piani.GRATUITO, "en") == "free"
    assert lf.etichetta_livello(piani.VIP, "en") == "VIP"
    assert "(free)" in lf.riga_voce(piani.GRATUITO, "Giochi", ("giochi-sala",), "en")


def test_i_nomi_dei_livelli_per_gli_utenti_passano_da_etichetta_livello():
    """`ETICHETTE` dei piani e' italiano (owner e pannello, D152): in cogs/ e nel resto di core/ si usa etichetta_livello."""
    import ast
    import pathlib

    radice = pathlib.Path(__file__).resolve().parent.parent
    ammessi = {"core/comandi/piani.py", "core/comandi/piani_comandi.py", "core/pannello/web_panel_patreon.py", "core/economia/livelli_funzione.py"}
    male = []
    for cartella in ("cogs", "core"):
        for percorso in sorted((radice / cartella).rglob("*.py")):
            file = str(percorso.relative_to(radice))
            if file in ammessi:
                continue
            for n in ast.walk(ast.parse(percorso.read_text(encoding="utf-8"))):
                if (
                    isinstance(n, ast.Subscript) and isinstance(n.value, ast.Attribute) and n.value.attr == "ETICHETTE"
                    and isinstance(n.value.value, ast.Name) and n.value.value.id in {"piani", "livelli", "livelli_funzione"}
                ):
                    male.append(f"{file}:{n.lineno}")
    assert male == [], "Usa livelli_funzione.etichetta_livello(livello, lingua): " + "; ".join(male)
