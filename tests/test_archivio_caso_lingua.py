"""
tests/test_archivio_caso_lingua.py
==================================
Caccia al pannello (#177, WB1) voce 5: la pagina dell'archivio del caso parla la lingua di chi guarda (testo e `lang`).
"""

from datetime import datetime, timezone

import pytest

from core import log_testi_logic as logica
from core.i18n import LINGUE

QUANDO = datetime(2026, 11, 20, 10, 0, tzinfo=timezone.utc)


def _msg(testo="ciao", evento="creato"):
    return logica.MessaggioArchivio(QUANDO, 11, 70, evento, testo, ())


def test_in_inglese_niente_frasi_italiane_e_lang_en():
    pagina = logica.pagina_html([_msg("")], 7, 5, "en")
    assert 'lang="en"' in pagina and "Case archive 7" in pagina
    assert "(no text)" in pagina and "channel 11" in pagina and "message 70" in pagina
    for italiano in ("canale", "messaggio", "senza testo", "Archivio", "scritto"):
        assert italiano not in pagina
    vuota = logica.pagina_html([], 7, 5, "en")
    assert "Nessun" not in vuota and f"last {logica.GIORNI_ARCHIVIO} days" in vuota


def test_senza_lingua_resta_italiano():
    pagina = logica.pagina_html([_msg("")], 7, 5)
    assert 'lang="it"' in pagina and "Archivio del caso 7" in pagina and "(senza testo)" in pagina


@pytest.mark.parametrize("lingua", [l for l in LINGUE if l != "it"])
def test_ogni_lingua_ha_i_testi_della_pagina(lingua):
    pagina = logica.pagina_html([_msg("x", "modificato")], 7, 5, lingua)
    assert "pw_archivio_" not in pagina  # nessuna chiave rimasta
    assert "Archivio del caso" not in pagina


def test_il_testo_dell_utente_resta_protetto():
    pagina = logica.pagina_html([_msg("<script>x</script>")], 7, 5, "de")
    assert "<script>" not in pagina and "&lt;script&gt;" in pagina
