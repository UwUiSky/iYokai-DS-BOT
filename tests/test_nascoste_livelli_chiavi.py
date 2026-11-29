"""
tests/test_nascoste_livelli_chiavi.py
=====================================
Cricchetto: i testi scelti con una chiave composta (missioni, traguardi, oggetti del profilo, causali,
ruoli di gilda, metriche) esistono in tutte e 10 le lingue e, in italiano, dicono come il dato nel codice.
Funzioni coperte: D1-ter (#77)
"""
import json
import pathlib

import pytest

from core.i18n import LINGUE, t
from core import profile_logic
from core.profile_logic import CATALOGO, nome_oggetto
from core.progressi_logic import CATEGORIE, MISSIONI, MISSIONI_SERVER, TRAGUARDI

RADICE = pathlib.Path(__file__).resolve().parent.parent


def _chiavi_dinamiche() -> list[str]:
    chiavi = [f"progressi_missione_{m.chiave}" for m in MISSIONI + MISSIONI_SERVER]
    chiavi += [f"progressi_traguardo_{g.chiave}" for g in TRAGUARDI]
    chiavi += [f"progressi_categoria_{c.lower()}" for c in CATEGORIE]
    chiavi += [f"profili_oggetto_{o.id}" for o in CATALOGO]
    chiavi += [f"profili_rarita_{r}" for r in ("comune", "raro", "leggendario")]
    chiavi += [f"leveling_metrica_{m}" for m in ("xp", "coins", "xp_testo", "xp_vocale", "voce", "reazioni", "reazioni_ricevute")]
    chiavi += [f"leveling_periodo_{p}" for p in ("week", "month", "alltime")]
    chiavi += ["profiles_tolto_badge", "profiles_tolto_sfondo"]
    return chiavi


@pytest.mark.parametrize("lingua", LINGUE)
def test_le_chiavi_composte_esistono_in_ogni_lingua(lingua):
    d = json.loads((RADICE / "locales" / lingua / "testi.json").read_text(encoding="utf-8"))
    assert [k for k in _chiavi_dinamiche() if k not in d] == []


def test_i_nomi_nel_codice_coincidono_con_l_italiano():
    assert all(nome_oggetto(o, "it") == o.nome for o in CATALOGO)
    assert all(t(f"progressi_missione_{m.chiave}", "it") == m.testo for m in MISSIONI)
    assert all(t(f"progressi_traguardo_{g.chiave}", "it") == g.testo for g in TRAGUARDI)
    assert all(t(f"progressi_categoria_{c.lower()}", "it") == c for c in CATEGORIE)


def test_ogni_premio_ha_il_suo_testo():
    assert all(profile_logic.testo_premio(o, "it") for o in CATALOGO if o.premio)
