"""
tests/test_errori_sottoclassi.py
================================
Gli errori delle sottoclassi di ValueError (RegolaNonValida, ImportNonValido, ImmagineNonValida, LivelloNonValido,
FileTroppoGrande, ModuloNonCambiabile, TroppeRegole) portano una chiave e si leggono nella lingua di chi guarda.
Funzioni coperte: SPEC 21.1 (lingue), #77
"""

import pytest

from core import automod_innesco_logic as innesco
from core import automod_liste_service as liste
from core import automod_pannello_logic as pannello
from core import automod_regole_logic as regole
from core import invio_file, livelli_funzione, livelli_import_logic as imp, moderation_casi_logic as casi, premium_flags
from core.ai_immagini_logic import ImmagineNonValida, ripulisci
from core.command_permissions import TroppeRegole, unisci_regole
from core.command_permissions import MAX_REGOLE, TIPO_REGOLA_RUOLO
from core.i18n import ErroreTesto
from core.i18n import testo_errore as leggi_errore  # (un nome che comincia per «test» lo raccoglie pytest)


def _errore(chiamata, classe):
    with pytest.raises(classe) as info:
        chiamata()
    return info.value


def _tutte_le_lingue(errore):
    """Il testo nelle lingue provate: nessuna chiave a vista, nessun segnaposto rimasto, e it diverso da en."""
    testi = {lingua: leggi_errore(errore, lingua) for lingua in ("it", "en-US", "ja", "ru")}
    for testo in testi.values():
        assert testo != errore.chiave and "{" not in testo, testo
    assert testi["it"] != testi["en-US"]
    return testi


def test_sono_tutte_sottoclassi_di_errore_testo_e_quindi_di_valueerror():
    for classe in (regole.RegolaNonValida, imp.ImportNonValido, ImmagineNonValida, livelli_funzione.LivelloNonValido,
                   invio_file.FileTroppoGrande, premium_flags.ModuloNonCambiabile, TroppeRegole):
        assert issubclass(classe, ErroreTesto) and issubclass(classe, ValueError)


def test_regola_non_valida_nella_lingua_di_chi_legge():
    errore = _errore(lambda: regole._intero("x", "timeout.secondi", 1, 60), regole.RegolaNonValida)
    testi = _tutte_le_lingue(errore)
    assert testi["it"] == "timeout.secondi: serve un intero tra 1 e 60"
    assert testi["en-US"] == "timeout.secondi: an integer between 1 and 60 is required"


def test_segnaposto_chiamato_chiave_non_si_scontra_con_la_chiave_dell_errore():
    errore = _errore(lambda: regole._solo_chiavi({"boh": 1}, {"v"}, "condizioni"), regole.RegolaNonValida)
    assert leggi_errore(errore, "it") == "condizioni: chiave sconosciuta 'boh'"


def test_regola_non_valida_dei_pannelli():
    assert leggi_errore(_errore(lambda: pannello.leggi_intervallo("abc"), regole.RegolaNonValida), "en-US") == "use the format 3-7, -7 or 3-"
    assert "23:00-08:00" in leggi_errore(_errore(lambda: pannello.leggi_orario("sera", ""), regole.RegolaNonValida), "en-US")
    assert leggi_errore(_errore(lambda: innesco.leggi_soglia_canale("abc"), regole.RegolaNonValida), "en-US").startswith("threshold:")
    assert leggi_errore(_errore(lambda: liste.controlla_nome("@x"), regole.RegolaNonValida), "en-US").startswith("the name can have")


def test_la_durata_sbagliata_di_una_regola_si_traduce_come_la_durata():
    errore = _errore(lambda: pannello.leggi_durata("boh"), regole.RegolaNonValida)
    assert errore.chiave.startswith("durata_")
    assert leggi_errore(errore, "it") != leggi_errore(errore, "en-US")


def test_import_dei_livelli_porta_riga_e_nome_nella_lingua():
    errore = _errore(lambda: imp.leggi_file(b'[{"id": 5, "xp": "x"}]', "a.json"), imp.ImportNonValido)
    testi = _tutte_le_lingue(errore)
    assert testi["it"].startswith("Riga 1: «xp»") and testi["en-US"].startswith("Row 1: «xp»")
    doppio = _errore(lambda: imp.leggi_file(b"id,xp\n5,1\n5,2\n", "a.csv"), imp.ImportNonValido)
    assert "Row 2" in leggi_errore(doppio, "en-US") and "5" in leggi_errore(doppio, "en-US")
    assert leggi_errore(_errore(lambda: imp.leggi_file(b"x", "a.txt"), imp.ImportNonValido), "en-US") == "The file name must end with .json or .csv."


def test_immagine_non_valida_nella_lingua():
    errore = _errore(lambda: ripulisci(b"non sono un'immagine"), ImmagineNonValida)
    assert leggi_errore(errore, "en-US") == "The file is not a readable image."
    assert leggi_errore(errore, "it") == "Il file non è un'immagine leggibile."


def test_livello_non_valido_file_troppo_grande_modulo_e_troppe_regole():
    errore = _errore(lambda: livelli_funzione.applica_livello("non-esiste", "vip", {}), livelli_funzione.LivelloNonValido)
    assert leggi_errore(errore, "en-US") == "unknown feature: non-esiste"
    errore = _errore(lambda: livelli_funzione.applica_livello("a", "boh", {"a": None}), livelli_funzione.LivelloNonValido)
    assert leggi_errore(errore, "it") == "livello sconosciuto: boh"
    pesa = invio_file.FileTroppoGrande("invio_file_err_pesa", nome="a.zip", byte=9, limite=5)
    assert _tutte_le_lingue(pesa)
    errore = invio_file.FileTroppoGrande("invio_file_err_parti", nome="a.zip", parti=9, massimo=5)
    assert leggi_errore(errore, "en-US") == "The file a.zip would need 9 parts, over the 5 allowed."
    modulo = premium_flags.ModuloNonCambiabile("premium_modulo_err_non_trovato", modulo="musica")
    assert leggi_errore(modulo, "en-US") == "Module `musica` not found."
    piene = [{"id": str(i), "type": TIPO_REGOLA_RUOLO, "permission": True} for i in range(MAX_REGOLE)]
    troppe = _errore(lambda: unisci_regole(piene, None, 99999), TroppeRegole)
    assert leggi_errore(troppe, "it") == f"Il comando avrebbe {MAX_REGOLE + 1} regole, il massimo è {MAX_REGOLE}."
    assert _tutte_le_lingue(troppe)


def test_motivo_della_durata_di_un_caso_nella_lingua():
    assert casi.errore_durata_caso("ban", True, 60) == "Questo tipo di caso non ha una durata: si cambia solo per tempban, timeout e mute."
    assert casi.errore_durata_caso("ban", True, 60, "en-US").startswith("This type of case has no duration")
    assert casi.errore_durata_caso("timeout", False, 60, "en-US") == "The case has already ended or been revoked."
    assert casi.errore_durata_caso("timeout", True, casi.MAX_TIMEOUT_S + 1, "en-US") == "A Discord timeout lasts at most 28 days."
    assert casi.errore_durata_caso("timeout", True, 60) is None
