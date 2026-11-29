"""
tests/test_frasi_fine.py
========================
Prove del blocco D1-fine (#77): i testi che prima erano in italiano nel codice ora seguono la lingua, e le durate
scritte male nei cog di moderazione si dicono nella lingua di chi le ha scritte.
Funzioni coperte: SPEC 21.1 (lingue), #77
"""

import ast
import glob

import pytest

from core import config_impostazioni, counter_logic, invite_links_logic, livelli_funzione
from core.ai_servizio import AINonDisponibile, MOTIVI_NON_DISPONIBILE
from core.azioni_sicure import AzioneNonValida, da_dict
from core import i18n
from core.i18n import LINGUE, t


def test_il_bottone_di_conferma_segue_la_lingua():
    from core.moderation_conferma import ConfermaSanzione

    assert ConfermaSanzione(1, "en-US").conferma.label == t("btn_conferma", "en-US") == "Confirm"
    assert ConfermaSanzione(1).conferma.label == "Conferma"


@pytest.mark.parametrize("lingua", LINGUE)
def test_ogni_motivo_dell_ai_ha_un_testo_in_ogni_lingua(lingua):
    for motivo in MOTIVI_NON_DISPONIBILE:
        testo = AINonDisponibile(motivo).testo_in(lingua)
        assert testo and not testo.startswith("aiserv_"), (motivo, lingua)
    # un motivo sconosciuto dice «servizi fermi», mai la chiave
    assert AINonDisponibile("boh").testo_in(lingua) == t("aiserv_fornitori_fermi", lingua)


def test_il_dettaglio_si_aggiunge_al_motivo_dell_ai():
    assert AINonDisponibile("manutenzione", "alle 18").testo_in("it").endswith("\nalle 18")


def test_le_etichette_delle_impostazioni_esistono_e_si_traducono():
    campi = [c for scheda in config_impostazioni.SCHEDE.values() for c in scheda]
    assert len(campi) >= 90
    for campo in campi:
        assert not config_impostazioni.etichetta(campo.chiave).startswith("cfgimp_"), campo.chiave
    assert config_impostazioni.etichetta("verify_captcha_tipo", "en-US") == "Captcha type"
    assert campi[0].etichetta == config_impostazioni.etichetta(campi[0].chiave, "it")


@pytest.mark.parametrize("lingua", LINGUE)
def test_i_nomi_di_base_dei_contatori_hanno_i_loro_segnaposto(lingua):
    for tipo in counter_logic.TIPI:
        base = counter_logic.etichetta_di_base(tipo, lingua)
        assert not base.startswith("counters_base_"), (tipo, lingua)
        for segnaposto in ("{n}", "{target}", "{ultimo}", "{ora}", "{giorni}", "{breve}", "{membri}", "{online}"):
            assert (segnaposto in base) == (segnaposto in counter_logic.etichetta_di_base(tipo, "it")), (tipo, lingua)


def test_gli_esiti_degli_inviti_seguono_la_lingua():
    for esito in invite_links_logic.ESITI_CON_TESTO:
        assert invite_links_logic.testo_esito(esito, "en-US") != invite_links_logic.testo_esito(esito, "it"), esito
    assert "500" in invite_links_logic.testo_esito(invite_links_logic.TROPPI_INVITI, "de")
    assert invite_links_logic.testo_esito("boh", "en-US") == t("invites_esito_sconosciuto", "en-US")


def test_i_nomi_delle_funzioni_a_livello_si_traducono():
    assert livelli_funzione.funzioni_per_livello((livelli_funzione.PREMIUM,)) == []  # di base tutto gratuito
    livelli_funzione.applica_livello("ai_voce", livelli_funzione.PREMIUM)
    try:
        assert [n for _, n, _ in livelli_funzione.funzioni_per_livello((livelli_funzione.PREMIUM,), lingua="en-US")] == ["AI voice"]
        assert [n for _, n, _ in livelli_funzione.funzioni_per_livello((livelli_funzione.PREMIUM,))] == ["Voce AI"]
    finally:
        livelli_funzione.applica_livello("ai_voce", livelli_funzione.GRATUITO)


def test_un_errore_di_azione_sicura_porta_la_chiave_e_si_traduce():
    with pytest.raises(AzioneNonValida) as e:
        da_dict({"tipo": "dai_ruolo"})
    assert e.value.chiave == "azsic_serve_ruolo"
    assert i18n.testo_errore(e.value, "en-US") == "the role is needed"
    with pytest.raises(AzioneNonValida) as e:
        da_dict({"tipo": "boh"})
    assert i18n.testo_errore(e.value, "en-US") == "type not allowed: boh"


@pytest.mark.parametrize("lingua", LINGUE)
def test_la_durata_scritta_male_si_dice_nella_lingua(lingua):
    from core.duration_logic import parse_duration

    with pytest.raises(ValueError) as e:
        parse_duration("x")
    assert i18n.testo_errore(e.value, lingua) == t("durata_formato", lingua)


def test_i_cog_di_moderazione_traducono_gli_errori_di_durata():
    """Dopo `parse_duration` l'errore non si mostra con `str(...)` (sarebbe sempre in italiano): `i18n.testo_errore(errore, lingua)`."""
    sbagliati = []
    for percorso in sorted(glob.glob("cogs/**/*.py", recursive=True)):
        albero = ast.parse(open(percorso, encoding="utf-8").read())
        for nodo in ast.walk(albero):
            if not isinstance(nodo, ast.Try):
                continue
            chiama = any(
                isinstance(n, ast.Call) and getattr(n.func, "id", "") == "parse_duration"
                for parte in nodo.body for n in ast.walk(parte)
            )
            if not chiama:
                continue
            for gestore in nodo.handlers:
                if gestore.name and any(
                    isinstance(n, ast.Call) and getattr(n.func, "id", "") == "str"
                    and n.args and isinstance(n.args[0], ast.Name) and n.args[0].id == gestore.name
                    for n in ast.walk(gestore)
                ):
                    sbagliati.append((percorso, gestore.lineno))
    # Fuori da moderazione ci sono ancora chiamanti da convertire (reminders, sondaggi...): l'elenco puo' solo scendere.
    moderazione = [s for s in sbagliati if s[0].startswith("cogs/moderation/")]
    assert moderazione == [], moderazione
