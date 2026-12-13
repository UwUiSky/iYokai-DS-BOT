"""
tests/test_panel_schede_limiti.py
=================================
Punto 4 della scheda WP1 (D16): la scheda generica del pannello (`imposta_impostazione`) controlla un numero solo con lo schema. Dove la funzione del
modulo ammette meno (o altro) dello schema, la scheda lascerebbe passare dal sito un valore che il comando rifiuta. Qui ogni chiave numerica che ha una
funzione del modulo con i suoi limiti deve avere nello schema gli stessi limiti.
"""

import pytest

from cogs.utility import config_history as storia
from core import account_rubato_opzioni as ar
from core import moderation_opzioni as mo
from core import odio_opzioni as od
from core import progressi_service as pr
from core.moderation_risposte import SECONDI_MAX, SECONDI_MIN

# chiave -> (minimo, massimo) della funzione del modulo che la scrive
LIMITI = {
    mo.SETTING_GIORNI_BAN: (0, 7),
    mo.SETTING_DURATA_TIMEOUT: (mo.MIN_TIMEOUT, mo.MAX_TIMEOUT),
    mo.SETTING_AVVISO_WARN: (0, mo.MAX_SOGLIA_WARN),
    mo.SETTING_SCADENZA_AUTOMOD: (0, mo.MAX_SCADENZA_AUTOMOD),
    od.SETTING_RICHIAMI_SOGLIA: (1, od.MAX_SOGLIA),
    od.SETTING_RICHIAMI_MINUTI: (1, od.MAX_MINUTI),
    od.SETTING_TIMEOUT_MINUTI: (1, od.MAX_TIMEOUT_MINUTI),
    ar.SETTING_MINUTI_UGUALI: (1, ar.MAX_MINUTI),
    ar.SETTING_MINUTI_MALEVOLE: (1, ar.MAX_MINUTI),
    mo.SETTING_RISPOSTE_SECONDI: (SECONDI_MIN, SECONDI_MAX),
    "progressi_obiettivo_server": (pr.OBIETTIVO_SERVER_MIN, pr.OBIETTIVO_SERVER_MAX),
}


@pytest.mark.parametrize("chiave", sorted(LIMITI))
def test_lo_schema_ha_i_limiti_della_funzione_del_modulo(chiave):
    minimo, massimo = LIMITI[chiave]
    controllo, _ = storia.CONTROLLI_PER_TIPO[storia.SETTINGS_SCHEMA[chiave]]
    assert controllo(minimo) and controllo(massimo), (chiave, "lo schema rifiuta un valore che il comando accetta")
    assert not controllo(minimo - 1) and not controllo(massimo + 1), (chiave, "lo schema accetta un valore che il comando rifiuta")


@pytest.mark.parametrize("chiave, tetto", [(f"mod_dm_testo_{a}", mo.MAX_TESTO_DM) for a in mo.AZIONI_CON_DM] + [(od.SETTING_BLOCCO_MESSAGGIO, od.MAX_MESSAGGIO)])
def test_lo_schema_ha_il_tetto_dei_testi_della_funzione_del_modulo(chiave, tetto):
    controllo, _ = storia.CONTROLLI_PER_TIPO[storia.SETTINGS_SCHEMA[chiave]]
    assert controllo("x" * tetto) and not controllo("x" * (tetto + 1)), chiave
